"""Recovery requires one correlated terminal renderer event, not a diagnostic retry."""

import unittest
from scripts.pgv_png_overflow.recovery import (
    terminal_evidence,
    RecoveryError,
    RENDERER_IMAGE,
)


class LegacyRefusalEvidence(unittest.TestCase):
    def test_only_one_original_request_rejection_is_evidence(self):
        request = "pgv:djob-" + "a" * 32
        line = (
            "2026-11-30T06:41:46.000000000Z "
            + '{"event":"render_content_overflow","request_id":"'
            + request
            + '","code":"render_content_overflow"}'
        )
        event = terminal_evidence(line, request, "renderer-id", RENDERER_IMAGE)
        self.assertEqual(event["request_id"], request)
        self.assertEqual(event["code"], "render_content_overflow")
        for text in [
            "",
            line + "\n" + line,
            line.replace(request, "pgv-diagnostic-one"),
            line.replace('"code":"render_content_overflow"', '"code":"other"'),
            line.replace(
                '"event":"render_content_overflow"', '"event":"render_cancelled"'
            ),
        ]:
            with self.assertRaises(RecoveryError):
                terminal_evidence(text, request, "renderer-id", RENDERER_IMAGE)
        with self.assertRaises(RecoveryError):
            terminal_evidence(line, request, "renderer-id", "sha256:" + "0" * 64)


class StrictNativeGate(unittest.TestCase):
    def test_missing_runtime_is_not_a_pass(self):
        import os
        from unittest.mock import patch
        from scripts.pgv_png_overflow.verify_postgres import main

        for env in [
            {},
            {"CISSTAT_AUTH_TEST_DSN": "disposable"},
            {"CISSTAT_TEST_CHROMIUM_PATH": "browser"},
        ]:
            with patch.dict(os.environ, env, clear=True):
                self.assertEqual(main(), 2)

    def test_empty_or_skipped_cases_are_not_a_pass(self):
        import os
        from unittest.mock import patch
        from types import SimpleNamespace
        from scripts.pgv_png_overflow.verify_postgres import main

        for count, skipped in [(0, []), (1, [("case", "skip")])]:
            with patch.dict(
                os.environ,
                {
                    "CISSTAT_AUTH_TEST_DSN": "disposable",
                    "CISSTAT_TEST_CHROMIUM_PATH": "browser",
                },
            ), patch(
                "unittest.defaultTestLoader.discover", return_value=unittest.TestSuite()
            ), patch(
                "unittest.TextTestRunner.run",
                return_value=SimpleNamespace(
                    wasSuccessful=lambda: True, testsRun=count, skipped=skipped
                ),
            ):
                self.assertEqual(main(), 1)
