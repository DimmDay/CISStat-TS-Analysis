import copy
import io
import json
import sys
import tempfile
import unittest
from contextlib import contextmanager, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts.pa06 import verify
from scripts.pa06.verify import require_final, validate_matrix

ROOT = Path(__file__).resolve().parents[2]


@contextmanager
def windows_text_encoding(code_page):
    """Model Windows default text I/O while respecting explicit encodings."""
    original_open = Path.open
    original_read = Path.read_text
    original_write = Path.write_text

    def locale_read(path, encoding=None, errors=None, **kwargs):
        selected = code_page if encoding in (None, "locale") else encoding
        return original_read(path, encoding=selected, errors=errors, **kwargs)

    def locale_write(path, data, encoding=None, errors=None, **kwargs):
        selected = code_page if encoding in (None, "locale") else encoding
        return original_write(path, data, encoding=selected, errors=errors, **kwargs)

    def locale_open(path, mode="r", buffering=-1, encoding=None, errors=None, newline=None):
        if "b" not in mode and encoding in (None, "locale"):
            encoding = code_page
        return original_open(path, mode, buffering, encoding, errors, newline)

    with patch.object(Path, "open", locale_open), patch.object(Path, "read_text", locale_read), patch.object(Path, "write_text", locale_write):
        yield


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.matrix = json.loads((ROOT / "scripts/pa06/acceptance.json").read_text(encoding="utf-8"))

    def test_all_acceptance_ids_are_required(self):
        validate_matrix(self.matrix, ROOT)
        bad = copy.deepcopy(self.matrix)
        bad["cases"].pop(31)
        with self.assertRaises(ValueError):
            validate_matrix(bad, ROOT)

    def test_unknown_or_unsafe_proof_cannot_claim_coverage(self):
        bad = copy.deepcopy(self.matrix)
        bad["cases"][0]["jest_files"] = ["../../other.test.tsx"]
        with self.assertRaises(ValueError):
            validate_matrix(bad, ROOT)
        bad = copy.deepcopy(self.matrix)
        bad["cases"][1]["native"][0]["method"] = "test_invented_acceptance"
        with self.assertRaises(ValueError):
            validate_matrix(bad, ROOT)

    def test_running_skipped_or_partial_evidence_is_not_a_pass(self):
        require_final({"passed": True, "complete": True})
        for bad in [{}, {"passed": True}, {"passed": False, "complete": True},
                    {"passed": True, "complete": False}]:
            with self.assertRaises(ValueError):
                require_final(bad)


class WindowsEncodingTests(unittest.TestCase):
    def test_unit_setup_and_source_cli_ignore_system_code_page(self):
        expected = json.loads((ROOT / "scripts/pa06/acceptance.json").read_text(encoding="utf-8"))
        for code_page in ("cp1251", "cp1252"):
            with self.subTest(code_page=code_page), windows_text_encoding(code_page):
                case = EvidenceTests("test_all_acceptance_ids_are_required")
                case.setUp()
                self.assertEqual(case.matrix, expected)
                case.test_all_acceptance_ids_are_required()
                output = io.StringIO()
                with patch.object(sys, "argv", ["verify.py", "--source-only"]), redirect_stdout(output):
                    self.assertEqual(verify.main(), 0)
                self.assertEqual(json.loads(output.getvalue())["acceptance_cases"], 33)

    def test_final_report_reads_and_writes_utf8_under_windows_code_pages(self):
        # Synthetic evidence isolates file I/O; it is not product acceptance proof.
        original = json.loads((ROOT / "scripts/pa06/acceptance.json").read_text(encoding="utf-8"))
        for code_page in ("cp1251", "cp1252"):
            with self.subTest(code_page=code_page), tempfile.TemporaryDirectory(dir=ROOT.parent) as tmp:
                root = Path(tmp)
                out = root / "scripts/pa06/protocols"
                builds = root / "сборка"

                def put(name, value):
                    target = root / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
                    target.write_text(text, encoding="utf-8")

                matrix = copy.deepcopy(original)
                for row in matrix["cases"]:
                    row.update(jest_files=[], native=[{"suite": "auth19", "method": "test_read"}], browser_suites=[])
                put("scripts/pa06/acceptance.json", matrix)
                put("tests/integration/test_fixture.py", "def test_read():\n    pass  # Новый отчёт\n")
                put("scripts/pa06/protocols/browser.json", {"passed": True, "whole_document_layout": True, "cases": 138, "описание": "Новый отчёт"})
                put("scripts/pa06/protocols/native.json", {"passed": True, "complete": True, "suites": [{"suite": "auth19", "evidence": "scripts/pa06/protocols/native-auth19.txt"}], "описание": "Новый отчёт"})
                put("scripts/pa06/protocols/native-auth19.txt", "test_read (fixture) ... ok\nRan 1 test in 0.001s\nOK\nНовый отчёт\n")
                put("scripts/pa06/protocols/native-internal.txt", "Ran 1 test in 0.001s\nOK\nНовый отчёт\n")
                put("scripts/pa06/protocols/local-gates.txt", "--- проверка: PASS\nИТОГ: выбранные гейты зелёные\n" + json.dumps({"local_evidence": str(builds)}, ensure_ascii=False) + "\n")
                put("jest-results.json", {"success": True, "numFailedTests": 0, "numFailedTestSuites": 0, "testResults": [], "numPassedTests": 1, "numPendingTests": 0, "описание": "Новый отчёт"})
                put("сборка/summary.json", {"passed": True, "checks": {k: {"exit": 0} for k in ("web_builds", "renderer_build", "typecheck")}, "описание": "Новый отчёт"})
                inventory = {"entries": [{"id": "маршрут"}]}
                put("docs/auth00/inventory.json", inventory)

                def git_output(command, **kwargs):
                    if "show" in command:
                        return json.dumps(inventory, ensure_ascii=False).encode("utf-8")
                    return "a" * 40 + "\n"

                with windows_text_encoding(code_page), patch.object(verify, "ROOT", root), patch.object(sys, "argv", ["verify.py", "--check"]), patch.object(verify.subprocess, "check_output", side_effect=git_output), redirect_stdout(io.StringIO()):
                    self.assertEqual(verify.main(), 0)
                result = json.loads((root / "scripts/pa06/verification.json").read_bytes().decode("utf-8"))
                self.assertTrue(result["passed"])
                self.assertEqual(result["gates_passed"], ["проверка"])
                self.assertEqual(result["native_counts"], {"auth19": 1})

    def test_invalid_utf8_is_not_replaced_or_ignored(self):
        with tempfile.TemporaryDirectory(dir=ROOT.parent) as tmp:
            root = Path(tmp)
            matrix = root / "scripts/pa06/acceptance.json"
            matrix.parent.mkdir(parents=True)
            matrix.write_text("Н", encoding="utf-8")
            with windows_text_encoding("cp1252"):
                # Positive control: locale emulation must defeat host UTF-8 mode.
                with self.assertRaises(UnicodeDecodeError):
                    matrix.read_text()
                self.assertEqual(matrix.read_text(encoding="utf-8"), "Н")
            matrix.write_bytes(b'\xff')
            with windows_text_encoding("cp1252"), patch.object(verify, "ROOT", root), patch.object(sys, "argv", ["verify.py", "--source-only"]):
                with self.assertRaises(UnicodeDecodeError):
                    verify.main()
