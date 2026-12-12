"""New finite period after expired trial: actual named HTTP and PostgreSQL."""

import os
import unittest
from uuid import uuid4
from datetime import timedelta
from tests.integration import test_admin_resources as previous
from tests.integration import test_arp02_diagnostics as diag_fixture

D = previous.D


@unittest.skipUnless(
    os.environ.get("CISSTAT_AUTH_TEST_DSN"), "disposable PostgreSQL required"
)
class PersonalPeriodTests(unittest.TestCase):
    setUp = previous.AdminResourceTests.setUp
    user = previous.AdminResourceTests.user

    def test_migration_is_explicit_additive_and_empty_by_default(self):
        from apps.api.accounts.personal_access_migrations import (
            apply_migration,
            check_schema,
        )

        with self.dep.store.transaction() as tx:
            self.assertTrue(apply_migration(tx.connection))
            check_schema(tx.connection)
            self.assertFalse(apply_migration(tx.connection))
            for table in (
                "auth_account_access_heads",
                "auth_admin_access_funding_sources",
                "auth_personal_access_runtime",
            ):
                self.assertEqual(
                    tx.connection.execute(
                        "SELECT count(*) AS n FROM " + table
                    ).fetchone()["n"],
                    0,
                )

    def initialize(self, *, runtime_enabled=True):
        from apps.api.accounts.personal_access_migrations import apply_migration
        from apps.api.billing.policy import BudgetPolicy

        identity, account = self.user()
        diag_fixture.AdminDiagnosticsTests.seed_trial(
            self, account.account_id, identity.subject_id
        )
        diag_fixture.AdminDiagnosticsTests.historical_analyses(
            self, account.account_id, identity.subject_id
        )
        with self.dep.store.transaction() as tx:
            apply_migration(tx.connection)
            account = tx.accounts.get(account.account_id)
        policy = BudgetPolicy(self.dep.store)
        source = policy.create_scope(
            "sponsor",
            starts_at=self.dep.now - timedelta(days=1),
            ends_at=self.dep.now + timedelta(days=30),
            reason="test explicit source",
        )
        month = self.dep.now.strftime("%Y-%m")
        for metric, period, units in [
            ("analysis", "lifetime", 1000),
            ("cu", "lifetime", 10000000000),
            ("concurrency", "lifetime", 2),
            ("api", month, 100000),
        ]:
            policy.set_budget(
                source["scope_id"],
                metric,
                period=period,
                limit_units=units,
                reason="test explicit capacity",
            )
        # Trusted local fixture approvals, never browser claims. Production
        # runtime enable is issued only from verified image/baseline evidence.
        with self.dep.store.transaction() as tx:
            if runtime_enabled:
                tx.connection.execute(
                    "INSERT INTO auth_personal_access_runtime(slot,contract,compatible_images,actor,reason) VALUES(true,'arp.personal_access/1','[\"sha256:test-compatible\"]','fixture','test ready runtime')"
                )
            tx.connection.execute(
                "INSERT INTO auth_admin_access_funding_sources(scope_id,actor,reason) VALUES(%s,'fixture','explicit test source')",
                (source["scope_id"],),
            )
        common = dict(
            contract_version="arp.personal_access/1",
            account_id=str(account.account_id),
            subject_id=str(identity.subject_id),
            expected_subject_version=identity.subject_version,
            expected_account_version=account.entitlement_version,
            expected_account_type="mono",
            acknowledge_multi_account_id=None,
            idempotency_key=uuid4().hex,
            reason="Explicit post-trial period",
        )
        edit = common | dict(
            operation="edit_policy",
            expected_profile_version=0,
            policy=dict(
                plan="starter",
                limits=dict(
                    max_dataset_rows=50000,
                    max_api_calls_per_month=1000,
                    max_analyses_total=20,
                ),
                concurrency=1,
            ),
        )
        with self.dep.store.transaction(readonly=True) as tx:
            budgets = tx.connection.execute(
                "SELECT metric,period,version FROM auth_resource_budgets WHERE scope_id=%s ORDER BY metric,period",
                (source["scope_id"],),
            ).fetchall()
        issue = common | dict(
            operation="issue_access",
            idempotency_key=uuid4().hex,
            expected_profile_version=1,
            expected_access_version=0,
            expected_current_period_id=None,
            start_mode="immediate",
            ends_at=(self.dep.now + timedelta(hours=1)).isoformat(),
            envelope=dict(
                analyses=20, api_calls_per_month=1000, concurrency=1, cu_micro=100000000
            ),
            credit=dict(micro_cu=100000000),
            funding=dict(
                scope_id=str(source["scope_id"]),
                expected_version=source["version"],
                budgets=budgets,
            ),
            acknowledge_shared_funding=True,
        )
        return identity, account, source, edit, issue

    def test_expired_trial_gets_new_finite_period_and_real_upload_without_rewriting_history(
        self,
    ):
        identity, account, source, edit, issue = self.initialize()
        with self.dep.http() as admin:
            self.dep.admin_client(admin)
            old = {
                t: self.dep.rows(t)
                for t in (
                    "auth_personal_trials",
                    "auth_usage_postings",
                    "auth_analysis_claims",
                )
            }
            legacy_scopes = self.dep.rows("auth_budget_scopes")
            lots = self.dep.rows("auth_wallet_lots")
            prepared = D.post(admin, "/v1/admin/resources/lifecycle", json=edit)
            self.assertEqual(prepared.status_code, 200, prepared.text)
            preview = D.post(admin, "/v1/admin/resources/access-preview", json=issue)
            self.assertEqual(preview.status_code, 200, preview.text)
            self.assertEqual(preview.json()["remaining_analyses"], 10)
            one = D.post(admin, "/v1/admin/resources/lifecycle", json=issue)
            self.assertEqual(one.status_code, 200, one.text)
            self.assertTrue(one.json()["resource_period_issued"])
            self.assertEqual(
                D.post(admin, "/v1/admin/resources/lifecycle", json=issue).json(),
                one.json(),
            )
            self.assertEqual(old, {t: self.dep.rows(t) for t in old})
            current_scopes = {
                r["scope_id"]: r for r in self.dep.rows("auth_budget_scopes")
            }
            self.assertTrue(
                all(current_scopes[r["scope_id"]] == r for r in legacy_scopes)
            )
            current_lots = {r["lot_id"]: r for r in self.dep.rows("auth_wallet_lots")}
            self.assertTrue(all(current_lots[r["lot_id"]] == r for r in lots))
            self.assertEqual(len(current_lots), 2)
            diag = D.post(
                admin,
                "/v1/admin/resources/diagnostics",
                json=dict(email="target@example.test"),
            ).json()
            self.assertTrue(diag["report"]["account_eligible"])
            self.assertEqual(
                diag["report"]["wallet"]["available_micro_cu"], "100000000"
            )
            self.assertTrue(diag["report"]["legacy_scopes"])
            with self.dep.http() as participant:
                self.dep.login(participant, "target")
                D.upload(participant)
            root = next(
                r
                for r in self.dep.rows("auth_resource_budgets")
                if r["scope_id"] == account.account_id and r["metric"] == "analysis"
            )
            self.assertEqual(root["spent"], 11)

    def prepare(self, c, edit):
        r = D.post(c, "/v1/admin/resources/lifecycle", json=edit)
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def test_capacity_approval_and_calendar_budget_fail_before_mutation(self):
        from apps.api.billing.policy import BudgetPolicy

        _, account, source, edit, issue = self.initialize()
        policy = BudgetPolicy(self.dep.store)
        with self.dep.http() as c:
            self.dep.admin_client(c)
            self.prepare(c, edit)
            before = {
                t: self.dep.rows(t)
                for t in (
                    "auth_accounts",
                    "auth_account_access_heads",
                    "auth_wallet_lots",
                    "auth_personal_access_commands",
                )
            }
            # Keep source budget versions authoritative for each negative case.
            for limit, code in [
                (5, "funding_capacity_insufficient"),
                (None, "funding_capacity_not_finite"),
            ]:
                with self.dep.store.transaction(readonly=True) as tx:
                    b = tx.connection.execute(
                        "SELECT version FROM auth_resource_budgets WHERE scope_id=%s AND metric='analysis'",
                        (source["scope_id"],),
                    ).fetchone()
                policy.set_budget(
                    source["scope_id"],
                    "analysis",
                    limit_units=limit,
                    expected_version=b["version"],
                    reason="test explicit source change",
                )
                with self.dep.store.transaction(readonly=True) as tx:
                    v = tx.connection.execute(
                        "SELECT version FROM auth_resource_budgets WHERE scope_id=%s AND metric='analysis'",
                        (source["scope_id"],),
                    ).fetchone()["version"]
                body = __import__("copy").deepcopy(issue)
                next(
                    b for b in body["funding"]["budgets"] if b["metric"] == "analysis"
                )["version"] = v
                r = D.post(c, "/v1/admin/resources/access-preview", json=body)
                self.assertEqual(r.status_code, 409, r.text)
                self.assertEqual(r.json()["detail"]["code"], code)
                self.assertEqual(before, {t: self.dep.rows(t) for t in before})
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "UPDATE auth_admin_access_funding_sources SET status='paused',version=version+1 WHERE scope_id=%s",
                    (source["scope_id"],),
                )
            r = D.post(c, "/v1/admin/resources/access-preview", json=issue)
            self.assertEqual(r.json()["detail"]["code"], "funding_not_approved")

    def test_issue_audit_failure_rolls_back_period_credit_mirrors_and_receipt(self):
        from unittest.mock import patch

        _, account, source, edit, issue = self.initialize()
        with self.dep.http() as c:
            self.dep.admin_client(c)
            self.prepare(c, edit)
            tables = (
                "auth_accounts",
                "auth_wallet_lots",
                "auth_account_access_heads",
                "auth_account_access_periods",
                "auth_account_access_events",
                "auth_personal_access_commands",
                "auth_budget_scopes",
                "auth_resource_budgets",
                "auth_account_resource_limits",
                "auth_audit_outbox",
            )
            before = {t: self.dep.rows(t) for t in tables}
            with patch(
                "apps.api.accounts.personal_access_admin.period_audit",
                side_effect=RuntimeError("private-driver-marker"),
            ):
                r = D.post(c, "/v1/admin/resources/lifecycle", json=issue)
            self.assertEqual(r.status_code, 503, r.text)
            self.assertNotIn("private-driver-marker", r.text)
            self.assertEqual(before, {t: self.dep.rows(t) for t in tables})

    def test_active_profile_is_not_replaced_by_prepared_revision_and_renewal_is_cas(
        self,
    ):
        from apps.api.billing.resource_contract import Allocation
        from tests.integration.test_arp03_lifecycle import AdminLifecycleTests

        _, account, source, edit, issue = self.initialize()
        with self.dep.http() as c:
            self.dep.admin_client(c)
            self.prepare(c, edit)
            first = D.post(c, "/v1/admin/resources/lifecycle", json=issue)
            self.assertEqual(first.status_code, 200, first.text)
            data = first.json()
            before_scopes = self.dep.rows("auth_budget_scopes")
            edit2 = __import__("copy").deepcopy(edit)
            edit2.update(
                expected_account_version=data["entitlement_version"],
                expected_profile_version=1,
                idempotency_key=uuid4().hex,
            )
            edit2["policy"]["limits"]["max_dataset_rows"] = 1
            self.prepare(c, edit2)
            with self.dep.http() as participant:
                self.dep.login(participant, "target")
                me = participant.get("/v1/auth/me").json()
                self.assertEqual(me["capabilities"]["max_dataset_rows"], 50000)
            renewed = __import__("copy").deepcopy(issue)
            renewed.update(
                expected_account_version=data["entitlement_version"],
                expected_profile_version=2,
                expected_access_version=1,
                expected_current_period_id=data["period_id"],
                idempotency_key=uuid4().hex,
                credit=dict(micro_cu=0),
            )
            second = D.post(c, "/v1/admin/resources/lifecycle", json=renewed)
            self.assertEqual(second.status_code, 200, second.text)
            self.assertNotEqual(data["period_id"], second.json()["period_id"])
            self.assertEqual(second.json()["access_version"], 2)
            self.assertEqual(
                second.json()["entitlement_version"], data["entitlement_version"] + 1
            )
            legacy = D.post(
                c,
                f"/v1/admin/resources/accounts/{account.account_id}/allocations",
                json=dict(
                    expected_version=second.json()["entitlement_version"],
                    idempotency_key=uuid4().hex,
                    api_period=self.dep.now.strftime("%Y-%m"),
                    limits=edit2["policy"]["limits"],
                    concurrency=1,
                    credit_micro_cu=0,
                    reason="Legacy bypass attempt",
                    expand_parent_budgets=False,
                ),
            )
            self.assertEqual(legacy.status_code, 409, legacy.text)
            self.assertEqual(
                legacy.json()["detail"]["code"], "personal_profile_managed"
            )
            with self.dep.http() as participant:
                self.dep.login(participant, "target")
                self.assertEqual(
                    participant.get("/v1/auth/me").json()["capabilities"][
                        "max_dataset_rows"
                    ],
                    1,
                )

    def test_uncertain_job_blocks_new_period_without_freeing_any_hold(self):
        from apps.api.workers.authority import WorkerAuthority
        from apps.api.billing.policy import BudgetPolicy

        identity, account, source, edit, issue = self.initialize()
        # An expired legacy CU counter must not constrain the new funding path.
        with self.dep.store.transaction(readonly=True) as tx:
            v = tx.connection.execute(
                "SELECT version FROM auth_resource_budgets WHERE scope_id=%s AND metric='cu'",
                (account.account_id,),
            ).fetchone()["version"]
        BudgetPolicy(self.dep.store).set_budget(
            account.account_id,
            "cu",
            limit_units=0,
            expected_version=v,
            reason="legacy ceiling not a funding leg",
        )
        with self.dep.http() as c, self.dep.http() as participant:
            self.dep.admin_client(c)
            self.prepare(c, edit)
            accepted = D.post(c, "/v1/admin/resources/lifecycle", json=issue)
            self.assertEqual(accepted.status_code, 200, accepted.text)
            self.dep.login(participant, "target")
            # Positive paid admission uses the real current session/authority and
            # ledger. PNG itself is currently unpriced and is tested separately.
            from apps.api.authentication.context import RequestContext
            from apps.api.billing.coordinator import ReservationCoordinator
            from apps.api.billing.contract import Admission, Cost

            with self.dep.store.transaction(readonly=True) as tx:
                live = tx.connection.execute(
                    "SELECT * FROM auth_sessions WHERE account_id=%s AND revoked_at IS NULL",
                    (account.account_id,),
                ).fetchone()
                current = tx.accounts.get(account.account_id)
                who = tx.identities.get(identity.subject_id)
            ctx = RequestContext(
                subject_id=str(identity.subject_id),
                account_id=str(account.account_id),
                tenant_id=str(current.tenant_id),
                auth_method="auth_session",
                auth_session_id=str(live["session_id"]),
                credential_id=str(live["session_id"]),
                subject_version=who.subject_version,
                entitlement_version=current.entitlement_version,
                scopes=frozenset(live["scopes"]),
            )
            paid = ReservationCoordinator(self.dep.store).reserve(
                ctx,
                Admission(
                    entry_id="api:GET:/v1/session/dataset",
                    resource_kind="stateless",
                    resource_id="paid-proof",
                    idempotency_key=uuid4().hex,
                    payload={},
                    cost=Cost(micro_cu=1, version="test/1"),
                    deadline=self.dep.now + timedelta(minutes=10),
                    slots=1,
                ),
            )
            with self.dep.store.transaction(readonly=True) as tx:
                cu = tx.connection.execute(
                    "SELECT s.kind FROM auth_reservation_allocations a JOIN auth_resource_budgets b USING(budget_id) JOIN auth_budget_scopes s USING(scope_id) WHERE a.reservation_id=%s AND a.metric='cu'",
                    (paid.reservation_id,),
                ).fetchall()
            self.assertEqual({x["kind"] for x in cu}, {"sponsor", "access_period"})
            ReservationCoordinator(self.dep.store).release(
                paid.reservation_id, expected_version=paid.version
            )
            D.upload(participant)
            confirmed = D.post(
                participant,
                "/v1/session/date-column",
                json=dict(column="date", confirmed=True),
            )
            self.assertEqual(confirmed.status_code, 200, confirmed.text)
            shown = participant.get("/v1/session/dataset")
            run = participant.get("/v1/progress/trace").json()["run_id"]
            render = D.post(
                participant,
                f"/v1/documentation/runs/{run}/visuals",
                json=dict(
                    view_id="upload.overview.tech_table",
                    expected_context_id=shown.headers["X-Visual-Context-Id"],
                ),
            )
            self.assertEqual(render.status_code, 202, render.text)
            row = self.dep.rows("auth_worker_jobs")[0]
            authority = WorkerAuthority(self.dep.store, self.dep.worker_key)
            claimed = authority.claim(row["worker_id"])
            authority.uncertain(row["worker_id"], expected_fence=claimed.fence)
            body = issue | dict(
                expected_account_version=accepted.json()["entitlement_version"],
                expected_access_version=1,
                expected_current_period_id=accepted.json()["period_id"],
                idempotency_key=uuid4().hex,
            )
            before = {
                t: self.dep.rows(t)
                for t in (
                    "auth_reservations",
                    "auth_worker_jobs",
                    "auth_usage_postings",
                    "auth_wallet_lots",
                    "auth_resource_budgets",
                    "auth_account_access_heads",
                )
            }
            r = D.post(c, "/v1/admin/resources/lifecycle", json=body)
            self.assertEqual(r.status_code, 409, r.text)
            self.assertEqual(r.json()["detail"]["code"], "access_transition_busy")
            self.assertEqual(before, {t: self.dep.rows(t) for t in before})

    def test_native_sql_guards_preserve_legacy_history_and_forbid_rewind_or_foreign_mirror(
        self,
    ):
        from apps.api.authentication.errors import RepositoryConflict

        _, account, source, edit, issue = self.initialize()
        with self.dep.http() as c:
            self.dep.admin_client(c)
            self.prepare(c, edit)
            r = D.post(c, "/v1/admin/resources/lifecycle", json=issue)
            self.assertEqual(r.status_code, 200, r.text)
            period = r.json()["period_id"]
            attempts = [
                (
                    "UPDATE auth_account_access_periods SET ends_at=ends_at+interval '1 day' WHERE period_id=%s",
                    (period,),
                ),
                (
                    "DELETE FROM auth_account_access_heads WHERE account_id=%s",
                    (account.account_id,),
                ),
                (
                    "UPDATE auth_account_access_heads SET version=version+1 WHERE account_id=%s",
                    (account.account_id,),
                ),
                (
                    "UPDATE auth_accounts SET plan_expires_at=plan_expires_at+interval '1 day',entitlement_version=entitlement_version+1 WHERE account_id=%s",
                    (account.account_id,),
                ),
                (
                    "UPDATE auth_budget_scopes SET ends_at=ends_at+interval '1 day',version=version+1 WHERE kind='grant' AND account_id=%s",
                    (account.account_id,),
                ),
                (
                    "UPDATE auth_personal_trials SET expires_at=expires_at+interval '1 day' WHERE account_id=%s",
                    (account.account_id,),
                ),
                (
                    "UPDATE auth_resource_budgets SET limit_units=limit_units+1,version=version+1 WHERE scope_id=(SELECT scope_id FROM auth_account_access_periods WHERE period_id=%s)",
                    (period,),
                ),
            ]
            for query, args in attempts:
                with self.subTest(query=query), self.assertRaises(RepositoryConflict):
                    with self.dep.store.transaction() as tx:
                        tx.connection.execute(query, args)

    def test_issue_is_blocked_until_runtime_enabled_and_does_not_create_credit(self):
        _, account, source, edit, issue = self.initialize()
        # Rebuild fixture without activation by dropping the fixture-only row via
        # schema recreation is unnecessary: disable its guard only in this test
        # transaction, then restore it before issuing HTTP.
        with self.dep.store.transaction() as tx:
            tx.connection.execute(
                "ALTER TABLE auth_personal_access_runtime DISABLE TRIGGER auth40_immutable"
            )
            tx.connection.execute("DELETE FROM auth_personal_access_runtime")
            tx.connection.execute(
                "ALTER TABLE auth_personal_access_runtime ENABLE TRIGGER auth40_immutable"
            )
        with self.dep.http() as c:
            self.dep.admin_client(c)
            self.prepare(c, edit)
            before = self.dep.rows("auth_wallet_lots")
            r = D.post(c, "/v1/admin/resources/lifecycle", json=issue)
            self.assertEqual(r.status_code, 409, r.text)
            self.assertEqual(r.json()["detail"]["code"], "access_resources_not_ready")
            self.assertFalse(self.dep.rows("auth_account_access_periods"))
            self.assertEqual(before, self.dep.rows("auth_wallet_lots"))

    def test_concurrent_replay_is_once_and_stale_issue_never_adds_credit(self):
        from concurrent.futures import ThreadPoolExecutor

        _, account, source, edit, issue = self.initialize()
        with self.dep.http() as one, self.dep.http() as two:
            self.dep.admin_client(one)
            two.cookies.update(one.cookies)
            self.prepare(one, edit)
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [
                    pool.submit(D.post, c, "/v1/admin/resources/lifecycle", json=issue)
                    for c in (one, two)
                ]
                results = [f.result() for f in futures]
            self.assertEqual(
                [r.status_code for r in results], [200, 200], [r.text for r in results]
            )
            self.assertEqual(results[0].json(), results[1].json())
            self.assertEqual(len(self.dep.rows("auth_account_access_periods")), 1)
            before = self.dep.rows("auth_wallet_lots")
            r = D.post(
                one,
                "/v1/admin/resources/lifecycle",
                json=issue | dict(idempotency_key=uuid4().hex),
            )
            self.assertEqual(r.status_code, 409, r.text)
            self.assertEqual(before, self.dep.rows("auth_wallet_lots"))

    def test_expiry_boundary_and_unapproved_source_never_fall_back_to_legacy(self):
        from apps.api.billing.policy import BudgetPolicy

        _, account, source, edit, issue = self.initialize()
        with self.dep.http() as admin, self.dep.http() as participant:
            self.dep.admin_client(admin)
            self.prepare(admin, edit)
            r = D.post(admin, "/v1/admin/resources/lifecycle", json=issue)
            self.assertEqual(r.status_code, 200, r.text)
            self.dep.login(participant, "target")
            from apps.api.accounts.personal_access import binding
            from apps.api.authentication.context import AuthHTTPException

            with self.dep.store.transaction(readonly=True) as tx:
                before_end = binding(tx.connection, account.account_id)
                with self.assertRaises(AuthHTTPException) as expired:
                    binding(
                        tx.connection,
                        account.account_id,
                        validate_lifetime=True,
                        now=before_end["ends_at"],
                    )
                self.assertEqual(
                    expired.exception.detail["code"], "budget_scope_inactive"
                )
            # Current period remains visible; canonical consumption refuses it.
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "UPDATE auth_admin_access_funding_sources SET status='paused',version=version+1 WHERE scope_id=%s",
                    (source["scope_id"],),
                )
            denied = previous.AdminResourceTests.raw_upload(self, participant)
            self.assertEqual(denied.status_code, 403, denied.text)
            self.assertEqual(denied.json()["detail"]["code"], "funding_not_approved")
            self.assertEqual(len(self.dep.rows("auth_account_access_periods")), 1)
