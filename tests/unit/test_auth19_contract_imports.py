"""AUTH19 contracts must collect without the scientific API runtime installed."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
# A fresh process prevents sys.modules from hiding an accidental heavy import
# when a developer already has the full API environment installed.
PROBE = r'''
import importlib.abc
import json
import sys
import unittest

SCIENTIFIC = {"scipy", "sklearn", "statsmodels", "torch", "tensorflow", "matplotlib"}
class ContractsOnly(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".", 1)[0] in SCIENTIFIC:
            raise ModuleNotFoundError("Not installed in AUTH19 contracts: " + fullname, name=fullname)

sys.meta_path.insert(0, ContractsOnly())
loader = unittest.TestLoader()
suite = loader.discover("tests/unit", pattern="test_auth19*.py")
if loader.errors:
    print("\n".join(loader.errors), file=sys.stderr)
    raise SystemExit(1)
loaded = sorted({name.split(".", 1)[0] for name in sys.modules} & SCIENTIFIC)
if loaded or suite.countTestCases() == 0:
    raise SystemExit("Invalid contracts discovery")
print(json.dumps({"collected": suite.countTestCases(), "scientific_loaded": loaded}))
'''

class ContractImportBoundaryTests(unittest.TestCase):
    def test_auth19_discovery_without_scientific_runtime(self):
        result = subprocess.run(
            [sys.executable, "-c", PROBE], cwd=ROOT, capture_output=True,
            text=True, encoding="utf-8", timeout=60,
            env={**os.environ, "PYTHONUTF8": "1"},
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertGreater(report["collected"], 0)
        self.assertEqual(report["scientific_loaded"], [])

if __name__ == "__main__":
    unittest.main()
