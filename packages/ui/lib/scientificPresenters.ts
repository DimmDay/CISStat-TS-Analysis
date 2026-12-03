// packages/ui/lib/scientificPresenters.ts
//
// SVIS-04 — общие экранные primitives для научных представлений:
// чистый presenter-слой между контрактом pgv.scientific_presentation/1
// (SVIS-01) и экраном (план upgrade_science_visual.md §5.2/§6 SVIS-04).
//
// Канонический источник:
//  - один набор серий/цветов/штрихов/маркеров для compact/expanded/print —
//    hex-значения ТОЛЬКО из светлой карты chartVars (единый источник
//    экранного светлого рендера и печати; паритет с printTheme гвардится
//    тестом scientificPresenters.test.ts);
//  - единый формат дат/чисел БЕЗ зависимости от таймзоны машины: явный UTC
//    (без toLocaleDateString/getLocale*), числа — ru-формат, паритет
//    printLayout.formatNumberRu/describeSampling гвардится общим корпусом;
//  - XOR-честность единиц (значение/причина, закрытый набор причин SVIS-01);
//  - лестница counts input→valid→selected→displayed с раздельными
//    причинами исключений — без сокрытия наблюдений;
//  - view-модели таблиц (число отдельно от текста), теплокарт
//    (signed/unsigned, фиксированный domain, центр, отдельный NA) и карточек.
//
// Компоненты packages/ui/components/scientific/* потребляют ТОЛЬКО
// view-модели этого слоя — без view-specific if-ов. Модуль НЕ экспортируется
// barrel'ом packages/ui/index.ts и не импортируется действующими runtime-путями:
// подключение семейств — SVIS-05+ (не миграция 92 сайтов в этой задаче).
//
// Честные границы: функции чистые и детерминированные; значения серий/строк/
// матриц НЕ входят в presentation-контракт (это producer-данные, identity —
// SVIS-02/09) и передаются отдельными аргументами. Legacy-экраны
// (TimeSeriesLineChart и др.) сохраняют поведение SVIS-03 до миграции SVIS-05.

import { PLATFORM_NOTICE_VERSION } from "../print/scientificPresentation";
import { CHART_VARS_LIGHT } from "./chartVars";

export const SP_PRESENTERS_VERSION = "pgv.scientific_presenters/1";
export const SP_PRESENTERS_PGV_TASK = "SVIS-04";
export const SP_PRESENTERS_NOTICE_VERSION = PLATFORM_NOTICE_VERSION;

// ── Единицы: XOR значение/причина, закрытый набор причин SVIS-01 ───

export interface SpUnitsLike {
  value?: string | null;
  reason?: string | null;
}

/** Человекочитаемые подписи причин отсутствия единиц (SP_UNIT_REASON_TOKENS SVIS-01). */
export const UNIT_REASON_LABELS: Record<string, string> = {
  dimensionless: "безразмерная величина",
  unknown: "единицы неизвестны",
  not_applicable: "единицы неприменимы",
  legacy_unknown: "единицы неизвестны (legacy-данные)",
  producer_not_reported: "единицы не переданы producer'ом",
};

function unitsReasonLabel(reason: string | null | undefined): string | null {
  if (reason == null || reason === "") return null;
  return UNIT_REASON_LABELS[reason] ?? null;
}

/**
 * Текст единиц: значение — как есть; причина — честная подпись.
 * Нарушение XOR — честная ошибка (ловится валидатором контракта SP_V005,
 * presenter не маскирует); отсутствие декларации — null.
 */
export function formatUnitsText(units: SpUnitsLike | null | undefined): string | null {
  if (units == null) return null;
  const hasValue = typeof units.value === "string" && units.value !== "";
  const hasReason = typeof units.reason === "string" && units.reason !== "";
  if (hasValue && hasReason) return "некорректная декларация единиц (XOR)";
  if (hasValue) return units.value as string;
  if (hasReason) {
    const label = unitsReasonLabel(units.reason);
    return label ?? `неизвестная причина единиц (${units.reason})`;
  }
  return null;
}

/** Суффикс для заголовка оси: ", {value}" или " ({причина})"; без декларации — "". */
export function formatAxisUnitsSuffix(units: SpUnitsLike | null | undefined): string {
  const text = formatUnitsText(units);
  if (text === null) return "";
  if (typeof units?.value === "string" && units.value !== "") return `, ${text}`;
  return ` (${text})`;
}

// ── Числа: детерминированный ru-формат (паритет printLayout) ───────

/**
 * Число в ru-формате (пробел — тысячи, запятая — дробная часть).
 * precision=null/undefined — БЕЗ сфабрикованного округления: короткое
 * round-trip представление числа с ru-разделителями. null/undefined/
 * не-конечные — честное отсутствие («—», как printLayout.formatNumberRu).
 */
export function formatSpNumber(value: number | null | undefined, precision?: number | null): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "—";
  if (precision === null || precision === undefined) {
    const raw = String(value);
    const neg = raw.startsWith("-");
    const [intPart, fracPart] = (neg ? raw.slice(1) : raw).split(".");
    const grouped = intPart.replace(/\B(?=(\d{3})+(?!\d))/g, " ");
    const frac = fracPart ? `,${fracPart}` : "";
    return `${neg ? "-" : ""}${grouped}${frac}`;
  }
  const fixed = Math.abs(value).toFixed(precision);
  const [intPart, fracPart] = fixed.split(".");
  const grouped = intPart.replace(/\B(?=(\d{3})+(?!\d))/g, " ");
  const sign = value < 0 ? "-" : "";
  const trimmedFrac = fracPart ? fracPart.replace(/0+$/, "") : "";
  const frac = trimmedFrac.length > 0 ? `,${trimmedFrac}` : "";
  return `${sign}${grouped}${frac}`;
}

/**
 * Значение по value_kind контракта: number → ru-формат; boolean → да/нет;
 * string → как есть; null/undefined → честное «значение неизвестно».
 */
export function formatSpValue(value: unknown, kind: string | null | undefined, precision?: number | null): string {
  if (value === null || value === undefined) return "значение неизвестно";
  if (kind === "number") return formatSpNumber(value as number, precision);
  if (kind === "boolean") return value === true ? "да" : "нет";
  if (kind === "string") return String(value);
  // kind unknown/null — без домысливания типа
  if (typeof value === "number") return formatSpNumber(value, null);
  if (typeof value === "boolean") return value ? "да" : "нет";
  return String(value);
}

// ── Время: явный UTC без локали/таймзоны машины ────────────────────

export type SpTimeGranularity = "year" | "day" | "minute" | "second";

const pad2 = (n: number) => String(n).padStart(2, "0");

/** Instant → строка UTC по гранулярности; NaN — честный String(t). */
export function formatUtcInstant(t: number, granularity: SpTimeGranularity): string {
  const d = new Date(t);
  if (Number.isNaN(d.getTime())) return String(t);
  const year = String(d.getUTCFullYear());
  if (granularity === "year") return year;
  const base = `${year}-${pad2(d.getUTCMonth() + 1)}-${pad2(d.getUTCDate())}`;
  if (granularity === "day") return base;
  const hm = `${base} ${pad2(d.getUTCHours())}:${pad2(d.getUTCMinutes())}`;
  if (granularity === "minute") return hm;
  return `${hm}:${pad2(d.getUTCSeconds())}`;
}

/**
 * ISO без TZ-суффикса трактуется ЯВНО как UTC (Date.parse без Z парсит
 * как локальное время — недопустимый сдвиг; канон SVIS-03/04).
 */
const ISO_NO_TZ = /^(\d{4})-(\d{2})-(\d{2})(?:[Tt ](\d{2}):(\d{2})(?::(\d{2}))?)?$/;

export function formatIsoAsUtcMs(iso: string): number {
  const m = ISO_NO_TZ.exec(iso);
  if (!m) return Date.parse(iso);
  const [, y, mo, d, h = "00", mi = "00", s = "00"] = m;
  return Date.UTC(Number(y), Number(mo) - 1, Number(d), Number(h), Number(mi), Number(s));
}

// ── Тики: детерминированные лестницы (числовая и временная) ────────

/** Числовая лестница 1/2/5×10^n: не больше ~targetCount тиков на диапазон. */
export function computeNumericTicks(min: number, max: number, targetCount = 7): number[] {
  if (!Number.isFinite(min) || !Number.isFinite(max)) return [];
  if (max <= min) return [min];
  const span = max - min;
  const rawStep = span / Math.max(1, targetCount);
  const mag = Math.pow(10, Math.floor(Math.log10(rawStep)));
  let step = mag;
  for (const m of [1, 2, 5, 10]) {
    if (mag * m >= rawStep) {
      step = mag * m;
      break;
    }
  }
  const ticks: number[] = [];
  const start = Math.ceil(min / step) * step;
  // точный разворот по целым множителям — без накопления ошибки float
  const firstK = Math.round(start / step);
  const lastK = Math.floor(max / step);
  for (let k = firstK; k <= lastK; k += 1) ticks.push(k * step);
  return ticks;
}

const TICK_STEPS_MS: number[] = [
  60_000, 5 * 60_000, 15 * 60_000, 30 * 60_000,
  3_600_000, 3 * 3_600_000, 6 * 3_600_000, 12 * 3_600_000,
  86_400_000, 2 * 86_400_000, 7 * 86_400_000, 14 * 86_400_000,
  30 * 86_400_000, 60 * 86_400_000, 90 * 86_400_000, 180 * 86_400_000,
  365 * 86_400_000, 2 * 365 * 86_400_000, 5 * 365 * 86_400_000, 10 * 365 * 86_400_000,
];

/** Временная лестница (мс): канон шагов SVIS-03; вырожденный диапазон → [minT]. */
export function computeTimeTicksMs(minT: number, maxT: number, targetCount = 7): number[] {
  if (!Number.isFinite(minT) || !Number.isFinite(maxT)) return [];
  if (maxT <= minT) return [minT];
  let step = TICK_STEPS_MS[TICK_STEPS_MS.length - 1];
  for (const candidate of TICK_STEPS_MS) {
    if (Math.floor((maxT - minT) / candidate) + 1 <= targetCount) {
      step = candidate;
      break;
    }
  }
  const ticks: number[] = [];
  const start = Math.ceil(minT / step) * step;
  for (let t = start; t <= maxT; t += step) ticks.push(t);
  return ticks;
}

/** SVIS-11.1: UTC month/year boundaries; a month is not 30 fixed days.
 * Kept separate from fixed-ms for immutable historical print inputs. */
export function computeCalendarTimeTicksMs(minT: number, maxT: number, targetCount = 7): number[] {
  if (!Number.isFinite(minT) || !Number.isFinite(maxT) || Math.abs(minT)>8.64e15 || Math.abs(maxT)>8.64e15) return [];
  if (maxT <= minT) return [minT];
  const count = Number.isFinite(targetCount) ? Math.max(2,Math.min(100,Math.floor(targetCount))) : 7;
  if ((maxT-minT)/(count-1) <= 14*86400000) return computeTimeTicksMs(minT,maxT,count);
  const lo=new Date(minT),hi=new Date(maxT);
  const firstMonth=lo.getUTCFullYear()*12+lo.getUTCMonth();
  const lastMonth=hi.getUTCFullYear()*12+hi.getUTCMonth();
  const steps=[1,2,3,6,12,24,60,120];
  while(steps[steps.length-1]<(lastMonth-firstMonth)) steps.push(steps[steps.length-1]*2);
  for(const step of steps){
    const ticks:number[]=[];
    for(let month=Math.ceil(firstMonth/step)*step;month<=lastMonth;month+=step){
      const d=new Date(0);d.setUTCFullYear(Math.floor(month/12),((month%12)+12)%12,1);
      const t=d.getTime();if(t>=minT&&t<=maxT)ticks.push(t);
      if(ticks.length>count)break;
    }
    if(ticks.length&&ticks.length<=count)return ticks;
  }
  return [minT];
}

/** Гранулярность подписи тиков по выбранному шагу лестницы. */
export function timeTickGranularity(minT: number, maxT: number): SpTimeGranularity {
  if (!Number.isFinite(minT) || !Number.isFinite(maxT) || maxT <= minT) return "day";
  const chosen = TICK_STEPS_MS.find(
    (candidate) => Math.floor((maxT - minT) / candidate) + 1 <= 7,
  );
  return (chosen ?? Infinity) >= 86_400_000 ? "day" : "minute";
}

// ── Серии: один набор цветов/штрихов/маркеров compact/expanded/print ──

/** Светлая серия-палитра: hex ИЗ светлой карты chartVars (паритет printTheme — тест). */
export const SCIENTIFIC_SERIES_COLORS: readonly string[] = [
  chartColor("chart-brand"), // #2E3192 — институциональный акцент
  chartColor("chart-blue"), // #2563EB
  chartColor("chart-violet"), // #7C3AED
  chartColor("chart-cyan"), // #0891B2
  chartColor("chart-slate"), // #94A3B8
  chartColor("chart-neutral"), // #9CA3AF
];

/**
 * Единственный доступ к светлой карте: значение ОБЯЗАНО существовать —
 * отсутствие ключа ломает сборку (fail-fast, не молча чёрный рендер).
 */
function chartColor(name: string): string {
  const value = CHART_VARS_LIGHT[name];
  if (value === undefined) {
    throw new Error(`scientificPresenters: цвет ${name} отсутствует в светлой карте chartVars`);
  }
  return value;
}

export type SpMarkerShape = "circle" | "square" | "diamond";
export type SpSeriesRenderMode = "line" | "points";

export interface SpSeriesStyle {
  color: string;
  /** SVG stroke-dasharray; "" — сплошная. */
  strokeDasharray: string;
  marker: SpMarkerShape;
  strokeWidth: number;
  renderMode: SpSeriesRenderMode;
}

export interface SpSeriesLike {
  id: string;
  label?: string | null;
  role?: string | null;
  color?: string | null;
  dash?: string | null;
  marker?: string | null;
}

const MARKER_SHAPES: readonly SpMarkerShape[] = ["circle", "square", "diamond"];
const HEX_COLOR_RE = /^#[0-9A-Fa-f]{6}$/;
const DASHARRAY_RE = /^[\d.,\s]+$/;

function indexColor(index: number): string {
  return SCIENTIFIC_SERIES_COLORS[index % SCIENTIFIC_SERIES_COLORS.length];
}

function indexMarker(index: number): SpMarkerShape {
  return MARKER_SHAPES[index % MARKER_SHAPES.length];
}

/**
 * Единый стиль серии: ЯВНЫЕ hex-цвет/штрих/маркер уважаются; известные
 * токены ("solid"/"dashed"/"dotted") маппятся; вне канона (не-hex, непонятный
 * штрих) — честный откат к стилю роли/индекса, без падения.
 */
export function resolveSeriesStyle(role: string | null | undefined, index: number, explicit?: SpSeriesLike): SpSeriesStyle {
  const color =
    explicit?.color && HEX_COLOR_RE.test(explicit.color)
      ? explicit.color
      : indexColor(index);
  const marker =
    explicit?.marker && (MARKER_SHAPES as readonly string[]).includes(explicit.marker)
      ? (explicit.marker as SpMarkerShape)
      : indexMarker(index);

  const roleNorm = (role ?? "").toLowerCase();
  let dasharray = "";
  let strokeWidth = 1.75;
  let renderMode: SpSeriesRenderMode = "line";

  if (roleNorm === "forecast") dasharray = "6 4";
  if (roleNorm === "bounds") {
    dasharray = "2 3";
    strokeWidth = 1;
  }
  if (roleNorm === "anomaly") renderMode = "points";

  // ЯВНЫЙ штрих серии: hex-подобный dasharray или канонический токен
  if (typeof explicit?.dash === "string" && explicit.dash !== "") {
    if (explicit.dash === "solid") dasharray = "";
    else if (explicit.dash === "dashed") dasharray = "6 4";
    else if (explicit.dash === "dotted") dasharray = "2 3";
    else if (DASHARRAY_RE.test(explicit.dash)) dasharray = explicit.dash;
    // нераспознанный штрих — откат к стилю роли (не молча чёрный/кривой)
  }

  return { color, strokeDasharray: dasharray, marker, strokeWidth, renderMode };
}

export interface SpLegendEntry {
  id: string;
  label: string;
  style: SpSeriesStyle;
}

/**
 * Легенда ТОЛЬКО из подписанных серий (пустых «легенда:» нет — правило
 * SP_V011); все подписи пусты/серий нет — null (легенда не строится).
 */
export function buildLegendModel(series: readonly SpSeriesLike[]): SpLegendEntry[] | null {
  const entries: SpLegendEntry[] = [];
  series.forEach((s, index) => {
    if (typeof s.label === "string" && s.label !== "") {
      entries.push({ id: s.id, label: s.label, style: resolveSeriesStyle(s.role, index, s) });
    }
  });
  return entries.length > 0 ? entries : null;
}

// ── Лестница counts: coverage без сокрытия наблюдений ──────────────

export interface SpCountEntry {
  value?: number | null;
  reason?: string | null;
}

export interface SpExclusion {
  count: number;
  reason: string;
}

export interface SpSamplingLike {
  applicable?: boolean;
  mode?: string | null;
  point_cap?: number | null;
  reason?: string | null;
}

function ladderStep(entry: SpCountEntry | undefined, label: string, first: boolean): string {
  const prefix = first ? label : label.toLowerCase();
  if (entry === undefined) return `${prefix}: неизвестно (not_reported)`;
  const hasValue = typeof entry.value === "number" && Number.isFinite(entry.value);
  const hasReason = typeof entry.reason === "string" && entry.reason !== "";
  if (hasValue && hasReason) return `${prefix}: некорректно (XOR)`;
  if (hasValue) return `${prefix}: ${formatSpNumber(entry.value as number, null)}`;
  if (hasReason) return `${prefix}: неизвестно (${entry.reason})`;
  return `${prefix}: неизвестно (not_reported)`;
}

/**
 * Честная лестница coverage: input→valid→selected→displayed с причинами;
 * исключения — раздельно по причинам; сэмплинг — семантика printLayout.
 */
export function describeCountsLadder(
  counts: Record<string, SpCountEntry | undefined>,
  exclusions?: readonly SpExclusion[] | null,
  sampling?: SpSamplingLike | null,
): string[] {
  const lines: string[] = [
    [
      ladderStep(counts.input_rows, "Исходные строки", true),
      ladderStep(counts.valid_pairs, "Валидные пары", false),
      ladderStep(counts.selected_rows, "Выбрано", false),
      ladderStep(counts.displayed_points, "Показано", false),
    ].join(" → "),
  ];
  if (exclusions && exclusions.length > 0) {
    const parts = exclusions.map((e) => `${formatSpNumber(e.count, null)} ${e.reason}`);
    lines.push(`Исключено: ${parts.join("; ")}`);
  }
  if (sampling) {
    lines.push(describeSamplingText(sampling));
  }
  return lines;
}

/** Сэмплинг-текст, семантически паритетный printLayout.describeSampling (гвардится тестом). */
export function describeSamplingText(sampling: SpSamplingLike): string {
  if (!sampling.applicable) {
    return sampling.reason
      ? `сэмплинг не применим: ${sampling.reason}`
      : "сэмплинг не применим";
  }
  const mode = sampling.mode ?? "—";
  const cap = sampling.point_cap !== null && sampling.point_cap !== undefined
    ? `, потолок ${String(sampling.point_cap)} точек`
    : "";
  const reason = sampling.reason ? `, причина: ${sampling.reason}` : "";
  return `сэмплинг: ${mode}${cap}${reason}`;
}

// ── Chart view model ───────────────────────────────────────────────

export interface SpChartPoint {
  t: number;
  y: number | null;
}

export interface SpChartSeriesVM {
  id: string;
  label: string;
  style: SpSeriesStyle;
  units: SpUnitsLike | null;
  unitsText?: string | null;
  points: SpChartPoint[];
  /** Честные недоборы: нечисловые и отсутствующие значения не фабрикуются. */
  droppedNonFinite: number;
  droppedMissing: number;
}

export interface SpChartAxisVM {
  label: string;
  scale: "time" | "linear" | "category";
  ticks: number[];
  granularity?: SpTimeGranularity;
}

export interface SpChartVM {
  series: SpChartSeriesVM[];
  x: SpChartAxisVM;
  y: SpChartAxisVM;
  missingPolicy: "connect" | "break" | "unknown";
  /** Явная подпись текстовой альтернативы (sr-only таблица строится из данных серий). */
  alternative?: SpFigureAlternative | null;
}

type VmResult<T> = { ok: true; vm: T } | { ok: false; error: string };

/** Текстовая альтернатива научного представления (доступность, §6 SVIS-04). */
export interface SpFigureAlternative {
  caption?: string | null;
  head?: readonly (string | null | undefined)[];
  rows?: readonly (readonly (string | null | undefined)[])[];
}

interface SpAxisLike {
  id?: string;
  label?: string | null;
  orientation?: string | null;
  scale?: string | null;
  units?: SpUnitsLike | null;
}

function axisOf(axes: unknown, orientation: "x" | "y"): SpAxisLike | null {
  if (!Array.isArray(axes)) return null;
  const found = axes.find(
    (a) => a && typeof a === "object" && (a as SpAxisLike).orientation === orientation,
  );
  return (found as SpAxisLike) ?? null;
}

function axisLabel(axis: SpAxisLike | null, fallback: string): string {
  if (!axis) return fallback;
  const label = typeof axis.label === "string" && axis.label !== "" ? axis.label : fallback;
  return `${label}${formatAxisUnitsSuffix(axis.units)}`;
}

function axisScale(axis: SpAxisLike | null): "time" | "linear" | "category" {
  const scale = axis?.scale;
  return scale === "time" || scale === "linear" || scale === "category" ? scale : "linear";
}

function normalizeChartPoints(raw: unknown): { points: SpChartPoint[]; droppedNonFinite: number; droppedMissing: number } {
  const points: SpChartPoint[] = [];
  let droppedNonFinite = 0;
  let droppedMissing = 0;
  if (!Array.isArray(raw)) return { points, droppedNonFinite, droppedMissing };
  for (const item of raw) {
    if (!item || typeof item !== "object") {
      droppedMissing += 1;
      continue;
    }
    const rec = item as Record<string, unknown>;
    const t = typeof rec.t === "number"
      ? rec.t
      : typeof rec.x === "string"
        ? formatIsoAsUtcMs(rec.x)
        : typeof rec.x === "number"
          ? rec.x
          : Number.NaN;
    const y = rec.y;
    if (typeof t !== "number" || !Number.isFinite(t)) {
      droppedMissing += 1;
      continue;
    }
    if (y === null || y === undefined) {
      // Preserve the frozen gap in the common source/print geometry.
      points.push({ t, y: null });
      droppedMissing += 1;
      continue;
    }
    if (typeof y !== "number" || !Number.isFinite(y)) {
      droppedNonFinite += 1;
      continue;
    }
    points.push({ t, y });
  }
  return { points, droppedNonFinite, droppedMissing };
}

/**
 * Chart VM из секций контракта {series, axes} + данные серий producer'а
 * (значения НЕ входят в presentation-контракт). Тики — детерминированные
 * лестницы по фактическому диапазону данных.
 */
export function buildChartViewModel(
  presentation: Record<string, unknown>,
  seriesData: Record<string, unknown> | null,
): VmResult<SpChartVM> {
  const rawSeries = presentation.series;
  if (!Array.isArray(rawSeries) || rawSeries.length === 0) {
    return { ok: false, error: "серии контракта отсутствуют — chart VM не строится" };
  }
  const series: SpChartSeriesVM[] = [];
  rawSeries.forEach((item, index) => {
    const rec = (item ?? {}) as Record<string, unknown>;
    const id = typeof rec.id === "string" ? rec.id : `series-${index}`;
    const like: SpSeriesLike = {
      id,
      label: typeof rec.label === "string" ? rec.label : null,
      role: typeof rec.role === "string" ? rec.role : null,
      color: typeof rec.color === "string" ? rec.color : null,
      dash: typeof rec.dash === "string" ? rec.dash : null,
      marker: typeof rec.marker === "string" ? rec.marker : null,
    };
    const { points, droppedNonFinite, droppedMissing } = normalizeChartPoints(
      seriesData?.[id] ?? null,
    );
    series.push({
      id,
      label: typeof rec.label === "string" && rec.label !== "" ? rec.label : id,
      style: resolveSeriesStyle((rec.role as string) ?? null, index, like),
      units: (rec.units as SpUnitsLike) ?? null,
      unitsText: formatUnitsText((rec.units as SpUnitsLike) ?? null),
      points,
      droppedNonFinite,
      droppedMissing,
    });
  });

  const xAxis = axisOf(presentation.axes, "x");
  const yAxis = axisOf(presentation.axes, "y");
  const xScale = axisScale(xAxis);
  const allT = series.flatMap((s) => s.points.map((p) => p.t));
  const minT = allT.length ? Math.min(...allT) : 0;
  const maxT = allT.length ? Math.max(...allT) : 1;
  const timeLike = xScale === "time" || (xScale === "linear" && allT.length > 0 && looksLikeEpochMs(minT, maxT));
  const granularity = timeTickGranularity(minT, maxT);
  const x: SpChartAxisVM = {
    label: axisLabel(xAxis, timeLike ? "Время (UTC)" : "X"),
    scale: timeLike ? "time" : xScale,
    ticks: timeLike ? computeTimeTicksMs(minT, maxT, 7) : computeNumericTicks(minT, maxT, 7),
    granularity: timeLike ? granularity : undefined,
  };
  const allY = series.flatMap((s) => s.points.filter((p) => p.y !== null).map((p) => p.y as number));
  const minY = allY.length ? Math.min(...allY) : 0;
  const maxY = allY.length ? Math.max(...allY) : 1;
  const y: SpChartAxisVM = {
    label: axisLabel(yAxis, "Значение"),
    scale: axisScale(yAxis),
    ticks: computeNumericTicks(minY, maxY, 6),
  };
  const missingPolicyRaw = (xAxis as Record<string, unknown> | null)?.missing_policy;
  const missingPolicy: SpChartVM["missingPolicy"] =
    missingPolicyRaw === "connect" || missingPolicyRaw === "break" ? missingPolicyRaw : "unknown";

  return { ok: true, vm: { series, x, y, missingPolicy } };
}

function looksLikeEpochMs(min: number, max: number): boolean {
  // эвристика данных-без-шкалы: значения 2001-01-01..2286-год в мс UTC
  return min >= 978_307_200_000 && max <= 10_000_000_000_000;
}

// ── Table view model ───────────────────────────────────────────────

export interface SpTableColumnVM {
  id: string;
  label: string;
  unitsText: string | null;
  precision: number | null;
  naText: string | null;
  isRowIdentity: boolean;
  type: string;
}

export interface SpTableCellVM {
  /** Сырое значение producer'а (число отдельно от текста, §6 SVIS-04). */
  raw: string | number | boolean | null;
  text: string;
  isNa: boolean;
}

export interface SpTableVM {
  caption: string | null;
  columns: SpTableColumnVM[];
  rows: SpTableCellVM[][];
  rowIdentityIndex: number;
  denominatorNote: string | null;
  ignoredCellCount: number;
}

/**
 * Table VM: порядок/подписи/units/precision/NA из контракта; число
 * сохраняется отдельно от текста (raw/text); NA — честная причина.
 * Значения строк — producer-данные, ключи по column id.
 */
export function buildTableViewModel(
  table: Record<string, unknown>,
  rows: Record<string, unknown>[] | null,
): VmResult<SpTableVM> {
  const rawColumns = table.columns;
  if (!Array.isArray(rawColumns) || rawColumns.length === 0) {
    return { ok: false, error: "колонок нет — таблица не строится (SP_V020)" };
  }
  const columns: SpTableColumnVM[] = rawColumns.map((item, index) => {
    const rec = (item ?? {}) as Record<string, unknown>;
    const precision =
      typeof rec.precision === "number" && Number.isFinite(rec.precision) && rec.precision >= 0
        ? rec.precision
        : null;
    const naReason = typeof rec.na_reason === "string" && rec.na_reason !== "" ? rec.na_reason : null;
    return {
      id: typeof rec.id === "string" && rec.id !== "" ? rec.id : `column-${index}`,
      label:
        typeof rec.label === "string" && rec.label !== ""
          ? rec.label
          : typeof rec.id === "string"
            ? rec.id
            : `column-${index}`,
      unitsText: formatUnitsText((rec.units as SpUnitsLike) ?? null),
      precision,
      naText: naReason === null ? null : `нет данных (${naReason})`,
      isRowIdentity: rec.is_row_identity === true,
      type: typeof rec.type === "string" ? rec.type : "unknown",
    };
  });
  const rowIdentityIndex = Math.max(0, columns.findIndex((c) => c.isRowIdentity));

  let ignoredCellCount = 0;
  const knownKeys = new Set(columns.map((c) => c.id));
  const tableRows: SpTableCellVM[][] = [];
  for (const row of rows ?? []) {
    const rec = (row ?? {}) as Record<string, unknown>;
    for (const key of Object.keys(rec)) {
      if (!knownKeys.has(key)) ignoredCellCount += 1;
    }
    tableRows.push(
      columns.map((col) => {
        if (!(col.id in rec)) {
          return { raw: null, text: col.naText ?? "нет данных", isNa: true };
        }
        const value = rec[col.id];
        if (value === null || value === undefined) {
          return { raw: null, text: col.naText ?? "нет данных", isNa: true };
        }
        if (typeof value === "number" && !Number.isFinite(value)) {
          return { raw: null, text: col.naText ?? "нет данных (не число)", isNa: true };
        }
        const raw = value as string | number | boolean;
        const text =
          col.type === "number"
            ? formatSpNumber(value as number, col.precision)
            : col.type === "boolean"
              ? formatSpValue(value, "boolean")
              : String(value);
        return { raw, text, isNa: false };
      }),
    );
  }

  const denominators = table.denominators;
  let denominatorNote: string | null = null;
  if (Array.isArray(denominators) && denominators.length > 0) {
    const parts = (denominators as Record<string, unknown>[]).map((d) =>
      `${typeof d.definition === "string" ? d.definition : "доля"}: ${String(d.numerator_column_id ?? "?")}/${String(d.denominator_column_id ?? "?")}`,
    );
    denominatorNote = parts.join("; ");
  }

  return {
    ok: true,
    vm: {
      caption: typeof table.caption === "string" && table.caption !== "" ? table.caption : null,
      columns,
      rows: tableRows,
      rowIdentityIndex,
      denominatorNote,
      ignoredCellCount,
    },
  };
}

// ── Heatmap view model ─────────────────────────────────────────────

export type SpHeatmapPalette = "sequential" | "diverging" | "categorical";

export interface SpHeatmapCellVM {
  rowId: string;
  colId: string;
  /** [0..1] по фиксированному domain; null — NA/absent. */
  intensity: number | null;
  /** Итоговый hex заливки; null — absent (ячейка не рисуется). */
  color: string | null;
  isNa: boolean;
  isClamped: boolean;
  text: string;
}

export interface SpHeatmapVM {
  rows: string[];
  columns: string[];
  rowDimension: string;
  columnDimension: string;
  unitsText: string | null;
  palette: SpHeatmapPalette;
  cells: SpHeatmapCellVM[];
  legend:
    | { kind: "continuous"; min: string; mid: string | null; max: string }
    | { kind: "discrete"; entries: { color: string; label: string }[] };
  naColor: string;
  naLabel: string;
  clampedCount: number;
}

// Палитра теплокарты — ТОЛЬКО hex светлой карты (паритет печати — тест).
const HEAT_LOW = chartColor("chart-brand-soft"); // #E8EAF6
const HEAT_HIGH = chartColor("chart-brand"); // #2E3192
const DIVERGING_LOW = chartColor("chart-blue"); // #2563EB
const DIVERGING_CENTER = chartColor("chart-surface"); // #FFFFFF
const DIVERGING_HIGH = chartColor("status-error"); // #DC2626
const HEAT_NA = chartColor("chart-neutral"); // #9CA3AF
/** Отдельный NA-цвет — экспортируется для компонента/легенды. */
export const SCIENTIFIC_HEATMAP_NA_COLOR = HEAT_NA;

function clamp01(value: number): number {
  return Math.min(1, Math.max(0, value));
}

function lerpHex(a: string, b: string, ratio: number): string {
  const parse = (hex: string) => [
    parseInt(hex.slice(1, 3), 16),
    parseInt(hex.slice(3, 5), 16),
    parseInt(hex.slice(5, 7), 16),
  ];
  const [r1, g1, b1] = parse(a);
  const [r2, g2, b2] = parse(b);
  const mix = (x: number, y: number) => Math.round(x + (y - x) * ratio);
  const toHex = (n: number) => n.toString(16).padStart(2, "0").toUpperCase();
  return `#${toHex(mix(r1, r2))}${toHex(mix(g1, g2))}${toHex(mix(b1, b2))}`;
}

function sequentialColor(intensity: number): string {
  return lerpHex(HEAT_LOW, HEAT_HIGH, clamp01(intensity));
}

function divergingColor(intensity: number): string {
  const r = clamp01(intensity);
  return r <= 0.5
    ? lerpHex(DIVERGING_LOW, DIVERGING_CENTER, r / 0.5)
    : lerpHex(DIVERGING_CENTER, DIVERGING_HIGH, (r - 0.5) / 0.5);
}

interface SpHeatmapDescriptor {
  domain?: unknown;
  center?: unknown;
  palette?: unknown;
  null_policy?: unknown;
  units?: unknown;
  row_dimension?: unknown;
  column_dimension?: unknown;
}

interface SpHeatmapMatrix {
  row_ids?: unknown;
  column_ids?: unknown;
  values?: unknown;
}

/**
 * Heatmap VM: фиксированный domain контракта; интенсивность нормируется
 * domain'ом (вне диапазона — честный зажим со счётчиком); diverging без
 * центра — честный отказ БЕЗ фабрикации середины; null по null_policy —
 * отдельный цвет либо отсутствующая ячейка; отсутствие ≠ ноль.
 */
export function buildHeatmapViewModel(
  descriptor: Record<string, unknown>,
  matrix: Record<string, unknown> | null,
): VmResult<SpHeatmapVM> {
  const d = (descriptor ?? {}) as SpHeatmapDescriptor;
  const m: SpHeatmapMatrix = matrix ?? {};

  const domain = Array.isArray(d.domain) ? (d.domain as unknown[]) : null;
  if (!domain || domain.length !== 2) {
    return { ok: false, error: "domain теплокарты должен быть парой [min, max]" };
  }
  const dmin = domain[0];
  const dmax = domain[1];
  if (typeof dmin !== "number" || typeof dmax !== "number" || !Number.isFinite(dmin) || !Number.isFinite(dmax) || dmin >= dmax) {
    return { ok: false, error: "domain теплокарты невалиден (нечисловой или инвертированный)" };
  }

  const paletteRaw = typeof d.palette === "string" ? d.palette : "sequential";
  const palette: SpHeatmapPalette =
    paletteRaw === "diverging" || paletteRaw === "categorical" ? paletteRaw : "sequential";

  let center: number | null = null;
  if (typeof d.center === "number" && Number.isFinite(d.center)) center = d.center;
  if (palette === "diverging" && center === null) {
    return { ok: false, error: "центр теплокарты не задан — diverging без центра не фабрикуется (задайте center или причину)" };
  }

  const nullPolicy = d.null_policy === "absent" ? "absent" : "distinct";
  const rowIds = (Array.isArray(m.row_ids) ? m.row_ids : []).map(String);
  const colIds = (Array.isArray(m.column_ids) ? m.column_ids : []).map(String);
  const values = Array.isArray(m.values) ? (m.values as unknown[]) : null;

  const unitsText = formatUnitsText((d.units as SpUnitsLike) ?? null);
  const rowDimension =
    d.row_dimension && typeof d.row_dimension === "object"
      ? String((d.row_dimension as Record<string, unknown>).label ?? "Строки")
      : "Строки";
  const columnDimension =
    d.column_dimension && typeof d.column_dimension === "object"
      ? String((d.column_dimension as Record<string, unknown>).label ?? "Колонки")
      : "Колонки";

  const cells: SpHeatmapCellVM[] = [];
  let clampedCount = 0;

  for (let r = 0; r < rowIds.length; r += 1) {
    const rowValues = Array.isArray(values?.[r]) ? (values![r] as unknown[]) : [];
    for (let c = 0; c < colIds.length; c += 1) {
      const value = rowValues[c];
      if (value === null || value === undefined || (typeof value === "number" && !Number.isFinite(value))) {
        cells.push({
          rowId: rowIds[r],
          colId: colIds[c],
          intensity: null,
          color: nullPolicy === "distinct" ? HEAT_NA : null,
          isNa: true,
          isClamped: false,
          text: "нет данных",
        });
        continue;
      }
      if (palette === "categorical") {
        if (typeof value !== "number" || !Number.isInteger(value) || value < 0) {
          return { ok: false, error: "categorical-теплокарта ожидает целочисленный индекс категории" };
        }
        cells.push({
          rowId: rowIds[r],
          colId: colIds[c],
          intensity: null,
          color: indexColor(value),
          isNa: false,
          isClamped: false,
          text: String(value),
        });
        continue;
      }
      if (typeof value !== "number") {
        return { ok: false, error: "значение теплокарты не число — честный отказ без приведения" };
      }
      const isClamped = value < dmin || value > dmax;
      if (isClamped) clampedCount += 1;
      let intensity: number;
      if (palette === "diverging" && center !== null) {
        // двусторонняя нормировка от центра: ниже — к DIVERGING_LOW, выше — к HIGH
        const half = Math.max(dmax - center, center - dmin);
        intensity = half > 0 ? 0.5 + (value - center) / (2 * half) : 0.5;
      } else {
        intensity = (value - dmin) / (dmax - dmin);
      }
      const color = palette === "diverging" ? divergingColor(intensity) : sequentialColor(intensity);
      cells.push({
        rowId: rowIds[r],
        colId: colIds[c],
        intensity,
        color,
        isNa: false,
        isClamped,
        text: formatSpNumber(value, null),
      });
    }
  }

  const fmt = (v: number) => formatSpNumber(v, null);
  const legend: SpHeatmapVM["legend"] =
    palette === "categorical"
      ? {
          kind: "discrete",
          entries: SCIENTIFIC_SERIES_COLORS.slice(0, 5).map((color, i) => ({ color, label: `категория ${i}` })),
        }
      : palette === "diverging"
        ? { kind: "continuous", min: fmt(dmin), mid: fmt(center as number), max: fmt(dmax) }
        : { kind: "continuous", min: fmt(dmin), mid: null, max: fmt(dmax) };

  return {
    ok: true,
    vm: {
      rows: rowIds,
      columns: colIds,
      rowDimension,
      columnDimension,
      unitsText,
      palette,
      cells,
      legend,
      naColor: HEAT_NA,
      naLabel: "нет данных",
      clampedCount,
    },
  };
}

// ── Cards view model ───────────────────────────────────────────────

export interface SpCardVM {
  id: string;
  label: string;
  valueText: string;
  unitsText: string | null;
}

/** Cards VM: значения по source_field producer'а; отсутствие — честное. */
export function buildCardsViewModel(
  cards: readonly Record<string, unknown>[],
  values: Record<string, unknown> | null,
): VmResult<SpCardVM[]> {
  if (!Array.isArray(cards) || cards.length === 0) {
    return { ok: false, error: "карточек нет — cards VM не строится" };
  }
  const vm: SpCardVM[] = cards.map((item, index) => {
    const rec = (item ?? {}) as Record<string, unknown>;
    const sourceField = typeof rec.source_field === "string" ? rec.source_field : null;
    const rawValue = sourceField && values ? values[sourceField] : undefined;
    const kind = typeof rec.value_kind === "string" ? rec.value_kind : "unknown";
    const precision = typeof rec.precision === "number" ? rec.precision : null;
    return {
      id: typeof rec.id === "string" && rec.id !== "" ? rec.id : `card-${index}`,
      label:
        typeof rec.label === "string" && rec.label !== "" ? rec.label : typeof rec.id === "string" ? rec.id : `card-${index}`,
      valueText: formatSpValue(rawValue, kind, precision),
      unitsText: formatUnitsText((rec.units as SpUnitsLike) ?? null),
    };
  });
  return { ok: true, vm };
}
