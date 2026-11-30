"""Strict native overflow/slot/navigation/recovery regression. No skips accepted."""

import os, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def main():
    if not os.environ.get("CISSTAT_AUTH_TEST_DSN") or not os.environ.get(
        "CISSTAT_TEST_CHROMIUM_PATH"
    ):
        print(
            "Disposable CISSTAT_AUTH_TEST_DSN and real CISSTAT_TEST_CHROMIUM_PATH required; no tests ran.",
            file=sys.stderr,
        )
        return 2
    suite = unittest.defaultTestLoader.discover(
        str(ROOT / "tests/integration"), pattern="test_pgv_png_overflow.py"
    )
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return (
        0
        if result.wasSuccessful() and result.testsRun > 0 and not result.skipped
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
