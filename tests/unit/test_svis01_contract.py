# tests/unit/test_svis01_contract.py
"""SVIS-01 — контракт научного представления pgv.scientific_presentation/1.

TDD-корпус задачи SVIS-01 (upgrade_science_visual.md §6, SVIS-01):
обязательность полей по kind, XOR unknown-reason, закрытые наборы причин
единиц, canonical IDs серий, знаменатели/лестница counts, точный общий
колонтитул платформы platform_notice/1, честное чтение legacy v1 без
фабрикации значений, паритет кодов нарушений Python/TS/JSON-twin.

Фикстуры: tests/fixtures/scientific_presentation/*.json и manifest
expected.json — единый источник ожиданий для Python и Jest-корпуса.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from apps.api import scientific_presentation as sp

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = REPO_ROOT / "tests/fixtures/scientific_presentation"
TWIN = REPO_ROOT / "config/scientific_presentation.json"


def load(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def codes(violations) -> list:
    return sorted(v["code"] for v in violations)


class ContractParityTests(unittest.TestCase):
    """Единая каноническая база: twin JSON, коды, колонтитул."""

    def test_twin_exists_and_versioned(self):
        twin = json.loads(TWIN.read_text(encoding="utf-8"))
        self.assertEqual(twin["schema_version"], sp.SP_SCHEMA_VERSION)
        self.assertEqual(
            twin["generated_from"], "packages/ui/print/scientificPresentation.ts"
        )

    def test_violation_codes_match_twin_exactly(self):
        twin = json.loads(TWIN.read_text(encoding="utf-8"))
        self.assertEqual(sorted(sp.SP_VIOLATION_CODES), sorted(twin["violation_codes"]))
        self.assertEqual(len(sp.SP_VIOLATION_CODES), 34)

    def test_notice_text_matches_twin_byte_for_byte(self):
        twin = json.loads(TWIN.read_text(encoding="utf-8"))
        self.assertEqual(sp.PLATFORM_NOTICE_TEXT, twin["platform_notice"]["text"])
        self.assertEqual(sp.PLATFORM_NOTICE_VERSION, twin["platform_notice"]["version"])
        # Дословный текст §5.4: один ASCII-дефис, без точки в конце.
        self.assertNotIn("—", sp.PLATFORM_NOTICE_TEXT)
        self.assertNotIn("–", sp.PLATFORM_NOTICE_TEXT)
        self.assertFalse(sp.PLATFORM_NOTICE_TEXT.endswith("."))
        self.assertEqual(sp.PLATFORM_NOTICE_TEXT.count(" - "), 1)

    def test_notice_text_matches_fixtures(self):
        for name in load("expected.json")["valid"]:
            fixture = load(name)
            self.assertEqual(fixture["platform_notice"]["text"], sp.PLATFORM_NOTICE_TEXT)


class ValidFixtureTests(unittest.TestCase):
    def test_valid_fixtures_pass_without_violations(self):
        for name in load("expected.json")["valid"]:
            with self.subTest(fixture=name):
                ok, violations = sp.validate_scientific_presentation(load(name))
                self.assertTrue(ok, codes(violations))
                self.assertEqual(violations, [])

    def test_manifest_covers_all_fixture_files(self):
        manifest = load("expected.json")
        declared = set(manifest["valid"]) | set(manifest["invalid"]) | set(manifest["legacy"])
        files = {p.name for p in FIXTURES.glob("*.json")} - {"expected.json"}
        self.assertEqual(declared, files)


class InvalidFixtureTests(unittest.TestCase):
    def test_invalid_fixtures_rejected_with_exact_codes(self):
        manifest = load("expected.json")["invalid"]
        for name, expected in sorted(manifest.items()):
            with self.subTest(fixture=name):
                ok, violations = sp.validate_scientific_presentation(load(name))
                self.assertFalse(ok)
                self.assertEqual(codes(violations), sorted(expected), name)

    def test_top_level_schema_version_missing(self):
        data = load("valid_chart_timeseries.json")
        del data["schema_version"]
        ok, violations = sp.validate_scientific_presentation(data)
        self.assertFalse(ok)
        self.assertIn("SP_V001_SCHEMA_VERSION_UNKNOWN", codes(violations))

    def test_notice_block_absent(self):
        data = load("valid_chart_timeseries.json")
        del data["platform_notice"]
        ok, violations = sp.validate_scientific_presentation(data)
        self.assertFalse(ok)
        self.assertIn("SP_V007_NOTICE_MISMATCH", codes(violations))

    def test_kind_section_absent(self):
        data = load("valid_table_basic.json")
        data["table"] = None
        ok, violations = sp.validate_scientific_presentation(data)
        self.assertFalse(ok)
        self.assertIn("SP_V003_KIND_SECTION_MISSING", codes(violations))

    def test_non_object_input_rejected(self):
        for payload in [None, 42, "x", []]:
            with self.subTest(payload=type(payload).__name__):
                ok, violations = sp.validate_scientific_presentation(payload)
                self.assertFalse(ok)
                self.assertTrue(violations)


class IdentityScopeTests(unittest.TestCase):
    def test_research_scope_requires_context_and_revision(self):
        data = load("valid_chart_timeseries.json")
        data["identity"]["context_id"] = None
        ok, violations = sp.validate_scientific_presentation(data)
        self.assertFalse(ok)
        self.assertIn("SP_V022_IDENTITY_REF_MISSING", codes(violations))

    def test_demo_scope_requires_demo_dataset_id(self):
        data = load("valid_cards_metrics.json")
        data["identity"] = {
            **data["identity"],
            "scope": "demo",
            "demo_dataset_id": None,
            "result_ref": None,
            "result_ref_reason": "demo не создаёт durable результат",
            "context_id": None,
            "data_revision": None,
            "data_revision_reason": "демо-данные без версии",
            "research_run_id": None,
        }
        ok, violations = sp.validate_scientific_presentation(data)
        self.assertFalse(ok)
        self.assertIn("SP_V022_IDENTITY_REF_MISSING", codes(violations))

    def test_demo_scope_with_demo_dataset_passes(self):
        data = load("valid_cards_metrics.json")
        data["identity"] = {
            **data["identity"],
            "scope": "demo",
            "demo_dataset_id": "demo-42",
            "result_ref": None,
            "result_ref_reason": "demo не создаёт durable результат",
            "context_id": None,
            "data_revision": None,
            "data_revision_reason": "демо-данные без версии",
            "research_run_id": None,
        }
        ok, violations = sp.validate_scientific_presentation(data)
        self.assertTrue(ok, codes(violations))

    def test_comparison_scope_requires_run_and_comparison(self):
        data = load("valid_table_basic.json")
        data["identity"]["scope"] = "comparison"
        ok, violations = sp.validate_scientific_presentation(data)
        self.assertFalse(ok)
        self.assertIn("SP_V022_IDENTITY_REF_MISSING", codes(violations))


class RuleUnitTests(unittest.TestCase):
    def test_counts_ladder_direct(self):
        data = load("valid_chart_timeseries.json")
        data["preparation"]["counts"]["selected_rows"] = 70
        ok, violations = sp.validate_scientific_presentation(data)
        self.assertFalse(ok)
        self.assertIn("SP_V014_COUNTS_LADDER", codes(violations))

    def test_unknown_counts_require_reason(self):
        data = load("valid_chart_timeseries.json")
        data["preparation"]["counts"]["input_rows"] = None
        ok, violations = sp.validate_scientific_presentation(data)
        self.assertFalse(ok)
        self.assertIn("SP_V034_VALUE_REASON_XOR", codes(violations))

    def test_unit_reason_closed_set(self):
        data = load("valid_chart_timeseries.json")
        data["series"][0]["units"] = {"value": None, "reason": "какая-то причина"}
        ok, violations = sp.validate_scientific_presentation(data)
        self.assertFalse(ok)
        self.assertIn("SP_V006_UNITS_REASON_UNKNOWN", codes(violations))

    def test_monotone_interpolation_requires_note(self):
        data = load("valid_chart_timeseries.json")
        data["axes"][0]["interpolation"] = "monotone"
        ok, violations = sp.validate_scientific_presentation(data)
        self.assertFalse(ok)
        self.assertIn("SP_V031_INTERPOLATION_NOTE_REQUIRED", codes(violations))

    def test_legend_without_reason_rejected(self):
        data = load("valid_chart_timeseries.json")
        data["legend"] = {"ordering": [], "reason": None, "style_note": None}
        ok, violations = sp.validate_scientific_presentation(data)
        self.assertFalse(ok)
        self.assertIn("SP_V011_LEGEND_EMPTY_WITHOUT_REASON", codes(violations))

    def test_legend_single_series_direct_label_allowed(self):
        data = load("valid_chart_timeseries.json")
        data["series"] = [data["series"][0]]
        data["legend"] = {
            "ordering": [],
            "reason": "одиночная подписанная линия — прямая подпись вместо легенды",
            "style_note": None,
        }
        ok, violations = sp.validate_scientific_presentation(data)
        self.assertTrue(ok, codes(violations))


class LegacyReadTests(unittest.TestCase):
    def test_legacy_result_v1_read_is_explicit(self):
        fixture = load("legacy_visual_result_v1.json")
        reader = sp.read_legacy_visual_result_v1(fixture)
        mapped = reader["mapped"]
        self.assertEqual(mapped["identity.view_id"], "upload.chart.series")
        self.assertEqual(mapped["identity.producer_schema_version"], "pgv.visual_result/1")
        self.assertEqual(mapped["identity.result_ref"], "vr-0123456789abcdef0123456789abcdef")
        self.assertEqual(mapped["identity.data_digest.value"], fixture["payload"]["digest"])
        self.assertEqual(mapped["identity.data_digest.subject"], "result_slice")
        self.assertEqual(mapped["research_object.feature_column"], "sales")
        self.assertEqual(mapped["research_object.date_column"], "date")
        self.assertEqual(mapped["preparation.sorting.was_resorted"], True)
        self.assertEqual(mapped["preparation.sampling"]["mode"], "full")
        self.assertEqual(mapped["method.name"], "timeseries_line")
        self.assertEqual(mapped["method.origin"], "producer_freeze")
        self.assertEqual(mapped["timestamps.computed_at_reason"], "producer_not_reported")
        self.assertEqual(mapped["kind"], "chart")
        self.assertEqual(mapped["warnings"], ["исторический результат: original_count не сохранён"])

    def test_legacy_result_v1_does_not_invent_values(self):
        reader = sp.read_legacy_visual_result_v1(load("legacy_visual_result_v1.json"))
        mapped = reader["mapped"]
        for fabricated in [
            "series",
            "axes",
            "legend",
            "dataset.name",
            "identity.context_id",
            "identity.data_revision",
            "research_object.structure",
            "preparation.counts.valid_pairs",
            "platform_notice.text",
        ]:
            self.assertNotIn(fabricated, mapped)
        paths = {u["path"] for u in reader["unresolved"]}
        for expected in [
            "identity.context_id",
            "identity.data_revision",
            "dataset.name",
            "dataset.source_type",
            "research_object.goal",
            "research_object.structure",
            "time.observed_start",
            "preparation.counts.valid_pairs",
            "series",
            "legend",
            "method.method_version",
            "timestamps.frozen_at",
            "platform_notice",
        ]:
            self.assertIn(expected, paths)
        for entry in reader["unresolved"]:
            self.assertTrue(entry["reason"].strip())

    def test_legacy_result_v1_rejects_unknown_schema(self):
        data = load("legacy_visual_result_v1.json")
        data["schema_version"] = "pgv.visual_result/2"
        with self.assertRaises(ValueError):
            sp.read_legacy_visual_result_v1(data)

    def test_legacy_snapshot_v1_read_is_explicit(self):
        reader = sp.read_legacy_print_snapshot_v1(load("legacy_print_snapshot_v1.json"))
        mapped = reader["mapped"]
        self.assertEqual(mapped["identity.view_id"], "upload.chart.series")
        self.assertEqual(mapped["identity.scope"], "research")
        self.assertEqual(mapped["identity.context_id"], "ctx-1001")
        self.assertEqual(mapped["identity.data_revision"], "7")
        self.assertEqual(mapped["research_object.feature_column"], "sales")
        self.assertEqual(mapped["research_object.structure"], "univariate")
        self.assertEqual(mapped["preparation.sampling"]["mode"], "full")
        self.assertEqual(mapped["method.name"], "timeseries_line")
        self.assertEqual(mapped["timestamps.frozen_at"], "2026-11-30T10:00:00+00:00")
        self.assertEqual(mapped["timestamps.timezone"], "UTC")
        self.assertEqual(mapped["selection"], {"allowlist": [], "values": {}})
        paths = {u["path"] for u in reader["unresolved"]}
        self.assertIn("dataset.name", paths)
        self.assertIn("series", paths)
        self.assertIn("legend", paths)
        self.assertIn("platform_notice", paths)
        self.assertIn("timestamps.prepared_at", paths)

    def test_legacy_snapshot_v1_does_not_map_subtitle_as_dataset(self):
        reader = sp.read_legacy_print_snapshot_v1(load("legacy_print_snapshot_v1.json"))
        self.assertNotIn("dataset.name", reader["mapped"])


class MixedAndSectionRulesTests(unittest.TestCase):
    def test_chart_kind_forbids_table_section(self):
        data = load("valid_chart_timeseries.json")
        data["table"] = json.loads(json.dumps(load("valid_table_basic.json")["table"]))
        ok, violations = sp.validate_scientific_presentation(data)
        self.assertFalse(ok)
        self.assertIn("SP_V004_SECTION_CONFLICT", codes(violations))

    def test_heatmap_kind_forbids_series(self):
        data = load("valid_heatmap_signed.json")
        data["series"] = json.loads(json.dumps(load("valid_chart_timeseries.json")["series"]))
        ok, violations = sp.validate_scientific_presentation(data)
        self.assertFalse(ok)
        self.assertIn("SP_V004_SECTION_CONFLICT", codes(violations))

    def test_heatmap_requires_row_and_column_dimensions(self):
        data = load("valid_heatmap_signed.json")
        del data["heatmap"]["row_dimension"]
        ok, violations = sp.validate_scientific_presentation(data)
        self.assertFalse(ok)
        self.assertTrue(violations)


if __name__ == "__main__":
    unittest.main()
