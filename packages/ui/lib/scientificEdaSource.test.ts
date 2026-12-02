// packages/ui/lib/scientificEdaSource.test.ts
//
// SVIS-07 — presenter-слой pgv.scientific_eda_source/1: честные
// подписи остановок EDA и задач «Причины» из фактических данных
// producer'а (план upgrade_science_visual.md §6 SVIS-07).
//
// Источники фактов:
//  - уровень ДИ — ТОЛЬКО фактический alpha ответа (захардкоженные
//    «95%» убраны; DoD «alpha≠0.05»);
//  - p-value extremes — честные границы «<0,0001»/«≥0,9999» без
//    превращения крошечного p в «0»;
//  - метод/усреднение/знаменатели — факты ответа producer'а;
//  - отсутствие факта — честное отсутствие (null), не выдумка.
//
// Функции чистые, детерминированные, без состояния/времени/сети.
// Зеркало backend-строк гвардится корпусом
// scripts/svis07/fixtures/eda_source_fixtures.json (общий корпус с
// tests/unit/test_svis07_eda_meta.py) и HTTP-тестом
// tests/api/test_svis07_eda_http.py.

import {
  ASSOCIATION_NOT_CAUSAL,
  FOLD_IMPORTANCE_NOT_CAUSAL,
  SP_EDA_SOURCE_VERSION,
  SVIS07_PGV_TASK,
  buildAssociationNote,
  buildConditionalDenominatorLine,
  buildCorrelationMethodLine,
  buildDistributionBinsLine,
  buildFoldImportanceMethodLine,
  buildIhEstimatorLine,
  buildLagUnitLine,
  buildPhaseBoundsLabel,
  buildStructuralMethodLine,
  buildValidationDenominatorLine,
  buildVifDisplayText,
  ciLevelPercent,
  formatPValue,
  ihMissingBinLabel,
} from "./scientificEdaSource";

import fixturesCorpus from "../../../scripts/svis07/fixtures/eda_source_fixtures.json";

// Отображение python-имён корпуса на TS-функции слоя (паритет рантаймов).
const FIXTURE_FUNCTIONS: Record<
  string,
  (...args: unknown[]) => unknown
> = {
  ci_level_percent: ciLevelPercent as unknown as (...args: unknown[]) => unknown,
  format_p_value: formatPValue as unknown as (...args: unknown[]) => unknown,
  correlation_method_line: buildCorrelationMethodLine as unknown as (...args: unknown[]) => unknown,
  lag_unit_line: buildLagUnitLine as unknown as (...args: unknown[]) => unknown,
  ih_estimator_line: buildIhEstimatorLine as unknown as (...args: unknown[]) => unknown,
  ih_missing_bin_label: ihMissingBinLabel as unknown as (...args: unknown[]) => unknown,
  conditional_denominator_line: buildConditionalDenominatorLine as unknown as (...args: unknown[]) => unknown,
  phase_bounds_label: buildPhaseBoundsLabel as unknown as (...args: unknown[]) => unknown,
  structural_method_line: buildStructuralMethodLine as unknown as (...args: unknown[]) => unknown,
  vif_display_text: buildVifDisplayText as unknown as (...args: unknown[]) => unknown,
  distribution_bins_line: buildDistributionBinsLine as unknown as (...args: unknown[]) => unknown,
  validation_denominator_line: buildValidationDenominatorLine as unknown as (...args: unknown[]) => unknown,
  fold_importance_method_line: buildFoldImportanceMethodLine as unknown as (...args: unknown[]) => unknown,
};

describe("SVIS-07: общий корпус фикстур (паритет рантаймов)", () => {
  it("corpus identity pinned", () => {
    expect(fixturesCorpus.version).toBe("pgv.scientific_eda_source/1");
    expect(fixturesCorpus.task).toBe("SVIS-07");
    expect(fixturesCorpus.cases.length).toBeGreaterThanOrEqual(40);
  });

  it.each(fixturesCorpus.cases.map((c) => [c.name, c.function, c.args, c.expected]))(
    "fixture %s",
    (_name, functionName, args, expected) => {
      const fn = FIXTURE_FUNCTIONS[functionName as string];
      expect(fn).toBeDefined();
      expect(fn(...(args as unknown[]))).toEqual(expected);
    },
  );

  it("corpus functions all mapped (no silent drift)", () => {
    const used = new Set(fixturesCorpus.cases.map((c) => c.function as string));
    expect(used).toEqual(new Set(Object.keys(FIXTURE_FUNCTIONS)));
  });
});

describe("SVIS-07: контракт слоя", () => {
  it("version and task are pinned", () => {
    expect(SP_EDA_SOURCE_VERSION).toBe("pgv.scientific_eda_source/1");
    expect(SVIS07_PGV_TASK).toBe("SVIS-07");
  });
});

describe("SVIS-07: уровень ДИ из фактического alpha", () => {
  it("standard levels", () => {
    expect(ciLevelPercent(0.05)).toBe("95");
    expect(ciLevelPercent(0.01)).toBe("99");
    expect(ciLevelPercent(0.1)).toBe("90");
  });

  it("arbitrary alpha honest decimal with ru comma", () => {
    expect(ciLevelPercent(0.025)).toBe("97,5");
    expect(ciLevelPercent(0.033)).toBe("96,7");
  });

  it("invalid alpha honest absence", () => {
    for (const alpha of [null, undefined, 0, 1, -0.1, 1.5, Number.NaN]) {
      expect(ciLevelPercent(alpha as number)).toBeNull();
    }
  });
});

describe("SVIS-07: p-value extremes", () => {
  it("extreme small clamped honestly", () => {
    expect(formatPValue(1e-300)).toBe("<0,0001");
    expect(formatPValue(0)).toBe("<0,0001");
    expect(formatPValue(0.00001)).toBe("<0,0001");
  });

  it("extreme large clamped honestly", () => {
    expect(formatPValue(0.999999)).toBe("≥0,9999");
  });

  it("regular values ru", () => {
    expect(formatPValue(0.05)).toBe("0,05");
    expect(formatPValue(0.12345)).toBe("0,1235");
    expect(formatPValue(0.5)).toBe("0,5");
  });

  it("missing honest absence", () => {
    expect(formatPValue(null)).toBeNull();
    expect(formatPValue(Number.NaN)).toBeNull();
    expect(formatPValue(Number.POSITIVE_INFINITY)).toBeNull();
  });
});

describe("SVIS-07: ACF/PACF метод и лаг", () => {
  it("full facts line", () => {
    expect(
      buildCorrelationMethodLine("fft", "ywm", "statsmodels_confint", 0.01),
    ).toBe(
      "Метод: ACF (FFT) · PACF (ywm) · границы ДИ — statsmodels confint, уровень 99%",
    );
  });

  it("legacy without engine facts honest partial", () => {
    expect(
      buildCorrelationMethodLine(null, null, "statsmodels_confint", 0.05),
    ).toBe("Метод: границы ДИ — statsmodels confint, уровень 95%");
    expect(buildCorrelationMethodLine(null, null, null, null)).toBeNull();
  });

  it("lag unit from actual order source", () => {
    expect(buildLagUnitLine("time_column", "D")).toBe("Лаг — один шаг сетки (D)");
    expect(buildLagUnitLine("time_column", null)).toBe(
      "Лаг — один соседний шаг наблюдений (сетка нерегулярна)",
    );
    expect(buildLagUnitLine("row_order", "D")).toBe(
      "Лаг — один соседний шаг наблюдений (порядок строк)",
    );
  });
});

describe("SVIS-07: IH estimator и условная карта", () => {
  it("estimator line from facts", () => {
    expect(
      buildIhEstimatorLine(
        "binned_mutual_information", "permutation", "benjamini_hochberg", 49, 12,
      ),
    ).toBe(
      "MI по биннам (цель: 12 бинов) · baseline — перестановочный " +
        "(49 перестановок) · p→q — FDR Бенджамини–Хохберга",
    );
  });

  it("legacy missing facts honest absence", () => {
    expect(buildIhEstimatorLine(null, null, null, null, null)).toBeNull();
  });

  it("NA bins named explicitly", () => {
    expect(ihMissingBinLabel("nan")).toBe("Пропуски (NA)");
    expect(ihMissingBinLabel("NaT")).toBe("Пропуски (NA)");
    expect(ihMissingBinLabel("")).toBe("Пропуски (NA)");
    expect(ihMissingBinLabel("10–20")).toBe("10–20");
  });

  it("conditional denominator line", () => {
    expect(buildConditionalDenominatorLine([12, 8, 5])).toBe(
      "Знаменатель строки (наблюдений): 12 · 8 · 5",
    );
    expect(buildConditionalDenominatorLine([])).toBeNull();
    expect(buildConditionalDenominatorLine(null)).toBeNull();
  });
});

describe("SVIS-07: сезонность и структурные сдвиги", () => {
  it("phase bounds label from basis fact", () => {
    expect(buildPhaseBoundsLabel("normal_1_96_se")).toBe(
      "Границы: среднее ±1,96·SE по фазе (~95%, нормальная аппроксимация)",
    );
    expect(buildPhaseBoundsLabel(null)).toBeNull();
  });

  it("structural method line from facts", () => {
    expect(
      buildStructuralMethodLine("piecewise_linear", 2, 0.05, "holm", 0.05),
    ).toBe(
      "Метод: кусочно-линейная модель (PELT, штраф ×2) · CUSUM " +
        "(границы 5%) · p после поправки Холма при α=0,05",
    );
    expect(
      buildStructuralMethodLine("piecewise_linear", 1, null, "holm", 0.05),
    ).toBe(
      "Метод: кусочно-линейная модель (PELT, штраф ×1) · p после " +
        "поправки Холма при α=0,05",
    );
  });
});

describe("SVIS-07: ассоциация ≠ причинность", () => {
  it("constant honest note", () => {
    expect(buildAssociationNote()).toBe(ASSOCIATION_NOT_CAUSAL);
    expect(ASSOCIATION_NOT_CAUSAL).toBe(
      "Ассоциация (Pearson/Spearman) — мера связи, не причинность; " +
        "Granger — доказательность предсказания во времени, " +
        "не доказанная причинность.",
    );
  });
});

describe("SVIS-07: VIF честный зажим", () => {
  it("infinite clamped with honest text", () => {
    expect(buildVifDisplayText(null, true, 10)).toBe(
      "∞ — показано на высоте 2×порога (10)",
    );
  });

  it("null not computed honest", () => {
    expect(buildVifDisplayText(null, false, 10)).toBe("не рассчитан");
  });

  it("regular value ru", () => {
    expect(buildVifDisplayText(3.5, false, 10)).toBe("3,5");
  });
});

describe("SVIS-07: распределение и валидация", () => {
  it("adjusted bins line", () => {
    expect(buildDistributionBinsLine(12, 20)).toBe("Интервалов: 12 (запрошено 20)");
    expect(buildDistributionBinsLine(20, 20)).toBeNull();
  });

  it("validation denominator line", () => {
    expect(buildValidationDenominatorLine(5, 82.5)).toBe(
      "Не использовано наблюдений: 5 · покрытие тестом: 82,5%",
    );
    expect(buildValidationDenominatorLine(0, 100)).toBe(
      "Не использовано наблюдений: 0 · покрытие тестом: 100%",
    );
  });
});

describe("SVIS-07: fold-важность", () => {
  it("method line from facts", () => {
    expect(
      buildFoldImportanceMethodLine(
        "mean_of_within_fold_shares", "model.feature_importances_", 5,
      ),
    ).toBe(
      "Метод: MDI (feature_importances_ модели в каждом fold) · " +
        "усреднение — средняя внутри-fold доля по 5 fold(ам) · " +
        "единица — доля (сумма долей fold = 100%)",
    );
  });

  it("legacy absence honest", () => {
    expect(buildFoldImportanceMethodLine(null, null, null)).toBeNull();
  });

  it("not causal constant", () => {
    expect(FOLD_IMPORTANCE_NOT_CAUSAL).toBe(
      "Важность — вклад в предсказание модели, не доказанная причинность.",
    );
  });
});
