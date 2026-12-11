"""ARP-05 actual named HTTP read-model, then existing atomic writer/consumers."""

import os
import unittest
from uuid import uuid4
from unittest.mock import patch
from tests.integration import test_arp04_resources as period_fixture
from tests.integration import test_admin_resources as previous

D = previous.D
BASE = "/v1/admin/resources"


@unittest.skipUnless(
    os.environ.get("CISSTAT_AUTH_TEST_DSN"), "disposable PostgreSQL required"
)
class ProfileFormTests(unittest.TestCase):
    setUp = previous.AdminResourceTests.setUp
    user = previous.AdminResourceTests.user
    initialize = period_fixture.PersonalPeriodTests.initialize
    prepare = period_fixture.PersonalPeriodTests.prepare

    def context(self, c, account, identity, **extra):
        return D.post(
            c,
            BASE + "/access-context",
            json=dict(
                account_id=str(account.account_id),
                subject_id=str(identity.subject_id),
                **extra,
            ),
        )

    def test_expired_trial_form_reads_prepared_source_and_issues_exact_preview(self):
        identity, account, source, edit, issue = self.initialize()
        with self.dep.http() as c:
            self.dep.admin_client(c)
            before = {
                t: self.dep.rows(t)
                for t in (
                    "auth_accounts",
                    "auth_personal_trials",
                    "auth_budget_scopes",
                    "auth_resource_budgets",
                    "auth_wallet_lots",
                    "auth_personal_access_commands",
                    "auth_account_access_heads",
                )
            }
            r = self.context(
                c, account, identity, funding_scope_id=str(source["scope_id"])
            )
            self.assertEqual(r.status_code, 200, r.text)
            ctx = r.json()
            self.assertEqual(ctx["prepared_profile_version"], 0)
            self.assertIsNone(ctx["prepared_policy"])
            self.assertTrue(ctx["runtime_enabled"])
            self.assertEqual(
                ctx["account"]["entitlement_version"], edit["expected_account_version"]
            )
            self.assertEqual(
                ctx["identity"]["subject_version"], edit["expected_subject_version"]
            )
            self.assertEqual(ctx["source"]["scope_id"], str(source["scope_id"]))
            self.assertEqual(before, {t: self.dep.rows(t) for t in before})
            saved = self.prepare(c, edit)
            ctx = self.context(
                c, account, identity, funding_scope_id=str(source["scope_id"])
            ).json()
            self.assertEqual(ctx["prepared_policy"], edit["policy"])
            self.assertEqual(ctx["prepared_profile_version"], saved["profile_version"])
            self.assertIsNone(ctx["access_period"])
            self.assertIsNone(ctx["active_policy"])
            # Browser sends only authoritative versions read from this endpoint.
            issue["funding"] = dict(
                scope_id=ctx["source"]["scope_id"],
                expected_version=ctx["source"]["version"],
                budgets=[
                    {k: b[k] for k in ("metric", "period", "version")}
                    for b in ctx["source"]["budgets"]
                ],
            )
            p = D.post(c, BASE + "/access-preview", json=issue)
            self.assertEqual(p.status_code, 200, p.text)
            self.assertEqual(p.json()["remaining_analyses"], 10)
            r = D.post(c, BASE + "/lifecycle", json=issue)
            self.assertEqual(r.status_code, 200, r.text)
            ctx = self.context(c, account, identity).json()
            self.assertEqual(ctx["active_policy"], edit["policy"])
            self.assertEqual(ctx["access_period"]["period_id"], r.json()["period_id"])
            with self.dep.http() as user:
                self.dep.login(user, "target")
                D.upload(user)

    def test_binding_and_security_refuse_before_funding_and_do_not_create_rows(self):
        identity, account, _, _, _ = self.initialize()
        with self.dep.http() as c:
            anonymous = self.context(c, account, identity)
            self.assertEqual(anonymous.status_code, 401, anonymous.text)
            self.dep.admin_client(c)
            bad = D.post(
                c,
                BASE + "/access-context",
                json=dict(account_id=str(uuid4()), subject_id=str(identity.subject_id)),
            )
            self.assertEqual(bad.status_code, 404, bad.text)
            bad = D.post(
                c,
                BASE + "/access-context",
                json=dict(account_id=str(account.account_id), subject_id=str(uuid4())),
            )
            self.assertEqual(bad.status_code, 404, bad.text)
            no_csrf = c.post(
                BASE + "/access-context",
                json=dict(
                    account_id=str(account.account_id),
                    subject_id=str(identity.subject_id),
                ),
                headers={"Origin": previous.fixture.STANDALONE},
            )
            self.assertEqual(no_csrf.status_code, 403)
            with self.dep.store.read_snapshot() as tx:
                with self.assertRaises(Exception):
                    tx.connection.execute("UPDATE auth_accounts SET status=status")
            self.assertFalse(self.dep.rows("auth_account_access_heads"))
        self.user("activeowner")
        with self.dep.http() as owner:
            self.dep.login(owner, "activeowner")
            self.assertIn(
                self.context(owner, account, identity).status_code, (401, 403)
            )

    def test_only_approved_sources_no_auto_approval_and_projection_is_sanitized(self):
        identity, account, source, _, _ = self.initialize()
        from apps.api.accounts.personal_access_ops import source_status

        source_status(
            source["scope_id"],
            expected_version=source["version"],
            expected_approval_version=1,
            status="paused",
            reason="test pause",
            store=self.dep.store,
        )
        with self.dep.http() as c:
            self.dep.admin_client(c)
            r = self.context(c, account, identity)
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json()["sources"], [])
            self.assertIsNone(r.json()["source"])
            r = self.context(
                c, account, identity, funding_scope_id=str(source["scope_id"])
            )
            self.assertEqual(r.status_code, 404, r.text)
            self.assertNotIn("reason", r.text)
            self.assertFalse(self.dep.rows("auth_account_access_heads"))

    def test_actual_snapshot_is_read_only_consistent_and_safe_on_failure(self):
        identity, account, _, _, _ = self.initialize()
        from apps.api.accounts.profile_context import ProfileContextService

        original = ProfileContextService.project
        flags = []

        def observe(service, c, *args):
            flags.append(
                c.execute(
                    "SELECT current_setting('transaction_read_only') AS ro,current_setting('transaction_isolation') AS isolation"
                ).fetchone()
            )
            result = original(service, c, *args)
            with self.dep.store.transaction() as other:
                other.connection.execute(
                    "UPDATE auth_accounts SET status='suspended',entitlement_version=entitlement_version+1 WHERE account_id=%s",
                    (account.account_id,),
                )
            self.assertEqual(original(service, c, *args), result)
            return result

        with self.dep.http() as c:
            self.dep.admin_client(c)
            with patch.object(ProfileContextService, "project", observe):
                r = self.context(c, account, identity)
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(list(flags[0].values()), ["on", "repeatable read"])
            with patch.object(
                ProfileContextService,
                "project",
                side_effect=RuntimeError("PRIVATE-driver-marker"),
            ):
                r = self.context(c, account, identity)
            self.assertEqual(r.status_code, 503)
            self.assertNotIn("PRIVATE", r.text)

    def test_source_list_is_bounded_and_exact_uuid_can_select_outside_first_page(self):
        identity, account, _, _, _ = self.initialize()
        # Trusted disposable fixture: independent approved roots, no budget or access issuance.
        ids = sorted([uuid4() for _ in range(102)], key=str)
        with self.dep.store.transaction() as tx:
            for sid in ids:
                tx.connection.execute(
                    "INSERT INTO auth_budget_scopes(scope_id,kind,starts_at) VALUES(%s,'sponsor',clock_timestamp())",
                    (sid,),
                )
                tx.connection.execute(
                    "INSERT INTO auth_admin_access_funding_sources(scope_id,actor,reason) VALUES(%s,'fixture','bounded test source')",
                    (sid,),
                )
        with self.dep.http() as c:
            self.dep.admin_client(c)
            result = self.context(c, account, identity).json()
            self.assertEqual(len(result["sources"]), 100)
            self.assertTrue(result["sources_truncated"])
            chosen = str(ids[-1])
            self.assertNotIn(chosen, [s["scope_id"] for s in result["sources"]])
            exact = self.context(c, account, identity, funding_scope_id=chosen)
            self.assertEqual(exact.status_code, 200, exact.text)
            self.assertEqual(exact.json()["source"]["scope_id"], chosen)
            for field in ("reason", "actor", "approval", "email_hash", "tenant_id"):
                self.assertNotIn(field, exact.json()["source"])
            self.assertFalse(self.dep.rows("auth_account_access_heads"))

    def test_selected_budget_overflow_refuses_instead_of_truncating_versions(self):
        identity, account, source, _, _ = self.initialize()
        from apps.api.billing.policy import BudgetPolicy

        policy = BudgetPolicy(self.dep.store)
        for n in range(130):
            policy.set_budget(
                source["scope_id"],
                "api",
                period=f"{2000+n//12}-{1+n%12:02}",
                limit_units=1000,
                reason="test bounded context",
            )
        with self.dep.http() as c:
            self.dep.admin_client(c)
            r = self.context(
                c, account, identity, funding_scope_id=str(source["scope_id"])
            )
            self.assertEqual(r.status_code, 409, r.text)
            self.assertEqual(r.json()["detail"]["code"], "funding_context_too_large")
            self.assertFalse(self.dep.rows("auth_account_access_heads"))
