"""ARP-07 native evidence is mandatory, nonempty, successful and never skipped."""

import os
import io
import subprocess
import sys
import textwrap
from pathlib import Path
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from scripts.admin_resources.verify_postgres import main


class NativeEvidenceTests(unittest.TestCase):
    def test_v01_loopback_fixture_works_without_pytest_or_other_test_suites(self):
        code = textwrap.dedent("""
            import copy, importlib.abc, json, sys, urllib.request

            class MissingOptionalTests(importlib.abc.MetaPathFinder):
                def find_spec(self, fullname, path=None, target=None):
                    if fullname.split('.')[0] in ('pytest', '_pytest') or fullname in (
                        'scripts.pgv14.test_page_sets', 'scripts.pgv13cert.test_contracts'
                    ):
                        raise ModuleNotFoundError('CI dependency absent: '+fullname, name=fullname)

            sys.meta_path.insert(0, MissingOptionalTests())
            from tests.integration.test_arp07_regressions import protocol_renderer
            from apps.api.print_page_sets import validate_page_set, PageSetInvalid
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with protocol_renderer() as url:
                for profile in ('figure-landscape', 'a4-landscape', 'a4-portrait'):
                    payload = {
                        'schema_version': 'pgv.render_payload/2',
                        'request_id': 'arp07-ci-'+profile,
                        'snapshot': {
                            'schema_version': 'pgv.visual_print_snapshot/1',
                            'print': {'profile_id': profile, 'layout_version': 'pgv.science_sheet/1'},
                            'result': {'result_ref': 'arp07-fixture-result'}
                        },
                        'sections': [{'kind': 'html_table'}]
                    }
                    request = urllib.request.Request(url, data=json.dumps(payload).encode(),
                        headers={'Content-Type': 'application/json'})
                    with opener.open(request, timeout=15) as response:
                        assert response.status == 200
                        assert response.headers['Content-Type'] == 'application/zip'
                        raw = response.read()
                    validated = validate_page_set(raw, payload)
                    assert validated.format == 'png'
                    assert validated.content.startswith(b'\\x89PNG\\r\\n\\x1a\\n')
                    assert json.loads(validated.metadata)['source_payload'] == payload
                    foreign = copy.deepcopy(payload)
                    foreign['snapshot']['result']['result_ref'] = 'foreign-result'
                    try:
                        validate_page_set(raw, foreign)
                    except PageSetInvalid:
                        pass
                    else:
                        raise AssertionError('foreign frozen input accepted')
            print('No pytest imports; V01 HTTP/page-set/PNG/hash/input binding: PASS (3 profiles)')
        """)
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=Path(__file__).resolve().parents[2],
            capture_output=True,
            text=True,
            encoding="utf8",
            timeout=45,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS (3 profiles)", result.stdout)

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
