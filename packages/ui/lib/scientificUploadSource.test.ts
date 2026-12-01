// packages/ui/lib/scientificUploadSource.test.ts
//
// SVIS-05 -- presenter-слой «источника» экрана «Загрузка» и демо
// Навигатора (upgrade_science_visual.md §6 SVIS-05, этап B).
//
// Фиксируются:
//  1. Закрытый набор меток происхождения (зеркало normalize_source_kind
//     SVIS-02) с честным legacy-неизвестно; неизвестный токен не
//     маскируется под известный.
//  2. Подпись dataset/source для caption: имя + честный источник; без
//     датасета -- null (не выдуманная строка).
//  3. Подпись признака/единиц из доверенного слоя (XOR value/reason,
//     честные причины SVIS-01); без декларации -- «единицы неизвестны».
//  4. Период наблюдений: детерминированный UTC (годовые данные --
//     гранулярность года; date-only -- дни), без toLocaleDateString и
//     зависимости от таймзоны машины.
//  5. formatAxisNumber: малые числа НЕ сваливаются в одинаковые тики
//     (0,05 остаётся 0,05); большие -- компактный ru-суффикс.
//  6. Явный пропуск середины head/tail превью: счётчик пропущенных строк
//     из фактического rows; малый датасет -- «показаны все», без
//     сфабрикованной середины.
//  7. Строка фактов KDE из ответа producer'а (метод/полоса или честная
//     причина); строка метода/частоты/периода декомпозиции из результата.

import {
  SP_UPLOAD_SOURCE_VERSION,
  SOURCE_KIND_LABELS,
  buildDatasetSourceCaption,
  buildDecompositionResultLine,
  buildKdeMetaLine,
  buildPeriodLabel,
  buildUnitsSubtitle,
  describeHeadTailSkip,
  formatAxisNumber,
  formatSourceKindLabel,
} from "./scientificUploadSource";

describe("SVIS-05 formatSourceKindLabel (закрытый набор происхождения)", () => {
  it("mirrors the closed set of SVIS-02 normalize_source_kind", () => {
    expect(Object.keys(SOURCE_KIND_LABELS).sort()).toEqual(["", "db", "demo", "file"]);
  });

  it("labels file/db/demo and honest legacy unknown", () => {
    expect(formatSourceKindLabel("file")).toBe("файл");
    expect(formatSourceKindLabel("db")).toBe("база данных");
    expect(formatSourceKindLabel("demo")).toBe("демо-датасет платформы (синтетические данные)");
    expect(formatSourceKindLabel("")).toBe("не зафиксирован (legacy-данные)");
    expect(formatSourceKindLabel(null)).toBe("не зафиксирован (legacy-данные)");
    expect(formatSourceKindLabel(undefined)).toBe("не зафиксирован (legacy-данные)");
  });

  it("does not mask an unknown token as a known kind", () => {
    expect(formatSourceKindLabel("cloud-api")).toBe("неизвестно (cloud-api)");
  });
});

describe("SVIS-05 buildDatasetSourceCaption (dataset/source на экране)", () => {
  it("shows dataset name and honest source kind", () => {
    expect(
      buildDatasetSourceCaption({ name: "sales_2026.csv", source_kind: "file", source_description: "" }),
    ).toBe("Датасет «sales_2026.csv» · источник: файл");
  });

  it("marks demo datasets as synthetic platform data", () => {
    expect(
      buildDatasetSourceCaption({ name: "demo_sales.csv (демо-датасет)", source_kind: "demo", source_description: "" }),
    ).toBe("Датасет «demo_sales.csv (демо-датасет)» · источник: демо-датасет платформы (синтетические данные)");
  });

  it("keeps honest unknown for legacy sessions", () => {
    expect(
      buildDatasetSourceCaption({ name: "legacy.csv", source_kind: "", source_description: "" }),
    ).toBe("Датасет «legacy.csv» · источник: не зафиксирован (legacy-данные)");
  });

  it("returns null without a dataset (no fabricated caption)", () => {
    expect(buildDatasetSourceCaption(null)).toBeNull();
    expect(buildDatasetSourceCaption(undefined)).toBeNull();
    expect(buildDatasetSourceCaption({ name: "", source_kind: "file", source_description: "" })).toBeNull();
  });
});

describe("SVIS-05 buildUnitsSubtitle (признак/единицы из доверенного слоя)", () => {
  it("renders declared units as-is", () => {
    expect(
      buildUnitsSubtitle("revenue", { value: "млн руб.", reason: null }),
    ).toBe("Признак: revenue · единицы: млн руб.");
  });

  it("renders honest reasons from the closed SVIS-01 set", () => {
    expect(buildUnitsSubtitle("revenue", { value: null, reason: "unknown" })).toBe(
      "Признак: revenue · единицы: единицы неизвестны",
    );
    expect(buildUnitsSubtitle("ratio", { value: null, reason: "dimensionless" })).toBe(
      "Признак: ratio · единицы: безразмерная величина",
    );
    expect(buildUnitsSubtitle("x", { value: null, reason: "legacy_unknown" })).toBe(
      "Признак: x · единицы: единицы неизвестны (legacy-данные)",
    );
  });

  it("does not invent units without a declaration", () => {
    expect(buildUnitsSubtitle("revenue", null)).toBe(
      "Признак: revenue · единицы: единицы неизвестны",
    );
  });
});

describe("SVIS-05 buildPeriodLabel (детерминированный UTC-период)", () => {
  it("formats the observed range in UTC days", () => {
    const points = [
      { t: Date.UTC(2022, 0, 3) },
      { t: Date.UTC(2022, 2, 1) },
    ];
    expect(buildPeriodLabel(points, "date_only")).toBe(
      "Период наблюдений: 2022-01-03 … 2022-03-01 (UTC)",
    );
  });

  it("uses year granularity for year_only data without day shifting", () => {
    const points = [
      { t: Date.UTC(2020, 0, 1) },
      { t: Date.UTC(2023, 0, 1) },
    ];
    expect(buildPeriodLabel(points, "year_only")).toBe("Период наблюдений: 2020 … 2023");
  });

  it("returns null for empty series (no fabricated period)", () => {
    expect(buildPeriodLabel([], "date_only")).toBeNull();
  });

  it("is independent of the machine timezone", () => {
    // тот же вход -- та же строка (детерминизм SVIS-01/03)
    const points = [{ t: Date.UTC(2021, 5, 15) }, { t: Date.UTC(2021, 5, 16) }];
    const first = buildPeriodLabel(points, "date_only");
    expect(first).toBe(buildPeriodLabel(points, "date_only"));
    expect(first).toContain("2021-06-15");
  });
});

describe("SVIS-05 formatAxisNumber (малые числа не сваливаются в тики)", () => {
  it("keeps small fractional values distinct in ru format", () => {
    expect(formatAxisNumber(0.05)).toBe("0,05");
    expect(formatAxisNumber(0.2)).toBe("0,2");
    expect(formatAxisNumber(12.5)).toBe("12,5");
    expect(formatAxisNumber(-3.75)).toBe("-3,75");
    expect(formatAxisNumber(0)).toBe("0");
  });

  it("compacts large values with ru suffixes", () => {
    expect(formatAxisNumber(1_234_567)).toBe("1,23 млн");
    expect(formatAxisNumber(450_000)).toBe("450 тыс.");
    expect(formatAxisNumber(-2_500_000_000)).toBe("-2,5 млрд");
  });

  it("keeps mid-range values exact (below the compact threshold)", () => {
    expect(formatAxisNumber(45_000)).toBe("45 000");
  });

  it("handles non-finite honestly", () => {
    expect(formatAxisNumber(NaN)).toBe("—");
    expect(formatAxisNumber(Infinity)).toBe("—");
  });
});

describe("SVIS-05 describeHeadTailSkip (явный пропуск середины)", () => {
  it("reports the skipped middle explicitly for large datasets", () => {
    const skip = describeHeadTailSkip({ totalRows: 1000, headRowCount: 5, tailRowCount: 5 });
    expect(skip.skippedCount).toBe(990);
    expect(skip.label).toBe("Показаны первые 5 и последние 5 строк · пропущено 990 строк середины");
  });

  it("shows all rows without a fabricated middle for small datasets", () => {
    const skip = describeHeadTailSkip({ totalRows: 8, headRowCount: 5, tailRowCount: 5 });
    expect(skip.skippedCount).toBe(0);
    expect(skip.label).toBe("Показаны все 8 строк");
  });

  it("is honest when the total is unknown (no invented counter)", () => {
    const skip = describeHeadTailSkip({ totalRows: null, headRowCount: 5, tailRowCount: 5 });
    expect(skip.skippedCount).toBeNull();
    expect(skip.label).toBe("Показаны первые 5 и последние 5 строк");
  });

  it("uses ru thousands grouping for large skips", () => {
    const skip = describeHeadTailSkip({ totalRows: 12_345, headRowCount: 5, tailRowCount: 5 });
    expect(skip.label).toContain("12 335");
  });
});

describe("SVIS-05 buildKdeMetaLine (метод/bandwidth из фактического расчёта)", () => {
  it("reports method and bandwidth from the actual computation", () => {
    expect(
      buildKdeMetaLine({ kde_method: "gaussian_kde", kde_bandwidth: 0.2519, kde_bandwidth_rule: "scott" }),
    ).toBe("KDE: метод gaussian_kde (scipy) · полоса scott, фактор 0,2519");
  });

  it("shows the honest inapplicability reason", () => {
    expect(
      buildKdeMetaLine({ kde_not_applicable_reason: "KDE не определена: константный столбец (нулевая дисперсия)" }),
    ).toBe("KDE не определена: константный столбец (нулевая дисперсия)");
  });

  it("stays silent for legacy payloads without meta (no invented facts)", () => {
    expect(buildKdeMetaLine({})).toBeNull();
    expect(buildKdeMetaLine(null)).toBeNull();
  });
});

describe("SVIS-05 buildDecompositionResultLine (метод/частота/период из результата)", () => {
  it("reports method, frequency and period from the result", () => {
    expect(
      buildDecompositionResultLine({ method: "STL", frequency_label: "дневная (недельная сезонность)", period_used: 7 }),
    ).toBe("Метод: STL · частота: дневная (недельная сезонность) · период: 7");
  });

  it("stays honest when the period is not reported", () => {
    expect(
      buildDecompositionResultLine({ method: "STL", frequency_label: null, period_used: null }),
    ).toBe("Метод: STL · частота: не определена · период: не определён");
  });

  it("returns null without a method (legacy payload, no invention)", () => {
    expect(buildDecompositionResultLine({ method: null, frequency_label: null, period_used: null })).toBeNull();
    expect(buildDecompositionResultLine(null)).toBeNull();
  });
});

describe("SVIS-05 version", () => {
  it("pins the presenter layer version", () => {
    expect(SP_UPLOAD_SOURCE_VERSION).toBe("pgv.scientific_upload_source/1");
  });
});
