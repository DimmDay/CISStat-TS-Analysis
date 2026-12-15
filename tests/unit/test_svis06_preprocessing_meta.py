# tests/unit/test_svis06_preprocessing_meta.py
"""SVIS-06 -- Источники «Валидация» и «Предобработка»
(upgrade_science_visual.md §6 SVIS-06).

Фиксируется (DoD «шкала на экране подписана», «before/after не меняет
выборку незаметно», «оси, спектральные единицы/частоты, окна и
исключения по фактическому результату»):

1. ``scientific_preprocessing_meta.transformed_units_decl`` -- честная
   декларация единиц оси «после преобразования» стабилизации дисперсии
   (XOR {value}|{reason}, закрытый набор причин SP_UNIT_REASON_TOKENS
   SVIS-01): степенные/логарифмические преобразования НЕ наследуют
   исходные единицы (reason="not_applicable"), отсутствие
   преобразования -- None (ось остаётся в исходных единицах).
2. ``scaled_units_decl`` -- нормированные значения безразмерны
   (reason="dimensionless"); неизвестный метод -- fail-closed
   ValueError, без выдуманных единиц.
3. ``frequency_units_decl``/``period_units_decl`` -- единицы частоты и
   периода спектральных осей из ФАКТИЧЕСКОГО результата (pandas
   frequency-алиас профиля / порядок строк), а не из значений:
   распознанный алиас -> «цикл/<шаг>» и родительный падеж шага;
   row_order -> «цикл/наблюдение» / «наблюдений»; нераспознанный
   алиас/отсутствие -- честное {"value": None, "reason": "unknown"}.
4. Декларации проходят валидатор контракта SVIS-01 (единицы XOR,
   reason в закрытом наборе) -- метаданные экрана и будущей печати
   совместимы с pgv.scientific_presentation/1.
5. Роуты не затронуты: HTTP-аддитивность проверяется в
   tests/api/test_svis06_units_http.py.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


class TransformedUnitsDeclaration(unittest.TestCase):
    """Ось «после преобразования» стабилизации дисперсии: исходные
    единицы НЕ наследуются безусловно (правило SVIS-02 «история не
    наследует безусловно свойства текущего датасета»)."""

    def setUp(self) -> None:
        from apps.api.scientific_preprocessing_meta import transformed_units_decl

        self.transformed_units_decl = transformed_units_decl

    def test_power_transforms_deny_original_units(self):
        for method in ("box_cox", "yeo_johnson", "log", "log1p", "sqrt"):
            with self.subTest(method=method):
                declaration = self.transformed_units_decl(method)
                self.assertEqual(
                    declaration,
                    {"value": None, "reason": "not_applicable"},
                    "степенное/логарифмическое преобразование не сохраняет исходные единицы",
                )

    def test_no_transform_returns_none(self):
        self.assertIsNone(self.transformed_units_decl(None))

    def test_unknown_method_fail_closed(self):
        with self.assertRaises(ValueError):
            self.transformed_units_decl("cube_root")

    def test_declaration_passes_svis01_validator(self):
        from apps.api.scientific_preprocessing_meta import validate_units_decl

        for method in ("box_cox", "yeo_johnson", "log", "log1p", "sqrt"):
            declaration = self.transformed_units_decl(method)
            problems = validate_units_decl(declaration)
            self.assertEqual(problems, [], f"{method}: декларация нарушает контракт SVIS-01")


class ScaledUnitsDeclaration(unittest.TestCase):
    """Масштабирование: нормированные значения безразмерны -- известный
    факт метода, не выдумка; неизвестный метод -- fail-closed."""

    def setUp(self) -> None:
        from apps.api.scientific_preprocessing_meta import scaled_units_decl

        self.scaled_units_decl = scaled_units_decl

    def test_normalization_methods_are_dimensionless(self):
        for method in ("standard", "zscore", "minmax", "robust", "maxabs", "quantile"):
            with self.subTest(method=method):
                self.assertEqual(
                    self.scaled_units_decl(method),
                    {"value": None, "reason": "dimensionless"},
                )

    def test_unknown_method_fail_closed(self):
        with self.assertRaises(ValueError):
            self.scaled_units_decl("log10")

    def test_declaration_passes_svis01_validator(self):
        from apps.api.scientific_preprocessing_meta import validate_units_decl

        for method in ("standard", "minmax", "robust", "maxabs", "quantile"):
            problems = validate_units_decl(self.scaled_units_decl(method))
            self.assertEqual(problems, [], f"{method}: декларация нарушает контракт SVIS-01")


class FrequencyUnitsDeclaration(unittest.TestCase):
    """Единицы частоты/периода спектральных осей -- из фактического
    результата (frequency-алиас/order_source), не из значений."""

    def setUp(self) -> None:
        from apps.api.scientific_preprocessing_meta import (
            frequency_units_decl,
            period_units_decl,
        )

        self.frequency_units_decl = frequency_units_decl
        self.period_units_decl = period_units_decl

    def test_row_order_uses_observation_step(self):
        self.assertEqual(
            self.frequency_units_decl(None, "row_order"),
            {"value": "цикл/наблюдение", "reason": None},
        )
        self.assertEqual(
            self.period_units_decl(None, "row_order"),
            {"value": "наблюдений", "reason": None},
        )

    def test_daily_frequency_recognized(self):
        for alias in ("D", "d", "D-(anchor)"):
            with self.subTest(alias=alias):
                self.assertEqual(
                    self.frequency_units_decl(alias, "time_column"),
                    {"value": "цикл/день", "reason": None},
                )
                self.assertEqual(
                    self.period_units_decl(alias, "time_column"),
                    {"value": "дней", "reason": None},
                )

    def test_common_aliases_recognized(self):
        expected = {
            "H": "цикл/час",
            "h": "цикл/час",
            "T": "цикл/минута",
            "min": "цикл/минута",
            "S": "цикл/секунда",
            "s": "цикл/секунда",
            "W": "цикл/неделя",
            "W-SUN": "цикл/неделя",
            "M": "цикл/месяц",
            "MS": "цикл/месяц",
            "Q": "цикл/квартал",
            "QE-DEC": "цикл/квартал",
            "Y": "цикл/год",
            "YS-JAN": "цикл/год",
            "A": "цикл/год",
            "AS": "цикл/год",
        }
        for alias, expected_value in expected.items():
            with self.subTest(alias=alias):
                self.assertEqual(
                    self.frequency_units_decl(alias, "time_column"),
                    {"value": expected_value, "reason": None},
                )

    def test_period_genitive_for_common_aliases(self):
        expected = {
            "H": "часов",
            "min": "минут",
            "W-SUN": "недель",
            "MS": "месяцев",
            "QE-DEC": "кварталов",
            "YS-JAN": "лет",
            "D": "дней",
        }
        for alias, expected_value in expected.items():
            with self.subTest(alias=alias):
                self.assertEqual(
                    self.period_units_decl(alias, "time_column"),
                    {"value": expected_value, "reason": None},
                )

    def test_minute_month_disambiguation_is_case_sensitive(self):
        self.assertEqual(
            self.frequency_units_decl("min", "time_column")["value"],
            "цикл/минута",
        )
        self.assertEqual(
            self.frequency_units_decl("M", "time_column")["value"],
            "цикл/месяц",
        )

    def test_unrecognized_alias_honest_unknown(self):
        for alias in ("bogus", "C", "SM", "5T", ""):
            with self.subTest(alias=alias):
                self.assertEqual(
                    self.frequency_units_decl(alias, "time_column"),
                    {"value": None, "reason": "unknown"},
                )
                self.assertEqual(
                    self.period_units_decl(alias, "time_column"),
                    {"value": None, "reason": "unknown"},
                )

    def test_none_frequency_with_time_column_honest_unknown(self):
        self.assertEqual(
            self.frequency_units_decl(None, "time_column"),
            {"value": None, "reason": "unknown"},
        )
        self.assertEqual(
            self.period_units_decl(None, "time_column"),
            {"value": None, "reason": "unknown"},
        )

    def test_unknown_order_source_fail_closed(self):
        with self.assertRaises(ValueError):
            self.frequency_units_decl("D", "entity_order")

    def test_declarations_pass_svis01_validator(self):
        from apps.api.scientific_preprocessing_meta import (
            frequency_axis_facts,
            validate_units_decl,
        )

        for frequency in (None, "D", "W-SUN", "MS", "min", "bogus"):
            for order_source in ("time_column", "row_order"):
                facts = frequency_axis_facts(frequency, order_source)
                for key in ("frequency_units", "period_units"):
                    problems = validate_units_decl(facts[key])
                    self.assertEqual(
                        problems,
                        [],
                        f"{frequency}/{order_source}/{key}: контракт SVIS-01 нарушен",
                    )


class ValidationCheckPrintTables(unittest.TestCase):
    """Дефект печати «Валидации» (UI-приёмка 14.12.2026): frozen срез
    `{check_id, status, ..., items}` не нёс канонической табличной
    формы -> `missing_section_content` -> «Не удалось создать PNG»
    (все 9 html_table-видов вкладки). Срез обязан нести {columns, rows,
    column_specs} из показанного результата: матрица типов -- из
    type_profile (экранная матрица), обзоры -- из items; сводка
    проверки -- notes; прежние ключи сохранены."""

    @staticmethod
    def _data_types_response() -> dict:
        return {
            "is_valid": True,
            "rules_source": "system",
            "validation_template_id": "system",
            "column": None,
            "total_rows": 9,
            "total_columns": 2,
            "type_validation_mode": "schema",
            "type_profile": [
                {"name": "value", "dtype": "float64", "type_icon": "numeric",
                 "non_null": 9, "nulls": 0, "unique": 9,
                 "expected_type": "numeric", "validation_status": "matched",
                 "violations": 0},
                {"name": "date", "dtype": "datetime64[ns]", "type_icon": "datetime",
                 "non_null": 9, "nulls": 0, "unique": 9,
                 "expected_type": "datetime", "validation_status": "matched",
                 "violations": 0},
                {"name": "note", "dtype": "object", "type_icon": "text",
                 "non_null": 8, "nulls": 1, "unique": 8,
                 "expected_type": None, "validation_status": "profile",
                 "violations": None},
            ],
            "checks": {"data_types": {
                "status": "done", "count": 0, "items": [], "scope": "dataset",
                "rule_source": "default", "mode": "auto", "error": None,
            }},
        }

    def test_data_types_matrix_mirrors_shown_profile(self):
        from apps.api.visual_producers import (
            ADAPTER_SPECS,
            _validation_check_data,
        )

        data = _validation_check_data(self._data_types_response(), "data_types")
        # прежние ключи среза сохранены
        self.assertEqual(data["status"], "done")
        self.assertEqual(data["mode"], "auto")
        self.assertEqual(data["items"], [])
        # каноническая табличная форма из показанной матрицы экрана
        self.assertEqual(
            data["columns"],
            ["name", "dtype", "expected_type", "validation_status", "violations"],
        )
        self.assertEqual(
            [spec["id"] for spec in data["column_specs"]], data["columns"]
        )
        labels = [spec["label"] for spec in data["column_specs"]]
        self.assertEqual(
            labels, ["Колонка", "dtype", "Ожидаемый тип", "Статус", "Нарушения"]
        )
        self.assertEqual(
            data["rows"],
            [
                {"name": "value", "dtype": "float64", "expected_type": "numeric",
                 "validation_status": "Соответствует", "violations": 0},
                {"name": "date", "dtype": "datetime64[ns]",
                 "expected_type": "datetime",
                 "validation_status": "Соответствует", "violations": 0},
                {"name": "note", "dtype": "object", "expected_type": None,
                 "validation_status": "Профиль", "violations": None},
            ],
        )
        self.assertEqual(data["row_count"], 3)
        numeric = next(
            spec for spec in data["column_specs"] if spec["id"] == "violations"
        )
        self.assertEqual(numeric["type"], "number")
        self.assertEqual(numeric["units"], {"value": "dimensionless", "reason": None})
        # сводка проверки печатается notes из фактического состояния
        notes = "\n".join(data["notes"])
        self.assertIn("Статус проверки: пройдена", notes)
        self.assertIn("весь датасет", notes)
        self.assertIn("авто", notes)
        self.assertIn("системный вывод", notes)

    def test_overview_table_comes_from_items(self):
        from apps.api.visual_producers import _validation_check_data

        response = {
            "checks": {"ranges": {
                "status": "warning", "count": 3,
                "items": [{"label": "value", "count": 2},
                          {"label": "price", "count": 1}],
                "scope": "column", "rule_source": "session", "mode": "enabled",
                "error": None,
            }},
        }
        data = _validation_check_data(response, "ranges")
        self.assertEqual(data["columns"], ["label", "count"])
        self.assertEqual(
            data["rows"],
            [{"label": "value", "count": 2}, {"label": "price", "count": 1}],
        )
        self.assertEqual(data["row_count"], 2)
        labels = [spec["label"] for spec in data["column_specs"]]
        self.assertEqual(labels, ["Показатель", "Число нарушений"])
        notes = "\n".join(data["notes"])
        self.assertIn("есть нарушения", notes)
        self.assertIn("Нарушений: 3", notes)
        self.assertIn("выбранная колонка", notes)

    def test_skipped_and_error_states_are_reported(self):
        from apps.api.visual_producers import _validation_check_data

        response = {"checks": {"referential": {
            "status": "skipped", "count": None, "items": [], "scope": "dataset",
            "rule_source": "not_applicable", "mode": "auto", "error": None,
            "status_reason": "not_required",
        }}}
        data = _validation_check_data(response, "referential")
        notes = "\n".join(data["notes"])
        self.assertIn("пропущена", notes)
        # нет выдуманного «Нарушений: None»
        self.assertNotIn("Нарушений", notes)
        error_response = {"checks": {"uniqueness": {
            "status": "pending", "count": None, "items": [], "scope": "dataset",
            "rule_source": "not_applicable", "mode": "enabled",
            "error": "boom",
        }}}
        data = _validation_check_data(error_response, "uniqueness")
        self.assertIn("boom", "\n".join(data["notes"]))


class PairedSampleFacts(unittest.TestCase):
    """DoD «before/after не меняет выборку незаметно»: факт парной
    выборки стабилизации дисперсии/стационарности строится из
    фактических счётчиков профиля (n_observations/missing_count)."""

    def setUp(self) -> None:
        from apps.api.scientific_preprocessing_meta import paired_sample_line

        self.paired_sample_line = paired_sample_line

    def test_line_reports_single_sample(self):
        self.assertEqual(
            self.paired_sample_line(n_observations=120, missing_count=0),
            "До/после — одна и та же выборка: 120 наблюдений",
        )

    def test_line_reports_missing_count(self):
        self.assertEqual(
            self.paired_sample_line(n_observations=120, missing_count=7),
            "До/после — одна и та же выборка: 120 наблюдений (пропущенных значений ряда: 7)",
        )

    def test_not_applicable_without_observations(self):
        self.assertIsNone(self.paired_sample_line(n_observations=0, missing_count=0))


class RollingWindowFact(unittest.TestCase):
    """Окно скользящей σ -- фактический параметр расчёта диагностики
    (diagnostics_before.rolling_window); строка экрана строится только
    из известного факта, без фабрикации."""

    def setUp(self) -> None:
        from apps.api.scientific_preprocessing_meta import rolling_window_line

        self.rolling_window_line = rolling_window_line

    def test_known_window(self):
        self.assertEqual(
            self.rolling_window_line(24),
            "Скользящее окно σ: 24 наблюдения (параметр диагностики corr(mean, σ))",
        )

    def test_missing_window_honest_absence(self):
        self.assertIsNone(self.rolling_window_line(None))


class VarianceAndScalingScaleNotes(unittest.TestCase):
    """Честные подписи различия шкал до/после -- детерминированные
    строки из фактического метода (и λ, когда метод её использует)."""

    def setUp(self) -> None:
        from apps.api.scientific_preprocessing_meta import (
            scaling_scale_note,
            variance_scale_note,
        )

        self.variance_scale_note = variance_scale_note
        self.scaling_scale_note = scaling_scale_note

    def test_variance_notes_name_method_and_denial_of_units(self):
        self.assertIn("Box–Cox", self.variance_scale_note("box_cox", 0.25))
        self.assertIn("log1p", self.variance_scale_note("log1p", None))
        self.assertIn("неприменимы", self.variance_scale_note("sqrt", None))

    def test_variance_note_none_method(self):
        self.assertIsNone(self.variance_scale_note(None, None))

    def test_scaling_notes_state_dimensionless(self):
        for method in ("standard", "minmax", "robust", "maxabs", "quantile"):
            with self.subTest(method=method):
                note = self.scaling_scale_note(method)
                self.assertIn("безразмерны", note)
        with self.assertRaises(ValueError):
            self.scaling_scale_note("cube")

    def test_unknown_variance_method_fail_closed(self):
        with self.assertRaises(ValueError):
            self.variance_scale_note("cube_root", None)


class ProducersTransferUnits(unittest.TestCase):
    """Producer-адаптеры PGV-03 переносят новые envelope-поля в frozen
    срез (units/transformed_units/frequency_units/period_units) --
    печатная сторона SVIS-09/10 получает self-describing источник."""

    def setUp(self) -> None:
        from apps.api.visual_producers import (
            _smoothing_profile,
            _spectral_periodogram,
            _variance_distribution,
            _variance_series,
        )

        self._variance_series = _variance_series
        self._variance_distribution = _variance_distribution
        self._smoothing_profile = _smoothing_profile
        self._spectral_periodogram = _spectral_periodogram

    def test_variance_series_transfers_units(self):
        envelope = {
            "mode": "auto",
            "status": "done",
            "units": {"value": "млн руб.", "reason": None},
            "transformed_units": {"value": None, "reason": "not_applicable"},
            "profile": {
                "points": [{"x": "2020-01-01", "original": 1.0, "transformed": 2.0}],
                "selected_method": "log1p",
                "applicable": True,
                "reason": None,
            },
        }
        payload = self._variance_series(envelope)
        self.assertEqual(payload["units"], {"value": "млн руб.", "reason": None})
        self.assertEqual(
            payload["transformed_units"],
            {"value": None, "reason": "not_applicable"},
        )

    def test_producers_tolerate_legacy_envelope_without_units(self):
        legacy = {
            "mode": "auto",
            "status": "done",
            "profile": {
                "points": [],
                "selected_method": None,
                "applicable": False,
                "reason": "мало наблюдений",
            },
        }
        payload = self._variance_series(legacy)
        self.assertIsNone(payload["units"])
        self.assertIsNone(payload["transformed_units"])

    def test_smoothing_transfers_frequency_units(self):
        envelope = {
            "mode": "auto",
            "status": "done",
            "units": {"value": "т", "reason": None},
            "frequency_units": {"value": "цикл/день", "reason": None},
            "period_units": {"value": "дней", "reason": None},
            "profile": {
                "applicable": True,
                "reason": None,
                "selected_method": "sma",
                "selected_parameters": {"window": 5},
                "points": [],
                "spectrum": [],
                "residual_acf": [],
            },
        }
        payload = self._smoothing_profile(envelope)
        self.assertEqual(payload["units"], {"value": "т", "reason": None})
        self.assertEqual(payload["frequency_units"], {"value": "цикл/день", "reason": None})
        self.assertEqual(payload["period_units"], {"value": "дней", "reason": None})

    def test_spectral_transfers_frequency_units(self):
        envelope = {
            "mode": "auto",
            "status": "done",
            "units": {"value": "млн руб.", "reason": None},
            "frequency_units": {"value": "цикл/день", "reason": None},
            "period_units": {"value": "дней", "reason": None},
            "profile": {
                "applicable": True,
                "reason": None,
                "welch": [],
                "bands": [],
                "candidates": [],
            },
        }
        payload = self._spectral_periodogram(envelope)
        self.assertEqual(payload["units"], {"value": "млн руб.", "reason": None})
        self.assertEqual(payload["frequency_units"], {"value": "цикл/день", "reason": None})
        self.assertEqual(payload["period_units"], {"value": "дней", "reason": None})

    def test_variance_distribution_transfers_units(self):
        envelope = {
            "mode": "auto",
            "status": "done",
            "units": {"value": "млн руб.", "reason": None},
            "transformed_units": {"value": None, "reason": "not_applicable"},
            "profile": {
                "histogram": [],
                "selected_method": "log",
                "applicable": True,
                "reason": None,
            },
        }
        payload = self._variance_distribution(envelope)
        self.assertEqual(payload["units"], {"value": "млн руб.", "reason": None})
        self.assertEqual(
            payload["transformed_units"],
            {"value": None, "reason": "not_applicable"},
        )


class PreprocessingOverviewPrintTables(unittest.TestCase):
    """Дефект печати «Предобработки» (UI-приёмка 15.12.2026): frozen срезы
    `_missing_profile_table`/`_outlier_profile_table` несли `columns` как
    список профилей-словарей без канонических `rows` ->
    missing_section_content -> терминальный failed render job ->
    «Не удалось создать PNG» (обзорные таблицы остановок «Пропуски» и
    «Выбросы»; job уходил в очередь). Срез обязан нести
    {columns, column_specs, rows, row_count, notes} из ПОКАЗАННОГО экрана
    (PreprocessingMissingOverview / PreprocessingOutliersOverview): те же
    колонки, статусы и локализация, что рисует экран; прежние ключи среза
    сохранены (чтение истории не меняется), список профилей колонок
    переименован в column_profiles."""

    @staticmethod
    def _missing_response() -> dict:
        return {
            "rule_source": "system", "mode": "auto", "status": "done",
            "status_reason": None,
            "total_rows": 150, "total_columns": 3, "total_missing": 4,
            "missing_rate_pct": 0.8888888888888888,
            "rows_with_missing": 3, "rows_with_missing_pct": 2.0,
            "empty_rows": 0,
            "columns": [
                {"column": "value", "dtype": "float64", "semantic": "numeric",
                 "total_count": 150, "missing_count": 3, "non_missing_count": 147,
                 "missing_pct": 2.0, "recommended_strategy": "interpolate"},
                {"column": "date", "dtype": "datetime64[ns]", "semantic": "datetime",
                 "total_count": 150, "missing_count": 0, "non_missing_count": 150,
                 "missing_pct": None, "recommended_strategy": "none"},
                {"column": "note", "dtype": "object", "semantic": "text",
                 "total_count": 150, "missing_count": 1, "non_missing_count": 149,
                 "missing_pct": 0.6666666666666666,
                 "recommended_strategy": "median_mode"},
            ],
            "row_histogram": [{"missing_in_row": 1, "row_count": 3}],
        }

    @staticmethod
    def _outlier_response() -> dict:
        return {
            "rule_source": "system", "mode": "auto", "status": "done",
            "status_reason": None, "method": "iqr",
            "total_rows": 150, "total_numeric_columns": 2, "total_outliers": 5,
            "outlier_rate_pct": 1.6666666666666667,
            "affected_columns": ["value"],
            "columns": [
                {"column": "value", "sample_size": 150, "outlier_count": 5,
                 "outlier_pct": 3.3333333333333335, "recommended_method": "iqr",
                 "bounds": {"lower": -12.3456, "upper": 210.789},
                 "outlier_examples": [3, 40, 99], "insufficient_sample": False},
                {"column": "pressure", "sample_size": 40, "outlier_count": 0,
                 "outlier_pct": None, "recommended_method": "mad",
                 "bounds": None, "outlier_examples": [],
                 "insufficient_sample": False},
            ],
        }

    def test_missing_overview_table_mirrors_shown_screen(self):
        from apps.api.visual_producers import _missing_profile_table

        response = self._missing_response()
        data = _missing_profile_table(response)
        # прежние ключи среза сохранены (чтение истории не меняется)
        self.assertEqual(data["summary"]["total_missing"], 4)
        self.assertEqual(data["column_profiles"], response["columns"])
        self.assertEqual(data["row_histogram"], [{"missing_in_row": 1, "row_count": 3}])
        # каноническая табличная форма = показанный экран
        self.assertEqual(
            data["columns"],
            ["column", "dtype", "missing_count", "status", "recommendation"],
        )
        labels = [spec["label"] for spec in data["column_specs"]]
        self.assertEqual(labels, ["Колонка", "Тип", "Пропусков", "Статус", "Рекомендация"])
        self.assertEqual(
            data["rows"],
            [
                {"column": "value", "dtype": "float64", "missing_count": "3 (2.0%)",
                 "status": "Найдены проблемы", "recommendation": "Линейная интерполяция"},
                {"column": "date", "dtype": "datetime64[ns]", "missing_count": "0 (—)",
                 "status": "Пройдено", "recommendation": "—"},
                {"column": "note", "dtype": "object", "missing_count": "1 (0.7%)",
                 "status": "Найдены проблемы", "recommendation": "Заполнить медианой/модой"},
            ],
        )
        self.assertEqual(data["row_count"], 3)
        notes = "\n".join(data["notes"])
        self.assertIn("Колонок: 3 · Строк: 150", notes)
        self.assertIn("Пропусков: 4 (0.9%)", notes)
        self.assertIn("Строк с пропуском: 3 (2.0%)", notes)

    def test_outlier_overview_table_mirrors_shown_screen(self):
        from apps.api.visual_producers import _outlier_profile_table

        response = self._outlier_response()
        data = _outlier_profile_table(response)
        self.assertEqual(data["summary"]["total_outliers"], 5)
        self.assertEqual(data["column_profiles"], response["columns"])
        self.assertEqual(
            data["columns"],
            ["column", "outlier_count", "bounds", "status", "recommended_method"],
        )
        labels = [spec["label"] for spec in data["column_specs"]]
        self.assertEqual(
            labels, ["Колонка", "Выбросов", "Границы метода", "Статус", "Рекомендованный метод"],
        )
        self.assertEqual(
            data["rows"],
            [
                {"column": "value", "outlier_count": "5 (3.3%)",
                 "bounds": "-12.35 … 210.79", "status": "Найдены проблемы",
                 "recommended_method": "IQR (межквартильный размах)"},
                {"column": "pressure", "outlier_count": "0 (—)", "bounds": "—",
                 "status": "Пройдено", "recommended_method": "Modified Z-score (MAD)"},
            ],
        )
        self.assertEqual(data["row_count"], 2)
        notes = "\n".join(data["notes"])
        self.assertIn("Метод: IQR (межквартильный размах)", notes)
        self.assertIn("Числовых колонок: 2", notes)
        self.assertIn("Всего выбросов: 5 (1.7%)", notes)
        self.assertIn("Затронуто колонок: 1", notes)

    def test_slices_satisfy_print_content_consumers(self):
        """Прямая регрессия места падения render job: shared presenter
        строит shared_table, секционный resolver находит каноническую
        форму контента (раньше оба возвращали None ->
        missing_section_content)."""
        from apps.api.print_presenter import _table
        from apps.api.print_render_payload import _table_content

        from apps.api.visual_producers import (
            _missing_profile_table,
            _outlier_profile_table,
        )

        for data in (_missing_profile_table(self._missing_response()),
                     _outlier_profile_table(self._outlier_response())):
            self.assertIsNotNone(_table(data))
            self.assertIsNotNone(_table_content(data))
            shared = _table(data)
            self.assertEqual(len(shared["rows"]), data["row_count"])
            self.assertEqual(
                [column["id"] for column in shared["columns"]],
                [spec["id"] for spec in data["column_specs"]],
            )

    def test_empty_profiles_do_not_fabricate_canonical_table(self):
        from apps.api.visual_producers import (
            _missing_profile_table,
            _outlier_profile_table,
        )

        missing = _missing_profile_table({**self._missing_response(), "columns": []})
        outlier = _outlier_profile_table({**self._outlier_response(), "columns": []})
        for data in (missing, outlier):
            self.assertNotIn("rows", data)
            self.assertNotIn("column_specs", data)


if __name__ == "__main__":
    unittest.main()
