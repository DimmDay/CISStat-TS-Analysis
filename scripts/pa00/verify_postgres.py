"""PA-00 strict characterization runner. Never interprets a known gap as a fix."""
import argparse
import importlib
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
CATALOG = ROOT / 'tests/fixtures/pa00/baseline.json'
MODULE = 'tests.integration.test_pa00_baseline'


def validate_catalog(data):
    cases = data.get('cases', [])
    if (data.get('schema_version') != 'pa00.baseline/1' or not cases
            or data.get('scope') != 'characterization_only'
            or data.get('new_routes') != [] or data.get('runtime_fixes') != []):
        raise ValueError('Missing or invalid PA-00 characterization catalog')
    if len({c['id'] for c in cases}) != len(cases) or len({c['test_id'] for c in cases}) != len(cases):
        raise ValueError('Duplicate case/test id')
    if {c['area'] for c in cases} != {'person', 'demo', 'select', 'admin', 'history', 'wallet'}:
        raise ValueError('Incomplete baseline areas')
    for c in cases:
        if (not c['test_id'].startswith(MODULE + '.')
                or c['classification'] not in {'invariant', 'known_gap'}
                or not isinstance(c['expected'], dict) or not c['expected']
                or not c['decision'].strip()):
            raise ValueError('Incomplete case decision')
    return data


def load_catalog():
    return validate_catalog(json.loads(CATALOG.read_text(encoding='utf8')))


def evidence_passed(*, expected_ids, collected_ids, tests_run, skipped, failures,
                    errors, unexpected_successes, expected_observations, observations):
    return bool(expected_ids and tests_run == len(expected_ids)
                and len(collected_ids) == len(set(collected_ids))
                and set(collected_ids) == set(expected_ids)
                and not (skipped or failures or errors or unexpected_successes)
                and expected_observations and observations == expected_observations)


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def build_suite():
    module = importlib.import_module(MODULE)
    # Borrowed fixture classes may have many inherited AUTH tests. Those are
    # already mandatory in auth19; collect every locally declared PA00 case once.
    return unittest.TestSuite(
        cls(name) for cls in vars(module).values()
        if isinstance(cls, type) and issubclass(cls, unittest.TestCase) and cls.__module__ == MODULE
        for name in sorted(vars(cls)) if name.startswith('test_')
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args(argv)
    if args.out and args.out.exists():
        print('PA-00 evidence path already exists; choose a fresh file.', file=sys.stderr)
        return 2
    if not os.environ.get('CISSTAT_AUTH_TEST_DSN'):
        print('PA-00 requires CISSTAT_AUTH_TEST_DSN for disposable PostgreSQL; no tests ran.', file=sys.stderr)
        return 2
    data = load_catalog()
    suite = build_suite()
    ids = [test.id() for test in flatten(suite)]
    expected_ids = {c['test_id'] for c in data['cases']}
    if len(ids) != len(set(ids)) or set(ids) != expected_ids:
        print('PA-00 native test collection differs from mandatory catalog.', file=sys.stderr)
        return 1
    module = importlib.import_module(MODULE)
    module.OBSERVATIONS.clear()
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    expected = {c['id']: c['expected'] for c in data['cases']}
    passed = evidence_passed(
        expected_ids=expected_ids, collected_ids=ids, tests_run=result.testsRun,
        skipped=len(result.skipped), failures=len(result.failures), errors=len(result.errors),
        unexpected_successes=len(result.unexpectedSuccesses),
        expected_observations=expected, observations=module.OBSERVATIONS)
    report = dict(schema_version='pa00.evidence/1', base=data['base'],
                  scope='characterization_only', passed=passed, tests=result.testsRun,
                  skipped=len(result.skipped), failures=len(result.failures), errors=len(result.errors),
                  known_gaps=[c['id'] for c in data['cases'] if c['classification']=='known_gap'],
                  observations=module.OBSERVATIONS, target_features_implemented=False)
    if args.out:
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k != 'observations'}, ensure_ascii=False))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
