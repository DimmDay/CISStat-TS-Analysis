# apps/api/scientific_presentation.py
"""SVIS-01 — контракт научного представления pgv.scientific_presentation/1.

Python-зеркало канонического TypeScript-модуля
packages/ui/print/scientificPresentation.ts (§5.1 upgrade_science_visual.md):
обязательность полей по kind, XOR unknown-reason, закрытый набор причин
единиц, canonical IDs серий, лестница counts/знаменатели, дословный
колонтитул платформы platform_notice/1 (§5.4) и честное чтение legacy v1
без фабрикации значений.

Паритет TS/PY/JSON-twin держится общим корпусом фикстур
tests/fixtures/scientific_presentation (manifest expected.json), который
одновременно прогоняется через этот модуль (tests/unit/test_svis01_contract.py)
и через Jest (packages/ui/print/scientificPresentation.test.ts).

Контрактная задача: runtime-payload'ы v1 не меняются, новые HTTP-маршруты
не вводятся, DDL не требуется. Модуль чистый stdlib без side effects.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

SP_SCHEMA_VERSION = "pgv.scientific_presentation/1"
SP_CONTRACT_VERSION = "1"
SP_GENERATED_FROM = "packages/ui/print/scientificPresentation.ts"
SP_PGV_TASK = "SVIS-01"

# §5.4 upgrade_science_visual.md — точный текст, заданный тимлидом.
# Не сокращать и не перефразировать: 267 символов, один ASCII-дефис,
# без точки в конце.
PLATFORM_NOTICE_VERSION = "platform_notice/1"
PLATFORM_NOTICE_TEXT = (
    "Исследование проводится на платформе CISStat DataTime Lab. Лаборатория "
    "предоставляет инструментарий - единое аналитическое пространство для "
    "исследования временных рядов. Результат зависит от последовательности "
    "используемых аналитиком методов и алгоритмов исследования"
)

SP_KINDS = ["chart", "table", "heatmap", "cards"]
SP_SCOPES = ["demo", "research", "passport", "comparison"]
SP_UNIT_REASON_TOKENS = [
    "dimensionless",
    "unknown",
    "not_applicable",
    "legacy_unknown",
    "producer_not_reported",
]
SP_DIGEST_SUBJECTS = ["dataset_bytes", "dataset_extract", "result_slice"]
SP_FREQUENCY_ORIGINS = ["declared", "inferred", "inferred_and_confirmed"]
SP_FREQUENCY_STATUSES = ["confirmed", "inferred", "unknown"]
SP_SAMPLING_MODES = ["full", "downsampled", "windowed", "aggregated", "truncated"]
SP_SORTING_ORDERS = ["asc", "desc"]
SP_DUPLICATES_POLICIES = ["kept", "deduplicated", "aggregated", "unknown"]
SP_GAPS_POLICIES = ["kept_breaks", "connected", "unknown"]
SP_ORIENTATIONS = ["x", "y"]
SP_AXIS_SCALES = ["linear", "time", "log", "category", "point"]
SP_INTERPOLATIONS = ["none", "linear", "monotone"]
SP_MISSING_POLICIES = ["connect", "break", "unknown"]
SP_SERIES_ROLES = [
    "actual",
    "forecast",
    "interval_lower",
    "interval_upper",
    "anomaly",
    "component",
    "auxiliary",
]
SP_COLUMN_TYPES = ["date", "datetime", "number", "string", "boolean", "unknown"]
SP_VALUE_KINDS = ["number", "string", "boolean", "unknown"]
SP_HEATMAP_PALETTES = ["sequential", "diverging", "categorical"]
SP_NULL_POLICIES = ["distinct", "absent"]
SP_METHOD_ORIGINS = ["producer_freeze", "producer_first_export"]

SP_VIOLATION_CODES = [
    "SP_V001_SCHEMA_VERSION_UNKNOWN",
    "SP_V002_KIND_UNKNOWN",
    "SP_V003_KIND_SECTION_MISSING",
    "SP_V004_SECTION_CONFLICT",
    "SP_V005_UNITS_XOR",
    "SP_V006_UNITS_REASON_UNKNOWN",
    "SP_V007_NOTICE_MISMATCH",
    "SP_V008_SERIES_EMPTY",
    "SP_V009_ID_DUPLICATE",
    "SP_V010_LEGEND_UNKNOWN_SERIES",
    "SP_V011_LEGEND_EMPTY_WITHOUT_REASON",
    "SP_V012_AXES_EMPTY",
    "SP_V013_AXIS_UNITS_MISSING",
    "SP_V014_COUNTS_LADDER",
    "SP_V015_EXCLUSION_INVALID",
    "SP_V016_TIMESTAMP_FORMAT",
    "SP_V017_TIMESTAMP_XOR",
    "SP_V018_RANGE_INCOMPLETE",
    "SP_V019_DOMAIN_INVERTED",
    "SP_V020_TABLE_COLUMNS_EMPTY",
    "SP_V021_PRECISION_INVALID",
    "SP_V022_IDENTITY_REF_MISSING",
    "SP_V023_SOURCE_DESCRIPTION_UNSAFE",
    "SP_V024_ENUM_UNKNOWN",
    "SP_V025_FIELD_TYPE_INVALID",
    "SP_V026_SELECTION_NOT_ALLOWLISTED",
    "SP_V027_FIELD_UNKNOWN",
    "SP_V028_ID_MALFORMED",
    "SP_V029_LABEL_EMPTY",
    "SP_V030_COUNT_NEGATIVE",
    "SP_V031_INTERPOLATION_NOTE_REQUIRED",
    "SP_V032_REFERENCE_UNKNOWN",
    "SP_V033_STRUCTURE_CONTRADICTION",
    "SP_V034_VALUE_REASON_XOR",
]

REPO_ROOT = Path(__file__).resolve().parents[2]
TWIN_PATH = REPO_ROOT / "config" / "scientific_presentation.json"

ID_PATTERN = re.compile(r"^[a-z][a-z0-9_-]*$")
VIEW_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$")
TIMESTAMP_PATTERN = re.compile(
    r"^\d{4}-\d{2}-\d{2}([Tt ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?([Zz]|[+-]\d{2}:?\d{2})?)?$"
)
UNSAFE_PATTERNS = [
    re.compile(r"(?:postgres(?:ql)?|mysql|sqlite|mongodb|redis|amqp|https?|ftp)://", re.I),
    re.compile(r"^[a-z]:\\", re.I),
    re.compile(r"(?:^|\s)/(?:home|opt|var|etc|tmp)/"),
    re.compile(r"(?:password|passwd|secret|dsn|token)\s*=", re.I),
]

TOP_FIELDS = [
    "schema_version",
    "kind",
    "platform_notice",
    "identity",
    "dataset",
    "research_object",
    "time",
    "preparation",
    "series",
    "axes",
    "legend",
    "table",
    "heatmap",
    "cards",
    "method",
    "timestamps",
    "selection",
    "warnings",
]

IDENTITY_FIELDS = [
    "view_id",
    "scope",
    "producer_schema_version",
    "producer_schema_version_reason",
    "result_ref",
    "result_ref_reason",
    "context_id",
    "data_revision",
    "data_revision_reason",
    "research_run_id",
    "demo_dataset_id",
    "comparison_id",
    "data_digest",
]
DATA_DIGEST_FIELDS = ["value", "algorithm", "subject", "reason"]
DATASET_FIELDS = [
    "name",
    "name_reason",
    "source_type",
    "source_type_reason",
    "source_description",
    "synthetic",
    "synthetic_reason",
]
RESEARCH_OBJECT_FIELDS = [
    "goal",
    "goal_reason",
    "feature_column",
    "feature_column_reason",
    "feature_display_name",
    "date_column",
    "entity_column",
    "entities",
    "entities_reason",
    "structure",
]
TIME_FIELDS = [
    "observed_start",
    "observed_end",
    "observed_range_reason",
    "selected_start",
    "selected_end",
    "selected_range_reason",
    "frequency",
    "timezone",
    "timezone_reason",
    "granularity",
    "granularity_reason",
]
FREQUENCY_FIELDS = ["value", "origin", "status", "reason"]
PREPARATION_FIELDS = [
    "counts",
    "exclusions",
    "sorting",
    "duplicates_policy",
    "duplicates_policy_reason",
    "gaps_policy",
    "gaps_policy_reason",
    "sampling",
]
COUNTS_FIELDS = [
    "input_rows",
    "input_rows_reason",
    "valid_pairs",
    "valid_pairs_reason",
    "selected_rows",
    "selected_rows_reason",
    "displayed_points",
    "displayed_points_reason",
]
EXCLUSION_FIELDS = ["count", "reason"]
SORTING_FIELDS = ["column", "order", "was_resorted", "reason"]
SAMPLING_FIELDS = ["applicable", "mode", "point_cap", "reason"]
SERIES_FIELDS = ["id", "label", "role", "units", "color", "dash", "marker", "visible"]
AXIS_FIELDS = [
    "id",
    "label",
    "orientation",
    "units",
    "scale",
    "scale_reason",
    "domain",
    "domain_reason",
    "interpolation",
    "interpolation_note",
    "missing_policy",
]
LEGEND_FIELDS = ["ordering", "reason", "style_note"]
TABLE_FIELDS = ["columns", "row_identity_note", "denominators"]
COLUMN_FIELDS = [
    "id",
    "label",
    "type",
    "units",
    "precision",
    "precision_reason",
    "na_reason",
    "is_row_identity",
]
DENOMINATOR_FIELDS = ["id", "numerator_column_id", "denominator_column_id", "definition"]
HEATMAP_FIELDS = [
    "domain",
    "domain_reason",
    "center",
    "center_reason",
    "palette",
    "palette_reason",
    "null_policy",
    "null_policy_reason",
    "units",
    "row_dimension",
    "column_dimension",
]
DIMENSION_FIELDS = ["id", "label"]
CARD_FIELDS = [
    "id",
    "label",
    "value_kind",
    "units",
    "precision",
    "precision_reason",
    "source_field",
]
METHOD_FIELDS = [
    "name",
    "name_reason",
    "method_version",
    "method_version_reason",
    "origin",
    "origin_reason",
    "parameters",
    "interval",
    "protocol",
    "applicability",
    "limitations",
]
INTERVAL_FIELDS = ["level", "level_reason", "type", "method", "reason"]
TIMESTAMPS_FIELDS = [
    "computed_at",
    "computed_at_reason",
    "prepared_at",
    "prepared_at_reason",
    "frozen_at",
    "frozen_at_reason",
    "print_requested_at",
    "print_requested_at_reason",
    "timezone",
    "timezone_reason",
]
SELECTION_FIELDS = ["allowlist", "values"]
NOTICE_FIELDS = ["version", "text"]

KIND_SECTIONS = {
    "chart": ["series", "axes", "legend"],
    "table": ["table"],
    "heatmap": ["heatmap"],
    "cards": ["cards"],
}

SCOPE_REQUIRED_REFS = {
    "demo": ["demo_dataset_id"],
    "research": ["context_id", "data_revision"],
    "passport": ["context_id", "data_revision"],
    "comparison": ["research_run_id", "comparison_id"],
}


def _missing(value: Any) -> bool:
    return value is None or (isinstance(value, str) and value == "")


def _present(value: Any) -> bool:
    return not _missing(value)


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _load_twin() -> dict:
    """JSON-twin обязателен: контракт без канонического источника не работает."""
    if not TWIN_PATH.is_file():
        raise RuntimeError(
            "config/scientific_presentation.json отсутствует — сгенерируйте его "
            "scripts/svis01/export_contract.ts (SVIS-01)"
        )
    return json.loads(TWIN_PATH.read_text(encoding="utf-8"))


class _Validator:
    def __init__(self) -> None:
        self.violations: list[dict] = []

    def add(self, code: str, path: str, message: str) -> None:
        self.violations.append({"code": code, "path": path, "message": message})

    def xor(self, value: Any, reason: Any, path: str, code: str = "SP_V034_VALUE_REASON_XOR") -> None:
        if _present(value) == _present(reason):
            self.add(code, path, "ровно одно из значение/причина должно быть задано")

    def enum(self, value: Any, allowed: list, path: str) -> bool:
        if not _present(value):
            return False
        if not isinstance(value, str) or value not in allowed:
            self.add("SP_V024_ENUM_UNKNOWN", path, "значение вне закрытого набора")
            return False
        return True

    def string_field(self, value: Any, path: str, required: bool = False, non_empty: bool = False) -> None:
        if value is None:
            if required:
                self.add("SP_V025_FIELD_TYPE_INVALID", path, "обязательное поле отсутствует")
            return
        if not isinstance(value, str):
            self.add("SP_V025_FIELD_TYPE_INVALID", path, "ожидается строка")
        elif non_empty and value == "":
            self.add("SP_V029_LABEL_EMPTY", path, "подпись не может быть пустой")

    def known_fields(self, obj: dict, known: list, path: str) -> None:
        for key in obj:
            if key not in known:
                self.add("SP_V027_FIELD_UNKNOWN", f"{path}.{key}", "неизвестное поле контракта")

    def units(self, entry: Any, path: str, required: bool, missing_code: str | None = None) -> None:
        if entry is None:
            if required:
                self.add(missing_code or "SP_V025_FIELD_TYPE_INVALID", path, "декларация единиц отсутствует")
            return
        if not isinstance(entry, dict):
            self.add("SP_V025_FIELD_TYPE_INVALID", path, "единицы должны быть объектом")
            return
        self.known_fields(entry, ["value", "reason"], path)
        if _present(entry.get("value")) == _present(entry.get("reason")):
            self.add("SP_V005_UNITS_XOR", path, "ровно одно из значение/причина единиц")
            return
        if _present(entry.get("value")):
            value = entry["value"]
            if not isinstance(value, str) or value == "":
                self.add("SP_V025_FIELD_TYPE_INVALID", f"{path}.value", "единица — непустая строка")
            return
        reason = entry.get("reason")
        if not isinstance(reason, str) or reason not in SP_UNIT_REASON_TOKENS:
            self.add("SP_V006_UNITS_REASON_UNKNOWN", f"{path}.reason", "причина вне закрытого набора")


def validate_scientific_presentation(data: Any) -> tuple[bool, list[dict]]:
    """Проверяет контракт; возвращает (ok, violations). Нарушения копятся."""
    v = _Validator()
    if not isinstance(data, dict):
        v.add("SP_V025_FIELD_TYPE_INVALID", "", "контракт должен быть JSON-объектом")
        return False, v.violations

    v.known_fields(data, TOP_FIELDS, "")

    if data.get("schema_version") != SP_SCHEMA_VERSION:
        v.add("SP_V001_SCHEMA_VERSION_UNKNOWN", "schema_version", "ожидается pgv.scientific_presentation/1")

    kind = data.get("kind")
    kind_valid = isinstance(kind, str) and kind in SP_KINDS
    if not kind_valid:
        v.add("SP_V002_KIND_UNKNOWN", "kind", "kind вне закрытого набора")

    _validate_notice(data.get("platform_notice"), v)
    _validate_identity(data.get("identity"), v)
    _validate_dataset(data.get("dataset"), v)
    _validate_research_object(data.get("research_object"), v)
    _validate_time(data.get("time"), v)
    _validate_preparation(data.get("preparation"), v)

    series_state = _validate_series(data.get("series"), kind if kind_valid else None, v)
    _validate_axes(data.get("axes"), kind if kind_valid else None, v)
    _validate_legend(data.get("legend"), kind if kind_valid else None, series_state, v)
    _validate_table(data.get("table"), kind if kind_valid else None, v)
    _validate_heatmap(data.get("heatmap"), kind if kind_valid else None, v)
    _validate_cards(data.get("cards"), kind if kind_valid else None, v)
    if kind_valid:
        _validate_section_conflicts(data, kind, v)

    _validate_method(data.get("method"), v)
    _validate_timestamps(data.get("timestamps"), v)
    _validate_selection(data.get("selection"), v)
    _validate_warnings(data.get("warnings"), v)

    return (len(v.violations) == 0), v.violations


def _validate_notice(block: Any, v: _Validator) -> None:
    if not isinstance(block, dict):
        v.add("SP_V007_NOTICE_MISMATCH", "platform_notice", "блок колонтитула отсутствует")
        return
    v.known_fields(block, NOTICE_FIELDS, "platform_notice")
    if block.get("version") != PLATFORM_NOTICE_VERSION or block.get("text") != PLATFORM_NOTICE_TEXT:
        v.add("SP_V007_NOTICE_MISMATCH", "platform_notice", "текст/версия колонтитула не совпадают с каноном §5.4")


def _group(value: Any, fields: list, path: str, v: _Validator) -> dict | None:
    if not isinstance(value, dict):
        v.add("SP_V025_FIELD_TYPE_INVALID", path, "ожидается объект")
        return None
    v.known_fields(value, fields, path)
    return value


def _validate_dataset(group: Any, v: _Validator) -> None:
    g = _group(group, DATASET_FIELDS, "dataset", v)
    if g is None:
        return
    v.xor(g.get("name"), g.get("name_reason"), "dataset.name")
    v.enum(g.get("source_type"), ["file", "db", "demo"], "dataset.source_type")
    v.xor(g.get("source_type"), g.get("source_type_reason"), "dataset.source_type")
    v.string_field(g.get("source_description"), "dataset.source_description")
    description = g.get("source_description")
    if _present(description) and isinstance(description, str):
        if any(pattern.search(description) for pattern in UNSAFE_PATTERNS):
            v.add("SP_V023_SOURCE_DESCRIPTION_UNSAFE", "dataset.source_description", "небезопасное описание источника")
    synthetic = g.get("synthetic")
    if _present(synthetic) and not isinstance(synthetic, bool):
        v.add("SP_V025_FIELD_TYPE_INVALID", "dataset.synthetic", "ожидается boolean")
    v.xor(synthetic, g.get("synthetic_reason"), "dataset.synthetic")


def _validate_research_object(group: Any, v: _Validator) -> None:
    g = _group(group, RESEARCH_OBJECT_FIELDS, "research_object", v)
    if g is None:
        return
    v.xor(g.get("goal"), g.get("goal_reason"), "research_object.goal")
    v.xor(g.get("feature_column"), g.get("feature_column_reason"), "research_object.feature_column")
    v.string_field(g.get("feature_display_name"), "research_object.feature_display_name")
    v.string_field(g.get("date_column"), "research_object.date_column")
    v.string_field(g.get("entity_column"), "research_object.entity_column")
    entities = g.get("entities")
    if entities is not None:
        if not isinstance(entities, list) or any(not isinstance(e, str) for e in entities):
            v.add("SP_V025_FIELD_TYPE_INVALID", "research_object.entities", "ожидается массив строк")
    if g.get("structure") == "panel":
        if not _present(g.get("entity_column")) or not isinstance(entities, list) or len(entities) == 0:
            v.add("SP_V033_STRUCTURE_CONTRADICTION", "research_object.structure", "panel требует entity_column и выбранные сущности")
    v.enum(g.get("structure"), ["univariate", "panel", "unknown"], "research_object.structure")


def _validate_range(start: Any, end: Any, reason: Any, path: str, v: _Validator) -> None:
    has_start = _present(start)
    has_end = _present(end)
    if has_start and has_end:
        if (
            isinstance(start, str)
            and isinstance(end, str)
            and TIMESTAMP_PATTERN.match(start)
            and TIMESTAMP_PATTERN.match(end)
            and start > end
        ):
            v.add("SP_V019_DOMAIN_INVERTED", path, "начало диапазона больше конца")
        return
    if not has_start and not has_end:
        if not _present(reason):
            v.add("SP_V034_VALUE_REASON_XOR", f"{path}_range", "диапазон или его причина должны быть заданы")
        return
    if not _present(reason):
        v.add("SP_V018_RANGE_INCOMPLETE", f"{path}_range", "односторонний диапазон требует причину")


def _validate_time(group: Any, v: _Validator) -> None:
    g = _group(group, TIME_FIELDS, "time", v)
    if g is None:
        return
    _validate_range(g.get("observed_start"), g.get("observed_end"), g.get("observed_range_reason"), "time.observed", v)
    _validate_range(g.get("selected_start"), g.get("selected_end"), g.get("selected_range_reason"), "time.selected", v)
    frequency = g.get("frequency")
    if isinstance(frequency, dict):
        v.known_fields(frequency, FREQUENCY_FIELDS, "time.frequency")
        v.xor(frequency.get("value"), frequency.get("reason"), "time.frequency.value")
        v.enum(frequency.get("origin"), SP_FREQUENCY_ORIGINS, "time.frequency.origin")
        v.enum(frequency.get("status"), SP_FREQUENCY_STATUSES, "time.frequency.status")
    elif frequency is not None:
        v.add("SP_V025_FIELD_TYPE_INVALID", "time.frequency", "ожидается объект")
    v.xor(g.get("timezone"), g.get("timezone_reason"), "time.timezone")
    v.xor(g.get("granularity"), g.get("granularity_reason"), "time.granularity")


def _validate_preparation(group: Any, v: _Validator) -> None:
    g = _group(group, PREPARATION_FIELDS, "preparation", v)
    if g is None:
        return
    counts = g.get("counts")
    if isinstance(counts, dict):
        v.known_fields(counts, COUNTS_FIELDS, "preparation.counts")
        ladder: list[tuple[str, int]] = []
        for field in ["input_rows", "valid_pairs", "selected_rows", "displayed_points"]:
            value = counts.get(field)
            reason = counts.get(f"{field}_reason")
            v.xor(value, reason, f"preparation.counts.{field}")
            if _present(value):
                if not _is_int(value):
                    v.add("SP_V025_FIELD_TYPE_INVALID", f"preparation.counts.{field}", "ожидается целое число")
                elif value < 0:
                    v.add("SP_V030_COUNT_NEGATIVE", f"preparation.counts.{field}", "количество не может быть отрицательным")
                else:
                    ladder.append((field, value))
        for i in range(1, len(ladder)):
            if ladder[i][1] > ladder[i - 1][1]:
                v.add("SP_V014_COUNTS_LADDER", "preparation.counts", "лестница counts убывает")
                break
    else:
        v.add("SP_V025_FIELD_TYPE_INVALID", "preparation.counts", "ожидается объект")
    exclusions = g.get("exclusions")
    if isinstance(exclusions, list):
        for i, item in enumerate(exclusions):
            path = f"preparation.exclusions[{i}]"
            if not isinstance(item, dict):
                v.add("SP_V025_FIELD_TYPE_INVALID", path, "ожидается объект")
                continue
            v.known_fields(item, EXCLUSION_FIELDS, path)
            count = item.get("count")
            if not _is_int(count) or count <= 0:
                v.add("SP_V015_EXCLUSION_INVALID", f"{path}.count", "требуется целое число больше нуля")
            if not _present(item.get("reason")):
                v.add("SP_V015_EXCLUSION_INVALID", f"{path}.reason", "требуется причина исключения")
    elif exclusions is not None:
        v.add("SP_V025_FIELD_TYPE_INVALID", "preparation.exclusions", "ожидается массив")
    sorting = g.get("sorting")
    if isinstance(sorting, dict):
        v.known_fields(sorting, SORTING_FIELDS, "preparation.sorting")
        v.enum(sorting.get("order"), SP_SORTING_ORDERS, "preparation.sorting.order")
        was_resorted = sorting.get("was_resorted")
        if _present(was_resorted) and not isinstance(was_resorted, bool):
            v.add("SP_V025_FIELD_TYPE_INVALID", "preparation.sorting.was_resorted", "ожидается boolean")
    elif sorting is not None:
        v.add("SP_V025_FIELD_TYPE_INVALID", "preparation.sorting", "ожидается объект")
    v.enum(g.get("duplicates_policy"), SP_DUPLICATES_POLICIES, "preparation.duplicates_policy")
    v.xor(g.get("duplicates_policy"), g.get("duplicates_policy_reason"), "preparation.duplicates_policy")
    v.enum(g.get("gaps_policy"), SP_GAPS_POLICIES, "preparation.gaps_policy")
    v.xor(g.get("gaps_policy"), g.get("gaps_policy_reason"), "preparation.gaps_policy")
    sampling = g.get("sampling")
    if isinstance(sampling, dict):
        v.known_fields(sampling, SAMPLING_FIELDS, "preparation.sampling")
        if not isinstance(sampling.get("applicable"), bool):
            v.add("SP_V025_FIELD_TYPE_INVALID", "preparation.sampling.applicable", "ожидается boolean")
        v.enum(sampling.get("mode"), SP_SAMPLING_MODES, "preparation.sampling.mode")
        point_cap = sampling.get("point_cap")
        if _present(point_cap) and (not _is_int(point_cap) or point_cap <= 0):
            v.add("SP_V025_FIELD_TYPE_INVALID", "preparation.sampling.point_cap", "ожидается целое число больше нуля")
    else:
        v.add("SP_V025_FIELD_TYPE_INVALID", "preparation.sampling", "ожидается объект")


def _collect_ids(items: Any, path: str, v: _Validator) -> set:
    ids: set = set()
    duplicate = False
    malformed = False
    if not isinstance(items, list):
        return ids
    for item in items:
        if not isinstance(item, dict):
            continue
        item_id = item.get("id")
        if not isinstance(item_id, str) or not ID_PATTERN.match(item_id):
            malformed = True
        if isinstance(item_id, str):
            if item_id in ids:
                duplicate = True
            ids.add(item_id)
    if duplicate:
        v.add("SP_V009_ID_DUPLICATE", path, "дубликаты идентификаторов")
    if malformed:
        v.add("SP_V028_ID_MALFORMED", path, "идентификаторы вне канонической формы")
    return ids


def _validate_series(series: Any, kind: str | None, v: _Validator) -> dict:
    if kind == "chart":
        if series is None:
            v.add("SP_V003_KIND_SECTION_MISSING", "series", "для chart обязателен ряд")
            return {"ids": set(), "broken": True}
        if not isinstance(series, list):
            v.add("SP_V025_FIELD_TYPE_INVALID", "series", "ожидается массив")
            return {"ids": set(), "broken": True}
        if len(series) == 0:
            v.add("SP_V008_SERIES_EMPTY", "series", "нужен хотя бы один ряд")
    if not isinstance(series, list):
        return {"ids": set(), "broken": True}
    ids = _collect_ids(series, "series", v)
    for i, item in enumerate(series):
        path = f"series[{i}]"
        if not isinstance(item, dict):
            v.add("SP_V025_FIELD_TYPE_INVALID", path, "ожидается объект")
            continue
        v.known_fields(item, SERIES_FIELDS, path)
        v.string_field(item.get("label"), f"{path}.label", non_empty=True)
        v.enum(item.get("role"), SP_SERIES_ROLES, f"{path}.role")
        v.units(item.get("units"), f"{path}.units", required=True)
        v.string_field(item.get("color"), f"{path}.color")
        v.string_field(item.get("dash"), f"{path}.dash")
        v.string_field(item.get("marker"), f"{path}.marker")
        visible = item.get("visible")
        if _present(visible) and not isinstance(visible, bool):
            v.add("SP_V025_FIELD_TYPE_INVALID", f"{path}.visible", "ожидается boolean")
    return {"ids": ids, "broken": False}


def _validate_axes(axes: Any, kind: str | None, v: _Validator) -> None:
    if kind == "chart":
        if axes is None:
            v.add("SP_V003_KIND_SECTION_MISSING", "axes", "для chart обязательны оси")
            return
        if not isinstance(axes, list):
            v.add("SP_V025_FIELD_TYPE_INVALID", "axes", "ожидается массив")
            return
        if len(axes) == 0:
            v.add("SP_V012_AXES_EMPTY", "axes", "нужна хотя бы одна ось")
    if not isinstance(axes, list):
        return
    _collect_ids(axes, "axes", v)
    for i, item in enumerate(axes):
        path = f"axes[{i}]"
        if not isinstance(item, dict):
            v.add("SP_V025_FIELD_TYPE_INVALID", path, "ожидается объект")
            continue
        v.known_fields(item, AXIS_FIELDS, path)
        v.string_field(item.get("label"), f"{path}.label", non_empty=True)
        v.enum(item.get("orientation"), SP_ORIENTATIONS, f"{path}.orientation")
        if item.get("units") is None:
            v.add("SP_V013_AXIS_UNITS_MISSING", f"{path}.units", "декларация единиц оси отсутствует")
        else:
            v.units(item.get("units"), f"{path}.units", required=False)
        v.enum(item.get("scale"), SP_AXIS_SCALES, f"{path}.scale")
        _validate_numeric_domain(item.get("domain"), f"{path}.domain", v)
        v.enum(item.get("interpolation"), SP_INTERPOLATIONS, f"{path}.interpolation")
        if item.get("interpolation") == "monotone" and not _present(item.get("interpolation_note")):
            v.add("SP_V031_INTERPOLATION_NOTE_REQUIRED", f"{path}.interpolation_note", "monotone требует явное пояснение")
        v.string_field(item.get("interpolation_note"), f"{path}.interpolation_note")
        v.enum(item.get("missing_policy"), SP_MISSING_POLICIES, f"{path}.missing_policy")


def _validate_numeric_domain(domain: Any, path: str, v: _Validator) -> None:
    if not _present(domain):
        return
    if not isinstance(domain, list) or len(domain) != 2:
        v.add("SP_V025_FIELD_TYPE_INVALID", path, "ожидается пара чисел")
        return
    lo, hi = domain
    if not _is_number(lo) or not _is_number(hi):
        v.add("SP_V025_FIELD_TYPE_INVALID", path, "ожидается пара чисел")
        return
    if lo > hi:
        v.add("SP_V019_DOMAIN_INVERTED", path, "домен перевёрнут")


def _validate_legend(legend: Any, kind: str | None, series_state: dict, v: _Validator) -> None:
    if kind == "chart":
        if not isinstance(legend, dict):
            v.add("SP_V011_LEGEND_EMPTY_WITHOUT_REASON", "legend", "легенда отсутствует без причины")
            return
        v.known_fields(legend, LEGEND_FIELDS, "legend")
        ordering = legend.get("ordering")
        if not isinstance(ordering, list) or any(not isinstance(s, str) for s in ordering):
            v.add("SP_V025_FIELD_TYPE_INVALID", "legend.ordering", "ожидается массив строк")
            return
        if len(ordering) == 0 and not _present(legend.get("reason")):
            v.add("SP_V011_LEGEND_EMPTY_WITHOUT_REASON", "legend", "пустая легенда требует причину")
        if series_state["broken"]:
            v.string_field(legend.get("reason"), "legend.reason")
            v.string_field(legend.get("style_note"), "legend.style_note")
            return
        unknown = [s for s in ordering if s not in series_state["ids"]]
        if unknown:
            v.add("SP_V010_LEGEND_UNKNOWN_SERIES", "legend.ordering", "ссылки на неизвестные ряды: " + ", ".join(unknown))
        v.string_field(legend.get("reason"), "legend.reason")
        v.string_field(legend.get("style_note"), "legend.style_note")
        return
    # Ненулевая legend для не-chart kind проверяется в _validate_section_conflicts (SP_V004).


def _validate_table(table: Any, kind: str | None, v: _Validator) -> None:
    if kind == "table" and not isinstance(table, dict):
        v.add("SP_V003_KIND_SECTION_MISSING", "table", "для table обязателен дескриптор таблицы")
        return
    if not isinstance(table, dict):
        return
    v.known_fields(table, TABLE_FIELDS, "table")
    columns = table.get("columns")
    if not isinstance(columns, list):
        if kind == "table":
            v.add("SP_V025_FIELD_TYPE_INVALID", "table.columns", "ожидается массив")
        return
    if kind == "table" and len(columns) == 0:
        v.add("SP_V020_TABLE_COLUMNS_EMPTY", "table.columns", "нужна хотя бы одна колонка")
    column_ids = _collect_ids(columns, "table.columns", v)
    for i, item in enumerate(columns):
        path = f"table.columns[{i}]"
        if not isinstance(item, dict):
            v.add("SP_V025_FIELD_TYPE_INVALID", path, "ожидается объект")
            continue
        v.known_fields(item, COLUMN_FIELDS, path)
        v.string_field(item.get("label"), f"{path}.label", non_empty=True)
        v.enum(item.get("type"), SP_COLUMN_TYPES, f"{path}.type")
        v.units(item.get("units"), f"{path}.units", required=True)
        precision = item.get("precision")
        if _present(precision) and (not _is_int(precision) or precision < 0):
            v.add("SP_V021_PRECISION_INVALID", f"{path}.precision", "точность — целое число ≥ 0")
        v.string_field(item.get("na_reason"), f"{path}.na_reason")
        is_row_identity = item.get("is_row_identity")
        if _present(is_row_identity) and not isinstance(is_row_identity, bool):
            v.add("SP_V025_FIELD_TYPE_INVALID", f"{path}.is_row_identity", "ожидается boolean")
    v.string_field(table.get("row_identity_note"), "table.row_identity_note")
    denominators = table.get("denominators")
    if isinstance(denominators, list):
        for i, item in enumerate(denominators):
            path = f"table.denominators[{i}]"
            if not isinstance(item, dict):
                v.add("SP_V025_FIELD_TYPE_INVALID", path, "ожидается объект")
                continue
            v.known_fields(item, DENOMINATOR_FIELDS, path)
            v.string_field(item.get("definition"), f"{path}.definition", required=True, non_empty=True)
            numerator = item.get("numerator_column_id")
            if not isinstance(numerator, str) or numerator not in column_ids:
                v.add("SP_V032_REFERENCE_UNKNOWN", f"{path}.numerator_column_id", "ссылка на неизвестную колонку")
            denominator = item.get("denominator_column_id")
            if _present(denominator) and (not isinstance(denominator, str) or denominator not in column_ids):
                v.add("SP_V032_REFERENCE_UNKNOWN", f"{path}.denominator_column_id", "ссылка на неизвестную колонку")
    elif denominators is not None:
        v.add("SP_V025_FIELD_TYPE_INVALID", "table.denominators", "ожидается массив")


def _validate_heatmap(heatmap: Any, kind: str | None, v: _Validator) -> None:
    if kind == "heatmap" and not isinstance(heatmap, dict):
        v.add("SP_V003_KIND_SECTION_MISSING", "heatmap", "для heatmap обязателен дескриптор теплокарты")
        return
    if not isinstance(heatmap, dict):
        return
    v.known_fields(heatmap, HEATMAP_FIELDS, "heatmap")
    _validate_numeric_domain(heatmap.get("domain"), "heatmap.domain", v)
    v.xor(heatmap.get("center"), heatmap.get("center_reason"), "heatmap.center")
    center = heatmap.get("center")
    if _present(center) and not _is_number(center):
        v.add("SP_V025_FIELD_TYPE_INVALID", "heatmap.center", "ожидается число")
    v.enum(heatmap.get("palette"), SP_HEATMAP_PALETTES, "heatmap.palette")
    v.xor(heatmap.get("palette"), heatmap.get("palette_reason"), "heatmap.palette")
    v.enum(heatmap.get("null_policy"), SP_NULL_POLICIES, "heatmap.null_policy")
    v.xor(heatmap.get("null_policy"), heatmap.get("null_policy_reason"), "heatmap.null_policy")
    v.units(heatmap.get("units"), "heatmap.units", required=True)
    for key in ["row_dimension", "column_dimension"]:
        dimension = heatmap.get(key)
        if not isinstance(dimension, dict):
            v.add("SP_V025_FIELD_TYPE_INVALID", f"heatmap.{key}", "ожидается объект {id,label}")
            continue
        v.known_fields(dimension, DIMENSION_FIELDS, f"heatmap.{key}")
        dimension_id = dimension.get("id")
        if not isinstance(dimension_id, str) or not ID_PATTERN.match(dimension_id):
            v.add("SP_V028_ID_MALFORMED", f"heatmap.{key}.id", "идентификатор вне канонической формы")
        v.string_field(dimension.get("label"), f"heatmap.{key}.label", non_empty=True)


def _validate_cards(cards: Any, kind: str | None, v: _Validator) -> None:
    if kind == "cards" and (not isinstance(cards, list) or len(cards) == 0):
        v.add("SP_V003_KIND_SECTION_MISSING", "cards", "для cards обязателен непустой список")
        return
    if not isinstance(cards, list):
        return
    _collect_ids(cards, "cards", v)
    for i, item in enumerate(cards):
        path = f"cards[{i}]"
        if not isinstance(item, dict):
            v.add("SP_V025_FIELD_TYPE_INVALID", path, "ожидается объект")
            continue
        v.known_fields(item, CARD_FIELDS, path)
        v.string_field(item.get("label"), f"{path}.label", non_empty=True)
        v.enum(item.get("value_kind"), SP_VALUE_KINDS, f"{path}.value_kind")
        v.units(item.get("units"), f"{path}.units", required=True)
        precision = item.get("precision")
        if _present(precision) and (not _is_int(precision) or precision < 0):
            v.add("SP_V021_PRECISION_INVALID", f"{path}.precision", "точность — целое число ≥ 0")
        v.string_field(item.get("source_field"), f"{path}.source_field")


def _validate_section_conflicts(data: dict, kind: str, v: _Validator) -> None:
    allowed = KIND_SECTIONS[kind]
    for section in ["series", "axes", "legend", "table", "heatmap", "cards"]:
        if section in allowed:
            continue
        if _present(data.get(section)):
            v.add("SP_V004_SECTION_CONFLICT", section, "секция не принадлежит kind " + kind)


def _validate_method(group: Any, v: _Validator) -> None:
    g = _group(group, METHOD_FIELDS, "method", v)
    if g is None:
        return
    v.xor(g.get("name"), g.get("name_reason"), "method.name")
    v.xor(g.get("method_version"), g.get("method_version_reason"), "method.method_version")
    v.enum(g.get("origin"), SP_METHOD_ORIGINS, "method.origin")
    v.xor(g.get("origin"), g.get("origin_reason"), "method.origin")
    parameters = g.get("parameters")
    if parameters is not None and not isinstance(parameters, dict):
        v.add("SP_V025_FIELD_TYPE_INVALID", "method.parameters", "ожидается объект")
    interval = g.get("interval")
    if isinstance(interval, dict):
        v.known_fields(interval, INTERVAL_FIELDS, "method.interval")
        v.xor(interval.get("level"), interval.get("level_reason"), "method.interval.level")
        level = interval.get("level")
        if _present(level) and (not _is_number(level) or not (0 < level < 1)):
            v.add("SP_V025_FIELD_TYPE_INVALID", "method.interval.level", "уровень интервала — число в (0,1)")
        v.string_field(interval.get("type"), "method.interval.type")
        v.string_field(interval.get("method"), "method.interval.method")
    elif interval is not None:
        v.add("SP_V025_FIELD_TYPE_INVALID", "method.interval", "ожидается объект")
    v.string_field(g.get("protocol"), "method.protocol")
    v.string_field(g.get("applicability"), "method.applicability")
    limitations = g.get("limitations")
    if limitations is not None:
        if not isinstance(limitations, list) or any(not isinstance(s, str) or s == "" for s in limitations):
            v.add("SP_V025_FIELD_TYPE_INVALID", "method.limitations", "ожидается массив непустых строк")


def _validate_timestamps(group: Any, v: _Validator) -> None:
    g = _group(group, TIMESTAMPS_FIELDS, "timestamps", v)
    if g is None:
        return
    for field in ["computed_at", "prepared_at", "frozen_at", "print_requested_at"]:
        value = g.get(field)
        reason = g.get(f"{field}_reason")
        v.xor(value, reason, f"timestamps.{field}", code="SP_V017_TIMESTAMP_XOR")
        if _present(value) and (not isinstance(value, str) or not TIMESTAMP_PATTERN.match(value)):
            v.add("SP_V016_TIMESTAMP_FORMAT", f"timestamps.{field}", "ожидается ISO-8601 дата/дата-время")
    v.xor(g.get("timezone"), g.get("timezone_reason"), "timestamps.timezone", code="SP_V017_TIMESTAMP_XOR")


def _validate_selection(group: Any, v: _Validator) -> None:
    g = _group(group, SELECTION_FIELDS, "selection", v)
    if g is None:
        return
    allowlist = g.get("allowlist")
    if not isinstance(allowlist, list) or any(not isinstance(s, str) for s in allowlist):
        v.add("SP_V025_FIELD_TYPE_INVALID", "selection.allowlist", "ожидается массив строк")
        return
    values = g.get("values")
    if not isinstance(values, dict):
        v.add("SP_V025_FIELD_TYPE_INVALID", "selection.values", "ожидается объект")
        return
    unknown = [key for key in values if key not in allowlist]
    if unknown:
        v.add("SP_V026_SELECTION_NOT_ALLOWLISTED", "selection.values", "ключи вне allowlist: " + ", ".join(unknown))


def _validate_warnings(value: Any, v: _Validator) -> None:
    if not isinstance(value, list) or any(not isinstance(s, str) or s == "" for s in value):
        v.add("SP_V025_FIELD_TYPE_INVALID", "warnings", "ожидается массив непустых строк")


def _validate_identity(identity: Any, v: _Validator) -> None:
    g = _group(identity, IDENTITY_FIELDS, "identity", v)
    if g is None:
        return
    v.string_field(g.get("view_id"), "identity.view_id", required=True, non_empty=True)
    view_id = g.get("view_id")
    if isinstance(view_id, str) and view_id != "" and not VIEW_ID_PATTERN.match(view_id):
        v.add("SP_V028_ID_MALFORMED", "identity.view_id", "view_id вне канонической формы")
    scope_valid = v.enum(g.get("scope"), SP_SCOPES, "identity.scope")
    v.xor(g.get("producer_schema_version"), g.get("producer_schema_version_reason"), "identity.producer_schema_version")
    v.xor(g.get("result_ref"), g.get("result_ref_reason"), "identity.result_ref")
    v.xor(g.get("data_revision"), g.get("data_revision_reason"), "identity.data_revision")
    v.string_field(g.get("context_id"), "identity.context_id")
    v.string_field(g.get("research_run_id"), "identity.research_run_id")
    v.string_field(g.get("demo_dataset_id"), "identity.demo_dataset_id")
    v.string_field(g.get("comparison_id"), "identity.comparison_id")
    if scope_valid:
        required = SCOPE_REQUIRED_REFS[g["scope"]]
        absent = [ref for ref in required if not _present(g.get(ref))]
        if absent:
            v.add("SP_V022_IDENTITY_REF_MISSING", "identity", "отсутствуют обязательные refs: " + ", ".join(absent))
    data_digest = g.get("data_digest")
    if isinstance(data_digest, dict):
        v.known_fields(data_digest, DATA_DIGEST_FIELDS, "identity.data_digest")
        v.xor(data_digest.get("value"), data_digest.get("reason"), "identity.data_digest.value")
        if _present(data_digest.get("value")):
            v.string_field(data_digest.get("algorithm"), "identity.data_digest.algorithm", required=True, non_empty=True)
            v.enum(data_digest.get("subject"), SP_DIGEST_SUBJECTS, "identity.data_digest.subject")
    elif data_digest is not None:
        v.add("SP_V025_FIELD_TYPE_INVALID", "identity.data_digest", "ожидается объект")


# ---------------------------------------------------------------------------
# Чтение legacy v1 — явно, без фабрикации значений
# ---------------------------------------------------------------------------

LEGACY_RESULT_UNRESOLVED = [
    "identity.context_id",
    "identity.data_revision",
    "identity.research_run_id",
    "dataset.name",
    "dataset.source_type",
    "dataset.source_description",
    "dataset.synthetic",
    "research_object.goal",
    "research_object.entity_column",
    "research_object.entities",
    "research_object.structure",
    "time.observed_start",
    "time.observed_end",
    "time.selected_start",
    "time.selected_end",
    "time.frequency",
    "time.timezone",
    "time.granularity",
    "preparation.counts.input_rows",
    "preparation.counts.valid_pairs",
    "preparation.counts.selected_rows",
    "preparation.counts.displayed_points",
    "preparation.duplicates_policy",
    "preparation.gaps_policy",
    "series",
    "axes",
    "legend",
    "table",
    "heatmap",
    "cards",
    "method.method_version",
    "method.interval",
    "method.protocol",
    "method.applicability",
    "method.limitations",
    "timestamps.prepared_at",
    "timestamps.frozen_at",
    "timestamps.print_requested_at",
    "timestamps.timezone",
    "platform_notice",
]

LEGACY_KIND_BY_RENDERER = {
    "recharts_svg": "chart",
    "html_table": "table",
    "html_heatmap": "heatmap",
    "html_cards": "cards",
}

LEGACY_SNAPSHOT_UNRESOLVED = [
    "dataset.name",
    "dataset.source_type",
    "dataset.source_description",
    "dataset.synthetic",
    "research_object.goal",
    "time.observed_start",
    "time.observed_end",
    "time.selected_start",
    "time.selected_end",
    "time.frequency",
    "time.granularity",
    "preparation.counts.input_rows",
    "preparation.counts.valid_pairs",
    "preparation.counts.selected_rows",
    "preparation.counts.displayed_points",
    "preparation.exclusions",
    "preparation.sorting",
    "preparation.duplicates_policy",
    "preparation.gaps_policy",
    "series",
    "axes",
    "legend",
    "table",
    "heatmap",
    "cards",
    "method.method_version",
    "method.interval",
    "method.protocol",
    "method.applicability",
    "method.limitations",
    "timestamps.prepared_at",
    "platform_notice",
]


def _unresolved_for(paths: list, schema: str) -> list[dict]:
    return [
        {"path": path, "reason": f"legacy {schema} не записывает {path}; значение не фабрикуется"}
        for path in paths
    ]


def read_legacy_visual_result_v1(result: Any) -> dict:
    """Читает pgv.visual_result/1: известные поля переносит, недостающие
    перечисляет явно. Никаких выдуманных значений и меток времени."""
    if not isinstance(result, dict) or result.get("schema_version") != "pgv.visual_result/1":
        raise ValueError("ожидается dict со schema_version pgv.visual_result/1")
    mapped: dict = {}
    execution = result.get("execution") if isinstance(result.get("execution"), dict) else {}
    parameters = result.get("parameters") if isinstance(result.get("parameters"), dict) else {}
    payload = result.get("payload") if isinstance(result.get("payload"), dict) else {}
    data = payload.get("data") if isinstance(payload.get("data"), dict) else {}

    def set_mapped(path: str, value: Any) -> None:
        if value is not None:
            mapped[path] = value

    set_mapped("identity.view_id", result.get("view_id"))
    set_mapped("identity.scope", "research")
    set_mapped("identity.producer_schema_version", result.get("schema_version"))
    set_mapped("identity.result_ref", execution.get("result_ref"))
    if _present(payload.get("digest")):
        set_mapped("identity.data_digest.value", payload.get("digest"))
        set_mapped("identity.data_digest.algorithm", "sha256(canonical_json)")
        set_mapped("identity.data_digest.subject", "result_slice")
    set_mapped("kind", LEGACY_KIND_BY_RENDERER.get(payload.get("kind")))
    set_mapped("research_object.feature_column", data.get("column"))
    set_mapped("research_object.date_column", data.get("date_column"))
    set_mapped("preparation.sorting.was_resorted", data.get("was_resorted"))
    set_mapped("preparation.sampling", result.get("sampling"))
    set_mapped("method.name", parameters.get("method"))
    set_mapped("method.origin", parameters.get("origin"))
    set_mapped("method.parameters", parameters.get("parameters"))
    set_mapped("timestamps.computed_at", execution.get("computed_at"))
    set_mapped("timestamps.computed_at_reason", execution.get("computed_at_reason"))
    set_mapped("warnings", result.get("warnings"))
    unresolved_paths = [p for p in LEGACY_RESULT_UNRESOLVED if p not in mapped]
    unresolved = _unresolved_for(unresolved_paths, "pgv.visual_result/1")
    if "kind" not in mapped:
        unresolved.insert(0, {
            "path": "kind",
            "reason": "legacy pgv.visual_result/1 renderer_kind смешанный (mixed) — разбиение на презентации не определено",
        })
    return {
        "producer_schema_version": "pgv.visual_result/1",
        "mapped": mapped,
        "unresolved": unresolved,
    }


def read_legacy_print_snapshot_v1(snapshot: Any) -> dict:
    """Читает pgv.visual_print_snapshot/1 явно: identity/object/method/timestamps
    переносятся только при наличии факта; subtitle сайта не подменяет датасет."""
    if not isinstance(snapshot, dict) or snapshot.get("schema_version") != "pgv.visual_print_snapshot/1":
        raise ValueError("ожидается dict со schema_version pgv.visual_print_snapshot/1")
    mapped: dict = {}
    refs = snapshot.get("refs") if isinstance(snapshot.get("refs"), dict) else {}
    result = snapshot.get("result") if isinstance(snapshot.get("result"), dict) else {}
    data_artifact = snapshot.get("data_artifact") if isinstance(snapshot.get("data_artifact"), dict) else {}
    times = snapshot.get("times") if isinstance(snapshot.get("times"), dict) else {}
    dimensions = snapshot.get("dimensions") if isinstance(snapshot.get("dimensions"), dict) else {}
    method = snapshot.get("method") if isinstance(snapshot.get("method"), dict) else {}

    def set_mapped(path: str, value: Any) -> None:
        if value is not None:
            mapped[path] = value

    set_mapped("identity.view_id", snapshot.get("view_id"))
    set_mapped("identity.scope", snapshot.get("scope"))
    set_mapped("identity.producer_schema_version", result.get("result_schema_version"))
    set_mapped("identity.context_id", refs.get("context_id"))
    set_mapped("identity.data_revision", refs.get("data_revision"))
    set_mapped("identity.research_run_id", refs.get("research_run_id"))
    set_mapped("identity.result_ref", result.get("result_ref"))
    if _present(result.get("result_digest")):
        set_mapped("identity.data_digest.value", result.get("result_digest"))
        set_mapped("identity.data_digest.algorithm", data_artifact.get("hash_algorithm"))
        set_mapped("identity.data_digest.subject", "result_slice")
    set_mapped("research_object.feature_column", refs.get("target_column"))
    set_mapped("research_object.date_column", refs.get("date_column"))
    set_mapped("research_object.entity_column", refs.get("entity_column"))
    set_mapped("research_object.structure", dimensions.get("mode"))
    entity_ids = dimensions.get("entity_ids")
    if isinstance(entity_ids, list) and len(entity_ids) > 0:
        set_mapped("research_object.entities", entity_ids)
    elif _present(dimensions.get("entity_id")):
        set_mapped("research_object.entities", [dimensions.get("entity_id")])
    set_mapped("preparation.sampling", snapshot.get("sampling"))
    set_mapped("method.name", method.get("method"))
    set_mapped("method.origin", method.get("origin"))
    set_mapped("method.parameters", method.get("parameters"))
    set_mapped("timestamps.computed_at", times.get("computed_at"))
    set_mapped("timestamps.computed_at_reason", times.get("computed_at_reason"))
    set_mapped("timestamps.frozen_at", times.get("captured_at"))
    set_mapped("timestamps.frozen_at_reason", times.get("captured_at_reason"))
    set_mapped("timestamps.print_requested_at", times.get("render_requested_at"))
    set_mapped("timestamps.print_requested_at_reason", times.get("render_requested_at_reason"))
    set_mapped("timestamps.timezone", times.get("timezone"))
    set_mapped("selection", snapshot.get("selection"))
    unresolved_paths = [p for p in LEGACY_SNAPSHOT_UNRESOLVED if p not in mapped]
    unresolved = _unresolved_for(unresolved_paths, "pgv.visual_print_snapshot/1")
    return {
        "producer_schema_version": "pgv.visual_print_snapshot/1",
        "mapped": mapped,
        "unresolved": unresolved,
    }


def serialize_scientific_presentation() -> dict:
    """Канонический JSON twin (генерируется в config/scientific_presentation.json)."""
    return {
        "schema_version": SP_SCHEMA_VERSION,
        "contract_version": SP_CONTRACT_VERSION,
        "generated_from": SP_GENERATED_FROM,
        "pgv_task": SP_PGV_TASK,
        "violation_codes": list(SP_VIOLATION_CODES),
        "platform_notice": {"version": PLATFORM_NOTICE_VERSION, "text": PLATFORM_NOTICE_TEXT},
        "kinds": list(SP_KINDS),
        "scopes": list(SP_SCOPES),
        "unit_reason_tokens": list(SP_UNIT_REASON_TOKENS),
        "enums": {
            "digest_subjects": SP_DIGEST_SUBJECTS,
            "frequency_origins": SP_FREQUENCY_ORIGINS,
            "frequency_statuses": SP_FREQUENCY_STATUSES,
            "sampling_modes": SP_SAMPLING_MODES,
            "sorting_orders": SP_SORTING_ORDERS,
            "duplicates_policies": SP_DUPLICATES_POLICIES,
            "gaps_policies": SP_GAPS_POLICIES,
            "orientations": SP_ORIENTATIONS,
            "axis_scales": SP_AXIS_SCALES,
            "interpolations": SP_INTERPOLATIONS,
            "missing_policies": SP_MISSING_POLICIES,
            "series_roles": SP_SERIES_ROLES,
            "column_types": SP_COLUMN_TYPES,
            "value_kinds": SP_VALUE_KINDS,
            "heatmap_palettes": SP_HEATMAP_PALETTES,
            "null_policies": SP_NULL_POLICIES,
            "method_origins": SP_METHOD_ORIGINS,
        },
    }
