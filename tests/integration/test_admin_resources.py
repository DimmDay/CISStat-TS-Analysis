"""Real named-session/MFA, additive migration, quotas and atomic ledger on PG."""

import os
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import patch
from tests.integration import test_personal_demo_http as fixture
from tests.integration import test_pgv_png_fix as png
from apps.api.billing.unlimited_migrations import apply_migration, check_schema

D = fixture.Deployment
BASE = "/v1/admin/resources"


@unittest.skipUnless(
    os.environ.get("CISSTAT_AUTH_TEST_DSN"), "disposable PostgreSQL required"
)
class AdminResourceTests(unittest.TestCase):
    def setUp(self):
        png.reset_document_stores()
        self.fixture = fixture.PersonalDemoHTTPTests(
            "test_verified_email_starts_research_without_operator_provisioning"
        )
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.addCleanup(png.reset_document_stores)
        self.dep = self.fixture.dep
        with self.dep.store.transaction() as tx:
            apply_migration(tx.connection)

    def user(self, login="target", verified=True):
        identity, account = self.dep.personal_user(login, plan="starter")
        with self.dep.store.transaction() as tx:
            tx.identities.link_external(
                identity.subject_id,
                "resources-test",
                login,
                email=login + "@example.test",
                email_verified=verified,
            )
        return identity, account

    def lookup(self, c, /, **body):
        r = D.post(c, BASE + "/lookup", json=body)
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def view(self, c, aid):
        r = c.get(
            BASE + "/accounts/" + str(aid), headers={"Origin": fixture.STANDALONE}
        )
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def body(self, v, **changes):
        body = dict(
            expected_version=v["account"]["entitlement_version"],
            idempotency_key=uuid4().hex,
            api_period=v["api_period"],
            limits=v["limits"],
            concurrency=v["concurrency"],
            credit_micro_cu=0,
            reason="Test individual resources",
            expand_parent_budgets=False,
        )
        body.update(changes)
        return body

    def allocate(self, c, v, body=None, **changes):
        return D.post(
            c,
            BASE + "/accounts/" + v["account"]["account_id"] + "/allocations",
            json=body or self.body(v, **changes),
        )

    def raw_upload(self, c, rows=3):
        text = "date,value\n" + "".join(f"2020-01-{i+1:02d},{i}\n" for i in range(rows))
        return c.post(
            "/v1/internal/upload",
            files={"file": ("sample.csv", text, "text/csv")},
            headers={"Origin": fixture.STANDALONE, "X-CSRF-Token": D.csrf(c)},
        )

    def test_self_numeric_analysis_cap_enforced_without_trial_and_no_failed_charge(
        self,
    ):
        with self.dep.http() as c:
            self.dep.admin_client(c)
            aid = self.lookup(c, self=True)["accounts"][0]["account_id"]
            v = self.view(c, aid)
            r = self.allocate(
                c,
                v,
                limits={
                    "max_dataset_rows": 3,
                    "max_api_calls_per_month": 100,
                    "max_analyses_total": 2,
                },
            )
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(self.raw_upload(c, 4).status_code, 402)
            for _ in range(2):
                self.assertEqual(self.raw_upload(c).status_code, 200)
            self.assertEqual(self.raw_upload(c).status_code, 402)
            v = self.view(c, aid)
            b = next(b for b in v["budgets"] if b["metric"] == "analysis")
            self.assertEqual(b["spent"], "2")
            self.assertEqual(b["reserved"], "0")
            r = self.allocate(c, v, limits={**v["limits"], "max_analyses_total": 3})
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(self.raw_upload(c).status_code, 200)
            self.assertFalse(self.dep.rows("auth_wallet_lots"))

    def test_verified_email_credit_replay_conflict_cas_and_immutable_receipt(self):
        _, account = self.user()
        with self.dep.http() as c:
            self.dep.admin_client(c)
            a = self.lookup(c, email="TARGET@example.test")["accounts"][0]
            self.assertEqual(a["account_id"], str(account.account_id))
            v = self.view(c, a["account_id"])
            body = self.body(
                v,
                credit_micro_cu=1000001,
                concurrency=3,
                limits={
                    "max_dataset_rows": 123,
                    "max_api_calls_per_month": 456,
                    "max_analyses_total": 20,
                },
            )
            one = self.allocate(c, v, body)
            self.assertEqual(one.status_code, 200, one.text)
            two = self.allocate(c, v, body)
            self.assertEqual(two.json(), one.json())
            self.assertEqual(len(self.dep.rows("auth_wallet_lots")), 1)
            self.assertEqual(self.dep.rows("auth_wallet_lots")[0]["available"], 1000001)
            self.assertEqual(
                self.allocate(c, v, {**body, "credit_micro_cu": 2}).status_code, 409
            )
            self.assertEqual(
                self.allocate(
                    c, v, {**body, "idempotency_key": uuid4().hex}
                ).status_code,
                409,
            )
            after = self.view(c, a["account_id"])
            self.assertEqual(after["effective_limits"]["max_analyses_total"], 20)
            named = [
                x["payload"]
                for x in self.dep.rows("auth_audit_outbox")
                if x["payload"]["details"].get("command") == "admin_resource_allocation"
            ]
            self.assertEqual(len(named), 1)
            self.assertEqual(named[0]["actor_via"], "auth_session")
            with self.assertRaises(Exception):
                with self.dep.store.transaction() as tx:
                    tx.connection.execute("DELETE FROM auth_resource_commands")

    def test_unverified_ambiguous_email_and_owner_denied(self):
        self.user(verified=False)
        with self.dep.http() as c:
            self.dep.admin_client(c)
            self.assertEqual(
                D.post(
                    c, BASE + "/lookup", json={"email": "target@example.test"}
                ).status_code,
                404,
            )
            self.user("other")
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "UPDATE auth_external_identities SET email='other@example.test',email_verified=true WHERE issuer='resources-test'"
                )
            self.assertEqual(
                D.post(
                    c, BASE + "/lookup", json={"email": "other@example.test"}
                ).status_code,
                409,
            )
            D.login(c, "other")
            self.assertEqual(
                D.post(c, BASE + "/lookup", json={"self": True}).status_code, 403
            )

    def test_multiple_accounts_and_csrf(self):
        identity, account = self.user()
        with self.dep.store.transaction() as tx:
            tx.accounts.create(identity.subject_id, plan="starter")
        with self.dep.http() as c:
            self.dep.admin_client(c)
            accounts = self.lookup(c, email="target@example.test")["accounts"]
            self.assertEqual(len(accounts), 2)
            self.assertEqual(
                D.post(
                    c, BASE + "/lookup", json={"self": True}, csrf=False
                ).status_code,
                403,
            )
            self.assertEqual(
                {a["account_id"] for a in accounts},
                {
                    str(a["account_id"])
                    for a in self.dep.rows("auth_accounts")
                    if str(a["account_id"])
                    != self.lookup(c, self=True)["accounts"][0]["account_id"]
                },
            )

    def trial(self, c):
        letters = []
        with patch.dict(
            os.environ,
            {
                "CISSTAT_PERSONAL_DEMO_ENABLED": "1",
                "CISSTAT_AUTH_EMAIL_KEY": "test-only-email-key-0123456789abcdef0123456789",
            },
        ), patch(
            "apps.api.authentication.providers.email_delivery.SmtpEmailDelivery.from_env",
            return_value=SimpleNamespace(
                send=lambda to, subject, body: letters.append(body)
            ),
        ):
            r = D.post(
                c,
                "/v1/auth/email/start",
                json={"email": "trial@example.test", "purpose": "trial_login"},
            )
            self.assertEqual(r.status_code, 200, r.text)
            token = letters[-1].split("email_challenge=")[1].split("&")[0]
            r = D.post(c, "/v1/auth/email/consume", json={"token": token})
            self.assertEqual(r.status_code, 200, r.text)
        return self.dep.rows("auth_personal_trials")[0]

    def test_exhausted_personal_trial_10_to_20_and_future_api(self):
        with self.dep.http() as c:
            trial = self.trial(c)
            for _ in range(10):
                self.assertEqual(self.raw_upload(c).status_code, 200)
            self.assertEqual(self.raw_upload(c).status_code, 402)
            self.dep.admin_client(c)
            v = self.view(c, trial["account_id"])
            # Date-independent future-month coverage, even if a trial ends this month.
            from apps.api.billing.policy import BudgetPolicy

            with self.dep.store.transaction() as tx:
                grant = tx.connection.execute(
                    "SELECT scope_id FROM auth_budget_scopes WHERE account_id=%s AND kind='grant'",
                    (trial["account_id"],),
                ).fetchone()["scope_id"]
                sponsor = tx.connection.execute(
                    "SELECT scope_id FROM auth_budget_scopes WHERE kind='sponsor'"
                ).fetchone()["scope_id"]
            future = (
                datetime.now(timezone.utc).replace(day=28) + timedelta(days=4)
            ).strftime("%Y-%m")
            policy = BudgetPolicy(self.dep.store)
            for sid in (grant, sponsor):
                with self.dep.store.transaction() as tx:
                    existing = tx.connection.execute(
                        "SELECT version FROM auth_resource_budgets WHERE scope_id=%s AND metric='api' AND period=%s",
                        (sid, future),
                    ).fetchone()
                if not existing:
                    policy.set_budget(
                        sid,
                        "api",
                        period=future,
                        limit_units=1000,
                        reason="future fixture",
                    )
            r = self.allocate(
                c,
                v,
                limits={
                    "max_dataset_rows": 100000,
                    "max_api_calls_per_month": 2500,
                    "max_analyses_total": 20,
                },
                expand_parent_budgets=True,
            )
            self.assertEqual(r.status_code, 200, r.text)
            view = self.view(c, trial["account_id"])
            own = [b for b in view["budgets"] if b["scope_kind"] == "grant"]
            self.assertEqual(
                next(b["spent"] for b in own if b["metric"] == "analysis"), "10"
            )
            self.assertTrue(
                all(b["limit_units"] == "2500" for b in own if b["metric"] == "api")
            )
            # Named personal email login without consuming another initial grant.
            from apps.api.authentication.sessions import SessionService

            subject = trial["subject_id"]
            SessionService(self.dep.store).set_password(
                subject, "trial-return", fixture.H.PASS
            )
            D.login(c, "trial-return")
            self.assertEqual(self.raw_upload(c).status_code, 200)
            self.assertEqual(len(self.dep.rows("auth_personal_trials")), 1)

    def test_parent_expansion_explicit_and_below_usage_rejected(self):
        with self.dep.http() as c:
            trial = self.trial(c)
            self.assertEqual(self.raw_upload(c).status_code, 200)
            self.dep.admin_client(c)
            v = self.view(c, trial["account_id"])
            original = self.dep.rows("auth_resource_budgets")
            r = self.allocate(c, v, concurrency=3)
            self.assertEqual(r.status_code, 409, r.text)
            self.assertEqual(self.dep.rows("auth_resource_budgets"), original)
            r = self.allocate(c, v, concurrency=3, expand_parent_budgets=True)
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(
                next(
                    b["limit_units"]
                    for b in self.view(c, trial["account_id"])["budgets"]
                    if b["scope_kind"] == "sponsor" and b["metric"] == "concurrency"
                ),
                "3",
            )
            v = self.view(c, trial["account_id"])
            self.assertEqual(
                self.allocate(
                    c, v, limits={**v["limits"], "max_analyses_total": 0}
                ).status_code,
                409,
            )

    def test_audit_failure_rolls_back_caps_budgets_credit_and_command(self):
        _, account = self.user()
        with self.dep.http() as c:
            self.dep.admin_client(c)
            v = self.view(c, account.account_id)
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "CREATE FUNCTION reject_resource_audit() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.payload->'details'->>'command'='admin_resource_allocation' THEN RAISE EXCEPTION 'test audit unavailable'; END IF; RETURN NEW; END $$; CREATE TRIGGER reject_resource_audit BEFORE INSERT ON auth_audit_outbox FOR EACH ROW EXECUTE FUNCTION reject_resource_audit()",
                    prepare=False,
                )
            r = self.allocate(c, v, credit_micro_cu=5)
            self.assertEqual(r.status_code, 503, r.text)
            self.assertEqual(self.view(c, account.account_id), v)
            for table in [
                "auth_resource_commands",
                "auth_wallet_lots",
                "auth_account_resource_limits",
            ]:
                self.assertFalse(self.dep.rows(table))

    def test_stale_mfa_expired_account_and_locked_wallet(self):
        _, account = self.user()
        with self.dep.http() as c:
            self.dep.admin_client(c)
            v = self.view(c, account.account_id)
            from apps.api.billing.resource_admin import ResourceAdminService
            import apps.api.main as main

            main.app.state.auth_resource_admin_service = ResourceAdminService(
                self.dep.store,
                clock=lambda: datetime.now(timezone.utc) + timedelta(minutes=6),
            )
            try:
                self.assertEqual(self.allocate(c, v).status_code, 403)
            finally:
                del main.app.state.auth_resource_admin_service
            wallet = self.dep.wallet(account.account_id)
            row = self.dep.rows("auth_wallets")[0]
            wallet.set_status(
                row["wallet_id"],
                expected_version=row["version"],
                status="locked",
                reason="test",
            )
            self.assertEqual(self.allocate(c, v, credit_micro_cu=1).status_code, 403)
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "UPDATE auth_accounts SET plan_expires_at=now()-interval '1s',entitlement_version=entitlement_version+1 WHERE account_id=%s",
                    (account.account_id,),
                )
            self.assertFalse(self.view(c, account.account_id)["can_allocate"])
            self.assertEqual(self.allocate(c, v).status_code, 403)

    def test_additive_schema_idempotence_and_checksum_fail_closed(self):
        with self.dep.store.transaction() as tx:
            self.assertFalse(apply_migration(tx.connection))
            check_schema(tx.connection)
            tx.connection.execute(
                "UPDATE auth_schema_versions SET checksum=%s WHERE version='0038_admin_resources'",
                ("0" * 64,),
            )
        with self.dep.http() as c:
            self.dep.admin_client(c)
            r = D.post(c, BASE + "/lookup", json={"self": True})
            self.assertEqual(r.status_code, 503, r.text)

    def test_anonymous_and_admin_api_key_cannot_manage_resources(self):
        with self.dep.http() as c:
            r = D.post(c, BASE + "/lookup", json={"self": True})
            self.assertEqual(r.status_code, 401)
            self.dep.admin_client(c)
            issued = D.post(
                c,
                "/v1/api-keys",
                json={
                    "label": "resource boundary",
                    "scopes": ["api.read"],
                    "expires_in_days": 1,
                },
            )
            self.assertEqual(issued.status_code, 201)
            secret = issued.json()["secret"]
            c.cookies.clear()
            denied = c.post(
                BASE + "/lookup",
                json={"self": True},
                headers={"X-API-Key": secret, "Origin": fixture.STANDALONE},
            )
            self.assertEqual(denied.status_code, 403)

    def test_ordinary_verified_user_upload_obeys_assigned_limits(self):
        _, account = self.user()
        with self.dep.http() as c:
            self.dep.admin_client(c)
            v = self.view(c, account.account_id)
            r = self.allocate(
                c,
                v,
                limits={
                    "max_dataset_rows": 3,
                    "max_api_calls_per_month": 100,
                    "max_analyses_total": 1,
                },
            )
            self.assertEqual(r.status_code, 200, r.text)
            D.login(c, "target")
            self.assertEqual(self.raw_upload(c, 4).status_code, 402)
            self.assertEqual(self.raw_upload(c).status_code, 200)
            self.assertEqual(self.raw_upload(c).status_code, 402)
            analysis = [
                b
                for b in self.dep.rows("auth_resource_budgets")
                if b["scope_id"] == account.account_id and b["metric"] == "analysis"
            ]
            self.assertEqual(analysis[0]["spent"], 1)

    def test_concurrent_duplicate_credit_issues_once(self):
        from concurrent.futures import ThreadPoolExecutor

        _, account = self.user()
        with self.dep.http() as c:
            self.dep.admin_client(c)
            v = self.view(c, account.account_id)
            body = self.body(v, credit_micro_cu=5)
            # HTTP already proved transport/auth; concurrent service calls use the same named session.
            from apps.api.billing.resource_admin import ResourceAdminService
            from apps.api.billing.resource_contract import Allocation

            token = c.cookies.get("__Host-cisstat_auth")
            if not token:
                token = next(
                    value for key, value in c.cookies.items() if "session" in key
                )
            svc = ResourceAdminService(self.dep.store)
            with ThreadPoolExecutor(2) as pool:
                results = list(
                    pool.map(
                        lambda _: svc.allocate(
                            token,
                            fixture.STANDALONE,
                            account.account_id,
                            Allocation(**body),
                        ),
                        range(2),
                    )
                )
            self.assertEqual(results[0], results[1])
            self.assertEqual(len(self.dep.rows("auth_wallet_lots")), 1)
            self.assertEqual(len(self.dep.rows("auth_resource_commands")), 1)

    def test_uncertain_png_hold_preserved_and_new_slot_usable(self):
        with self.dep.http() as c:
            self.dep.admin_client(c)
            aid = self.lookup(c, self=True)["accounts"][0]["account_id"]
            D.upload(c)
            D.post(
                c, "/v1/session/date-column", json={"column": "date", "confirmed": True}
            )
            shown = c.get("/v1/session/dataset")
            self.assertEqual(shown.status_code, 200, shown.text)
            shown_context = shown.headers["X-Visual-Context-Id"]
            trace = c.get("/v1/progress/trace").json()
            export = lambda view: D.post(
                c,
                f"/v1/documentation/runs/{trace['run_id']}/visuals",
                json={"view_id": view, "expected_context_id": shown_context},
            )
            first = export("upload.overview.tech_table")
            self.assertEqual(first.status_code, 202, first.text)
            from apps.api.workers.authority import WorkerAuthority

            worker = WorkerAuthority(self.dep.store, self.dep.worker_key)
            row = self.dep.rows("auth_worker_jobs")[0]
            claimed = worker.claim(row["worker_id"])
            worker.uncertain(row["worker_id"], expected_fence=claimed.fence)
            held = self.dep.rows("auth_reservations")
            self.assertEqual(export("upload.quality.teaser").status_code, 429)
            v = self.view(c, aid)
            r = self.allocate(c, v, concurrency=3)
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(self.dep.rows("auth_reservations"), held)
            self.assertEqual(self.dep.rows("auth_worker_jobs")[0]["state"], "uncertain")
            second = export("upload.quality.teaser")
            self.assertEqual(second.status_code, 202, second.text)

    def held_admin(self, c):
        """Two real uncertain workers and their reservation/posting history."""
        from apps.api.workers.authority import WorkerAuthority

        self.dep.admin_client(c)
        aid = self.lookup(c, self=True)["accounts"][0]["account_id"]
        D.upload(c)
        D.post(c, "/v1/session/date-column", json={"column": "date", "confirmed": True})
        # Date confirmation changes the scientific context. Bind the real
        # displayed overview response, not an unrelated later trace/latest.
        shown = c.get("/v1/session/dataset")
        self.assertEqual(shown.status_code, 200, shown.text)
        shown_context = shown.headers["X-Visual-Context-Id"]
        trace = c.get("/v1/progress/trace").json()
        def export(view):
            return D.post(c, f"/v1/documentation/runs/{trace['run_id']}/visuals",
                          json={"view_id": view, "expected_context_id": shown_context})
        # Explicit named allocation before worker admission; no raw counter edits.
        r = self.allocate(c, self.view(c, aid), concurrency=2)
        self.assertEqual(r.status_code, 200, r.text)
        authority = WorkerAuthority(self.dep.store, self.dep.worker_key)
        for view in ("upload.overview.tech_table", "upload.quality.teaser"):
            accepted = export(view)
            self.assertEqual(accepted.status_code, 202, accepted.text)
            row = next(j for j in self.dep.rows("auth_worker_jobs")
                       if j["external_id"] == accepted.json()["job"]["job_id"])
            claimed = authority.claim(row["worker_id"])
            authority.uncertain(row["worker_id"], expected_fence=claimed.fence)
        self.assertEqual(export("upload.overview.preview").status_code, 429)
        return aid, export

    def test_internal_two_uncertain_holds_raise_2_to_25_and_persist(self):
        with self.dep.http() as c:
            aid, export = self.held_admin(c)
            before = {name: self.dep.rows(name) for name in (
                "auth_worker_jobs", "auth_reservations", "auth_usage_postings")}
            r = self.allocate(c, self.view(c, aid), concurrency=25)
            self.assertEqual(r.status_code, 200, r.text)
            v = self.view(c, aid)
            b = next(b for b in v["budgets"] if b["metric"] == "concurrency")
            self.assertEqual((v["concurrency"], b["limit_units"], b["reserved"], b["available"]),
                             (25, "25", "2", "23"))
            for name, rows in before.items():
                self.assertEqual(self.dep.rows(name), rows)
            self.assertEqual(export("upload.overview.preview").status_code, 202)
            self.assertEqual(self.view(c, aid)["concurrency"], 25)

    def test_internal_unlimited_preserves_two_uncertain_holds_and_admits_png(self):
        with self.dep.http() as c:
            aid, export = self.held_admin(c)
            before = {name: self.dep.rows(name) for name in (
                "auth_worker_jobs", "auth_reservations", "auth_usage_postings")}
            v = self.view(c, aid)
            body = self.body(v, concurrency=None, limits={})
            r = self.allocate(c, v, body)
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(self.allocate(c, v, body).json(), r.json())
            v = self.view(c, aid)
            self.assertIsNone(v["concurrency"])
            self.assertTrue(v["can_unlimit"])
            self.assertTrue(all(x is None for x in v["effective_limits"].values()))
            b = next(b for b in v["budgets"] if b["metric"] == "concurrency")
            self.assertEqual((b["limit_units"], b["reserved"], b["available"]), (None, "2", None))
            for name, rows in before.items():
                self.assertEqual(self.dep.rows(name), rows)
            self.assertEqual(export("upload.overview.preview").status_code, 202)
            self.assertEqual(len([j for j in self.dep.rows("auth_worker_jobs")
                                  if j["state"] == "uncertain"]), 2)

    def test_environment_store_checkbox_applies_and_replays_without_injection(self):
        """Production router path: ENV authority, fresh MFA, checkbox only."""
        import apps.api.main as main

        with self.dep.http() as c, patch.object(main.app.state, "auth_access_store", None):
            self.assertIsNone(getattr(main.app.state, "auth_resource_admin_service", None))
            self.dep.admin_client(c)
            aid = self.lookup(c, self=True)["accounts"][0]["account_id"]
            v = self.view(c, aid)
            self.assertTrue(v["can_unlimit"])
            body = self.body(v, concurrency=None, reason="Admin ресурсы")
            self.assertEqual(body["limits"], v["limits"])
            with self.assertNoLogs("apps.api.authentication.sessions", level="WARNING"):
                result = self.allocate(c, v, body)
                self.assertEqual(result.status_code, 200, result.text)
            self.assertEqual(self.allocate(c, v, body).json(), result.json())
            after = self.view(c, aid)
            self.assertIsNone(after["concurrency"])
            self.assertEqual(after["limits"], v["limits"])
            self.assertGreaterEqual(after["account"]["entitlement_version"],
                                    result.json()["entitlement_version"])
            self.assertEqual(len(self.dep.rows("auth_resource_commands")), 1)
            self.assertFalse(self.dep.rows("auth_wallet_lots"))

    def test_environment_store_unlimited_preserves_holds_and_restores_finite(self):
        import apps.api.main as main

        with self.dep.http() as c:
            aid, export = self.held_admin(c)
            with patch.object(main.app.state, "auth_access_store", None):
                before = {name: self.dep.rows(name) for name in (
                    "auth_worker_jobs", "auth_reservations", "auth_usage_postings")}
                r = self.allocate(c, self.view(c, aid), concurrency=None,
                                  reason="Admin ресурсы")
                self.assertEqual(r.status_code, 200, r.text)
                v = self.view(c, aid)
                b = next(b for b in v["budgets"] if b["metric"] == "concurrency")
                self.assertEqual((v["concurrency"], b["limit_units"], b["reserved"], b["available"]),
                                 (None, None, "2", None))
                restored = self.allocate(c, v, concurrency=25)
                self.assertEqual(restored.status_code, 200, restored.text)
                self.assertEqual(self.view(c, aid)["concurrency"], 25)
                for name, rows in before.items():
                    self.assertEqual(self.dep.rows(name), rows)
                self.assertEqual(export("upload.overview.preview").status_code, 202)

    def test_environment_store_credit_and_audit_rollback_share_transaction(self):
        import apps.api.main as main

        _, target = self.user()
        with self.dep.http() as c, patch.object(main.app.state, "auth_access_store", None):
            self.dep.admin_client(c)
            v = self.view(c, target.account_id)
            body = self.body(v, concurrency=3, credit_micro_cu=1000001)
            # Failure occurs after the nested policy/wallet writes. Neither
            # those writes nor overrides/receipts may escape the outer tx.
            before = {name: self.dep.rows(name) for name in (
                "auth_budget_scopes", "auth_resource_budgets", "auth_wallets",
                "auth_wallet_lots", "auth_wallet_postings", "auth_resource_commands",
                "auth_account_resource_limits")}
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "CREATE FUNCTION reject_environment_audit() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.payload->'details'->>'command'='admin_resource_allocation' THEN RAISE EXCEPTION 'test audit unavailable'; END IF; RETURN NEW; END $$; CREATE TRIGGER reject_environment_audit BEFORE INSERT ON auth_audit_outbox FOR EACH ROW EXECUTE FUNCTION reject_environment_audit()",
                    prepare=False,
                )
            from apps.api.billing.resource_admin import ResourceAdminService

            with (patch.object(ResourceAdminService, "_audit", wraps=ResourceAdminService._audit) as audit,
                  self.assertLogs("apps.api.authentication.sessions", level="WARNING")):
                refused = self.allocate(c, v, body)
            audit.assert_called_once()
            self.assertEqual(refused.status_code, 503, refused.text)
            self.assertEqual(refused.json()["detail"]["code"], "auth_authority_unavailable")
            self.assertEqual(self.view(c, target.account_id), v)
            for name, rows in before.items():
                self.assertEqual(self.dep.rows(name), rows)
            with self.dep.store.transaction() as tx:
                tx.connection.execute("DROP TRIGGER reject_environment_audit ON auth_audit_outbox")
            result = self.allocate(c, v, body)
            self.assertEqual(result.status_code, 200, result.text)
            self.assertEqual(self.allocate(c, v, body).json(), result.json())
            self.assertEqual(self.dep.rows("auth_wallet_lots")[0]["available"], 1000001)
            self.assertEqual(self.view(c, target.account_id)["concurrency"], 3)
            self.assertEqual(len(self.dep.rows("auth_resource_commands")), 1)

    def test_unlimited_rejects_ordinary_plan_and_shared_parent_atomically(self):
        from apps.api.billing.policy import BudgetPolicy

        _, target = self.user()
        with self.dep.http() as c:
            self.dep.admin_client(c)
            v = self.view(c, target.account_id)
            self.assertFalse(v["can_unlimit"])
            r = self.allocate(c, v, concurrency=None)
            self.assertEqual(r.status_code, 403, r.text)
            self.assertEqual(r.json()["detail"]["code"], "resource_unlimited_unavailable")
            self.assertEqual(self.view(c, target.account_id), v)
            aid = self.lookup(c, self=True)["accounts"][0]["account_id"]
            policy = BudgetPolicy(self.dep.store)
            sponsor = policy.create_scope("sponsor", reason="shared fixture")
            policy.create_scope("account", account_id=aid, parent_id=sponsor["scope_id"], reason="shared fixture")
            v = self.view(c, aid)
            self.assertFalse(v["can_unlimit"])
            r = self.allocate(c, v, concurrency=None, expand_parent_budgets=True)
            self.assertEqual(r.status_code, 403, r.text)
            self.assertEqual(self.view(c, aid), v)
            self.assertFalse(self.dep.rows("auth_resource_commands"))

    def test_unlimited_named_audit_failure_rolls_back_without_hold_changes(self):
        with self.dep.http() as c:
            aid, _ = self.held_admin(c)
            v = self.view(c, aid)
            before = {name: self.dep.rows(name) for name in (
                "auth_worker_jobs", "auth_reservations", "auth_usage_postings", "auth_resource_budgets",
                "auth_account_resource_limits", "auth_resource_commands")}
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "CREATE FUNCTION reject_unlimited_audit() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF NEW.payload->'details'->>'command'='admin_resource_allocation' THEN RAISE EXCEPTION 'test audit unavailable'; END IF; RETURN NEW; END $$; CREATE TRIGGER reject_unlimited_audit BEFORE INSERT ON auth_audit_outbox FOR EACH ROW EXECUTE FUNCTION reject_unlimited_audit()",
                    prepare=False,
                )
            r = self.allocate(c, v, concurrency=None, limits={})
            self.assertEqual(r.status_code, 503, r.text)
            self.assertEqual(self.view(c, aid), v)
            for name, rows in before.items():
                self.assertEqual(self.dep.rows(name), rows)

    def test_downgrade_requires_finite_quota_first_without_releasing_holds(self):
        from apps.api.authentication.errors import RepositoryConflict
        with self.dep.http() as c:
            aid, _ = self.held_admin(c)
            r = self.allocate(c, self.view(c, aid), concurrency=None, limits={})
            self.assertEqual(r.status_code, 200, r.text)
            before = self.dep.rows("auth_worker_jobs")
            with self.assertRaises(RepositoryConflict):
                with self.dep.store.transaction() as tx:
                    v = tx.connection.execute("SELECT entitlement_version FROM auth_accounts WHERE account_id=%s", (aid,)).fetchone()
                    tx.accounts.update(aid, expected_version=v["entitlement_version"], plan="starter")
            self.assertEqual(self.view(c, aid)["account"]["plan"], "internal")
            r = self.allocate(c, self.view(c, aid), concurrency=25)
            self.assertEqual(r.status_code, 200, r.text)
            with self.dep.store.transaction() as tx:
                v = tx.connection.execute("SELECT entitlement_version FROM auth_accounts WHERE account_id=%s", (aid,)).fetchone()
                tx.accounts.update(aid, expected_version=v["entitlement_version"], plan="starter")
            self.assertEqual(self.view(c, aid)["account"]["plan"], "starter")
            self.assertEqual(self.view(c, aid)["concurrency"], 25)
            self.assertEqual(self.dep.rows("auth_worker_jobs"), before)

    def test_0039_checksum_and_disabled_guard_fail_closed(self):
        with self.dep.http() as c:
            self.dep.admin_client(c)
            with self.dep.store.transaction() as tx:
                tx.connection.execute("ALTER TABLE auth_resource_budgets DISABLE TRIGGER auth39_concurrency_guard")
            self.assertEqual(D.post(c, BASE + "/lookup", json={"self": True}).status_code, 503)
            with self.dep.store.transaction() as tx:
                tx.connection.execute("ALTER TABLE auth_resource_budgets ENABLE TRIGGER auth39_concurrency_guard")
                tx.connection.execute("UPDATE auth_schema_versions SET checksum=%s WHERE version='0039_resource_unlimited'", ("0" * 64,))
            self.assertEqual(D.post(c, BASE + "/lookup", json={"self": True}).status_code, 503)


class AdminResourceSchemaGateTests(unittest.TestCase):
    """Production incident after ADMIN-RESOURCES-2: API/web images require the
    0038/0039 resource schema while the VM database has not applied it. A fully
    valid named MFA admin session must receive a distinct actionable code
    instead of the generic authority-outage code, the UI must not suggest a
    re-login that cannot help, and the documented migration runbook must
    restore the panel for the same session."""

    def setUp(self):
        png.reset_document_stores()
        self.fixture = fixture.PersonalDemoHTTPTests(
            "test_verified_email_starts_research_without_operator_provisioning"
        )
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.addCleanup(png.reset_document_stores)
        self.dep = self.fixture.dep
        # Deliberately NOT applying the 0038/0039 resource migrations here:
        # exact production state (durable stores at 0037, no resource tables).

    @staticmethod
    def _allocation(aid):
        return dict(
            expected_version=1,
            idempotency_key=uuid4().hex,
            api_period="2026-12",
            limits={},
            concurrency=2,
            credit_micro_cu=0,
            reason="Schema gate probe",
            expand_parent_budgets=False,
        )

    def test_unapplied_resource_migrations_report_distinct_code_and_recover(self):
        with self.dep.http() as c:
            self.dep.admin_client(c)
            r = D.post(c, BASE + "/lookup", json={"self": True})
            self.assertEqual(r.status_code, 503, r.text)
            self.assertEqual(r.json()["detail"]["code"], "resource_schema_not_ready")
            aid = uuid4()  # arbitrary id: the schema gate precedes account lookup
            shown = c.get(
                BASE + "/accounts/" + str(aid), headers={"Origin": fixture.STANDALONE}
            )
            self.assertEqual(shown.status_code, 503, shown.text)
            self.assertEqual(
                shown.json()["detail"]["code"], "resource_schema_not_ready"
            )
            changed = D.post(
                c,
                BASE + "/accounts/" + str(aid) + "/allocations",
                json=self._allocation(aid),
            )
            self.assertEqual(changed.status_code, 503, changed.text)
            self.assertEqual(
                changed.json()["detail"]["code"], "resource_schema_not_ready"
            )
            # The documented remediation restores the panel without re-login.
            with self.dep.store.transaction() as tx:
                apply_migration(tx.connection)
            ok = D.post(c, BASE + "/lookup", json={"self": True})
            self.assertEqual(ok.status_code, 200, ok.text)
            self.assertTrue(ok.json()["accounts"])
