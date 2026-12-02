// packages/ui/lib/scientificPreprocessingSource.ts
//
// SVIS-06 — presenter-слой pgv.scientific_preprocessing_source/1:
// честные подписи осей/шкал остановок «Предобработки» из фактических
// данных producer'а (план upgrade_science_visual.md §6 SVIS-06).
//
// Источники фактов:
//  - units признака — ТОЛЬКО доверенный слой SVIS-02 (конверт ответа,
//    scientific_preprocessing_meta.py на backend; здесь без угадывания);
//  - метод преобразования / recommended_method / frequency-алиас /
//    окно диагностики — факты ответа producer'а;
//  - отсутствие факта — честная причина (закрытый набор SVIS-01 через
//    UNIT_REASON_LABELS SVIS-04), не «0» и не выдуманная подпись.
//
// Функции чистые, детерминированные, без состояния/времени/сети.
// Зеркало backend-строк гвардится корпусом
// scripts/svis06/fixtures/preprocessing_source_fixtures.json (Jest) и
// tests/unit/test_svis06_preprocessing_meta.py (Python).

import {
  formatAxisUnitsSuffix,
  formatSpNumber,
  formatUnitsText,
  type SpUnitsLike,
} from "./scientificPresenters";

// Re-export для компонентов: единицы экрана читают один тип.
export type { SpUnitsLike };

export const SP_PREPROCESSING_SOURCE_VERSION =
  "pgv.scientific_preprocessing_source/1";
export const SP_PREPROCESSING_SOURCE_PGV_TASK = "SVIS-06";

// ── Оси: подпись из доверенных единиц ────────────────────────────────

/** Заголовок оси: базовое имя + единицы («Значение, млн руб.») либо
 * честная причина («Значение (единицы неизвестны)»). Без декларации —
 * базовое имя без фабрикации. */
export function buildAxisTitle(
  base: string,
  units: SpUnitsLike | null | undefined,
): string {
  return `${base}${formatAxisUnitsSuffix(units)}`;
}

/** Подстрока единиц признака для шапки Обзора. */
export function buildUnitsSubtitle(
  units: SpUnitsLike | null | undefined,
): string {
  const text = formatUnitsText(units);
  return text === null ? "Единицы признака: не переданы" : `Единицы признака: ${text}`;
}

// ── Стабилизация дисперсии: различие шкал до/после ───────────────────

const VARIANCE_METHOD_LABELS: Record<string, string> = {
  box_cox: "Box–Cox",
  yeo_johnson: "Yeo–Johnson",
  log: "log",
  log1p: "log1p",
  sqrt: "квадратный корень",
};

const VARIANCE_UNITS_DENIAL =
  "исходные единицы к преобразованной шкале неприменимы";

/** Честная подпись шкалы «после» стабилизации дисперсии — из
 * фактического метода профиля; без метода строка не строится. */
export function buildVarianceScaleNote(
  method: string | null | undefined,
  lambdaValue: number | null | undefined,
): string | null {
  if (method == null || method === "") return null;
  const label = VARIANCE_METHOD_LABELS[method];
  if (label === undefined) return null;
  if (
    (method === "box_cox" || method === "yeo_johnson") &&
    typeof lambdaValue === "number"
  ) {
    return `Шкала после: ${label} (λ=${formatSpNumber(lambdaValue, 3)}) — ${VARIANCE_UNITS_DENIAL}`;
  }
  return `Шкала после: ${label} — ${VARIANCE_UNITS_DENIAL}`;
}

/** Пара подписей осей до/после: до — единицы доверенного слоя; после —
 * подпись фактического метода (или те же единицы без преобразования). */
export function buildVarianceBeforeAfterLegend(
  beforeUnits: SpUnitsLike | null | undefined,
  transformedUnits: SpUnitsLike | null | undefined,
  method: string | null | undefined,
  lambdaValue: number | null | undefined,
): { before: string; after: string } {
  const beforeText = formatUnitsText(beforeUnits) ?? "—";
  const note =
    transformedUnits == null
      ? beforeText
      : buildVarianceScaleNote(method, lambdaValue) ?? beforeText;
  return { before: beforeText, after: note };
}

/** Факт парной выборки до/после (не меняется незаметно). */
export function buildPairedSampleLine(
  nObservations: number,
  missingCount: number | null | undefined,
): string | null {
  if (!Number.isFinite(nObservations) || nObservations <= 0) return null;
  const base = `До/после — одна и та же выборка: ${formatSpNumber(nObservations)} наблюдений`;
  const missing = typeof missingCount === "number" && missingCount > 0;
  return missing
    ? `${base} (пропущенных значений ряда: ${formatSpNumber(missingCount)})`
    : base;
}

/** Окно скользящей σ — фактический параметр диагностики. */
export function buildRollingWindowLine(window: number | null | undefined): string | null {
  if (typeof window !== "number" || !Number.isFinite(window) || window <= 0) {
    return null;
  }
  return `Скользящее окно σ: ${formatSpNumber(window)} наблюдения (параметр диагностики corr(mean, σ))`;
}

// ── Спектральные оси: частота/период из фактического результата ──────

/** Заголовок оси частоты — из unit-факта конверта (backend
 * scientific_preprocessing_meta.frequency_units_decl). */
export function buildFrequencyAxisTitle(
  frequencyUnits: SpUnitsLike | null | undefined,
): string {
  return buildAxisTitle("Частота", frequencyUnits);
}

/** Подпись периода в тултипе: единица только при известном значении —
 * причина отсутствия не превращается в псевдо-единицу («Период ≈ 7
 * единицы неизвестны» недопустим). */
export function buildPeriodTooltipLabel(
  period: number,
  periodUnits: SpUnitsLike | null | undefined,
): string {
  const value = formatSpNumber(period, 3);
  const unitValue =
    typeof periodUnits?.value === "string" && periodUnits.value !== ""
      ? periodUnits.value
      : null;
  return unitValue === null ? `Период ≈ ${value}` : `Период ≈ ${value} ${unitValue}`;
}

// ── Масштабирование: безразмерность — факт метода ────────────────────

const SCALING_METHOD_LABELS: Record<string, string> = {
  standard: "z-score",
  zscore: "z-score",
  minmax: "MinMax",
  robust: "Robust",
  maxabs: "MaxAbs",
  quantile: "Quantile",
};

const SCALING_METHOD_BASIS: Record<string, string> = {
  standard: "нормированы на среднее и σ",
  zscore: "нормированы на среднее и σ",
  minmax: "нормированы на диапазон",
  robust: "нормированы на медиану и IQR",
  maxabs: "нормированы на максимум модуля",
  quantile: "равномерное преобразование",
};

/** Честная подпись шкалы «после» масштабирования. */
export function buildScalingScaleNote(method: string | null | undefined): string | null {
  if (method == null || method === "") return null;
  const label = SCALING_METHOD_LABELS[method];
  const basis = SCALING_METHOD_BASIS[method];
  if (label === undefined || basis === undefined) return null;
  return `Шкала после: ${label} — значения безразмерны (${basis})`;
}
