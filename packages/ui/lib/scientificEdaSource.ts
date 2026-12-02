// packages/ui/lib/scientificEdaSource.ts
//
// SVIS-07 — presenter-слой pgv.scientific_eda_source/1: честные
// подписи остановок EDA и задач «Причины» из фактических данных
// producer'а (план upgrade_science_visual.md §6 SVIS-07).
//
// Источники фактов:
//  - уровень ДИ — ТОЛЬКО фактический alpha ответа (захардкоженные
//    «95%» экрана убраны; DoD «alpha≠0.05»);
//  - метод/усреднение/знаменатели — факты ответа producer'а
//    (engine facts apps/api/scientific_eda_meta.py на backend;
//    здесь без угадывания);
//  - p-value extremes — честные границы «<0,0001»/«≥0,9999»;
//  - отсутствие факта — честное отсутствие (null), не «0» и не
//    выдуманная подпись.
//
// Функции чистые, детерминированные, без состояния/времени/сети.
// Зеркало backend-строк гвардится корпусом
// scripts/svis07/fixtures/eda_source_fixtures.json (общий корпус с
// tests/unit/test_svis07_eda_meta.py) и HTTP-тестом
// tests/api/test_svis07_eda_http.py.

// ── Контракт ─────────────────────────────────────────────────────────

export const SP_EDA_SOURCE_VERSION = "pgv.scientific_eda_source/1";
export const SVIS07_PGV_TASK = "SVIS-07";

/** Ассоциация ≠ причинность: константа различения меры связи и
 * доказанной причинности (DoD «correlation vs importance не
 * смешиваются»). */
export const ASSOCIATION_NOT_CAUSAL =
  "Ассоциация (Pearson/Spearman) — мера связи, не причинность; " +
  "Granger — доказательность предсказания во времени, " +
  "не доказанная причинность.";

/** Важность ≠ причинность: вклад в предсказание модели. */
export const FOLD_IMPORTANCE_NOT_CAUSAL =
  "Важность — вклад в предсказание модели, не доказанная причинность.";

/** Детерминированная строка различения ассоциации и причинности
 * (единственный источник смысла — константа слоя). */
export function buildAssociationNote(): string {
  return ASSOCIATION_NOT_CAUSAL;
}

// ── Честные ru-числа (без locale-зависимости) ────────────────────────

function formatRuDecimal(value: number, maxDigits: number): string {
  const text = value.toFixed(maxDigits).replace(/0+$/, "").replace(/\.$/, "");
  return text.replace(".", ",");
}

/** Уровень доверительного интервала из ФАКТИЧЕСКОГО alpha. alpha вне
 * (0, 1) или нечисловой — честное null (не выдумка). */
export function ciLevelPercent(alpha: number | null | undefined): string | null {
  if (typeof alpha !== "number" || !Number.isFinite(alpha)) return null;
  if (!(alpha > 0 && alpha < 1)) return null;
  const level = (1 - alpha) * 100;
  if (Number.isInteger(level)) return String(level);
  return formatRuDecimal(level, 1);
}

/** Честное отображение p-value: экстремальные значения — явные границы
 * («<0,0001» / «≥0,9999»), а не «0»/«1». null/NaN/∞ — null. */
export function formatPValue(p: number | null | undefined): string | null {
  if (typeof p !== "number" || !Number.isFinite(p)) return null;
  if (p < 0.0001) return "<0,0001";
  if (p > 0.9999 && p < 1) return "≥0,9999";
  return formatRuDecimal(p, 4);
}

// ── ACF/PACF: метод, границы ДИ, лаг и его единица ───────────────────

/** Строка метода ACF/PACF из фактов движка (bounds/alpha/method).
 * Доступен минимум из alpha+ciBasis; без фактов — null. */
export function buildCorrelationMethodLine(
  acfMethod: string | null | undefined,
  pacfMethod: string | null | undefined,
  ciBasis: string | null | undefined,
  alpha: number | null | undefined,
): string | null {
  const parts: string[] = [];
  if (acfMethod) parts.push(`ACF (${acfMethod.toUpperCase()})`);
  if (pacfMethod) parts.push(`PACF (${pacfMethod})`);
  const segments: string[] = [];
  if (parts.length > 0) segments.push(parts.join(" · "));
  if (ciBasis) {
    const level = ciLevelPercent(alpha);
    const levelPart = level ? `, уровень ${level}%` : "";
    segments.push(`границы ДИ — ${ciBasis.replace(/_/g, " ")}${levelPart}`);
  }
  if (segments.length === 0) return null;
  return `Метод: ${segments.join(" · ")}`;
}

/** Лаг и его единица из фактического порядка наблюдений. Порядок строк
 * главнее частоты (лаг — соседний шаг наблюдений). */
export function buildLagUnitLine(
  orderSource: string | null | undefined,
  frequency: string | null | undefined,
): string {
  if (orderSource === "time_column" && frequency) {
    return `Лаг — один шаг сетки (${frequency})`;
  }
  if (orderSource === "time_column") {
    return "Лаг — один соседний шаг наблюдений (сетка нерегулярна)";
  }
  return "Лаг — один соседний шаг наблюдений (порядок строк)";
}

// ── IH: estimator, знаменатели, NA-бины ──────────────────────────────

/** Строка оценщика IH из фактов ответа. Без фактов — честное null. */
export function buildIhEstimatorLine(
  estimator: string | null | undefined,
  baselineMethod: string | null | undefined,
  fdrMethod: string | null | undefined,
  permutations: number | null | undefined,
  targetBins: number | null | undefined,
): string | null {
  if (!estimator) return null;
  const head =
    typeof targetBins === "number" && Number.isFinite(targetBins)
      ? `MI по биннам (цель: ${targetBins} бинов)`
      : "MI по биннам";
  const parts: string[] = [];
  if (baselineMethod) {
    const nPerm =
      typeof permutations === "number" && Number.isFinite(permutations)
        ? ` (${permutations} перестановок)`
        : "";
    parts.push(`baseline — перестановочный${nPerm}`);
  }
  if (fdrMethod) {
    parts.push(
      fdrMethod === "benjamini_hochberg"
        ? "p→q — FDR Бенджамини–Хохберга"
        : `p→q — ${fdrMethod}`,
    );
  }
  if (parts.length === 0) return null;
  return `${head} · ${parts.join(" · ")}`;
}

/** NA-бин назван явно; «nan»/«NaT» не выглядят категорией данных. */
export function ihMissingBinLabel(label: string | null | undefined): string {
  if (label === null || label === undefined) return "Пропуски (NA)";
  const text = String(label).trim().toLowerCase();
  if (["", "nan", "nat", "none", "null"].includes(text)) {
    return "Пропуски (NA)";
  }
  return String(label);
}

/** Знаменатели строк условной карты. Пусто/null — честное отсутствие
 * (legacy-ответы). */
export function buildConditionalDenominatorLine(
  counts: number[] | null | undefined,
): string | null {
  if (!Array.isArray(counts) || counts.length === 0) return null;
  if (!counts.every((item) => typeof item === "number" && Number.isFinite(item))) {
    return null;
  }
  return `Знаменатель строки (наблюдений): ${counts.map((item) => Math.trunc(item)).join(" · ")}`;
}

// ── Сезонность и структурные сдвиги ──────────────────────────────────

/** Подпись границ фазового профиля из факта движка. Без факта — null
 * (не выдуманный «95%»). */
export function buildPhaseBoundsLabel(
  basis: string | null | undefined,
): string | null {
  if (basis === "normal_1_96_se") {
    return "Границы: среднее ±1,96·SE по фазе (~95%, нормальная аппроксимация)";
  }
  return null;
}

/** Строка метода структурных сдвигов из фактов ответа. */
export function buildStructuralMethodLine(
  model: string | null | undefined,
  penaltyMultiplier: number | null | undefined,
  cusumLevel: number | null | undefined,
  pAdjustMethod: string | null | undefined,
  alpha: number | null | undefined,
): string {
  const parts: string[] = [];
  if (model === "piecewise_linear") {
    const penalty =
      typeof penaltyMultiplier === "number" && Number.isFinite(penaltyMultiplier)
        ? `, штраф ×${formatRuDecimal(penaltyMultiplier, 2)}`
        : "";
    parts.push(`кусочно-линейная модель (PELT${penalty})`);
  }
  if (typeof cusumLevel === "number" && Number.isFinite(cusumLevel)) {
    const percent = formatRuDecimal(cusumLevel * 100, 1);
    parts.push(`CUSUM (границы ${percent}%)`);
  }
  const head =
    parts.length > 0
      ? `Метод: ${parts.join(" · ")}`
      : "Метод: кусочно-линейная диагностика";
  if (pAdjustMethod === "holm") {
    const tail =
      typeof alpha === "number" && Number.isFinite(alpha)
        ? ` при α=${formatRuDecimal(alpha, 2)}`
        : "";
    return `${head} · p после поправки Холма${tail}`;
  }
  return head;
}

// ── Отбор признаков: VIF-зажим ───────────────────────────────────────

/** Честный VIF: «∞» и «не рассчитан» не подменяются числами. */
export function buildVifDisplayText(
  vif: number | null | undefined,
  vifInfinite: boolean | null | undefined,
  threshold: number | null | undefined,
): string {
  if (vifInfinite === true) {
    if (typeof threshold === "number" && Number.isFinite(threshold)) {
      return `∞ — показано на высоте 2×порога (${formatRuDecimal(threshold, 2)})`;
    }
    return "∞ — показано на высоте 2×порога";
  }
  if (vif === null || vif === undefined || !Number.isFinite(vif)) {
    return "не рассчитан";
  }
  return formatRuDecimal(vif, 2);
}

// ── Распределение и валидация ────────────────────────────────────────

/** Факт подстройки числа интервалов. Совпадение — null. */
export function buildDistributionBinsLine(
  bins: number | null | undefined,
  requestedBins: number | null | undefined,
): string | null {
  if (
    typeof bins !== "number" || !Number.isFinite(bins) ||
    typeof requestedBins !== "number" || !Number.isFinite(requestedBins)
  ) {
    return null;
  }
  if (Math.trunc(bins) === Math.trunc(requestedBins)) return null;
  return `Интервалов: ${Math.trunc(bins)} (запрошено ${Math.trunc(requestedBins)})`;
}

/** Знаменатели стратегии валидации из фактов ответа. */
export function buildValidationDenominatorLine(
  unusedObservations: number | null | undefined,
  testCoverage: number | null | undefined,
): string {
  const unused =
    typeof unusedObservations === "number" && Number.isFinite(unusedObservations)
      ? Math.trunc(unusedObservations)
      : 0;
  const coverage =
    typeof testCoverage === "number" && Number.isFinite(testCoverage)
      ? testCoverage
      : 0;
  return `Не использовано наблюдений: ${unused} · покрытие тестом: ${formatRuDecimal(coverage, 1)}%`;
}

// ── Fold-важность ────────────────────────────────────────────────────

/** Строка метода fold-важности из фактов ответа. Uncertainty честно НЕ
 * строится: разброс движком не вычисляется. Без фактов — null. */
export function buildFoldImportanceMethodLine(
  aggregation: string | null | undefined,
  importanceSource: string | null | undefined,
  nFolds: number | null | undefined,
): string | null {
  if (aggregation !== "mean_of_within_fold_shares") return null;
  const source = importanceSource || "feature_importances_";
  const methodLabel =
    source === "model.feature_importances_"
      ? "MDI (feature_importances_ модели в каждом fold)"
      : `важность (${source})`;
  const folds =
    typeof nFolds === "number" && Number.isFinite(nFolds)
      ? ` по ${nFolds} fold(ам)`
      : "";
  return (
    `Метод: ${methodLabel} · усреднение — средняя внутри-fold доля` +
    `${folds} · единица — доля (сумма долей fold = 100%)`
  );
}
