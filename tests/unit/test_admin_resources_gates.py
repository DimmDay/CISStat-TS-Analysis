"""Strict native gate must fail without a database or with zero/skip evidence."""

import os
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from scripts.admin_resources.verify_postgres import main


class StrictGate(unittest.TestCase):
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
