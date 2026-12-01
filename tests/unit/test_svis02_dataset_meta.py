# tests/unit/test_svis02_dataset_meta.py
"""SVIS-02 -- происхождение датасета, единицы и lifecycle метаданных
(upgrade_science_visual.md §6 SVIS-02, §5.1 «Датасет и происхождение»,
«Единицы»).

Точки изменения: upload_common, session/research stores, data-version/
promotion, существующие metadata UI. Критерий (DoD): file/db/demo,
restore, target-switch и derived-column сценарии; совпадение dataset
identity через source->freeze->print; в export нет DSN/SQL/локальных
путей; существующие миграции immutable (новых DDL нет).

Правила, фиксируемые сюитой:
  1. Происхождение file/db/demo честно: source_kind в DatasetInfo,
     безопасное описание источника (без DSN/путей -- паритет SP_V023);
     имя файла НЕ выдаётся за экономический/организационный
     первоисточник; restore сохраняет исходное происхождение из меты
     файлового слоя.
  2. Единицы и display names -- только из доверенного metadata-слоя
     (persisted, versioned, CAS, authority=analyst); неизвестное
     маркируется честной причиной; единицы НЕ угадываются по значениям.
  3. Provenance при предобработке: исходные колонки/метод/масштаб-
     единицы после преобразования фиксируются в реестре происхождения
     ЯВНО; история НЕ наследует безусловно свойства текущего датасета.
  4. Dataset identity совпадает через source->freeze: identity в момент
     сохранённого ответа == identity сессии; freeze переносит
     fingerprint/kind в refs durable-артефакта (payload v1 не меняется).
  5. Паритет-корпус tests/fixtures/scientific_dataset_meta: блоки
     датасета, построенные Python-слоем, валидны контрактом SVIS-01 в
     ОБОИХ рантаймах (unittest/Jest), мутации отвергаются одними кодами.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

FIXTURES = REPO / "tests" / "fixtures" / "scientific_dataset_meta"

from apps.api.session_store import (  # noqa: E402
    AnalysisSession,
    DatasetInfo,
    session_from_dict,
    session_to_dict,
)


def _make_session(
    columns: tuple[str, ...] = ("date", "sales"),
    *,
    dataset: DatasetInfo | None = None,
    run_id: str = "RUN-SVIS02",
) -> AnalysisSession:
    if columns == ("date", "sales"):
        df = pd.DataFrame(
            {
                "date": pd.date_range("2024-01-01", periods=6, freq="D"),
                "sales": [10.0, 12.0, 11.0, 13.0, 15.0, 14.0],
            }
        )
    else:
        df = pd.DataFrame({name: [1, 2, 3] for name in columns})
    session = AnalysisSession(session_id="svis02-session")
    session.set_dataset(
        dataset
        if dataset is not None
        else DatasetInfo(
            dataset_id="ds-1",
            name="sales_report.csv",
            rows=len(df),
            columns=len(df.columns),
            size_label="1.0 KB",
            dataset_fingerprint="f" * 64,
        ),
        df,
    )
    session.run_id = run_id
    return session


def _dataset(**overrides) -> DatasetInfo:
    base = dict(
        dataset_id="ds-1",
        name="sales_report.csv",
        rows=6,
        columns=2,
        size_label="1.0 KB",
        dataset_fingerprint="f" * 64,
    )
    base.update(overrides)
    return DatasetInfo(**base)


# ══════════════════════════════════════════════════════════════════════
# 1. Происхождение: source_kind и безопасные описания
# ══════════════════════════════════════════════════════════════════════


class TestSourceKind(unittest.TestCase):
    def test_normalize_source_kind_known_values(self):
        from apps.api.scientific_dataset_meta import normalize_source_kind

        for kind in ("file", "db", "demo"):
            self.assertEqual(normalize_source_kind(kind), kind)

    def test_normalize_source_kind_honest_unknown(self):
        from apps.api.scientific_dataset_meta import normalize_source_kind

        for value in ("", None, "api", "unknown", "FTP", 42):
            self.assertEqual(normalize_source_kind(value), "")

    def test_safe_source_descriptions_no_secrets(self):
        """Канонические описания источников не содержат DSN/SQL/путей."""
        from apps.api.scientific_dataset_meta import (
            is_safe_source_description,
            safe_source_description,
        )

        for kind in ("file", "db", "demo"):
            text = safe_source_description(kind)
            self.assertTrue(text, kind)
            self.assertTrue(is_safe_source_description(text), text)

    def test_is_safe_source_description_rejects_dsn_and_paths(self):
        """Паритет SP_V023: DSN/локальные пути/учётные данные отвергаются."""
        from apps.api.scientific_dataset_meta import is_safe_source_description

        unsafe = [
            "postgresql://user:pw@db.example.com/analytics",
            "mysql://root@10.0.0.3/prod",
            "SELECT * FROM sales",
            "C:\\Users\\analyst\\report.xlsx",
            "/home/analyst/data/report.csv",
            "/var/lib/data/x.parquet",
            "password=secret",
            "dsn=postgres://...",
        ]
        for text in unsafe:
            self.assertFalse(is_safe_source_description(text), text)
        self.assertTrue(is_safe_source_description("Загруженный аналитиком файл"))

    def test_registration_points_pass_source_kind(self):
        """Единая точка регистрации принимает source_kind (file/db-дорожки
        передают честные значения; проверка интеграции -- по сигнатуре)."""
        from apps.api.upload_common import register_uploaded_dataframe

        self.assertIn("source_kind", register_uploaded_dataframe.__code__.co_varnames)

    def test_dataset_info_carries_provenance_fields(self):
        info = _dataset(source_kind="file", source_description="Файл аналитика")
        self.assertEqual(info.source_kind, "file")
        self.assertEqual(info.source_description, "Файл аналитика")
        # Legacy-конструктор без новых полей -- честное пустое происхождение.
        legacy = DatasetInfo(
            dataset_id="ds-old", name="old.csv", rows=1, columns=1,
            size_label="1 B",
        )
        self.assertEqual(legacy.source_kind, "")
        self.assertEqual(legacy.source_description, "")


# ══════════════════════════════════════════════════════════════════════
# 2. Блок датасета pgv.scientific_presentation/1 из сессии
# ══════════════════════════════════════════════════════════════════════


class TestDatasetBlock(unittest.TestCase):
    def _block(self, **overrides):
        from apps.api.scientific_dataset_meta import build_dataset_block

        session = _make_session(dataset=_dataset(**overrides))
        return build_dataset_block(session)

    def test_block_file(self):
        block = self._block(source_kind="file")
        self.assertEqual(block["name"], "sales_report.csv")
        self.assertEqual(block["source_type"], "file")
        self.assertTrue(block["source_description"])
        self.assertNotIn("name_reason", block)
        self.assertNotIn("source_type_reason", block)
        # Имя файла не подменяет первоисточник: описание не повторяет имя.
        self.assertNotIn("sales_report", block["source_description"])

    def test_block_db(self):
        block = self._block(
            source_kind="db",
            name="robocorp: analytics",
            dataset_fingerprint="",
        )
        self.assertEqual(block["source_type"], "db")
        self.assertTrue(block["source_description"])

    def test_block_demo_is_synthetic(self):
        block = self._block(source_kind="demo", name="demo_sales.csv (демо-датасет)")
        self.assertEqual(block["source_type"], "demo")
        self.assertIs(block["synthetic"], True)

    def test_block_file_synthetic_not_declared(self):
        """Платформа не декларирует синтетику загруженного файла --
        честная причина, не ложное false."""
        block = self._block(source_kind="file")
        self.assertNotIn("synthetic", block)
        self.assertTrue(block.get("synthetic_reason"))

    def test_block_legacy_unknown(self):
        """Датасет без происхождения (старые сессии) -- честный
        legacy_unknown, не угаданный file."""
        block = self._block()
        self.assertNotIn("source_type", block)
        self.assertEqual(block["source_type_reason"], "legacy_unknown")
        self.assertNotIn("synthetic", block)
        self.assertEqual(block["synthetic_reason"], "legacy_unknown")

    def test_block_requires_dataset(self):
        from apps.api.scientific_dataset_meta import DatasetMetaError, build_dataset_block

        session = AnalysisSession(session_id="empty")
        with self.assertRaises(DatasetMetaError):
            build_dataset_block(session)

    def test_block_unsafe_description_rejected(self):
        from apps.api.scientific_dataset_meta import DatasetMetaError, build_dataset_block

        session = _make_session(
            dataset=_dataset(
                source_kind="file",
                source_description="postgresql://user:pw@db/x",
            )
        )
        with self.assertRaises(DatasetMetaError):
            build_dataset_block(session)

    def test_block_contract_conformance(self):
        """Блоки всех сценариев валидны контрактом SVIS-01 (Python-зеркало)."""
        from apps.api.scientific_dataset_meta import build_dataset_block
        from apps.api.scientific_presentation import validate_scientific_presentation

        scenarios = {
            "file": _dataset(source_kind="file"),
            "db": _dataset(source_kind="db", name="robocorp: analytics",
                           dataset_fingerprint=""),
            "demo": _dataset(source_kind="demo", name="demo_sales.csv (демо-датасет)"),
            "legacy": _dataset(),
        }
        for kind, dataset in scenarios.items():
            session = _make_session(dataset=dataset)
            block = build_dataset_block(session)
            presentation = _minimal_presentation(block)
            ok, violations = validate_scientific_presentation(presentation)
            self.assertTrue(ok, f"{kind}: {violations}")


# ══════════════════════════════════════════════════════════════════════
# 3. Dataset identity: source->freeze->print
# ══════════════════════════════════════════════════════════════════════


class TestDatasetIdentity(unittest.TestCase):
    def test_identity_block_fields(self):
        from apps.api.scientific_dataset_meta import dataset_identity_block

        session = _make_session(dataset=_dataset(source_kind="file"))
        session.data_revision = 3
        session.data_digest = "d" * 64
        identity = dataset_identity_block(session)
        self.assertEqual(identity["dataset_id"], "ds-1")
        self.assertEqual(identity["name"], "sales_report.csv")
        self.assertEqual(identity["source_kind"]["value"], "file")
        self.assertEqual(identity["dataset_fingerprint"]["value"], "f" * 64)
        self.assertEqual(identity["data_revision"], 3)
        self.assertEqual(identity["data_digest"], "d" * 64)

    def test_db_fingerprint_honest_reason(self):
        from apps.api.scientific_dataset_meta import dataset_identity_block

        session = _make_session(
            dataset=_dataset(source_kind="db", dataset_fingerprint="")
        )
        identity = dataset_identity_block(session)
        self.assertNotIn("value", identity["dataset_fingerprint"])
        self.assertEqual(
            identity["dataset_fingerprint"]["reason"], "source_without_file"
        )

    def test_legacy_fingerprint_honest_reason(self):
        from apps.api.scientific_dataset_meta import dataset_identity_block

        session = _make_session(dataset=_dataset(dataset_fingerprint=""))
        identity = dataset_identity_block(session)
        self.assertEqual(
            identity["dataset_fingerprint"]["reason"], "legacy_unknown"
        )

    def test_identity_survives_session_persistence(self):
        """F5/restore: identity переживает save->get (Redis-путь)."""
        from apps.api.scientific_dataset_meta import (
            dataset_identity_block,
            identity_mismatches,
        )

        session = _make_session(dataset=_dataset(source_kind="file"))
        from apps.api.scientific_dataset_meta import set_column_meta

        set_column_meta(session, column="sales", display_name="Продажи",
                        units="шт", actor="analyst")
        before = dataset_identity_block(session)
        restored = session_from_dict(session_to_dict(session))
        after = dataset_identity_block(restored)
        self.assertEqual(identity_mismatches(before, after), [])
        # Метаданные колонок тоже переживают персистенцию (урок F1).
        self.assertEqual(
            restored.column_metadata["sales"]["display_name"], "Продажи"
        )

    def test_identity_mismatch_detects_drift(self):
        from apps.api.scientific_dataset_meta import (
            dataset_identity_block,
            identity_mismatches,
        )

        before = dataset_identity_block(_make_session(dataset=_dataset(source_kind="file")))
        after_session = _make_session(
            dataset=_dataset(source_kind="file", name="renamed.csv")
        )
        after = dataset_identity_block(after_session)
        mismatches = identity_mismatches(before, after)
        self.assertEqual(mismatches, ["name"])

    def test_restore_keeps_source_provenance(self):
        """Run-restore: происхождение восстанавливается из меты файлового
        слоя; fingerprint/name/source_kind совпадают с исходной сессией."""
        from apps.api.scientific_dataset_meta import (
            dataset_identity_block,
            identity_mismatches,
            resolve_restore_source_kind,
        )

        original = _make_session(dataset=_dataset(source_kind="file"))
        meta = {"source": "upload", "name": "sales_report.csv"}
        kind = resolve_restore_source_kind(meta)
        self.assertEqual(kind, "file")
        restored = _make_session(
            dataset=_dataset(
                source_kind=kind,
                source_description="Загруженный аналитиком файл данных",
            )
        )
        fields = ("name", "source_kind", "dataset_fingerprint")
        self.assertEqual(
            identity_mismatches(
                dataset_identity_block(original),
                dataset_identity_block(restored),
                fields=fields,
            ),
            [],
        )

    def test_resolve_restore_source_kind_map(self):
        from apps.api.scientific_dataset_meta import resolve_restore_source_kind

        self.assertEqual(resolve_restore_source_kind({"source": "upload"}), "file")
        self.assertEqual(
            resolve_restore_source_kind({"source": "builtin_demo"}), "demo"
        )
        self.assertEqual(resolve_restore_source_kind({"source": "????"}), "")
        self.assertEqual(resolve_restore_source_kind(None), "")
        self.assertEqual(resolve_restore_source_kind({}), "")

    def test_demo_restore_keeps_synthetic_mark(self):
        from apps.api.scientific_dataset_meta import (
            build_dataset_block,
            resolve_restore_source_kind,
        )

        kind = resolve_restore_source_kind({"source": "builtin_demo"})
        session = _make_session(
            dataset=_dataset(source_kind=kind, name="demo_sales.csv (демо-датасет)")
        )
        block = build_dataset_block(session)
        self.assertEqual(block["source_type"], "demo")
        self.assertIs(block["synthetic"], True)


# ══════════════════════════════════════════════════════════════════════
# 4. Доверенный слой единиц и display names: persisted, CAS, authority
# ══════════════════════════════════════════════════════════════════════


class TestColumnMetadata(unittest.TestCase):
    def _set(self, session, column, **kwargs):
        from apps.api.scientific_dataset_meta import set_column_meta

        return set_column_meta(session, column=column, **kwargs)

    def test_set_and_get_record(self):
        from apps.api.scientific_dataset_meta import get_column_meta

        session = _make_session()
        record = self._set(
            session, "sales", display_name="Продажи, штук", units="шт",
            actor="pseudonym-1",
        )
        self.assertEqual(record["display_name"], "Продажи, штук")
        self.assertEqual(record["units"], "шт")
        self.assertEqual(record["authority"], "analyst")
        self.assertEqual(record["version"], 1)
        self.assertTrue(record["updated_at"])
        self.assertEqual(record["updated_by"], "pseudonym-1")
        stored = get_column_meta(session, "sales")
        self.assertEqual(stored, record)

    def test_cas_version_conflict_and_success(self):
        from apps.api.scientific_dataset_meta import (
            ColumnMetadataConflict,
            get_column_meta,
        )

        session = _make_session()
        self._set(session, "sales", display_name="Продажи", actor="a")
        with self.assertRaises(ColumnMetadataConflict):
            self._set(session, "sales", display_name="Другое", actor="b",
                      expected_version=99)
        # Верный expected_version -- обновление, версия растёт.
        record = self._set(session, "sales", display_name="Другое", actor="b",
                           expected_version=1)
        self.assertEqual(record["version"], 2)
        self.assertEqual(get_column_meta(session, "sales")["display_name"], "Другое")

    def test_cas_conflict_keeps_previous_record(self):
        from apps.api.scientific_dataset_meta import (
            ColumnMetadataConflict,
            get_column_meta,
        )

        session = _make_session()
        self._set(session, "sales", display_name="Продажи", actor="a")
        with self.assertRaises(ColumnMetadataConflict):
            self._set(session, "sales", display_name="Другое", actor="b",
                      expected_version=99)
        self.assertEqual(get_column_meta(session, "sales")["display_name"], "Продажи")

    def test_unknown_column_rejected(self):
        from apps.api.scientific_dataset_meta import UnknownColumnError

        session = _make_session()
        with self.assertRaises(UnknownColumnError):
            self._set(session, "nope", display_name="X", actor="a")

    def test_empty_description_rejected(self):
        session = _make_session()
        with self.assertRaises(ValueError):
            self._set(session, "sales", actor="a")

    def test_units_not_guessed_from_values(self):
        """Слой не заполняет единицы по значениям колонки: до явного
        описания -- честная причина, не выдуманная единица."""
        from apps.api.scientific_dataset_meta import column_units

        session = _make_session()
        self.assertEqual(
            column_units(session, "sales"), {"value": None, "reason": "unknown"}
        )
        self._set(session, "sales", display_name="Продажи", actor="a")
        self.assertEqual(
            column_units(session, "sales"), {"value": None, "reason": "unknown"}
        )
        self._set(session, "sales", units="шт", actor="a")
        self.assertEqual(column_units(session, "sales"), {"value": "шт", "reason": None})

    def test_column_units_sp_reason_tokens(self):
        """Причины column_units -- из закрытого набора SVIS-01."""
        from apps.api.scientific_dataset_meta import column_units
        from apps.api.scientific_presentation import SP_UNIT_REASON_TOKENS

        session = _make_session(dataset=_dataset(dataset_fingerprint=""))
        reason = column_units(session, "sales")["reason"]
        self.assertIn(reason, SP_UNIT_REASON_TOKENS)

    def test_column_meta_block_marks_known_only(self):
        from apps.api.scientific_dataset_meta import column_meta_block

        session = _make_session()
        self._set(session, "sales", display_name="Продажи", units="шт", actor="a")
        block = column_meta_block(session)
        self.assertEqual(
            block["sales"],
            {"display_name": {"value": "Продажи"}, "units": {"value": "шт"}},
        )
        # Колонка без описания в блок не попадает (честное отсутствие),
        # а column_units для неё даёт причину.
        self.assertNotIn("date", block)
        self.assertEqual(column_meta_block(session)["sales"]["units"]["value"], "шт")

    def test_set_dataset_resets_metadata(self):
        """Новый датасет = новая вселенная метаданных (target-switch/новая
        загрузка): старые описания не переносятся молча."""
        from apps.api.scientific_dataset_meta import get_column_meta

        session = _make_session()
        self._set(session, "sales", display_name="Продажи", actor="a")
        session.set_dataset(
            _dataset(dataset_id="ds-2", name="other.csv"), session.dataframe
        )
        self.assertIsNone(get_column_meta(session, "sales"))

    def test_metadata_survives_session_persistence(self):
        session = _make_session()
        self._set(session, "sales", display_name="Продажи", units="шт", actor="a")
        restored = session_from_dict(session_to_dict(session))
        record = restored.column_metadata["sales"]
        self.assertEqual(record["version"], 1)
        self.assertEqual(record["units"], "шт")

    def test_metadata_isolated_per_column(self):
        session = _make_session()
        self._set(session, "sales", units="шт", actor="a")
        self._set(session, "date", display_name="Дата", actor="a")
        self.assertEqual(session.column_metadata["sales"]["units"], "шт")
        self.assertNotIn("units", session.column_metadata["date"])


# ══════════════════════════════════════════════════════════════════════
# 5. Provenance при предобработке: исходные колонки/метод/единицы после
# ══════════════════════════════════════════════════════════════════════


class TestDerivedProvenance(unittest.TestCase):
    def _register(self, session, **kwargs):
        from apps.api.column_origin import register_derived_columns

        return register_derived_columns(
            session,
            before_columns=["date", "sales"],
            stage="preprocessing",
            source="smoothing:ma_3:sales",
            **kwargs,
        )

    def test_register_enriched_entry_fields(self):
        session = _make_session(columns=("date", "sales", "sales_ma"))
        added = self._register(
            session,
            source_columns=["sales"],
            method="moving_average(3)",
            units_after={"value": "шт"},
        )
        self.assertEqual(added, ["sales_ma"])
        entry = session.derived_columns["sales_ma"]
        self.assertEqual(entry["stage"], "preprocessing")
        self.assertEqual(entry["source_columns"], ["sales"])
        self.assertEqual(entry["method"], "moving_average(3)")
        self.assertEqual(entry["units_after"], {"value": "шт"})
        self.assertIn("created_at", entry)

    def test_units_after_not_inherited_from_dataset(self):
        """История не наследует безусловно свойства текущего датасета:
        даже при известных единицах источника производная запись без
        явного units_after -- честное not_declared."""
        from apps.api.scientific_dataset_meta import derived_provenance

        session = _make_session(columns=("date", "sales", "sales_ma"))
        from apps.api.scientific_dataset_meta import set_column_meta

        set_column_meta(session, column="sales", units="шт", actor="a")
        self._register(session, source_columns=["sales"], method="ma(3)")
        prov = derived_provenance(session, "sales_ma")
        self.assertEqual(prov["units_after"], {"reason": "not_declared"})

    def test_legacy_entry_honest_reasons(self):
        """Запись старого образца {stage, source, created_at} читается с
        честными причинами; форма не ломается."""
        from apps.api.scientific_dataset_meta import derived_provenance

        session = _make_session(columns=("date", "sales", "sales_ma"))
        session.derived_columns["sales_ma"] = {
            "stage": "preprocessing",
            "source": "smoothing:ma_3:sales",
            "created_at": "2026-01-01T00:00:00+00:00",
        }
        prov = derived_provenance(session, "sales_ma")
        self.assertEqual(prov["source_columns"], {"reason": "not_declared"})
        self.assertEqual(prov["method"], {"reason": "not_declared"})
        self.assertEqual(prov["units_after"], {"reason": "not_declared"})
        self.assertEqual(prov["stage"], "preprocessing")

    def test_derived_provenance_not_derived_column(self):
        from apps.api.scientific_dataset_meta import derived_provenance

        session = _make_session()
        self.assertIsNone(derived_provenance(session, "date"))

    def test_record_derived_units_after_explicit(self):
        from apps.api.scientific_dataset_meta import (
            derived_provenance,
            record_derived_units_after,
        )

        session = _make_session(columns=("date", "sales", "sales_ma"))
        self._register(session)
        record_derived_units_after(session, column="sales_ma",
                                   units_after={"value": "dimensionless"})
        self.assertEqual(
            derived_provenance(session, "sales_ma")["units_after"],
            {"value": "dimensionless"},
        )

    def test_record_derived_units_after_validates_shape(self):
        from apps.api.scientific_dataset_meta import (
            DatasetMetaError,
            record_derived_units_after,
        )

        session = _make_session(columns=("date", "sales", "sales_ma"))
        self._register(session)
        for bad in (
            {"value": "", "reason": None},
            {"value": "шт", "reason": "unknown"},
            {"value": "шт", "reason": None, "note": "extra"},
            {"reason": "made_up_reason"},
            "шт",
            {},
        ):
            with self.assertRaises(DatasetMetaError):
                record_derived_units_after(session, column="sales_ma", units_after=bad)
        # Одиночное значение без reason-ключа -- валидная XOR-форма.
        ok = record_derived_units_after(session, column="sales_ma", units_after={"value": "шт"})
        self.assertEqual(ok, {"value": "шт"})

    def test_record_derived_units_after_sp_reason_tokens(self):
        from apps.api.scientific_dataset_meta import record_derived_units_after
        from apps.api.scientific_presentation import SP_UNIT_REASON_TOKENS

        session = _make_session(columns=("date", "sales", "sales_ma"))
        self._register(session)
        record_derived_units_after(
            session, column="sales_ma", units_after={"reason": "producer_not_reported"}
        )
        self.assertEqual(
            session.derived_columns["sales_ma"]["units_after"],
            {"reason": "producer_not_reported"},
        )
        self.assertIn("producer_not_reported", SP_UNIT_REASON_TOKENS)

    def test_derived_enrichment_survives_persistence(self):
        session = _make_session(columns=("date", "sales", "sales_ma"))
        self._register(
            session,
            source_columns=["sales"],
            method="ma(3)",
            units_after={"value": "шт"},
        )
        restored = session_from_dict(session_to_dict(session))
        self.assertEqual(
            restored.derived_columns["sales_ma"]["units_after"], {"value": "шт"}
        )

    def test_register_without_enrichment_keeps_legacy_shape(self):
        """21 существующая точка вызова (session.py) не меняются: без
        enrichment-аргументов запись остаётся в прежней форме."""
        from apps.api.column_origin import register_derived_columns

        session = _make_session(columns=("date", "sales", "sales_flag"))
        register_derived_columns(
            session,
            before_columns=["date", "sales"],
            stage="validation",
            source="format_correction:strict:sales",
        )
        entry = session.derived_columns["sales_flag"]
        self.assertEqual(sorted(entry.keys()), ["created_at", "source", "stage"])


# ══════════════════════════════════════════════════════════════════════
# 6. Identity в момент сохранённого ответа и freeze-refs
# ══════════════════════════════════════════════════════════════════════

_RUN_ENV_KEYS = (
    "CISSTAT_DATA_DIR",
    "DATABASE_URL",
    "CISSTAT_RUNS_BACKEND",
    "CISSTAT_IDENTITY_MODE",
    "CISSTAT_API_KEYS",
    "CISSTAT_ARTIFACTS_BACKEND",
)


class TestFreezeIdentity(unittest.TestCase):
    def setUp(self):
        from apps.api import artifact_store, research_runs
        from apps.api.session_store import reset_session_store_for_testing

        self._tmp = tempfile.TemporaryDirectory()
        self._env_backup = {key: os.environ.get(key) for key in _RUN_ENV_KEYS}
        os.environ["CISSTAT_DATA_DIR"] = str(Path(self._tmp.name) / "data")
        for key in _RUN_ENV_KEYS:
            if key != "CISSTAT_DATA_DIR":
                os.environ.pop(key, None)
        research_runs.reset_research_run_store_for_testing()
        artifact_store.reset_artifact_registry_for_testing()
        artifact_store.reset_artifact_object_store_for_testing()
        reset_session_store_for_testing()

    def tearDown(self):
        from apps.api import artifact_store, research_runs
        from apps.api.session_store import reset_session_store_for_testing

        research_runs.reset_research_run_store_for_testing()
        artifact_store.reset_artifact_registry_for_testing()
        artifact_store.reset_artifact_object_store_for_testing()
        reset_session_store_for_testing()
        for key, value in self._env_backup.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self._tmp.cleanup()

    def _seed_run(self, run_id="RUN-SVIS02"):
        from apps.api.identity import DEFAULT_TENANT_ID, SubjectRef
        from apps.api.research_runs import ResearchRun, get_research_run_store

        run = ResearchRun(
            run_id=run_id,
            session_id="svis02-session",
            dataset_fingerprint="f" * 64,
            dataset_name="sales_report.csv",
            target_column="sales",
            owner_subject=SubjectRef.from_session("svis02-session").subject_id,
            tenant_id=DEFAULT_TENANT_ID,
            ownership="bound",
        )
        get_research_run_store().upsert_run(run)
        return run

    def _sync_run_to_session(self, session) -> None:
        """Зеркалирование контекста сессии в run (тот же контракт, что у
        record_run_event) -- CAS экспорта сверяет сохранённый контекст с
        текущим durable-состоянием запуска (паттерн test_pgv03)."""
        from dataclasses import replace as dc_replace

        from apps.api.research_runs import get_research_run_store

        run = get_research_run_store().get_run(session.run_id)
        self.assertIsNotNone(run)
        get_research_run_store().upsert_run(
            dc_replace(
                run,
                context_id=session.current_context_id(),
                data_revision=session.data_revision,
            )
        )

    def _owner_subject(self):
        from apps.api.identity import SubjectRef

        return SubjectRef.from_session("svis02-session")

    def test_saved_response_carries_dataset_identity(self):
        """Момент источника: сохранённый ответ несёт identity сессии
        (совпадение source->freeze, шаг 1)."""
        from apps.api.scientific_dataset_meta import dataset_identity_block
        from apps.api.visual_producers import (
            get_saved_visual_response,
            reset_visual_response_cache_for_testing,
            save_visual_response,
        )

        reset_visual_response_cache_for_testing()
        self._seed_run()
        session = _make_session(dataset=_dataset(source_kind="file"))
        ref = save_visual_response(
            session,
            response={"columns_info": []},
            view_ids=("upload.overview.tech_table",),
        )
        self.assertTrue(ref)
        entry = get_saved_visual_response("RUN-SVIS02", ref)
        self.assertIsNotNone(entry)
        self.assertEqual(entry.dataset_identity, dataset_identity_block(session))

    def test_saved_response_without_dataset_skipped(self):
        from apps.api.visual_producers import (
            reset_visual_response_cache_for_testing,
            save_visual_response,
        )

        reset_visual_response_cache_for_testing()
        self._seed_run()
        session = AnalysisSession(session_id="no-dataset")
        session.run_id = "RUN-SVIS02"
        self.assertIsNone(save_visual_response(session, response={}, view_ids=()))

    def test_freeze_saved_visual_puts_identity_into_refs(self):
        """Момент freeze: fingerprint/source_kind переносятся в refs
        durable-артефакта; payload VisualResult/1 не меняется."""
        from apps.api.print_schema import validate_visual_result
        from apps.api.visual_producers import (
            freeze_saved_visual,
            reset_visual_response_cache_for_testing,
            save_visual_response,
        )

        reset_visual_response_cache_for_testing()
        self._seed_run()
        session = _make_session(dataset=_dataset(source_kind="file"))
        session.data_revision = 4
        session.data_digest = "d" * 64
        self._sync_run_to_session(session)
        ref = save_visual_response(
            session,
            response={"columns_info": []},
            params={"selected_column": "sales"},
            view_ids=("upload.overview.tech_table",),
            computed_at="2026-12-01T09:00:00+00:00",
        )
        artifact = freeze_saved_visual(
            "RUN-SVIS02",
            self._owner_subject(),
            view_id="upload.overview.tech_table",
            result_ref=ref,
            session_id="svis02-session",
        )
        self.assertEqual(artifact.kind, "visual_result")
        self.assertEqual(artifact.refs.get("dataset_fingerprint"), "f" * 64)
        self.assertEqual(artifact.refs.get("dataset_source_kind"), "file")
        # Wire v1 не расширяется: у payload нет dataset-поля.
        from apps.api.artifact_store import get_artifact_object_store

        payload = json.loads(
            get_artifact_object_store()
            .read_bytes(artifact.storage_key)
            .decode("utf-8")
        )
        self.assertNotIn("dataset", payload)
        self.assertFalse(validate_visual_result(payload))

    def test_freeze_without_cached_identity_keeps_refs_clean(self):
        """Артефакт без identity в кэше (legacy-сценарий) не получает
        выдуманных refs: ключи отсутствуют, а не заполняются заглушками."""
        from apps.api.visual_producers import freeze_visual_from_response

        self._seed_run()
        artifact = freeze_visual_from_response(
            "RUN-SVIS02",
            self._owner_subject(),
            view_id="upload.overview.tech_table",
            response={"columns_info": []},
            session_id="svis02-session",
            computed_at="2026-12-01T09:00:00+00:00",
        )
        self.assertNotIn("dataset_fingerprint", artifact.refs)
        self.assertNotIn("dataset_source_kind", artifact.refs)


# ══════════════════════════════════════════════════════════════════════
# 7. Паритет-корпус: блоки SVIS-02 валидны контрактом SVIS-01 в Python
# ══════════════════════════════════════════════════════════════════════


class TestParityCorpus(unittest.TestCase):
    def setUp(self):
        if not FIXTURES.is_dir():
            self.skipTest("фикстуры SVIS-02 ещё не сгенерированы (RED-этап)")

    def test_fixtures_exist(self):
        expected = {
            "expected.json",
            "valid_file.json",
            "valid_db.json",
            "valid_demo.json",
            "valid_legacy.json",
        }
        present = {p.name for p in FIXTURES.iterdir()}
        self.assertTrue(expected <= present, sorted(expected - present))

    def test_valid_fixtures_accepted_by_python_mirror(self):
        from apps.api.scientific_presentation import validate_scientific_presentation

        manifest = json.loads((FIXTURES / "expected.json").read_text(encoding="utf-8"))
        for name in manifest["valid"]:
            presentation = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
            ok, violations = validate_scientific_presentation(presentation)
            self.assertTrue(ok, f"{name}: {violations}")

    def test_invalid_fixtures_rejected_with_expected_codes(self):
        from apps.api.scientific_presentation import validate_scientific_presentation

        manifest = json.loads((FIXTURES / "expected.json").read_text(encoding="utf-8"))
        for name, codes in manifest["invalid"].items():
            presentation = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
            ok, violations = validate_scientific_presentation(presentation)
            self.assertFalse(ok, name)
            got = {v["code"] for v in violations}
            self.assertTrue(
                set(codes) <= got,
                f"{name}: ожидались {sorted(codes)}, получены {sorted(got)}",
            )

    def test_builder_output_matches_fixtures(self):
        """Снимок: блоки, построенные слоем SVIS-02, == фикстуры (детерминизм)."""
        from apps.api.scientific_dataset_meta import build_dataset_block

        scenarios = {
            "valid_file.json": _dataset(source_kind="file"),
            "valid_db.json": _dataset(
                source_kind="db", name="robocorp: analytics", dataset_fingerprint=""
            ),
            "valid_demo.json": _dataset(
                source_kind="demo", name="demo_sales.csv (демо-датасет)"
            ),
            "valid_legacy.json": _dataset(),
        }
        for name, dataset in scenarios.items():
            session = _make_session(dataset=dataset)
            block = build_dataset_block(session)
            fixture = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
            self.assertEqual(fixture["dataset"], block, name)


def _minimal_presentation(dataset_block: dict) -> dict:
    """Минимальная валидная презентация kind=table с подставленным блоком
    датасета (для contract-conformance тестов; форма повторяет
    tests/fixtures/scientific_presentation/valid_table_basic.json)."""
    return {
        "schema_version": "pgv.scientific_presentation/1",
        "kind": "table",
        "platform_notice": {
            "version": "platform_notice/1",
            "text": (
                "Исследование проводится на платформе CISStat DataTime Lab. "
                "Лаборатория предоставляет инструментарий - единое аналитическое "
                "пространство для исследования временных рядов. Результат зависит "
                "от последовательности используемых аналитиком методов и алгоритмов "
                "исследования"
            ),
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


if __name__ == "__main__":
    unittest.main()
