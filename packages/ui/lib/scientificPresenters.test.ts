// packages/ui/lib/scientificPresenters.test.ts
//
// SVIS-04 — общие экранные primitives для научных представлений:
// чистый presenter-слой (pgv.scientific_presenters/1).
//
// DoD пробы (upgrade_science_visual.md §6 SVIS-04):
//  - один набор серий/цветов/штрихов/маркеров для compact/expanded/print
//    (паритет hex со светлой картой chartVars и печатной темой printTheme);
//  - единый формат дат/чисел БЕЗ зависимости от таймзоны машины
//    (явный UTC, без toLocale*; число — ru-формат, паритет
//    printLayout.formatNumberRu по общему корпусу);
//  - XOR-честность единиц (значение/причина, закрытый набор причин);
//  - лестница counts с раздельными причинами исключений;
//  - таблицы: column-ID/order/units/precision/NA, число отдельно от текста;
//  - теплокарты: signed/unsigned domain, фиксированный диапазон (зажим
//    честно считается), center, отдельный цвет NA, отсутствие фабрикации.
//
// Честная граница: это чистые функции; DOM/пиксельные пробы -- в тестах
// компонентов (jsdom); реальные браузерные размеры -- VM/native гейты.

import {
  SP_PRESENTERS_VERSION,
  SCIENTIFIC_SERIES_COLORS,
  UNIT_REASON_LABELS,
  computeNumericTicks,
  computeTimeTicksMs,
  buildCardsViewModel,
  buildChartViewModel,
  buildHeatmapViewModel,
  buildLegendModel,
  buildTableViewModel,
  describeCountsLadder,
  formatAxisUnitsSuffix,
  formatIsoAsUtcMs,
  formatSpNumber,
  formatSpValue,
  formatUnitsText,
  formatUtcInstant,
  resolveSeriesStyle,
  timeTickGranularity,
  type SpSeriesLike,
} from "./scientificPresenters";
import { CHART_VARS_LIGHT } from "./chartVars";
import { PRINT_PALETTE } from "../print/printTheme";
import { formatNumberRu, describeSampling } from "../print/printLayout";

// ── Версия и принадлежность задаче ─────────────────────────────────

describe("scientificPresenters: версия и честные подписи причин единиц", () => {
  test("версия presenter-слоя versioned (pgv.scientific_presenters/1)", () => {
    expect(SP_PRESENTERS_VERSION).toBe("pgv.scientific_presenters/1");
  });

  test("закрытый набор причин единиц SVIS-01 покрыт человекочитаемыми подписями", () => {
    // SP_UNIT_REASON_TOKENS (SVIS-01): ровно пять причин
    expect(Object.keys(UNIT_REASON_LABELS).sort()).toEqual(
      [
        "dimensionless",
        "legacy_unknown",
        "not_applicable",
        "producer_not_reported",
        "unknown",
      ].sort(),
    );
    for (const label of Object.values(UNIT_REASON_LABELS)) {
      expect(label.length).toBeGreaterThan(0);
      // честная подпись не маскирует отсутствие — в ней есть «единиц»/«безразмерн»
      expect(/единиц|безразмерн|непримен/.test(label)).toBe(true);
    }
  });

  test("formatUnitsText: XOR значение/причина, вне набора — честная ошибка", () => {
    expect(formatUnitsText({ value: "млн руб.", reason: null })).toBe("млн руб.");
    expect(formatUnitsText({ value: null, reason: "dimensionless" })).toBe(
      UNIT_REASON_LABELS.dimensionless,
    );
    expect(formatUnitsText({ value: null, reason: "unknown" })).toBe(
      UNIT_REASON_LABELS.unknown,
    );
    // оба заданы — нарушение XOR (ловится валидатором контракта), presenter честен
    expect(formatUnitsText({ value: "шт", reason: "unknown" })).toMatch(/XOR/);
    // ничего не задано — отсутствие декларации
    expect(formatUnitsText({ value: null, reason: null })).toBeNull();
    expect(formatUnitsText(null)).toBeNull();
    expect(formatUnitsText(undefined)).toBeNull();
  });

  test("formatAxisUnitsSuffix: значение в суффикс оси, причина — в честную скобку", () => {
    expect(formatAxisUnitsSuffix({ value: "млн руб.", reason: null })).toBe(
      ", млн руб.",
    );
    expect(formatAxisUnitsSuffix({ value: null, reason: "unknown" })).toBe(
      ` (${UNIT_REASON_LABELS.unknown})`,
    );
    expect(formatAxisUnitsSuffix(null)).toBe("");
  });
});

// ── Числа: ru-формат, паритет с печатью, честный NA ────────────────

describe("scientificPresenters: числа (детерминированный ru-формат)", () => {
  const corpus: Array<[number, number]> = [
    [0, 1],
    [1, 1],
    [-1, 0],
    [1234.5, 1],
    [1234567.891, 2],
    [0.5, 2],
    [123.0, 2],
    [-42.75, 1],
    [999.999, 2],
    [1000000, 0],
  ];

  test("паритет с printLayout.formatNumberRu на общем корпусе (один формат экран/печать)", () => {
    for (const [value, digits] of corpus) {
      expect(formatSpNumber(value, digits)).toBe(formatNumberRu(value, digits));
    }
  });

  test("precision=null — без сфабрикованного округления (короткое представление, ru-запятая)", () => {
    expect(formatSpNumber(1234.5, null)).toBe("1 234,5");
    expect(formatSpNumber(0.1 + 0.2, null)).toBe("0,30000000000000004");
    expect(formatSpNumber(7, null)).toBe("7");
  });

  test("null/undefined/не-конечные — честное отсутствие значения", () => {
    expect(formatSpNumber(null, 2)).toBe("—");
    expect(formatSpNumber(undefined, 2)).toBe("—");
    expect(formatSpNumber(Number.NaN, 2)).toBe("—");
    expect(formatSpNumber(Number.POSITIVE_INFINITY, 2)).toBe("—");
  });

  test("formatSpValue: number/boolean/string/unknown, null — честное неизвестное", () => {
    expect(formatSpValue(12.5, "number", 1)).toBe(formatNumberRu(12.5, 1));
    expect(formatSpValue(true, "boolean")).toBe("да");
    expect(formatSpValue(false, "boolean")).toBe("нет");
    expect(formatSpValue("ок", "string")).toBe("ок");
    expect(formatSpValue(null, "number", 2)).toBe("значение неизвестно");
    expect(formatSpValue(undefined, "string")).toBe("значение неизвестно");
    expect(formatSpValue(null, "unknown")).toBe("значение неизвестно");
  });
});

// ── Время: явный UTC, без локали/таймзоны машины ───────────────────

describe("scientificPresenters: время (детерминированный UTC)", () => {
  const T0 = Date.UTC(2020, 0, 1, 9, 5, 7); // 2020-01-01 09:05:07 UTC

  test("formatUtcInstant по гранулярности: year/day/minute/second", () => {
    expect(formatUtcInstant(T0, "year")).toBe("2020");
    expect(formatUtcInstant(T0, "day")).toBe("2020-01-01");
    expect(formatUtcInstant(T0, "minute")).toBe("2020-01-01 09:05");
    expect(formatUtcInstant(T0, "second")).toBe("2020-01-01 09:05:07");
    expect(formatUtcInstant(Number.NaN, "day")).toBe("NaN");
  });

  test("formatIsoAsUtcMs: ISO без суффикса трактуется ЯВНО как UTC (не локальная TZ)", () => {
    expect(formatIsoAsUtcMs("2020-01-01")).toBe(Date.UTC(2020, 0, 1));
    expect(formatIsoAsUtcMs("2020-01-01T09:05:07")).toBe(T0);
    expect(formatIsoAsUtcMs("2020-01-01T09:05:07Z")).toBe(T0);
    // некорректная строка — NaN (честный отказ, не фабрикация)
    expect(Number.isNaN(formatIsoAsUtcMs("не дата"))).toBe(true);
  });

  test("computeTimeTicksMs: детерминированная лестница, вырожденный диапазон", () => {
    const day = 86_400_000;
    const min = Date.UTC(2020, 0, 1);
    const max = min + 30 * day;
    const ticks = computeTimeTicksMs(min, max, 7);
    expect(ticks.length).toBeLessThanOrEqual(8);
    expect(ticks[0]).toBeGreaterThanOrEqual(min);
    expect(ticks[ticks.length - 1]).toBeLessThanOrEqual(max);
    // шаги кратны выбранному шагу лестницы — равные интервалы между тиками
    const steps = new Set(ticks.slice(1).map((t, i) => t - ticks[i]));
    expect(steps.size).toBe(1);
    expect(computeTimeTicksMs(min, min, 7)).toEqual([min]);
    expect(computeTimeTicksMs(Number.NaN, max, 7)).toEqual([]);
  });

  test("timeTickGranularity: дневной+ шаг → day, меньший → minute", () => {
    expect(timeTickGranularity(0, 40 * 86_400_000)).toBe("day");
    expect(timeTickGranularity(0, 2 * 3_600_000)).toBe("minute");
  });

  test("computeNumericTicks: лестница 1/2/5×10^n, вырожденный диапазон", () => {
    expect(computeNumericTicks(0, 10, 6)).toEqual([0, 2, 4, 6, 8, 10]);
    const t = computeNumericTicks(0, 100, 6);
    expect(t.length).toBeLessThanOrEqual(11);
    expect(t[0]).toBe(0);
    expect(t[t.length - 1]).toBeLessThanOrEqual(100);
    expect(computeNumericTicks(5, 5, 6)).toEqual([5]);
    expect(computeNumericTicks(Number.NaN, 10, 6)).toEqual([]);
  });
});

// ── Серии: один набор compact/expanded/print ───────────────────────

describe("scientificPresenters: серии (цвет/штрих/маркер, паритет карт)", () => {
  test("палитра серий — hex из светлой карты chartVars (единый источник экрана и печати)", () => {
    expect(SCIENTIFIC_SERIES_COLORS.length).toBeGreaterThanOrEqual(5);
    for (const hex of SCIENTIFIC_SERIES_COLORS) {
      expect(hex).toMatch(/^#[0-9A-Fa-f]{6}$/);
      expect(Object.values(CHART_VARS_LIGHT)).toContain(hex);
    }
    // паритет ключевых значений с печатной темой (printTheme)
    expect(SCIENTIFIC_SERIES_COLORS).toContain(PRINT_PALETTE.accent);
    expect(SCIENTIFIC_SERIES_COLORS).toContain(PRINT_PALETTE.series_blue);
  });

  test("роли: actual — сплошная, forecast — штриховая, bounds — точечная тонкая, anomaly — только маркеры", () => {
    const actual = resolveSeriesStyle("actual", 0);
    const forecast = resolveSeriesStyle("forecast", 0);
    const bounds = resolveSeriesStyle("bounds", 0);
    const anomaly = resolveSeriesStyle("anomaly", 0);
    expect(actual.strokeDasharray).toBe("");
    expect(forecast.strokeDasharray).not.toBe("");
    expect(bounds.strokeDasharray).not.toBe("");
    expect(bounds.strokeDasharray).not.toBe(forecast.strokeDasharray);
    expect(bounds.strokeWidth).toBeLessThan(actual.strokeWidth);
    expect(anomaly.renderMode).toBe("points");
    expect(actual.renderMode).toBe("line");
    // штриховые различия не полагаются только на цвет (§7)
    expect(forecast.strokeDasharray).not.toBe(actual.strokeDasharray);
  });

  test("неизвестная роль и component — сплошная линия с палитрой по index", () => {
    const unknownRole = resolveSeriesStyle("что-то иное", 0);
    expect(unknownRole.renderMode).toBe("line");
    expect(unknownRole.strokeDasharray).toBe("");
    const c1 = resolveSeriesStyle(null, 1);
    const c2 = resolveSeriesStyle(null, 2);
    expect(c1.color).toBe(SCIENTIFIC_SERIES_COLORS[1 % SCIENTIFIC_SERIES_COLORS.length]);
    expect(c2.color).toBe(SCIENTIFIC_SERIES_COLORS[2 % SCIENTIFIC_SERIES_COLORS.length]);
    // индекс цикличен и валиден всегда
    const big = resolveSeriesStyle(null, 97);
    expect(SCIENTIFIC_SERIES_COLORS).toContain(big.color);
  });

  test("явные hex-цвет/штрих/маркер серии уважаются; не-hex — откат к палитре роли", () => {
    const explicit: SpSeriesLike = { id: "s1", label: "s1", color: "#123456", dash: "3 3", marker: "square" };
    const style = resolveSeriesStyle("actual", 0, explicit);
    expect(style.color).toBe("#123456");
    expect(style.strokeDasharray).toBe("3 3");
    expect(style.marker).toBe("square");
    const bogus: SpSeriesLike = { id: "s2", label: "s2", color: "red", dash: "???", marker: "star" };
    const fallback = resolveSeriesStyle("actual", 0, bogus);
    expect(fallback.color).toBe(SCIENTIFIC_SERIES_COLORS[0]);
    expect(fallback.strokeDasharray).toBe("");
    expect(fallback.marker).toBe("circle");
  });

  test("buildLegendModel: только подписанные серии, пустая легенда не строится", () => {
    const series: SpSeriesLike[] = [
      { id: "a", label: "Факт", role: "actual" },
      { id: "b", label: "Прогноз", role: "forecast" },
      { id: "c", label: "", role: "component" },
    ];
    const legend = buildLegendModel(series);
    expect(legend).not.toBeNull();
    expect(legend!.map((e) => e.label)).toEqual(["Факт", "Прогноз"]);
    expect(legend![0].style.color).toBe(SCIENTIFIC_SERIES_COLORS[0]);
    expect(legend![1].style.strokeDasharray).not.toBe("");
    // все подписи пусты — null (нет пустой легенды, правило SP_V011)
    expect(buildLegendModel([{ id: "x", label: "" }])).toBeNull();
    expect(buildLegendModel([])).toBeNull();
  });
});

// ── Лестница counts: coverage без сокрытия наблюдений ──────────────

describe("scientificPresenters: лестница counts (coverage)", () => {
  test("полная лестница input→valid→selected→displayed с исключениями и сэмплингом", () => {
    const lines = describeCountsLadder(
      {
        input_rows: { value: 1000 },
        valid_pairs: { value: 980 },
        selected_rows: { value: 980 },
        displayed_points: { value: 500 },
      },
      [
        { count: 12, reason: "без даты" },
        { count: 8, reason: "без значения" },
      ],
      { applicable: true, mode: "downsampled", point_cap: 500, reason: null },
    );
    expect(lines[0]).toContain("1 000");
    expect(lines[0]).toContain("980");
    expect(lines[0]).toContain("500");
    const excl = lines.find((l) => l.includes("Исключено"));
    expect(excl).toContain("12");
    expect(excl).toContain("без даты");
    expect(excl).toContain("8");
    const samp = lines.find((l) => l.includes("сэмплинг"));
    expect(samp).toContain("downsampled");
    expect(samp).toContain("500");
  });

  test("XOR-пропуски — честное «неизвестно (причина)», не ноль", () => {
    const lines = describeCountsLadder({
      input_rows: { value: null, reason: "legacy_unknown" },
      valid_pairs: { value: 10 },
      selected_rows: { value: 10 },
      displayed_points: { value: 10 },
    });
    expect(lines[0]).toContain("неизвестно (legacy_unknown)");
    expect(lines[0]).toContain("10");
  });

  test("сэмплинг-текст паритетен printLayout.describeSampling (одна семантика экран/печать)", () => {
    const lines = describeCountsLadder(
      { input_rows: { value: 5 }, valid_pairs: { value: 5 }, selected_rows: { value: 5 }, displayed_points: { value: 5 } },
      null,
      { applicable: true, mode: "windowed", point_cap: 200, reason: "preview" },
    );
    const samp = lines.find((l) => l.includes("сэмплинг"))!;
    expect(samp).toBe(describeSampling({ applicable: true, mode: "windowed", point_cap: 200, reason: "preview" }));
  });
});

// ── Chart VM ───────────────────────────────────────────────────────

describe("scientificPresenters: buildChartViewModel", () => {
  const pres = {
    series: [
      { id: "fact", label: "Факт", role: "actual", units: { value: "млн руб.", reason: null } },
      { id: "fc", label: "Прогноз", role: "forecast", units: { value: "млн руб.", reason: null } },
    ],
    axes: [
      { id: "x", label: "Время", orientation: "x", scale: "time", units: null, missing_policy: "break" },
      { id: "y", label: "Значение", orientation: "y", scale: "linear", units: { value: "млн руб.", reason: null } },
    ],
  };

  test("серии с данными и осями переносятся; подпись оси несёт единицы", () => {
    const t0 = Date.UTC(2020, 0, 1);
    const out = buildChartViewModel(pres as unknown as Record<string, unknown>, {
      fact: [
        { t: t0, y: 1 },
        { t: t0 + 86_400_000, y: 2 },
      ],
      fc: [{ t: t0 + 2 * 86_400_000, y: 3 }],
    });
    expect(out.ok).toBe(true);
    if (!out.ok) return;
    expect(out.vm.series.length).toBe(2);
    expect(out.vm.series[0].points.length).toBe(2);
    expect(out.vm.series[0].style.renderMode).toBe("line");
    expect(out.vm.series[1].style.strokeDasharray).not.toBe("");
    expect(out.vm.x.label).toContain("Время");
    expect(out.vm.y.label).toContain("Значение");
    expect(out.vm.y.label).toContain("млн руб.");
    expect(out.vm.x.ticks.length).toBeGreaterThan(0);
    expect(out.vm.missingPolicy).toBe("break");
  });

  test("серия без данных не исчезает молча — пустой массив, легенда сохраняет подпись", () => {
    const t0 = Date.UTC(2020, 0, 1);
    const out = buildChartViewModel(pres as unknown as Record<string, unknown>, { fact: [{ t: t0, y: 1 }] });
    expect(out.ok).toBe(true);
    if (!out.ok) return;
    expect(out.vm.series[1].points).toEqual([]);
    const legend = buildLegendModel(out.vm.series);
    expect(legend!.map((e) => e.label)).toEqual(["Факт", "Прогноз"]);
  });

  test("нечисловые y не фабрикуются: NaN/строки отбрасываются с честным счётчиком", () => {
    const t0 = Date.UTC(2020, 0, 1);
    const out = buildChartViewModel(
      { series: [{ id: "a", label: "A", role: "actual" }], axes: pres.axes } as unknown as Record<string, unknown>,
      { a: [{ t: t0, y: 1 }, { t: t0 + 1, y: Number.NaN }, { t: t0 + 2, y: null }, { t: t0 + 3, y: "x" }] },
    );
    expect(out.ok).toBe(true);
    if (!out.ok) return;
    expect(out.vm.series[0].points).toEqual([{ t: t0, y: 1 }, { t: t0 + 2, y: null }]);
    expect(out.vm.series[0].droppedNonFinite).toBe(2);
    expect(out.vm.series[0].droppedMissing).toBe(1);
  });
});

// ── Table VM ───────────────────────────────────────────────────────

describe("scientificPresenters: buildTableViewModel", () => {
  const table = {
    columns: [
      { id: "date", label: "Дата", type: "date", units: null, precision: null, na_reason: null, is_row_identity: true },
      { id: "value", label: "Значение", type: "number", units: { value: "млн руб.", reason: null }, precision: 1, na_reason: "не измерялось" },
    ],
    row_identity_note: "строка — наблюдение",
    denominators: [{ id: "d1", numerator_column_id: "value", denominator_column_id: "value", definition: "доля" }],
  };

  test("порядок колонок, подписи с единицами, precision/NA, row identity", () => {
    const out = buildTableViewModel(table as unknown as Record<string, unknown>, [
      { date: "2020-01-01", value: 12.34 },
      { date: "2020-01-02", value: null },
    ]);
    expect(out.ok).toBe(true);
    if (!out.ok) return;
    expect(out.vm.columns.map((c) => c.id)).toEqual(["date", "value"]);
    expect(out.vm.columns[1].label).toContain("Значение");
    expect(out.vm.columns[1].unitsText).toBe("млн руб.");
    expect(out.vm.columns[1].naText).toContain("не измерялось");
    expect(out.vm.rowIdentityIndex).toBe(0);
    expect(out.vm.rows[0][1].text).toBe(formatNumberRu(12.34, 1));
    // число сохранено отдельно от текста
    expect(out.vm.rows[0][1].raw).toBe(12.34);
    expect(out.vm.rows[1][1].isNa).toBe(true);
    expect(out.vm.rows[1][1].text).toContain("нет данных");
    expect(out.vm.denominatorNote).toContain("доля");
  });

  test("пустые/отсутствующие ячейки — честный NA; неизвестные колонки строк отбрасываются со счётчиком", () => {
    const out = buildTableViewModel(table as unknown as Record<string, unknown>, [
      { date: "2020-01-03" },
      { date: "2020-01-04", value: 5, unexpected: 1 },
    ]);
    expect(out.ok).toBe(true);
    if (!out.ok) return;
    expect(out.vm.rows[0][1].isNa).toBe(true);
    expect(out.vm.rows[1][1].text).toBe(formatNumberRu(5, 1));
    expect(out.vm.ignoredCellCount).toBe(1);
  });

  test("нет колонок — честный отказ, пустая таблица не строится", () => {
    const out = buildTableViewModel({ columns: [] }, []);
    expect(out.ok).toBe(false);
    // strict:false jest-tsconfig не сужает положительную ветвь — читаем error честно
    expect(((out as { error?: string }).error ?? "")).toContain("колонок");
  });
});

// ── Heatmap VM ─────────────────────────────────────────────────────

describe("scientificPresenters: buildHeatmapViewModel", () => {
  const descriptor = {
    domain: [0, 10],
    center: null,
    palette: "sequential",
    null_policy: "distinct",
    units: { value: "млн руб.", reason: null },
    row_dimension: { id: "row", label: "Период" },
    column_dimension: { id: "col", label: "Показатель" },
  };

  test("unsigned sequential: интенсивность нормируется фиксированным domain, зажим считается", () => {
    const out = buildHeatmapViewModel(descriptor as unknown as Record<string, unknown>, {
      row_ids: ["r1", "r2"],
      column_ids: ["c1", "c2"],
      values: [
        [0, 10],
        [5, 20], // 20 вне domain — зажим
      ],
    });
    expect(out.ok).toBe(true);
    if (!out.ok) return;
    expect(out.vm.clampedCount).toBe(1);
    const c00 = out.vm.cells[0];
    const c01 = out.vm.cells[1];
    expect(c01.color).not.toBe(c00.color);
    // 5 → середина шкалы: цвет между концами (интерполяция детерминирована)
    expect(out.vm.legend.kind).toBe("continuous");
    expect(out.vm.unitsText).toBe("млн руб.");
  });

  test("signed diverging: центр обязателен, отсутствие — честный отказ БЕЗ фабрикации середины", () => {
    const ok = buildHeatmapViewModel(
      { ...descriptor, palette: "diverging", center: 0 } as unknown as Record<string, unknown>,
      { row_ids: ["r1"], column_ids: ["c1", "c2"], values: [[-10, 10]] },
    );
    expect(ok.ok).toBe(true);
    if (ok.ok) {
      expect(ok.vm.cells[0].color).not.toBe(ok.vm.cells[1].color);
      expect(ok.vm.legend.kind).toBe("continuous");
      expect((ok.vm.legend as { mid: string }).mid).toBeDefined();
    }
    const noCenter = buildHeatmapViewModel(
      { ...descriptor, palette: "diverging", center: null } as unknown as Record<string, unknown>,
      { row_ids: ["r1"], column_ids: ["c1"], values: [[1]] },
    );
    expect(noCenter.ok).toBe(false);
    // strict:false jest-tsconfig не сужает положительную ветвь — читаем error честно
    expect(((noCenter as { error?: string }).error ?? "")).toContain("центр");
  });

  test("null_policy=distinct: null → отдельный цвет NA; absent → ячейка без заливки", () => {
    const distinct = buildHeatmapViewModel(descriptor as unknown as Record<string, unknown>, {
      row_ids: ["r1"],
      column_ids: ["c1", "c2"],
      values: [[null, 4]],
    });
    expect(distinct.ok).toBe(true);
    if (distinct.ok) {
      expect(distinct.vm.cells[0].isNa).toBe(true);
      expect(distinct.vm.cells[0].color).toBe(distinct.vm.naColor);
      expect(distinct.vm.cells[1].isNa).toBe(false);
    }
    const absent = buildHeatmapViewModel(
      { ...descriptor, null_policy: "absent" } as unknown as Record<string, unknown>,
      { row_ids: ["r1"], column_ids: ["c1"], values: [[null]] },
    );
    expect(absent.ok).toBe(true);
    if (absent.ok) {
      expect(absent.vm.cells[0].color).toBeNull();
    }
  });

  test("инвертированный/нечисловой domain — честный отказ", () => {
    const bad = buildHeatmapViewModel(
      { ...descriptor, domain: [10, 0] } as unknown as Record<string, unknown>,
      { row_ids: ["r1"], column_ids: ["c1"], values: [[1]] },
    );
    expect(bad.ok).toBe(false);
    const nan = buildHeatmapViewModel(
      { ...descriptor, domain: [Number.NaN, 10] } as unknown as Record<string, unknown>,
      { row_ids: ["r1"], column_ids: ["c1"], values: [[1]] },
    );
    expect(nan.ok).toBe(false);
  });

  test("categorical: целочисленный индекс → цвет палитры; дробный — честный отказ", () => {
    const ok = buildHeatmapViewModel(
      { ...descriptor, palette: "categorical" } as unknown as Record<string, unknown>,
      { row_ids: ["r1"], column_ids: ["c1", "c2"], values: [[0, 2]] },
    );
    expect(ok.ok).toBe(true);
    if (ok.ok) {
      expect(ok.vm.cells[0].color).toBe(SCIENTIFIC_SERIES_COLORS[0]);
      expect(ok.vm.cells[1].color).toBe(SCIENTIFIC_SERIES_COLORS[2]);
      expect(ok.vm.legend.kind).toBe("discrete");
    }
    const frac = buildHeatmapViewModel(
      { ...descriptor, palette: "categorical" } as unknown as Record<string, unknown>,
      { row_ids: ["r1"], column_ids: ["c1"], values: [[0.5]] },
    );
    expect(frac.ok).toBe(false);
  });
});

// ── Cards VM ───────────────────────────────────────────────────────

describe("scientificPresenters: buildCardsViewModel", () => {
  const cards = [
    { id: "mean", label: "Среднее", value_kind: "number", units: { value: "млн руб.", reason: null }, precision: 2, source_field: "mean_value" },
    { id: "count", label: "Наблюдений", value_kind: "number", units: { value: null, reason: "dimensionless" }, precision: null, source_field: "count_value" },
    { id: "missing", label: "Без значения", value_kind: "unknown", units: null, precision: null, source_field: "absent_field" },
  ];

  test("значения по source_field, единицы честно, отсутствие значения не фабрикуется", () => {
    const out = buildCardsViewModel(cards as unknown as Record<string, unknown>[], { mean_value: 3.14159, count_value: 42 });
    expect(out.ok).toBe(true);
    if (!out.ok) return;
    expect(out.vm[0].valueText).toBe(formatNumberRu(3.14159, 2));
    expect(out.vm[0].unitsText).toBe("млн руб.");
    expect(out.vm[1].valueText).toBe("42");
    expect(out.vm[1].unitsText).toBe(UNIT_REASON_LABELS.dimensionless);
    expect(out.vm[2].valueText).toBe("значение неизвестно");
    expect(out.vm[2].unitsText).toBeNull();
  });

  test("пустой список карточек — честный отказ", () => {
    const out = buildCardsViewModel([], {});
    expect(out.ok).toBe(false);
  });
});
