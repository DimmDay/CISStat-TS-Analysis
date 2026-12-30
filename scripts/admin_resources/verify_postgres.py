"""Strict native administrator resource regression: absent DSN, empty suite or skips fail."""

import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def main():
    if not os.environ.get("CISSTAT_AUTH_TEST_DSN"):
        print(
            "Set CISSTAT_AUTH_TEST_DSN to a disposable PostgreSQL database; no tests ran.",
            file=sys.stderr,
        )
        return 2
    suites = []
    for pattern in (
        "test_admin_resources.py",
        "test_admin_operations.py",
        "test_admin_hold_decisions.py",
        "test_arp00_diagnostics.py",
        "test_arp01_schema_constraints.py",
        "test_arp02_diagnostics.py",
        "test_arp03_lifecycle.py",
        "test_arp04_resources.py",
        "test_arp05_profile.py",
        "test_arp07_regressions.py",
    ):
        suite = unittest.defaultTestLoader.discover(
            str(ROOT / "tests/integration"), pattern=pattern
        )
        if suite.countTestCases() == 0:
            print(
                f"Required native suite is empty: {pattern}; no PASS evidence.",
                file=sys.stderr,
            )
            return 1
        suites.append(suite)
    suite = unittest.TestSuite(suites)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return (
        0
        if result.wasSuccessful() and result.testsRun > 0 and not result.skipped
        else 1
    )


if __name__ == "__main__":
    sys.exit(main())
