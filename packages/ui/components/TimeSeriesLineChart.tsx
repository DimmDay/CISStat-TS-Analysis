"use client";

// packages/ui/components/TimeSeriesLineChart.tsx
//
// Линейный график остановки «График» вкладки «Загрузка» -- между
// «Превью датасета» и «Распределение» (согласовано с тимлидом
// 2026-08-14: "знакомимся с датасетом, есть визуализация распределения,
// но нет визуала самого графика").
//
// Данные -- GET /v1/session/dataset/timeseries (apps/api/chart_data.py::
// build_timeseries_points).
//
// SVIS-03 (upgrade_science_visual.md §6): правильная временная геометрия,
// пропуски и панель.
//  - ЧИСЛОВАЯ временная ось: XAxis type="number" по t (epoch-ms UTC) --
//    реальные интервалы времени сохраняются (прежняя категориальная ось
//    Recharts рисовала неравные интервалы равными); тики и подписи --
//    детерминированный UTC (без toLocaleDateString и зависимости от
//    таймзоны машины), date-only/годовые метки не сдвигаются.
//  - Разрывы (gaps) не превращаются в непрерывный сигнал: между границами
//    разрыва вставляется служебная null-точка (connectNulls=false) --
//    линия честно обрывается; points остаются только подлинными
//    наблюдениями, маркеры живут только в отрисовке.
//  - Дубли дат (панельные данные): render_mode="scatter" -- точки БЕЗ
//    соединяющей линии: никакой неявной средней и соединения разных
//    сущностей; агрегация -- отдельное подтверждённое решение.
//  - Честные counts: показанные/валидные/исходные, причины исключений,
//    счётчики сэмплинга, правило разрывов.
//
// Палитра -- та же brand/brand-light, что и в DistributionCharts.tsx.

import { Line, LineChart, CartesianGrid, Label, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { buildPeriodLabel } from "../lib/scientificUploadSource";
import { computeCalendarTimeTicksMs, formatAxisUnitsSuffix, type SpUnitsLike } from "../lib/scientificPresenters";

const BRAND = "var(--chart-brand)";
const AXIS_TICK_STYLE = { fontSize: 11, fill: "var(--chart-axis-text)" };
const AXIS_LABEL_STYLE = { fontSize: 11, fill: "var(--chart-axis-text)" };

export interface TimeSeriesPoint {
  x: string; // ISO-дата (UTC)
  t: number; // epoch-миллисекунды UTC (числовая ось, SVIS-03)
  y: number;
}

export interface TimeSeriesGap {
  prev_x: string;
  prev_t: number;
  next_x: string;
  next_t: number;
  interval_days: number;
  ratio: number;
}

export interface TimeSeriesChartData {
  observed_start?: number | null;
  observed_end?: number | null;
  selected_count?: number | null;
  column: string;
  display_name?: string | null;
  time_axis_policy?: 'utc-calendar/1';
  date_column: string;
  points: TimeSeriesPoint[];
  sampled: boolean;
  sampling_method: string | null;
  original_count: number;
  was_resorted: boolean;
  // ── SVIS-03 (аддитивно; старые сессии/фикстуры без полей -- честный фолбэк) ──
  input_count?: number;
  valid_count?: number;
  excluded_bad_date?: number;
  excluded_missing_value?: number;
  excluded_non_finite_value?: number;
  time_kind?: string;
  duplicate_date_count?: number;
  duplicate_row_count?: number;
  render_mode?: string;
  gaps?: TimeSeriesGap[];
  gap_rule?: string | null;
  median_interval_days?: number | null;
  displayed_count?: number;
  lttb_kept_count?: number | null;
  forced_extra_count?: number;
  // ── SVIS-05 (аддитивно; старые ответы без поля -- честный фолбэк) ──
  // Единицы признака из доверенного слоя SVIS-02 (XOR {value}|{reason});
  // экран подписывает оси и subtitle только этим фактом, не изобретает.
  units?: SpUnitsLike | null;
}

// ── Детерминированное UTC-форматирование (SVIS-03) ──────────────────
// Не toLocaleDateString: он зависит от таймзоны машины -- date-only
// метка могла бы сдвинуться на соседний день. Явный UTC.

const pad2 = (n: number) => String(n).padStart(2, "0");

export function formatUtcAxisLabel(t: number, granularity: "day" | "minute"): string {
  const d = new Date(t);
  if (Number.isNaN(d.getTime())) return String(t);
  const base = `${d.getUTCFullYear()}-${pad2(d.getUTCMonth() + 1)}-${pad2(d.getUTCDate())}`;
  return granularity === "day" ? base : `${base} ${pad2(d.getUTCHours())}:${pad2(d.getUTCMinutes())}`;
}

// Лестница шагов тиков (мс): детерминированный выбор минимального шага,
// дающего не больше ~targetCount тиков на диапазон.
const TICK_STEPS_MS: number[] = [
  60_000, 5 * 60_000, 15 * 60_000, 30 * 60_000,
  3_600_000, 3 * 3_600_000, 6 * 3_600_000, 12 * 3_600_000,
  86_400_000, 2 * 86_400_000, 7 * 86_400_000, 14 * 86_400_000,
  30 * 86_400_000, 60 * 86_400_000, 90 * 86_400_000, 180 * 86_400_000,
  365 * 86_400_000, 2 * 365 * 86_400_000, 5 * 365 * 86_400_000, 10 * 365 * 86_400_000,
];

export function computeUtcTicks(minT: number, maxT: number, targetCount = 7): number[] {
  return computeCalendarTimeTicksMs(minT,maxT,targetCount);
}

function computeLegacyUtcTicks(minT: number, maxT: number, targetCount = 7): number[] {
  if (!Number.isFinite(minT) || !Number.isFinite(maxT)) return [];
  if (maxT <= minT) return [minT]; // одна дата/вырожденный диапазон
  let step = TICK_STEPS_MS[TICK_STEPS_MS.length - 1];
  for (const candidate of TICK_STEPS_MS) {
    const count = Math.floor((maxT - minT) / candidate) + 1;
    if (count <= targetCount) {
      step = candidate;
      break;
    }
  }
  const ticks: number[] = [];
  const start = Math.ceil(minT / step) * step;
  for (let t = start; t <= maxT; t += step) {
    ticks.push(t);
  }
  return ticks;
}

export function tickGranularity(minT: number, maxT: number): "day" | "minute" {
  const chosen = TICK_STEPS_MS.find(
    (candidate) => Math.floor((maxT - minT) / candidate) + 1 <= 7,
  );
  return (chosen ?? Infinity) >= 86_400_000 ? "day" : "minute";
}

// ── Отрисовочные данные: точки + служебные null-маркеры разрывов ─────
// points остаются подлинными наблюдениями; null-маркеры живут только
// в отрисовке (frozen-слой получает чистые данные, SVIS-03).

export interface PlotPoint {
  t: number;
  y: number | null;
  isGapMarker?: boolean;
}

export function buildPlotData(points: TimeSeriesPoint[], gaps: TimeSeriesGap[] = []): PlotPoint[] {
  const sorted = [...points].sort((a, b) => a.t - b.t);
  if (!gaps.length) return sorted.map((p) => ({ t: p.t, y: p.y }));
  const markerByT = new Map<number, TimeSeriesGap>();
  for (const gap of gaps) markerByT.set(gap.next_t, gap);
  const out: PlotPoint[] = [];
  for (const p of sorted) {
    const gap = markerByT.get(p.t);
    if (gap) out.push({ t: gap.next_t, y: null, isGapMarker: true });
    out.push({ t: p.t, y: p.y });
  }
  return out;
}

// Честный фолбэк для старых данных без t: ISO без суффикса трактуется
// как UTC ЯВНО (Date.parse без Z парсит как локальное время -- недопустимый
// TZ-сдвиг; SVIS-03 запрещает сдвиг смысла).
const ISO_NO_TZ = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2})(?::(\d{2}))?)?$/;

export function parseIsoAsUtcMs(x: string): number {
  const m = ISO_NO_TZ.exec(x);
  if (!m) return Date.parse(x);
  const [, y, mo, d, h = "00", mi = "00", s = "00"] = m;
  return Date.UTC(Number(y), Number(mo) - 1, Number(d), Number(h), Number(mi), Number(s));
}

const TIME_KIND_LABELS: Record<string, string> = {
  year_only: "годовые метки",
  date_only: "даты (UTC)",
  datetime: "дата и время (UTC)",
  tz_aware: "дата и время с таймзоной (ось UTC)",
};

function formatFullUtc(t: number, timeKind: string | undefined): string {
  const d = new Date(t);
  if (Number.isNaN(d.getTime())) return String(t);
  const base = `${d.getUTCFullYear()}-${pad2(d.getUTCMonth() + 1)}-${pad2(d.getUTCDate())}`;
  if (timeKind === "date_only" || timeKind === "year_only") return base;
  const time = `${pad2(d.getUTCHours())}:${pad2(d.getUTCMinutes())}:${pad2(d.getUTCSeconds())}`;
  return `${base} ${time} (UTC)`;
}

// ── Честный текст counts (порядок наблюдений не скрывается) ─────────

export function describeCounts(data: TimeSeriesChartData): string[] {
  const notes: string[] = [];
  const valid = data.valid_count ?? data.original_count;
  const input = data.input_count ?? valid;
  const shown = data.points.length;
  const sampledNote = data.sampled
    ? `Показано ${shown.toLocaleString("ru-RU")} из ${valid.toLocaleString("ru-RU")} точек (сэмплировано, экстремумы сохранены)`
    : `Показано ${shown.toLocaleString("ru-RU")} из ${valid.toLocaleString("ru-RU")} точек`;
  const exclusions: string[] = [];
  if (data.excluded_bad_date) exclusions.push(`${data.excluded_bad_date} без даты`);
  if (data.excluded_missing_value) exclusions.push(`${data.excluded_missing_value} без значения`);
  if (data.excluded_non_finite_value) {
    exclusions.push(`${data.excluded_non_finite_value} нечисловых (∞)`);
  }
  const countPart = input !== valid ? ` из ${input.toLocaleString("ru-RU")} исходных строк` : "";
  notes.push(`${sampledNote}${countPart}${exclusions.length ? ` · исключено: ${exclusions.join(", ")}` : ""}`);
  // SVIS-05: период наблюдений -- фактический диапазон ряда, детерминированный
  // UTC (без зависимости от таймзоны машины; year_only -- гранулярность года)
  const period = buildPeriodLabel(data.points, data.time_kind);
  if (period) notes.push(period);
  if (data.was_resorted) {
    notes.push("Исходный порядок строк был не хронологическим, отсортировано по дате");
  }
  if (data.render_mode === "scatter" && (data.duplicate_date_count ?? 0) > 0) {
    notes.push(
      `Найдено ${data.duplicate_date_count} дат с несколькими наблюдениями ` +
      `(${data.duplicate_row_count} строк): точки показаны без соединения -- ` +
      "агрегация и выбор сущности не выполнялись",
    );
  }
  if (data.gaps?.length) {
    const median = data.median_interval_days != null
      ? `медианный интервал ${data.median_interval_days.toLocaleString("ru-RU")} дн.`
      : "";
    notes.push(
      `Разрывов: ${data.gaps.length} (правило: ${data.gap_rule ?? "интервал > 1.5 × медианный интервал"}${median ? `; ${median}` : ""})`,
    );
  }
  const kindLabel = data.time_kind ? TIME_KIND_LABELS[data.time_kind] : undefined;
  if (kindLabel) notes.push(`Ось времени: ${kindLabel}`);
  return notes;
}

// ── Тело графика с ЯВНЫМИ размерами (продукт через ResponsiveContainer,
//    тесты/будущие presenters -- напрямую, SVIS-03) ────────────────────

export function TimeSeriesLineChartBody({
  data,
  width,
  height,
  fontSize = 11,
  chartId,
  axisLabelsOutside = false,
  legacyTimeAxis = false,
}: {
  data: TimeSeriesChartData;
  width: number;
  height: number;
  fontSize?: number;
  chartId?: string;
  axisLabelsOutside?: boolean;
  legacyTimeAxis?: boolean;
}) {
  const ts = data.points.map((p) => ({
    t: typeof p.t === "number" ? p.t : parseIsoAsUtcMs(p.x),
    y: p.y,
  }));
  const plotData = buildPlotData(ts as TimeSeriesPoint[], data.gaps ?? []);
  const scatter = data.render_mode === "scatter";
  const minT = plotData.length ? plotData[0].t : 0;
  const maxT = plotData.length ? plotData[plotData.length - 1].t : 1;
  const ticks = legacyTimeAxis ? computeLegacyUtcTicks(minT,maxT) : computeUtcTicks(minT, maxT);
  const gran = tickGranularity(minT, maxT);

  const xTitle = data.time_kind === "year_only" ? "Год" : "Время (UTC)";
  const yTitle = `${data.display_name||'Значение'}${formatAxisUnitsSuffix(data.units)}`;
  return (<>
    {axisLabelsOutside && <p style={{fontSize,margin:0}}>{yTitle}</p>}
    <LineChart id={chartId} data={plotData} width={width} height={height} margin={{ top: fontSize > 11 ? 30 : 4, right: 16, bottom: fontSize > 11 ? 52 : 4, left: fontSize > 11 ? 44 : 0 }}>
      <CartesianGrid stroke="var(--chart-grid)" vertical={false} />
      <XAxis
        dataKey="t"
        type="number"
        scale="linear"
        domain={["dataMin", "dataMax"]}
        ticks={ticks}
        tickFormatter={(t: number) => formatUtcAxisLabel(t, gran)}
        tick={{...AXIS_TICK_STYLE, fontSize}}
        minTickGap={24}
        padding={fontSize > 11 ? {left:130,right:150} : undefined}
      >
        {/* SVIS-05: постоянная подпись оси времени (§5.1); годовые данные --
            честная «Год», остальные -- UTC-ось (без сдвига смысла) */}
        {!axisLabelsOutside && <Label
          value={xTitle}
          position="insideBottom"
          offset={-2}
          style={{...AXIS_LABEL_STYLE, fontSize}}
        />}
      </XAxis>
      <YAxis tick={{...AXIS_TICK_STYLE, fontSize}} width={fontSize > 11 ? 140 : 48}>
        {/* SVIS-05: постоянная подпись значения с единицами из доверенного
            слоя (XOR); отсутствие декларации -- честная причина, не тишина */}
        {!axisLabelsOutside && <Label
          value={yTitle}
          angle={-90}
          position="insideLeft"
          style={{...AXIS_LABEL_STYLE, fontSize}}
        />}
      </YAxis>
      <Tooltip
        labelFormatter={(t: number) => formatFullUtc(t, data.time_kind)}
        formatter={(value: number | string | (number | string)[]) =>
          value == null || typeof value !== "number"
            ? ["нет данных (разрыв)", ""]
            : [value.toFixed(4), data.display_name||data.column]
        }
      />
      <Line
        id={chartId ? `${chartId}-series` : undefined}
        type="monotone"
        dataKey="y"
        stroke={scatter ? "none" : BRAND}
        strokeWidth={1.75}
        // SVIS-03: при дублях дат (панельные данные) -- точки без соединения;
        // при разрывах линия честно обрывается на null-маркере
        dot={scatter ? { r: 2.5, fill: BRAND, strokeWidth: 0 } : false}
        connectNulls={false}
        isAnimationActive={false}
      />
    </LineChart>
    {axisLabelsOutside && <p style={{fontSize,margin:0}}>{xTitle}</p>}
  </>);
}

function EmptyFrame({ label }: { label: string }) {
  return (
    <div className="h-[380px] rounded-lg bg-brand-light flex items-center justify-center text-sm text-neutral-500 px-8 text-center">
      {label}
    </div>
  );
}

export function TimeSeriesLineChart({ data, loading }: { data: TimeSeriesChartData | null; loading: boolean }) {
  if (loading) return <EmptyFrame label="Загрузка графика…" />;
  if (!data || data.points.length === 0) return <EmptyFrame label="Нет данных для построения графика" />;

  return (
    <div>
      <div className="h-[380px] border border-neutral-200 rounded-lg bg-white px-2 pt-4 pb-2">
        <ResponsiveContainer width="100%" height="100%">
          {/* размеры width/height инжектируются ResponsiveContainer'ом */}
          <TimeSeriesLineChartBody data={data} width={0} height={0} />
        </ResponsiveContainer>
      </div>
      <p data-testid="timeseries-source-legend" className="text-xs mt-1.5">
        <span aria-hidden="true" style={{display:'inline-block',width:24,borderTop:`2px solid ${BRAND}`,marginRight:6}} />
        {data.display_name||data.column}
      </p>
      <div className="text-[11px] text-neutral-500 mt-1.5">
        {describeCounts(data).map((line, index) => (
          <p key={index}>{line}</p>
        ))}
      </div>
    </div>
  );
}
