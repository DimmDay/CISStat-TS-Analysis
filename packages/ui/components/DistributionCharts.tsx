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

// Общая обёртка карточки графика -- та же рамка/фон, что и в placeholder'е,
// который она заменяет (border-neutral-200, bg-neutral-50, h-[200px]).
function ChartFrame({
  children,
  className = "h-[200px]",
}: {
  children: React.ReactNode;
  className?: string;
}) {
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

export function ScatterDistributionChart({ data, className }: { data: DistributionChartData | null; className?: string }) {
  // data.scatter может отсутствовать не только при data===null: неполный/
  // устаревший ответ (например, старый кэш или замоканный в тесте fetch без
  // этого поля) не должен ронять всю страницу -- деградируем до EmptyFrame.
  if (!data || !data.scatter || data.scatter.length === 0) return <EmptyFrame label="Нет данных" className={className} />;

  // Экстремумы уже гарантированно есть среди точек (сервер их сохраняет
  // поверх LTTB) -- находим их здесь же, чтобы визуально выделить, а не
  // запрашивать повторно.
  const minPoint = data.scatter.reduce((a, b) => (b.y < a.y ? b : a));
  const maxPoint = data.scatter.reduce((a, b) => (b.y > a.y ? b : a));

  return (
    <ChartFrame className={className}>
      <RechartsScatterChart margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
        <CartesianGrid stroke="var(--chart-grid)" />
        {/* SVIS-05: X -- ПОЗИЦИЯ в очищенном ряде (не вторая ось «Значение»);
            Y -- значение с единицами из доверенного слоя (честная причина
            при отсутствии декларации) */}
        <XAxis type="number" dataKey="x" tick={AXIS_TICK_STYLE} tickFormatter={fmtAxis} name="Позиция">
          <Label value="Позиция в очищенном ряде" position="insideBottom" offset={-2} style={AXIS_LABEL_STYLE} />
        </XAxis>
        <YAxis type="number" dataKey="y" tick={AXIS_TICK_STYLE} tickFormatter={fmtAxis} width={48}>
          <Label value={`Значение${formatAxisUnitsSuffix(data.units)}`} angle={-90} position="insideLeft" style={AXIS_LABEL_STYLE} />
        </YAxis>
        <Tooltip
          cursor={{ strokeDasharray: "3 3" }}
          formatter={(value: number) => fmtAxis(value)}
          labelFormatter={() => ""}
        />
        <Scatter data={data.scatter} fill={BRAND} fillOpacity={0.55} r={2.5} isAnimationActive={false} />
        <ReferenceDot x={minPoint.x} y={minPoint.y} r={4} fill="var(--status-error)" stroke="none" />
        <ReferenceDot x={maxPoint.x} y={maxPoint.y} r={4} fill="var(--status-error)" stroke="none" />
      </RechartsScatterChart>
    </ChartFrame>
  );
}

// ── Гистограмма ──

export function HistogramDistributionChart({ data, className }: { data: DistributionChartData | null; className?: string }) {
  if (!data || !data.histogram || data.histogram.length === 0) return <EmptyFrame label="Нет данных" className={className} />;

  const chartData = data.histogram.map((b) => ({
    ...b,
    // Подпись бина -- середина интервала, компактнее, чем "x0–x1" на узкой оси
    mid: (b.x0 + b.x1) / 2,
  }));

  return (
    <ChartFrame className={className}>
      <BarChart data={chartData} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
        <CartesianGrid stroke="var(--chart-grid)" vertical={false} />
        {/* SVIS-05: count -- ЯВНО (ось Y «Число наблюдений»); интервал бина
            честно в тултипе (x0–x1); X -- значение с единицами слоя */}
        <XAxis
          dataKey="mid"
          type="number"
          domain={["dataMin", "dataMax"]}
          tick={AXIS_TICK_STYLE}
          tickFormatter={fmtAxis}
        >
          <Label value={`Значение${formatAxisUnitsSuffix(data.units)}`} position="insideBottom" offset={-2} style={AXIS_LABEL_STYLE} />
        </XAxis>
        <YAxis tick={AXIS_TICK_STYLE} width={32} allowDecimals={false}>
          <Label value="Число наблюдений" angle={-90} position="insideLeft" style={AXIS_LABEL_STYLE} />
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

export function KdeDistributionChart({ data, className }: { data: DistributionChartData | null; className?: string }) {
  if (!data || !data.kde) {
    // SVIS-05: причина -- из ответа producer'а (различённые честные
    // причины); legacy-ответ без меты -- прежний клиентский фолбэк.
    const reason =
      data?.kde_not_applicable_reason ??
      (data && data.non_null_count > 0 ? "KDE не определена (константный столбец)" : "Нет данных");
    return <EmptyFrame label={reason} className={className} />;
  }

  // SVIS-05: строка фактов расчёта -- метод/полоса ИЗ фактического
  // расчёта, видна без наведения мыши (Tooltip не единственный
  // источник смысла, §5.1).
  const metaLine = buildKdeMetaLine(data);

  return (
    <div className={className ?? undefined}>
      <ChartFrame>
        <AreaChart data={data.kde} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
          <defs>
            <linearGradient id="kdeFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={BRAND} stopOpacity={0.35} />
              <stop offset="100%" stopColor={BRAND} stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="var(--chart-grid)" vertical={false} />
          <XAxis dataKey="x" type="number" domain={["dataMin", "dataMax"]} tick={AXIS_TICK_STYLE} tickFormatter={fmtAxis}>
            <Label value={`Значение${formatAxisUnitsSuffix(data.units)}`} position="insideBottom" offset={-2} style={AXIS_LABEL_STYLE} />
          </XAxis>
          <YAxis tick={AXIS_TICK_STYLE} width={32} tickFormatter={fmtAxis}>
            <Label value={densityAxisLabel(data.units)} angle={-90} position="insideLeft" style={AXIS_LABEL_STYLE} />
          </YAxis>
          <Tooltip formatter={(value: number) => fmtAxis(value)} labelFormatter={(x) => `x = ${fmtAxis(Number(x))}`} />
          <Area type="monotone" dataKey="y" stroke={BRAND} strokeWidth={1.75} fill="url(#kdeFill)" isAnimationActive={false} />
        </AreaChart>
      </ChartFrame>
      {metaLine ? (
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
