"use client";

import { useRef, useState } from "react";
import {
  Bar,
  CartesianGrid,
  Cell,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
// Task 97.4 (Этап 4, spec_max_graf_fix.md §8): тиражирование раскрытия
// графиков. Корень Обзора: relative всегда (правка A), overflow переключается
// по expandedChartId (правка C); графики ACF/PACF обёрнуты в
// ExpandableChartPanel (уровень ИСПОЛЬЗОВАНИЯ, §7.2), таблица значений —
// без панели. detail_level не заказан (Этап 5 опционален) — раскрытие
// чисто визуальное, с compact-данными.
import { ExpandableChartPanel } from "./ExpandableChartPanel";
import { ExpandableChartsProvider } from "./ExpandableChartsProvider";
import { useExpandableChartState } from "../hooks/useExpandableChart";
// PGV-11 (spec_passport_graphics_visual.md §13 «Export EDA/IH/tasks»):
// «Скачать PNG» смешанного сайта (график + таблица из одного
// frozen ответа; геометрия -- СВОЙ chart-узел, не первый SVG).
import { VisualExportButton } from "./VisualExportButton";
import { serializeChartSvgSafe } from "../lib/serializeChartSvg";
// SVIS-07: честный уровень ДИ из фактического alpha (захардкоженные
// «95%» убраны), строка метода и единица лага -- факты движка
// (upgrade_science_visual.md §6 SVIS-07).
import {
  buildCorrelationMethodLine,
  buildLagUnitLine,
  ciLevelPercent,
} from "../lib/scientificEdaSource";


export interface EdaCorrelationPoint {
  lag: number;
  value: number;
  confidence_lower: number;
  confidence_upper: number;
  significant: boolean;
}

export interface EdaCorrelationResponse {
  column: string;
  applicable: boolean;
  reason: string | null;
  n_observations: number;
  missing_count: number;
  requested_max_lags: number;
  max_lag: number;
  alpha: number;
  order_source: "time_column" | "row_order";
  order_column: string | null;
  order_warning: string | null;
  frequency: string | null;
  // SVIS-07: факты метода движка; legacy-ответы -- честное null.
  acf_method?: string | null;
  pacf_method?: string | null;
  ci_basis?: string | null;
  acf: EdaCorrelationPoint[];
  pacf: EdaCorrelationPoint[];
  significant_acf_lags: number[];
  significant_pacf_lags: number[];
  ljung_box_lag: number | null;
  ljung_box_pvalue: number | null;
  is_white_noise: boolean | null;
  suggested_p: number | null;
  suggested_q: number | null;
}

type CorrelationView = "acf" | "pacf" | "table";

interface EdaCorrelationOverviewProps {
  profile: EdaCorrelationResponse | null;
  loading: boolean;
  error: string | null;
  noDataset: boolean;
  maxLags: number;
  onMaxLagsChange: (value: number) => void;
}

const TABS: { id: CorrelationView; label: string }[] = [
  { id: "acf", label: "ACF" },
  { id: "pacf", label: "PACF" },
  { id: "table", label: "Таблица" },
];

const LAG_OPTIONS = [20, 40, 60, 100];

function formatValue(value: number | null): string {
  if (value === null || !Number.isFinite(value)) return "—";
  return value.toLocaleString("ru-RU", { maximumFractionDigits: 4 });
}

function CorrelationChart({
  kind,
  column,
  points,
  ciLevel,
}: {
  kind: "ACF" | "PACF";
  column: string;
  points: EdaCorrelationPoint[];
  ciLevel: string | null;
}) {
  // SVIS-07: честная подпись границ из фактического alpha; без факта
  // -- нейтральное имя без выдуманного уровня.
  const boundsLabel = ciLevel
    ? `Граница ДИ (уровень ${ciLevel}%)`
    : "Граница ДИ";
  return (
    <div role="img" aria-label={`График ${kind} для ${column}`} className="min-h-0 flex-1 px-2 py-3">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={points} margin={{ top: 8, right: 16, left: 0, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-border)" />
          <XAxis
            dataKey="lag"
            type="number"
            domain={[0, "dataMax"]}
            tick={{ fontSize: 11 }}
            label={{ value: "Лаг", position: "insideBottomRight", offset: -2, fontSize: 11 }}
          />
          <YAxis domain={[-1, 1]} tick={{ fontSize: 11 }} width={42} />
          <Tooltip
            formatter={(value: number | string, name: string) => [
              typeof value === "number" ? value.toFixed(4) : value,
              name === "value"
                ? kind
                : name === "confidence_upper"
                  ? `Верхняя ${boundsLabel}`
                  : `Нижняя ${boundsLabel}`,
            ]}
            labelFormatter={(lag) => `Лаг ${lag}`}
          />
          <ReferenceLine y={0} stroke="var(--chart-axis-text)" />
          <Line
            type="monotone"
            dataKey="confidence_upper"
            stroke="var(--chart-axis-muted)"
            strokeDasharray="5 4"
            dot={false}
            isAnimationActive={false}
          />
          <Line
            type="monotone"
            dataKey="confidence_lower"
            stroke="var(--chart-axis-muted)"
            strokeDasharray="5 4"
            dot={false}
            isAnimationActive={false}
          />
          <Bar dataKey="value" barSize={4} isAnimationActive={false}>
            {points.map((point) => (
              <Cell key={point.lag} fill={point.significant ? "var(--status-error)" : "var(--chart-blue)"} />
            ))}
          </Bar>
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}

export function EdaCorrelationOverview(props: EdaCorrelationOverviewProps) {
  return (
    <ExpandableChartsProvider>
      <EdaCorrelationOverviewInner {...props} />
    </ExpandableChartsProvider>
  );
}

function EdaCorrelationOverviewInner({
  profile,
  loading,
  error,
  noDataset,
  maxLags,
  onMaxLagsChange,
}: EdaCorrelationOverviewProps) {
  const [activeView, setActiveView] = useState<CorrelationView>("acf");
  // PGV-11: ref СВОЕЙ поверхности рендера (frozen геометрия
  // активного представления -- не первый SVG документа);
  // объявлен ДО ранних возвратов (урок PGV-10).
  const exportSectionRef = useRef<HTMLElement>(null);
  const { expandedChartId } = useExpandableChartState();

  if (loading) {
    return (
      <div role="status" className="flex h-[468px] items-center justify-center rounded-lg bg-brand-light text-sm text-neutral-500">
        Рассчитываем ACF/PACF по полному ряду…
      </div>
    );
  }
  if (error) {
    return (
      <div role="alert" className="flex h-[468px] items-center justify-center rounded-lg bg-red-50 px-8 text-center text-sm text-red-700">
        {error}
      </div>
    );
  }
  if (noDataset) {
    return (
      <div role="status" className="flex h-[468px] items-center justify-center rounded-lg bg-neutral-50 px-8 text-center text-sm text-neutral-600">
        Загрузите датасет, чтобы исследовать корреляционную структуру ряда.
      </div>
    );
  }
  if (!profile) {
    return (
      <div role="status" className="flex h-[468px] items-center justify-center rounded-lg bg-neutral-50 px-8 text-center text-sm text-neutral-600">
        Выберите числовой исследуемый признак.
      </div>
    );
  }
  if (!profile.applicable) {
    return (
      <div role="status" className="flex h-[468px] items-center justify-center rounded-lg bg-amber-50 px-8 text-center text-sm text-amber-800">
        {profile.reason ?? "ACF/PACF неприменимы к выбранному ряду."}
      </div>
    );
  }

  const pointsByLag = profile.acf.map((acfPoint, index) => ({
    lag: acfPoint.lag,
    acf: acfPoint,
    pacf: profile.pacf[index],
  }));
  // SVIS-07: честный уровень ДИ из фактического alpha; строка метода
  // и единица лага -- факты движка (захардкоженные «95%» убраны).
  const ciLevel = ciLevelPercent(profile.alpha);
  const methodLine = buildCorrelationMethodLine(
    profile.acf_method,
    profile.pacf_method,
    profile.ci_basis,
    profile.alpha,
  );
  const lagLine = buildLagUnitLine(profile.order_source, profile.frequency);
  return (
    <section ref={exportSectionRef} className={`relative flex h-[468px] min-h-0 flex-col rounded-lg border border-neutral-200 bg-white feed-scroll ${expandedChartId ? "overflow-hidden" : "overflow-y-auto"}`}>
      <div className="shrink-0 border-b border-neutral-100 p-4">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h4 className="text-sm font-semibold text-neutral-800">Корреляционная структура «{profile.column}»</h4>
            <p className="mt-1 text-xs text-neutral-500">
              {profile.order_column
                ? `Порядок: ${profile.order_column} по возрастанию${profile.frequency ? ` · частота ${profile.frequency}` : ""}`
                : "Порядок: последовательность строк датасета"}
              {` · n=${profile.n_observations}`}
            </p>
            {/* SVIS-07: единица лага и метод с фактическим уровнем ДИ;
                подписи видны без наведения (§5.4: Tooltip дополнительный). */}
            <p data-testid="eda-lag-line" className="mt-1 text-xs text-neutral-500">{lagLine}</p>
            {methodLine && (
              <p data-testid="eda-ci-line" className="mt-0.5 text-xs text-neutral-500">{methodLine}</p>
            )}
          </div>
          <label className="shrink-0 text-xs text-neutral-500">
            Максимальный лаг
            <select
              aria-label="Максимальный лаг"
              value={maxLags}
              onChange={(event) => onMaxLagsChange(Number(event.target.value))}
              className="ml-2 rounded border border-neutral-300 bg-white px-2 py-1 text-xs text-neutral-700"
            >
              {LAG_OPTIONS.map((option) => <option key={option} value={option}>{option}</option>)}
            </select>
          </label>
        </div>
        {profile.order_warning && (
          <p className="mt-2 rounded bg-amber-50 px-3 py-2 text-xs text-amber-800">{profile.order_warning}</p>
        )}
        {profile.max_lag < profile.requested_max_lags && (
          <p className="mt-2 text-xs text-neutral-500">
            Показаны лаги 0–{profile.max_lag}: горизонт безопасно ограничен объёмом ряда для PACF.
          </p>
        )}
        {/* Task w/n-4: переключатели представлений — бейдж-паттерн «Обзора»
            «Предобработки» (эталон «Генерации признаков»): tablist внутри шапки,
            контейнер mt-3 flex flex-wrap gap-2, бейджи rounded-full px-3 py-1. */}
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <VisualExportButton
            viewId="eda.correlation.acf_pacf"
            label="Скачать PNG: ACF/PACF"
            compact
            getScreenSvg={() => serializeChartSvgSafe(() => exportSectionRef.current)}
          />
        </div>
        <div role="tablist" aria-label="Представления корреляционной структуры" className="mt-3 flex flex-wrap gap-2">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={activeView === tab.id}
              onClick={() => setActiveView(tab.id)}
              className={`rounded-full border px-3 py-1 text-xs ${
                activeView === tab.id
                  ? "border-neutral-300 bg-neutral-200 text-neutral-800"
                  : "border-neutral-200 bg-neutral-50 text-neutral-500 hover:bg-neutral-100"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {activeView === "acf" && <ExpandableChartPanel chartId="correlation-acf" title="Автокорреляционная функция"><CorrelationChart kind="ACF" column={profile.column} points={profile.acf} ciLevel={ciLevel} /></ExpandableChartPanel>}
      {activeView === "pacf" && <ExpandableChartPanel chartId="correlation-pacf" title="Частная автокорреляционная функция"><CorrelationChart kind="PACF" column={profile.column} points={profile.pacf} ciLevel={ciLevel} /></ExpandableChartPanel>}
      {activeView === "table" && (
        <div className="shrink-0 overflow-x-auto">
          <table aria-label="Значения ACF и PACF по лагам" className="w-full text-left text-xs">
            <thead className="sticky top-0 bg-neutral-50 text-neutral-500">
              <tr>
                <th className="px-3 py-2">Лаг</th>
                <th className="px-3 py-2 text-right">ACF</th>
                <th className="px-3 py-2">Статус ACF</th>
                <th className="px-3 py-2 text-right">PACF</th>
                <th className="px-3 py-2">Статус PACF</th>
              </tr>
            </thead>
            <tbody>
              {pointsByLag.map(({ lag, acf: acfPoint, pacf: pacfPoint }) => (
                <tr key={lag} className="border-t border-neutral-100 text-neutral-700">
                  <td className="px-3 py-2 tabular-nums">{lag}</td>
                  <td className="px-3 py-2 text-right tabular-nums">{formatValue(acfPoint.value)}</td>
                  <td className="px-3 py-2">
                    <span className={acfPoint.significant ? "text-red-700" : "text-neutral-400"}>
                      {acfPoint.significant ? "Значимая" : "В границах"}
                    </span>
                  </td>
                  <td className="px-3 py-2 text-right tabular-nums">{formatValue(pacfPoint?.value ?? null)}</td>
                  <td className="px-3 py-2">
                    <span className={pacfPoint?.significant ? "text-red-700" : "text-neutral-400"}>
                      {pacfPoint?.significant ? "Значимая" : "В границах"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
