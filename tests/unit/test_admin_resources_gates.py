"""Strict native gate must fail without a database or with zero/skip evidence."""

import os
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from scripts.admin_resources.verify_postgres import main


class StrictGate(unittest.TestCase):
    def test_hold_decision_suite_cannot_be_missing_from_native_acceptance(self):
        def discover(*args,**kwargs):
            if kwargs.get('pattern')=='test_admin_hold_decisions.py':return unittest.TestSuite()
            return unittest.TestSuite([unittest.FunctionTestCase(lambda:None)])
        with patch.dict(os.environ,{'CISSTAT_AUTH_TEST_DSN':'test-only'}),patch('unittest.defaultTestLoader.discover',side_effect=discover),patch('unittest.TextTestRunner.run') as run:
            self.assertEqual(main(),1)
            run.assert_not_called()

    def test_missing_dsn_fails(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(main(), 2)

    def test_skips_and_empty_are_not_green(self):
        for count, skips in [(0, []), (1, [("case", "skip")])]:
            with patch.dict(os.environ, {"CISSTAT_AUTH_TEST_DSN": "disposable"}), patch(
                "unittest.defaultTestLoader.discover", return_value=unittest.TestSuite()
            ), patch(
                "unittest.TextTestRunner.run",
                return_value=SimpleNamespace(
                    wasSuccessful=lambda: True, testsRun=count, skipped=skips
                ),
            ):
                self.assertEqual(main(), 1)
