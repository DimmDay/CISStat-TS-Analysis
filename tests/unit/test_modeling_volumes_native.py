"""Isolated CLI import regression; real validator, controlled renderer output."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/modeling_volumes/verify_native.py"

# -I removes ambient PYTHONPATH/cwd. Match the sys.path[0] of direct script
# execution; do not insert ROOT or fake any apps/pypdf modules in this driver.
DRIVER = textwrap.dedent("""\
    import os, pathlib, runpy, shutil, subprocess, sys
    from unittest.mock import patch
    script, source, mode = map(pathlib.Path, sys.argv[1:])
    sys.path.insert(0, str(script.parent))
    calls = []
    def external(command, *, cwd, env, check):
        assert check is True and pathlib.Path(cwd) == script.parents[2]
        calls.append(command)
        if str(mode) == 'child-failure':
            raise subprocess.CalledProcessError(23, command)
        if command[0] == 'node':
            for path in source.iterdir():
                shutil.copyfile(path, pathlib.Path(env['MODELING_COLLECTION_WIRE_DIR']) / path.name)
        return subprocess.CompletedProcess(command, 0)
    with patch('subprocess.run', side_effect=external):
        try:
            runpy.run_path(str(script), run_name='__main__')
        except SystemExit as exc:
            if exc.code: raise
    assert len(calls) == 2, calls
    actual = pathlib.Path(sys.modules['apps.api.modeling_collections'].__file__).resolve()
    assert actual == script.parents[2] / 'apps/api/modeling_collections.py'
    print('ISOLATED_SCRIPT_IMPORT_AND_REAL_VALIDATOR_PASS')
""")


class ModelingVolumesNative(unittest.TestCase):
    def invoke(self, *, tamper=False, mode="success"):
        from tests.unit.test_modeling_collections import collection_payload, package

        with tempfile.TemporaryDirectory(prefix="modeling-native-import-") as tmp:
            source = Path(tmp) / "fixture"
            source.mkdir()
            payload = collection_payload()
            raw = package(payload, count=21)
            if tamper:
                raw = b"not a collection ZIP"
            (source / "controlled.json").write_text(json.dumps(payload), encoding="utf-8")
            (source / "controlled.json.zip").write_bytes(raw)
            env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME"}}
            env["CISSTAT_TEST_CHROMIUM_PATH"] = "controlled-external-subprocess"
            return subprocess.run(
                [sys.executable, "-I", "-c", DRIVER, str(SCRIPT), str(source), mode],
                cwd=tmp, env=env, capture_output=True, text=True, timeout=60,
            )

    def test_isolated_script_imports_real_validator_and_accepts_collection(self):
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("controlled.json: production API validator PASS", result.stdout)
        self.assertIn("ISOLATED_SCRIPT_IMPORT_AND_REAL_VALIDATOR_PASS", result.stdout)

    def test_validator_refusal_is_not_hidden(self):
        result = self.invoke(tamper=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CollectionInvalid", result.stderr)
        self.assertNotIn("production API validator PASS", result.stdout)

    def test_child_failure_is_not_hidden(self):
        result = self.invoke(mode="child-failure")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CalledProcessError", result.stderr)
        self.assertIn("23", result.stderr)

    def test_direct_cli_still_requires_explicit_native_browser(self):
        env = {k: v for k, v in os.environ.items() if k not in {
            "PYTHONPATH", "PYTHONHOME", "CISSTAT_TEST_CHROMIUM_PATH",
        }}
        with tempfile.TemporaryDirectory(prefix="modeling-native-guard-") as tmp:
            result = subprocess.run(
                [sys.executable, "-I", str(SCRIPT)], cwd=tmp, env=env,
                capture_output=True, text=True, timeout=60,
            )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Real approved Chromium required", result.stderr)


if __name__ == "__main__":
    unittest.main()
