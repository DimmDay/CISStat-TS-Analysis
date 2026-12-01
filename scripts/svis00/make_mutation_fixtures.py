#!/usr/bin/env python3
"""SVIS-00 — детерминированная генерация корпуса мутаций фикстур.

Каждая фикстура — минимальный патч подлинного twin (одна или несколько
мутаций) с ожидаемыми точными кодами нарушений. Корпус общий для Jest
(packages/ui/lib/scientificScenes.test.ts) и Python
(tests/unit/test_svis00_scenes.py): оба рантайма обязаны отвергать каждую
мутацию ровно одним и тем же набором кодов SC_V001…SC_V026.

Запуск: python3 scripts/svis00/make_mutation_fixtures.py
(после node --experimental-strip-types scripts/svis00/export_inventory.ts)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from apps.api.scientific_scenes import (  # noqa: E402
    SC_VIOLATION_CODES,
    compute_counters,
    recompute_inventory_version,
)

# Короткие алиасы полных кодов нарушений.
SC_V001 = "SC_V001_SCHEMA_VERSION_UNKNOWN"
SC_V002 = "SC_V002_SCENE_ID_DUPLICATE"
SC_V003 = "SC_V003_SCENE_ID_MALFORMED"
SC_V004 = "SC_V004_VIEW_REF_UNKNOWN"
SC_V005 = "SC_V005_REGISTRY_VIEW_UNCOVERED"
SC_V006 = "SC_V006_STATUS_UNKNOWN"
SC_V007 = "SC_V007_STATUS_REASON_MISSING"
SC_V008 = "SC_V008_CRITERIA_EMPTY"
SC_V009 = "SC_V009_CRITERIA_REF_UNKNOWN"
SC_V010 = "SC_V010_MIXED_SECTIONS_INVALID"
SC_V011 = "SC_V011_SECTION_KIND_UNKNOWN"
SC_V012 = "SC_V012_SECTION_ID_DUPLICATE"
SC_V013 = "SC_V013_CORPUS_RECORD_INVALID"
SC_V014 = "SC_V014_CORPUS_SOURCE_UNKNOWN"
SC_V015 = "SC_V015_SCENARIO_COVERED_BY_UNKNOWN"
SC_V016 = "SC_V016_SCENARIO_CATALOG_INVALID"
SC_V017 = "SC_V017_PASSPORT_MATRIX_INCOMPLETE"
SC_V018 = "SC_V018_PASSPORT_ROW_INVALID"
SC_V019 = "SC_V019_COUNTERS_MISMATCH"
SC_V020 = "SC_V020_FIELD_TYPE_INVALID"
SC_V021 = "SC_V021_FIELD_UNKNOWN"
SC_V022 = "SC_V022_ADAPTER_REF_UNKNOWN"
SC_V023 = "SC_V023_COMPONENT_REF_INVALID"
SC_V024 = "SC_V024_STATE_AXIS_INVALID"
SC_V025 = "SC_V025_DEMO_EXPORT_FORBIDDEN"
SC_V026 = "SC_V026_INVENTORY_VERSION_MISMATCH"
assert sorted(SC_VIOLATION_CODES) == sorted(
    [SC_V001, SC_V002, SC_V003, SC_V004, SC_V005, SC_V006, SC_V007, SC_V008,
     SC_V009, SC_V010, SC_V011, SC_V012, SC_V013, SC_V014, SC_V015, SC_V016,
     SC_V017, SC_V018, SC_V019, SC_V020, SC_V021, SC_V022, SC_V023, SC_V024,
     SC_V025, SC_V026]
)

TWIN = ROOT / "config/scientific_scenes.json"
OUT = ROOT / "tests/fixtures/scientific_scenes"


def clone(value):
    return json.loads(json.dumps(value, ensure_ascii=False))


def set_op(path, value):
    return {"op": "set", "path": path, "value": value}


def remove_op(path):
    return {"op": "remove", "path": path}


def append_op(path, value):
    return {"op": "append", "path": path, "value": value}


def main() -> None:
    twin = json.loads(TWIN.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    fixtures = []

    def add(name, description, mutations, expected_codes, sync_version=True):
        """Мутации добросовестного упаковщика: версия ядра пересчитывается
        после патчей, чтобы корпус изолировал конкретные коды нарушений
        (исключение — фикс­т семь самой версии)."""
        if sync_version:
            probe = clone(twin)
            for mutation in mutations:
                probe = apply_probe(probe, mutation)
            # Добросовестный упаковщик: счётчики пересчитываются по массивам,
            # версия ядра — по канонической сериализации.
            probe["counters"] = compute_counters(
                probe["scenes"],
                probe["corpus"],
                probe["passport_matrix"],
                probe["scenario_catalog"],
                len(json.loads((ROOT / "config/visual_registry.json").read_text(encoding="utf-8"))["sites"]),
            )
            probe["inventory_version"] = recompute_inventory_version(probe)
            mutations = mutations + [
                set_op(["counters"], probe["counters"]),
                set_op(["inventory_version"], probe["inventory_version"]),
            ]
        fixture = {
            "description": description,
            "expected_codes": expected_codes,
            "mutations": mutations,
        }
        (OUT / name).write_text(json.dumps(fixture, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        fixtures.append(name)

    def apply_probe(document, mutation):
        path = mutation["path"]
        if mutation["op"] == "append":
            target = document
            for key in path:
                target = target[key]
            target.append(mutation.get("value"))
            return document
        node = document
        for key in path[:-1]:
            node = node[key]
        last = path[-1]
        if mutation["op"] == "set":
            node[last] = mutation.get("value")
        else:  # remove
            if isinstance(node, list):
                node.pop(last)
            else:
                node.pop(last, None)
        return document

    add(
        "invalid_schema_version.json",
        "чужая schema_version отвергается",
        [set_op(["schema_version"], "pgv.other/9")],
        [SC_V001],
    )
    add(
        "invalid_scene_id_duplicate.json",
        "дубль scene_id + рассинхрон с view_id",
        [set_op(["scenes", 1, "scene_id"], "navigator.upload.chart.series")],
        [SC_V002, SC_V003],
    )
    add(
        "invalid_view_ref_unknown.json",
        "сцена ссылается на несуществующий view_id; сайт реестра теряет покрытие",
        [set_op(["scenes", 0, "view_id"], "upload.chart.nonexistent")],
        [SC_V003, SC_V004, SC_V005],
    )
    add(
        "invalid_scene_missing_coverage.json",
        "удалённая view-сцена вскрывает незакрытый сайт реестра",
        [remove_op(["scenes", 10])],
        [SC_V005],
    )
    add(
        "invalid_status_unknown.json",
        "неизвестный статус приёмки на demo-сцене",
        [set_op(["scenes", 2, "acceptance", "print"], "unknown_status")],
        [SC_V006, SC_V025],
    )
    add(
        "invalid_status_reason_missing.json",
        "not_applicable без честной причины",
        [set_op(["scenes", 0, "acceptance", "reasons"], {})],
        [SC_V007],
    )
    add(
        "invalid_criteria_empty.json",
        "сцена без критериев приёмки",
        [set_op(["scenes", 0, "criteria"], [])],
        [SC_V008],
    )
    add(
        "invalid_criteria_ref_unknown.json",
        "критерий ссылается на неизвестный сценарий",
        [set_op(["scenes", 0, "criteria"], ["sc99"])],
        [SC_V009],
    )
    add(
        "invalid_mixed_sections_missing.json",
        "mixed-сайт без перечисленных секций",
        [set_op(["scenes", 4, "sections"], [])],
        [SC_V010],
    )
    add(
        "invalid_section_kind_unknown.json",
        "неизвестный kind печатной секции",
        [set_op(["scenes", 4, "sections", 0, "kind"], "unknown_kind")],
        [SC_V011],
    )
    add(
        "invalid_section_id_duplicate.json",
        "дубль section_id внутри mixed-сцены",
        [set_op(["scenes", 4, "sections", 1, "section_id"], "header")],
        [SC_V012],
    )
    add(
        "invalid_corpus_id_duplicate.json",
        "дубль corpus_id ломает ссылки сценариев",
        [set_op(["corpus", 0, "corpus_id"], "corpus_missing_gaps")],
        [SC_V013, SC_V015],
    )
    add(
        "invalid_corpus_source_kind.json",
        "неизвестный kind источника датасета",
        [set_op(["corpus", 0, "source", "kind"], "unknown_source")],
        [SC_V014],
    )
    add(
        "invalid_sc01_covered_by_empty.json",
        "сценарий §8 без покрытия",
        [set_op(["scenario_catalog", 0, "covered_by"], [])],
        [SC_V016],
    )
    add(
        "invalid_sc01_covered_by_unknown.json",
        "покрытие ссылается на неизвестный corpus",
        [set_op(["scenario_catalog", 0, "covered_by", 0, "id"], "no_such_id")],
        [SC_V015],
    )
    add(
        "invalid_matrix_row_missing.json",
        "обязательная строка паспортной матрицы удалена",
        [remove_op(["passport_matrix", 0])],
        [SC_V015, SC_V017],
    )
    add(
        "invalid_matrix_mode_mismatch.json",
        "режим compare с привязкой к стадии",
        [set_op(["passport_matrix", 0, "mode"], "compare")],
        [SC_V018],
    )
    add(
        "invalid_counters_mismatch.json",
        "счётчик-знаменатель расходится с массивами",
        [set_op(["counters", "view_scenes"], 999)],
        [SC_V019],
        sync_version=False,
    )
    add(
        "invalid_field_type_invalid.json",
        "tests не строковый массив",
        [set_op(["scenes", 0, "tests"], 123)],
        [SC_V020],
    )
    add(
        "invalid_field_unknown.json",
        "неизвестное поле сцены (strict fields)",
        [set_op(["scenes", 0, "new_field"], 1)],
        [SC_V021],
    )
    add(
        "invalid_adapter_ref_unknown.json",
        "response_source не совпадает с source_adapter реестра",
        [set_op(["scenes", 0, "response_source"], "pgv-03/unknown_adapter")],
        [SC_V022],
    )
    add(
        "invalid_component_ref_invalid.json",
        "component не форма <repo-path>.tsx#<anchor>",
        [set_op(["scenes", 0, "component"], "not-a-path")],
        [SC_V023],
    )
    add(
        "invalid_state_axis_invalid.json",
        "ось состояний без значений и default",
        [set_op(["scenes", 0, "states"], [{"axis_id": "display", "values": [], "default": []}])],
        [SC_V024],
    )
    add(
        "invalid_demo_export_forbidden.json",
        "demo-сцена с pending FREEZE (экспорт демо запрещён)",
        [set_op(["scenes", 0, "acceptance", "freeze"], "pending")],
        [SC_V025],
    )
    add(
        "invalid_inventory_version_mismatch.json",
        "версия инвентаря не совпадает с каноническим FNV-1a/64",
        [set_op(["inventory_version"], "sv00-deadbeefdeadbeef")],
        [SC_V026],
        sync_version=False,
    )

    # DoD-сценарий «неизвестная сцена остаётся в знаменателе»: append сцены
    # с несуществующим view_id; счётчики синхронизированы, чтобы код был
    # ровно про неизвестную ссылку.
    unknown_scene = clone(twin["scenes"][0])
    unknown_scene.update(
        {
            "scene_id": "upload.chart.nonexistent",
            "view_id": "upload.chart.nonexistent",
            "component": "packages/ui/components/TimeSeriesLineChart.tsx#chart",
            "response_source": "pgv-03/upload_series",
            "criteria": ["sc13"],
        }
    )
    counters = clone(twin["counters"])
    counters["view_scenes"] += 1
    counters["acceptance"]["source"]["pending"] += 1
    add(
        "invalid_unknown_scene_append.json",
        "DoD: неизвестная сцена отвергается, знаменатель не расширяется молча",
        [
            append_op(["scenes"], unknown_scene),
            set_op(["counters"], counters),
        ],
        [SC_V004],
    )
    (OUT / "expected.json").write_text(
        json.dumps(
            {
                "schema": "pgv.scientific_scene_inventory/1",
                "pgv_task": "SVIS-00",
                "mutations": sorted(fixtures),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"written {len(fixtures)} mutation fixtures + expected.json -> {OUT}")


if __name__ == "__main__":
    main()
