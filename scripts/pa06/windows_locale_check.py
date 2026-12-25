"""Run the actual light AUTH19 corpus with Windows text defaults on any OS.

This models cp1251/cp1252 Path I/O, not a native Windows kernel. Explicit
encodings are respected; no scientific runtime or CI environment override.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tests.unit.test_auth19_pa06_evidence import windows_text_encoding


def main():
    for code_page in ("cp1251", "cp1252"):
        print(f"PA06 AUTH19 Path I/O default={code_page} (emulated)", flush=True)
        with windows_text_encoding(code_page):
            suite = unittest.defaultTestLoader.discover(str(ROOT / "tests/unit"), pattern="test_auth19*.py")
            result = unittest.TextTestRunner(verbosity=2).run(suite)
        if not result.wasSuccessful() or not result.testsRun or result.skipped:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
