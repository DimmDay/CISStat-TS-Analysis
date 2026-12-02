# apps/api/scientific_modeling_meta.py
"""SVIS-08 -- честные метаданные источников моделирования и
прогнозирования для экрана и будущей печати (план
upgrade_science_visual.md §6 SVIS-08; DoD «числовые и геометрические
проверки + SOURCE-акт», «bounds не фабрикуются и не подменяются
нулями», «выбор лучших не кодируется одним цветом»).

Правила слоя (паритет SVIS-05/06/07):

- факты строятся ИЗ ОТВЕТА producer'а (пул бэктестов, выпуск прогноза,
  панельный ответ), НЕ из значений колонки и не константами экрана;
- направление «лучше» -- явная строка из факта метрики; неизвестная
  метрика -- None (не выдуманное направление);
- условия сопоставимости сравнения (цель/горизонт/folds/шкала/cohort)
  -- из фактических полей пула; расхождение -- явная строка «условия
  сопоставимости нарушены»; legacy-ответ -- честное «не заявлено»;
  выбор лучшей выражен сортировкой и текстом, НЕ цветом;
- сводка границ интервала -- из ФАКТИЧЕСКИХ точек: граница считается
  имеющейся только при численных конечных lower И upper; отсутствующая
  лента -- «лента не строится», частичная -- «лента не фабрикуется»;
- отсутствующая панельная точка -- «—», не 0 (подмена нулём запрещена);
- винтаж «ожидаемой точности» (D12/accuracy) -- из
  expected_accuracy_source ответа (run/горизонт/folds/метод/карта);
  отсутствие источника -- честное отсутствие строки (§5.4);
- модуль чистый stdlib (без numpy/pandas), детерминированный,
  без состояния и времени -- presenter/печатная сторона получает
  одинаковые строки из одинаковых фактов.
"""

from __future__ import annotations

import json
import math
from typing import Any, Mapping, Optional, Sequence

__all__ = [
    "SP_MODELING_SOURCE_VERSION",
    "SVIS08_PGV_TASK",
    "LOWER_IS_BETTER_METRICS",
    "METRIC_DIRECTION_LOWER",
    "CI_METHOD_LABELS",
    "metric_direction_note",
    "comparison_sort_note",
    "comparison_conditions_lines",
    "oof_source_lines",
    "fold_boundary_label",
    "forecast_cutoff_line",
    "interval_bounds_summary",
    "interval_ribbon_note",
    "panel_selection_note",
    "panel_point_display",
    "accuracy_source_line",
    "horizon_maturity_note",
    "sensitivity_params_text",
]

SP_MODELING_SOURCE_VERSION = "pgv.scientific_modeling_source/1"
SVIS08_PGV_TASK = "SVIS-08"

# ── Направление «лучше»: факт метрики, не цвет ────────────────────────

#: Ошибки прогноза -- все «ниже — лучше» (spec_forecasting2 §5.4).
LOWER_IS_BETTER_METRICS = ("mae", "rmse", "mse", "mape", "mase", "smape", "rmsse")

METRIC_DIRECTION_LOWER = "ниже — лучше"

#: Честные ru-имена методов интервала (фактический ci_method выпуска).
CI_METHOD_LABELS = {
    "analytic": "аналитический",
    "parametric_simulation": "параметрическая симуляция",
    "native_adapter": "адаптер модели",
    "empirical_oof_quantile": "эмпирические OOF-квантили",
}


def _format_ru_decimal(value: float, digits: int = 2) -> str:
    """Детерминированное ru-число с запятой (без locale-зависимости).

    Граничные half-tie случаи не используются корпусом: Python-формат
    (.2f, half-even) и JS toFixed (ties-away) совпадают на выбранных
    значениях (паритет проверен корпусом SVIS-08)."""
    text = f"{value:.{digits}f}"
    return text.replace(".", ",")


def metric_direction_note(metric: Any) -> Optional[str]:
    """Направление «лучше» для ОШИБОЧНЫХ метрик -- «ниже — лучше»;
    неизвестная/пустая метрика -- None (направление не выдумывается)."""
    if not isinstance(metric, str):
        return None
    normalized = metric.strip().lower()
    if normalized in LOWER_IS_BETTER_METRICS:
        return METRIC_DIRECTION_LOWER
    return None


def comparison_sort_note(metric: Any = "mase") -> Optional[str]:
    """Сортировка сравнения выражена ТЕКСТОМ (DoD «выбор лучших не
    кодируется одним цветом»); неизвестная метрика -- None."""
    if not isinstance(metric, str) or not metric.strip():
        return None
    normalized = metric.strip().lower()
    direction = metric_direction_note(normalized)
    if direction is None:
        return None
    return f"Сортировка: {normalized.upper()} по возрастанию ({direction})"


# ── Сравнение: условия сопоставимости пула ────────────────────────────


def _pool_values(models: Sequence[Mapping[str, Any]], key: str) -> list[Any]:
    values: list[Any] = []
    for model in models:
        value = model.get(key)
        if value is not None:
            values.append(value)
    return values


def _distinct_values(values: Sequence[Any]) -> list[Any]:
    distinct: list[Any] = []
    for value in values:
        if value not in distinct:
            distinct.append(value)
    return distinct


def _conflict_line(title: str, distinct: Sequence[Any], verb: str = "различается") -> str:
    shown = " / ".join(str(value) for value in distinct)
    return f"{title}: {verb} по моделям ({shown}) — условия сопоставимости нарушены"


def comparison_conditions_lines(models: Sequence[Mapping[str, Any]]) -> list[str]:
    """Условия сопоставимости данных/folds/цели из фактических полей
    пула бэктестов (DoD SVIS-08 «условия сопоставимости»). Пустой пул --
    пустой список (нечего утверждать); расхождение значений -- явная
    строка нарушения; отсутствие поля во всём пуле -- честное «не
    заявлено (legacy-ответ)»."""
    if not models:
        return []
    lines: list[str] = []
    objective_values = _distinct_values(_pool_values(models, "objective"))
    if len(objective_values) == 1:
        lines.append(f"Цель (objective): {objective_values[0]}")
    elif len(objective_values) > 1:
        lines.append(_conflict_line("Цель (objective)", objective_values))
    else:
        lines.append("Цель (objective): не заявлена (legacy-ответ)")

    horizon_values = _distinct_values(_pool_values(models, "horizon"))
    if len(horizon_values) == 1:
        lines.append(f"Горизонт: {horizon_values[0]} шагов")
    elif len(horizon_values) > 1:
        lines.append(_conflict_line("Горизонт", horizon_values))
    else:
        lines.append("Горизонт: не заявлен (legacy-ответ)")

    fold_values = _distinct_values(_pool_values(models, "n_folds"))
    strategies = _distinct_values(_pool_values(models, "strategy"))
    if len(fold_values) == 1 and len(strategies) == 1:
        lines.append(f"Folds: {fold_values[0]} (стратегия {strategies[0]})")
    elif len(fold_values) == 1 and len(strategies) > 1:
        lines.append(
            _conflict_line("Стратегия folds", strategies)
            + f" (число folds: {fold_values[0]})"
        )
    elif len(fold_values) > 1:
        lines.append(_conflict_line("Folds", fold_values, verb="различаются"))
    else:
        lines.append("Folds: не заявлены (legacy-ответ)")

    scale_values = _distinct_values(
        [
            value
            for value in (
                (model.get("preprocessing") or {}).get("evaluation_scale")
                if isinstance(model.get("preprocessing"), Mapping)
                else None
                for model in models
            )
            if value is not None
        ]
    )
    if len(scale_values) == 1:
        lines.append(f"Шкала оценки: {scale_values[0]}")
    elif len(scale_values) > 1:
        lines.append(_conflict_line("Шкала оценки", scale_values))
    else:
        lines.append("Шкала оценки: не заявлена (legacy-ответ)")

    cohort_values = _distinct_values(_pool_values(models, "cohort_id"))
    if len(cohort_values) == 1:
        lines.append(f"Cohort: {cohort_values[0]}")
    elif len(cohort_values) > 1:
        lines.append(_conflict_line("Cohort", cohort_values))
    return lines


# ── OOF: источник и границы folds ─────────────────────────────────────


def oof_source_lines(backtest: Mapping[str, Any]) -> list[str]:
    """Строки источника OOF-вида (DoD «model/run/fold/origin/horizon»)
    из фактических полей бэктеста; отсутствие факта -- отсутствие строки
    (не фабрикация). Границы folds названы всегда (геометрия вида)."""
    lines: list[str] = []
    model_name = backtest.get("model_name")
    model_id = backtest.get("model_id")
    if model_name or model_id:
        name = str(model_name) if model_name else str(model_id)
        if model_name and model_id:
            lines.append(f"Модель: {model_name} ({model_id})")
        else:
            lines.append(f"Модель: {name}")
    n_folds = backtest.get("n_folds")
    strategy = backtest.get("strategy")
    if n_folds is not None and strategy:
        lines.append(f"Folds: {n_folds} · стратегия {strategy}")
    elif n_folds is not None:
        lines.append(f"Folds: {n_folds}")
    elif strategy:
        lines.append(f"Стратегия: {strategy}")
    horizon = backtest.get("horizon")
    if horizon is not None:
        lines.append(f"Горизонт: {horizon} шагов (fixed-origin)")
    objective = backtest.get("objective")
    if objective:
        lines.append(f"Objective: {objective}")
    lines.append("Пунктирные вертикали — границы folds (test_start)")
    return lines


def fold_boundary_label(point: Mapping[str, Any]) -> str:
    """Метка границы fold'а на OOF-виде; номер отсутствует -- честное
    «fold →» (номер не фабрикуется)."""
    fold = point.get("fold")
    if fold is None:
        return "fold →"
    return f"fold {fold} →"


# ── Forecast: срез и честная лента интервала ──────────────────────────


def forecast_cutoff_line(run: Mapping[str, Any]) -> Optional[str]:
    """Срез (cutoff/origin) -- последняя ФАКТИЧЕСКАЯ метка истории
    (DoD «cutoff/origin»); нет истории -- None (не выдумка)."""
    history = run.get("history") or {}
    labels = history.get("labels") if isinstance(history, Mapping) else None
    if not labels:
        return None
    last = list(labels)[-1]
    if last is None or str(last) == "":
        return None
    return f"Срез (cutoff): {last} · дальше — прогноз"


def interval_bounds_summary(points: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    """Сводка границ интервала из ФАКТИЧЕСКИХ точек: граница имеется
    только при численных конечных lower И upper (None/нечисловое -- нет;
    нули не фабрикуются)."""
    n_points = len(points)
    n_with = 0
    for point in points:
        lower = point.get("ci_lower")
        upper = point.get("ci_upper")
        has_bounds = (
            isinstance(lower, (int, float))
            and not isinstance(lower, bool)
            and math.isfinite(float(lower))
            and isinstance(upper, (int, float))
            and not isinstance(upper, bool)
            and math.isfinite(float(upper))
        )
        if has_bounds:
            n_with += 1
    return {
        "n_points": n_points,
        "n_with_bounds": n_with,
        "n_missing_bounds": n_points - n_with,
    }


def _level_percent_text(alpha: Any) -> Optional[str]:
    """Уровень интервала из ФАКТИЧЕСКОГО alpha (паритет
    scientific_eda_meta.ci_level_percent)."""
    if not isinstance(alpha, (int, float)) or isinstance(alpha, bool):
        return None
    value = float(alpha)
    if not math.isfinite(value) or not (0.0 < value < 1.0):
        return None
    level = (1.0 - value) * 100.0
    if float(level).is_integer():
        return str(int(level))
    return _format_ru_decimal(level, 1)


def interval_ribbon_note(
    ci_method: Any, alpha_effective: Any, bounds: Mapping[str, int],
) -> Optional[str]:
    """Честная подпись ленты интервала (DoD «реальная лента между lower
    и upper», «отсутствие границ»): полная -- уровень+метод; нет границ
    -- «лента не строится»; частичная -- «лента не фабрикуется»; нет
    точек -- None (нечего утверждать). Метод без ru-имени -- фактическое
    значение (не выдумка)."""
    n_points = int(bounds.get("n_points") or 0)
    if n_points <= 0:
        return None
    if isinstance(ci_method, str) and ci_method in CI_METHOD_LABELS:
        method_text = CI_METHOD_LABELS[ci_method]
    elif isinstance(ci_method, str) and ci_method:
        method_text = ci_method
    else:
        method_text = "метод не назван"
    level_text = _level_percent_text(alpha_effective)
    n_with = int(bounds.get("n_with_bounds") or 0)
    n_missing = int(bounds.get("n_missing_bounds") or 0)
    if n_with == 0:
        return (
            f"Границы интервала отсутствуют (метод: {method_text})"
            " — лента не строится"
        )
    if n_missing > 0:
        return (
            f"Границы частично отсутствуют ({n_missing} из {n_points} шагов)"
            " — лента не фабрикуется"
        )
    if level_text is None:
        return f"Лента — интервал (метод: {method_text})"
    return f"Лента — интервал ({level_text}%, метод: {method_text})"


# ── Панель: выбор сущностей и честная точка ───────────────────────────


def panel_selection_note(selected: Any, total: Any) -> Optional[str]:
    """Выбранный набор сущностей -- явная строка (DoD «выбранная
    entity/набор сущностей»); нет сущностей -- None."""
    if not isinstance(selected, int) or isinstance(selected, bool):
        return None
    if not isinstance(total, int) or isinstance(total, bool):
        return None
    if total <= 0:
        return None
    return f"Показано сущностей: {selected} из {total} (выбор пользователя)"


def panel_point_display(value: Any) -> str:
    """Отсутствующая/нечисловая точка -- «—» (DoD «не подменяются
    нулями»); число -- детерминированное ru-представление с 2 знаками."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return "—"
    number = float(value)
    if not math.isfinite(number):
        return "—"
    return _format_ru_decimal(number, 2)


# ── Ожидаемая точность: винтаж и зрелость горизонтов ─────────────────


def accuracy_source_line(run: Mapping[str, Any]) -> Optional[str]:
    """Винтаж метрик «ожидаемой точности» из expected_accuracy_source
    (DoD «D12/accuracy -- vintage факта/прогноза»); источник отсутствует
    -- None (строка не фабрикуется)."""
    source = run.get("expected_accuracy_source")
    if not isinstance(source, Mapping):
        return None
    parts: list[str] = []
    run_id = source.get("backtest_run_id")
    if run_id:
        parts.append(f"бэктест {run_id}")
    horizon = source.get("backtest_horizon")
    if horizon is not None:
        parts.append(f"горизонт {horizon}")
    n_folds = source.get("n_folds")
    method = source.get("validation_method")
    if n_folds is not None and method:
        parts.append(f"folds {n_folds} ({method})")
    elif n_folds is not None:
        parts.append(f"folds {n_folds}")
    elif method:
        parts.append(f"метод {method}")
    created_at = source.get("card_created_at")
    if created_at:
        parts.append(f"карта от {created_at}")
    if not parts:
        return None
    return "Метрики — " + " · ".join(parts)


def horizon_maturity_note(
    source: Any, forecast_horizon: Any,
) -> Optional[str]:
    """Зрелость горизонтов: бэктест-горизонт vs горизонт прогноза
    (DoD «зрелость горизонтов»); отсутствие факта -- None."""
    if not isinstance(source, Mapping):
        return None
    backtest_horizon = source.get("backtest_horizon")
    if backtest_horizon is None:
        return None
    if not isinstance(forecast_horizon, (int, float)) or isinstance(
        forecast_horizon, bool,
    ):
        return None
    if float(backtest_horizon) == float(forecast_horizon):
        return f"Горизонт бэктеста совпадает с горизонтом прогноза ({backtest_horizon})"
    return (
        f"Горизонт бэктеста {backtest_horizon} ≠ горизонту прогноза "
        f"{forecast_horizon} — зрелость горизонтов различается"
    )


# ── Sensitivity: параметры комбинации постоянным текстом ─────────────


def sensitivity_params_text(params: Mapping[str, Any]) -> str:
    """Параметры комбинации веера -- постоянный текст (§5.4: смысл без
    наведения), детерминированный порядок ключей; пустые параметры --
    пустая строка (не выдумка)."""
    if not isinstance(params, Mapping):
        return ""
    parts = [
        f"{key}={json.dumps(params[key], ensure_ascii=False, sort_keys=True)}"
        for key in sorted(params)
    ]
    return " · ".join(parts)
