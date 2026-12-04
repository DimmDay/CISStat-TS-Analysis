"use client";

// packages/ui/components/DistributionCharts.tsx
//
// Реальные графики остановки «Распределение» вкладки «Загрузка» --
// пункт 3 контракта (см. шапку TsAnalysisUpload.tsx), первая точка
// подключения Recharts на платформе (по решению тимлида 2026-08-14,
// начинаем с «Загрузки», масштабируем на остальные модули после
// одобрения визуального представления стейкхолдерами).
//
// Данные -- GET /v1/session/dataset/distribution (apps/api/chart_data.py):
//   - scatter: LTTB-сэмплированные точки выше ~3000 (min/max/выбросы
//     гарантированно сохранены сервером -- см. докстринг chart_data.py),
//     полный набор ниже порога.
//   - histogram/kde: ВСЕГДА по полному столбцу, не зависят от сэмплинга
//     scatter (иначе форма распределения была бы искажена).
//
// SVIS-05 (upgrade_science_visual.md §6 SVIS-05, эталонный источник
// «Загрузка»):
//   - Scatter: ось X -- «Позиция в очищенном ряде» (позиция в очищенном
//     от NaN ряде, x = np.arange producer'а), а НЕ вторая ось «Значение»;
//   - Гистограмма: ось Y -- «Число наблюдений» (count явный), интервалы
//     бинов честны в тултипе; тики не сваливают малые числа в одинаковые
//     подписи (формат -- formatAxisNumber presenter-слоя SVIS-05);
//   - KDE: ось Y -- «Плотность» с ОБРАТНОЙ единицей при известной
//     единице X (1/ед.); метод/bandwidth -- ИЗ фактического расчёта
//     (kde_method/kde_bandwidth/kde_bandwidth_rule ответа), честная
//     неприменимость -- различённая причина producer'а, без наведения;
//   - единицы осей -- ИЗ доверенного слоя SVIS-02 (XOR value/reason);
//     отсутствие декларации -- честная метка, не выдуманное значение.
//
// Палитра НЕ придумана заново -- взята из packages/ui/tailwind-preset.ts
// (brand #2E3192 / brand-light #E8EAF6, официальные цвета Статкомитета
// СНГ) -- институциональный аналитический продукт, один спокойный акцент,
// без новой цветовой темы поверх уже утверждённой.

import React from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Label,
  ReferenceDot,
  ResponsiveContainer,
  Scatter,
  ScatterChart as RechartsScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatAxisNumber, buildKdeMetaLine } from "../lib/scientificUploadSource";
import { formatAxisUnitsSuffix, type SpUnitsLike } from "../lib/scientificPresenters";

// ── Типы (зеркало DistributionChartResponse из apps/api/schemas.py) ──

export interface ScatterPoint {
  x: number;
  y: number;
}

export interface HistogramBin {
  x0: number;
  x1: number;
  count: number;
}

export interface KdePoint {
  x: number;
  y: number;
}

export interface DistributionChartData {
  column: string;
  non_null_count: number;
  min: number | null;
  max: number | null;
  scatter: ScatterPoint[];
  scatter_sampled: boolean;
  scatter_sampling_method: string | null;
  scatter_original_count: number;
  histogram: HistogramBin[];
  kde: KdePoint[] | null;
  // ── SVIS-05 (аддитивно; старые ответы без полей -- честный фолбэк) ──
  /** Единицы колонки из доверенного слоя SVIS-02 (XOR {value}|{reason}). */
  units?: SpUnitsLike | null;
  /** Факт расчёта KDE: метод/полоса из реального scipy gaussian_kde. */
  kde_method?: string | null;
  kde_bandwidth?: number | null;
  kde_bandwidth_rule?: string | null;
  /** Различённая честная причина отсутствия KDE (пусто/мало/константа). */
  kde_not_applicable_reason?: string | null;
}

const BRAND = "var(--chart-brand)";
const BRAND_SOFT = "var(--chart-brand-soft)";
const AXIS_TICK_STYLE = { fontSize: 11, fill: "var(--chart-axis-text)" }; // neutral-500
const AXIS_LABEL_STYLE = { fontSize: 10, fill: "var(--chart-axis-text)" }; // neutral-500

// SVIS-05: формат тиков -- formatAxisNumber presenter-слоя (ru-формат,
// точный round-trip ниже порога компактности): прежний Math.round сваливал
// все малые числа диапазона 0.1..0.9 в одинаковый тик «0» (§6 SVIS-05:
// «не округлять все малые числа до одинаковых ticks»).
const fmtAxis = (n: number): string => formatAxisNumber(n);
// Print tick labels use four significant digits; frozen values stay exact.
const fmtPrintAxis = (n: number): string => {
  const label = formatAxisNumber(Number(n.toPrecision(4)));
  return label.length > 8 ? n.toExponential(2).replace(".", ",") : label;
};

// Общая обёртка карточки графика -- та же рамка/фон, что и в placeholder'е,
// который она заменяет (border-neutral-200, bg-neutral-50, h-[200px]).
interface FixedPlot {width: number; height: number; fontSize: number; id: string}
function ChartFrame({
  children,
  className = "h-[200px]",
  fixed,
}: {
  children: React.ReactNode;
  className?: string;
  fixed?: FixedPlot;
}) {
  if (fixed) return <div style={{width:fixed.width,height:fixed.height}}>{React.cloneElement(children as React.ReactElement, {width:fixed.width,height:fixed.height,margin:{top:16,right:fixed.fontSize*3.2,bottom:16,left:0}})}</div>;
  return (
    <div className={`${className} min-w-0 border border-neutral-200 rounded bg-white px-1 pt-2 pb-1`}>
      <ResponsiveContainer width="100%" height="100%">
        {children as React.ReactElement}
      </ResponsiveContainer>
    </div>
  );
}

function EmptyFrame({ label, className = "h-[200px]" }: { label: string; className?: string }) {
  return (
    <div className={`${className} min-w-0 border border-neutral-200 rounded flex items-center justify-center text-xs text-neutral-500 bg-neutral-50`}>
      {label}
    </div>
  );
}

// ── Точечный график (x = позиция в очищенном от NaN ряде, y = значение) ──

export function ScatterDistributionChart({ data, className, fixed }: { data: DistributionChartData | null; className?: string; fixed?: FixedPlot }) {
  const tickStyle = fixed ? {fill:"var(--chart-axis-text)",fontSize:fixed.fontSize} : AXIS_TICK_STYLE;
  // data.scatter может отсутствовать не только при data===null: неполный/
  // устаревший ответ (например, старый кэш или замоканный в тесте fetch без
  // этого поля) не должен ронять всю страницу -- деградируем до EmptyFrame.
  if (!data || !data.scatter || data.scatter.length === 0) return fixed ? <div style={{height:fixed.height}}>Нет данных</div> : <EmptyFrame label="Нет данных" className={className} />;

  // Экстремумы уже гарантированно есть среди точек (сервер их сохраняет
  // поверх LTTB) -- находим их здесь же, чтобы визуально выделить, а не
  // запрашивать повторно.
  const minPoint = data.scatter.reduce((a, b) => (b.y < a.y ? b : a));
  const maxPoint = data.scatter.reduce((a, b) => (b.y > a.y ? b : a));

  return (
    <ChartFrame className={className} fixed={fixed}>
      <RechartsScatterChart margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
        <CartesianGrid stroke="var(--chart-grid)" />
        {/* SVIS-05: X -- ПОЗИЦИЯ в очищенном ряде (не вторая ось «Значение»);
            Y -- значение с единицами из доверенного слоя (честная причина
            при отсутствии декларации) */}
        <XAxis type="number" dataKey="x" tick={tickStyle} tickFormatter={fixed ? fmtPrintAxis : fmtAxis} tickCount={fixed ? 3 : undefined} name="Позиция">
          {!fixed && <Label value="Позиция в очищенном ряде" position="insideBottom" offset={-2} style={AXIS_LABEL_STYLE} />}
        </XAxis>
        <YAxis type="number" dataKey="y" tick={tickStyle} tickFormatter={fixed ? fmtPrintAxis : fmtAxis} tickCount={fixed ? 3 : undefined} width={fixed ? fixed.fontSize*5.7 : 48}>
          {!fixed && <Label value={`Значение${formatAxisUnitsSuffix(data.units)}`} angle={-90} position="insideLeft" style={AXIS_LABEL_STYLE} />}
        </YAxis>
        <Tooltip
          cursor={{ strokeDasharray: "3 3" }}
          formatter={(value: number) => fmtAxis(value)}
          labelFormatter={() => ""}
        />
        <Scatter data={data.scatter} fill={BRAND} fillOpacity={0.55} r={fixed ? 5 : 2.5} isAnimationActive={false} />
        <ReferenceDot x={minPoint.x} y={minPoint.y} r={fixed ? 8 : 4} fill="var(--status-error)" stroke="none" />
        <ReferenceDot x={maxPoint.x} y={maxPoint.y} r={fixed ? 8 : 4} fill="var(--status-error)" stroke="none" />
      </RechartsScatterChart>
    </ChartFrame>
  );
}

// ── Гистограмма ──

export function HistogramDistributionChart({ data, className, fixed }: { data: DistributionChartData | null; className?: string; fixed?: FixedPlot }) {
  const tickStyle = fixed ? {fill:"var(--chart-axis-text)",fontSize:fixed.fontSize} : AXIS_TICK_STYLE;
  if (!data || !data.histogram || data.histogram.length === 0) return fixed ? <div style={{height:fixed.height}}>Нет данных</div> : <EmptyFrame label="Нет данных" className={className} />;

  const chartData = data.histogram.map((b) => ({
    ...b,
    // Подпись бина -- середина интервала, компактнее, чем "x0–x1" на узкой оси
    mid: (b.x0 + b.x1) / 2,
  }));

  return (
    <ChartFrame className={className} fixed={fixed}>
      <BarChart data={chartData} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
        <CartesianGrid stroke="var(--chart-grid)" vertical={false} />
        {/* SVIS-05: count -- ЯВНО (ось Y «Число наблюдений»); интервал бина
            честно в тултипе (x0–x1); X -- значение с единицами слоя */}
        <XAxis
          dataKey="mid"
          type="number"
          domain={["dataMin", "dataMax"]}
          tick={tickStyle}
          tickFormatter={fixed ? fmtPrintAxis : fmtAxis} tickCount={fixed ? 3 : undefined}
        >
          {!fixed && <Label value={`Значение${formatAxisUnitsSuffix(data.units)}`} position="insideBottom" offset={-2} style={AXIS_LABEL_STYLE} />}
        </XAxis>
        <YAxis tick={tickStyle} width={fixed ? fixed.fontSize*5.7 : 32} allowDecimals={false} tickCount={fixed ? 4 : undefined}>
          {!fixed && <Label value="Число наблюдений" angle={-90} position="insideLeft" style={AXIS_LABEL_STYLE} />}
        </YAxis>
        <Tooltip
          formatter={(value: number) => [formatCount(value), "Частота"]}
          labelFormatter={(_, payload) => {
            const p = payload?.[0]?.payload as { x0: number; x1: number } | undefined;
            return p ? `${fmtAxis(p.x0)} – ${fmtAxis(p.x1)}` : "";
          }}
        />
        <Bar dataKey="count" fill={BRAND} radius={[1, 1, 0, 0]} isAnimationActive={false} />
      </BarChart>
    </ChartFrame>
  );
}

function formatCount(n: number): string {
  return `${n}`;
}

// ── KDE (кривая плотности) ──

/**
 * Подпись оси плотности (SVIS-05: «плотность с обратной единицей при
 * известной единице X»): известная единица -- «1/ед.»; отсутствие
 * декларации -- честная метка, не выдуманная единица.
 */
function densityAxisLabel(units: SpUnitsLike | null | undefined): string {
  const value = typeof units?.value === "string" && units.value !== "" ? units.value : null;
  if (value) return `Плотность, 1/${value}`;
  if (units?.reason === "dimensionless") return "Плотность (X безразмерна)";
  return "Плотность (единицы X неизвестны)";
}

export function KdeDistributionChart({ data, className, fixed }: { data: DistributionChartData | null; className?: string; fixed?: FixedPlot }) {
  const tickStyle = fixed ? {fill:"var(--chart-axis-text)",fontSize:fixed.fontSize} : AXIS_TICK_STYLE;
  if (!data || !data.kde) {
    // SVIS-05: причина -- из ответа producer'а (различённые честные
    // причины); legacy-ответ без меты -- прежний клиентский фолбэк.
    const reason =
      data?.kde_not_applicable_reason ??
      (data && data.non_null_count > 0 ? "KDE не определена (константный столбец)" : "Нет данных");
    return fixed ? <div style={{width:fixed.width,height:fixed.height,display:"flex",alignItems:"center",justifyContent:"center",padding:24,boxSizing:"border-box"}}>{reason}</div> : <EmptyFrame label={reason} className={className} />;
  }

  // SVIS-05: строка фактов расчёта -- метод/полоса ИЗ фактического
  // расчёта, видна без наведения мыши (Tooltip не единственный
  // источник смысла, §5.1).
  const metaLine = buildKdeMetaLine(data);

  return (
    <div className={className ?? undefined}>
      <ChartFrame fixed={fixed}>
        <AreaChart data={data.kde} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
          <defs>
            <linearGradient id={fixed ? `${fixed.id}-kdeFill` : "kdeFill"} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={BRAND} stopOpacity={0.35} />
              <stop offset="100%" stopColor={BRAND} stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="var(--chart-grid)" vertical={false} />
          <XAxis dataKey="x" type="number" domain={["dataMin", "dataMax"]} tick={tickStyle} tickFormatter={fixed ? fmtPrintAxis : fmtAxis} tickCount={fixed ? 3 : undefined}>
            {!fixed && <Label value={`Значение${formatAxisUnitsSuffix(data.units)}`} position="insideBottom" offset={-2} style={AXIS_LABEL_STYLE} />}
          </XAxis>
          <YAxis tick={tickStyle} width={fixed ? fixed.fontSize*5.7 : 32} tickFormatter={fixed ? fmtPrintAxis : fmtAxis} tickCount={fixed ? 3 : undefined}>
            {!fixed && <Label value={densityAxisLabel(data.units)} angle={-90} position="insideLeft" style={AXIS_LABEL_STYLE} />}
          </YAxis>
          <Tooltip formatter={(value: number) => fmtAxis(value)} labelFormatter={(x) => `x = ${fmtAxis(Number(x))}`} />
          <Area type="monotone" dataKey="y" stroke={BRAND} strokeWidth={fixed ? 3.5 : 1.75} fill={fixed ? `url(#${fixed.id}-kdeFill)` : "url(#kdeFill)"} isAnimationActive={false} />
        </AreaChart>
      </ChartFrame>
      {metaLine && !fixed ? (
        <p data-testid="kde-meta-line" className="text-[11px] text-neutral-500 mt-1.5">
          {metaLine}
        </p>
      ) : null}
    </div>
  );
}

// ── Бейдж сэмплинга -- показываем стейкхолдерам ЧЕСТНО, что график
// прорежен, а не тихо (пункт "прозрачность" в договорённости с тимлидом) ──

export function SamplingBadge({ data }: { data: DistributionChartData | null }) {
  if (!data || !data.scatter_sampled) return null;
  return (
    <p className="text-[11px] text-neutral-500 mt-1.5">
      Показано {formatCount(data.scatter.length)} из {formatCount(data.scatter_original_count)} точек
      (сэмплинг LTTB, экстремумы и выбросы сохранены)
    </p>
  );
}

export { BRAND, BRAND_SOFT };

/** PGV-DISTRIBUTION-3: explicit print dimensions, same source chart bodies. */
export function DistributionTriptych({data,width,height,fontSize,id}:{data:DistributionChartData;width:number;height:number;fontSize:number;id:string}) {
  const gap=24, columnWidth=(width-2*gap)/3;
  const plotHeight=height-fontSize*9;
  const panels=[
    {key:"scatter",title:"Точечный график",y:`Значение${formatAxisUnitsSuffix(data.units)}`,x:"Позиция в очищенном ряде",Chart:ScatterDistributionChart},
    {key:"histogram",title:"Гистограмма",y:"Число наблюдений",x:`Значение${formatAxisUnitsSuffix(data.units)}`,Chart:HistogramDistributionChart},
    {key:"kde",title:"KDE (плотность)",y:densityAxisLabel(data.units),x:`Значение${formatAxisUnitsSuffix(data.units)}`,Chart:KdeDistributionChart},
  ];
  return <section>
    <div data-testid="distribution-triptych-frame" style={{width,height,display:"grid",gridTemplateColumns:"repeat(3,minmax(0,1fr))",gap,fontSize,lineHeight:1.25}}>
      {panels.map(({key,title,y,x,Chart})=><section key={key} data-distribution-panel={key} style={{width:columnWidth,minWidth:0,display:"grid",gridTemplateRows:`${fontSize*1.5}px ${fontSize*3.5}px ${plotHeight}px ${fontSize*4}px`}}>
        <h2 style={{fontSize:"inherit",margin:0,fontWeight:600}}>{title}</h2>
        <p data-axis="y" style={{margin:0,overflowWrap:"anywhere"}}>{y}</p>
        <Chart data={data} fixed={{width:columnWidth,height:plotHeight,fontSize,id:`${id}-${key}`}}/>
        <p data-axis="x" style={{margin:0,overflowWrap:"anywhere"}}>{x}</p>
      </section>)}
    </div>
    <p>Точечный график: {data.scatter.length} из {data.scatter_original_count} наблюдений{data.scatter_sampled?" (LTTB)":""}. Гистограмма и KDE: полная выборка ({data.non_null_count}).</p>
    {buildKdeMetaLine(data)&&<p>{buildKdeMetaLine(data)}</p>}
  </section>;
}
