# tests/unit/test_svis00_scenes.py
"""SVIS-00 — инвентарь научных сцен и корпус приёмки (TDD-корпус, Python).

План: upgrade_science_visual.md §6 SVIS-00 и §8. Python-зеркало валидирует
JSON-twin config/scientific_scenes.json тем же набором кодов SC_V001…SC_V026,
что и канонический TS-модуль packages/ui/lib/scientificScenes.ts (общий
корпус мутаций tests/fixtures/scientific_scenes), и сверяет знаменатель с
действующим runtime: реестром pgv.visual_registry/1, ADAPTER_SPECS
producer-адаптеров и export_view_ids (68 V01), static_demo (16) и
паспортными сайтами (pgv-04/pgv-13).
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from apps.api import scientific_scenes as ss

REPO_ROOT = Path(__file__).resolve().parents[2]
TWIN = REPO_ROOT / "config/scientific_scenes.json"
REGISTRY = REPO_ROOT / "config/visual_registry.json"
FIXTURES = REPO_ROOT / "tests/fixtures/scientific_scenes"


def codes(violations) -> list:
    return sorted({v["code"] for v in violations})


class TwinParityTests(unittest.TestCase):
    """JSON-twin версионирован и согласован с зеркалом."""

    def setUp(self) -> None:
        self.twin = json.loads(TWIN.read_text(encoding="utf-8"))
        self.registry = json.loads(REGISTRY.read_text(encoding="utf-8"))

    def test_twin_exists_and_versioned(self):
        self.assertEqual(self.twin["schema_version"], ss.SC_SCHEMA_VERSION)
        self.assertEqual(self.twin["generated_from"], ss.SC_GENERATED_FROM)
        self.assertEqual(self.twin["pgv_task"], "SVIS-00")

    def test_violation_codes_match_twin_exactly(self):
        self.assertEqual(sorted(ss.SC_VIOLATION_CODES), sorted(self.twin["violation_codes"]))
        self.assertEqual(len(ss.SC_VIOLATION_CODES), 26)

    def test_inventory_version_recomputes_from_core(self):
        recomputed = ss.recompute_inventory_version(self.twin)
        self.assertEqual(self.twin["inventory_version"], recomputed)

    def test_closed_sets_declared(self):
        self.assertEqual(self.twin["acceptance_ladder"], ss.SC_ACCEPTANCE_LADDER)
        self.assertEqual(self.twin["status_values"], ss.SC_STATUS_VALUES)
        self.assertEqual(self.twin["scene_kinds"], ss.SC_SCENE_KINDS)
        self.assertEqual(self.twin["section_kinds"], ss.SC_SECTION_KINDS)
        self.assertEqual(sorted(self.twin["future_task_ids"]), sorted(ss.SC_FUTURE_TASK_IDS))
        self.assertEqual(len(ss.SC_FUTURE_TASK_IDS), 18)


class CoverageTests(unittest.TestCase):
    """Полный знаменатель: 92 сайта реестра покрыты сценами."""

    def setUp(self) -> None:
        self.twin = json.loads(TWIN.read_text(encoding="utf-8"))
        self.registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
        self.violations = ss.validate_scenes_inventory(self.twin, self.registry)

    def test_authentic_inventory_passes_without_violations(self):
        self.assertEqual(self.violations, [])

    def test_every_registry_site_covered_once(self):
        sites = self.registry["sites"]
        view_scenes = [s for s in self.twin["scenes"] if s["scene_kind"] == "view"]
        self.assertEqual(len(view_scenes), len(sites))
        self.assertEqual({s["scene_id"] for s in view_scenes}, {v["view_id"] for v in sites})

    def test_subview_scenes_present(self):
        subviews = [s for s in self.twin["scenes"] if s["scene_kind"] == "subview"]
        self.assertEqual([s["scene_id"] for s in subviews], ["upload.overview.preview#full"])

    def test_component_files_exist(self):
        missing = ss.missing_component_files(self.twin, REPO_ROOT)
        self.assertEqual(missing, [])

    def test_unknown_scene_rejected(self):
        mutated = ss.apply_mutation(self.twin, {
            "op": "append",
            "path": ["scenes"],
            "value": {
                **self.twin["scenes"][0],
                "scene_id": "upload.chart.nonexistent",
                "view_id": "upload.chart.nonexistent",
                "component": "packages/ui/components/TimeSeriesLineChart.tsx#chart",
                "response_source": "pgv-03/upload_series",
                "criteria": ["sc13"],
            },
        })
        self.assertEqual(
            codes(ss.validate_scenes_inventory(mutated, self.registry)),
            ["SC_V004_VIEW_REF_UNKNOWN", "SC_V019_COUNTERS_MISMATCH", "SC_V026_INVENTORY_VERSION_MISMATCH"],
        )


class StatusTests(unittest.TestCase):
    """Честные статусы SOURCE/FREEZE/PRINT и знаменатель закрытия."""

    def setUp(self) -> None:
        self.twin = json.loads(TWIN.read_text(encoding="utf-8"))

    def test_demo_scenes_not_applicable_with_reason(self):
        demo = [s for s in self.twin["scenes"] if s["view_id"].startswith("navigator.")]
        self.assertEqual(len(demo), 16)
        for scene in demo:
            self.assertEqual(scene["acceptance"]["freeze"], "not_applicable")
            self.assertEqual(scene["acceptance"]["print"], "not_applicable")
            self.assertTrue(scene["acceptance"]["reasons"]["freeze"])
            self.assertTrue(scene["acceptance"]["reasons"]["print"])
            self.assertIn("sc06", scene["criteria"])

    def test_passport_sites_freeze_via_durable_layer(self):
        passport = [
            s for s in self.twin["scenes"]
            if s["response_source"].startswith(("pgv-04/", "pgv-13/"))
        ]
        self.assertEqual(len(passport), 8)
        for scene in passport:
            self.assertEqual(scene["acceptance"]["freeze"], "not_applicable")
            self.assertEqual(scene["acceptance"]["print"], "pending")

    def test_exportable_v01_all_pending(self):
        export = [
            s for s in self.twin["scenes"]
            if s["scene_kind"] == "view"
            and not s["view_id"].startswith("navigator.")
            and not s["response_source"].startswith(("pgv-04/", "pgv-13/"))
        ]
        self.assertEqual(len(export), 68)
        for scene in export:
            self.assertEqual(
                [scene["acceptance"][k] for k in ("source", "freeze", "print")],
                ["pending", "pending", "pending"],
            )

    def test_closure_denominator(self):
        # Знаменатель приёмки = 93 сцены + 18 строк паспортной матрицы = 111.
        closure = ss.scene_closure_status(self.twin)
        self.assertFalse(closure["full_closure_allowed"])
        self.assertEqual(closure["pending"]["source"], 111)
        self.assertEqual(closure["pending"]["freeze"], 87)
        self.assertEqual(closure["pending"]["print"], 95)
        self.assertEqual(closure["not_applicable"]["freeze"], 24)
        self.assertEqual(closure["not_applicable"]["print"], 16)


class MixedAndStatesTests(unittest.TestCase):
    """Mixed-секции и переключаемые состояния."""

    def setUp(self) -> None:
        self.twin = json.loads(TWIN.read_text(encoding="utf-8"))
        self.registry = json.loads(REGISTRY.read_text(encoding="utf-8"))

    def test_all_mixed_sites_have_sections(self):
        mixed = [v for v in self.registry["sites"] if v["renderer_kind"] == "mixed"]
        self.assertEqual(len(mixed), 16)
        scenes = {s["scene_id"]: s for s in self.twin["scenes"]}
        for site in mixed:
            self.assertGreaterEqual(len(scenes[site["view_id"]]["sections"]), 2)

    def test_navigator_passport_groups_cards_sections(self):
        scene = next(
            s for s in self.twin["scenes"] if s["scene_id"] == "navigator.upload.passport.groups"
        )
        self.assertEqual(len(scene["sections"]), 10)
        self.assertTrue(all(sec["kind"] == "html_cards" for sec in scene["sections"]))

    def test_correlation_display_states_match_sections(self):
        scene = next(
            s for s in self.twin["scenes"] if s["scene_id"] == "eda.correlation.acf_pacf"
        )
        display = next(a for a in scene["states"] if a["axis_id"] == "display")
        self.assertEqual(display["values"], ["acf", "pacf", "table"])
        section_ids = {sec["section_id"] for sec in scene["sections"]}
        self.assertTrue({"acf", "pacf", "table"} <= section_ids)

    def test_expandable_panel_axes_count(self):
        count = sum(
            1 for s in self.twin["scenes"]
            if any(a["axis_id"] == "panel_display" for a in s["states"])
        )
        self.assertEqual(count, 30)

    def test_print_section_overrides(self):
        scenes = {s["scene_id"]: s for s in self.twin["scenes"]}
        self.assertEqual(scenes["eda.ih.conditional_map"]["print_sections"], ["ih_conditional"])
        self.assertEqual(scenes["upload.passport.panel"]["print_sections"], ["passport_record"])
        self.assertEqual(scenes["upload.passport.comparison"]["print_sections"], ["passport_comparison"])


class CorpusScenarioMatrixTests(unittest.TestCase):
    """Корпус датасетов, каталог §8 и паспортная матрица §5.5."""

    def setUp(self) -> None:
        self.twin = json.loads(TWIN.read_text(encoding="utf-8"))

    def test_corpus_unique_and_honest_sources(self):
        corpus = self.twin["corpus"]
        self.assertEqual(len(corpus), 14)
        ids = [c["corpus_id"] for c in corpus]
        self.assertEqual(len(set(ids)), 14)
        for entry in corpus:
            self.assertIn(entry["source"]["kind"], ss.SC_CORPUS_SOURCE_KINDS)
            self.assertTrue(entry["source"]["reference"])
            if entry["source"]["kind"] == "recipe":
                self.assertEqual(entry["source"].get("materialized", []), [])
            if not entry["covers_scenarios"]:
                self.assertTrue(entry.get("plan_ref"))

    def test_scenario_catalog_exact_23_and_covered(self):
        catalog = self.twin["scenario_catalog"]
        self.assertEqual(len(catalog), 23)
        self.assertEqual(
            sorted(s["scenario_id"] for s in catalog),
            [f"sc{i:02d}" for i in range(1, 24)],
        )
        for scenario in catalog:
            self.assertGreaterEqual(len(scenario["covered_by"]), 1)

    def test_criteria_refs_resolve(self):
        known = {s["scenario_id"] for s in self.twin["scenario_catalog"]}
        known |= {c["corpus_id"] for c in self.twin["corpus"]}
        for scene in self.twin["scenes"]:
            self.assertGreaterEqual(len(scene["criteria"]), 1)
            self.assertTrue(set(scene["criteria"]) <= known)
        for row in self.twin["passport_matrix"]:
            self.assertGreaterEqual(len(row["criteria"]), 1)
            self.assertTrue(set(row["criteria"]) <= known)

    def test_passport_matrix_required_rows(self):
        matrix = self.twin["passport_matrix"]
        self.assertEqual(len(matrix), 18)
        required = ss.SC_REQUIRED_MATRIX_IDS
        ids = {row["matrix_id"] for row in matrix}
        self.assertTrue(set(required) <= ids)
        stages = {row["stage"] for row in matrix if row["stage"] is not None}
        self.assertTrue({"start", "validation", "exit", "modeling_entry", "panel_entry"} <= stages)

    def test_counters_match_arrays(self):
        counters = self.twin["counters"]
        self.assertEqual(counters["view_scenes"], 92)
        self.assertEqual(counters["subview_scenes"], 1)
        self.assertEqual(counters["mixed_sites"], 16)
        self.assertEqual(counters["mixed_sections"], 86)
        self.assertEqual(counters["corpus_datasets"], 14)
        self.assertEqual(counters["passport_matrix_rows"], 18)
        self.assertEqual(counters["scenarios"], 23)
        registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
        recomputed = ss.compute_counters(
            self.twin["scenes"],
            self.twin["corpus"],
            self.twin["passport_matrix"],
            self.twin["scenario_catalog"],
            len(registry["sites"]),
        )
        self.assertEqual(counters, recomputed)


class MutationCorpusTests(unittest.TestCase):
    """Общий корпус мутаций: Python отвергает теми же точными кодами."""

    def setUp(self) -> None:
        self.twin = json.loads(TWIN.read_text(encoding="utf-8"))
        self.registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
        manifest = json.loads((FIXTURES / "expected.json").read_text(encoding="utf-8"))
        self.manifest_names = set(manifest["mutations"])
        files = {p.name for p in FIXTURES.glob("*.json")} - {"expected.json"}
        self.assertEqual(self.manifest_names, files)

    def test_mutations_rejected_with_exact_codes(self):
        for name in sorted(self.manifest_names):
            fixture = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
            with self.subTest(fixture=name):
                mutated = self.twin
                for mutation in fixture["mutations"]:
                    mutated = ss.apply_mutation(mutated, mutation)
                self.assertEqual(
                    codes(ss.validate_scenes_inventory(mutated, self.registry)),
                    sorted(fixture["expected_codes"]),
                )


class RuntimeCrossCheckTests(unittest.TestCase):
    """Сверка знаменателя с действующим runtime (stdlib-импорты)."""

    def setUp(self) -> None:
        self.twin = json.loads(TWIN.read_text(encoding="utf-8"))

    def test_adapter_specs_cover_68_views(self):
        from apps.api.visual_producers import ADAPTER_SPECS, static_demo_view_ids

        registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
        adapters = {v["view_id"]: v["source_adapter"] for v in registry["sites"]}
        self.assertEqual(len(ADAPTER_SPECS), 68)
        self.assertEqual(len(static_demo_view_ids()), 16)
        scenes = {s["scene_id"]: s for s in self.twin["scenes"]}
        for view_id in ADAPTER_SPECS:
            scene = scenes[view_id]
            self.assertEqual(scene["response_source"], adapters[view_id])

    def test_export_view_ids_match_ordinary_scenes(self):
        from apps.api.visual_exports import export_view_ids

        export = export_view_ids()
        self.assertEqual(len(export), 68)
        scenes = {
            s["view_id"]: s for s in self.twin["scenes"]
            if not s["view_id"].startswith("navigator.")
            and not s["response_source"].startswith(("pgv-04/", "pgv-13/"))
        }
        self.assertEqual(set(export), set(scenes))

    def test_passport_sites_from_registry(self):
        registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
        passport = [
            v for v in registry["sites"]
            if v["source_adapter"].startswith(("pgv-04/", "pgv-13/"))
        ]
        self.assertEqual(len(passport), 8)
        scenes = {s["view_id"] for s in self.twin["scenes"]}
        for site in passport:
            self.assertIn(site["view_id"], scenes)


if __name__ == "__main__":
    unittest.main()
