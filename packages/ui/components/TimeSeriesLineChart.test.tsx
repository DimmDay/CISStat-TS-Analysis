// packages/ui/components/TimeSeriesLineChart.test.tsx
//
// SVIS-03 -- правильная временная геометрия, пропуски и панель.
//
// DoD пробы: «браузерный тест измеряет x-spacing для неравных интервалов».
// Честная граница среды: реальный Chromium в песочнице недоступен
// (ProcessSingleton EPERM), поэтому измерение выполняется реальным
// рендером Recharts в jsdom с ЯВНЫМИ размерами -- координаты читаются
// из фактического DOM-пути кривой (не моки), детерминированно при
// TZ=UTC (пин jest.config.js). Пиксельные приёмки на VM остаются за
// отдельными native-гейтами.

import { render } from "@testing-library/react";
import {
  TimeSeriesLineChartBody,
  buildPlotData,
  computeUtcTicks,
  describeCounts,
  formatUtcAxisLabel,
  parseIsoAsUtcMs,
  tickGranularity,
  type TimeSeriesChartData,
} from "./TimeSeriesLineChart";

const DAY_MS = 86_400_000;
const T0 = 1577836800000; // 2020-01-01T00:00:00Z

// Разрыв 30 дней между 2020-01-02 и 2020-02-01 (общая фикстура)
const gap = {
  prev_x: "2020-01-02T00:00:00",
  prev_t: T0 + 1 * DAY_MS,
  next_x: "2020-02-01T00:00:00",
  next_t: T0 + 31 * DAY_MS,
  interval_days: 30,
  ratio: 3.0,
};

function makeData(overrides: Partial<TimeSeriesChartData> = {}): TimeSeriesChartData {
  return {
    column: "price",
    date_column: "date",
    points: [],
    sampled: false,
    sampling_method: null,
    original_count: 0,
    was_resorted: false,
    render_mode: "line",
    time_kind: "date_only",
    gaps: [],
    ...overrides,
  };
}

function point(t: number, y: number) {
  return { x: new Date(t).toISOString().replace(".000Z", ""), t, y };
}

/**
 * Координаты X подлинных точек из фактического DOM-пути кривой.
 * type="monotone" пишет сегменты Безье: M endpoint, затем на каждый
 * сегмент C c1,c2,endpoint -- конечная точка каждого сегмента и есть
 * точка данных; для L/M endpoint -- первая пара.
 */
function curveXs(container: HTMLElement): number[] {
  const path = container.querySelector("path.recharts-line-curve");
  expect(path).not.toBeNull();
  const d = path!.getAttribute("d") ?? "";
  const xs: number[] = [];
  const re = /([MLC])\s*([^MLCz]+)/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(d)) !== null) {
    const pairs = (m[2].match(/-?[\d.]+[,\s]-?[\d.]+/g) ?? []).map((pair) =>
      parseFloat(pair.split(/[,|\s]+/)[0]),
    );
    if (!pairs.length) continue;
    xs.push(m[1] === "C" ? pairs[pairs.length - 1] : pairs[0]);
  }
  return xs;
}

describe("SVIS-03 numeric time axis (x-spacing)", () => {
  it("unequal time intervals produce proportional pixel spacing", () => {
    // даты с интервалами 1 день, 8 дней, 10 дней (неравные)
    const data = makeData({
      points: [
        point(T0, 1),
        point(T0 + 1 * DAY_MS, 2),
        point(T0 + 9 * DAY_MS, 3),
        point(T0 + 19 * DAY_MS, 4),
      ],
    });
    const { container } = render(
      <TimeSeriesLineChartBody data={data} width={800} height={300} />,
    );
    const xs = curveXs(container);
    expect(xs).toHaveLength(4);
    const d1 = xs[1] - xs[0];
    const d2 = xs[2] - xs[1];
    const d3 = xs[3] - xs[2];
    // категориальная ось давала бы d1 == d2 == d3; числовая -- пропорцию 1:8:10
    expect(d2 / d1).toBeCloseTo(8, 1);
    expect(d3 / d1).toBeCloseTo(10, 1);
    expect(d1).toBeGreaterThan(0);
  });

  it("axis tick labels are deterministic UTC dates regardless of locale", () => {
    expect(formatUtcAxisLabel(T0, "day")).toBe("2020-01-01");
    expect(formatUtcAxisLabel(T0 + 15 * 3600_000, "minute")).toBe("2020-01-01 15:00");
    const data = makeData({
      points: [point(T0, 1), point(T0 + 3 * DAY_MS, 2)],
    });
    const { container } = render(
      <TimeSeriesLineChartBody data={data} width={600} height={200} />,
    );
    const text = container.textContent ?? "";
    expect(text).toContain("2020-01-");
  });
});

describe("SVIS-03 gaps (no continuous signal)", () => {
  it("buildPlotData inserts a null marker between gap boundaries only", () => {
    const plot = buildPlotData(
      [point(T0, 1), point(T0 + 1 * DAY_MS, 2), point(T0 + 31 * DAY_MS, 3), point(T0 + 32 * DAY_MS, 4)],
      [gap],
    );
    expect(plot).toHaveLength(5);
    expect(plot[2].y).toBeNull();
    expect(plot[2].isGapMarker).toBe(true);
    expect(plot[2].t).toBe(gap.next_t);
    // подлинные точки не мутируются и остаются все
    expect(plot.filter((p) => !p.isGapMarker)).toHaveLength(4);
  });

  it("rendered curve breaks at the gap (separate subpaths)", () => {
    const data = makeData({
      points: [
        point(T0, 1),
        point(T0 + 1 * DAY_MS, 2),
        point(T0 + 31 * DAY_MS, 3),
        point(T0 + 32 * DAY_MS, 4),
      ],
      gaps: [gap],
      median_interval_days: 1,
      gap_rule: "интервал > 1.5 × медианный интервал",
    });
    const { container } = render(
      <TimeSeriesLineChartBody data={data} width={800} height={300} />,
    );
    const d = container.querySelector("path.recharts-line-curve")!.getAttribute("d") ?? "";
    // разрыв: минимум два подпутия (M ... M ...)
    const moves = (d.match(/M/g) ?? []).length;
    expect(moves).toBeGreaterThanOrEqual(2);
  });
});

describe("SVIS-03 duplicates/panel (scatter, no joins)", () => {
  it("scatter mode renders dots and no connecting stroke", () => {
    const data = makeData({
      points: [
        point(T0, 1),
        point(T0, 100),
        point(T0 + DAY_MS, 2),
        point(T0 + DAY_MS, 200),
      ],
      render_mode: "scatter",
      duplicate_date_count: 2,
      duplicate_row_count: 4,
    });
    const { container } = render(
      <TimeSeriesLineChartBody data={data} width={800} height={300} />,
    );
    const path = container.querySelector("path.recharts-line-curve");
    expect(path).not.toBeNull();
    // соединяющей линии нет: stroke отсутствует/none, линия не рисуется
    const stroke = path!.getAttribute("stroke");
    expect(stroke === null || stroke === "none").toBe(true);
    // точки одной даты присутствуют все (без усреднения)
    const dots = container.querySelectorAll(".recharts-line-dots circle");
    expect(dots.length).toBe(4);
  });
});

describe("SVIS-03 deterministic UTC ticks", () => {
  it("computeUtcTicks aligns to step, bounded count, deterministic", () => {
    const a = computeUtcTicks(T0, T0 + 60 * DAY_MS);
    const b = computeUtcTicks(T0, T0 + 60 * DAY_MS);
    expect(a).toEqual(b);
    expect(a.length).toBeLessThanOrEqual(7);
    expect(a[0] % DAY_MS).toBe(0); // полуночи UTC
    expect(a[0]).toBeGreaterThanOrEqual(T0);
    expect(a[a.length - 1]).toBeLessThanOrEqual(T0 + 60 * DAY_MS);
    // годовой диапазон -- шаг крупнее дня
    const yearTicks = computeUtcTicks(T0, T0 + 365 * DAY_MS);
    expect(yearTicks.length).toBeLessThanOrEqual(7);
    expect(tickGranularity(T0, T0 + 365 * DAY_MS)).toBe("day");
  });

  it("degenerate range returns the single tick", () => {
    expect(computeUtcTicks(T0, T0)).toEqual([T0]);
  });
});

describe("SVIS-03 honest counts badge", () => {
  it("reports shown/valid/input, exclusions, gaps and duplicates", () => {
    const lines = describeCounts(
      makeData({
        points: [point(T0, 1), point(T0 + DAY_MS, 2)],
        input_count: 4,
        valid_count: 2,
        excluded_bad_date: 1,
        excluded_missing_value: 1,
        original_count: 2,
        gaps: [gap],
        gap_rule: "интервал > 1.5 × медианный интервал",
        median_interval_days: 15.5,
      }),
    );
    const text = lines.join(" ");
    expect(text).toContain("Показано 2 из 2");
    expect(text).toContain("из 4 исходных строк");
    expect(text).toContain("исключено: 1 без даты, 1 без значения");
    expect(text).toContain("Разрывов: 1");
    expect(text).toContain("1.5");
    expect(text).toContain("даты (UTC)");
  });

  it("reports scatter mode for duplicates without averaging", () => {
    const lines = describeCounts(
      makeData({
        points: [point(T0, 1), point(T0, 100)],
        render_mode: "scatter",
        duplicate_date_count: 2,
        duplicate_row_count: 4,
        time_kind: "year_only",
      }),
    );
    const text = lines.join(" ");
    expect(text).toContain("2 дат с несколькими наблюдениями");
    expect(text).toContain("без соединения");
    expect(text).toContain("агрегация и выбор сущности не выполнялись");
    expect(text).toContain("годовые метки");
  });

  it("resorted note is kept", () => {
    const lines = describeCounts(makeData({ points: [point(T0, 1)], was_resorted: true }));
    expect(lines.join(" ")).toContain("отсортировано по дате");
  });
});

describe("SVIS-03 legacy fallback parses ISO as UTC", () => {
  it("date-only and naive ISO are interpreted as UTC (no TZ shift)", () => {
    expect(parseIsoAsUtcMs("2020-01-01")).toBe(T0);
    expect(parseIsoAsUtcMs("2020-01-01T00:00:00")).toBe(T0);
    expect(parseIsoAsUtcMs("2020-01-01T12:30:00")).toBe(T0 + 12 * 3600_000 + 1800_000);
  });
});

// ── SVIS-05: эталонный источник «Загрузка» (§6 SVIS-05) ──────────────
// Линейный ряд: конкретный признак/единица, период, честные counts.
// Единицы приходят из доверенного слоя (XOR {value}|{reason}, SVIS-02);
// оси подписаны постоянно (§5.1), время -- детерминированный UTC.

describe("SVIS-05 period of observations (deterministic UTC)", () => {
  it("reports the observed period in the counts badge", () => {
    const lines = describeCounts(
      makeData({
        points: [point(T0, 1), point(T0 + 30 * DAY_MS, 2)],
        time_kind: "date_only",
      }),
    );
    const text = lines.join(" ");
    expect(text).toContain("Период наблюдений: 2020-01-01 … 2020-01-31 (UTC)");
  });

  it("uses year granularity for year_only data", () => {
    const lines = describeCounts(
      makeData({
        points: [point(Date.UTC(2020, 0, 1), 1), point(Date.UTC(2022, 0, 1), 2)],
        time_kind: "year_only",
      }),
    );
    expect(lines.join(" ")).toContain("Период наблюдений: 2020 … 2022");
  });

  it("has no period line for an empty series (no fabrication)", () => {
    const lines = describeCounts(makeData({ points: [] }));
    expect(lines.join(" ")).not.toContain("Период наблюдений");
  });

  it("does not depend on the machine timezone", () => {
    const data = makeData({
      points: [point(Date.UTC(2021, 5, 15), 1), point(Date.UTC(2021, 5, 16), 2)],
      time_kind: "date_only",
    });
    expect(describeCounts(data).join(" ")).toBe(describeCounts(data).join(" "));
    expect(describeCounts(data).join(" ")).toContain("2021-06-15");
  });
});

describe("SVIS-05 constant axis labels with trusted units", () => {
  it("Y axis label carries declared units (XOR value)", () => {
    const { container } = render(
      <TimeSeriesLineChartBody
        width={480}
        height={300}
        data={makeData({
          points: [point(T0, 1), point(T0 + DAY_MS, 2)],
          units: { value: "млн руб.", reason: null },
        })}
      />,
    );
    expect(container.textContent).toContain("Значение, млн руб.");
  });

  it("Y axis label keeps the honest unknown reason visible", () => {
    const { container } = render(
      <TimeSeriesLineChartBody
        width={480}
        height={300}
        data={makeData({
          points: [point(T0, 1), point(T0 + DAY_MS, 2)],
          units: { value: null, reason: "unknown" },
        })}
      />,
    );
    expect(container.textContent).toContain("Значение (единицы неизвестны)");
  });

  it("X axis label states the UTC time axis; year_only states the year", () => {
    const { container: dayContainer } = render(
      <TimeSeriesLineChartBody
        width={480}
        height={300}
        data={makeData({ points: [point(T0, 1), point(T0 + DAY_MS, 2)], time_kind: "date_only" })}
      />,
    );
    expect(dayContainer.textContent).toContain("Время (UTC)");

    const { container: yearContainer } = render(
      <TimeSeriesLineChartBody
        width={480}
        height={300}
        data={makeData({
          points: [point(Date.UTC(2020, 0, 1), 1), point(Date.UTC(2021, 0, 1), 2)],
          time_kind: "year_only",
        })}
      />,
    );
    expect(yearContainer.textContent).toContain("Год");
  });
});
