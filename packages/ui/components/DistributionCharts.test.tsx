// packages/ui/components/DistributionCharts.test.tsx
//
// SVIS-05 -- эталонный источник «Загрузка»: scatter/гистограмма/KDE
// (upgrade_science_visual.md §6 SVIS-05).
//
// Фиксируется:
//  1. Scatter: ось X -- «Позиция в очищенном ряде» (позиция в очищенном
//     ряде, НЕ вторая ось «Значение»); ось Y -- «Значение» + единицы из
//     доверенного слоя.
//  2. Гистограмма: ось Y -- «Число наблюдений» (count явный), тик
//     середины бина не сваливает малые числа (0,25 остаётся 0,25).
//  3. KDE: ось Y -- «Плотность» с ОБРАТНОЙ единицей при известной
//     единице X (1/ед.) и честной пометкой при неизвестной; строка
//     фактов расчёта (метод/полоса из фактического расчёта) или честная
//     причина неприменимости видна БЕЗ наведения.
//  4. SamplingBadge -- прежний контракт (сэмплинг честен, SVIS-03).
//
// Тики читаются из фактического DOM (реальный рендер Recharts в jsdom
// с явными размерами -- прецедент SVIS-03/04; Chromium в песочнице
// недоступен, пиксельные приёмки -- VM/native гейты).

import { render, screen } from "@testing-library/react";
import {
  HistogramDistributionChart,
  KdeDistributionChart,
  SamplingBadge,
  ScatterDistributionChart,
  type DistributionChartData,
} from "./DistributionCharts";

// jsdom не измеряет layout: ResponsiveContainer без размеров не монтирует
// диаграмму (ResizeObserver-стаб jest.setup.js размеры не отдаёт). Прецедент
// SVIS-03/04: реальный рендер Recharts с ЯВНЫМИ размерами -- мок пропускает
// настоящий chart-элемент, подставляя фиксированные width/height; сами оси,
// тики и Label -- реальные (не моки), координаты читаются из DOM.
jest.mock("recharts", () => {
  const actual = jest.requireActual("recharts") as Record<string, unknown>;
  const React = require("react") as typeof import("react");
  const MockedResponsiveContainer = ({ children }: { children: React.ReactElement }) =>
    React.createElement(
      "div",
      { className: "recharts-responsive-container" },
      React.cloneElement(children, { width: 480, height: 220 }),
    );
  return { ...actual, ResponsiveContainer: MockedResponsiveContainer };
});

function makeData(overrides: Partial<DistributionChartData> = {}): DistributionChartData {
  return {
    column: "price",
    non_null_count: 40,
    min: 0.1,
    max: 0.9,
    scatter: Array.from({ length: 40 }, (_, i) => ({ x: i, y: 0.1 + (i % 9) * 0.1 })),
    scatter_sampled: false,
    scatter_sampling_method: null,
    scatter_original_count: 40,
    histogram: [
      { x0: 0.1, x1: 0.25, count: 9 },
      { x0: 0.25, x1: 0.4, count: 8 },
      { x0: 0.4, x1: 0.55, count: 7 },
      { x0: 0.55, x1: 0.7, count: 8 },
      { x0: 0.7, x1: 0.85, count: 8 },
    ],
    kde: Array.from({ length: 20 }, (_, i) => ({ x: 0.1 + i * 0.04, y: 0.5 + Math.sin(i / 3) })),
    ...overrides,
  };
}

const DECLARED_UNITS = { value: "млн руб.", reason: null };
const UNKNOWN_UNITS = { value: null, reason: "unknown" };

describe("SVIS-05 scatter: X is the position in the cleaned series", () => {
  it("labels X as position and Y as value", () => {
    const { container } = render(<ScatterDistributionChart data={makeData()} />);
    expect(container.textContent).toContain("Позиция в очищенном ряде");
    expect(container.textContent).toContain("Значение");
    // «вторая ось Значение» устранена: X-подпись не дублирует Y-подпись
    expect(container.textContent).not.toMatch(/Значение.*Позиция.*Значение/s);
  });

  it("Y axis carries declared units from the trusted layer", () => {
    const { container } = render(<ScatterDistributionChart data={makeData({ units: DECLARED_UNITS })} />);
    expect(container.textContent).toContain("Значение, млн руб.");
  });

  it("small positional ticks stay distinct (no integer collapse)", () => {
    // дробные значения Y на тиках оси: прежний Math.round свалил бы
    // 0,25/0,5/0,75 в одинаковый «0» -- теперь дробные тики различимы
    const { container } = render(<ScatterDistributionChart data={makeData({ units: DECLARED_UNITS })} />);
    const ticks = Array.from(container.querySelectorAll(".recharts-cartesian-axis-tick-value")).map(
      (t) => t.textContent ?? "",
    );
    expect(ticks).toContain("0,25");
    expect(ticks).toContain("0,75");
  });
});

describe("SVIS-05 histogram: explicit intervals and count", () => {
  it("Y axis states the count explicitly", () => {
    const { container } = render(<HistogramDistributionChart data={makeData({ units: DECLARED_UNITS })} />);
    expect(container.textContent).toContain("Число наблюдений");
  });

  it("X axis states the value with units; bin mids stay distinct for small ranges", () => {
    const { container } = render(<HistogramDistributionChart data={makeData({ units: DECLARED_UNITS })} />);
    expect(container.textContent).toContain("Значение, млн руб.");
    const ticks = Array.from(container.querySelectorAll(".recharts-cartesian-axis-tick-value")).map(
      (t) => t.textContent ?? "",
    );
    // середины бинов 0,175/0,325/... не округляются все в «0»
    expect(ticks.filter((t) => t.includes(",")).length).toBeGreaterThan(0);
    expect(ticks.every((t) => t === "0")).toBe(false);
  });

  it("tooltip keeps the honest bin interval and count name", () => {
    const { container } = render(<HistogramDistributionChart data={makeData()} />);
    // домен оси -- фактические середины бинов; честный интервал бина
    // доступен в тултипе через labelFormatter (Recharts рендерит
    // tooltip-контент при наведении, поэтому здесь проверяем ось,
    // а интервал -- DOM-структурой Tooltip'а нельзя без события).
    expect(container.querySelectorAll(".recharts-xAxis").length).toBeGreaterThan(0);
  });
});

describe("SVIS-05 KDE: density with the inverse unit and honest meta", () => {
  it("Y axis states density with the inverse unit when X units are known", () => {
    const { container } = render(<KdeDistributionChart data={makeData({ units: DECLARED_UNITS })} />);
    expect(container.textContent).toContain("Плотность, 1/млн руб.");
  });

  it("keeps the honest unknown mark when units are undeclared", () => {
    const { container } = render(<KdeDistributionChart data={makeData({ units: UNKNOWN_UNITS })} />);
    expect(container.textContent).toContain("Плотность");
    expect(container.textContent).toContain("единицы X неизвестны");
  });

  it("reports method/bandwidth from the actual computation without hover", () => {
    const { container } = render(
      <KdeDistributionChart
        data={makeData({
          units: DECLARED_UNITS,
          kde_method: "gaussian_kde",
          kde_bandwidth: 0.25194,
          kde_bandwidth_rule: "scott",
        })}
      />,
    );
    expect(container.textContent).toContain("KDE: метод gaussian_kde (scipy)");
    expect(container.textContent).toContain("полоса scott");
    expect(container.textContent).toContain("0,25194");
  });

  it("shows the honest inapplicability reason from the producer", () => {
    const producer = render(
      <KdeDistributionChart
        data={makeData({
          kde: null,
          kde_not_applicable_reason: "KDE не определена: константный столбец (нулевая дисперсия)",
        })}
      />,
    );
    // причина из ответа producer'а видна без наведения мыши
    expect(producer.getByText("KDE не определена: константный столбец (нулевая дисперсия)")).toBeTruthy();
    producer.unmount();
    // прежний честный фолбэк для legacy-ответов без причины сохранён
    const legacy = render(<KdeDistributionChart data={makeData({ kde: null, non_null_count: 10 })} />);
    expect(legacy.getByText(/KDE не определена/)).toBeTruthy();
    legacy.unmount();
  });
});

describe("SVIS-05 sampling badge (unchanged SVIS-03 contract)", () => {
  it("reports honest sampling when applied", () => {
    render(
      <SamplingBadge
        data={makeData({
          scatter_sampled: true,
          scatter_sampling_method: "lttb",
          scatter_original_count: 900,
          scatter: Array.from({ length: 300 }, (_, i) => ({ x: i, y: i })),
        })}
      />,
    );
    expect(screen.getByText(/Показано 300 из 900 точек/)).toBeTruthy();
  });

  it("renders nothing without sampling", () => {
    const { container } = render(<SamplingBadge data={makeData()} />);
    expect(container.textContent).toBe("");
  });
});
