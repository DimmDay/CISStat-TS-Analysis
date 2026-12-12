"""ARP06: no denial classifier can become authorization or empty native evidence."""

import unittest
from unittest.mock import Mock, patch


class RefusalProjectionTests(unittest.TestCase):
    def test_uniform_foreign_and_bounded_consensus(self):
        from apps.api.authentication.entry_denial import login_denial_code
        from datetime import UTC, datetime

        c = Mock()
        for rows, explicit, expected in [
            ([], None, "login_account_missing"),
            ([], "foreign", "account_access_denied"),
            ([{"code": "account_expired"}], None, "account_expired"),
            (
                [{"code": "account_closed"}, {"code": "account_expired"}],
                None,
                "login_accounts_unavailable",
            ),
            ([{"code": "unrecognized"}], None, "account_access_denied"),
        ]:
            c.execute.return_value.fetchall.return_value = rows
            self.assertEqual(
                login_denial_code(c, "verified-subject", datetime.now(UTC), explicit),
                expected,
            )
            query, args = c.execute.call_args.args
            self.assertIn("DISTINCT", query)
            self.assertIn("m.subject_id=%s", query)
            self.assertIn("verified-subject", args)
            if explicit:
                self.assertIn(explicit, args)

    def test_both_native_suites_are_required(self):
        from scripts.auth19.verify_postgres import main

        def populated():
            return unittest.TestSuite([unittest.FunctionTestCase(lambda: None)])

        for suites in [
            [populated(), unittest.TestSuite()],
            [unittest.TestSuite(), populated()],
        ]:
            with patch.dict(
                "os.environ", {"CISSTAT_AUTH_TEST_DSN": "test-only"}
            ), patch("unittest.defaultTestLoader.discover", side_effect=suites), patch(
                "unittest.TextTestRunner.run"
            ) as run:
                run.return_value.testsRun = 1
                run.return_value.skipped = []
                self.assertEqual(main(), 1)
                run.assert_not_called()
