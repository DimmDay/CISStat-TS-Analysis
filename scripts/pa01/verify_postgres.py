"""PA-01 strict native runner. Missing DSN, skips, failures or a collection
drift is never a PASS; evidence goes to a fresh path only."""
import argparse
import importlib
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
MODULE = 'tests.integration.test_pa01_readers'
EXPECTED_CLASS_CASES = {
    'OverviewTests',
    'RunsTests',
    'DemoRunsTests',
}


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def build_suite():
    module = importlib.import_module(MODULE)
    # Borrowed fixture classes carry many inherited AUTH cases; those are
    # already mandatory in the AUTH19/ARP06 corpus. Collect every locally
    # declared PA-01 case exactly once, per PA-00 precedent.
    cases = []
    for cls in vars(module).values():
        if (
            isinstance(cls, type)
            and issubclass(cls, unittest.TestCase)
            and cls.__module__ == MODULE
        ):
            cases.extend(
                (cls.__name__, name)
                for name in sorted(vars(cls))
                if name.startswith('test_')
            )
    return unittest.TestSuite(
        unittest.TestLoader().loadTestsFromName(f'{MODULE}.{cls}.{name}')
        for cls, name in cases
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args(argv)
    if args.out and args.out.exists():
        print('PA-01 evidence path already exists; choose a fresh file.', file=sys.stderr)
        return 2
    if not os.environ.get('CISSTAT_AUTH_TEST_DSN'):
        print(
            'PA-01 requires CISSTAT_AUTH_TEST_DSN for disposable PostgreSQL; no tests ran.',
            file=sys.stderr,
        )
        return 2
    module = importlib.import_module(MODULE)
    declared = {
        cls
        for cls in vars(module).values()
        if isinstance(cls, type)
        and issubclass(cls, unittest.TestCase)
        and cls.__module__ == MODULE
        and any(name.startswith('test_') for name in vars(cls))
    }
    if {cls.__name__ for cls in declared} != EXPECTED_CLASS_CASES:
        print('PA-01 declared case classes drifted from the runner contract.', file=sys.stderr)
        return 1
    suite = build_suite()
    ids = [test.id() for test in flatten(suite)]
    if len(ids) != len(set(ids)):
        print('PA-01 duplicate test collection.', file=sys.stderr)
        return 1
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    passed = bool(ids) and not (
        result.skipped or result.failures or result.errors or result.unexpectedSuccesses
    )
    report = {
        'schema_version': 'pa01.evidence/1',
        'scope': 'user_reading_contracts',
        'passed': passed,
        'tests': result.testsRun,
        'skipped': len(result.skipped),
        'failures': len(result.failures),
        'errors': len(result.errors),
        'cases': len(ids),
    }
    if args.out:
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps(report, ensure_ascii=False))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
