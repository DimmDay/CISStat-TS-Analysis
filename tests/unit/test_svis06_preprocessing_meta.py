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


if __name__ == "__main__":
    unittest.main()
