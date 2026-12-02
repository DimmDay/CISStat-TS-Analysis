# tests/unit/test_svis07_eda_meta.py
"""SVIS-07 -- честные метаданные остановок EDA и задач «Причины»
(upgrade_science_visual.md §6 SVIS-07).

Фиксируется контракт модуля apps/api/scientific_eda_meta.py (чистый
stdlib, зеркало presenter-слоя packages/ui/lib/scientificEdaSource.ts):

1. Уровень ДИ из ФАКТИЧЕСКОГО alpha (захардкоженные «95%» убраны):
   alpha=0.01 -> «99», alpha=0.1 -> «90», произвольный alpha -> честная
   десятичная дробь с запятой; невалидный alpha -> None (не выдумка).
2. p-value extremes отображаются честно: p=1e-300/0.0 -> «<0,0001»,
   p≈1 -> «≥0,9999»; None/NaN -> None. Ровно «0» для крошечного p
   запрещено (DoD «p-value extremes»).
3. Лаг и его единица: time_column+frequency -> шаг сетки; нерегулярная
   сетка/порядок строк -> соседний шаг наблюдений (факт порядка).
4. IH: estimator/baseline/FDR -- факты метода; знаменатели условной
   карты (counts строки); NA-бин назван явно («Пропуски (NA)»), не
   выглядит категорией данных.
5. Structural/seasonality: подписи методов из фактических полей ответа
   (PELT/Холм/CUSUM 5%; ±1,96·SE); legacy-ответы без фактов -> None
   (отсутствие, не фабрикация).
6. Feature selection: ассоциация ≠ причинность (константа); VIF -- честный
   зажим: «∞» и «не рассчитан» не подменяются числами.
7. Fold-важность: метод/усреднение/число folds/единица из фактов;
   важность не подписывается доказанной причинностью (константа).

DoD-пробы: alpha≠0.05, p-value extremes, NA, отрицательная связь
(знаковый домен матрицы), знаменатели. Это SOURCE-контракт экрана,
не статистическая сертификация алгоритмов.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from apps.api.scientific_eda_meta import (  # noqa: E402
    ASSOCIATION_NOT_CAUSAL,
    FOLD_IMPORTANCE_NOT_CAUSAL,
    SP_EDA_SOURCE_VERSION,
    SVIS07_PGV_TASK,
    ci_level_percent,
    conditional_denominator_line,
    correlation_method_line,
    distribution_bins_line,
    fold_importance_method_line,
    format_p_value,
    ih_estimator_line,
    ih_missing_bin_label,
    lag_unit_line,
    phase_bounds_label,
    structural_method_line,
    validation_denominator_line,
    vif_display_text,
)


class CiLevelPercent(unittest.TestCase):
    """DoD «alpha≠0.05»: уровень ДИ -- из фактического alpha."""

    def test_standard_levels(self):
        self.assertEqual(ci_level_percent(0.05), "95")
        self.assertEqual(ci_level_percent(0.01), "99")
        self.assertEqual(ci_level_percent(0.1), "90")

    def test_arbitrary_alpha_honest_decimal(self):
        self.assertEqual(ci_level_percent(0.025), "97,5")
        self.assertEqual(ci_level_percent(0.033), "96,7")

    def test_invalid_alpha_honest_none(self):
        for alpha in (None, 0.0, 1.0, -0.1, 1.5, float("nan"), float("inf"), "0.05"):
            with self.subTest(alpha=alpha):
                self.assertIsNone(ci_level_percent(alpha))


class FormatPValue(unittest.TestCase):
    """DoD «p-value extremes»: без превращения крошечного p в «0»."""

    def test_extreme_small_clamped_honestly(self):
        self.assertEqual(format_p_value(1e-300), "<0,0001")
        self.assertEqual(format_p_value(0.0), "<0,0001")
        self.assertEqual(format_p_value(0.00001), "<0,0001")

    def test_extreme_large_clamped_honestly(self):
        self.assertEqual(format_p_value(0.999999), "≥0,9999")

    def test_regular_values_ru(self):
        self.assertEqual(format_p_value(0.05), "0,05")
        self.assertEqual(format_p_value(0.12345), "0,1235")
        self.assertEqual(format_p_value(0.5), "0,5")

    def test_missing_honest_none(self):
        for value in (None, float("nan"), float("inf")):
            with self.subTest(value=value):
                self.assertIsNone(format_p_value(value))


class CorrelationMethodLine(unittest.TestCase):
    def test_full_facts(self):
        line = correlation_method_line("fft", "ywm", "statsmodels_confint", 0.01)
        self.assertEqual(
            line,
            "Метод: ACF (FFT) · PACF (ywm) · границы ДИ — statsmodels confint, уровень 99%",
        )

    def test_legacy_without_engine_facts_honest_partial(self):
        # Legacy-ответ без acf_method/pacf_method -- уровень ДИ всё равно
        # из фактического alpha; без alpha -- None (не выдумка).
        self.assertEqual(
            correlation_method_line(None, None, "statsmodels_confint", 0.05),
            "Метод: границы ДИ — statsmodels confint, уровень 95%",
        )
        self.assertIsNone(correlation_method_line(None, None, None, None))


class LagUnitLine(unittest.TestCase):
    def test_regular_grid_frequency(self):
        self.assertEqual(
            lag_unit_line("time_column", "D"),
            "Лаг — один шаг сетки (D)",
        )

    def test_irregular_grid(self):
        self.assertEqual(
            lag_unit_line("time_column", None),
            "Лаг — один соседний шаг наблюдений (сетка нерегулярна)",
        )

    def test_row_order_wins(self):
        self.assertEqual(
            lag_unit_line("row_order", "D"),
            "Лаг — один соседний шаг наблюдений (порядок строк)",
        )


class IhEstimatorLine(unittest.TestCase):
    def test_full_facts(self):
        self.assertEqual(
            ih_estimator_line(
                "binned_mutual_information", "permutation",
                "benjamini_hochberg", 49, 12,
            ),
            "MI по биннам (цель: 12 бинов) · baseline — перестановочный "
            "(49 перестановок) · p→q — FDR Бенджамини–Хохберга",
        )

    def test_legacy_missing_facts_honest_none(self):
        self.assertIsNone(ih_estimator_line(None, None, None, None, None))


class IhMissingBin(unittest.TestCase):
    def test_nan_bins_named_explicitly(self):
        self.assertEqual(ih_missing_bin_label("nan"), "Пропуски (NA)")
        self.assertEqual(ih_missing_bin_label("NaT"), "Пропуски (NA)")
        self.assertEqual(ih_missing_bin_label(""), "Пропуски (NA)")

    def test_data_bin_unchanged(self):
        self.assertEqual(ih_missing_bin_label("10–20"), "10–20")


class ConditionalDenominator(unittest.TestCase):
    def test_counts_line(self):
        self.assertEqual(
            conditional_denominator_line([12, 8, 5]),
            "Знаменатель строки (наблюдений): 12 · 8 · 5",
        )

    def test_legacy_absence_honest(self):
        self.assertIsNone(conditional_denominator_line([]))
        self.assertIsNone(conditional_denominator_line(None))


class PhaseBoundsLabel(unittest.TestCase):
    def test_normal_se_fact(self):
        self.assertEqual(
            phase_bounds_label("normal_1_96_se"),
            "Границы: среднее ±1,96·SE по фазе (~95%, нормальная аппроксимация)",
        )

    def test_legacy_absence_honest(self):
        self.assertIsNone(phase_bounds_label(None))
        self.assertIsNone(phase_bounds_label("unknown_basis"))


class StructuralMethodLine(unittest.TestCase):
    def test_full_facts(self):
        self.assertEqual(
            structural_method_line(
                "piecewise_linear", 2, 0.05, "holm", 0.05,
            ),
            "Метод: кусочно-линейная модель (PELT, штраф ×2) · CUSUM "
            "(границы 5%) · p после поправки Холма при α=0,05",
        )

    def test_legacy_without_cusum_level(self):
        self.assertEqual(
            structural_method_line("piecewise_linear", 1, None, "holm", 0.05),
            "Метод: кусочно-линейная модель (PELT, штраф ×1) · p после "
            "поправки Холма при α=0,05",
        )


class AssociationNotCausal(unittest.TestCase):
    def test_constant_text(self):
        self.assertEqual(
            ASSOCIATION_NOT_CAUSAL,
            "Ассоциация (Pearson/Spearman) — мера связи, не причинность; "
            "Granger — доказательность предсказания во времени, "
            "не доказанная причинность.",
        )


class VifDisplayText(unittest.TestCase):
    def test_infinite_honest_clamp(self):
        self.assertEqual(
            vif_display_text(None, True, 10),
            "∞ — показано на высоте 2×порога (10)",
        )

    def test_null_not_computed(self):
        self.assertEqual(vif_display_text(None, False, 10), "не рассчитан")
        self.assertEqual(vif_display_text(None, None, 10), "не рассчитан")

    def test_regular_value_ru(self):
        self.assertEqual(vif_display_text(3.5, False, 10), "3,5")


class DistributionBinsLine(unittest.TestCase):
    def test_adjusted_bins_honest(self):
        self.assertEqual(
            distribution_bins_line(12, 20),
            "Интервалов: 12 (запрошено 20)",
        )

    def test_equal_bins_no_line(self):
        self.assertIsNone(distribution_bins_line(20, 20))


class ValidationDenominator(unittest.TestCase):
    def test_line(self):
        self.assertEqual(
            validation_denominator_line(5, 82.5),
            "Не использовано наблюдений: 5 · покрытие тестом: 82,5%",
        )
        self.assertEqual(
            validation_denominator_line(0, 100.0),
            "Не использовано наблюдений: 0 · покрытие тестом: 100%",
        )


class FoldImportanceMethodLine(unittest.TestCase):
    def test_full_facts(self):
        self.assertEqual(
            fold_importance_method_line(
                "mean_of_within_fold_shares", "model.feature_importances_", 5,
            ),
            "Метод: MDI (feature_importances_ модели в каждом fold) · "
            "усреднение — средняя внутри-fold доля по 5 fold(ам) · "
            "единица — доля (сумма долей fold = 100%)",
        )

    def test_legacy_absence_honest_none(self):
        self.assertIsNone(fold_importance_method_line(None, None, None))


class NotCausalConstant(unittest.TestCase):
    def test_fold_importance_not_causal(self):
        self.assertEqual(
            FOLD_IMPORTANCE_NOT_CAUSAL,
            "Важность — вклад в предсказание модели, не доказанная причинность.",
        )


class Identity(unittest.TestCase):
    def test_version_and_task(self):
        self.assertEqual(SP_EDA_SOURCE_VERSION, "pgv.scientific_eda_source/1")
        self.assertEqual(SVIS07_PGV_TASK, "SVIS-07")


class FixturesParity(unittest.TestCase):
    """Общий корпус scripts/svis07/fixtures/eda_source_fixtures.json
    валидируется РЕАЛЬНЫМИ функциями модуля; расхождение фикстуры с
    реализацией роняет тест (паритет TS-канона, Jest-корпус)."""

    FUNCTIONS = {
        "ci_level_percent": ci_level_percent,
        "format_p_value": format_p_value,
        "correlation_method_line": correlation_method_line,
        "lag_unit_line": lag_unit_line,
        "ih_estimator_line": ih_estimator_line,
        "ih_missing_bin_label": ih_missing_bin_label,
        "conditional_denominator_line": conditional_denominator_line,
        "phase_bounds_label": phase_bounds_label,
        "structural_method_line": structural_method_line,
        "vif_display_text": vif_display_text,
        "distribution_bins_line": distribution_bins_line,
        "validation_denominator_line": validation_denominator_line,
        "fold_importance_method_line": fold_importance_method_line,
    }

    def test_fixture_corpus_against_real_functions(self):
        corpus_path = REPO / "scripts" / "svis07" / "fixtures" / "eda_source_fixtures.json"
        corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
        self.assertEqual(corpus["version"], "pgv.scientific_eda_source/1")
        self.assertEqual(corpus["task"], "SVIS-07")
        self.assertGreaterEqual(len(corpus["cases"]), 40)
        for case in corpus["cases"]:
            function = self.FUNCTIONS.get(case["function"])
            self.assertIsNotNone(function, case["name"])
            with self.subTest(case=case["name"]):
                self.assertEqual(function(*case["args"]), case["expected"])

    def test_fixture_functions_all_exported(self):
        corpus_path = REPO / "scripts" / "svis07" / "fixtures" / "eda_source_fixtures.json"
        corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
        used = {case["function"] for case in corpus["cases"]}
        self.assertEqual(used, set(self.FUNCTIONS))


if __name__ == "__main__":
    unittest.main()
