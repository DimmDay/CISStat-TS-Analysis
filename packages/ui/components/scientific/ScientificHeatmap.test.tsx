// packages/ui/components/scientific/ScientificHeatmap.test.tsx
//
// SVIS-04 — общая экранная теплокарта поверх pgv.scientific_presentation/1.
//
// Требования плана (§6 SVIS-04): signed/unsigned domains, фиксированные
// meaningful ranges (зажим честно считается), center, continuous/discrete
// legend, отдельный цвет NA; отсутствие отличается от нуля.

import { render, screen } from "@testing-library/react";
import { ScientificHeatmap, type SpHeatmapVM as HeatmapVM } from "./ScientificHeatmap";

const VM: HeatmapVM = {
  rows: ["r1", "r2"],
  columns: ["c1", "c2"],
  rowDimension: "Период",
  columnDimension: "Показатель",
  unitsText: "млн руб.",
  palette: "sequential",
  cells: [
    { rowId: "r1", colId: "c1", intensity: 0, color: "#E8EAF6", isNa: false, isClamped: false, text: "0" },
    { rowId: "r1", colId: "c2", intensity: 1, color: "#2E3192", isNa: false, isClamped: false, text: "10" },
    { rowId: "r2", colId: "c1", intensity: 0.5, color: "#8B8CC4", isNa: false, isClamped: false, text: "5" },
    { rowId: "r2", colId: "c2", intensity: null, color: "#9CA3AF", isNa: true, isClamped: false, text: "нет данных" },
  ],
  legend: { kind: "continuous", min: "0", mid: null, max: "10" },
  naColor: "#9CA3AF",
  naLabel: "нет данных",
  clampedCount: 0,
};

describe("ScientificHeatmap: честная раскраска и легенда", () => {
  test("ячейки окрашены по intensity из фиксированного domain; NA — отдельный цвет", () => {
    render(<ScientificHeatmap vm={VM} />);
    const cells = screen.getAllByTestId("hm-cell");
    expect(cells.length).toBe(4);
    const byPos = (r: string, c: string) =>
      cells.find((el) => el.getAttribute("data-row") === r && el.getAttribute("data-col") === c)!;
    expect(byPos("r1", "c1").getAttribute("fill")).toBe("#E8EAF6");
    expect(byPos("r1", "c2").getAttribute("fill")).toBe("#2E3192");
    expect(byPos("r2", "c1").getAttribute("fill")).toBe("#8B8CC4");
    // null ≠ ноль: NA-ячейка имеет отдельный цвет и data-na
    const na = byPos("r2", "c2");
    // заливка — отдельный штриховой паттерн, основанный на naColor
    expect(na.getAttribute("fill")).toContain("svis-hm-na");
    const patternRect = document.querySelector("defs pattern rect");
    expect(patternRect!.getAttribute("fill")).toBe("#9CA3AF");
    expect(na.getAttribute("data-na")).toBe("true");
    expect(na.getAttribute("aria-label")).toContain("нет данных");
  });

  test("размерности и единицы видны без наведения; легенда continuous с min/max", () => {
    render(<ScientificHeatmap vm={VM} />);
    expect(screen.getByTestId("hm-row-dim").textContent).toContain("Период");
    expect(screen.getByTestId("hm-col-dim").textContent).toContain("Показатель");
    expect(screen.getByTestId("hm-units").textContent).toContain("млн руб.");
    const legend = screen.getByTestId("hm-legend");
    expect(legend.textContent).toContain("0");
    expect(legend.textContent).toContain("10");
  });

  test("diverging: легенда несёт центр; зажатые значения считаются честно", () => {
    render(
      <ScientificHeatmap
        vm={{
          ...VM,
          palette: "diverging",
          legend: { kind: "continuous", min: "-10", mid: "0", max: "10" },
          clampedCount: 3,
        }}
      />,
    );
    const legend = screen.getByTestId("hm-legend");
    expect(legend.textContent).toContain("-10");
    expect(legend.textContent).toContain("0");
    expect(legend.textContent).toContain("10");
    expect(screen.getByTestId("hm-clamped").textContent).toContain("3");
  });

  test("discrete legend: цвет+подпись категории; цвет не единственный носитель", () => {
    render(
      <ScientificHeatmap
        vm={{
          ...VM,
          palette: "categorical",
          legend: {
            kind: "discrete",
            entries: [
              { color: "#2E3192", label: "низкая" },
              { color: "#2563EB", label: "средняя" },
            ],
          },
        }}
      />,
    );
    const legend = screen.getByTestId("hm-legend");
    expect(legend.textContent).toContain("низкая");
    expect(legend.textContent).toContain("средняя");
    expect(legend.querySelectorAll("[data-testid='hm-legend-swatch']").length).toBe(2);
  });

  test("null_policy=absent: NA-ячейка не рисуется (пропуск не становится цветом)", () => {
    render(
      <ScientificHeatmap
        vm={{ ...VM, cells: VM.cells.filter((c) => !c.isNa) }}
      />,
    );
    expect(screen.getAllByTestId("hm-cell").length).toBe(3);
    expect(screen.getAllByTestId("hm-cell")[0].getAttribute("data-na")).toBeNull();
  });
});
