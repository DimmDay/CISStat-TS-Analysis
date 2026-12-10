"""Native ARP-00 snapshot of expired personal trial, with no writes or repair."""

import json
import os
import subprocess
import sys
from pathlib import Path
import unittest
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from unittest.mock import patch

import psycopg
from psycopg import sql
from apps.api.authentication.storage import PostgresAccessStore
from apps.api.billing.unlimited_migrations import apply_migration
from apps.api.authentication.personal_demo import enroll
from apps.api.accounts.lifecycle import AccountLifecycle, AccountChange
from scripts.arp00.inspect_account import read_report

DSN = os.environ.get("CISSTAT_AUTH_TEST_DSN")


@unittest.skipUnless(DSN, "disposable PostgreSQL required")
class DiagnosticSQLTests(unittest.TestCase):
    def setUp(self):
        self.schema = "arp00_" + uuid4().hex
        with psycopg.connect(DSN, autocommit=True) as c:
            c.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(self.schema)))
        self.addCleanup(self.cleanup)
        self.store = PostgresAccessStore(DSN, schema=self.schema)
        with self.store.transaction() as tx:
            apply_migration(tx.connection)
            self.user = tx.identities.create()
            self.account = tx.accounts.create(self.user.subject_id, plan="starter")
            tx.identities.link_external(
                self.user.subject_id,
                "operator-test",
                "external-secret-marker",
                email="target@example.test",
                email_verified=True,
            )
        self.now = datetime.now(timezone.utc)

    def cleanup(self):
        with psycopg.connect(DSN, autocommit=True) as c:
            c.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(self.schema))
            )

    def report(self, **kw):
        return read_report(DSN, schema=self.schema, email="TARGET@example.test", **kw)

    def trial(self, age=15):
        with self.store.transaction() as tx, patch(
            "apps.api.billing.wallet._clock",
            return_value=self.now - timedelta(days=age),
        ):
            issued = self.now - timedelta(days=age)
            self.assertTrue(
                enroll(
                    tx.connection,
                    self.store,
                    self.user.subject_id,
                    self.account.account_id,
                    "target@example.test",
                    issued,
                )
            )

    def fingerprint(self):
        # Include every table, credentials/receipts/audit/postings as well as policy.
        with self.store.transaction(readonly=True) as tx:
            names = tx.connection.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname=%s", (self.schema,)
            ).fetchall()
            return {
                r["tablename"]: sorted(
                    json.dumps(row, default=str, sort_keys=True)
                    for row in tx.connection.execute(
                        sql.SQL("SELECT * FROM {}").format(
                            sql.Identifier(r["tablename"])
                        )
                    ).fetchall()
                )
                for r in names
            }

    def test_expired_trial_is_diagnosed_without_changing_any_row_or_leaking(self):
        self.trial()
        before = self.fingerprint()
        one = self.report()
        two = self.report()
        self.assertEqual(one["status"], "complete")
        self.assertEqual(one["account"]["account_id"], str(self.account.account_id))
        self.assertEqual(one["account"]["plan"], "starter")
        self.assertFalse(one["allocation"]["can_allocate"])
        self.assertIn(
            "account_expired", [r["code"] for r in one["allocation"]["reasons"]]
        )
        self.assertIn(
            "scope_expired", [r["code"] for r in one["allocation"]["reasons"]]
        )
        self.assertIn(
            "account_expired",
            [r["code"] for r in one["account_selection"][0]["reasons"]],
        )
        self.assertEqual(len(one["trials"]), 1)
        self.assertEqual(one["wallet"]["available_micro_cu"], "0")
        self.assertEqual(one["wallet"]["expired_available_micro_cu"], "100000000")
        self.assertEqual(one["scopes"][-1]["kind"], "grant")
        self.assertEqual(one["scopes"][0]["kind"], "sponsor")
        self.assertEqual(one["scopes"][-1]["parent_id"], str(self.account.account_id))
        self.assertEqual(
            one["transaction"], {"read_only": True, "isolation": "repeatable read"}
        )
        text = json.dumps(one)
        for forbidden in (
            "external-secret-marker",
            "email_hash",
            "token",
            "password",
            "payload",
            DSN,
        ):
            self.assertNotIn(forbidden, text)
        self.assertEqual(before, self.fingerprint())
        one.pop("observed_at")
        two.pop("observed_at")
        self.assertEqual(one, two)

    def test_active_account_expired_grant_does_not_explain_login_denial(self):
        self.trial()
        a = self.account
        with self.store.transaction() as tx:
            current = tx.accounts.get(a.account_id)
        AccountLifecycle(self.store).change(
            a.account_id,
            expected_version=current.entitlement_version,
            change=AccountChange(plan_expires_at=self.now + timedelta(days=2)),
            reason="test explicit expiry",
        )
        report = self.report()
        self.assertTrue(report["account_selection"][0]["eligible"])
        self.assertFalse(report["allocation"]["can_allocate"])
        self.assertEqual(
            [r["code"] for r in report["allocation"]["reasons"]], ["scope_expired"]
        )

    def test_multiple_accounts_include_inactive_and_require_explicit_selection(self):
        with self.store.transaction() as tx:
            other = tx.accounts.create(self.user.subject_id, plan="starter")
        result = self.report()
        self.assertEqual(result["status"], "account_selection_required")
        self.assertEqual(len(result["accounts"]), 2)
        result = self.report(account_id=other.account_id)
        self.assertEqual(result["account"]["account_id"], str(other.account_id))
        self.assertEqual(result["scope_state"], "not_provisioned")
        self.assertTrue(result["allocation"]["can_allocate"])
        self.assertEqual(
            len(self.fingerprint()["auth_budget_scopes"]), 1
        )  # shared pilot only
        self.assertFalse(any(s["kind"] == "account" for s in result["scopes"]))

    def test_revoked_membership_suspended_identity_remain_visible(self):
        self.trial(age=1)
        with self.store.transaction() as tx:
            other = tx.identities.create()
            account = tx.accounts.get(self.account.account_id)
            account = tx.accounts.update(
                account.account_id,
                expected_version=account.entitlement_version,
                account_type="multi",
                seats=2,
            )
            account = tx.accounts.add_member(
                account.account_id,
                other.subject_id,
                expected_version=account.entitlement_version,
            )
            tx.accounts.update_member(
                self.account.account_id,
                other.subject_id,
                expected_version=tx.accounts.get(
                    self.account.account_id
                ).entitlement_version,
                account_role="owner",
            )
            tx.accounts.update_member(
                self.account.account_id,
                self.user.subject_id,
                expected_version=tx.accounts.get(
                    self.account.account_id
                ).entitlement_version,
                status="revoked",
            )
            tx.identities.set_status(
                self.user.subject_id, "suspended", expected_version=1
            )
        report = self.report()
        self.assertEqual(report["memberships"][0]["status"], "revoked")
        codes = [r["code"] for r in report["account_selection"][0]["reasons"]]
        self.assertIn("membership_revoked", codes)
        self.assertIn("identity_suspended", codes)
        # Existing resource panel targets any active person member, not only searched subject.
        self.assertTrue(report["allocation"]["can_allocate"])

    def test_unverified_and_ambiguous_email_are_never_merged(self):
        with self.store.transaction() as tx:
            tx.identities.link_external(
                self.user.subject_id,
                "other-provider",
                "subject-secret-marker",
                email="target@example.test",
                email_verified=False,
            )
        self.assertEqual(
            self.report()["status"], "complete"
        )  # duplicate same subject is fine
        with self.store.transaction() as tx:
            other = tx.identities.create()
            tx.identities.link_external(
                other.subject_id,
                "other-provider",
                "another",
                email="target@example.test",
                email_verified=True,
            )
        self.assertEqual(self.report()["status"], "email_ambiguous")
        # An account UUID must not silently resolve an ambiguous email binding.
        self.assertEqual(
            self.report(account_id=self.account.account_id)["status"], "email_ambiguous"
        )
        self.assertEqual(
            read_report(DSN, schema=self.schema, email="absent@example.test")["status"],
            "email_not_found",
        )

    def test_locked_wallet_exhausted_budget_and_scope_pause_are_distinct(self):
        self.trial(age=1)
        from apps.api.billing.wallet import WalletService
        from apps.api.billing.policy import BudgetPolicy

        with self.store.transaction(readonly=True) as tx:
            wallet = tx.connection.execute(
                "SELECT wallet_id,version FROM auth_wallets WHERE account_id=%s",
                (self.account.account_id,),
            ).fetchone()
        WalletService(self.store).set_status(
            wallet["wallet_id"],
            expected_version=wallet["version"],
            status="locked",
            reason="test",
        )
        with self.store.transaction(readonly=True) as tx:
            b = tx.connection.execute(
                "SELECT b.scope_id,b.version FROM auth_resource_budgets b JOIN auth_budget_scopes s USING(scope_id) WHERE s.account_id=%s AND s.kind='grant' AND b.metric='analysis'",
                (self.account.account_id,),
            ).fetchone()
        BudgetPolicy(self.store).set_budget(
            b["scope_id"],
            "analysis",
            limit_units=0,
            expected_version=b["version"],
            reason="test",
        )
        report = self.report()
        self.assertTrue(report["allocation"]["can_allocate"])
        self.assertTrue(report["account_selection"][0]["eligible"])
        self.assertEqual(report["wallet"]["status"], "locked")
        self.assertIn(
            "wallet_locked", [r["code"] for r in report["resource_observations"]]
        )
        self.assertIn(
            "budget_exhausted", [r["code"] for r in report["resource_observations"]]
        )
        self.assertEqual(report["admission"], "not_evaluated")
        with self.store.transaction() as tx:
            tx.connection.execute(
                "UPDATE auth_budget_scopes SET status='paused',version=version+1 WHERE scope_id=%s",
                (self.account.account_id,),
            )
        report = self.report()
        self.assertEqual(
            [r["code"] for r in report["allocation"]["reasons"]], ["scope_paused"]
        )

    def test_read_only_enforced_by_postgres_and_snapshot_does_not_change(self):
        from apps.api.billing.unlimited_migrations import check_schema

        def probe(c):
            check_schema(c)
            first = c.execute(
                "SELECT status FROM auth_accounts WHERE account_id=%s",
                (self.account.account_id,),
            ).fetchone()["status"]
            with self.store.transaction() as tx:
                current = tx.accounts.get(self.account.account_id)
                tx.accounts.update(
                    current.account_id,
                    expected_version=current.entitlement_version,
                    status="suspended",
                )
            self.assertEqual(
                c.execute(
                    "SELECT status FROM auth_accounts WHERE account_id=%s",
                    (self.account.account_id,),
                ).fetchone()["status"],
                first,
            )
            with self.assertRaises(psycopg.errors.ReadOnlySqlTransaction):
                with c.transaction():
                    c.execute(
                        "UPDATE auth_accounts SET status='active' WHERE account_id=%s",
                        (self.account.account_id,),
                    )

        with patch(
            "apps.api.billing.unlimited_migrations.check_schema", side_effect=probe
        ):
            report = self.report()
        self.assertEqual(report["account"]["status"], "active")

    def test_unknown_account_and_missing_schema_fail_without_repair(self):
        result = read_report(DSN, account_id=uuid4(), schema=self.schema)
        self.assertEqual(result["status"], "account_not_found")
        from apps.api.authentication.errors import AuthSchemaNotReady

        with self.assertRaises(AuthSchemaNotReady):
            read_report(DSN, account_id=self.account.account_id, schema="missing_arp00")

    def test_unverified_binding_is_visible_without_claiming_login_success(self):
        with self.store.transaction() as tx:
            tx.connection.execute(
                "UPDATE auth_external_identities SET email_verified=false WHERE subject_id=%s",
                (self.user.subject_id,),
            )
        with patch.dict(
            os.environ, {"CISSTAT_AUTH_LOCKDOWN": "nonpublic-switch-value"}
        ):
            report = self.report()
        self.assertTrue(report["entry_lockdown"])
        self.assertNotIn("nonpublic-switch-value", json.dumps(report))
        self.assertFalse(report["identities"][0]["email_verified"])
        self.assertEqual(
            report["email_lookup"]["reasons"][0]["code"], "email_unverified"
        )
        self.assertFalse(report["email_lookup"]["eligible"])
        self.assertTrue(report["account_selection"][0]["eligible"])

    def test_cli_stdin_runs_in_api_like_cwd_without_script_install_or_secret_output(
        self,
    ):
        from psycopg.conninfo import make_conninfo

        name = "arp00_cli_" + uuid4().hex
        with psycopg.connect(DSN, autocommit=True) as c:
            c.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        target = make_conninfo(DSN, dbname=name)
        try:
            store = PostgresAccessStore(target)
            with store.transaction() as tx:
                apply_migration(tx.connection)
                user = tx.identities.create()
                account = tx.accounts.create(user.subject_id, plan="starter")
                tx.identities.link_external(
                    user.subject_id,
                    "test",
                    "not-public-subject",
                    email="stdin@example.test",
                    email_verified=True,
                )
            root = Path(__file__).resolve().parents[2]
            source = (root / "scripts/arp00/inspect_account.py").read_text(
                encoding="utf-8"
            )
            env = {**os.environ, "CISSTAT_AUTH_DATABASE_URL": target}
            executed = subprocess.run(
                [sys.executable, "-", "--email", "stdin@example.test"],
                input=source,
                cwd=root,
                env=env,
                text=True,
                capture_output=True,
                timeout=30,
            )
            self.assertEqual(executed.returncode, 0, executed.stdout + executed.stderr)
            report = json.loads(executed.stdout)
            self.assertEqual(report["account"]["account_id"], str(account.account_id))
            self.assertNotIn(target, executed.stdout + executed.stderr)
            self.assertNotIn("not-public-subject", executed.stdout + executed.stderr)
            self.assertEqual(executed.stderr, "")
            file_run = subprocess.run(
                [
                    sys.executable,
                    str(root / "scripts/arp00/inspect_account.py"),
                    "--account-id",
                    str(account.account_id),
                ],
                cwd=root.parent,
                env=env,
                text=True,
                capture_output=True,
                timeout=30,
            )
            self.assertEqual(file_run.returncode, 0, file_run.stdout + file_run.stderr)
            self.assertEqual(
                json.loads(file_run.stdout)["account"]["account_id"],
                str(account.account_id),
            )
            self.assertNotIn("email_lookup", json.loads(file_run.stdout))
            self.assertNotIn(target, file_run.stdout + file_run.stderr)
            self.assertEqual(file_run.stderr, "")
            # Missing schema produces only a stable safe code at the executable boundary.
            with store.transaction() as tx:
                tx.connection.execute(
                    "UPDATE auth_schema_versions SET checksum='invalid' WHERE version='0039_resource_unlimited'"
                )
            failed = subprocess.run(
                [sys.executable, "-", "--email", "stdin@example.test"],
                input=source,
                cwd=root,
                env=env,
                text=True,
                capture_output=True,
                timeout=30,
            )
            self.assertEqual(failed.returncode, 1)
            self.assertEqual(
                json.loads(failed.stdout), {"code": "auth_schema_not_ready"}
            )
            self.assertEqual(failed.stderr, "")
        finally:
            with psycopg.connect(DSN, autocommit=True) as c:
                c.execute(
                    sql.SQL("DROP DATABASE {} WITH (FORCE)").format(
                        sql.Identifier(name)
                    )
                )
