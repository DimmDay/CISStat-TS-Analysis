# tests/unit/test_svis08_modeling_meta.py
"""SVIS-08 -- честные метаданные источников моделирования и прогнозирования
(upgrade_science_visual.md §6 SVIS-08).

Фиксируется контракт модуля apps/api/scientific_modeling_meta.py (чистый
stdlib, зеркало presenter-слоя packages/ui/lib/scientificModelingSource.ts):

1. Направление «лучше» -- явная строка из факта метрики («ниже — лучше»
   для mae/rmse/mse/mape/mase/smape/rmsse); неизвестная метрика -- None,
   не выдуманное направление (DoD «конкретная метрика, направление»).
2. Сравнение: условия сопоставимости (цель/горизонт/folds/шкала/cohort)
   строятся из фактических полей пула; расхождение -- явная строка
   «условия сопоставимости нарушены», legacy-ответ -- честное «не
   заявлено». Выбор лучшей НЕ кодируется цветом: сортировка выражена
   текстом (DoD «выбор лучших не кодируется одним цветом»).
3. OOF: строки источника (модель/run/folds/horizon/fixed-origin) из
   фактов ответа; границы folds названы; отсутствие факта -- отсутствие
   строки (не фабрикация).
4. Forecast: срез (cutoff) -- последняя фактическая метка истории;
   сводка границ интервала считается из ФАКТИЧЕСКИХ точек (None-границы
   не считаются имеющимися); подпись ленты честная: полная, отсутствующая
   («лента не строится»), частичная («лента не фабрикуется») (DoD
   «bounds не фабрикуются и не подменяются нулями»).
5. Панель: явная строка выбора сущностей (K из N, выбор пользователя);
   отсутствующая точка -- «—», не 0 (DoD «заменяются нулями» запрещено).
6. Ожидаемая точность (D12/accuracy): строка винтажа метрик из
   expected_accuracy_source (run/горизонт/folds/карта); зрелость
   горизонтов -- совпадение или явное различие; отсутствие источника --
   честное None (§5.4 «по результатам бэктеста»).
7. Sensitivity: параметры комбинации -- постоянный текст (не только
   tooltip, §5.4), детерминированный порядок ключей.

Общий корпус scripts/svis08/fixtures/modeling_source_fixtures.json
валидируется РЕАЛЬНЫМИ функциями слоя; фикстура, разошедшаяся с
реализацией, роняет тест (паттерн SVIS-05/06/07).
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from apps.api.scientific_modeling_meta import (  # noqa: E402
    LOWER_IS_BETTER_METRICS,
    SP_MODELING_SOURCE_VERSION,
    SVIS08_PGV_TASK,
    accuracy_source_line,
    comparison_conditions_lines,
    comparison_sort_note,
    fold_boundary_label,
    forecast_cutoff_line,
    horizon_maturity_note,
    interval_bounds_summary,
    interval_ribbon_note,
    metric_direction_note,
    oof_source_lines,
    panel_point_display,
    panel_selection_note,
    sensitivity_params_text,
)

FIXTURES = (
    REPO / "scripts" / "svis08" / "fixtures" / "modeling_source_fixtures.json"
)

FUNCTIONS = {
    "metric_direction_note": metric_direction_note,
    "comparison_sort_note": comparison_sort_note,
    "comparison_conditions_lines": comparison_conditions_lines,
    "oof_source_lines": oof_source_lines,
    "fold_boundary_label": fold_boundary_label,
    "forecast_cutoff_line": forecast_cutoff_line,
    "interval_bounds_summary": interval_bounds_summary,
    "interval_ribbon_note": interval_ribbon_note,
    "panel_selection_note": panel_selection_note,
    "panel_point_display": panel_point_display,
    "accuracy_source_line": accuracy_source_line,
    "horizon_maturity_note": horizon_maturity_note,
    "sensitivity_params_text": sensitivity_params_text,
}


class LayerContract(unittest.TestCase):
    """Версия слоя и задача PGV (паритет SVIS-05/06/07)."""

    def test_version_and_task(self):
        self.assertEqual(SP_MODELING_SOURCE_VERSION, "pgv.scientific_modeling_source/1")
        self.assertEqual(SVIS08_PGV_TASK, "SVIS-08")

    def test_lower_is_better_catalog(self):
        self.assertEqual(
            set(LOWER_IS_BETTER_METRICS),
            {"mae", "rmse", "mse", "mape", "mase", "smape", "rmsse"},
        )


class MetricDirection(unittest.TestCase):
    """DoD «конкретная метрика, направление "лучше"»."""

    def test_known_metrics_lower_is_better(self):
        for metric in ("mae", "rmse", "mse", "mape", "mase", "smape", "rmsse"):
            with self.subTest(metric=metric):
                self.assertEqual(metric_direction_note(metric), "ниже — лучше")

    def test_upper_case_normalized(self):
        self.assertEqual(metric_direction_note("RMSE"), "ниже — лучше")

    def test_unknown_honest_none(self):
        for metric in (None, "", "r2", "accuracy", "unknown_metric", 42):
            with self.subTest(metric=metric):
                self.assertIsNone(metric_direction_note(metric))


class ComparisonConditions(unittest.TestCase):
    """DoD «условия сопоставимости данных/folds/цели» + честные расхождения."""

    def test_consistent_pool(self):
        pool = [
            {
                "objective": "level_forecast", "horizon": 6, "n_folds": 5,
                "strategy": "expanding", "cohort_id": "c1",
                "preprocessing": {"evaluation_scale": "level"},
            },
            {
                "objective": "level_forecast", "horizon": 6, "n_folds": 5,
                "strategy": "expanding", "cohort_id": "c1",
                "preprocessing": {"evaluation_scale": "level"},
            },
        ]
        self.assertEqual(
            comparison_conditions_lines(pool),
            [
                "Цель (objective): level_forecast",
                "Горизонт: 6 шагов",
                "Folds: 5 (стратегия expanding)",
                "Шкала оценки: level",
                "Cohort: c1",
            ],
        )

    def test_horizon_conflict_named(self):
        pool = [
            {"objective": "level_forecast", "horizon": 6, "n_folds": 5},
            {"objective": "level_forecast", "horizon": 12, "n_folds": 5},
        ]
        lines = comparison_conditions_lines(pool)
        self.assertIn(
            "Горизонт: различается по моделям (6 / 12) — условия сопоставимости нарушены",
            lines,
        )

    def test_objective_conflict_named(self):
        pool = [
            {"objective": "level_forecast", "horizon": 6},
            {"objective": "growth_rate", "horizon": 6},
        ]
        lines = comparison_conditions_lines(pool)
        self.assertIn(
            "Цель (objective): различается по моделям "
            "(level_forecast / growth_rate) — условия сопоставимости нарушены",
            lines,
        )

    def test_legacy_absence_not_fabricated(self):
        lines = comparison_conditions_lines([{"model_id": "m1"}, {"model_id": "m2"}])
        self.assertIn("Цель (objective): не заявлена (legacy-ответ)", lines)
        self.assertIn("Горизонт: не заявлен (legacy-ответ)", lines)
        self.assertIn("Folds: не заявлены (legacy-ответ)", lines)

    def test_empty_pool_empty_lines(self):
        self.assertEqual(comparison_conditions_lines([]), [])


class ComparisonSort(unittest.TestCase):
    """Сортировка выражена текстом, не цветом."""

    def test_sort_note(self):
        self.assertEqual(
            comparison_sort_note("mase"),
            "Сортировка: MASE по возрастанию (ниже — лучше)",
        )
        self.assertEqual(
            comparison_sort_note("rmse"),
            "Сортировка: RMSE по возрастанию (ниже — лучше)",
        )

    def test_sort_note_default_mase(self):
        self.assertEqual(
            comparison_sort_note(),
            "Сортировка: MASE по возрастанию (ниже — лучше)",
        )

    def test_sort_note_unknown_metric_honest(self):
        self.assertIsNone(comparison_sort_note("r2"))


class OofSource(unittest.TestCase):
    """DoD «model/run/fold/origin/horizon, факт и прогноз, границы folds»."""

    def test_full_source_lines(self):
        backtest = {
            "model_id": "arima", "model_name": "ARIMA(1,1,1)", "n_folds": 5,
            "horizon": 6, "objective": "level_forecast", "strategy": "expanding",
        }
        self.assertEqual(
            oof_source_lines(backtest),
            [
                "Модель: ARIMA(1,1,1) (arima)",
                "Folds: 5 · стратегия expanding",
                "Горизонт: 6 шагов (fixed-origin)",
                "Objective: level_forecast",
                "Пунктирные вертикали — границы folds (test_start)",
            ],
        )

    def test_legacy_absence_honest(self):
        self.assertEqual(
            oof_source_lines({}),
            ["Пунктирные вертикали — границы folds (test_start)"],
        )

    def test_boundary_label(self):
        self.assertEqual(fold_boundary_label({"fold": 2}), "fold 2 →")

    def test_boundary_label_missing_fold_honest(self):
        self.assertEqual(fold_boundary_label({}), "fold →")


class ForecastCutoff(unittest.TestCase):
    """DoD «cutoff/origin, history/forecast»."""

    def test_cutoff_from_last_history_label(self):
        run = {"history": {"labels": ["2026-01-31", "2026-02-28", "2026-03-31"]}}
        self.assertEqual(
            forecast_cutoff_line(run),
            "Срез (cutoff): 2026-03-31 · дальше — прогноз",
        )

    def test_no_history_honest_none(self):
        for run in ({}, {"history": {}}, {"history": {"labels": []}}):
            with self.subTest(run=run):
                self.assertIsNone(forecast_cutoff_line(run))


class IntervalBounds(unittest.TestCase):
    """DoD «реальная лента между lower и upper», «bounds не фабрикуются»."""

    def test_all_present(self):
        points = [
            {"ci_lower": 1.0, "ci_upper": 2.0},
            {"ci_lower": 0.5, "ci_upper": 3.0},
        ]
        self.assertEqual(
            interval_bounds_summary(points),
            {"n_points": 2, "n_with_bounds": 2, "n_missing_bounds": 0},
        )

    def test_none_present(self):
        points = [
            {"ci_lower": None, "ci_upper": None},
            {"ci_lower": None, "ci_upper": None},
        ]
        self.assertEqual(
            interval_bounds_summary(points),
            {"n_points": 2, "n_with_bounds": 0, "n_missing_bounds": 2},
        )

    def test_partial(self):
        points = [
            {"ci_lower": 1.0, "ci_upper": 2.0},
            {"ci_lower": None, "ci_upper": None},
            {"ci_lower": 1.0, "ci_upper": 2.0},
        ]
        self.assertEqual(
            interval_bounds_summary(points),
            {"n_points": 3, "n_with_bounds": 2, "n_missing_bounds": 1},
        )

    def test_missing_only_lower_counts_as_missing(self):
        points = [{"ci_lower": None, "ci_upper": 2.0}]
        self.assertEqual(
            interval_bounds_summary(points),
            {"n_points": 1, "n_with_bounds": 0, "n_missing_bounds": 1},
        )

    def test_empty_points(self):
        self.assertEqual(
            interval_bounds_summary([]),
            {"n_points": 0, "n_with_bounds": 0, "n_missing_bounds": 0},
        )

    def test_non_numeric_honest_missing(self):
        points = [{"ci_lower": "1", "ci_upper": "2"}]
        self.assertEqual(
            interval_bounds_summary(points),
            {"n_points": 1, "n_with_bounds": 0, "n_missing_bounds": 1},
        )


class IntervalRibbon(unittest.TestCase):
    """Честная подпись ленты: полная/отсутствующая/частичная."""

    def test_full_ribbon(self):
        self.assertEqual(
            interval_ribbon_note(
                "analytic", 0.05,
                {"n_points": 4, "n_with_bounds": 4, "n_missing_bounds": 0},
            ),
            "Лента — интервал (95%, метод: аналитический)",
        )

    def test_full_ribbon_oof_quantile(self):
        self.assertEqual(
            interval_ribbon_note(
                "empirical_oof_quantile", 0.1,
                {"n_points": 4, "n_with_bounds": 4, "n_missing_bounds": 0},
            ),
            "Лента — интервал (90%, метод: эмпирические OOF-квантили)",
        )

    def test_absent_ribbon_not_built(self):
        self.assertEqual(
            interval_ribbon_note(
                "native_adapter", 0.05,
                {"n_points": 4, "n_with_bounds": 0, "n_missing_bounds": 4},
            ),
            "Границы интервала отсутствуют (метод: адаптер модели) — лента не строится",
        )

    def test_partial_ribbon_not_fabricated(self):
        self.assertEqual(
            interval_ribbon_note(
                "analytic", 0.05,
                {"n_points": 6, "n_with_bounds": 3, "n_missing_bounds": 3},
            ),
            "Границы частично отсутствуют (3 из 6 шагов) — лента не фабрикуется",
        )

    def test_no_points_honest_none(self):
        self.assertIsNone(
            interval_ribbon_note(
                "analytic", 0.05,
                {"n_points": 0, "n_with_bounds": 0, "n_missing_bounds": 0},
            )
        )

    def test_invalid_alpha_honest_no_level(self):
        self.assertEqual(
            interval_ribbon_note(
                "analytic", None,
                {"n_points": 2, "n_with_bounds": 2, "n_missing_bounds": 0},
            ),
            "Лента — интервал (метод: аналитический)",
        )

    def test_unknown_method_honest_name(self):
        self.assertEqual(
            interval_ribbon_note(
                "unknown", 0.05,
                {"n_points": 2, "n_with_bounds": 2, "n_missing_bounds": 0},
            ),
            "Лента — интервал (95%, метод: unknown)",
        )


class PanelSelection(unittest.TestCase):
    """DoD «выбранная entity/набор сущностей» + отсутствие точки -- «—»."""

    def test_selection_note(self):
        self.assertEqual(
            panel_selection_note(3, 12),
            "Показано сущностей: 3 из 12 (выбор пользователя)",
        )
        self.assertEqual(
            panel_selection_note(12, 12),
            "Показано сущностей: 12 из 12 (выбор пользователя)",
        )

    def test_no_entities_honest_none(self):
        self.assertIsNone(panel_selection_note(0, 0))


class PanelPointDisplay(unittest.TestCase):
    """Отсутствующая точка -- «—», не 0 (DoD «не подменяются нулями»)."""

    def test_regular_numbers_ru(self):
        self.assertEqual(panel_point_display(5.0), "5,00")
        self.assertEqual(panel_point_display(0.126), "0,13")
        self.assertEqual(panel_point_display(-2.455), "-2,46")

    def test_missing_honest_dash(self):
        for value in (None, float("nan"), float("inf"), "NaN"):
            with self.subTest(value=value):
                self.assertEqual(panel_point_display(value), "—")


class AccuracySource(unittest.TestCase):
    """DoD «vintage факта/прогноза, зрелость горизонтов» (§5.4)."""

    def test_full_source_line(self):
        run = {
            "expected_accuracy_source": {
                "source": "model_card_performance_backtest",
                "backtest_run_id": "run-abc", "backtest_horizon": 6,
                "n_folds": 5, "validation_method": "expanding",
                "card_created_at": "2026-12-01T10:00:00+00:00",
            }
        }
        self.assertEqual(
            accuracy_source_line(run),
            "Метрики — бэктест run-abc · горизонт 6 · folds 5 (expanding) · "
            "карта от 2026-12-01T10:00:00+00:00",
        )

    def test_partial_source_line(self):
        run = {"expected_accuracy_source": {"backtest_horizon": 6}}
        self.assertEqual(accuracy_source_line(run), "Метрики — горизонт 6")

    def test_absence_honest_none(self):
        for run in ({}, {"expected_accuracy_source": None},
                    {"expected_accuracy_source": {}}):
            with self.subTest(run=run):
                self.assertIsNone(accuracy_source_line(run))

    def test_horizon_maturity_match(self):
        self.assertEqual(
            horizon_maturity_note({"backtest_horizon": 6}, 6),
            "Горизонт бэктеста совпадает с горизонтом прогноза (6)",
        )

    def test_horizon_maturity_mismatch_named(self):
        self.assertEqual(
            horizon_maturity_note({"backtest_horizon": 6}, 12),
            "Горизонт бэктеста 6 ≠ горизонту прогноза 12 — "
            "зрелость горизонтов различается",
        )

    def test_horizon_maturity_absence_honest_none(self):
        self.assertIsNone(horizon_maturity_note({}, 12))
        self.assertIsNone(horizon_maturity_note(None, 12))


class SensitivityParams(unittest.TestCase):
    """Параметры комбинации -- постоянный текст, детерминированный порядок."""

    def test_sorted_keys(self):
        self.assertEqual(
            sensitivity_params_text({"seasonal_period": 12, "trend": "add"}),
            'seasonal_period=12 · trend="add"',
        )

    def test_empty_honest_empty(self):
        self.assertEqual(sensitivity_params_text({}), "")

    def test_null_value(self):
        self.assertEqual(sensitivity_params_text({"alpha": None}), "alpha=null")


class SharedFixtureCorpus(unittest.TestCase):
    """Общий корпус: фикстура валидируется РЕАЛЬНЫМИ функциями слоя."""

    def test_fixture_corpus_matches_implementation(self):
        data = json.loads(FIXTURES.read_text(encoding="utf-8"))
        self.assertEqual(data["version"], SP_MODELING_SOURCE_VERSION)
        self.assertEqual(data["task"], SVIS08_PGV_TASK)
        self.assertTrue(data["cases"])
        for case in data["cases"]:
            with self.subTest(case=case["name"]):
                func = FUNCTIONS.get(case["function"])
                self.assertIsNotNone(func, case["function"])
                expected = case["expected"]
                actual = func(*case["args"])
                self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
