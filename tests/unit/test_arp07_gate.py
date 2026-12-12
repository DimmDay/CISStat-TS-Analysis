"""ARP-07 native evidence is mandatory, nonempty, successful and never skipped."""

import os
import io
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from scripts.admin_resources.verify_postgres import main


class NativeEvidenceTests(unittest.TestCase):
    def run_gate(self, *, empty_arp07=False, count=1, skipped=(), success=True):
        patterns = []

        def discover(*args, pattern):
            patterns.append(pattern)
            if empty_arp07 and pattern == "test_arp07_regressions.py":
                return unittest.TestSuite()
            return unittest.TestSuite([unittest.FunctionTestCase(lambda: None)])

        with patch.dict(os.environ, {"CISSTAT_AUTH_TEST_DSN": "disposable"}), patch(
            "unittest.defaultTestLoader.discover", side_effect=discover
        ), patch(
            "unittest.TextTestRunner.run",
            return_value=SimpleNamespace(
                wasSuccessful=lambda: success, testsRun=count, skipped=skipped
            ),
        ) as run:
            code = main()
        self.assertIn("test_arp07_regressions.py", patterns)
        return code, run

    def test_arp07_suite_is_required_even_if_all_older_suites_pass(self):
        code, run = self.run_gate(empty_arp07=True)
        self.assertEqual(code, 1)
        run.assert_not_called()

    def test_result_requires_success_nonzero_and_no_skips(self):
        for kwargs in (
            {"count": 0},
            {"skipped": [("case", "skip")]},
            {"success": False},
        ):
            with self.subTest(kwargs=kwargs):
                self.assertEqual(self.run_gate(**kwargs)[0], 1)
        self.assertEqual(self.run_gate()[0], 0)

    def test_missing_dsn_does_not_discover_or_run(self):
        with patch.dict(os.environ, {}, clear=True), patch(
            "unittest.defaultTestLoader.discover"
        ) as discover:
            self.assertEqual(main(), 2)
            discover.assert_not_called()

    def test_negative_control_requires_one_specific_failure_not_a_fixture_error(self):
        from scripts.arp07.run_local_postgres import negative_control

        valid = dict(
            testsRun=1,
            failures=[("case", "access_resources_not_ready")],
            errors=[],
            skipped=[],
        )
        for changes, expected in (
            ({}, 0),
            ({"testsRun": 0}, 1),
            ({"failures": []}, 1),
            ({"failures": [("case", "unrelated assertion")]}, 1),
            ({"errors": [("case", "fixture failed")]}, 1),
            ({"skipped": [("case", "skip")]}, 1),
        ):
            with self.subTest(changes=changes), patch(
                "unittest.TextTestRunner.run",
                return_value=SimpleNamespace(**(valid | changes)),
            ):
                with patch("sys.stdout", new=io.StringIO()):
                    self.assertEqual(negative_control(), expected)
