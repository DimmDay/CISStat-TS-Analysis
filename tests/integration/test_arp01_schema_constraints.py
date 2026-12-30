"""ARP-01 migration decision evidence on actual current PostgreSQL schema.

The diagnostic fixture keeps legacy scope/receipt/lot guards. The repository's
global migration head includes PA-07 workspaces, PA-11 removals and PA-13 decisions.
"""

import os
import unittest
from datetime import timedelta
from uuid import uuid4

from apps.api.authentication.errors import RepositoryConflict
from tests.integration import test_arp00_diagnostics as fixture


@unittest.skipUnless(os.environ.get("CISSTAT_AUTH_TEST_DSN"), "disposable PG required")
class LegacySchemaDecisionTests(unittest.TestCase):
    setUp = fixture.DiagnosticSQLTests.setUp
    cleanup = fixture.DiagnosticSQLTests.cleanup
    trial = fixture.DiagnosticSQLTests.trial
    fingerprint = fixture.DiagnosticSQLTests.fingerprint

    def test_latest_schema_and_legacy_uniqueness_are_real_not_assumed(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[2]
        migrations = list(
            (root / "apps/api/migrations").glob("[0-9][0-9][0-9][0-9]_*.sql")
        )
        numbers = [int(p.name[:4]) for p in migrations]
        self.assertEqual(
            max(numbers),
            43,
            "Re-review/reserve migration number when the chain changes",
        )
        self.assertEqual(
            sorted(p.name for p in migrations if int(p.name[:4]) == 41),
            ["0041_research_workspaces.sql"],
            "PA-07 reserves 0041 exclusively for research workspaces",
        )
        self.assertEqual(
            sorted(p.name for p in migrations if int(p.name[:4]) == 42),
            ["0042_admin_worker_deletions.sql"],
            "PA-11 reserves 0042 exclusively for immutable worker removals",
        )
        self.assertEqual(
            sorted(p.name for p in migrations if int(p.name[:4]) == 43),
            ["0043_admin_hold_decisions.sql"],
            "PA-13 reserves 0043 exclusively for immutable hold decisions",
        )
        with self.store.transaction(readonly=True) as tx:
            c = tx.connection
            self.assertTrue(
                c.execute(
                    "SELECT 1 FROM auth_schema_versions WHERE version='0039_resource_unlimited'"
                ).fetchone()
            )
            names = {
                r["indexname"]
                for r in c.execute(
                    "SELECT indexname FROM pg_indexes WHERE schemaname=%s",
                    (self.schema,),
                ).fetchall()
            }
            self.assertTrue({"auth12_account_scope", "auth12_grant_scope"} <= names)
            self.assertTrue(
                c.execute(
                    "SELECT 1 FROM pg_trigger WHERE tgrelid='auth_budget_scopes'::regclass AND tgname='auth12_scope_guard' AND tgenabled IN ('O','A')"
                ).fetchone()
            )

    def test_new_period_cannot_be_a_rewritten_trial_or_second_legacy_grant(self):
        self.trial()
        before = self.fingerprint()
        with self.store.transaction(readonly=True) as tx:
            old = tx.connection.execute(
                "SELECT scope_id FROM auth_budget_scopes WHERE account_id=%s AND kind='grant'",
                (self.account.account_id,),
            ).fetchone()["scope_id"]
        for query, args in (
            (
                "UPDATE auth_budget_scopes SET ends_at=%s,version=version+1 WHERE scope_id=%s",
                (self.now + timedelta(days=14), old),
            ),
            (
                "INSERT INTO auth_budget_scopes(scope_id,kind,parent_id,account_id,starts_at,ends_at) VALUES(%s,'grant',%s,%s,%s,%s)",
                (
                    uuid4(),
                    self.account.account_id,
                    self.account.account_id,
                    self.now,
                    self.now + timedelta(days=14),
                ),
            ),
            (
                "UPDATE auth_budget_scopes SET parent_id=NULL,version=version+1 WHERE scope_id=%s",
                (self.account.account_id,),
            ),
            (
                "UPDATE auth_personal_trials SET expires_at=%s WHERE account_id=%s",
                (self.now + timedelta(days=14), self.account.account_id),
            ),
            (
                "UPDATE auth_wallet_lots SET expires_at=%s,version=version+1 WHERE account_id=%s",
                (self.now + timedelta(days=14), self.account.account_id),
            ),
        ):
            with self.subTest(query=query), self.assertRaises(RepositoryConflict):
                with self.store.transaction() as tx:
                    tx.connection.execute(query, args)
        self.assertEqual(before, self.fingerprint())
