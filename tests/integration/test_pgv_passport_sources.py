"""Upload passport -> durable picker -> P01; no modeling handoff prerequisite.

Uses the real required-mode HTTP/PG/AuthSession harness. No seeding of passport
artifacts/rs records; the legacy test suppresses only the new indexing delivery.
"""
import os
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from tests.integration import test_pgv_png_fix as png

D = png.Deployment

ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(os.environ.get("CISSTAT_AUTH_TEST_DSN"), "disposable PG required")
class PassportSourcesTests(unittest.TestCase):
    def setUp(self):
        self.fixture = png.FreshUploadPngTests("test_full_slot_is_explicit_429_and_no_second_job")
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.dep = self.fixture.dep

    def capture(self, client, legacy=False):
        D.login(client, "pgv-png-owner")
        data = (ROOT / "tests/fixtures/svis11_1/forecast_monitor_synthetic_n150.csv").read_bytes()
        uploaded = client.post("/v1/internal/upload",
            data={"demo_id": "forecast_monitor_n150", "demo_version": "1"},
            files={"file": ("forecast_monitor_synthetic_n150.csv", data, "text/csv")},
            headers={"Origin": "https://datasetup.ru", "X-CSRF-Token": D.csrf(client)})
        self.assertEqual(uploaded.status_code, 200, uploaded.text)
        for path, body in [("target-column", {"column": "value"}),
                           ("date-column", {"column": "date", "confirmed": True})]:
            response = D.post(client, "/v1/session/" + path, json=body)
            self.assertEqual(response.status_code, 200, response.text)
        # The user's Upload stops; these GETs must not be required for indexing.
        for path in ["dataset", "dataset/structure-detection", "dataset/stats",
                     "dataset/timeseries?column=value&date_column=date",
                     "dataset/distribution?column=value"]:
            self.assertEqual(client.get("/v1/session/" + path).status_code, 200)
        if legacy:
            with patch("apps.api.passport_checkpoints.ensure_passport_artifact_record", return_value=None):
                captured = D.post(client, "/v1/session/dataset/passport/start")
        else:
            captured = D.post(client, "/v1/session/dataset/passport/start")
        self.assertEqual(captured.status_code, 200, captured.text)
        trace = client.get("/v1/progress/trace").json()
        return trace["run_id"], captured.json()

    def sources(self, client, run):
        response = client.get(f"/v1/documentation/runs/{run}/passport-sources")
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def recover(self, client, run):
        return D.post(client, f"/v1/documentation/runs/{run}/passport-sources/recover", json={})

    def test_start_is_printable_before_any_modeling_checkpoint(self):
        with self.dep.http() as c:
            run, capture = self.capture(c)
            before = self.dep.rows("report_snapshots")
            listed = self.sources(c, run)
            self.assertEqual(len(listed["snapshots"]), 1, listed)
            self.assertFalse(listed["checkpoints"])
            source = listed["snapshots"][0]
            self.assertEqual(source["content_status"], "present")
            self.assertEqual(source["session_snapshot_id"], capture["snapshot_id"])
            self.assertEqual(datetime.fromisoformat(source["captured_at"]), datetime.fromisoformat(capture["captured_at"]))
            self.assertEqual(source["data_revision"], 0)
            self.assertEqual(source["passport"], capture["passport"])
            self.assertEqual(self.dep.rows("report_snapshots"), before, "GET wrote state")
            queued = D.post(c, f"/v1/documentation/runs/{run}/passport-documents",
                json={"mode": "single", "snapshot_refs": [source["snapshot_ref"]], "profile_id": "a4-portrait"})
            self.assertEqual(queued.status_code, 202, queued.text)
            self.fixture.cancel(c, queued.json()["job"]["job_id"])

    def test_legacy_recovery_without_research_session_or_science_is_idempotent(self):
        from apps.api.session_store import SESSION_COOKIE_NAME
        with self.dep.http() as c:
            run, capture = self.capture(c, legacy=True)
            self.assertFalse(self.sources(c, run)["snapshots"])
            artifacts = self.dep.rows("research_artifacts")
            sessions = self.dep.rows("analysis_sessions")
            c.cookies.delete(SESSION_COOKIE_NAME)
            with patch("apps.api.routers.session.calculate_ts_passport", side_effect=AssertionError("science on recovery")), \
                 patch("apps.api.session_store.get_session_store", side_effect=AssertionError("session on recovery")):
                recovered = self.recover(c, run)
                self.assertEqual(recovered.status_code, 200, recovered.text)
                self.assertEqual(recovered.json()["created"], 1)
                listed = self.sources(c, run)
                repeated = self.recover(c, run)
                self.assertEqual(repeated.status_code, 200, repeated.text)
                self.assertEqual(repeated.json()["created"], 0)
                self.assertEqual(self.sources(c, run), listed)
            self.assertEqual(listed["snapshots"][0]["passport"], capture["passport"])
            self.assertEqual(artifacts, self.dep.rows("research_artifacts"))
            self.assertEqual(sessions, self.dep.rows("analysis_sessions"))
            self.assertFalse(self.dep.rows("document_jobs"))
            self.assertFalse(self.dep.rows("auth_worker_jobs"))

    def test_foreign_and_missing_recovery_are_uniform_404_before_storage(self):
        with self.dep.http() as c:
            run, _ = self.capture(c)
            self.dep.personal_user("passport-foreign")
            D.login(c, "passport-foreign")
            with patch("apps.api.artifact_store.PostgresArtifactRegistry.list_artifacts", side_effect=AssertionError("foreign storage read")):
                foreign = self.recover(c, run)
                missing = self.recover(c, "RUN-not-there")
            self.assertEqual(foreign.status_code, 404, foreign.text)
            self.assertEqual(missing.status_code, 404, missing.text)
            self.assertEqual(foreign.json()["code"], missing.json()["code"])
            self.assertEqual(foreign.json()["message"], missing.json()["message"])

    def test_corrupt_legacy_artifact_is_not_recreated_from_session(self):
        from apps.api.artifact_store import get_artifact_object_store
        with self.dep.http() as c:
            run, _ = self.capture(c, legacy=True)
            artifact = next(a for a in self.dep.rows("research_artifacts") if a["kind"] == "passport")
            store = get_artifact_object_store()
            with patch.object(store, "read_bytes", side_effect=FileNotFoundError("test-only")):
                recovered = self.recover(c, run)
            self.assertEqual(recovered.status_code, 200, recovered.text)
            self.assertEqual(recovered.json()["created"], 0)
            self.assertEqual(len(recovered.json()["skipped"]), 1)
            self.assertFalse(self.sources(c, run)["snapshots"])

    def test_handoff_reuses_same_physical_source_and_existing_print(self):
        with self.dep.http() as c:
            run, _ = self.capture(c)
            before = self.sources(c, run)
            self.assertEqual(len(before["snapshots"]), 1)
            entry = D.post(c, "/v1/session/dataset/passport/modeling_entry")
            self.assertEqual(entry.status_code, 200, entry.text)
            self.assertTrue(entry.json()["reused_snapshot"])
            after = self.sources(c, run)
            self.assertEqual(after["snapshots"], before["snapshots"])

    def test_recovery_storage_failure_is_explicit_and_retry_keeps_original_bytes(self):
        with self.dep.http() as c:
            run, capture = self.capture(c, legacy=True)
            before = self.dep.rows("research_artifacts")
            with patch("apps.api.passport_checkpoints.ensure_passport_snapshot_record", side_effect=RuntimeError("test store down")):
                failed = self.recover(c, run)
            self.assertEqual(failed.status_code, 503, failed.text)
            self.assertEqual(failed.json()["code"], "passport_sources_unavailable")
            self.assertFalse(self.sources(c, run)["snapshots"])
            accepted = self.recover(c, run)
            self.assertEqual(accepted.status_code, 200, accepted.text)
            self.assertEqual(accepted.json()["created"], 1)
            self.assertEqual(self.sources(c, run)["snapshots"][0]["passport"], capture["passport"])
            self.assertEqual(self.dep.rows("research_artifacts"), before)

    def test_recovery_requires_csrf_before_creating_any_source(self):
        with self.dep.http() as c:
            run, _ = self.capture(c, legacy=True)
            failed = D.post(c, f"/v1/documentation/runs/{run}/passport-sources/recover", json={}, csrf=False)
            self.assertEqual(failed.status_code, 403, failed.text)
            self.assertFalse(self.sources(c, run)["snapshots"])

    def test_competing_recoveries_create_exactly_one_source(self):
        from concurrent.futures import ThreadPoolExecutor
        with self.dep.http() as c:
            run, _ = self.capture(c, legacy=True)
            with ThreadPoolExecutor(max_workers=2) as pool:
                responses = list(pool.map(lambda _: self.recover(c, run), range(2)))
            self.assertEqual([r.status_code for r in responses], [200, 200], [r.text for r in responses])
            self.assertEqual(sum(r.json()["created"] for r in responses), 1)
            self.assertEqual(len(self.sources(c, run)["snapshots"]), 1)
