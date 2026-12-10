"""ARP-02 actual HTTP with named MFA, read-only snapshot and unchanged mutation guards."""

import os
import unittest
import hashlib
from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

from tests.integration import test_admin_resources as previous
from apps.api.authentication.personal_demo import enroll

D = previous.D
PATH = "/v1/admin/resources/diagnostics"


@unittest.skipUnless(
    os.environ.get("CISSTAT_AUTH_TEST_DSN"), "disposable PostgreSQL required"
)
class AdminDiagnosticsTests(unittest.TestCase):
    setUp = previous.AdminResourceTests.setUp
    user = previous.AdminResourceTests.user

    def request(self, c, /, **body):
        return D.post(c, PATH, json=body)

    def seed_trial(self, account, subject, age=15):
        issued = self.dep.now - timedelta(days=age)
        with self.dep.store.transaction() as tx, patch(
            "apps.api.billing.wallet._clock", return_value=issued
        ):
            self.assertTrue(
                enroll(
                    tx.connection,
                    self.dep.store,
                    subject,
                    account,
                    "target@example.test",
                    issued,
                )
            )

    def historical_analyses(self, account, subject):
        """Trusted history fixture: actual immutable reservations/claims/postings, not UPDATE spent."""
        with self.dep.store.transaction() as tx:
            c = tx.connection
            c.execute(
                "INSERT INTO auth_resource_budgets(budget_id,scope_id,metric,period,limit_units) VALUES(%s,%s,'analysis','lifetime',NULL)",
                (uuid4(), account),
            )
            c.execute("SELECT 1 FROM auth_accounts WHERE account_id=%s", (account,))
            tenant = c.execute(
                "SELECT tenant_id FROM auth_accounts WHERE account_id=%s", (account,)
            ).fetchone()["tenant_id"]
            budgets = c.execute(
                "SELECT budget_id FROM auth_resource_budgets b JOIN auth_budget_scopes s USING(scope_id) WHERE metric='analysis' AND (s.account_id=%s OR s.kind='sponsor')",
                (account,),
            ).fetchall()
            for i in range(10):
                rid = uuid4()
                digest = hashlib.sha256(str(rid).encode()).hexdigest()
                created = self.dep.now - timedelta(days=14)
                c.execute(
                    """INSERT INTO auth_reservations(reservation_id,account_id,subject_id,tenant_id,canonical_operation,key_digest,payload_digest,admission,quote_version,held_cu,state,created_at,deadline)
                    VALUES(%s,%s,%s,%s,'fixture.historical.analysis',%s,%s,'{}'::jsonb,'fixture',0,'pending',%s,%s)""",
                    (
                        rid,
                        account,
                        subject,
                        tenant,
                        digest,
                        digest,
                        created,
                        created + timedelta(hours=1),
                    ),
                )
                for b in budgets:
                    c.execute(
                        "INSERT INTO auth_usage_postings(reservation_id,event_no,budget_id,available_delta,reserved_delta,spent_delta) VALUES(%s,1,%s,-1,0,1)",
                        (rid, b["budget_id"]),
                    )
                    c.execute(
                        "INSERT INTO auth_reservation_allocations(reservation_id,budget_id,units,metric) VALUES(%s,%s,1,'analysis')",
                        (rid, b["budget_id"]),
                    )
                c.execute(
                    "INSERT INTO auth_analysis_claims(account_id,run_id,reservation_id) VALUES(%s,%s,%s)",
                    (account, "historical-fixture-" + str(i), rid),
                )
                c.execute(
                    "UPDATE auth_reservations SET state='running',version=version+1 WHERE reservation_id=%s",
                    (rid,),
                )
                c.execute(
                    "UPDATE auth_reservations SET state='settled',actual_cu=0,version=version+1 WHERE reservation_id=%s",
                    (rid,),
                )

    def test_expired_vm_case_is_explained_without_repair_or_raw_payload(self):
        identity, account = self.user()
        self.seed_trial(account.account_id, identity.subject_id)
        self.historical_analyses(account.account_id, identity.subject_id)
        with self.dep.http() as c:
            self.dep.admin_client(c)
            before = {
                table: self.dep.rows(table)
                for table in (
                    "auth_accounts",
                    "auth_memberships",
                    "auth_budget_scopes",
                    "auth_resource_budgets",
                    "auth_wallet_lots",
                    "auth_personal_trials",
                    "auth_resource_commands",
                    "auth_reservations",
                    "auth_worker_jobs",
                )
            }
            r = self.request(c, email="TARGET@example.test")
            self.assertEqual(r.status_code, 200, r.text)
            body = r.json()
            report = body["report"]
            self.assertEqual(body["selected_account_id"], str(account.account_id))
            self.assertFalse(report["account_eligible"])
            self.assertFalse(report["allocation_eligible"])
            self.assertEqual(
                [x["code"] for x in report["account_issues"]], ["account_expired"]
            )
            self.assertIn(
                "scope_expired", [x["code"] for x in report["resource_issues"]]
            )
            self.assertEqual(report["wallet"]["available_micro_cu"], "0")
            self.assertEqual(
                report["wallet"]["expired_available_micro_cu"], "100000000"
            )
            self.assertEqual(report["policy_limits"]["max_dataset_rows"], 50000)
            self.assertIn(
                "budget_exhausted", [i["code"] for i in report["observations"]]
            )
            self.assertFalse(report["admission_evaluated"])
            self.assertTrue(report["snapshot_read_only"])
            self.assertEqual(report["snapshot_isolation"], "repeatable read")
            for forbidden in (
                "email_hash",
                "password",
                "token",
                "payload",
                "external_subject",
                "locked_reason",
            ):
                self.assertNotIn(forbidden, r.text)
            after = {table: self.dep.rows(table) for table in before}
            self.assertEqual(before, after)
            old = c.get(
                "/v1/admin/resources/accounts/" + str(account.account_id),
                headers={"Origin": previous.fixture.STANDALONE},
            )
            self.assertFalse(old.json()["can_allocate"])
            grant = next(
                b
                for b in old.json()["budgets"]
                if b["scope_kind"] == "grant" and b["metric"] == "analysis"
            )
            self.assertEqual(
                (grant["limit_units"], grant["spent"], grant["available"]),
                ("10", "10", "0"),
            )

    def test_active_account_expired_grant_and_locked_wallet_are_separate_from_login(
        self,
    ):
        identity, account = self.user()
        self.seed_trial(account.account_id, identity.subject_id)
        with self.dep.store.transaction() as tx:
            a = tx.accounts.get(account.account_id)
            tx.accounts.update(
                a.account_id,
                expected_version=a.entitlement_version,
                plan_expires_at=self.dep.now + timedelta(days=2),
            )
        with self.dep.http() as c:
            self.dep.admin_client(c)
            r = self.request(c, email="target@example.test")
            self.assertEqual(r.status_code, 200, r.text)
            report = r.json()["report"]
            self.assertTrue(report["account_eligible"])
            self.assertEqual(
                [x["code"] for x in report["resource_issues"]], ["scope_expired"]
            )
            self.assertFalse(report["allocation_eligible"])

    def test_inactive_identity_and_revoked_membership_are_visible_only_in_diagnostic_path(
        self,
    ):
        identity, account = self.user()
        with self.dep.store.transaction() as tx:
            other = tx.identities.create()
            a = tx.accounts.get(account.account_id)
            a = tx.accounts.update(
                a.account_id,
                expected_version=a.entitlement_version,
                account_type="multi",
                seats=2,
            )
            tx.accounts.add_member(
                a.account_id,
                other.subject_id,
                expected_version=a.entitlement_version,
                account_role="owner",
            )
            tx.accounts.update_member(
                a.account_id,
                identity.subject_id,
                expected_version=tx.accounts.get(a.account_id).entitlement_version,
                status="revoked",
            )
            tx.identities.set_status(
                identity.subject_id, "suspended", expected_version=1
            )
        with self.dep.http() as c:
            self.dep.admin_client(c)
            r = self.request(c, email="target@example.test")
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(
                set(x["code"] for x in r.json()["report"]["account_issues"]),
                {"identity_suspended", "membership_revoked"},
            )
            self.assertTrue(
                r.json()["report"]["allocation_eligible"]
            )  # another active member
            self.assertEqual(
                D.post(
                    c,
                    "/v1/admin/resources/lookup",
                    json={"email": "target@example.test"},
                ).status_code,
                404,
            )

    def test_explicit_selection_never_accepts_an_account_outside_subject_memberships(
        self,
    ):
        identity, account = self.user()
        with self.dep.store.transaction() as tx:
            second = tx.accounts.create(identity.subject_id, plan="starter")
        _, foreign = self.user("foreign")
        with self.dep.http() as c:
            self.dep.admin_client(c)
            r = self.request(c, email="target@example.test")
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(len(r.json()["accounts"]), 2)
            self.assertIsNone(r.json()["report"])
            r = self.request(
                c, email="target@example.test", account_id=str(second.account_id)
            )
            self.assertEqual(r.json()["selected_account_id"], str(second.account_id))
            self.assertEqual(
                self.request(
                    c, email="target@example.test", account_id=str(foreign.account_id)
                ).status_code,
                404,
            )

    def test_read_requires_named_mfa_csrf_origin_and_never_api_key_or_owner(self):
        with self.dep.http() as c:
            self.assertEqual(self.request(c, self=True).status_code, 401)
            self.dep.admin_client(c)
            issued = D.post(
                c,
                "/v1/api-keys",
                json={
                    "label": "diagnostics guard",
                    "scopes": ["api.read"],
                    "expires_in_days": 1,
                },
            )
            secret = issued.json()["secret"]
            self.assertEqual(
                c.post(
                    PATH,
                    json={"self": True},
                    headers={"Origin": previous.fixture.STANDALONE},
                ).status_code,
                403,
            )
            self.assertEqual(
                c.post(
                    PATH,
                    json={"self": True},
                    headers={
                        "Origin": "https://foreign.example",
                        "X-CSRF-Token": D.csrf(c),
                    },
                ).status_code,
                403,
            )
        identity, account = self.user()
        with self.dep.http() as c:
            D.login(c, "target")
            self.assertEqual(self.request(c, self=True).status_code, 403)
        with self.dep.http() as c:
            self.assertEqual(
                c.post(
                    PATH,
                    json={"self": True},
                    headers={
                        "Origin": previous.fixture.STANDALONE,
                        "X-API-Key": secret,
                    },
                ).status_code,
                403,
            )

    def test_unverified_ambiguous_and_unknown_email_do_not_provision_or_merge(self):
        identity, account = self.user(verified=False)
        with self.dep.http() as c:
            self.dep.admin_client(c)
            r = self.request(c, email="target@example.test")
            self.assertEqual(r.status_code, 200, r.text)
            self.assertFalse(r.json()["identity"]["email_verified"])
            self.assertEqual(
                self.request(c, email="absent@example.test").status_code, 404
            )
            other, _ = self.user("other")
            with self.dep.store.transaction() as tx:
                tx.identities.link_external(
                    other.subject_id,
                    "collision",
                    "different-subject",
                    email="target@example.test",
                    email_verified=True,
                )
            self.assertEqual(
                self.request(c, email="target@example.test").status_code, 409
            )

    def test_wallet_and_quota_observations_do_not_disable_numeric_allocation(self):
        identity, account = self.user()
        self.seed_trial(account.account_id, identity.subject_id, age=1)
        from apps.api.billing.wallet import WalletService
        from apps.api.billing.policy import BudgetPolicy

        with self.dep.store.transaction(readonly=True) as tx:
            wallet = tx.connection.execute(
                "SELECT wallet_id,version FROM auth_wallets WHERE account_id=%s",
                (account.account_id,),
            ).fetchone()
            budget = tx.connection.execute(
                "SELECT b.scope_id,b.version FROM auth_resource_budgets b JOIN auth_budget_scopes s USING(scope_id) WHERE s.account_id=%s AND s.kind='grant' AND b.metric='analysis'",
                (account.account_id,),
            ).fetchone()
        WalletService(self.dep.store).set_status(
            wallet["wallet_id"],
            expected_version=wallet["version"],
            status="locked",
            reason="fixture",
        )
        BudgetPolicy(self.dep.store).set_budget(
            budget["scope_id"],
            "analysis",
            limit_units=0,
            expected_version=budget["version"],
            reason="fixture",
        )
        with self.dep.http() as c:
            self.dep.admin_client(c)
            r = self.request(c, email="target@example.test")
            self.assertEqual(r.status_code, 200, r.text)
            report = r.json()["report"]
            self.assertTrue(report["account_eligible"])
            self.assertTrue(report["allocation_eligible"])
            self.assertTrue(
                {"wallet_locked", "budget_exhausted"}
                <= {i["code"] for i in report["observations"]}
            )
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "UPDATE auth_budget_scopes SET status='paused',version=version+1 WHERE kind='sponsor'"
                )
            report = self.request(c, email="target@example.test").json()["report"]
            self.assertTrue(report["account_eligible"])
            self.assertFalse(report["allocation_eligible"])
            self.assertIn(
                "scope_paused", [i["code"] for i in report["resource_issues"]]
            )

    def test_snapshot_rejects_writes_and_retains_concurrent_target_state(self):
        identity, account = self.user()
        from apps.api.accounts.admin_diagnostics import AdminDiagnosticsService
        import psycopg

        original = AdminDiagnosticsService._diagnosis

        def probe(service, c, row, subject, membership):
            with self.assertRaises(psycopg.errors.ReadOnlySqlTransaction):
                with c.transaction():
                    c.execute(
                        "UPDATE auth_accounts SET status='suspended',entitlement_version=entitlement_version+1 WHERE account_id=%s",
                        (account.account_id,),
                    )
            with self.dep.store.transaction() as tx:
                current = tx.accounts.get(account.account_id)
                tx.accounts.update(
                    account.account_id,
                    expected_version=current.entitlement_version,
                    status="suspended",
                )
            self.assertEqual(
                c.execute(
                    "SELECT status FROM auth_accounts WHERE account_id=%s",
                    (account.account_id,),
                ).fetchone()["status"],
                "active",
            )
            return original(service, c, row, subject, membership)

        with self.dep.http() as c:
            self.dep.admin_client(c)
            with patch.object(AdminDiagnosticsService, "_diagnosis", probe):
                r = self.request(c, email="target@example.test")
            self.assertEqual(r.status_code, 200, r.text)
            self.assertTrue(r.json()["report"]["account_eligible"])
            self.assertFalse(
                self.request(c, email="target@example.test").json()["report"][
                    "account_eligible"
                ]
            )

    def test_revoked_admin_mfa_and_internal_exception_fail_closed(self):
        from apps.api.accounts.admin_diagnostics import AdminDiagnosticsService

        with self.dep.http() as c:
            self.dep.admin_client(c)
            with patch.object(
                AdminDiagnosticsService,
                "_diagnosis",
                side_effect=RuntimeError("private-driver-marker"),
            ):
                r = self.request(c, self=True)
            self.assertEqual(r.status_code, 503, r.text)
            self.assertNotIn("private-driver-marker", r.text)
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "UPDATE auth_mfa_factors SET revoked_at=clock_timestamp() WHERE revoked_at IS NULL"
                )
            self.assertIn(self.request(c, self=True).status_code, (401, 403))
