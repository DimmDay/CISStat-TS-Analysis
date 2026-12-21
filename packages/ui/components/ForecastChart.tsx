"use client";

// packages/ui/components/ForecastChart.tsx
//
// График прогноза (spec_forecasting2.md §5.3): факт (историческая часть) +
// линия прогноза (продолжение той же оси) + закрашенная область интервала +
// маркеры точек прогноза; аномальные точки (§5.8) -- красные.
// Стек -- recharts ComposedChart, тот же, что BacktestOofChart/TimeSeriesLineChart.
//
// SVIS-08 (upgrade_science_visual.md §6): подпись несёт модель, срез
// (cutoff -- последняя фактическая метка истории) и горизонт; лента
// интервала -- реальная (между фактическими lower/upper), её подпись
// честная: уровень из ФАКТИЧЕСКОГО alpha_effective и метод выпуска;
// отсутствие границ -- «лента не строится», частичные -- «лента не
// фабрикуется»; нули/фиктивные границы не рисуются.

import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ForecastPoint, ForecastRun } from "../lib/forecasting";
import {
  intervalBoundsSummary,
  intervalRibbonNote,
} from "../lib/scientificModelingSource";

const TICK = { fontSize: 10, fill: "var(--chart-axis-text)" };

interface Row {
  x: string;
  actual: number | null;
  forecast: number | null;
  ci_lower: number | null;
  ci_upper: number | null;
  anomalous_value: number | null;
}

export function buildRows(run: ForecastRun): Row[] {
  const labels = run.history?.labels ?? [];
  const values = run.history?.values ?? [];
  const rows: Row[] = labels.map((label, index) => ({
    x: label,
    actual: values[index] ?? null,
    forecast: null,
    ci_lower: null,
    ci_upper: null,
    anomalous_value: null,
  }));
  const points = run.points ?? [];
  if (points.length === 0) return rows;
  // Мост: последняя фактическая точка соединяется с первой прогнозной
  // (прогноз -- продолжение той же линии, §5.3).
  const lastIndex = rows.length - 1;
  if (lastIndex >= 0) {
    rows[lastIndex].forecast = values[lastIndex] ?? null;
  }
  points.forEach((point: ForecastPoint) => {
    rows.push({
      x: point.date,
      actual: null,
      forecast: point.value,
      // ЧЕСТНЫЕ границы: отсутствие -- null (лента не фабрикуется),
      // нули не подставляются (SVIS-08 DoD).
      ci_lower: point.ci_lower ?? null,
      ci_upper: point.ci_upper ?? null,
      anomalous_value: point.is_anomalous ? point.value : null,
    });
  });
  return rows;
}

export function ForecastChart({ run, printLayout }: { run: ForecastRun; printLayout?: {width:number;height:number;fontSize:number} }) {
  const rows = buildRows(run);
  const points = run.points ?? [];
  if (points.length === 0) {
    return (
      <div className="flex h-[180px] items-center justify-center rounded border border-neutral-200 bg-neutral-50 text-xs text-neutral-500">
        Прогнозные точки отсутствуют
      </div>
    );
  }
  const forecastStart = rows.length - points.length;
  // SVIS-08: сводка границ из ФАКТИЧЕСКИХ точек; подпись ленты честная
  // (полная/отсутствующая/частичная).
  const bounds = intervalBoundsSummary(
    points as unknown as Array<Record<string, unknown>>,
  );
  const ribbonNote = intervalRibbonNote(
    run.ci_method, run.alpha_effective, bounds,
  );
  const ribbonRendered = bounds.n_with_bounds > 0;
  // SVIS-08: срез -- последняя ФАКТИЧЕСКАЯ метка истории; аддитивное
  // поле cutoff_label выпуска, при его отсутствии (legacy) -- тот же
  // факт из history.labels (не фабрикация).
  const cutoffLabel =
    run.cutoff_label ?? (run.history?.labels?.length
      ? run.history.labels[run.history.labels.length - 1]
      : null);

  const chart = (
          <ComposedChart id={printLayout ? "forecast-print" : undefined} width={printLayout?.width} height={printLayout?.height} data={rows} margin={{ top: printLayout ? printLayout.fontSize * 2 : 8, right: printLayout ? printLayout.fontSize : 12, bottom: 2, left: printLayout ? 0 : -12 }}>
            <CartesianGrid stroke="var(--chart-grid)" vertical={false} />
            <XAxis dataKey="x" tick={printLayout ? { ...TICK, fontSize: printLayout.fontSize } : TICK} minTickGap={printLayout ? printLayout.fontSize * 3 : 36} height={printLayout ? printLayout.fontSize * 2 : undefined} />
            <YAxis tick={printLayout ? { ...TICK, fontSize: printLayout.fontSize } : TICK} width={printLayout ? printLayout.fontSize * 3.5 : 58} domain={["auto", "auto"]} />
            <Tooltip
              labelFormatter={(label) => String(label)}
              formatter={(value: number, name: string) => {
                const labels: Record<string, string> = {
                  actual: "Факт",
                  forecast: "Прогноз",
                  ci_lower: "Нижняя граница",
                  ci_upper: "Верхняя граница",
                  anomalous_value: "Аномалия",
                };
                return [Number(value).toFixed(4), labels[name] ?? name];
              }}
            />
            {forecastStart > 0 && (
              <ReferenceLine
                x={rows[forecastStart]?.x}
                stroke="var(--chart-reference)"
                strokeDasharray="4 3"
                label={{ value: "прогноз →", position: "insideTopRight", fontSize: printLayout?.fontSize ?? 10, fill: "var(--chart-axis-text)" }}
              />
            )}
            {ribbonRendered && (
              <>
                <Area
                  type="monotone"
                  dataKey="ci_upper"
                  stroke="none"
                  fill="var(--chart-brand)"
                  fillOpacity={0.10}
                  isAnimationActive={false}
                />
                <Area
                  type="monotone"
                  dataKey="ci_lower"
                  stroke="none"
                  fill="var(--chart-surface)"
                  fillOpacity={0.9}
                  isAnimationActive={false}
                />
              </>
            )}
            <Line
              type="monotone"
              dataKey="actual"
              name="actual"
              stroke="var(--chart-axis)"
              dot={false}
              isAnimationActive={false}
            />
            <Line
              type="monotone"
              dataKey="forecast"
              name="forecast"
              stroke="var(--chart-brand)"
              strokeWidth={2}
              strokeDasharray="5 3"
              dot={{ r: 2.5, fill: "var(--chart-brand)" }}
              isAnimationActive={false}
            />
            <Scatter
              dataKey="anomalous_value"
              name="anomalous_value"
              shape="circle"
              fill="var(--status-error)"
              isAnimationActive={false}
            />
          </ComposedChart>
  );

  return (
    <div style={printLayout ? {fontSize:printLayout.fontSize,lineHeight:1.25} : undefined}>
      <div
        role="img"
        aria-label={`Прогноз ${run.model_name}: факт, прогноз и интервал на ${run.horizon} шагов`}
        style={printLayout ? {width:printLayout.width,height:printLayout.height} : undefined}
        className="h-[468px] rounded border border-neutral-200 bg-white px-1 pb-1 pt-2"
        data-testid="forecast-chart"
      >
        {printLayout ? chart : <ResponsiveContainer width="100%" height="100%">{chart}</ResponsiveContainer>}
      </div>
      {/* SVIS-08: источник вида -- модель/срез/горизонт без наведения
          (§5.4); срез -- последняя фактическая метка истории. */}
      <p className="mt-1.5 text-[11px] text-neutral-500" data-testid="forecast-source-note">
        Модель: {run.model_name} ·{" "}
        {cutoffLabel
          ? `Срез (cutoff): ${cutoffLabel} · дальше — прогноз`
          : "Срез (cutoff): не определён (история отсутствует)"}{" "}
        · Горизонт: {run.horizon} шагов
      </p>
      <p className="mt-0.5 text-[11px] text-neutral-500" data-testid="forecast-ribbon-note">
        Чёрный — факт · синий пунктир — прогноз · {ribbonNote ?? "Лента — интервал не заявлена"}
        {" (метод выпуска: "}
        {run.ci_method}
        {")"} · красные точки — аномалии прогноза
      </p>
    </div>
  );
}
