#!/usr/bin/env python3
# scripts/svis02/make_fixtures.py
"""SVIS-02 -- генератор паритет-корпуса фикстур
tests/fixtures/scientific_dataset_meta (manifest expected.json).

Корпус -- минимальные презентации pgv.scientific_presentation/1 с блоком
`dataset`, построенным доверенным слоем apps/api/scientific_dataset_meta
для четырёх сценариев DoD: file / db / demo / legacy (без происхождения).
Блоки валидируются Python-зеркалом SVIS-01 ДО записи (честная генерация);
Jest-корпус packages/ui/lib/scientificDatasetMeta.test.ts валидирует те
же файлы TS-каноном -- один корпус, оба рантайма.

Мутации (invalid_*) фиксируют правила SVIS-02 на уровне контракта:
DSN в описании (SP_V023), выдуманный source_type (SP_V024), отсутствие
блока датасета (SP_V025), противоречивая декларация синтетики (SP_V034).

Запуск: python scripts/svis02/make_fixtures.py
Выход детерминирован (снимки блоков и ручные мутации; updated_at записи
column_metadata в фикстуры не входит -- блок датасета от неё не зависит).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

import pandas as pd  # noqa: E402

from apps.api.scientific_dataset_meta import build_dataset_block  # noqa: E402
from apps.api.scientific_presentation import validate_scientific_presentation  # noqa: E402
from apps.api.session_store import AnalysisSession, DatasetInfo  # noqa: E402

FIXTURES = REPO / "tests" / "fixtures" / "scientific_dataset_meta"

PLATFORM_NOTICE_TEXT = (
    "Исследование проводится на платформе CISStat DataTime Lab. Лаборатория "
    "предоставляет инструментарий - единое аналитическое пространство для "
    "исследования временных рядов. Результат зависит от последовательности "
    "используемых аналитиком методов и алгоритмов исследования"
)


def _session(**overrides) -> AnalysisSession:
    df = pd.DataFrame(
        {
            "date": pd.date_range("2024-01-01", periods=6, freq="D"),
            "sales": [10.0, 12.0, 11.0, 13.0, 15.0, 14.0],
        }
    )
    base = dict(
        dataset_id="ds-1",
        name="sales_report.csv",
        rows=6,
        columns=2,
        size_label="1.0 KB",
        dataset_fingerprint="f" * 64,
    )
    base.update(overrides)
    session = AnalysisSession(session_id="svis02-fixtures")
    session.set_dataset(DatasetInfo(**base), df)
    session.run_id = "RUN-SVIS02"
    return session


def _minimal_presentation(dataset_block: dict) -> dict:
    """Минимальная валидная презентация kind=table с подставленным блоком
    датасета (форма повторяет valid_table_basic.json SVIS-01)."""
    return {
        "schema_version": "pgv.scientific_presentation/1",
        "kind": "table",
        "platform_notice": {
            "version": "platform_notice/1",
            "text": PLATFORM_NOTICE_TEXT,
        },
        "identity": {
            "view_id": "upload.overview.tech_table",
            "scope": "research",
            "producer_schema_version": "pgv.visual_result/1",
            "result_ref": "vr-" + "0" * 32,
            "context_id": "ctx-svis02",
            "data_revision": "3",
        },
        "dataset": dataset_block,
        "research_object": {
            "goal": "Оценить динамику показателя",
            "feature_column": "sales",
            "entities": [],
            "entities_reason": "односерийный ряд",
            "structure": "univariate",
        },
        "time": {
            "observed_start": "2024-01-01",
            "observed_end": "2024-01-06",
            "selected_range_reason": "полный диапазон",
            "timezone": "UTC",
            "granularity": "day",
        },
        "preparation": {
            "counts": {
                "input_rows": 6,
                "valid_pairs": 6,
                "selected_rows": 6,
                "displayed_points": 6,
            },
            "duplicates_policy": "kept",
            "gaps_policy": "kept_breaks",
            "sampling": {"applicable": False, "mode": "full"},
        },
        "table": {
            "columns": [
                {
                    "id": "date",
                    "label": "Дата",
                    "type": "date",
                    "units": {"value": None, "reason": "not_applicable"},
                },
                {
                    "id": "sales",
                    "label": "Продажи",
                    "type": "number",
                    "units": {"value": None, "reason": "unknown"},
                },
            ],
        },
        "method": {
            "name": "dataset_preview",
            "method_version": "1",
            "origin": "producer_freeze",
        },
        "timestamps": {
            "computed_at": "2026-12-01T09:00:00Z",
            "prepared_at_reason": "producer_not_reported",
            "frozen_at_reason": "producer_not_reported",
            "print_requested_at_reason": "producer_not_reported",
            "timezone": "UTC",
        },
        "selection": {"allowlist": [], "values": {}},
        "warnings": [],
    }


def main() -> None:
    scenarios = {
        "valid_file.json": _session(
            source_kind="file", source_description="Загруженный аналитиком файл данных"
        ),
        "valid_db.json": _session(
            source_kind="db",
            name="robocorp: analytics",
            dataset_fingerprint="",
            source_description="Выборка из базы данных через штатный коннектор платформы",
        ),
        "valid_demo.json": _session(
            source_kind="demo",
            name="demo_sales.csv (демо-датасет)",
            source_description="Встроенный демонстрационный датасет платформы",
        ),
        "valid_legacy.json": _session(),
    }
    manifest = {"valid": [], "invalid": {}}
    FIXTURES.mkdir(parents=True, exist_ok=True)
    for name, session in scenarios.items():
        presentation = _minimal_presentation(build_dataset_block(session))
        ok, violations = validate_scientific_presentation(presentation)
        if not ok:
            raise SystemExit(f"{name} невалиден на этапе генерации: {violations}")
        (FIXTURES / name).write_text(
            json.dumps(presentation, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        manifest["valid"].append(name)

    base = json.loads((FIXTURES / "valid_file.json").read_text(encoding="utf-8"))

    def write_invalid(name: str, mutate, codes: list[str]) -> None:
        broken = json.loads(json.dumps(base, ensure_ascii=False))
        mutate(broken)
        ok, _ = validate_scientific_presentation(broken)
        if ok:
            raise SystemExit(f"{name} не отвергается -- мутация не ловится")
        (FIXTURES / name).write_text(
            json.dumps(broken, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        manifest["invalid"][name] = codes

    # DSN в описании источника (правило «в export нет DSN»).
    write_invalid(
        "invalid_source_description_dsn.json",
        lambda p: p["dataset"].update(
            source_description="postgresql://user:pw@db.example.com/analytics"
        ),
        ["SP_V023_SOURCE_DESCRIPTION_UNSAFE"],
    )
    # Выдуманный source_type вне закрытого набора.
    write_invalid(
        "invalid_source_type_unknown.json",
        lambda p: p["dataset"].update(source_type="api", source_type_reason=None),
        ["SP_V024_ENUM_UNKNOWN"],
    )
    # Блок датасета отсутствует (метаданные не опциональны).
    write_invalid(
        "invalid_dataset_missing.json",
        lambda p: p.pop("dataset"),
        ["SP_V025_FIELD_TYPE_INVALID"],
    )
    # Противоречивая декларация синтетики (value XOR reason).
    write_invalid(
        "invalid_synthetic_xor.json",
        lambda p: p["dataset"].update(synthetic=False, synthetic_reason="not_declared"),
        ["SP_V034_VALUE_REASON_XOR"],
    )

    (FIXTURES / "expected.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"status": "ok", "manifest": manifest}, ensure_ascii=False))


if __name__ == "__main__":
    main()
