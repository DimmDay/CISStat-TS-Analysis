"""Fresh-upload Path A on real required-mode PostgreSQL/AuthSession/AUTH-13.

The background loop is disabled. One case explicitly runs the real AUTH-13
worker/isolated child with a renderer HTTP protocol double and verifies byte
delivery/slot release. This does not certify Chromium pixels or production UDS.
Export builders, registries and authorization/storage are not mocked.
"""
import os
import unittest
from unittest.mock import patch

from tests.integration import test_personal_demo_http as fixture

Deployment = fixture.Deployment


def reset_document_stores():
    from apps.api.document_jobs import reset_document_registry_for_testing
    from apps.api.document_lifecycle import reset_document_lifecycle_registry_for_testing
    from apps.api.report_snapshot import reset_snapshot_registry_for_testing
    from apps.api.artifact_store import reset_artifact_registry_for_testing, reset_artifact_object_store_for_testing
    from apps.api.routers.documentation import reset_documentation_service_for_testing
    from apps.api.doc_profiles import reset_org_profile_registry_for_testing
    from apps.api.visual_producers import reset_visual_response_cache_for_testing
    from apps.api.admin_logs import reset_support_grant_registry_for_testing
    from apps.api.monitoring import reset_monitoring_registry_for_testing
    from apps.api.security_audit import reset_audit_for_testing
    from apps.api.telemetry import reset_telemetry_for_testing
    for reset in (reset_document_registry_for_testing, reset_document_lifecycle_registry_for_testing,
                  reset_snapshot_registry_for_testing, reset_artifact_registry_for_testing,
                  reset_artifact_object_store_for_testing, reset_documentation_service_for_testing,
                  reset_org_profile_registry_for_testing, reset_visual_response_cache_for_testing,
                  reset_support_grant_registry_for_testing, reset_monitoring_registry_for_testing,
                  reset_audit_for_testing, reset_telemetry_for_testing):
        reset()


@unittest.skipUnless(os.environ.get("CISSTAT_AUTH_TEST_DSN"), "disposable PostgreSQL required")
class FreshUploadPngTests(unittest.TestCase):
    def setUp(self):
        reset_document_stores()
        self.fixture = fixture.PersonalDemoHTTPTests("test_verified_email_starts_research_without_operator_provisioning")
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.addCleanup(reset_document_stores)
        self.dep = self.fixture.dep
        self.dep.personal_user("pgv-png-owner")

    def prepare(self, client):
        Deployment.login(client, "pgv-png-owner")
        uploaded = Deployment.upload(client)
        # Match the immediate preview export: the UI supplies its detected
        # date column in the command. A separate confirmation POST changes
        # context and would deliberately invalidate the original preview.
        trace = client.get("/v1/progress/trace").json()
        return uploaded, trace

    def export(self, client, trace, view, svg=None):
        payload = {"view_id": view, "date_column": "date", "expected_context_id": trace["context_id"]}
        if svg:
            payload["screen_svg"] = svg
        return Deployment.post(client, f'/v1/documentation/runs/{trace["run_id"]}/visuals', json=payload)

    def cancel(self, client, job_id):
        response = Deployment.post(client, f"/v1/documentation/jobs/{job_id}/cancel")
        self.assertEqual(response.status_code, 200, response.text)

    def test_fresh_upload_first_export_no_dataset_reopen_and_idempotent_retry(self):
        with self.dep.http() as client:
            _, trace = self.prepare(client)
            results = [r for r in self.dep.rows("research_artifacts") if r["kind"] == "visual_result"]
            self.assertEqual({r["refs"]["view_id"] for r in results}, {
                "upload.overview.preview", "upload.overview.tech_table", "upload.quality.teaser",
            })
            self.assertEqual({r["data_revision"] for r in results}, {0})
            # No GET /dataset or other producer refresh before the very first export.
            first = self.export(client, trace, "upload.overview.tech_table")
            self.assertEqual(first.status_code, 202, first.text)
            second = self.export(client, trace, "upload.overview.tech_table")
            self.assertEqual(second.status_code, 202, second.text)
            self.assertEqual(first.json()["job"]["job_id"], second.json()["job"]["job_id"])
            self.assertEqual(first.json()["snapshot_artifact_id"], second.json()["snapshot_artifact_id"])
            self.assertEqual(len(self.dep.rows("auth_worker_jobs")), 1)
            self.assertEqual(len(self.dep.rows("document_jobs")), 1)
            self.assertEqual(len([r for r in self.dep.rows("research_artifacts") if r["kind"] == "visual_result"]), 3)
            self.cancel(client, first.json()["job"]["job_id"])
            run_id = trace["run_id"]
            # Authenticated access to an unrelated account cannot export the known ID.
            self.dep.personal_user("pgv-png-foreign")
            Deployment.login(client, "pgv-png-foreign")
            denied = Deployment.post(client, f"/v1/documentation/runs/{run_id}/visuals",
                                      json={"view_id": "upload.overview.tech_table"})
            self.assertEqual(denied.status_code, 404, denied.text)
            self.assertEqual(len(self.dep.rows("document_jobs")), 1)

    def test_zero_revision_exports_across_three_modules(self):
        with self.dep.http() as client:
            _, trace = self.prepare(client)
            cases = [
                ("upload.chart.series", "/v1/session/dataset/timeseries?column=value&date_column=date",
                 '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="300"><path d="M0 200 L600 0"/></svg>'),
                ("eda.descriptive.stats", "/v1/session/dataset/stats", None),
                ("preprocessing.missing.overview", "/v1/session/dataset/missing-profile", None),
            ]
            for view, endpoint, svg in cases:
                with self.subTest(view=view):
                    source = client.get(endpoint)
                    self.assertEqual(source.status_code, 200, source.text)
                    self.assertTrue(source.headers.get("X-Visual-Result-Ref"))
                    queued = self.export(client, trace, view, svg)
                    self.assertEqual(queued.status_code, 202, queued.text)
                    self.assertEqual(queued.json()["job"]["state"], "queued")
                    self.cancel(client, queued.json()["job"]["job_id"])
            runs = self.dep.rows("research_runs")
            self.assertEqual(next(r["data_revision"] for r in runs if r["run_id"] == trace["run_id"]), 0)

    def test_missing_renderer_transport_has_explicit_503_and_no_job_or_hold(self):
        with self.dep.http() as client:
            _, trace = self.prepare(client)
            # Rebind the currently displayed table before simulating config loss.
            self.assertEqual(client.get("/v1/session/dataset").status_code, 200)
            with patch.dict(os.environ, {"CISSTAT_PNG_RENDERER_IPC": "", "CISSTAT_PNG_RENDERER_URL": ""}):
                refused = self.export(client, trace, "upload.overview.tech_table")
            self.assertEqual(refused.status_code, 503, refused.text)
            self.assertEqual(refused.json()["detail"]["code"], "renderer_transport_unconfigured")
            self.assertFalse(self.dep.rows("document_jobs"))
            self.assertFalse(self.dep.rows("auth_worker_jobs"))
            self.assertFalse(self.dep.rows("auth_reservations"))
            self.assertFalse(self.dep.rows("auth_usage_postings"))
            # Frozen input can be retried once the deployment configuration is restored.
            with patch.dict(os.environ, {"CISSTAT_PNG_RENDERER_IPC": "/run/cisstat-renderer/render.sock"}):
                queued = self.export(client, trace, "upload.overview.tech_table")
            self.assertEqual(queued.status_code, 202, queued.text)
            self.assertEqual(len(self.dep.rows("auth_worker_jobs")), 1)
            self.assertEqual(len(self.dep.rows("document_jobs")), 1)
            self.cancel(client, queued.json()["job"]["job_id"])

    def test_missing_service_then_provisioned_render_download_and_slot_release(self):
        """Only the renderer HTTP bytes are a protocol double; managed lifecycle is real."""
        import copy
        import hashlib
        import json
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        from apps.api.workers.bootstrap import ensure_service_credential, generate_key
        from apps.api.workers.authority import WorkerAuthority
        from apps.api.document_render_worker import DocumentRenderWorker
        from apps.api.document_jobs import DocumentDeliveryService
        from apps.api.png_renderer_client import PngRendererClient

        from apps.api.print_schema import resolve_print_profile
        from scripts.pgv14.test_page_sets import package, png as protocol_png

        expected_png = []

        class Renderer(BaseHTTPRequestHandler):
            def do_POST(inner):
                payload = json.loads(inner.rfile.read(int(inner.headers["Content-Length"])))
                assert len(payload["sections"]) == 1
                ref = payload["snapshot"]["result"]["result_ref"]

                def bind_visual(manifest, members):
                    page = manifest["pages"][0]
                    page.update(role="V01", page_role="V01", source_refs=[ref])
                    manifest["dependencies"] = [ref]
                    metadata = json.loads(members["metadata.json"])
                    metadata["pages"] = copy.deepcopy(manifest["pages"])
                    members["metadata.json"] = json.dumps(metadata).encode()
                    manifest["metadata"].update(
                        size_bytes=len(members["metadata.json"]),
                        sha256=hashlib.sha256(members["metadata.json"]).hexdigest(),
                    )

                # Current V01 returns a bound page-set, even for one page.
                # The renderer is a protocol double, not a pixel/SSR oracle.
                content = package(payload, n=1, mutate=bind_visual)
                profile = resolve_print_profile(payload["snapshot"]["print"]["profile_id"])
                expected_png.append(protocol_png(profile["width_px"], profile["height_px"]))
                inner.send_response(200)
                inner.send_header("Content-Type", "application/zip")
                inner.send_header("Content-Length", str(len(content)))
                inner.end_headers()
                inner.wfile.write(content)
            def log_message(inner, *args):
                pass

        with self.dep.http() as client:
            _, trace = self.prepare(client)
            with patch.dict(os.environ, {"CISSTAT_WORKER_KEY": ""}):
                refused = self.export(client, trace, "upload.overview.tech_table")
                self.assertEqual(refused.status_code, 503, refused.text)
                self.assertEqual(refused.json()["detail"]["code"], "worker_service_unavailable")
            self.assertEqual(self.dep.rows("document_jobs"), [])
            self.assertEqual(self.dep.rows("auth_reservations"), [])
            key = generate_key()  # synthetic test credential, never logged
            provision = ensure_service_credential(self.dep.store, key)
            self.assertEqual(provision["state"], "registered")
            with patch.dict(os.environ, {"CISSTAT_WORKER_KEY": key}):
                queued = self.export(client, trace, "upload.overview.tech_table")
                self.assertEqual(queued.status_code, 202, queued.text)
                server = ThreadingHTTPServer(("127.0.0.1", 0), Renderer)
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    worker = DocumentRenderWorker(
                        service=DocumentDeliveryService.create_default(),
                        worker_authority=WorkerAuthority(self.dep.store, key),
                        png_renderer=PngRendererClient(base_url=f"http://127.0.0.1:{server.server_port}", enabled=True),
                    )
                    report = worker.run_once()
                    self.assertEqual(report["ready"], 1, (report, worker.status()))
                finally:
                    server.shutdown(); server.server_close(); thread.join(5)
                self.assertEqual(self.dep.rows("auth_worker_jobs")[0]["state"], "completed")
                self.assertTrue(all(r["reserved"] == 0 for r in self.dep.rows("auth_resource_budgets") if r["metric"] == "concurrency"))
                rendition = next(r for r in self.dep.rows("document_renditions") if r["format"] == "png")
                download = client.get(f'/v1/documentation/renditions/{rendition["rendition_id"]}/content')
                self.assertEqual(download.status_code, 200, download.text)
                self.assertEqual(download.content, expected_png[0])
                with patch.dict(os.environ, {"CISSTAT_PNG_RENDERER_IPC": "", "CISSTAT_PNG_RENDERER_URL": ""}):
                    replay = self.export(client, trace, "upload.overview.tech_table")
                self.assertEqual(replay.status_code, 202, replay.text)
                self.assertEqual(replay.json()["job"]["job_id"], queued.json()["job"]["job_id"])
                self.assertEqual(len(self.dep.rows("document_jobs")), 1)
                second = self.export(client, trace, "upload.quality.teaser")
                self.assertEqual(second.status_code, 202, second.text)
                self.cancel(client, second.json()["job"]["job_id"])

    def test_full_slot_is_explicit_429_and_no_second_job(self):
        with self.dep.http() as client:
            _, trace = self.prepare(client)
            first = self.export(client, trace, "upload.overview.tech_table")
            self.assertEqual(first.status_code, 202, first.text)
            second = self.export(client, trace, "upload.quality.teaser")
            self.assertEqual(second.status_code, 429, second.text)
            self.assertEqual(second.json()["detail"]["code"], "concurrency_exceeded")
            self.assertEqual(len(self.dep.rows("document_jobs")), 1)
            self.assertEqual(len(self.dep.rows("auth_reservations")), 1)
            self.cancel(client, first.json()["job"]["job_id"])


    def test_upload_chart_and_distributions_export_before_date_confirmation(self):
        """The displayed date is export metadata; export must not confirm Structure."""
        import json
        from apps.api.artifact_store import get_artifact_object_store
        with self.dep.http() as client:
            Deployment.login(client, "pgv-png-owner")
            Deployment.upload(client)
            for endpoint in ["/v1/session/dataset/structure-detection",
                             "/v1/session/dataset/timeseries?column=value&date_column=date",
                             "/v1/session/dataset/distribution?column=value"]:
                shown = client.get(endpoint)
                self.assertEqual(shown.status_code, 200, shown.text)
            trace = client.get("/v1/progress/trace").json()
            def session_date():
                return next(r["payload"] for r in self.dep.rows("analysis_sessions")
                            if r["payload"].get("run_id") == trace["run_id"]).get("date_column")
            self.assertIsNone(session_date())
            views = ["upload.chart.series", "upload.distribution.scatter",
                     "upload.distribution.histogram", "upload.distribution.kde"]
            frozen = {r["refs"].get("view_id") for r in self.dep.rows("research_artifacts") if r["kind"] == "visual_result"}
            self.assertTrue(set(views) <= frozen)
            svg = '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="300"><path d="M0 200 L600 0"/></svg>'
            # Exact observed old UI payload: artifacts exist, but metadata is absent.
            refused = Deployment.post(client, f'/v1/documentation/runs/{trace["run_id"]}/visuals', json={
                "view_id": views[0], "screen_svg": svg, "expected_context_id": trace["context_id"],
            })
            self.assertEqual(refused.status_code, 409, refused.text)
            self.assertEqual(refused.json()["code"], "source_unavailable")
            self.assertIn("date_column", refused.json()["message"])
            self.assertEqual(self.dep.rows("document_jobs"), [])
            self.assertEqual(self.dep.rows("auth_reservations"), [])
            with patch("apps.api.routers.session.build_timeseries_points", side_effect=AssertionError("export recomputed science")), \
                 patch("apps.api.routers.session.build_histogram", side_effect=AssertionError("export recomputed science")):
                for view in views:
                    queued = Deployment.post(client, f'/v1/documentation/runs/{trace["run_id"]}/visuals', json={
                        "view_id": view, "screen_svg": svg, "expected_context_id": trace["context_id"], "date_column": "date",
                    })
                    self.assertEqual(queued.status_code, 202, queued.text)
                    snapshot = next(r for r in self.dep.rows("research_artifacts")
                                    if r["artifact_id"] == queued.json()["snapshot_artifact_id"])
                    payload = json.loads(get_artifact_object_store().read_bytes(snapshot["storage_key"]))
                    self.assertEqual(payload["refs"]["date_column"], "date")
                    self.assertIsNone(session_date())
                    self.cancel(client, queued.json()["job"]["job_id"])
            self.assertEqual(len(self.dep.rows("document_jobs")), 4)
