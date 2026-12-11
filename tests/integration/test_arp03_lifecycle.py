"""Real HTTP/PG lifecycle authority, atomic audit/receipt, terminal credential fencing."""

import os
import unittest
from uuid import uuid4
from tests.integration import test_admin_resources as previous

D = previous.D
PATH = "/v1/admin/resources/lifecycle"


@unittest.skipUnless(
    os.environ.get("CISSTAT_AUTH_TEST_DSN"), "disposable PostgreSQL required"
)
class AdminLifecycleTests(unittest.TestCase):
    setUp = previous.AdminResourceTests.setUp
    user = previous.AdminResourceTests.user

    def body(self, identity, account, **patch):
        return (
            dict(
                contract_version="arp.lifecycle/1",
                operation="suspend_account",
                account_id=str(account.account_id),
                subject_id=str(identity.subject_id),
                expected_account_version=account.entitlement_version,
                expected_subject_version=identity.subject_version,
                expected_account_type=account.account_type,
                acknowledge_multi_account_id=None,
                idempotency_key=uuid4().hex,
                reason="Explicit admin lifecycle test",
            )
            | patch
        )

    def post(self, c, body):
        return D.post(c, PATH, json=body)

    def test_suspend_restore_replay_cas_named_audit_and_unchanged_history(self):
        identity, account = self.user()
        protected = (
            "auth_memberships",
            "auth_budget_scopes",
            "auth_resource_budgets",
            "auth_wallet_lots",
            "auth_personal_trials",
            "auth_reservations",
            "auth_worker_jobs",
        )
        with self.dep.http() as c:
            self.dep.admin_client(c)
            before = {t: self.dep.rows(t) for t in protected}
            body = self.body(identity, account)
            one = self.post(c, body)
            self.assertEqual(one.status_code, 200, one.text)
            receipt = one.json()
            self.assertEqual(receipt["status"], "suspended")
            self.assertFalse(receipt["resource_period_issued"])
            self.assertFalse(receipt["admission_evaluated"])
            self.assertEqual(self.post(c, body).json(), receipt)
            self.assertEqual(
                self.post(c, body | {"reason": "Changed"}).status_code, 409
            )
            self.assertEqual(
                self.post(c, body | {"idempotency_key": uuid4().hex}).status_code, 409
            )
            restored = self.post(
                c,
                body
                | {
                    "operation": "restore_account",
                    "expected_account_version": receipt["entitlement_version"],
                    "idempotency_key": uuid4().hex,
                },
            )
            self.assertEqual(restored.status_code, 200, restored.text)
            self.assertEqual(restored.json()["status"], "active")
            self.assertEqual(restored.json()["plan_expires_at"], None)
        self.assertEqual(before, {t: self.dep.rows(t) for t in protected})
        audit = [
            r["payload"]
            for r in self.dep.rows("auth_audit_outbox")
            if r["payload"]["action"] == "auth_account_changed"
        ]
        self.assertEqual(len(audit), 2)
        self.assertTrue(
            all(
                a["actor_subject"] != "operator:local"
                and a["actor_via"] == "auth_session"
                for a in audit
            )
        )

    def test_audit_failure_rolls_back_status_invalidation_and_receipt(self):
        from unittest.mock import patch

        identity, account = self.user()
        with self.dep.http() as c:
            self.dep.admin_client(c)
            tables = (
                "auth_accounts",
                "auth_sessions",
                "auth_challenges",
                "auth_resource_commands",
                "auth_audit_outbox",
            )

            def snapshot():
                return {
                    t: [
                        r
                        for r in self.dep.rows(t)
                        if t != "auth_sessions" or r["account_id"] == account.account_id
                    ]
                    for t in tables
                }

            before = snapshot()
            with patch(
                "apps.api.accounts.lifecycle.enqueue_audit",
                side_effect=RuntimeError("private-driver-marker"),
            ):
                r = self.post(c, self.body(identity, account))
            self.assertEqual(r.status_code, 503, r.text)
            self.assertNotIn("private-driver-marker", r.text)
            self.assertEqual(before, snapshot())

    def test_origin_csrf_named_mfa_and_method_guards(self):
        identity, account = self.user()
        body = self.body(identity, account)
        with self.dep.http() as c:
            self.assertEqual(self.post(c, body).status_code, 401)
            self.dep.login(c, "target")
            self.assertEqual(self.post(c, body).status_code, 403)
        with self.dep.http() as c:
            self.dep.admin_client(c)
            self.assertEqual(
                c.post(
                    PATH, json=body, headers={"Origin": previous.fixture.STANDALONE}
                ).status_code,
                403,
            )
            self.assertEqual(
                c.post(
                    PATH,
                    json=body,
                    headers={
                        "Origin": "https://foreign.example",
                        "X-CSRF-Token": D.csrf(c),
                    },
                ).status_code,
                403,
            )
            self.assertEqual(
                c.get(
                    PATH, headers={"Origin": previous.fixture.STANDALONE}
                ).status_code,
                405,
            )

    def test_expired_trial_issue_refuses_without_deadline_credit_or_history_changes(
        self,
    ):
        from tests.integration.test_arp02_diagnostics import AdminDiagnosticsTests
        from datetime import timedelta

        identity, account = self.user()
        AdminDiagnosticsTests.seed_trial(self, account.account_id, identity.subject_id)
        with self.dep.store.transaction(readonly=True) as tx:
            account = tx.accounts.get(account.account_id)
        body = self.body(
            identity,
            account,
            contract_version="arp.personal_access/1",
            operation="issue_access",
            expected_profile_version=1,
            expected_access_version=0,
            expected_current_period_id=None,
            start_mode="immediate",
            ends_at=(self.dep.now + timedelta(days=2)).isoformat(),
            envelope=dict(
                analyses=20, api_calls_per_month=1000, concurrency=1, cu_micro=100000000
            ),
            credit=dict(micro_cu=100000000),
            funding=dict(
                scope_id=str(uuid4()),
                expected_version=1,
                budgets=[
                    dict(metric=m, period="lifetime", version=1)
                    for m in ["analysis", "cu", "concurrency"]
                ],
            ),
            acknowledge_shared_funding=True,
        )
        with self.dep.http() as c:
            self.dep.admin_client(c)
            tables = (
                "auth_accounts",
                "auth_personal_trials",
                "auth_budget_scopes",
                "auth_resource_budgets",
                "auth_wallet_lots",
                "auth_resource_commands",
            )
            before = {t: self.dep.rows(t) for t in tables}
            r = self.post(c, body)
            self.assertEqual(r.status_code, 409, r.text)
            self.assertEqual(r.json()["detail"]["code"], "access_resources_not_ready")
            self.assertEqual(before, {t: self.dep.rows(t) for t in tables})

    def test_closed_revoked_identity_and_foreign_target_are_not_repaired(self):
        identity, account = self.user()
        other, foreign = self.user("other")
        with self.dep.http() as c:
            self.dep.admin_client(c)

            def current(**extra):
                with self.dep.store.transaction(readonly=True) as tx:
                    a = tx.accounts.get(account.account_id)
                    i = tx.identities.get(identity.subject_id)
                return self.body(
                    i,
                    a,
                    acknowledge_multi_account_id=(
                        str(a.account_id) if a.account_type == "multi" else None
                    ),
                    **extra,
                )

            r = self.post(c, current(subject_id=str(other.subject_id)))
            self.assertEqual(r.status_code, 404, r.text)
            with self.dep.store.transaction() as tx:
                a = tx.accounts.update(
                    account.account_id,
                    expected_version=account.entitlement_version,
                    account_type="multi",
                    seats=2,
                )
                tx.accounts.add_member(
                    a.account_id,
                    other.subject_id,
                    expected_version=a.entitlement_version,
                    account_role="owner",
                )
                a = tx.accounts.get(a.account_id)
                tx.accounts.update_member(
                    a.account_id,
                    identity.subject_id,
                    expected_version=a.entitlement_version,
                    status="revoked",
                )
            r = self.post(c, current())
            self.assertEqual(r.status_code, 403, r.text)
            self.assertEqual(r.json()["detail"]["code"], "membership_revoked")
            with self.dep.store.transaction() as tx:
                a = tx.accounts.get(account.account_id)
                tx.accounts.update_member(
                    a.account_id,
                    identity.subject_id,
                    expected_version=a.entitlement_version,
                    status="active",
                )
                i = tx.identities.get(identity.subject_id)
                tx.identities.set_status(
                    i.subject_id, "suspended", expected_version=i.subject_version
                )
            r = self.post(c, current())
            self.assertEqual(r.status_code, 403, r.text)
            with self.dep.store.transaction() as tx:
                a = tx.accounts.get(account.account_id)
                tx.accounts.update(
                    a.account_id,
                    expected_version=a.entitlement_version,
                    status="closed",
                )
            r = self.post(c, current(operation="restore_account"))
            self.assertEqual(r.status_code, 403, r.text)
            self.assertEqual(r.json()["detail"]["code"], "account_closed")

    def test_restore_keeps_expiry_and_financial_lock(self):
        from datetime import timedelta
        from apps.api.billing.wallet import WalletService

        identity, account = self.user()
        with self.dep.store.transaction() as tx:
            a = tx.accounts.update(
                account.account_id,
                expected_version=account.entitlement_version,
                status="suspended",
                plan_expires_at=self.dep.now - timedelta(days=1),
            )
        ledger = WalletService(self.dep.store)
        ledger.create_wallet(a.account_id, reason="fixture")
        with self.dep.store.transaction() as tx:
            tx.connection.execute(
                "UPDATE auth_wallets SET status='locked',version=version+1 WHERE account_id=%s",
                (a.account_id,),
            )
        with self.dep.http() as c:
            self.dep.admin_client(c)
            body = self.body(identity, a, operation="restore_account")
            r = self.post(c, body)
            self.assertEqual(r.status_code, 403, r.text)
            self.assertEqual(r.json()["detail"]["code"], "wallet_locked")
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "UPDATE auth_wallets SET status='active',version=version+1 WHERE account_id=%s",
                    (a.account_id,),
                )
            r = self.post(c, body)
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(
                r.json()["plan_expires_at"],
                a.plan_expires_at.isoformat().replace("+00:00", "Z"),
            )
            diag = D.post(
                c,
                "/v1/admin/resources/diagnostics",
                json=dict(email="target@example.test"),
            ).json()
            self.assertFalse(diag["report"]["account_eligible"])

    def test_stale_mfa_and_revoked_session_cannot_apply_or_replay(self):
        from apps.api.accounts.admin_lifecycle import AdminLifecycleService
        from datetime import timedelta
        from unittest.mock import patch

        identity, account = self.user()
        with self.dep.http() as c:
            self.dep.admin_client(c)
            body = self.body(identity, account)
            with patch.object(
                AdminLifecycleService,
                "_now",
                return_value=self.dep.now + timedelta(minutes=6),
            ):
                r = self.post(c, body)
            self.assertEqual(r.status_code, 403, r.text)
            self.assertEqual(r.json()["detail"]["code"], "mfa_required")
            one = self.post(c, body)
            self.assertEqual(one.status_code, 200, one.text)
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "UPDATE auth_sessions SET revoked_at=clock_timestamp() WHERE account_id<>%s AND revoked_at IS NULL",
                    (account.account_id,),
                )
            self.assertEqual(self.post(c, body).status_code, 401)

    def test_multi_ack_and_concurrent_admin_commands_cas(self):
        from concurrent.futures import ThreadPoolExecutor
        from copy import deepcopy

        identity, account = self.user()
        with self.dep.store.transaction() as tx:
            account = tx.accounts.update(
                account.account_id,
                expected_version=account.entitlement_version,
                account_type="multi",
            )
        with self.dep.http() as c:
            self.dep.admin_client(c)
            body = self.body(identity, account)
            self.assertEqual(self.post(c, body).status_code, 422)
            body["acknowledge_multi_account_id"] = str(account.account_id)
            other = deepcopy(body) | {"idempotency_key": uuid4().hex}
            # Separate HTTP clients using the same proven actor/session; real
            # competing SQL transactions serialize on the target Account.
            with self.dep.http() as second:
                second.cookies.update(c.cookies)
                with ThreadPoolExecutor(max_workers=2) as pool:
                    fs = [
                        pool.submit(self.post, client, cmd)
                        for client, cmd in [(c, body), (second, other)]
                    ]
                    replies = [f.result() for f in fs]
            self.assertEqual(
                sorted(r.status_code for r in replies),
                [200, 409],
                [r.text for r in replies],
            )

    def test_suspend_restore_never_resurrects_target_sessions_and_preserves_sibling(
        self,
    ):
        identity, account = self.user()
        with self.dep.store.transaction() as tx:
            sibling = tx.accounts.create(identity.subject_id, plan="starter")
        with self.dep.http() as admin, self.dep.http() as target, self.dep.http() as other:
            self.dep.login(target, "target", account_id=str(account.account_id))
            self.dep.login(other, "target", account_id=str(sibling.account_id))
            self.dep.admin_client(admin)
            saved = list(target.cookies.jar)
            body = self.body(identity, account)
            r = self.post(admin, body)
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(
                target.get(
                    "/v1/auth/me", headers={"Origin": previous.fixture.STANDALONE}
                ).status_code,
                401,
            )
            self.assertEqual(
                other.get(
                    "/v1/auth/me", headers={"Origin": previous.fixture.STANDALONE}
                ).status_code,
                200,
            )
            restored = self.post(
                admin,
                body
                | dict(
                    operation="restore_account",
                    expected_account_version=r.json()["entitlement_version"],
                    idempotency_key=uuid4().hex,
                ),
            )
            self.assertEqual(restored.status_code, 200, restored.text)
            for cookie in saved:
                target.cookies.jar.set_cookie(cookie)
            self.assertEqual(
                target.get(
                    "/v1/auth/me", headers={"Origin": previous.fixture.STANDALONE}
                ).status_code,
                401,
            )
            self.assertEqual(
                other.get(
                    "/v1/auth/me", headers={"Origin": previous.fixture.STANDALONE}
                ).status_code,
                200,
            )
            self.dep.login(target, "target", account_id=str(account.account_id))
            self.assertEqual(
                target.get(
                    "/v1/auth/me", headers={"Origin": previous.fixture.STANDALONE}
                ).status_code,
                200,
            )

    def test_duplicate_json_and_oversized_http_body_are_safe(self):
        import json

        identity, account = self.user()
        with self.dep.http() as c:
            self.dep.admin_client(c)
            raw = json.dumps(self.body(identity, account))
            headers = {
                "Origin": previous.fixture.STANDALONE,
                "X-CSRF-Token": D.csrf(c),
                "Content-Type": "application/json",
            }
            r = c.post(
                PATH, content=raw[:-1] + ',"reason":"private-marker"}', headers=headers
            )
            self.assertEqual(r.status_code, 422, r.text)
            self.assertNotIn("private-marker", r.text)
            self.assertEqual(
                c.post(PATH, content="x" * 17000, headers=headers).status_code, 413
            )

    def test_two_distinct_named_admins_serialize_on_target_cas(self):
        from concurrent.futures import ThreadPoolExecutor

        identity, account = self.user()
        with self.dep.http() as first, self.dep.http() as second:
            self.dep.admin_client(first)
            second_identity, _ = self.dep.personal_user(
                "second-admin", platform_role="admin", plan="starter"
            )
            # Trusted test provisioning only: permit the second named admin's
            # initial factor enrollment. Actual login/enroll/verify use HTTP.
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "INSERT INTO auth_subject_security(subject_id,enrollment_allowed) VALUES(%s,true) ON CONFLICT(subject_id) DO UPDATE SET enrollment_allowed=true",
                    (second_identity.subject_id,),
                )
            login = D.post(
                second,
                "/v1/auth/login",
                json={"login": "second-admin", "password": previous.fixture.H.PASS},
            ).json()
            enrollment = D.post(
                second,
                "/v1/auth/mfa/enroll",
                json={"challenge_token": login["challenge_token"]},
            ).json()
            self.dep.admin_verify(
                second, enrollment["secret"], enrollment["challenge_token"]
            )
            with ThreadPoolExecutor(max_workers=2) as pool:
                fs = [
                    pool.submit(self.post, client, self.body(identity, account))
                    for client in (first, second)
                ]
                responses = [f.result() for f in fs]
            self.assertEqual(
                sorted(r.status_code for r in responses),
                [200, 409],
                [r.text for r in responses],
            )

    def test_uncertain_render_and_usage_postings_are_retained_across_lifecycle(self):
        from tests.integration.test_arp02_diagnostics import AdminDiagnosticsTests
        from apps.api.workers.authority import WorkerAuthority

        identity, account = self.user()
        AdminDiagnosticsTests.seed_trial(
            self, account.account_id, identity.subject_id, age=1
        )
        with self.dep.http() as target, self.dep.http() as admin:
            self.dep.login(target, "target")
            D.upload(target)
            confirmed = D.post(
                target,
                "/v1/session/date-column",
                json={"column": "date", "confirmed": True},
            )
            self.assertEqual(confirmed.status_code, 200, confirmed.text)
            shown = target.get("/v1/session/dataset")
            self.assertEqual(shown.status_code, 200, shown.text)
            context = shown.headers["X-Visual-Context-Id"]
            run = target.get("/v1/progress/trace").json()["run_id"]
            r = D.post(
                target,
                f"/v1/documentation/runs/{run}/visuals",
                json={
                    "view_id": "upload.overview.tech_table",
                    "expected_context_id": context,
                },
            )
            self.assertEqual(r.status_code, 202, r.text)
            job = self.dep.rows("auth_worker_jobs")[0]
            authority = WorkerAuthority(self.dep.store, self.dep.worker_key)
            claimed = authority.claim(job["worker_id"])
            authority.uncertain(job["worker_id"], expected_fence=claimed.fence)
            self.dep.admin_client(admin)
            tables = (
                "auth_reservations",
                "auth_worker_jobs",
                "auth_usage_postings",
                "auth_wallet_lots",
                "auth_resource_budgets",
                "auth_budget_scopes",
                "auth_personal_trials",
                "auth_analysis_claims",
            )
            before = {t: self.dep.rows(t) for t in tables}
            self.assertTrue(before["auth_reservations"])
            self.assertTrue(before["auth_usage_postings"])
            with self.dep.store.transaction(readonly=True) as tx:
                account = tx.accounts.get(account.account_id)
            body = self.body(identity, account)
            suspended = self.post(admin, body)
            self.assertEqual(suspended.status_code, 200, suspended.text)
            restored = self.post(
                admin,
                body
                | dict(
                    operation="restore_account",
                    expected_account_version=suspended.json()["entitlement_version"],
                    idempotency_key=uuid4().hex,
                ),
            )
            self.assertEqual(restored.status_code, 200, restored.text)
            self.assertEqual(before, {t: self.dep.rows(t) for t in tables})
