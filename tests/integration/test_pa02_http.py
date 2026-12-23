"""PA-02 native PostgreSQL HTTP: the two user-read GET routes on real data.

The HTTP layer must be a thin reviewed surface over PA-01: same wire, same
uniform denials, no-store on every response, the science pointer cookie is
read as a raw hint (never provisioning) and account/tenant scoping always
comes from the server session. DSN is disposable; missing DSN is not a PASS.
"""
import os
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from apps.api.authentication.sessions import token_digest
from apps.api.personal_account import contracts as pc
from apps.api.research_runs import PostgresResearchRunStore, ResearchRun
from tests.integration.test_auth04_sessions import ORIGIN
from tests.integration import test_auth15_demo as demo_fixture
from tests.integration.test_pa01_readers import Pa01Fixture

DSN = os.environ.get("CISSTAT_AUTH_TEST_DSN")
AUTH_COOKIE = "__Host-cisstat_auth"
POINTER_COOKIE = "cisstat_session_id"


def build_app(store, run_store, *, override_service=None, auth_session_service=None):
    """Test assembly: router + app.state wiring, no production lifespan."""
    from apps.api.routers import personal_account

    app = FastAPI()
    app.state.auth_access_store = store
    if override_service is not None:
        app.state.personal_account_read_service = override_service
    if auth_session_service is not None:
        # SessionHTTPTests precedent: the fixture-clock session service is the
        # reviewed app.state wiring (production sets the same state attributes).
        app.state.auth_session_service = auth_session_service
    app.include_router(personal_account.router, prefix="/v1/personal-account")
    return app


@unittest.skipUnless(DSN, "Mandatory PA-02 runner requires disposable PostgreSQL")
class Pa02HttpTests(Pa01Fixture):
    def setUp(self):
        super().setUp()
        # SessionHTTPTests precedent: the browser origin policy is part of the
        # reviewed surface; the fixture chain itself is store-level only.
        self.http_env = patch.dict(
            os.environ,
            {
                "CISSTAT_AUTH_ALLOWED_ORIGINS": ORIGIN,
                "CISSTAT_AUTH_CSRF_KEY": "pa02-test-only-key-" + "z" * 32,
            },
        )
        self.http_env.start()
        self.addCleanup(self.http_env.stop)
        self.foreign = self.other_account
        self.runs = [
            self.seed_run(minutes_ago=1, suffix="active"),
            self.seed_run(minutes_ago=2, suffix="done", status="completed"),
        ]
        self.foreign_run = self.seed_run(
            account=self.foreign, minutes_ago=1, suffix="foreign"
        )
        self.app = build_app(
            self.store,
            self.run_store,
            override_service=self.reader,
            auth_session_service=self.service,
        )
        self.client = TestClient(self.app, base_url=ORIGIN)

    def fill(self, count):
        for index in range(count):
            self.seed_run(minutes_ago=10 + index, suffix=f"fill-{index}")

    def session_snapshot(self):
        """Order-stable snapshot: the AUTH-03 touch UPDATE rewrites rows, so
        unordered SELECT * changes physical order between reads."""
        with self.store.transaction(readonly=True) as tx:
            return tx.connection.execute(
                "SELECT * FROM auth_sessions ORDER BY session_id"
            ).fetchall()

    def auth_client(self, token):
        client = TestClient(self.app, base_url=ORIGIN)
        client.cookies.set(AUTH_COOKIE, token, domain="standalone.example", path="/")
        return client

    def test_overview_http_matches_service_wire_and_hides_credentials(self):
        session_row = next(
            r
            for r in self.rows("auth_sessions")
            if r["token_hash"] == token_digest(self.token)
        )
        before = self.session_snapshot()
        client = self.auth_client(self.token)
        response = client.get(
            "/v1/personal-account/overview", headers={"Origin": ORIGIN}
        )
        after = self.session_snapshot()
        self.assertEqual(before, after, "GET must not touch the session row")
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["schema_version"], pc.OVERVIEW_SCHEMA_VERSION)
        self.assertEqual(body["context"]["account_id"], str(self.account.account_id))
        self.assertEqual(body["session"]["session_id"], str(session_row["session_id"]))
        direct = self.reader.overview(self.token, ORIGIN)
        self.assertEqual(body, direct)
        raw = response.text
        for leaked in (self.token, "__Host-cisstat_csrf", "token_hash", "password_hash"):
            self.assertNotIn(leaked, raw)
        self.assertEqual(response.headers["cache-control"], "private, no-store")

    def test_overview_denials_are_uniform_and_fail_closed(self):
        response = self.client.get(
            "/v1/personal-account/overview", headers={"Origin": ORIGIN}
        )
        self.assertEqual(response.status_code, 401, response.text)
        self.assertEqual(response.json()["detail"]["code"], "authentication_required")
        client = self.auth_client(self.token)
        for headers in ({"x-api-key": "sk-foreign"}, {"authorization": "Bearer x"}):
            response = client.get(
                "/v1/personal-account/overview",
                headers={"Origin": ORIGIN, **headers},
            )
            self.assertEqual(response.status_code, 401, response.text)
            self.assertEqual(response.json()["detail"]["code"], "invalid_credential")
        response = client.get(
            "/v1/personal-account/overview", headers={"Origin": "https://evil.example"}
        )
        self.assertEqual(response.status_code, 403, response.text)
        self.assertEqual(response.json()["detail"]["code"], "csrf_invalid")

    def test_runs_default_wiring_uses_access_store_and_run_factory(self):
        with patch("apps.api.research_runs.get_research_run_store") as factory:
            factory.return_value = self.run_store
            app = build_app(self.store, self.run_store)
            self.assertFalse(
                hasattr(app.state, "personal_account_read_service"),
                "the default wiring must not preinstall an override",
            )
            client = TestClient(app, base_url=ORIGIN)
            client.cookies.set(AUTH_COOKIE, self.token, domain="standalone.example", path="/")
            response = client.get(
                "/v1/personal-account/runs?limit=1", headers={"Origin": ORIGIN}
            )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["schema_version"], pc.RUNS_SCHEMA_VERSION)
        self.assertEqual(len(body["rows"]), 1)
        factory.assert_called_once_with()

    def test_runs_http_pagination_is_bounded_and_uniform_on_bad_input(self):
        client = self.auth_client(self.token)
        self.fill(23)
        page1 = client.get(
            "/v1/personal-account/runs?limit=20", headers={"Origin": ORIGIN}
        )
        self.assertEqual(page1.status_code, 200, page1.text)
        body1 = page1.json()
        self.assertEqual(len(body1["rows"]), 20)
        self.assertIsNotNone(body1["next_cursor"])
        page2 = client.get(
            "/v1/personal-account/runs?limit=20&cursor=" + body1["next_cursor"],
            headers={"Origin": ORIGIN},
        )
        self.assertEqual(page2.status_code, 200, page2.text)
        body2 = page2.json()
        ids1 = {r["run_id"] for r in body1["rows"]}
        ids2 = {r["run_id"] for r in body2["rows"]}
        self.assertFalse(ids1 & ids2)
        self.assertIsNone(body2["next_cursor"])
        for query in ("limit=51", "limit=0", "limit=-3", "limit=abc", "limit=", "cursor=junk", "status=bogus"):
            response = client.get(
                f"/v1/personal-account/runs?{query}", headers={"Origin": ORIGIN}
            )
            self.assertEqual(response.status_code, 404, f"{query}: {response.text}")
            self.assertEqual(response.json()["detail"]["code"], "invalid_request")

    def test_runs_http_stays_account_scoped_and_never_unbounded(self):
        client = self.auth_client(self.token)
        response = client.get("/v1/personal-account/runs", headers={"Origin": ORIGIN})
        body = response.json()
        ids = [row["run_id"] for row in body["rows"]]
        self.assertIn(self.runs[0].run_id, ids)
        self.assertNotIn(self.foreign_run.run_id, ids)
        member = self.auth_client(self.member_token)
        member_body = member.get(
            "/v1/personal-account/runs", headers={"Origin": ORIGIN}
        ).json()
        self.assertIn(self.runs[0].run_id, [row["run_id"] for row in member_body["rows"]])
        self.assertNotIn(self.foreign_run.run_id, [row["run_id"] for row in member_body["rows"]])

    def test_runs_member_projection_over_http_hides_shared_funding_detail(self):
        client = self.auth_client(self.member_token)
        response = client.get(
            "/v1/personal-account/overview", headers={"Origin": ORIGIN}
        )
        self.assertEqual(response.status_code, 200, response.text)
        raw = response.text
        for leaked in ("lot_id", "origin_ref", "sponsor", "wallet_id", "limit_units"):
            self.assertNotIn(leaked, raw)

    def test_science_pointer_cookie_is_a_read_only_hint(self):
        client = self.auth_client(self.token)
        client.cookies.set(
            POINTER_COOKIE, self.runs[0].session_id, domain="standalone.example", path="/"
        )
        with patch(
            "apps.api.session_store.get_session_store", side_effect=AssertionError(
                "GET must never provision or read the science session store"
            )
        ):
            response = client.get("/v1/personal-account/runs", headers={"Origin": ORIGIN})
        self.assertEqual(response.status_code, 200, response.text)
        row = next(
            r
            for r in response.json()["rows"]
            if r["run_id"] == self.runs[0].run_id
        )
        actions = {a["action"]: a for a in row["availability"]}
        self.assertEqual(actions["open"]["state"], "allowed")

    def test_runs_no_side_effects_and_stable_order_over_http(self):
        client = self.auth_client(self.token)
        before = self.session_snapshot()
        objects = self.schema_objects()
        first = client.get("/v1/personal-account/runs?limit=50", headers={"Origin": ORIGIN})
        second = client.get("/v1/personal-account/runs?limit=50", headers={"Origin": ORIGIN})
        self.assertEqual(before, self.session_snapshot())
        self.assertEqual(objects, self.schema_objects())
        self.assertEqual(
            [r["run_id"] for r in first.json()["rows"]],
            [r["run_id"] for r in second.json()["rows"]],
        )

    def test_every_response_carries_no_store_family_headers(self):
        client = self.auth_client(self.token)
        for path in (
            "/v1/personal-account/overview",
            "/v1/personal-account/runs",
            "/v1/personal-account/runs?limit=999",
        ):
            response = client.get(path, headers={"Origin": ORIGIN})
            self.assertEqual(response.headers["cache-control"], "private, no-store", path)
            self.assertEqual(response.headers["pragma"], "no-cache", path)
            self.assertEqual(response.headers["x-content-type-options"], "nosniff", path)


@unittest.skipUnless(DSN, "Mandatory PA-02 runner requires disposable PostgreSQL")
class Pa02DemoHttpTests(demo_fixture.CampaignSQLTests):
    """Demo grant: current-session-only history driven by the pointer cookie."""

    def setUp(self):
        super().setUp()
        from apps.api.personal_account.readers import PersonalAccountReadService

        self.http_env = patch.dict(
            os.environ,
            {
                "CISSTAT_AUTH_ALLOWED_ORIGINS": ORIGIN,
                "CISSTAT_AUTH_CSRF_KEY": "pa02-test-only-key-" + "z" * 32,
            },
        )
        self.http_env.start()
        self.addCleanup(self.http_env.stop)
        self.run_store = PostgresResearchRunStore(DSN)
        self.run_store.get_run("pa02-demo-warm-up")
        self.reader = PersonalAccountReadService(
            self.store, run_store=self.run_store, clock=lambda: self.now
        )
        issued, _ = self.enter()
        self.token = issued.token
        grant = self.rows("auth_demo_grants")[0]
        account = next(
            r
            for r in self.rows("auth_accounts")
            if str(r["account_id"]) == str(grant["account_id"])
        )
        self.demo_account_id = str(account["account_id"])
        self.demo_tenant_id = str(account["tenant_id"])
        self.app = build_app(
            self.store,
            self.run_store,
            override_service=self.reader,
            auth_session_service=self.sessions,
        )
        self.client = TestClient(self.app, base_url=ORIGIN)
        self.client.cookies.set(AUTH_COOKIE, self.token, domain="standalone.example", path="/")

    def seed_demo_run(self, session_id="pa02-demo-browser", status="active"):
        run = ResearchRun(
            run_id=f"pa02-demo-{uuid4().hex[:10]}",
            session_id=session_id,
            dataset_name="demo-run.csv",
            target_column="value",
            created_at=self.now.isoformat(),
            last_active_at=self.now.isoformat(),
            status=status,
            owner_subject="demo-participant-pseudonym",
            tenant_id=self.demo_tenant_id,
            ownership="bound",
            owner_account_id=self.demo_account_id,
            ownership_version=1,
        )
        self.run_store.upsert_run(run)
        return run

    def test_demo_without_pointer_cookie_reports_honest_notice(self):
        run = self.seed_demo_run()
        response = self.client.get("/v1/personal-account/runs", headers={"Origin": ORIGIN})
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["history_mode"], "current_session_only")
        self.assertEqual(body["rows"], [])
        self.assertIn("history_not_included", body["notice"])
        self.assertIn("session_pointer_unknown", body["notice"])
        self.assertIsNone(body["next_cursor"])

    def test_demo_pointer_cookie_selects_current_session_rows_only(self):
        run = self.seed_demo_run(session_id="pa02-demo-browser")
        self.seed_demo_run(session_id="pa02-demo-other")
        client = TestClient(self.app, base_url=ORIGIN)
        client.cookies.set(AUTH_COOKIE, self.token, domain="standalone.example", path="/")
        client.cookies.set(
            POINTER_COOKIE, "pa02-demo-browser", domain="standalone.example", path="/"
        )
        response = client.get(
            "/v1/personal-account/runs?limit=1", headers={"Origin": ORIGIN}
        )
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual([row["run_id"] for row in body["rows"]], [run.run_id])
        actions = {a["action"]: a for a in body["rows"][0]["availability"]}
        self.assertEqual(actions["open"]["state"], "allowed")
        self.assertEqual(actions["restore"]["state"], "blocked")


if __name__ == "__main__":
    unittest.main()
