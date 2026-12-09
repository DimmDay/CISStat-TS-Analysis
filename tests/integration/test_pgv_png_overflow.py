"""Native required-mode upload -> guarded child -> real Chromium -> durable bytes.

The host browser launcher is the only adapter; renderer server, compiled SSR,
layout/overflow checks, HTTP refusal, AUTH13 and publication are production code.
No final Docker/UDS/sandbox certification is asserted.
"""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch
from tests.integration import test_pgv_png_fix as png

ROOT = Path(__file__).resolve().parents[2]
D = png.Deployment


@unittest.skipUnless(os.environ.get("CISSTAT_AUTH_TEST_DSN"), "disposable PG required")
class GuardedChromium(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = os.environ.get("CISSTAT_TEST_CHROMIUM_PATH")
        if not path or not Path(path).is_file():
            raise RuntimeError("A real host test browser is mandatory")
        cls.directory = tempfile.TemporaryDirectory()
        cls.port_file = Path(cls.directory.name) / "port"
        cls.log = open(Path(cls.directory.name) / "renderer.log", "w")
        allowed = {
            "PATH",
            "SYSTEMROOT",
            "WINDIR",
            "TEMP",
            "TMP",
            "TMPDIR",
            "LANG",
            "LC_ALL",
            "TZ",
            "LD_LIBRARY_PATH",
        }
        env = {k: v for k, v in os.environ.items() if k.upper() in allowed}
        env["CISSTAT_TEST_CHROMIUM_PATH"] = path
        cls.node = subprocess.Popen(
            ["node", "scripts/pgv_png_overflow/host_renderer.cjs", str(cls.port_file)],
            cwd=ROOT,
            env=env,
            stdout=cls.log,
            stderr=subprocess.STDOUT,
        )
        for _ in range(150):
            if cls.port_file.exists():
                break
            if cls.node.poll() is not None:
                raise RuntimeError("Host renderer startup failed")
            time.sleep(0.1)
        cls.url = "http://127.0.0.1:" + cls.port_file.read_text()

    @classmethod
    def tearDownClass(cls):
        cls.node.terminate()
        cls.node.wait(timeout=15)
        cls.log.close()
        cls.directory.cleanup()

    def setUp(self):
        self.fixture = png.FreshUploadPngTests(
            "test_full_slot_is_explicit_429_and_no_second_job"
        )
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.dep = self.fixture.dep

    def worker(self, url=None):
        from apps.api.document_render_worker import DocumentRenderWorker
        from apps.api.document_jobs import DocumentDeliveryService
        from apps.api.png_renderer_client import PngRendererClient
        from apps.api.workers.authority import WorkerAuthority

        return DocumentRenderWorker(
            service=DocumentDeliveryService.create_default(),
            worker_authority=WorkerAuthority(self.dep.store, self.dep.worker_key),
            png_renderer=PngRendererClient(base_url=url or self.url, enabled=True),
        )

    def prepare(self, c, height=354):
        _, trace = self.fixture.prepare(c)
        r = c.get("/v1/session/dataset/timeseries?column=value&date_column=date")
        self.assertEqual(r.status_code, 200)
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" class="recharts-surface" width="926" height="{height}" viewBox="0 0 926 {height}" style="width:100%;height:100%"><path d="M20 240 L450 30 L900 180" stroke="var(--chart-blue)" fill="none" stroke-width="4"/><text x="20" y="285" font-size="36" fill="var(--chart-axis-text)">Синтетический ряд</text></svg>'
        r = self.fixture.export(c, trace, "upload.chart.series", svg)
        self.assertEqual(r.status_code, 202, r.text)
        return trace, r.json()["job"]["job_id"]

    def prepare_oversized_table(self, c):
        """A real indivisible row; shared charts no longer print screen height.

        The oversized label belongs to a non-target text column so that the
        same dataset's next normal numeric chart can still be exported.
        """
        import csv
        import io

        D.login(c, "pgv-png-owner")
        text = io.StringIO()
        writer = csv.writer(text)
        writer.writerow(["date", "value", "Oversized column label " * 1000])
        for i in range(24):
            writer.writerow([f"{2020 + i // 12}-{i % 12 + 1:02d}-15", 100 + i, "text"])
        uploaded = c.post("/v1/internal/upload",
                          files={"file": ("oversized-label.csv", text.getvalue().encode(), "text/csv")},
                          headers={"Origin": "https://datasetup.ru", "X-CSRF-Token": D.csrf(c)})
        self.assertEqual(uploaded.status_code, 200, uploaded.text)
        trace = c.get("/v1/progress/trace").json()
        self.assertEqual(c.get("/v1/session/dataset").status_code, 200)
        queued = self.fixture.export(c, trace, "upload.overview.tech_table")
        self.assertEqual(queued.status_code, 202, queued.text)
        return trace, queued.json()["job"]["job_id"]

    def slots(self):
        return [
            b["reserved"]
            for b in self.dep.rows("auth_resource_budgets")
            if b["metric"] == "concurrency"
        ]

    def listed(self, c, trace):
        r = c.get(f'/v1/documentation/runs/{trace["run_id"]}/print-documents')
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()["documents"][0]["revisions"][0]["latest_job"]

    def test_real_backend_chart_through_bounded_child_is_ready_and_downloadable(self):
        with self.dep.http() as c:
            trace, jid = self.prepare(c)
            self.assertEqual(self.listed(c, trace)["state"], "queued")
            result = self.worker().run_once()
            self.assertEqual(
                result["ready"], 1, (result, self.dep.rows("document_jobs"))
            )
            self.assertTrue(all(n == 0 for n in self.slots()))
            row = self.dep.rows("document_jobs")[0]
            self.assertEqual(row["state"], "ready")
            self.assertEqual(self.listed(c, trace)["state"], "ready")
            r = c.get(f'/v1/documentation/renditions/{row["rendition_id"]}/content')
            self.assertEqual(r.status_code, 200)
            self.assertTrue(r.content.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertGreater(len(r.content), 1000)
            import io
            from PIL import Image

            image = Image.open(io.BytesIO(r.content)).convert("RGB")
            self.assertGreater(
                sum(
                    1
                    for red, green, blue in image.getdata()
                    if blue > 170 and blue > red * 1.5 and blue > green * 1.2
                ),
                500,
                "frozen blue line missing from actual downloaded PNG",
            )
            self.assertEqual(self.dep.rows("auth_worker_jobs")[0]["state"], "completed")

    def test_finance_graph_response_binding_accepts_current_and_rejects_stale_revision(self):
        with self.dep.http() as c:
            D.login(c, "pgv-png-owner")
            data = (ROOT / "tests/fixtures/svis11_1/demo_finance_ohlcv.csv").read_bytes()
            uploaded = c.post("/v1/internal/upload", data={"demo_id": "finance_ohlcv", "demo_version": "1"},
                              files={"file": ("demo_finance_ohlcv.csv", data, "text/csv")},
                              headers={"Origin": "https://datasetup.ru", "X-CSRF-Token": D.csrf(c)})
            self.assertEqual(uploaded.status_code, 200, uploaded.text)
            old_context = c.get("/v1/progress/trace").json()["context_id"]
            self.assertEqual(D.post(c, "/v1/session/target-column", json={"column": "open"}).status_code, 200)
            shown = c.get("/v1/session/dataset/timeseries?column=open&date_column=date")
            self.assertEqual(shown.status_code, 200, shown.text)
            trace = c.get("/v1/progress/trace").json()
            body = {"view_id": "upload.chart.series", "date_column": "date",
                    "screen_svg": '<svg xmlns="http://www.w3.org/2000/svg" width="926" height="354"><path d="M0 10L50 20"/></svg>',
                    "selection": {"selected_column": "open"},
                    "result_ref": shown.headers["X-Visual-Result-Ref"],
                    "expected_context_id": shown.headers["X-Visual-Context-Id"],
                    "expected_data_revision": int(shown.headers["X-Visual-Data-Revision"])}
            endpoint = f'/v1/documentation/runs/{trace["run_id"]}/visuals'
            for wrong in [{"expected_context_id": old_context}, {"expected_data_revision": 1}]:
                refused = D.post(c, endpoint, json={**body, **wrong})
                self.assertEqual(refused.status_code, 409, refused.text)
                self.assertEqual(refused.json()["code"], "context_changed")
                self.assertFalse(self.dep.rows("document_jobs"))
            queued = D.post(c, endpoint, json=body)
            self.assertEqual(queued.status_code, 202, queued.text)
            report = self.worker().run_once()
            self.assertEqual(report["ready"], 1, (report, self.dep.rows("auth_worker_jobs")))
            job = self.dep.rows("document_jobs")[0]
            downloaded = c.get(f'/v1/documentation/renditions/{job["rendition_id"]}/content')
            self.assertEqual(downloaded.status_code, 200)
            self.assertTrue(downloaded.content.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertTrue(all(n == 0 for n in self.slots()))

    def test_finance_types_table_real_page_set_is_published_and_downloadable(self):
        """Actual OHLCV source → PNG page archive → guarded publication."""
        with self.dep.http() as c:
            D.login(c, "pgv-png-owner")
            data = (ROOT / "tests/fixtures/svis11_1/demo_finance_ohlcv.csv").read_bytes()
            uploaded = c.post("/v1/internal/upload", data={"demo_id": "finance_ohlcv", "demo_version": "1"},
                              files={"file": ("demo_finance_ohlcv.csv", data, "text/csv")},
                              headers={"Origin": "https://datasetup.ru", "X-CSRF-Token": D.csrf(c)})
            self.assertEqual(uploaded.status_code, 200, uploaded.text)
            selected = D.post(c, "/v1/session/target-column", json={"column": "open"})
            self.assertEqual(selected.status_code, 200, selected.text)
            shown = c.get("/v1/session/dataset")
            self.assertEqual(shown.status_code, 200, shown.text)
            trace = c.get("/v1/progress/trace").json()
            queued = D.post(c, f'/v1/documentation/runs/{trace["run_id"]}/visuals',
                            json={"view_id": "upload.overview.tech_table", "date_column": "date",
                                  "expected_context_id": trace["context_id"]})
            self.assertEqual(queued.status_code, 202, queued.text)
            report = self.worker().run_once()
            self.assertEqual(report["ready"], 1, (report, self.dep.rows("auth_worker_jobs")))
            self.assertTrue(all(n == 0 for n in self.slots()))
            job = self.dep.rows("document_jobs")[0]
            self.assertEqual(job["state"], "ready")
            response = c.get(f'/v1/documentation/renditions/{job["rendition_id"]}/content')
            self.assertEqual(response.status_code, 200, response.text[:100] if response.status_code != 200 else "")
            self.assertIn(response.content[:4], (b"PK\x03\x04", b"\x89PNG"))
            self.assertEqual(self.dep.rows("auth_worker_jobs")[0]["state"], "completed")

    def test_genuine_oversize_gets_terminal_code_releases_slot_and_allows_next_export(
        self,
    ):
        with self.dep.http() as c:
            trace, jid = self.prepare_oversized_table(c)
            worker = self.worker()
            result = worker.run_once()
            self.assertEqual(result["failed"], 1, (result, worker.status()))
            self.assertTrue(all(n == 0 for n in self.slots()))
            row = self.dep.rows("auth_worker_jobs")[0]
            self.assertEqual(row["state"], "failed")
            self.assertEqual(row["error_code"], "render_content_overflow")
            self.assertFalse(row["stop_proof"]["remote_unknown"])
            self.assertEqual(
                row["stop_proof"]["remote_completion"]["request_id"], "pgv:" + jid
            )
            latest = self.listed(c, trace)
            self.assertEqual(
                (latest["state"], latest["error_code"]),
                ("failed", "render_content_overflow"),
            )
            small = '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="300"><path d="M20 240 L300 30 L580 180" stroke="#2563eb" fill="none" stroke-width="4"/><text x="20" y="285" font-size="36">Синтетический ряд</text></svg>'
            self.assertEqual(c.get("/v1/session/dataset/timeseries?column=value&date_column=date").status_code, 200)
            r = self.fixture.export(c, trace, "upload.chart.series", small)
            self.assertEqual(r.status_code, 202, r.text)
            self.assertEqual(worker.run_once()["ready"], 1)
            self.assertTrue(all(n == 0 for n in self.slots()))
            self.assertEqual(len(self.dep.rows("research_runs")), 1)

    def test_old_unacknowledged_413_retains_unknown_hold_and_is_visible(self):
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        class OldRenderer(BaseHTTPRequestHandler):
            def do_POST(inner):
                inner.rfile.read(int(inner.headers["Content-Length"]))
                data = json.dumps(
                    {"error": {"code": "render_content_overflow", "retryable": False}}
                ).encode()
                inner.send_response(413)
                inner.send_header("Content-Length", str(len(data)))
                inner.end_headers()
                inner.wfile.write(data)

            def log_message(inner, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), OldRenderer)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with self.dep.http() as c:
                trace, jid = self.prepare(c)
                self.worker(f"http://127.0.0.1:{server.server_port}").run_once()
                self.assertEqual(
                    self.dep.rows("auth_worker_jobs")[0]["state"], "uncertain"
                )
                self.assertTrue(any(n == 1 for n in self.slots()))
                self.assertEqual(self.listed(c, trace)["execution_state"], "uncertain")
                from scripts.pgv_png_overflow.recovery import (
                    recover,
                    RecoveryError,
                    RENDERER_IMAGE,
                )

                checked = recover(jid, store=self.dep.store, key=self.dep.worker_key)
                self.assertTrue(checked["local_proof_verified"])
                self.assertFalse(checked["ready"])
                evidence = dict(
                    renderer_image=RENDERER_IMAGE,
                    renderer_container_id="native-host-event-fixture",
                    request_id="pgv:" + jid,
                    code="render_content_overflow",
                    event_sha256="a" * 64,
                    at=datetime.now(timezone.utc).isoformat(),
                )
                for bad in [
                    {**evidence, "request_id": "pgv-diagnostic-retry"},
                    {
                        **evidence,
                        "at": (
                            datetime.now(timezone.utc) - timedelta(days=1)
                        ).isoformat(),
                    },
                ]:
                    with self.assertRaises(RecoveryError):
                        recover(
                            jid,
                            bad,
                            repair=True,
                            store=self.dep.store,
                            key=self.dep.worker_key,
                        )
                    self.assertTrue(any(n == 1 for n in self.slots()))
                # Mandatory recovery audit failure must roll back settlement and projection.
                with self.dep.store.transaction() as tx:
                    tx.connection.execute(
                        "CREATE FUNCTION reject_recovery_audit() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.payload->'details'->>'command'='pgv_overflow_refusal_recovery' THEN RAISE EXCEPTION 'test audit unavailable'; END IF; RETURN NEW; END $$; CREATE TRIGGER reject_recovery_audit BEFORE INSERT ON auth_audit_outbox FOR EACH ROW EXECUTE FUNCTION reject_recovery_audit()",
                        prepare=False,
                    )
                with self.assertRaises(Exception):
                    recover(
                        jid,
                        evidence,
                        repair=True,
                        store=self.dep.store,
                        key=self.dep.worker_key,
                    )
                self.assertTrue(any(n == 1 for n in self.slots()))
                self.assertEqual(
                    self.dep.rows("document_jobs")[0]["state"], "rendering"
                )
                with self.dep.store.transaction() as tx:
                    tx.connection.execute(
                        "DROP TRIGGER reject_recovery_audit ON auth_audit_outbox"
                    )
                fixed = recover(
                    jid,
                    evidence,
                    repair=True,
                    store=self.dep.store,
                    key=self.dep.worker_key,
                )
                self.assertTrue(fixed["changed"])
                self.assertTrue(all(n == 0 for n in self.slots()))
                self.assertEqual(
                    self.dep.rows("document_jobs")[0]["error_code"],
                    "render_content_overflow",
                )
                postings = len(self.dep.rows("auth_usage_postings"))
                self.assertFalse(
                    recover(
                        jid,
                        evidence,
                        repair=True,
                        store=self.dep.store,
                        key=self.dep.worker_key,
                    )["changed"]
                )
                self.assertEqual(len(self.dep.rows("auth_usage_postings")), postings)

        finally:
            server.shutdown()
            server.server_close()
            thread.join(5)

    def test_audit_failure_preserves_hold_then_signed_spool_recovers_once(self):
        from apps.api.workers.authority import WorkerAuthority

        with self.dep.http() as c:
            trace, jid = self.prepare_oversized_table(c)
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "CREATE FUNCTION reject_overflow_audit() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.payload->'details'->>'transition'='stopped_reconciled' THEN RAISE EXCEPTION 'test audit unavailable'; END IF; RETURN NEW; END $$; CREATE TRIGGER reject_overflow_audit BEFORE INSERT ON auth_audit_outbox FOR EACH ROW EXECUTE FUNCTION reject_overflow_audit()",
                    prepare=False,
                )
            self.worker().run_once()
            self.assertTrue(any(n == 1 for n in self.slots()))
            self.assertEqual(self.dep.rows("document_jobs")[0]["state"], "rendering")
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "DROP TRIGGER reject_overflow_audit ON auth_audit_outbox"
                )
            authority = WorkerAuthority(self.dep.store, self.dep.worker_key)
            authority.reconcile()
            self.assertTrue(all(n == 0 for n in self.slots()))
            self.assertEqual(
                self.dep.rows("document_jobs")[0]["error_code"],
                "render_content_overflow",
            )
            posts = len(self.dep.rows("auth_usage_postings"))
            authority.reconcile()
            self.assertEqual(len(self.dep.rows("auth_usage_postings")), posts)

    def test_upload_passport_start_to_real_p01_download_without_modeling_or_session(self):
        """The user's demo -> start -> Documents path, with actual Chromium bytes."""
        import io
        import zipfile
        from apps.api.session_store import SESSION_COOKIE_NAME
        from tests.integration.test_pgv_passport_sources import PassportSourcesTests

        with self.dep.http() as c:
            # Reuse the exact HTTP upload/stops/capture scenario; no record seeding.
            run, capture = PassportSourcesTests.capture(self, c)
            listed = c.get(f"/v1/documentation/runs/{run}/passport-sources").json()
            self.assertEqual(len(listed["snapshots"]), 1)
            self.assertFalse(listed["checkpoints"])
            source = listed["snapshots"][0]
            self.assertEqual(source["passport"], capture["passport"])
            c.cookies.delete(SESSION_COOKIE_NAME)
            with patch("apps.api.routers.session.calculate_ts_passport", side_effect=AssertionError("science on print")):
                created = D.post(c, f"/v1/documentation/runs/{run}/passport-documents",
                    json={"mode":"single", "snapshot_refs":[source["snapshot_ref"]], "profile_id":"a4-portrait"})
                self.assertEqual(created.status_code, 202, created.text)
                report = self.worker().run_once()
                self.assertEqual(report["ready"], 1, (report, self.dep.rows("auth_worker_jobs")))
            job = next(row for row in self.dep.rows("document_jobs") if row["job_id"] == created.json()["job"]["job_id"])
            downloaded = c.get(f'/v1/documentation/renditions/{job["rendition_id"]}/content')
            self.assertEqual(downloaded.status_code, 200)
            if downloaded.content.startswith(b"PK"):
                with zipfile.ZipFile(io.BytesIO(downloaded.content)) as archive:
                    self.assertIsNone(archive.testzip())
                    pages = [archive.read(name) for name in archive.namelist() if name.endswith(".png")]
                    self.assertTrue(pages)
                    self.assertTrue(all(page.startswith(b"\x89PNG\r\n\x1a\n") for page in pages))
                    proof_dir = os.environ.get("CISSTAT_PASSPORT_EXAMPLE_DIR")
                    if proof_dir:
                        Path(proof_dir).mkdir(parents=True, exist_ok=True)
                        (Path(proof_dir) / "passport-start-pages.zip").write_bytes(downloaded.content)
                        (Path(proof_dir) / "passport-start-page-1.png").write_bytes(pages[0])
            else:
                self.assertTrue(downloaded.content.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertTrue(all(n == 0 for n in self.slots()))
            saved = c.get(f"/v1/documentation/runs/{run}/print-documents")
            self.assertEqual(saved.status_code, 200, saved.text)
            self.assertEqual(saved.json()["documents"][0]["print_kind"], "P01")
            # Reopen/retry uses the exact same saved revision/job, without another admission.
            replay = D.post(c, f"/v1/documentation/runs/{run}/passport-documents",
                json={"mode":"single", "snapshot_refs":[source["snapshot_ref"]], "profile_id":"a4-portrait"})
            self.assertEqual(replay.status_code, 202, replay.text)
            self.assertEqual(replay.json()["job"]["job_id"], job["job_id"])
            self.assertEqual(len(self.dep.rows("auth_worker_jobs")), 1)
