"""ARP-00 operator boundary: no raw arguments, secrets or driver failures."""

import io
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

from scripts.arp00.inspect_account import main, account_reasons, scope_reasons


class OperatorBoundaryTests(unittest.TestCase):
    def run_cli(self, args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(args)
        return code, out.getvalue(), err.getvalue()

    def test_bad_arguments_never_echo_values(self):
        for args in (
            [],
            ["--account-id", "secret-marker"],
            ["--dsn", "secret-marker"],
            ["--email", "secret-marker"],
            ["--email", "a@b.test\nsecret-marker"],
        ):
            with self.subTest(args=args):
                code, out, err = self.run_cli(args)
                self.assertEqual(code, 2)
                self.assertNotIn("secret-marker", out + err)
                self.assertIn("invalid_arguments", out + err)

    def test_no_dsn_is_safe_failure(self):
        with patch.dict(os.environ, {}, clear=True):
            code, out, err = self.run_cli(["--email", "test@example.test"])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["code"], "auth_store_unavailable")
        self.assertEqual(err, "")

    def test_driver_error_and_invalid_dsn_do_not_escape(self):
        with patch.dict(
            os.environ, {"CISSTAT_AUTH_DATABASE_URL": "secret-dsn-marker"}
        ), patch(
            "scripts.arp00.inspect_account.read_report",
            side_effect=RuntimeError("secret-driver-marker"),
        ):
            code, out, err = self.run_cli(["--email", "test@example.test"])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["code"], "diagnostic_unavailable")
        self.assertNotIn("secret-", out + err)

    def test_selection_needed_is_nonzero_but_keeps_safe_candidates(self):
        with patch.dict(os.environ, {"DATABASE_URL": "internal-test-dsn"}), patch(
            "scripts.arp00.inspect_account.read_report",
            return_value={"status": "account_selection_required", "accounts": []},
        ):
            code, out, err = self.run_cli(["--email", "test@example.test"])
        self.assertEqual(code, 3)
        self.assertEqual(json.loads(out)["status"], "account_selection_required")
        self.assertEqual(err, "")


class LifetimeBoundaryTests(unittest.TestCase):
    def test_expiry_is_half_open_and_instants_are_timezone_independent(self):
        now = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)
        account = dict(account_id=uuid4(), status="active", plan_expires_at=now)
        scope = dict(
            scope_id=uuid4(),
            kind="grant",
            status="active",
            starts_at=now - timedelta(days=1),
            ends_at=now,
        )
        self.assertEqual(
            [r["code"] for r in account_reasons(account, now)], ["account_expired"]
        )
        self.assertEqual(
            [r["code"] for r in scope_reasons([scope], now)], ["scope_expired"]
        )
        before = (now - timedelta(microseconds=1)).astimezone(
            timezone(timedelta(hours=3))
        )
        self.assertEqual(account_reasons(account, before), [])
        self.assertEqual(scope_reasons([scope], before), [])
        self.assertEqual(
            [
                r["code"]
                for r in scope_reasons(
                    [dict(scope, starts_at=now + timedelta(days=1), ends_at=None)], now
                )
            ],
            ["scope_not_started"],
        )


class StrictRegressionGateTests(unittest.TestCase):
    def test_missing_arp00_suite_is_not_masked_by_existing_native_tests(self):
        from scripts.admin_resources.verify_postgres import main as gate

        existing = unittest.TestSuite([unittest.FunctionTestCase(lambda: None)])
        with patch.dict(os.environ, {"CISSTAT_AUTH_TEST_DSN": "test-only"}), patch(
            "unittest.defaultTestLoader.discover",
            side_effect=[
                existing,
                unittest.TestSuite(),
                unittest.TestSuite([unittest.FunctionTestCase(lambda: None)]),
                unittest.TestSuite([unittest.FunctionTestCase(lambda: None)]),
                unittest.TestSuite([unittest.FunctionTestCase(lambda: None)]),
                unittest.TestSuite([unittest.FunctionTestCase(lambda: None)]),
                unittest.TestSuite([unittest.FunctionTestCase(lambda: None)]),
            ],
        ), patch("unittest.TextTestRunner.run") as run:
            self.assertEqual(gate(), 1)
            run.assert_not_called()

    def test_skipped_arp00_evidence_is_not_a_pass(self):
        from scripts.admin_resources.verify_postgres import main as gate
        from types import SimpleNamespace

        with patch.dict(os.environ, {"CISSTAT_AUTH_TEST_DSN": "test-only"}), patch(
            "unittest.defaultTestLoader.discover",
            side_effect=[
                unittest.TestSuite([unittest.FunctionTestCase(lambda: None)])
                for _ in range(9)  # PA-11 adds the mandatory operation-removal native suite
            ],
        ), patch(
            "unittest.TextTestRunner.run",
            return_value=SimpleNamespace(
                wasSuccessful=lambda: True, testsRun=5, skipped=[("arp00", "skip")]
            ),
        ):
            self.assertEqual(gate(), 1)
