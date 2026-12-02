# apps/api/scientific_eda_meta.py
"""SVIS-07 -- честные метаданные остановок EDA и задач «Причины» для
экрана и будущей печати (план upgrade_science_visual.md §6 SVIS-07;
DoD «SOURCE-акты по каждой сцене», «убрать захардкоженные 95%»,
«p-value vs statistic», «correlation vs importance не смешиваются»).

Правила слоя (паритет SVIS-05/06):

- факты строятся ИЗ ОТВЕТА producer'а (alpha, method-факты движка,
  параметры, знаменатели), НЕ из значений колонки и не константами
  экрана; захардкоженный уровень «95%» заменён честным уровнем из
  фактического alpha;
- единицы value-осей (сезонность/структурные сдвиги/стационарность/
  распределение) приходят ТОЛЬКО из доверенного слоя
  scientific_dataset_meta.column_units (SVIS-02) -- здесь они не
  угадываются (единственный источник -- routers/session.py через
  trusted_column_units);
- p-value extremes отображаются честно: нижняя «<0,0001» и верхняя
  «≥0,9999» границы вместо превращения крошечного p в «0»;
- отсутствие факта (legacy-ответы без новых полей) -- честное
  отсутствие (None), не выдуманное значение;
- модуль чистый stdlib (без numpy/pandas), детерминированный,
  без состояния и времени -- presenter/печатная сторона получает
  одинаковые строки из одинаковых фактов.
"""

from __future__ import annotations

import math
from typing import Any, Optional

__all__ = [
    "SP_EDA_SOURCE_VERSION",
    "SVIS07_PGV_TASK",
    "ASSOCIATION_NOT_CAUSAL",
    "FOLD_IMPORTANCE_NOT_CAUSAL",
    "ci_level_percent",
    "format_p_value",
    "correlation_method_line",
    "lag_unit_line",
    "ih_estimator_line",
    "ih_missing_bin_label",
    "conditional_denominator_line",
    "phase_bounds_label",
    "structural_method_line",
    "vif_display_text",
    "distribution_bins_line",
    "validation_denominator_line",
    "fold_importance_method_line",
]

SP_EDA_SOURCE_VERSION = "pgv.scientific_eda_source/1"
SVIS07_PGV_TASK = "SVIS-07"


# ── Константы честного различения связи и причинности ────────────────

ASSOCIATION_NOT_CAUSAL = (
    "Ассоциация (Pearson/Spearman) — мера связи, не причинность; "
    "Granger — доказательность предсказания во времени, "
    "не доказанная причинность."
)

FOLD_IMPORTANCE_NOT_CAUSAL = (
    "Важность — вклад в предсказание модели, не доказанная причинность."
)


# ── Уровень ДИ и p-value: честные числа ──────────────────────────────


def _format_ru_decimal(value: float, max_digits: int = 1) -> str:
    """Детерминированное ru-число с запятой (без locale-зависимости)."""
    text = f"{value:.{max_digits}f}".rstrip("0").rstrip(".")
    return text.replace(".", ",")


def ci_level_percent(alpha: Any) -> Optional[str]:
    """Уровень доверительного интервала из ФАКТИЧЕСКОГО alpha (SVIS-07:
    захардкоженные «95%» убраны). alpha вне (0, 1) или нечисловой --
    честное None (не выдумка)."""
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)):
        return None
    value = float(alpha)
    if not math.isfinite(value) or not (0.0 < value < 1.0):
        return None
    level = (1.0 - value) * 100.0
    if float(level).is_integer():
        return str(int(level))
    return _format_ru_decimal(level, 1)


def format_p_value(p: Any) -> Optional[str]:
    """Честное отображение p-value: экстремальные значения -- явные
    границы («<0,0001» / «≥0,9999»), а не «0»/«1» (DoD «p-value
    extremes»). None/NaN/inf -- честное отсутствие."""
    if isinstance(p, bool) or not isinstance(p, (int, float)):
        return None
    value = float(p)
    if not math.isfinite(value):
        return None
    if value < 0.0001:
        return "<0,0001"
    if value > 0.9999 and value < 1.0:
        return "≥0,9999"
    text = f"{value:.4f}".rstrip("0").rstrip(".")
    return text.replace(".", ",")


# ── ACF/PACF: метод, границы ДИ, лаг и его единица ───────────────────


def correlation_method_line(
    acf_method: Any,
    pacf_method: Any,
    ci_basis: Any,
    alpha: Any,
) -> Optional[str]:
    """Строка метода ACF/PACF из фактов движка (SVIS-07: bounds/alpha/
    method). Доступен минимум из alpha+ci_basis; без фактов -- None."""
    parts: list[str] = []
    if isinstance(acf_method, str) and acf_method:
        parts.append(f"ACF ({acf_method.upper()})")
    if isinstance(pacf_method, str) and pacf_method:
        parts.append(f"PACF ({pacf_method})")
    segments: list[str] = []
    if parts:
        segments.append(" · ".join(parts))
    if isinstance(ci_basis, str) and ci_basis:
        level = ci_level_percent(alpha)
        level_part = f", уровень {level}%" if level else ""
        segments.append(f"границы ДИ — {ci_basis.replace('_', ' ')}{level_part}")
    if not segments:
        return None
    return "Метод: " + " · ".join(segments)


def lag_unit_line(order_source: Any, frequency: Any) -> str:
    """Лаг и его единица из фактического порядка наблюдений (SVIS-07:
    «лаг и его единица»). Порядок строк главнее частоты (лаг -- соседний
    шаг наблюдений, не календарная длительность)."""
    if order_source == "time_column" and isinstance(frequency, str) and frequency:
        return f"Лаг — один шаг сетки ({frequency})"
    if order_source == "time_column":
        return "Лаг — один соседний шаг наблюдений (сетка нерегулярна)"
    return "Лаг — один соседний шаг наблюдений (порядок строк)"


# ── IH: estimator, baseline, FDR, знаменатели, NA-бины ───────────────


def ih_estimator_line(
    estimator: Any,
    baseline_method: Any,
    fdr_method: Any,
    permutations: Any,
    target_bins: Any,
) -> Optional[str]:
    """Строка оценщика IH из фактов ответа (SVIS-07: «estimator и
    ограничения»). Без фактов -- честное None."""
    if not (isinstance(estimator, str) and estimator):
        return None
    head = "MI по биннам"
    if isinstance(target_bins, (int, float)) and not isinstance(target_bins, bool):
        head = f"MI по биннам (цель: {int(target_bins)} бинов)"
    parts: list[str] = []
    if isinstance(baseline_method, str) and baseline_method:
        n_permutations = ""
        if (
            isinstance(permutations, (int, float))
            and not isinstance(permutations, bool)
        ):
            n_permutations = f" ({int(permutations)} перестановок)"
        parts.append(f"baseline — перестановочный{n_permutations}")
    if isinstance(fdr_method, str) and fdr_method:
        if fdr_method == "benjamini_hochberg":
            parts.append("p→q — FDR Бенджамини–Хохберга")
        else:
            parts.append(f"p→q — {fdr_method}")
    if not parts:
        return None
    return f"{head} · " + " · ".join(parts)


def ih_missing_bin_label(label: Any) -> str:
    """NA-бин назван явно (SVIS-07: «пропуски»); «nan»/«NaT» не выглядят
    категорией данных."""
    if label is None:
        return "Пропуски (NA)"
    text = str(label).strip().lower()
    if text in {"", "nan", "nat", "none", "null"}:
        return "Пропуски (NA)"
    return str(label)


def conditional_denominator_line(counts: Any) -> Optional[str]:
    """Знаменатели строк условной карты (SVIS-07: «знаменатели»).
    Пусто/None -- честное отсутствие (legacy-ответы)."""
    if not isinstance(counts, (list, tuple)) or not counts:
        return None
    values: list[int] = []
    for item in counts:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            return None
        values.append(int(item))
    return "Знаменатель строки (наблюдений): " + " · ".join(str(v) for v in values)


# ── Сезонность и структурные сдвиги: подписи методов ─────────────────


def phase_bounds_label(basis: Any) -> Optional[str]:
    """Подпись границ фазового профиля из факта движка (SVIS-07: ось
    времени/периода и честные интервалы). «normal_1_96_se» -- маржин
    1,96·SE; без факта -- None (не выдуманный «95%»)."""
    if basis == "normal_1_96_se":
        return "Границы: среднее ±1,96·SE по фазе (~95%, нормальная аппроксимация)"
    return None


def structural_method_line(
    model: Any,
    penalty_multiplier: Any,
    cusum_level: Any,
    p_adjust_method: Any,
    alpha: Any,
) -> str:
    """Строка метода структурных сдвигов из фактов ответа (SVIS-07:
    «пороги/метод»)."""
    parts: list[str] = []
    if isinstance(model, str) and model == "piecewise_linear":
        penalty = ""
        if (
            isinstance(penalty_multiplier, (int, float))
            and not isinstance(penalty_multiplier, bool)
        ):
            penalty = f", штраф ×{_format_ru_decimal(float(penalty_multiplier), 2)}"
        parts.append(f"кусочно-линейная модель (PELT{penalty})")
    if isinstance(cusum_level, (int, float)) and not isinstance(cusum_level, bool):
        percent = _format_ru_decimal(float(cusum_level) * 100.0, 1)
        parts.append(f"CUSUM (границы {percent}%)")
    head = ("Метод: " + " · ".join(parts)) if parts else "Метод: кусочно-линейная диагностика"
    tail = ""
    if p_adjust_method == "holm" and isinstance(alpha, (int, float)) and not isinstance(alpha, bool):
        tail = f" · p после поправки Холма при α={_format_ru_decimal(float(alpha), 2)}"
    elif p_adjust_method == "holm":
        tail = " · p после поправки Холма"
    return head + tail


# ── Отбор признаков: VIF-зажим и различение связи/причинности ────────


def vif_display_text(vif: Any, vif_infinite: Any, threshold: Any) -> str:
    """Честный VIF (SVIS-04-паттерн «честный зажим со счётчиком»):
    «∞» и «не рассчитан» не подменяются числами."""
    if vif_infinite is True:
        if isinstance(threshold, (int, float)) and not isinstance(threshold, bool):
            return f"∞ — показано на высоте 2×порога ({_format_ru_decimal(float(threshold), 2)})"
        return "∞ — показано на высоте 2×порога"
    if vif is None or (isinstance(vif, float) and not math.isfinite(float(vif))):
        return "не рассчитан"
    return _format_ru_decimal(float(vif), 2)


# ── Распределение и валидация: знаменатели ───────────────────────────


def distribution_bins_line(bins: Any, requested_bins: Any) -> Optional[str]:
    """Факт подстройки числа интервалов (SVIS-07: honest bins). Совпадение
    -- отсутствие строки (без лишнего шума)."""
    if not (
        isinstance(bins, (int, float)) and not isinstance(bins, bool)
        and isinstance(requested_bins, (int, float)) and not isinstance(requested_bins, bool)
    ):
        return None
    if int(bins) == int(requested_bins):
        return None
    return f"Интервалов: {int(bins)} (запрошено {int(requested_bins)})"


def validation_denominator_line(unused_observations: Any, test_coverage: Any) -> str:
    """Знаменатели стратегии валидации из фактов ответа."""
    unused = (
        int(unused_observations)
        if isinstance(unused_observations, (int, float))
        and not isinstance(unused_observations, bool)
        else 0
    )
    coverage = (
        float(test_coverage)
        if isinstance(test_coverage, (int, float))
        and not isinstance(test_coverage, bool)
        else 0.0
    )
    return (
        f"Не использовано наблюдений: {unused} · "
        f"покрытие тестом: {_format_ru_decimal(coverage, 1)}%"
    )


# ── Fold-важность: метод, усреднение, единица ────────────────────────


def fold_importance_method_line(
    aggregation: Any,
    importance_source: Any,
    n_folds: Any,
) -> Optional[str]:
    """Строка метода fold-важности из фактов ответа (SVIS-07: «метод,
    усреднение и число folds, единица/нормировка»). Uncertainty честно
    НЕ строится: разброс не вычисляется движком. Без фактов -- None."""
    if aggregation != "mean_of_within_fold_shares":
        return None
    source = (
        importance_source
        if isinstance(importance_source, str) and importance_source
        else "feature_importances_"
    )
    if source == "model.feature_importances_":
        method_label = "MDI (feature_importances_ модели в каждом fold)"
    else:
        method_label = f"важность ({source})"
    folds = ""
    if isinstance(n_folds, (int, float)) and not isinstance(n_folds, bool):
        folds = f" по {int(n_folds)} fold(ам)"
    return (
        f"Метод: {method_label} · усреднение — средняя внутри-fold доля"
        f"{folds} · единица — доля (сумма долей fold = 100%)"
    )
