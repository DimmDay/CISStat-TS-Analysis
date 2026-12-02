// packages/ui/lib/scientificModelingSource.ts
//
// SVIS-08 — presenter-слой pgv.scientific_modeling_source/1: честные
// подписи источников моделирования и прогнозирования из фактических
// данных producer'а (план upgrade_science_visual.md §6 SVIS-08).
//
// Источники фактов:
//  - направление «лучше» — явная строка из факта метрики (не цвет;
//    DoD «выбор лучших не кодируется одним цветом»);
//  - условия сопоставимости сравнения — поля пула бэктестов
//    (objective/horizon/n_folds/strategy/cohort_id/evaluation_scale);
//  - срез (cutoff) — последняя ФАКТИЧЕСКАЯ метка истории выпуска;
//  - сводка границ интервала — только численные конечные lower И upper
//    (None не считается имеющимся; DoD «bounds не фабрикуются и не
//    подменяются нулями»);
//  - винтаж «ожидаемой точности» — expected_accuracy_source выпуска;
//  - отсутствие факта — честное отсутствие (null/«—»), не выдумка.
//
// Функции чистые, детерминированные, без состояния/времени/сети.
// Зеркало backend-строк гвардится корпусом
// scripts/svis08/fixtures/modeling_source_fixtures.json (общий корпус с
// tests/unit/test_svis08_modeling_meta.py) и HTTP-тестом
// tests/api/test_svis08_modeling_http.py.

// ── Контракт ─────────────────────────────────────────────────────────

export const SP_MODELING_SOURCE_VERSION = "pgv.scientific_modeling_source/1";
export const SVIS08_PGV_TASK = "SVIS-08";

/** Ошибки прогноза — все «ниже — лучше» (spec_forecasting2 §5.4). */
export const LOWER_IS_BETTER_METRICS = [
  "mae", "rmse", "mse", "mape", "mase", "smape", "rmsse",
] as const;

export const METRIC_DIRECTION_LOWER = "ниже — лучше";

/** Честные ru-имена методов интервала (фактический ci_method выпуска). */
export const CI_METHOD_LABELS: Record<string, string> = {
  analytic: "аналитический",
  parametric_simulation: "параметрическая симуляция",
  native_adapter: "адаптер модели",
  empirical_oof_quantile: "эмпирические OOF-квантили",
};

// ── Честные ru-числа (без locale-зависимости) ────────────────────────

function formatRuDecimal(value: number, digits: number): string {
  return value.toFixed(digits).replace(".", ",");
}

function isFiniteNumber(value: unknown): value is number {
  return (
    typeof value === "number" &&
    Number.isFinite(value)
  );
}

// ── Направление метрики и сортировка сравнения ───────────────────────

/** Направление «лучше» для ошибочных метрик; неизвестная — null. */
export function metricDirectionNote(
  metric: string | null | undefined,
): string | null {
  if (typeof metric !== "string") return null;
  const normalized = metric.trim().toLowerCase();
  if (!normalized) return null;
  if ((LOWER_IS_BETTER_METRICS as readonly string[]).includes(normalized)) {
    return METRIC_DIRECTION_LOWER;
  }
  return null;
}

/** Сортировка сравнения — ТЕКСТОМ (DoD «выбор лучших не кодируется
 * одним цветом»); неизвестная метрика — null. */
export function comparisonSortNote(
  metric: string | null | undefined = "mase",
): string | null {
  if (typeof metric !== "string" || !metric.trim()) return null;
  const normalized = metric.trim().toLowerCase();
  const direction = metricDirectionNote(normalized);
  if (direction === null) return null;
  return `Сортировка: ${normalized.toUpperCase()} по возрастанию (${direction})`;
}

// ── Сравнение: условия сопоставимости пула ───────────────────────────

function distinctValues(values: unknown[]): unknown[] {
  const distinct: unknown[] = [];
  for (const value of values) {
    if (!distinct.some((existing) => existing === value)) {
      distinct.push(value);
    }
  }
  return distinct;
}

function poolValues(
  models: Array<Record<string, unknown>>,
  key: string,
): unknown[] {
  return models
    .map((model) => model[key])
    .filter((value) => value !== undefined && value !== null);
}

function conflictLine(title: string, distinct: unknown[], verb = "различается"): string {
  const shown = distinct.map((value) => String(value)).join(" / ");
  return `${title}: ${verb} по моделям (${shown}) — условия сопоставимости нарушены`;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

/** Условия сопоставимости данных/folds/цели из фактических полей пула;
 * расхождение — явная строка нарушения; legacy — честное «не заявлено»;
 * пустой пул — пустой список. */
export function comparisonConditionsLines(
  models: Array<Record<string, unknown>>,
): string[] {
  if (!models || models.length === 0) return [];
  const lines: string[] = [];

  const objectives = distinctValues(poolValues(models, "objective"));
  if (objectives.length === 1) {
    lines.push(`Цель (objective): ${String(objectives[0])}`);
  } else if (objectives.length > 1) {
    lines.push(conflictLine("Цель (objective)", objectives));
  } else {
    lines.push("Цель (objective): не заявлена (legacy-ответ)");
  }

  const horizons = distinctValues(poolValues(models, "horizon"));
  if (horizons.length === 1) {
    lines.push(`Горизонт: ${String(horizons[0])} шагов`);
  } else if (horizons.length > 1) {
    lines.push(conflictLine("Горизонт", horizons));
  } else {
    lines.push("Горизонт: не заявлен (legacy-ответ)");
  }

  const folds = distinctValues(poolValues(models, "n_folds"));
  const strategies = distinctValues(poolValues(models, "strategy"));
  if (folds.length === 1 && strategies.length === 1) {
    lines.push(`Folds: ${String(folds[0])} (стратегия ${String(strategies[0])})`);
  } else if (folds.length === 1 && strategies.length > 1) {
    lines.push(
      `${conflictLine("Стратегия folds", strategies)} (число folds: ${String(folds[0])})`,
    );
  } else if (folds.length > 1) {
    lines.push(conflictLine("Folds", folds, "различаются"));
  } else {
    lines.push("Folds: не заявлены (legacy-ответ)");
  }

  const scales = distinctValues(
    models.map((model) => {
      const preprocessing = model["preprocessing"];
      if (!isRecord(preprocessing)) return null;
      const scale = preprocessing["evaluation_scale"];
      return scale === undefined || scale === null ? null : scale;
    }).filter((value) => value !== null),
  );
  if (scales.length === 1) {
    lines.push(`Шкала оценки: ${String(scales[0])}`);
  } else if (scales.length > 1) {
    lines.push(conflictLine("Шкала оценки", scales));
  } else {
    lines.push("Шкала оценки: не заявлена (legacy-ответ)");
  }

  const cohorts = distinctValues(poolValues(models, "cohort_id"));
  if (cohorts.length === 1) {
    lines.push(`Cohort: ${String(cohorts[0])}`);
  } else if (cohorts.length > 1) {
    lines.push(conflictLine("Cohort", cohorts));
  }
  return lines;
}

// ── OOF: источник и границы folds ────────────────────────────────────

/** Строки источника OOF-вида из фактических полей бэктеста; отсутствие
 * факта — отсутствие строки. Границы folds названы всегда. */
export function oofSourceLines(
  backtest: Record<string, unknown>,
): string[] {
  const lines: string[] = [];
  const modelName = backtest["model_name"];
  const modelId = backtest["model_id"];
  if (modelName || modelId) {
    if (modelName && modelId) {
      lines.push(`Модель: ${String(modelName)} (${String(modelId)})`);
    } else {
      lines.push(`Модель: ${String(modelName ?? modelId)}`);
    }
  }
  const nFolds = backtest["n_folds"];
  const strategy = backtest["strategy"];
  if (nFolds !== undefined && nFolds !== null && strategy) {
    lines.push(`Folds: ${String(nFolds)} · стратегия ${String(strategy)}`);
  } else if (nFolds !== undefined && nFolds !== null) {
    lines.push(`Folds: ${String(nFolds)}`);
  } else if (strategy) {
    lines.push(`Стратегия: ${String(strategy)}`);
  }
  const horizon = backtest["horizon"];
  if (horizon !== undefined && horizon !== null) {
    lines.push(`Горизонт: ${String(horizon)} шагов (fixed-origin)`);
  }
  const objective = backtest["objective"];
  if (objective) {
    lines.push(`Objective: ${String(objective)}`);
  }
  lines.push("Пунктирные вертикали — границы folds (test_start)");
  return lines;
}

/** Метка границы fold'а; номер отсутствует — честное «fold →». */
export function foldBoundaryLabel(
  point: Record<string, unknown>,
): string {
  const fold = point["fold"];
  if (fold === undefined || fold === null) return "fold →";
  return `fold ${String(fold)} →`;
}

// ── Forecast: срез и честная лента интервала ─────────────────────────

/** Срез (cutoff/origin) — последняя фактическая метка истории; нет
 * истории — null. */
export function forecastCutoffLine(
  run: Record<string, unknown>,
): string | null {
  const history = run["history"];
  if (!isRecord(history)) return null;
  const labels = history["labels"];
  if (!Array.isArray(labels) || labels.length === 0) return null;
  const last = labels[labels.length - 1];
  if (last === undefined || last === null || String(last) === "") return null;
  return `Срез (cutoff): ${String(last)} · дальше — прогноз`;
}

export interface IntervalBoundsSummary {
  n_points: number;
  n_with_bounds: number;
  n_missing_bounds: number;
}

/** Сводка границ из фактических точек: граница имеется только при
 * численных конечных lower И upper (нули не фабрикуются). */
export function intervalBoundsSummary(
  points: Array<Record<string, unknown>>,
): IntervalBoundsSummary {
  const nPoints = points ? points.length : 0;
  let nWith = 0;
  for (const point of points ?? []) {
    if (!isRecord(point)) continue;
    const lower = point["ci_lower"];
    const upper = point["ci_upper"];
    if (isFiniteNumber(lower) && isFiniteNumber(upper)) {
      nWith += 1;
    }
  }
  return {
    n_points: nPoints,
    n_with_bounds: nWith,
    n_missing_bounds: nPoints - nWith,
  };
}

function levelPercentText(alpha: unknown): string | null {
  if (!isFiniteNumber(alpha)) return null;
  if (!(alpha > 0 && alpha < 1)) return null;
  const level = (1 - alpha) * 100;
  if (Number.isInteger(level)) return String(level);
  return formatRuDecimal(level, 1);
}

/** Честная подпись ленты: полная — уровень+метод; нет границ — «лента
 * не строится»; частичная — «лента не фабрикуется»; нет точек — null. */
export function intervalRibbonNote(
  ciMethod: unknown,
  alphaEffective: unknown,
  bounds: Partial<IntervalBoundsSummary> | null | undefined,
): string | null {
  const nPoints = Number(bounds?.n_points ?? 0);
  if (!(nPoints > 0)) return null;
  let methodText: string;
  if (typeof ciMethod === "string" && CI_METHOD_LABELS[ciMethod]) {
    methodText = CI_METHOD_LABELS[ciMethod];
  } else if (typeof ciMethod === "string" && ciMethod) {
    methodText = ciMethod;
  } else {
    methodText = "метод не назван";
  }
  const levelText = levelPercentText(alphaEffective);
  const nWith = Number(bounds?.n_with_bounds ?? 0);
  const nMissing = Number(bounds?.n_missing_bounds ?? 0);
  if (nWith === 0) {
    return `Границы интервала отсутствуют (метод: ${methodText}) — лента не строится`;
  }
  if (nMissing > 0) {
    return `Границы частично отсутствуют (${nMissing} из ${nPoints} шагов) — лента не фабрикуется`;
  }
  if (levelText === null) {
    return `Лента — интервал (метод: ${methodText})`;
  }
  return `Лента — интервал (${levelText}%, метод: ${methodText})`;
}

// ── Панель: выбор сущностей и честная точка ──────────────────────────

/** Выбранный набор сущностей — явная строка; нет сущностей — null. */
export function panelSelectionNote(
  selected: number | null | undefined,
  total: number | null | undefined,
): string | null {
  if (typeof selected !== "number" || typeof total !== "number") return null;
  if (total <= 0) return null;
  return `Показано сущностей: ${selected} из ${total} (выбор пользователя)`;
}

/** Отсутствующая/нечисловая точка — «—»; число — ru с 2 знаками
 * (паритет с Python .2f на корпусе SVIS-08; half-tie не используется). */
export function panelPointDisplay(value: unknown): string {
  if (!isFiniteNumber(value)) return "—";
  return formatRuDecimal(value, 2);
}

// ── Ожидаемая точность: винтаж и зрелость горизонтов ─────────────────

/** Винтаж метрик из expected_accuracy_source; источник отсутствует —
 * null (строка не фабрикуется). */
export function accuracySourceLine(
  run: Record<string, unknown>,
): string | null {
  const source = run["expected_accuracy_source"];
  if (!isRecord(source)) return null;
  const parts: string[] = [];
  const runId = source["backtest_run_id"];
  if (runId) parts.push(`бэктест ${String(runId)}`);
  const horizon = source["backtest_horizon"];
  if (horizon !== undefined && horizon !== null) {
    parts.push(`горизонт ${String(horizon)}`);
  }
  const nFolds = source["n_folds"];
  const method = source["validation_method"];
  if (nFolds !== undefined && nFolds !== null && method) {
    parts.push(`folds ${String(nFolds)} (${String(method)})`);
  } else if (nFolds !== undefined && nFolds !== null) {
    parts.push(`folds ${String(nFolds)}`);
  } else if (method) {
    parts.push(`метод ${String(method)}`);
  }
  const createdAt = source["card_created_at"];
  if (createdAt) parts.push(`карта от ${String(createdAt)}`);
  if (parts.length === 0) return null;
  return `Метрики — ${parts.join(" · ")}`;
}

/** Зрелость горизонтов: бэктест vs прогноз; отсутствие факта — null. */
export function horizonMaturityNote(
  source: Record<string, unknown> | null | undefined,
  forecastHorizon: number | null | undefined,
): string | null {
  if (!isRecord(source)) return null;
  const backtestHorizon = source["backtest_horizon"];
  if (backtestHorizon === undefined || backtestHorizon === null) return null;
  if (!isFiniteNumber(forecastHorizon)) return null;
  if (Number(backtestHorizon) === forecastHorizon) {
    return `Горизонт бэктеста совпадает с горизонтом прогноза (${String(backtestHorizon)})`;
  }
  return (
    `Горизонт бэктеста ${String(backtestHorizon)} ≠ горизонту прогноза ` +
    `${String(forecastHorizon)} — зрелость горизонтов различается`
  );
}

// ── Sensitivity: параметры комбинации постоянным текстом ─────────────

/** Параметры комбинации веера — постоянный текст, детерминированный
 * порядок ключей; пустые параметры — пустая строка. */
export function sensitivityParamsText(
  params: Record<string, unknown> | null | undefined,
): string {
  if (!isRecord(params)) return "";
  const parts = Object.keys(params)
    .sort()
    .map((key) => `${key}=${JSON.stringify(params[key] ?? null)}`);
  return parts.join(" · ");
}
