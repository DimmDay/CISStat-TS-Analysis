"""PA-00 delivery contracts: missing/partial native evidence must never pass."""
import copy
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]


class PA00Contracts(unittest.TestCase):
    def test_catalog_is_complete_and_decisions_are_explicit(self):
        from scripts.pa00.verify_postgres import load_catalog
        data = load_catalog()
        self.assertEqual(data['base'], 'aeff3749815b2b48a6f998d4ed25180068645f7e')
        areas = {item['area'] for item in data['cases']}
        self.assertEqual(areas, {'person', 'demo', 'select', 'admin', 'history', 'wallet'})
        for item in data['cases']:
            self.assertIn(item['classification'], ('invariant', 'known_gap'))
            self.assertTrue(item['expected'])
            self.assertTrue(item['decision'].strip())

    def test_catalog_rejects_duplicate_and_missing_area(self):
        from scripts.pa00.verify_postgres import load_catalog, validate_catalog
        data = load_catalog()
        broken = copy.deepcopy(data)
        broken['cases'].append(copy.deepcopy(broken['cases'][0]))
        with self.assertRaises(ValueError):
            validate_catalog(broken)
        broken = copy.deepcopy(data)
        broken['cases'] = [item for item in broken['cases'] if item['area'] != 'admin']
        with self.assertRaises(ValueError):
            validate_catalog(broken)

    def test_report_rejects_skipped_failed_empty_or_partial_evidence(self):
        from scripts.pa00.verify_postgres import evidence_passed
        clean = dict(expected_ids={'a'}, collected_ids=['a'], tests_run=1,
                     skipped=0, failures=0, errors=0, unexpected_successes=0,
                     expected_observations={'case': {'status': 200}},
                     observations={'case': {'status': 200}})
        self.assertTrue(evidence_passed(**clean))
        for change in ({'tests_run': 0}, {'collected_ids': []}, {'collected_ids': ['a','a']},
                       {'collected_ids': ['wrong']}, {'skipped': 1}, {'failures': 1},
                       {'errors': 1}, {'unexpected_successes': 1}, {'observations': {}},
                       {'observations': {'case': {'status': 503}}}):
            with self.subTest(change=change):
                self.assertFalse(evidence_passed(**(clean | change)))

    def test_missing_dsn_fails_before_loading_native_tests(self):
        from scripts.pa00 import verify_postgres as runner
        with patch.dict('os.environ', {}, clear=True), patch.object(runner, 'build_suite') as build:
            self.assertEqual(runner.main([]), 2)
            build.assert_not_called()

    def test_existing_evidence_is_never_reused_or_overwritten(self):
        import tempfile
        from scripts.pa00 import verify_postgres as runner
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'old.json';out.write_text('{"passed": true}')
            with patch.dict('os.environ', {'CISSTAT_AUTH_TEST_DSN':'unused-test-value'}), patch.object(runner,'build_suite') as build:
                self.assertEqual(runner.main(['--out',str(out)]),2)
                self.assertEqual(out.read_text(),'{"passed": true}')
                build.assert_not_called()

    def test_existing_auth19_runner_includes_pa00_pa01_and_pa02_as_required_suites(self):
        """PA-01/PA-02 (23.12.2026) extend the same mandatory native chain; the
        parent runner stays green only when all strict runners exit zero."""
        from types import SimpleNamespace
        from scripts.auth19 import verify_postgres as parent
        from scripts.pa00 import verify_postgres as pa00
        from scripts.pa01 import verify_postgres as pa01
        from scripts.pa02 import verify_postgres as pa02
        result=SimpleNamespace(wasSuccessful=lambda:True,testsRun=2,skipped=[])
        for pa00_exit in (0,1,2):
            for pa01_exit in (0,1):
                for pa02_exit in (0,1):
                    with self.subTest(pa00_exit=pa00_exit, pa01_exit=pa01_exit, pa02_exit=pa02_exit), patch.dict('os.environ',{'CISSTAT_AUTH_TEST_DSN':'unused-unit-placeholder'}), \
                            patch.object(unittest.defaultTestLoader,'discover',side_effect=lambda *a,**kw: unittest.TestSuite([unittest.FunctionTestCase(lambda:None)])), \
                            patch.object(unittest,'TextTestRunner') as runner, patch.object(pa00,'main',return_value=pa00_exit) as native00, \
                            patch.object(pa01,'main',return_value=pa01_exit) as native01, \
                            patch.object(pa02,'main',return_value=pa02_exit) as native02:
                        runner.return_value.run.return_value=result
                        self.assertEqual(parent.main(),0 if pa00_exit==0 and pa01_exit==0 and pa02_exit==0 else 1)
                        native00.assert_called_once_with([])
                        native01.assert_called_once_with([])
                        native02.assert_called_once_with([])

    def test_runtime_changes_are_absent_from_delivery_scope(self):
        from scripts.pa00.verify_postgres import load_catalog
        data = load_catalog()
        self.assertEqual(data['scope'], 'characterization_only')
        self.assertEqual(data['new_routes'], [])
        self.assertEqual(data['runtime_fixes'], [])


if __name__ == '__main__':
    unittest.main()
