"""SVIS-00 — инвентарь научных сцен и корпус приёмки.

Python-зеркало канонического TypeScript-модуля
packages/ui/lib/scientificScenes.ts (план upgrade_science_visual.md §6
SVIS-00, §8; корректировка spec_passport_graphics_visual.md §6.2):
валидация JSON-twin config/scientific_scenes.json кодами SC_V001…SC_V026
против действующего реестра config/visual_registry.json, знаменатель
SOURCE/FREEZE/PRINT и общий с Jest корпус мутаций
tests/fixtures/scientific_scenes.

Модуль чистый stdlib без side effects; runtime-пути API его не
импортируют, новые HTTP-маршруты не вводятся, DDL не требуется.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

SC_SCHEMA_VERSION = "pgv.scientific_scene_inventory/1"
SC_GENERATED_FROM = "packages/ui/lib/scientificScenes.ts"
SC_PGV_TASK = "SVIS-00"

SC_ACCEPTANCE_LADDER = ["SOURCE", "FREEZE", "PRINT"]
SC_STATUS_VALUES = ["pending", "accepted", "not_applicable"]
SC_SCENE_KINDS = ["view", "subview"]
SC_SECTION_KINDS = ["recharts_svg", "inline_svg", "html_table", "html_heatmap", "html_cards"]
SC_CORPUS_SOURCE_KINDS = ["existing_generator", "existing_fixture", "recipe"]
SC_PASSPORT_MODES = ["single", "set", "compare", "workflow"]
SC_PASSPORT_UNIVERSES = ["single", "panel", "not_applicable"]
SC_PASSPORT_STAGES = ["start", "validation", "exit", "modeling_entry", "panel_entry"]
SC_FUTURE_TASK_IDS = [
    "SVIS-00", "SVIS-01", "SVIS-02", "SVIS-03", "SVIS-04", "SVIS-05",
    "SVIS-06", "SVIS-07", "SVIS-08", "SVIS-09", "SVIS-10", "SVIS-11",
    "SVIS-12", "SVIS-13", "SVIS-14", "SVIS-15", "SVIS-16", "SVIS-CERT",
]

SC_VIOLATION_CODES = [
    "SC_V001_SCHEMA_VERSION_UNKNOWN",
    "SC_V002_SCENE_ID_DUPLICATE",
    "SC_V003_SCENE_ID_MALFORMED",
    "SC_V004_VIEW_REF_UNKNOWN",
    "SC_V005_REGISTRY_VIEW_UNCOVERED",
    "SC_V006_STATUS_UNKNOWN",
    "SC_V007_STATUS_REASON_MISSING",
    "SC_V008_CRITERIA_EMPTY",
    "SC_V009_CRITERIA_REF_UNKNOWN",
    "SC_V010_MIXED_SECTIONS_INVALID",
    "SC_V011_SECTION_KIND_UNKNOWN",
    "SC_V012_SECTION_ID_DUPLICATE",
    "SC_V013_CORPUS_RECORD_INVALID",
    "SC_V014_CORPUS_SOURCE_UNKNOWN",
    "SC_V015_SCENARIO_COVERED_BY_UNKNOWN",
    "SC_V016_SCENARIO_CATALOG_INVALID",
    "SC_V017_PASSPORT_MATRIX_INCOMPLETE",
    "SC_V018_PASSPORT_ROW_INVALID",
    "SC_V019_COUNTERS_MISMATCH",
    "SC_V020_FIELD_TYPE_INVALID",
    "SC_V021_FIELD_UNKNOWN",
    "SC_V022_ADAPTER_REF_UNKNOWN",
    "SC_V023_COMPONENT_REF_INVALID",
    "SC_V024_STATE_AXIS_INVALID",
    "SC_V025_DEMO_EXPORT_FORBIDDEN",
    "SC_V026_INVENTORY_VERSION_MISMATCH",
]

SC_REQUIRED_MATRIX_IDS = [
    "pm-01-p01-single-start",
    "pm-02-p01-single-validation",
    "pm-03-p01-single-exit",
    "pm-04-p01-single-modeling_entry",
    "pm-05-p01-single-panel_entry",
    "pm-06-p01-set-trajectory",
    "pm-07-p01-set-explicit-refs",
    "pm-08-p02-compare-checkpoint",
    "pm-09-p02-compare-two-refs",
    "pm-10-p01-history-version",
    "pm-11-p02-history-pair",
    "pm-12-reused-confirmation",
    "pm-13-unchanged-tristate",
    "pm-14-panel-build-confirm",
    "pm-15-set-partial-gaps",
    "pm-16-metadata-after-reload",
    "pm-17-profile-choice",
    "pm-18-d02-not-p01",
]

_VIEW_ID_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$")
_SUBVIEW_SUFFIX_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_AXIS_ID_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_SECTION_ID_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_CORPUS_ID_RE = re.compile(r"^corpus_[a-z0-9_]+$")
_MATRIX_ID_RE = re.compile(r"^pm-\d{2}-[a-z0-9_-]+$")
_COMPONENT_RE = re.compile(r"^(packages|apps)/[A-Za-z0-9_/.-]+\.(tsx|ts)(#[A-Za-z0-9_./=-]+)?$")

_SCENE_FIELDS = [
    "scene_id", "scene_kind", "view_id", "module_id", "renderer_kind",
    "applicability", "component", "renderer_component", "response_source",
    "semantic_owner", "view_params", "required_refs", "print_sections",
    "states", "sections", "acceptance", "criteria", "tests", "notes",
]
_CORPUS_FIELDS = ["corpus_id", "title", "source", "covers_scenarios", "plan_ref", "expected_properties", "notes"]
_MATRIX_FIELDS = [
    "matrix_id", "title", "object", "stage", "universe", "mode", "source",
    "print_form", "delivery", "confirmation", "acceptance", "criteria", "points", "notes",
]
_TOP_FIELDS = [
    "schema_version", "inventory_version", "generated_from", "pgv_task",
    "acceptance_ladder", "status_values", "scene_kinds", "section_kinds",
    "future_task_ids", "violation_codes", "counters", "scenes", "corpus",
    "passport_matrix", "scenario_catalog",
]


def _violation(code: str, path: str, message: str) -> dict:
    return {"code": code, "path": path, "message": message}


def _unknown_fields(record: dict, known: list, path: str) -> list:
    return [
        _violation("SC_V021_FIELD_UNKNOWN", f"{path}.{key}", f'unknown field "{key}"')
        for key in record.keys()
        if key not in known
    ]


def _is_str_array(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def _is_str(value: Any) -> bool:
    return isinstance(value, str)


def _fnv1a64_utf8(data: bytes) -> int:
    h = 0xCBF29CE484222325
    prime = 0x100000001B3
    mask = 0xFFFFFFFFFFFFFFFF
    for byte in data:
        h ^= byte
        h = (h * prime) & mask
    return h


def recompute_inventory_version(twin: dict) -> str:
    """Тот же канон, что TS sceneInventoryVersion: core-ключи в порядке
    scenes, corpus, passport_matrix, scenario_catalog."""
    core = {key: twin[key] for key in ("scenes", "corpus", "passport_matrix", "scenario_catalog")}
    canonical = json.dumps(core, ensure_ascii=False, separators=(",", ":"))
    return "sv00-{:016x}".format(_fnv1a64_utf8(canonical.encode("utf-8")))


def load_scenes_inventory(root: Path | None = None) -> dict:
    base = root or Path(__file__).resolve().parents[2]
    return json.loads((base / "config/scientific_scenes.json").read_text(encoding="utf-8"))


def load_visual_registry(root: Path | None = None) -> dict:
    base = root or Path(__file__).resolve().parents[2]
    return json.loads((base / "config/visual_registry.json").read_text(encoding="utf-8"))


def compute_counters(scenes: list, corpus: list, matrix: list, catalog: list, registry_sites: int) -> dict:
    acceptance = {
        ladder: {"pending": 0, "accepted": 0, "not_applicable": 0}
        for ladder in ("source", "freeze", "print")
    }
    for record in list(scenes) + list(matrix):
        acc = record["acceptance"]
        for ladder in ("source", "freeze", "print"):
            # Невалидный статус уже отражён SC_V006; счётчик честно не растёт.
            status = acc[ladder]
            if status not in ("pending", "accepted", "not_applicable"):
                continue
            acceptance[ladder][status] += 1
    return {
        "registry_sites": registry_sites,
        "view_scenes": sum(1 for s in scenes if s["scene_kind"] == "view"),
        "subview_scenes": sum(1 for s in scenes if s["scene_kind"] == "subview"),
        "mixed_sites": sum(1 for s in scenes if s["renderer_kind"] == "mixed"),
        "mixed_sections": sum(len(s["sections"]) for s in scenes),
        "expandable_panel_views": sum(
            1 for s in scenes if any(a["axis_id"] == "panel_display" for a in s["states"])
        ),
        "corpus_datasets": len(corpus),
        "passport_matrix_rows": len(matrix),
        "scenarios": len(catalog),
        "acceptance": acceptance,
    }


def scene_closure_status(inventory: dict) -> dict:
    counters = compute_counters(inventory["scenes"], [], inventory["passport_matrix"], [], 0)
    pending = {l: counters["acceptance"][l]["pending"] for l in ("source", "freeze", "print")}
    return {
        "full_closure_allowed": all(v == 0 for v in pending.values()),
        "pending": pending,
        "accepted": {l: counters["acceptance"][l]["accepted"] for l in ("source", "freeze", "print")},
        "not_applicable": {
            l: counters["acceptance"][l]["not_applicable"] for l in ("source", "freeze", "print")
        },
    }


def missing_component_files(inventory: dict, root: Path) -> list:
    missing = []
    for scene in inventory["scenes"]:
        file_path = scene["component"].split("#")[0]
        if not (root / file_path).is_file():
            missing.append(scene["component"])
    return missing


def _check_acceptance(violations: list, acceptance: Any, path: str) -> None:
    if not isinstance(acceptance, dict):
        violations.append(_violation("SC_V020_FIELD_TYPE_INVALID", path, "acceptance must be an object"))
        return
    violations.extend(_unknown_fields(acceptance, ["source", "freeze", "print", "reasons"], path))
    reasons = acceptance.get("reasons") or {}
    for ladder in ("source", "freeze", "print"):
        status = acceptance.get(ladder)
        if status not in SC_STATUS_VALUES:
            violations.append(_violation("SC_V006_STATUS_UNKNOWN", f"{path}.{ladder}", f'unknown status "{status}"'))
            continue
        if status in ("not_applicable", "accepted") and not _is_str(reasons.get(ladder)):
            code = "SC_V007_STATUS_REASON_MISSING"
            message = (
                "not_applicable requires a reason"
                if status == "not_applicable"
                else "accepted requires evidence in reasons"
            )
            violations.append(_violation(code, f"{path}.reasons.{ladder}", message))


def _check_criteria_refs(
    violations: list, refs: Any, path: str, known: set, allow_empty: bool = False
) -> None:
    if not _is_str_array(refs):
        violations.append(_violation("SC_V020_FIELD_TYPE_INVALID", path, "criteria must be a string array"))
        return
    if not refs and not allow_empty:
        violations.append(_violation("SC_V008_CRITERIA_EMPTY", path, "criteria must not be empty"))
        return
    for ref in refs:
        if ref not in known:
            violations.append(_violation("SC_V009_CRITERIA_REF_UNKNOWN", path, f'unknown criteria ref "{ref}"'))


def _check_corpus_source(violations: list, source: Any, path: str) -> None:
    if not isinstance(source, dict):
        violations.append(_violation("SC_V014_CORPUS_SOURCE_UNKNOWN", f"{path}.source", "source must be an object"))
        return
    violations.extend(_unknown_fields(source, ["kind", "reference", "materialized"], f"{path}.source"))
    if source.get("kind") not in SC_CORPUS_SOURCE_KINDS:
        violations.append(_violation(
            "SC_V014_CORPUS_SOURCE_UNKNOWN",
            f"{path}.source.kind",
            f'unknown source kind "{source.get("kind")}"',
        ))
    if not _is_str(source.get("reference")) or not source["reference"]:
        violations.append(_violation(
            "SC_V014_CORPUS_SOURCE_UNKNOWN", f"{path}.source.reference", "reference must be a non-empty string"
        ))
    if source.get("kind") == "recipe" and source.get("materialized"):
        violations.append(_violation(
            "SC_V014_CORPUS_SOURCE_UNKNOWN",
            f"{path}.source.materialized",
            "recipe must not claim materialized artifacts",
        ))


def validate_scenes_inventory(inventory: Any, registry: dict) -> list:
    """Полный валидатор; зеркален validateSceneInventory (TS)."""
    violations: list = []
    if not isinstance(inventory, dict):
        return [_violation("SC_V001_SCHEMA_VERSION_UNKNOWN", "$", "inventory must be an object")]
    violations.extend(_unknown_fields(inventory, _TOP_FIELDS, "$"))

    if inventory.get("schema_version") != SC_SCHEMA_VERSION:
        violations.append(_violation(
            "SC_V001_SCHEMA_VERSION_UNKNOWN", "schema_version", f"expected {SC_SCHEMA_VERSION}"
        ))

    scenes = inventory.get("scenes") if isinstance(inventory.get("scenes"), list) else []
    corpus = inventory.get("corpus") if isinstance(inventory.get("corpus"), list) else []
    matrix = inventory.get("passport_matrix") if isinstance(inventory.get("passport_matrix"), list) else []
    catalog = inventory.get("scenario_catalog") if isinstance(inventory.get("scenario_catalog"), list) else []

    registry_by_id = {site["view_id"]: site for site in registry.get("sites", [])}
    covered_view_ids: set = set()
    seen_scene_ids: dict = {}
    scene_ids: set = set()
    # Известные ссылки для критериев/покрытия — до обработки сцен.
    known_refs: set = {
        c["corpus_id"] for c in corpus if isinstance(c, dict) and "corpus_id" in c
    } | {
        s["scenario_id"] for s in catalog if isinstance(s, dict) and "scenario_id" in s
    }

    for index, scene in enumerate(scenes):
        path = f"scenes[{index}]"
        violations.extend(_unknown_fields(scene, _SCENE_FIELDS, path))
        scene_id = scene.get("scene_id") if _is_str(scene.get("scene_id")) else ""
        view_id = scene.get("view_id") if _is_str(scene.get("view_id")) else ""
        scene_kind = scene.get("scene_kind") if _is_str(scene.get("scene_kind")) else ""
        renderer_kind = scene.get("renderer_kind") if _is_str(scene.get("renderer_kind")) else ""

        if scene_kind not in SC_SCENE_KINDS:
            violations.append(_violation(
                "SC_V020_FIELD_TYPE_INVALID", f"{path}.scene_kind", f'unknown scene_kind "{scene_kind}"'
            ))
        if not scene_id or scene_id in seen_scene_ids:
            violations.append(_violation(
                "SC_V002_SCENE_ID_DUPLICATE",
                f"{path}.scene_id",
                f'duplicate scene_id "{scene_id}"' if scene_id in seen_scene_ids else "empty scene_id",
            ))
        seen_scene_ids[scene_id] = index
        scene_ids.add(scene_id)

        if scene_kind == "view":
            if scene_id != view_id or not _VIEW_ID_RE.match(scene_id):
                violations.append(_violation(
                    "SC_V003_SCENE_ID_MALFORMED",
                    f"{path}.scene_id",
                    "view-scene scene_id must equal canonical view_id",
                ))
        elif scene_kind == "subview":
            hash_index = scene_id.find("#")
            if (
                hash_index <= 0
                or scene_id[:hash_index] != view_id
                or not _SUBVIEW_SUFFIX_RE.match(scene_id[hash_index + 1:])
            ):
                violations.append(_violation(
                    "SC_V003_SCENE_ID_MALFORMED",
                    f"{path}.scene_id",
                    "subview scene_id must be <view_id>#<suffix>",
                ))

        site = registry_by_id.get(view_id)
        if site is None:
            violations.append(_violation(
                "SC_V004_VIEW_REF_UNKNOWN", f"{path}.view_id", f'unknown view_id "{view_id}"'
            ))
        else:
            covered_view_ids.add(view_id)
            if scene.get("response_source") != site["source_adapter"]:
                violations.append(_violation(
                    "SC_V022_ADAPTER_REF_UNKNOWN",
                    f"{path}.response_source",
                    f'expected registry source_adapter "{site["source_adapter"]}"',
                ))
            if scene.get("renderer_kind") != site["renderer_kind"]:
                violations.append(_violation(
                    "SC_V020_FIELD_TYPE_INVALID", f"{path}.renderer_kind", "renderer_kind must match registry"
                ))

        component = scene.get("component") if _is_str(scene.get("component")) else ""
        if not _COMPONENT_RE.match(component):
            violations.append(_violation(
                "SC_V023_COMPONENT_REF_INVALID",
                f"{path}.component",
                "component must be <repo-path>.tsx#<anchor>",
            ))
        if not _is_str(scene.get("semantic_owner")) or not scene["semantic_owner"]:
            violations.append(_violation(
                "SC_V020_FIELD_TYPE_INVALID", f"{path}.semantic_owner", "semantic_owner must be a non-empty string"
            ))
        for field in ("view_params", "required_refs", "tests"):
            if not _is_str_array(scene.get(field)):
                violations.append(_violation(
                    "SC_V020_FIELD_TYPE_INVALID", f"{path}.{field}", "must be string arrays"
                ))
        if not _is_str_array(scene.get("print_sections")) or not scene["print_sections"]:
            violations.append(_violation(
                "SC_V020_FIELD_TYPE_INVALID",
                f"{path}.print_sections",
                "print_sections must be a non-empty string array",
            ))

        sections = scene.get("sections") if isinstance(scene.get("sections"), list) else []
        if renderer_kind == "mixed" and len(sections) < 2:
            violations.append(_violation(
                "SC_V010_MIXED_SECTIONS_INVALID", f"{path}.sections", "mixed site must enumerate >=2 sections"
            ))
        if renderer_kind != "mixed" and sections:
            violations.append(_violation(
                "SC_V010_MIXED_SECTIONS_INVALID",
                f"{path}.sections",
                "non-mixed scene must not declare sections",
            ))
        seen_section_ids: set = set()
        for s_index, section in enumerate(sections):
            s_path = f"{path}.sections[{s_index}]"
            violations.extend(_unknown_fields(section, ["section_id", "kind", "title"], s_path))
            section_id = section.get("section_id") if _is_str(section.get("section_id")) else ""
            if not _SECTION_ID_RE.match(section_id):
                violations.append(_violation(
                    "SC_V012_SECTION_ID_DUPLICATE", f"{s_path}.section_id", "malformed section_id"
                ))
            elif section_id in seen_section_ids:
                violations.append(_violation(
                    "SC_V012_SECTION_ID_DUPLICATE",
                    f"{s_path}.section_id",
                    f'duplicate section_id "{section_id}"',
                ))
            seen_section_ids.add(section_id)
            if section.get("kind") not in SC_SECTION_KINDS:
                violations.append(_violation(
                    "SC_V011_SECTION_KIND_UNKNOWN",
                    f"{s_path}.kind",
                    f'unknown section kind "{section.get("kind")}"',
                ))
            if not _is_str(section.get("title")) or not section["title"]:
                violations.append(_violation(
                    "SC_V020_FIELD_TYPE_INVALID", f"{s_path}.title", "title must be a non-empty string"
                ))

        states = scene.get("states") if isinstance(scene.get("states"), list) else []
        seen_axis_ids: set = set()
        for a_index, axis in enumerate(states):
            a_path = f"{path}.states[{a_index}]"
            violations.extend(_unknown_fields(axis, ["axis_id", "values", "default", "note"], a_path))
            axis_id = axis.get("axis_id") if _is_str(axis.get("axis_id")) else ""
            if not _AXIS_ID_RE.match(axis_id):
                violations.append(_violation(
                    "SC_V024_STATE_AXIS_INVALID", f"{a_path}.axis_id", "malformed axis_id"
                ))
            elif axis_id in seen_axis_ids:
                violations.append(_violation(
                    "SC_V024_STATE_AXIS_INVALID",
                    f"{a_path}.axis_id",
                    f'duplicate axis_id "{axis_id}"',
                ))
            seen_axis_ids.add(axis_id)
            values = axis.get("values")
            if not _is_str_array(values) or not values:
                violations.append(_violation(
                    "SC_V024_STATE_AXIS_INVALID",
                    f"{a_path}.values",
                    "values must be a non-empty string array",
                ))
            else:
                default = axis.get("default")
                if not _is_str_array(default) or not default or not set(default) <= set(values):
                    violations.append(_violation(
                        "SC_V024_STATE_AXIS_INVALID",
                        f"{a_path}.default",
                        "default must be a non-empty subset of values",
                    ))

        _check_acceptance(violations, scene.get("acceptance"), f"{path}.acceptance")
        if view_id.startswith("navigator.") and scene.get("acceptance", {}).get("freeze") != "not_applicable":
            violations.append(_violation(
                "SC_V025_DEMO_EXPORT_FORBIDDEN",
                f"{path}.acceptance.freeze",
                "static_demo scenes must keep FREEZE not_applicable",
            ))
        if view_id.startswith("navigator.") and scene.get("acceptance", {}).get("print") != "not_applicable":
            violations.append(_violation(
                "SC_V025_DEMO_EXPORT_FORBIDDEN",
                f"{path}.acceptance.print",
                "static_demo scenes must keep PRINT not_applicable",
            ))
        _check_criteria_refs(violations, scene.get("criteria"), f"{path}.criteria", known_refs)

    for site in registry.get("sites", []):
        if site["view_id"] not in covered_view_ids:
            violations.append(_violation(
                "SC_V005_REGISTRY_VIEW_UNCOVERED",
                "scenes",
                f'registry view "{site["view_id"]}" is not covered by any scene',
            ))

    known_refs_after: set = known_refs
    seen_corpus_ids: set = set()
    for index, entry in enumerate(corpus):
        path = f"corpus[{index}]"
        violations.extend(_unknown_fields(entry, _CORPUS_FIELDS, path))
        corpus_id = entry.get("corpus_id") if _is_str(entry.get("corpus_id")) else ""
        if not _CORPUS_ID_RE.match(corpus_id):
            violations.append(_violation(
                "SC_V013_CORPUS_RECORD_INVALID", f"{path}.corpus_id", "malformed corpus_id"
            ))
        elif corpus_id in seen_corpus_ids:
            violations.append(_violation(
                "SC_V013_CORPUS_RECORD_INVALID",
                f"{path}.corpus_id",
                f'duplicate corpus_id "{corpus_id}"',
            ))
        seen_corpus_ids.add(corpus_id)
        covers = entry.get("covers_scenarios")
        if not _is_str_array(covers):
            violations.append(_violation(
                "SC_V020_FIELD_TYPE_INVALID",
                f"{path}.covers_scenarios",
                "covers_scenarios must be a string array",
            ))
        elif not covers and not (_is_str(entry.get("plan_ref")) and entry["plan_ref"]):
            violations.append(_violation(
                "SC_V013_CORPUS_RECORD_INVALID",
                f"{path}.covers_scenarios",
                "empty coverage requires plan_ref",
            ))
        _check_criteria_refs(violations, covers, f"{path}.covers_scenarios", known_refs, allow_empty=True)
        if not _is_str_array(entry.get("expected_properties")) or not entry["expected_properties"]:
            violations.append(_violation(
                "SC_V020_FIELD_TYPE_INVALID",
                f"{path}.expected_properties",
                "expected_properties must be a non-empty string array",
            ))
        _check_corpus_source(violations, entry.get("source"), path)

    expected_scenario_ids = {f"sc{i:02d}" for i in range(1, 24)}
    seen_scenario_ids: set = set()
    for index, scenario in enumerate(catalog):
        path = f"scenario_catalog[{index}]"
        violations.extend(_unknown_fields(scenario, ["scenario_id", "title", "covered_by"], path))
        scenario_id = scenario.get("scenario_id") if _is_str(scenario.get("scenario_id")) else ""
        if scenario_id in seen_scenario_ids:
            violations.append(_violation(
                "SC_V016_SCENARIO_CATALOG_INVALID",
                f"{path}.scenario_id",
                f'duplicate scenario_id "{scenario_id}"',
            ))
        seen_scenario_ids.add(scenario_id)
        covered_by = scenario.get("covered_by") if isinstance(scenario.get("covered_by"), list) else []
        if not covered_by:
            violations.append(_violation(
                "SC_V016_SCENARIO_CATALOG_INVALID",
                f"{path}.covered_by",
                "scenario must have at least one coverage ref",
            ))
        for r_index, ref in enumerate(covered_by):
            r_path = f"{path}.covered_by[{r_index}]"
            violations.extend(_unknown_fields(ref, ["kind", "id"], r_path))
            kind = ref.get("kind")
            if kind not in ("corpus", "scene", "passport_matrix", "future_task"):
                violations.append(_violation(
                    "SC_V016_SCENARIO_CATALOG_INVALID",
                    f"{r_path}.kind",
                    f'unknown coverage kind "{kind}"',
                ))
                continue
            target = ref.get("id")
            if kind == "corpus" and target not in seen_corpus_ids:
                violations.append(_violation(
                    "SC_V015_SCENARIO_COVERED_BY_UNKNOWN",
                    f"{r_path}.id",
                    f'unknown corpus id "{target}"',
                ))
            elif kind == "scene" and target not in scene_ids:
                violations.append(_violation(
                    "SC_V015_SCENARIO_COVERED_BY_UNKNOWN",
                    f"{r_path}.id",
                    f'unknown scene id "{target}"',
                ))
            elif kind == "passport_matrix" and target not in {row.get("matrix_id") for row in matrix}:
                violations.append(_violation(
                    "SC_V015_SCENARIO_COVERED_BY_UNKNOWN",
                    f"{r_path}.id",
                    f'unknown passport_matrix id "{target}"',
                ))
            elif kind == "future_task" and target not in SC_FUTURE_TASK_IDS:
                violations.append(_violation(
                    "SC_V015_SCENARIO_COVERED_BY_UNKNOWN",
                    f"{r_path}.id",
                    f'unknown future task "{target}"',
                ))
    if seen_scenario_ids != expected_scenario_ids or len(catalog) != 23:
        violations.append(_violation(
            "SC_V016_SCENARIO_CATALOG_INVALID",
            "scenario_catalog",
            "catalog must contain exactly sc01…sc23",
        ))

    seen_matrix_ids: set = set()
    matrix_ids: set = set()
    for index, row in enumerate(matrix):
        path = f"passport_matrix[{index}]"
        violations.extend(_unknown_fields(row, _MATRIX_FIELDS, path))
        matrix_id = row.get("matrix_id") if _is_str(row.get("matrix_id")) else ""
        if not _MATRIX_ID_RE.match(matrix_id):
            violations.append(_violation(
                "SC_V018_PASSPORT_ROW_INVALID", f"{path}.matrix_id", "malformed matrix_id"
            ))
        elif matrix_id in seen_matrix_ids:
            violations.append(_violation(
                "SC_V018_PASSPORT_ROW_INVALID",
                f"{path}.matrix_id",
                f'duplicate matrix_id "{matrix_id}"',
            ))
        seen_matrix_ids.add(matrix_id)
        matrix_ids.add(matrix_id)
        mode = row.get("mode")
        if mode not in SC_PASSPORT_MODES:
            violations.append(_violation(
                "SC_V018_PASSPORT_ROW_INVALID", f"{path}.mode", f'unknown mode "{mode}"'
            ))
        if row.get("universe") not in SC_PASSPORT_UNIVERSES:
            violations.append(_violation(
                "SC_V018_PASSPORT_ROW_INVALID",
                f"{path}.universe",
                f'unknown universe "{row.get("universe")}"',
            ))
        if row.get("print_form") not in ("P01", "P02"):
            violations.append(_violation(
                "SC_V018_PASSPORT_ROW_INVALID", f"{path}.print_form", "print_form must be P01 or P02"
            ))
        stage = row.get("stage")
        if stage is not None and not _is_str(stage):
            violations.append(_violation(
                "SC_V018_PASSPORT_ROW_INVALID", f"{path}.stage", "stage must be a string or null"
            ))
        elif _is_str(stage) and stage not in SC_PASSPORT_STAGES:
            violations.append(_violation(
                "SC_V018_PASSPORT_ROW_INVALID", f"{path}.stage", f'unknown stage "{stage}"'
            ))
        if mode in ("set", "compare") and row.get("stage") is not None:
            violations.append(_violation(
                "SC_V018_PASSPORT_ROW_INVALID",
                f"{path}.stage",
                f"{mode} rows reference a checkpoint/refs, not a stage",
            ))
        for field in ("title", "object", "source", "delivery", "confirmation"):
            if not _is_str(row.get(field)) or not row[field]:
                violations.append(_violation(
                    "SC_V018_PASSPORT_ROW_INVALID", f"{path}.{field}", "must be a non-empty string"
                ))
        if not _is_str_array(row.get("points")) or not row["points"]:
            violations.append(_violation(
                "SC_V018_PASSPORT_ROW_INVALID",
                f"{path}.points",
                "points must be a non-empty string array",
            ))
        _check_acceptance(violations, row.get("acceptance"), f"{path}.acceptance")
        _check_criteria_refs(violations, row.get("criteria"), f"{path}.criteria", known_refs)
    for required in SC_REQUIRED_MATRIX_IDS:
        if required not in matrix_ids:
            violations.append(_violation(
                "SC_V017_PASSPORT_MATRIX_INCOMPLETE",
                "passport_matrix",
                f'required matrix row "{required}" is missing',
            ))

    counters = inventory.get("counters")
    recomputed = compute_counters(scenes, corpus, matrix, catalog, len(registry.get("sites", [])))
    if counters != recomputed:
        violations.append(_violation(
            "SC_V019_COUNTERS_MISMATCH", "counters", "counters disagree with arrays"
        ))

    if inventory.get("inventory_version") != recompute_inventory_version(inventory):
        violations.append(_violation(
            "SC_V026_INVENTORY_VERSION_MISMATCH",
            "inventory_version",
            f'expected {recompute_inventory_version(inventory)}',
        ))

    return violations


def apply_mutation(inventory: Any, mutation: dict) -> dict:
    """Минимальный движок патчей общего корпуса мутаций (set/remove/append)."""
    root = json.loads(json.dumps(inventory, ensure_ascii=False))
    path = mutation["path"]
    op = mutation["op"]
    if op == "append":
        target = root
        for key in path:
            target = target[key]
        target.append(mutation.get("value"))
        return root
    node = root
    for key in path[:-1]:
        node = node[key]
    last = path[-1]
    if op == "set":
        node[last] = mutation.get("value")
    elif op == "remove":
        if isinstance(node, list):
            node.pop(last)
        else:
            node.pop(last, None)
    else:
        raise ValueError(f"unknown mutation op {op}")
    return root
