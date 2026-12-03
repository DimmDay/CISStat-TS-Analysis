"use client";

// packages/ui/components/scientific/ScientificChart.tsx
//
// SVIS-04 — общий экранный chart-presenter поверх pgv.scientific_presentation/1
// (план upgrade_science_visual.md §5.2/§6 SVIS-04).
//
// Принципы:
//  - компонент НЕ содержит view-specific if-ов: поведение определяется
//    view-моделью scientificPresenters (серии, стили, оси, тики, политика
//    пропусков);
//  - постоянный смысл БЕЗ наведения: заголовки осей с единицами и легенда
//    из реальных серий рендерятся как видимый текст; Tooltip — только
//    дополнительный слой;
//  - честные пропуски: missing_policy=break рвёт линию null-маркерами
//    (connectNulls=false), connect соединяет ТОЛЬКО по явной декларации;
//    renderMode=points — маркеры без соединяющей линии (stroke="none");
//  - детерминированные UTC-тики (лестницы presenters), без локали машины;
//  - один набор серий/цветов/штрихов (стили приходят из vm.series[].style).
//
// Честная граница: явные width/height (SSR- и тест-детерминизм, прецедент
// SVIS-03); экранная обвязка с ResponsiveContainer подключается в SVIS-05.
// Модуль не экспортируется barrel'ом; подключение сцен — SVIS-05+.

import React from "react";
import {
  CartesianGrid,
  ComposedChart,
  Line,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  formatSpNumber,
  formatUtcInstant,
  type SpChartVM,
  type SpFigureAlternative,
} from "../../lib/scientificPresenters";

export type { SpChartVM } from "../../lib/scientificPresenters";

function AlternativeRows({ vm }: { vm: SpChartVM }) {
  const head: string[] = [vm.x.label, ...vm.series.map((s) => (s.unitsText ? `${s.label}, ${s.unitsText}` : s.label))];
  const byT = new Map<number, Record<string, number | null>>();
  for (const s of vm.series) {
    for (const p of s.points) {
      const row = byT.get(p.t) ?? {};
      row[s.id] = p.y;
      byT.set(p.t, row);
    }
  }
  const ts = Array.from(byT.keys()).sort((a, b) => a - b);
  const fmtX = (t: number) =>
    vm.x.scale === "time" ? formatUtcInstant(t, vm.x.granularity ?? "day") : formatSpNumber(t, null);
  const rows: string[][] = ts.map((t) => {
    const row = byT.get(t) ?? {};
    return [fmtX(t), ...vm.series.map((s) => (row[s.id] === null || row[s.id] === undefined ? "нет данных" : formatSpNumber(row[s.id] as number, null)))];
  });
  for (const s of vm.series) {
    if (s.droppedMissing > 0) rows.push([s.label, `без значения: ${s.droppedMissing}`]);
    if (s.droppedNonFinite > 0) rows.push([s.label, `не число: ${s.droppedNonFinite}`]);
  }
  return { head, rows };
}

export interface ScientificChartProps {
  vm: SpChartVM;
  width: number;
  height: number;
  showLegend?: boolean;
  focusable?: boolean;
  testId?: string;
  fontSize?: number;
  chartId?: string;
}

/**
 * Общий научный линейный/точечный chart. Все данные и стили приходят из
 * view-модели; компонент не решает ничего о смысле серии.
 */
export function ScientificChart({
  vm,
  width,
  height,
  showLegend = true,
  focusable = true,
  testId = "scientific-chart",
  fontSize = 11,
  chartId,
}: ScientificChartProps) {
  // Объединённые строки по оси t: точка каждой серии или честный null
  const tSet = new Set<number>();
  for (const s of vm.series) for (const p of s.points) tSet.add(p.t);
  const ts = Array.from(tSet).sort((a, b) => a - b);
  const yBySeriesT = new Map<string, Map<number, number | null>>();
  for (const s of vm.series) {
    const map = new Map<number, number | null>();
    for (const p of s.points) map.set(p.t, p.y);
    yBySeriesT.set(s.id, map);
  }
  const plotData = ts.map((t) => {
    const row: Record<string, number | null | number> = { t };
    for (const s of vm.series) {
      const map = yBySeriesT.get(s.id)!;
      row[s.id] = map.has(t) ? map.get(t)! : null;
    }
    return row;
  });

  const connectNulls = vm.missingPolicy === "connect";
  const xFormatter = (value: number) =>
    vm.x.scale === "time"
      ? formatUtcInstant(value, vm.x.granularity ?? "day")
      : formatSpNumber(value, null);
  const yFormatter = (value: number) => formatSpNumber(value, null);

  const alt = AlternativeRows({ vm });

  return (
    <figure
      data-testid={testId}
      data-svis="scientific-chart"
      tabIndex={focusable ? 0 : undefined}
      aria-label={vm.y.label}
      className="svis-scientific-chart"
    >
      <div data-testid="axis-title-x" className="svis-axis-title-x text-[11px] text-neutral-500">
        {vm.x.label}
      </div>
      <div className="flex items-stretch">
        <div
          data-testid="axis-title-y"
          className="svis-axis-title-y text-[11px] text-neutral-500"
          style={{ writingMode: "vertical-rl", transform: "rotate(180deg)" }}
        >
          {vm.y.label}
        </div>
        <ComposedChart id={chartId} width={width} height={height} data={plotData} margin={{ top: fontSize > 11 ? 30 : 8, right: 16, bottom: fontSize > 11 ? 52 : 4, left: 4 }}>
          <CartesianGrid stroke="var(--chart-grid)" vertical={false} />
          <XAxis
            dataKey="t"
            type="number"
            scale="linear"
            domain={["dataMin", "dataMax"]}
            ticks={vm.x.ticks}
            tickFormatter={xFormatter}
            tick={{ fontSize, fill: "var(--chart-axis-text)" }}
            minTickGap={8}
            padding={fontSize > 11 ? {left:130,right:150} : undefined}
          />
          <YAxis
            type="number"
            domain={["auto", "auto"]}
            ticks={vm.y.ticks}
            tickFormatter={yFormatter}
            tick={{ fontSize, fill: "var(--chart-axis-text)" }}
            width={fontSize > 11 ? 140 : 48}
          />
          <Tooltip
            isAnimationActive={false}
            labelFormatter={(t) =>
              vm.x.scale === "time"
                ? formatUtcInstant(Number(t), vm.x.granularity === "minute" ? "second" : "day")
                : formatSpNumber(Number(t), null)
            }
            formatter={(value, name) =>
              value == null || typeof value !== "number"
                ? ["нет данных", String(name)]
                : [formatSpNumber(value, null), String(name)]
            }
          />
          {vm.series.map((s) => (
            <Line
              key={s.id}
              id={chartId ? `${chartId}-${s.id}` : undefined}
              dataKey={s.id}
              name={s.label}
              // renderMode=points: маркеры без соединяющей линии (stroke="none")
              stroke={s.style.renderMode === "points" ? "none" : s.style.color}
              strokeWidth={s.style.renderMode === "points" ? 0 : s.style.strokeWidth}
              strokeDasharray={s.style.renderMode === "points" ? undefined : s.style.strokeDasharray || undefined}
              dot={
                s.style.renderMode === "points"
                  ? { r: 3, fill: s.style.color, strokeWidth: 0 }
                  : false
              }
              connectNulls={connectNulls}
              isAnimationActive={false}
            />
          ))}
        </ComposedChart>
      </div>
      {showLegend ? (
        <ul data-testid="chart-legend" className="svis-chart-legend mt-1.5 list-none text-[11px] text-neutral-600">
          {vm.series.map((s) => (
            <li key={s.id} className="inline-flex items-center gap-1.5 mr-3">
              <span
                data-testid="legend-swatch"
                data-color={s.style.color}
                aria-hidden="true"
                className="inline-block h-2 w-4"
                style={{
                  background:
                    s.style.renderMode === "points"
                      ? s.style.color
                      : `repeating-linear-gradient(90deg, ${s.style.color} 0 6px, transparent 6px ${s.style.strokeDasharray ? `calc(6px + ${s.style.strokeDasharray.split(" ")[1]}px)` : "6px"})`,
                  borderRadius: s.style.marker === "circle" ? "9999px" : "1px",
                }}
              />
              <span>{s.label}</span>
            </li>
          ))}
        </ul>
      ) : null}
      {/* Текстовая альтернатива: значения рядов + честные недоборы (sr-only) */}
      <table data-testid="chart-alternative" className="sr-only">
        <caption>{`Данные серий: ${vm.series.map((s) => s.label).join(", ")}`}</caption>
        <thead>
          <tr>
            {alt.head.map((h, i) => (
              <th key={i} scope="col">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {alt.rows.map((row, r) => (
            <tr key={r}>
              {row.map((cell, c) => (
                <td key={c}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}
