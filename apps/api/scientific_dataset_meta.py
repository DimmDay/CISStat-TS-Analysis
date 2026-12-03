# apps/api/scientific_dataset_meta.py
"""SVIS-02 -- происхождение датасета, единицы и lifecycle метаданных
(upgrade_science_visual.md §6 SVIS-02; §5.1 группы «Датасет и
происхождение», «Единицы»).

Результат задачи: метаданные ДОСТУПНЫ при построении источника, после
F5/restore и в frozen результате. Модуль -- доверенный метаданные-слой
между источниками фактов (DatasetInfo/ResearchRun.dataset_name, мета
файлового слоя, ручные описания аналитика) и потребителями (producers
SVIS-05+, будущие presenters SVIS-04/10):

1. ПРОИСХОЖДЕНИЕ. DatasetInfo.source_kind ("file"|"db"|"demo"|"" --
   legacy-честное неизвестно) и DatasetInfo.source_description
   (безопасная формулировка). Имя файла НЕ выдаётся за экономический/
   организационный первоисточник: описания канонические и не повторяют
   имя. Restore восстанавливает происхождение из меты файлового слоя
   (source="upload" -> file, "builtin_demo" -> demo); БД-источники без
   файла восстанавливаются постранично честным «повторная загрузка»
   (§5.3), поэтому db-restore-сценария нет -- и не фабрикуется.

2. ЕДИНИЦЫ И DISPLAY NAMES. Доверенный слой описаний колонок сессии
   (session.column_metadata): versioned записи с authority="analyst",
   CAS по expected_version (ColumnMetadataConflict), честное unknown
   до явного описания. Единицы НЕ угадываются по значениям колонки --
   слой физически не видит значения. Новый датасет (set_dataset)
   сбрасывает слой: описания не переносятся молча на другой файл.
   Персистенция -- session_to_dict/from_dict (урок F1: несериализованное
   поле теряется на Redis save->get).

3. PROVENANCE ПРЕДОБРАБОТКИ. Реестр происхождения колонок
   (PROGR-24-ORIGIN-A, apps/api/column_origin.py) дополнен аддитивными
   полями source_columns/method/units_after. Правило «история не
   наследует безусловно свойства текущего датасета»: units_after НЕ
   копируется из слоя описаний автоматически -- только явная декларация
   операции (record_derived_units_after) с XOR-формой {value}|{reason}
   и причинами из закрытого набора SVIS-01.

4. DATASET IDENTITY. dataset_identity_block -- канонический снимок
   {dataset_id, name, source_kind, dataset_fingerprint, data_revision,
   data_digest} с честными причинами; сохраняется в момент ответа
   (SavedVisualResponse.dataset_identity, visual_producers) и
   переносится в refs durable-артефакта при freeze
   (dataset_fingerprint/dataset_source_kind; payload VisualResult/1 не
   меняется -- wire v1 заморожен SVIS-01).

Безопасность: source_description описаний проверяется по SP_V023-паритету
(паттерны UNSAFE_PATTERNS зеркала SVIS-01) -- в export не попадают
DSN/SQL/локальные пути. DDL не требуется: сессия (Redis/JSON) и refs
(JSONB реестра) уже schemaless для аддитивных ключей; существующие
миграции immutable.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Optional

# Паритет правил безопасности с зеркалом SVIS-01 (SP_V023).
from apps.api.scientific_presentation import SP_UNIT_REASON_TOKENS, UNSAFE_PATTERNS

# SVIS-02-расширение «в export нет DSN/SQL/локальных путей»: простой SQL
# (SELECT ... FROM / INSERT INTO / DROP TABLE) и учётные данные в тексте.
_UNSAFE_SQL_PATTERNS = (
    re.compile(r"\b(?:select|insert|update|delete|drop|create|alter)\b[^;]{0,200}\b(?:from|into|table|database|schema)\b", re.IGNORECASE),
    re.compile(r"\b(?:grant|revoke)\b", re.IGNORECASE),
    re.compile(r"(?:user|uid|login)\s*[:=]", re.IGNORECASE),
)

SDM_TASK = "SVIS-02"
SDM_META_SCHEMA = "pgv.scientific_dataset_meta/1"

# Закрытый набор происхождения; "" -- legacy-датасеты без поля (честное
# неизвестно, не угадывается по имени/содержимому).
SOURCE_KINDS = ("file", "db", "demo")
SOURCE_KIND_LEGACY = ""

FINGERPRINT_REASONS = ("source_without_file", "legacy_unknown")

# Метаданные колонок: ручной persisted workflow (минимальный).
COLUMN_META_AUTHORITY = "analyst"
COLUMN_META_FIELDS = (
    "display_name",
    "units",
    "authority",
    "version",
    "updated_at",
    "updated_by",
)
# Внутренние причины отсутствия описания в derived-записях (не причины
# SVIS-01: слой честно отличает «не декларировано» от unknown-токенов).
PROVENANCE_UNDECLARED = "not_declared"

_SAFE_DESCRIPTIONS = {
    "file": "Загруженный аналитиком файл данных",
    "db": "Выборка из базы данных через штатный коннектор платформы",
    "demo": "Встроенный демонстрационный датасет платформы",
}


class DatasetMetaError(ValueError):
    """Базовая ошибка метаданные-слоя (честный отказ, не заглушка)."""


class ColumnMetadataConflict(DatasetMetaError):
    """CAS-конфликт: expected_version не совпадает с текущей версией."""


class UnknownColumnError(DatasetMetaError):
    """Колонки нет в активном датафрейме сессии (или запись не производная)."""


# ── 1. Происхождение ──────────────────────────────────────────────────


def normalize_source_kind(value: Any) -> str:
    """Честная нормализация: известные kind'ы как есть; прочее -- ""
    (legacy-неизвестно). Никаких догадок по имени/расширению."""
    if isinstance(value, str) and value in SOURCE_KINDS:
        return value
    return SOURCE_KIND_LEGACY


def is_safe_source_description(text: Any) -> bool:
    """Паритет SP_V023 + расширение SVIS-02: DSN/SQL/локальные пути/
    учётные данные запрещены в описании источника (SVIS-01 §2 п.7 --
    прообраз правила SVIS-02 «в export нет DSN/SQL/локальных путей»)."""
    if not isinstance(text, str) or not text.strip():
        return False
    if any(pattern.search(text) for pattern in UNSAFE_PATTERNS):
        return False
    return not any(pattern.search(text) for pattern in _UNSAFE_SQL_PATTERNS)


def safe_source_description(kind: str) -> Optional[str]:
    """Каноническое безопасное описание происхождения; None -- для
    неизвестного kind (честное отсутствие вместо выдуманного текста)."""
    normalized = normalize_source_kind(kind)
    return _SAFE_DESCRIPTIONS.get(normalized)


def resolve_restore_source_kind(file_meta: Optional[dict]) -> str:
    """Происхождение при run-restore из меты файлового слоя
    (DatasetFileStore.save_upload/register_demo): upload -> file,
    builtin_demo -> demo. Прочее/нет меты -- "" (честное неизвестно)."""
    if not isinstance(file_meta, dict):
        return SOURCE_KIND_LEGACY
    source = file_meta.get("source")
    if source == "upload":
        return "file"
    if source == "builtin_demo":
        return "demo"
    return SOURCE_KIND_LEGACY


# ── 2. Блок датасета и identity ───────────────────────────────────────


def _session_dataset(session: Any) -> Any:
    dataset = getattr(session, "dataset", None)
    if dataset is None:
        raise DatasetMetaError(
            "В сессии нет активного датасета -- блок датасета не строится "
            "(честный отказ, не пустая заглушка)"
        )
    return dataset


def build_dataset_block(session: Any) -> dict[str, Any]:
    """Блок `dataset` контракта pgv.scientific_presentation/1 (SVIS-01)
    из фактов сессии. Поля XOR «значение/причина»: имя -- факт
    DatasetInfo.name; source_type -- из source_kind; синтетика --
    платформенный факт для demo, честная not_declared для file/db.

    Правило §5.1: «название файла не доказывает первоисточник» --
    описание каноническое и никогда не повторяет имя файла."""
    dataset = _session_dataset(session)
    kind = normalize_source_kind(getattr(dataset, "source_kind", ""))
    block: dict[str, Any] = {}

    name = str(getattr(dataset, "name", "") or "")
    if name:
        block["name"] = name
    else:
        block["name_reason"] = "unspecified"

    if kind:
        block["source_type"] = kind
        description = getattr(dataset, "source_description", "") or safe_source_description(kind)
        if description:
            if not is_safe_source_description(description):
                raise DatasetMetaError(
                    "source_description содержит DSN/SQL/локальный путь "
                    "(паритет SP_V023) -- блок датасета не строится"
                )
            block["source_description"] = str(description)
    else:
        block["source_type_reason"] = "legacy_unknown"

    if kind == "demo":
        # Демо-датасет собран платформой для демонстрации -- синтетическое
        # происхождение есть платформенный факт, а не догадка.
        block["synthetic"] = True
    elif kind:
        # file/db: платформа не декларирует синтетику пользовательских
        # данных -- честная причина вместо ложного False.
        block["synthetic_reason"] = "not_declared"
    else:
        block["synthetic_reason"] = "legacy_unknown"

    return block


def dataset_identity_block(session: Any) -> dict[str, Any]:
    """Канонический снимок идентичности датасета для source->freeze->
    print-сравнения (DoD SVIS-02). Поля value/reason честны: fingerprint
    пуст у БД-источников (source_without_file) и legacy-сессий
    (legacy_unknown)."""
    dataset = _session_dataset(session)
    kind = normalize_source_kind(getattr(dataset, "source_kind", ""))
    fingerprint = str(getattr(dataset, "dataset_fingerprint", "") or "")
    revision = getattr(session, "data_revision", None)
    identity: dict[str, Any] = {
        "dataset_id": str(getattr(dataset, "dataset_id", "") or ""),
        "name": str(getattr(dataset, "name", "") or ""),
        "source_kind": {"value": kind} if kind else {"reason": "legacy_unknown"},
        "dataset_fingerprint": (
            {"value": fingerprint}
            if fingerprint
            else {"reason": "source_without_file" if kind == "db" else "legacy_unknown"}
        ),
        "data_revision": revision if isinstance(revision, int) else None,
        "data_digest": str(getattr(session, "data_digest", "") or ""),
    }
    for key in ('demo_id','demo_version'):
        if getattr(dataset, key, ''):
            identity[key] = str(getattr(dataset, key))
    return identity


_IDENTITY_FIELDS = (
    "dataset_id",
    "name",
    "source_kind",
    "dataset_fingerprint",
    "data_revision",
    "data_digest",
)


def _field_equal(a: Any, b: Any) -> bool:
    if isinstance(a, dict) or isinstance(b, dict):
        if not isinstance(a, dict) or not isinstance(b, dict):
            return False
        return a == b
    return a == b


def identity_mismatches(
    a: dict[str, Any], b: dict[str, Any], *, fields: Optional[tuple[str, ...]] = None
) -> list[str]:
    """Различия двух identity-снимков по полям (пустой список -- снимки
    согласованы). fields=None -- все поля; подмножество -- для сценариев,
    где часть полей легитимно меняется (dataset_id при restore)."""
    compared = fields if fields is not None else _IDENTITY_FIELDS
    return [name for name in compared if not _field_equal(a.get(name), b.get(name))]


# ── 3. Доверенный слой описаний колонок ───────────────────────────────


def _column_exists(session: Any, column: str) -> bool:
    df = getattr(session, "dataframe", None)
    if df is None:
        return False
    return str(column) in {str(name) for name in df.columns}


def _metadata_store(session: Any) -> dict[str, dict[str, Any]]:
    store = getattr(session, "column_metadata", None)
    if not isinstance(store, dict):
        return {}
    return store


def set_column_meta(
    session: Any,
    *,
    column: str,
    display_name: Optional[str] = None,
    units: Optional[str] = None,
    actor: str = "",
    expected_version: Optional[int] = None,
) -> dict[str, Any]:
    """Минимальный persisted workflow ручного описания колонки.

    Правила authority/CAS (SVIS-02):
      - authority -- всегда "analyst": слой принимает ТОЛЬКО явные
        человеческие описания; платформа единицы не изобретает;
      - CAS: expected_version (если задан) обязан совпадать с текущей
        версией записи -- иначе ColumnMetadataConflict и запись не
        меняется (параллельные описания не затирают друг друга молча);
      - версия монотонно растёт с 1; updated_at/updated_by фиксируют
        автора (псевдоним субъекта, не идентичность -- §9.1 DOCLOG-0);
      - хотя бы одно из display_name/units обязательно; пустые строки
        отвергаются (описание не может «стереть» факт);
      - колонка обязана присутствовать в активном датафрейме.
    """
    column_key = str(column)
    if not _column_exists(session, column_key):
        raise UnknownColumnError(
            f"Колонка {column_key!r} отсутствует в активном датафрейме -- "
            "описание не сохраняется"
        )
    patch: dict[str, str] = {}
    if display_name is not None:
        if not isinstance(display_name, str) or not display_name.strip():
            raise DatasetMetaError("display_name обязана быть непустой строкой")
        patch["display_name"] = display_name.strip()
    if units is not None:
        if not isinstance(units, str) or not units.strip():
            raise DatasetMetaError("units обязана быть непустой строкой")
        patch["units"] = units.strip()
    if not patch:
        raise DatasetMetaError(
            "Пустое описание: нужен хотя бы один из display_name/units "
            "(честная запись, не no-op)"
        )

    store = _metadata_store(session)
    existing = store.get(column_key)
    version = 1
    if existing is not None:
        current_version = existing.get("version")
        if (
            expected_version is not None
            and current_version != expected_version
        ):
            raise ColumnMetadataConflict(
                f"Конфликт версии описания {column_key!r}: ожидалась "
                f"{expected_version!r}, текущая {current_version!r} -- "
                "перечитайте запись и повторите с актуальной версией"
            )
        version = int(current_version or 0) + 1

    record: dict[str, Any] = dict(existing or {})
    record.update(patch)
    record["authority"] = COLUMN_META_AUTHORITY
    record["version"] = version
    record["updated_at"] = datetime.now(timezone.utc).isoformat()
    record["updated_by"] = str(actor or "")
    store[column_key] = record
    touch = getattr(session, "touch", None)
    if callable(touch):
        touch()
    return dict(record)


def get_column_meta(session: Any, column: str) -> Optional[dict[str, Any]]:
    """Запись описания колонки либо None (честное отсутствие)."""
    record = _metadata_store(session).get(str(column))
    return dict(record) if record is not None else None


def column_meta_block(session: Any) -> dict[str, dict[str, Any]]:
    """Доверенный блок описаний: {колонка: {display_name/units:
    {value}}} -- только колонки с явным описанием. Отсутствие записи --
    честное отсутствие (column_units даст причину), а не пустая строка."""
    block: dict[str, dict[str, Any]] = {}
    for column, record in sorted(_metadata_store(session).items()):
        entry: dict[str, Any] = {}
        for field in ("display_name", "units"):
            if record.get(field):
                entry[field] = {"value": record[field]}
        if entry:
            block[column] = entry
    return block


def column_units(session: Any, column: str) -> dict[str, Any]:
    """Единицы колонки в XOR-форме SVIS-01: {value} при явном описании
    аналитика, иначе честная причина. Единицы НЕ выводятся из значений
    колонки -- слой их не читает."""
    record = get_column_meta(session, column)
    if record and record.get("units"):
        return {"value": record["units"], "reason": None}
    return {"value": None, "reason": "unknown"}


def reset_column_meta(session: Any) -> None:
    """Сброс слоя (вызывается set_dataset: новый датасет = новая
    вселенная метаданных)."""
    store = getattr(session, "column_metadata", None)
    if isinstance(store, dict):
        store.clear()


# ── 4. Provenance предобработки ───────────────────────────────────────


def normalize_units_after(units_after: Any) -> dict[str, Any]:
    """Валидация декларации единиц после преобразования: XOR
    {value}|{reason}; value -- непустая строка; reason -- из закрытого
    набора SVIS-01 (SP_UNIT_REASON_TOKENS). Прочее -- честный отказ."""
    if not isinstance(units_after, dict):
        raise DatasetMetaError(
            "units_after обязан быть объектом {value}|{reason} (XOR)"
        )
    value = units_after.get("value")
    reason = units_after.get("reason")
    extra = set(units_after.keys()) - {"value", "reason"}
    if extra:
        raise DatasetMetaError(f"units_after: неизвестные поля {sorted(extra)}")
    if (value is not None) == (reason is not None):
        raise DatasetMetaError(
            "units_after: ровно одно из value/reason (XOR «значение/причина»)"
        )
    if value is not None:
        if not isinstance(value, str) or not value.strip():
            raise DatasetMetaError("units_after.value обязана быть непустой строкой")
        return {"value": value.strip()}
    if not isinstance(reason, str) or reason not in SP_UNIT_REASON_TOKENS:
        raise DatasetMetaError(
            f"units_after.reason {reason!r} вне закрытого набора "
            f"{list(SP_UNIT_REASON_TOKENS)}"
        )
    return {"reason": reason}


def derived_provenance(session: Any, column: str) -> Optional[dict[str, Any]]:
    """Честное чтение provenance производной колонки: явные поля
    (source_columns/method/units_after) либо not_declared. Правило
    «история не наследует безусловно свойства текущего датасета»:
    отсутствующая декларация НЕ замещается единицами слоя описаний и
    свойствами датасета."""
    registry = getattr(session, "derived_columns", None)
    if not isinstance(registry, dict):
        return None
    entry = registry.get(str(column))
    if entry is None:
        return None

    def declared_value(field: str) -> dict[str, Any]:
        raw = entry.get(field)
        if field == "units_after" and isinstance(raw, dict):
            if raw.get("value") is not None:
                return {"value": raw["value"]}
            if raw.get("reason") is not None:
                return {"reason": raw["reason"]}
            return {"reason": PROVENANCE_UNDECLARED}
        if field == "source_columns" and isinstance(raw, (list, tuple)) and raw:
            return {"value": [str(name) for name in raw]}
        if field != "units_after" and field != "source_columns" and isinstance(raw, str) and raw:
            return {"value": raw}
        return {"reason": PROVENANCE_UNDECLARED}

    provenance: dict[str, Any] = {
        "stage": entry.get("stage"),
        "source": entry.get("source"),
        "created_at": entry.get("created_at"),
        "source_columns": declared_value("source_columns"),
        "method": declared_value("method"),
        "units_after": declared_value("units_after"),
    }
    return provenance


def record_derived_units_after(
    session: Any, *, column: str, units_after: Any
) -> dict[str, Any]:
    """Явная декларация единиц после преобразования для УЖЕ
    зарегистрированной производной колонки (единицы знает операция,
    а не слой: слой не угадывает по значениям). Форма валидируется
    normalize_units_after; запись обновляется точечно."""
    normalized = normalize_units_after(units_after)
    registry = getattr(session, "derived_columns", None)
    if not isinstance(registry, dict) or str(column) not in registry:
        raise UnknownColumnError(
            f"Колонка {column!r} не числится в реестре производных -- "
            "декларация units_after не сохраняется"
        )
    registry[str(column)]["units_after"] = normalized
    touch = getattr(session, "touch", None)
    if callable(touch):
        touch()
    return dict(registry[str(column)]["units_after"])
