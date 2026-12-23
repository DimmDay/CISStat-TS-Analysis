"""Mandatory native PostgreSQL gate: missing DSN or skips is not a PASS."""

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def main():
    if not os.environ.get("CISSTAT_AUTH_TEST_DSN"):
        print(
            "Set CISSTAT_AUTH_TEST_DSN to a disposable PostgreSQL database. No tests ran.",
            file=sys.stderr,
        )
        return 2
    suites = [
        unittest.defaultTestLoader.discover(
            str(ROOT / "tests/integration"), pattern=pattern
        )
        for pattern in ("test_auth19*.py", "test_arp06_login.py")
    ]
    if not all(s.countTestCases() > 0 for s in suites):
        print(
            "Required native entry suite is empty; no PASS evidence.", file=sys.stderr
        )
        return 1
    suite = unittest.TestSuite(suites)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    from scripts.pa00.verify_postgres import main as pa00_main
    pa00_result = pa00_main([])
    from scripts.pa01.verify_postgres import main as pa01_main
    pa01_result = pa01_main([])
    from scripts.pa02.verify_postgres import main as pa02_main
    pa02_result = pa02_main([])
    return (
        0
        if result.wasSuccessful()
        and result.testsRun > 0
        and not result.skipped
        and pa00_result == 0
        and pa01_result == 0
        and pa02_result == 0
        else 1
    )


if __name__ == "__main__":
    sys.exit(main())
