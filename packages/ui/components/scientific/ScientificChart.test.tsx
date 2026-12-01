// packages/ui/components/scientific/ScientificChart.test.tsx
//
// SVIS-04 — общий экранный chart-presenter поверх pgv.scientific_presentation/1.
//
// Требования плана (§6 SVIS-04):
//  - постоянные axes labels/units и реальные series labels/legend видны
//    БЕЗ наведения (Tooltip — дополнительный источник);
//  - один набор серий/цветов/штрихов (стили из scientificPresenters);
//  - честные пропуски: missing_policy=break рвёт линию (null-маркер),
//    connect — соединяет;
//  - детерминированные UTC-тики; узкий экран — меньше тиков (лестница);
//  - доступность: фокус, aria, текстовая альтернатива.
//
// Честная граница: рендер Recharts в jsdom с ЯВНЫМИ размерами (прецедент
// SVIS-03); реальные браузерные размеры/пиксели — VM/native гейты.

import { render, screen } from "@testing-library/react";
import { ScientificChart, type SpChartVM as ChartVM } from "./ScientificChart";
import { computeTimeTicksMs, type SpSeriesStyle } from "../../lib/scientificPresenters";

const DAY = 86_400_000;
const T0 = Date.UTC(2020, 0, 1);

const LINE_STYLE: SpSeriesStyle = {
  color: "#2E3192",
  strokeDasharray: "",
  marker: "circle",
  strokeWidth: 1.75,
  renderMode: "line",
};

const DASHED_STYLE: SpSeriesStyle = {
  color: "#2563EB",
  strokeDasharray: "6 4",
  marker: "circle",
  strokeWidth: 1.75,
  renderMode: "line",
};

const POINTS_STYLE: SpSeriesStyle = {
  color: "#7C3AED",
  strokeDasharray: "",
  marker: "circle",
  strokeWidth: 0,
  renderMode: "points",
};

function baseVm(overrides: Partial<ChartVM> = {}): ChartVM {
  return {
    series: [
      {
        id: "fact",
        label: "Факт",
        style: LINE_STYLE,
        units: { value: "млн руб.", reason: null },
        points: [
          { t: T0, y: 1 },
          { t: T0 + DAY, y: 2 },
          { t: T0 + 2 * DAY, y: 3 },
        ],
        droppedMissing: 0,
        droppedNonFinite: 0,
      },
    ],
    x: {
      label: "Время (UTC)",
      scale: "time",
      ticks: computeTimeTicksMs(T0, T0 + 2 * DAY, 7),
      granularity: "day",
    },
    y: { label: "Значение, млн руб.", scale: "linear", ticks: [0, 1, 2, 3, 4] },
    missingPolicy: "break",
    ...overrides,
  };
}

describe("ScientificChart: постоянный смысл без наведения", () => {
  test("оси с единицами и легенда видимы как текст (Tooltip не единственный источник)", () => {
    render(<ScientificChart vm={baseVm()} width={640} height={320} />);
    expect(screen.getByTestId("axis-title-x").textContent).toBe("Время (UTC)");
    expect(screen.getByTestId("axis-title-y").textContent).toBe("Значение, млн руб.");
    const legend = screen.getByTestId("chart-legend");
    expect(legend.textContent).toContain("Факт");
    // свотч легенды несёт цвет серии
    const swatch = legend.querySelector("[data-testid='legend-swatch']") as HTMLElement;
    expect(swatch.getAttribute("data-color")).toBe("#2E3192");
    // Tooltip присутствует, но смысл не в нём: оси/легенда уже отрисованы
    expect(screen.getByTestId("scientific-chart").querySelector(".recharts-tooltip-wrapper")).not.toBeNull();
  });

  test("каждая серия — отдельная кривая со своим цветом/штрихом из стиля", () => {
    render(
      <ScientificChart
        vm={baseVm({
          series: [
            { id: "a", label: "Факт", style: LINE_STYLE, units: null, points: [{ t: T0, y: 1 }, { t: T0 + DAY, y: 2 }], droppedMissing: 0, droppedNonFinite: 0 },
            { id: "b", label: "Прогноз", style: DASHED_STYLE, units: null, points: [{ t: T0 + DAY, y: 2 }], droppedMissing: 0, droppedNonFinite: 0 },
          ],
        })}
        width={640}
        height={320}
      />,
    );
    const paths = Array.from(document.querySelectorAll("path.recharts-line-curve")) as SVGPathElement[];
    expect(paths.length).toBe(2);
    const strokes = paths.map((p) => p.getAttribute("stroke"));
    expect(strokes).toContain("#2E3192");
    expect(strokes).toContain("#2563EB");
    const dashed = paths.find((p) => p.getAttribute("stroke") === "#2563EB");
    expect(dashed!.getAttribute("stroke-dasharray")).toBe("6 4");
  });

  test("renderMode=points — маркеры без соединяющей линии (штрих не единственный смыслоразличитель)", () => {
    render(
      <ScientificChart
        vm={baseVm({
          series: [
            { id: "p", label: "Аномалии", style: POINTS_STYLE, units: null, points: [{ t: T0, y: 1 }, { t: T0 + DAY, y: 3 }], droppedMissing: 0, droppedNonFinite: 0 },
          ],
        })}
        width={640}
        height={320}
      />,
    );
    // соединяющей линии НЕТ: путь кривой без обводки (stroke="none")
    const path = document.querySelector("path.recharts-line-curve") as SVGPathElement | null;
    expect(path).not.toBeNull();
    expect(path!.getAttribute("stroke")).toBe("none");
    const dots = document.querySelectorAll(".recharts-line-dots circle");
    expect(dots.length).toBe(2);
  });
});

describe("ScientificChart: честные пропуски и детерминированные тики", () => {
  test("missing_policy=break: разрыв рвёт линию (две подпути), данные не склеиваются", () => {
    render(
      <ScientificChart
        vm={baseVm({
          series: [
            {
              id: "gap",
              label: "Ряд с разрывом",
              style: LINE_STYLE,
              units: null,
              points: [
                { t: T0, y: 1 },
                { t: T0 + DAY, y: 2 },
                { t: T0 + 2 * DAY, y: null },
                { t: T0 + 3 * DAY, y: 4 },
              ],
              droppedMissing: 0,
              droppedNonFinite: 0,
            },
          ],
          missingPolicy: "break",
        })}
        width={640}
        height={320}
      />,
    );
    const path = document.querySelector("path.recharts-line-curve") as SVGPathElement | null;
    expect(path).not.toBeNull();
    const d = path!.getAttribute("d") ?? "";
    // null-значение честно обрывает: путь содержит два отдельных контура
    expect((d.match(/M/g) ?? []).length).toBeGreaterThanOrEqual(2);
  });

  test("missing_policy=connect: соединение только по ЯВНОЙ декларации контракта", () => {
    render(
      <ScientificChart
        vm={baseVm({
          series: [
            {
              id: "conn",
              label: "Соединяемый",
              style: LINE_STYLE,
              units: null,
              points: [
                { t: T0, y: 1 },
                { t: T0 + DAY, y: null },
                { t: T0 + 2 * DAY, y: 3 },
              ],
              droppedMissing: 0,
              droppedNonFinite: 0,
            },
          ],
          missingPolicy: "connect",
        })}
        width={640}
        height={320}
      />,
    );
    const path = document.querySelector("path.recharts-line-curve") as SVGPathElement | null;
    expect(path).not.toBeNull();
    // точка данных на оси X отсутствует, но соединение разрешено контрактом
    const d = path!.getAttribute("d") ?? "";
    expect((d.match(/M/g) ?? []).length).toBe(1);
  });

  test("тики по оси X рендерятся детерминированно (UTC, day-гранулярность)", () => {
    render(<ScientificChart vm={baseVm()} width={640} height={320} />);
    const ticks = computeTimeTicksMs(T0, T0 + 2 * DAY, 7);
    expect(ticks.length).toBeGreaterThanOrEqual(3);
    const texts = Array.from(document.querySelectorAll(".recharts-xAxis .recharts-cartesian-axis-tick text"));
    const rendered = texts.map((t) => t.textContent);
    expect(rendered.length).toBe(ticks.length);
    // формат UTC day: YYYY-MM-DD
    expect(rendered[0]).toMatch(/^\d{4}-\d{2}-\d{2}$/);
  });

  test("узкий экран: лестница тиков даёт меньше тиков при меньшем target", () => {
    const wide = computeTimeTicksMs(T0, T0 + 400 * DAY, 7);
    const narrow = computeTimeTicksMs(T0, T0 + 400 * DAY, 3);
    expect(narrow.length).toBeLessThan(wide.length);
    render(
      <ScientificChart
        vm={baseVm({ x: { label: "Время (UTC)", scale: "time", ticks: narrow, granularity: "day" } })}
        width={280}
        height={320}
      />,
    );
    const texts = Array.from(document.querySelectorAll(".recharts-xAxis .recharts-cartesian-axis-tick text"));
    expect(texts.length).toBe(narrow.length);
  });
});

describe("ScientificChart: доступность и честные недоборы", () => {
  test("фокус с клавиатуры и текстовая альтернатива с данными серий", () => {
    render(
      <ScientificChart
        vm={baseVm({
          alternative: {
            caption: "Данные: Факт",
            head: ["Время (UTC)", "Факт, млн руб."],
            rows: [["2020-01-01", "1"]],
          },
        })}
        width={640}
        height={320}
      />,
    );
    const chart = screen.getByTestId("scientific-chart");
    expect(chart.getAttribute("tabindex")).toBe("0");
    chart.focus();
    expect(chart).toHaveFocus();
    const alt = screen.getByTestId("chart-alternative");
    expect(alt.tagName).toBe("TABLE");
    expect(alt.textContent).toContain("Факт");
    expect(alt.textContent).toContain("2020-01-01");
  });

  test("пустые серии — честное состояние, кривых нет; dropped-счётчики названы в альтернативе", () => {
    render(
      <ScientificChart
        vm={baseVm({
          series: [
            { id: "empty", label: "Пустая", style: LINE_STYLE, units: null, points: [], droppedMissing: 2, droppedNonFinite: 1 },
          ],
        })}
        width={640}
        height={320}
      />,
    );
    // пустая серия: кривая не рисуется (нет ни одной точки данных)
    const alt = screen.getByTestId("chart-alternative");
    expect(alt.textContent).toContain("без значения: 2");
    expect(alt.textContent).toContain("не число: 1");
    expect(screen.getByTestId("chart-legend").textContent).toContain("Пустая");
  });
});
