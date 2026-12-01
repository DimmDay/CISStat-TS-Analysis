// packages/ui/components/DecompositionSeriesChart.test.tsx
//
// SVIS-05 -- декомпозиция: реальные legend и выбранные компоненты;
// метод/частота/период из результата; эвристическая цикличность
// маркируется (upgrade_science_visual.md §6 SVIS-05).
//
// Фиксируется:
//  1. Легенда строится из ФАКТИЧЕСКИ отрисованных серий: скрытая
//     чекбоксом компонента не рендерится и не попадает в легенду.
//  2. Метод/частота/период ИЗ РЕЗУЛЬТАТА видны под графиком без
//     наведения (строка buildDecompositionResultLine); без метода
//     (legacy) -- строка не фабрикуется.
//  3. Эвристическая цикличность остаётся честно маркированной.
//  4. Единицы ряда (STL аддитивен -- компоненты в тех же единицах)
//     подписаны на оси Y из доверенного слоя.

import { render, screen } from "@testing-library/react";
import { DecompositionSeriesChart, type DecompositionSeriesData } from "./DecompositionSeriesChart";

// jsdom не измеряет layout (ResizeObserver-стаб размеры не отдаёт):
// ResponsiveContainer не монтирует диаграмму без размеров. Прецедент
// SVIS-03/04 -- явные размеры; реальный Recharts (оси/легенда/линии
// НЕ моки), координаты читаются из DOM.
jest.mock("recharts", () => {
  const actual = jest.requireActual("recharts") as Record<string, unknown>;
  const React = require("react") as typeof import("react");
  const MockedResponsiveContainer = ({ children }: { children: React.ReactElement }) =>
    React.createElement(
      "div",
      { className: "recharts-responsive-container" },
      React.cloneElement(children, { width: 480, height: 300 }),
    );
  return { ...actual, ResponsiveContainer: MockedResponsiveContainer };
});

function makeData(overrides: Partial<DecompositionSeriesData> = {}): DecompositionSeriesData {
  return {
    applicable: true,
    reason: null,
    method: "STL",
    sampled: false,
    sampling_method: null,
    original_count: 12,
    points: Array.from({ length: 12 }, (_, i) => ({
      x: `2020-01-${String(i + 1).padStart(2, "0")}`,
      trend: 10 + i * 0.1,
      seasonal: Math.sin(i / 2) * 2,
      cyclical: Math.cos(i / 3),
      resid: (i % 3) * 0.5,
    })),
    ...overrides,
  };
}

describe("SVIS-05 decomposition: legend from the actual rendered series", () => {
  it("legend shows the toggled-on components only", () => {
    const { container } = render(<DecompositionSeriesChart data={makeData()} loading={false} />);
    const legendText = container.querySelector(".recharts-legend-wrapper")?.textContent ?? "";
    // дефолтные тумблеры: Тренд+Сезонность вкл, Цикличность+Остаток выкл
    expect(legendText).toContain("Тренд");
    expect(legendText).toContain("Сезонность");
    expect(legendText).not.toContain("Остаток");
  });

  it("toggling a component on adds it to legend and DOM", () => {
    const { container } = render(<DecompositionSeriesChart data={makeData()} loading={false} />);
    const toggle = screen.getByTestId("decomposition-toggle-resid");
    (toggle as HTMLInputElement).click();
    const legendText = container.querySelector(".recharts-legend-wrapper")?.textContent ?? "";
    expect(legendText).toContain("Остаток");
    expect(container.querySelectorAll(".recharts-line").length).toBeGreaterThanOrEqual(3);
  });
});

describe("SVIS-05 decomposition: method/frequency/period from the result", () => {
  it("reports method, frequency and period below the chart", () => {
    render(
      <DecompositionSeriesChart
        data={makeData({ frequency_label: "дневная (недельная сезонность)", period_used: 7 })}
        loading={false}
      />,
    );
    expect(screen.getByText(/Метод: STL · частота: дневная \(недельная сезонность\) · период: 7/)).toBeTruthy();
  });

  it("stays honest when the legacy result has no period", () => {
    render(<DecompositionSeriesChart data={makeData({ frequency_label: null, period_used: null })} loading={false} />);
    expect(screen.getByText(/период: не определён/)).toBeTruthy();
  });

  it("heuristic cyclicity keeps its honest mark", () => {
    render(<DecompositionSeriesChart data={makeData()} loading={false} />);
    expect(screen.getByText(/Цикличность — оценочная эвристика/)).toBeTruthy();
  });

  it("Y axis carries the series units (STL components share them)", () => {
    const { container } = render(
      <DecompositionSeriesChart data={makeData({ units: { value: "млн руб.", reason: null } })} loading={false} />,
    );
    expect(container.textContent).toContain("Значение, млн руб.");
  });
});

describe("SVIS-05 decomposition: honest states", () => {
  it("inapplicable result renders nothing (gate parity with badges)", () => {
    const { container } = render(
      <DecompositionSeriesChart data={makeData({ applicable: false, reason: "панельные данные", points: [] })} loading={false} />,
    );
    expect(container.querySelector(".recharts-wrapper")).toBeNull();
  });

  it("loading state is visible, not a fake chart", () => {
    render(<DecompositionSeriesChart data={null} loading />);
    expect(screen.getByText("Считаем разложение ряда…")).toBeTruthy();
  });
});
