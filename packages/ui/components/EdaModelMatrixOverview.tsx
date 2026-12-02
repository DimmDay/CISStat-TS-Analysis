"use client";

import { useMemo, useRef, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
// Task 97.2 (Этап 2, spec_max_graf_fix.md §4.4): интеграция раскрытия графиков.
// Корень Обзора: relative всегда (правка A), overflow переключается по
// expandedChartId (правка C); тепловая карта и график семейств обёрнуты
// в ExpandableChartPanel (таблицы Shortlist/Details — без панели).
import { ExpandableChartPanel } from "./ExpandableChartPanel";
import { ExpandableChartsProvider } from "./ExpandableChartsProvider";
import { useExpandableChartState } from "../hooks/useExpandableChart";
// PGV-11 (spec_passport_graphics_visual.md §13 «Export EDA/IH/tasks»):
// «Скачать PNG» смешанного сайта (график + таблица из одного
// frozen ответа; геометрия -- СВОЙ chart-узел, не первый SVG).
import { VisualExportButton } from "./VisualExportButton";
import { serializeChartSvgSafe } from "../lib/serializeChartSvg";

export type ModelMatrixTask = "forecast" | "multivariate" | "volatility";
export type ModelCriterionStatus = "pass" | "attention" | "fail" | "unknown" | "not_required";
export type ModelCompatibility = "candidate" | "conditional" | "blocked";

export interface EdaModelCriterion {
  id: string; label: string; status: ModelCriterionStatus; observed: string;
  requirement: string; conclusion: string; blocking: boolean;
}

export interface EdaModelMatrixModel {
  model_id: string; model_name: string; family_id: string; family_name: string;
  compatibility: ModelCompatibility; platform_status: "ready" | "catalog_only";
  min_observations: number;
  /** Task 144: мягкий порог истории; null/undefined = равен min_observations */
  soft_min_observations?: number | null;
  supports_exogenous: boolean; libraries: string[];
  training_time: string; criteria: EdaModelCriterion[];
  blocking_reasons: string[]; cautions: string[];
}

export interface EdaModelMatrixFamily {
  family_id: string; family_name: string; candidates: number; conditional: number;
  blocked: number; ready: number; catalog_only: number;
}

export interface EdaModelMatrixResponse {
  column: string; applicable: boolean; reason: string | null; task: ModelMatrixTask;
  horizon: number; spec_version: string;
  profile: {
    n_observations: number; missing_count: number; numeric_series_count: number; n_exogenous: number;
    order_source: "time_column" | "row_order"; order_column: string | null; frequency: string | null;
    is_regular: boolean | null; temporal_status: "regular" | "irregular" | "panel" | "invalid" | "unknown";
    seasonality_status: "present" | "absent" | "unknown"; seasonal_periods: number[];
    stationarity_status: "stationary" | "non_stationary" | "inconclusive" | "unknown";
    has_negative_values: boolean; validation_strategy?: "expanding" | "sliding" | "single";
    initial_train_observations?: number; required_observations?: number;
  };
  summary: { total_models: number; candidates: number; conditional: number; blocked: number; ready: number; catalog_only: number };
  families: EdaModelMatrixFamily[]; models: EdaModelMatrixModel[];
  shortlist: string[]; runnable_shortlist: string[]; recommendation: string;
  methodology_note: string; warnings: string[];
}

export interface EdaModelMatrixParameters { task: ModelMatrixTask; horizon: number }

interface Props {
  profile: EdaModelMatrixResponse | null; loading: boolean; error: string | null; noDataset: boolean;
  parameters: EdaModelMatrixParameters;
  onParametersChange: (changes: Partial<EdaModelMatrixParameters>) => void;
}

type View = "matrix" | "families" | "shortlist" | "details";

const TABS: Array<{ id: View; label: string }> = [
  { id: "matrix", label: "Матрица" },
  { id: "families", label: "Семейства" },
  { id: "shortlist", label: "Shortlist" },
  { id: "details", label: "Детали" },
];

const TASK_LABELS: Record<ModelMatrixTask, string> = {
  forecast: "Прогноз уровня", multivariate: "Многомерная система", volatility: "Волатильность",
};
const COMPATIBILITY_LABELS: Record<ModelCompatibility, string> = {
  candidate: "совместима", conditional: "с оговорками", blocked: "заблокирована",
};
const STATUS_CELL: Record<ModelCriterionStatus, { label: string; className: string }> = {
  pass: { label: "✓", className: "bg-green-100 text-green-800" },
  attention: { label: "!", className: "bg-amber-100 text-amber-800" },
  fail: { label: "×", className: "bg-red-100 text-red-800" },
  unknown: { label: "?", className: "bg-sky-100 text-sky-800" },
  not_required: { label: "—", className: "bg-neutral-100 text-neutral-500" },
};
const COMPATIBILITY_BADGE: Record<ModelCompatibility, string> = {
  candidate: "bg-green-50 text-green-700", conditional: "bg-amber-50 text-amber-700", blocked: "bg-red-50 text-red-700",
};

function Controls({ parameters, onChange }: { parameters: EdaModelMatrixParameters; onChange: Props["onParametersChange"] }) {
  return <div className="flex flex-wrap justify-end gap-2">
    <label className="text-[10px] text-neutral-500"><span className="block">Задача</span><select aria-label="Задача" value={parameters.task} onChange={(event) => onChange({ task: event.target.value as ModelMatrixTask })} className="mt-0.5 rounded border border-neutral-300 bg-white px-1.5 py-1 text-xs text-neutral-700">{Object.entries(TASK_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
    <label className="text-[10px] text-neutral-500"><span className="block">Горизонт</span><select aria-label="Горизонт" value={parameters.horizon} onChange={(event) => onChange({ horizon: Number(event.target.value) })} className="mt-0.5 rounded border border-neutral-300 bg-white px-1.5 py-1 text-xs text-neutral-700">{[1, 3, 6, 10, 12, 24, 30].map((value) => <option key={value} value={value}>{value}</option>)}</select></label>
  </div>;
}

function RequirementMatrix({ profile }: { profile: EdaModelMatrixResponse }) {
  const criteria = useMemo(() => {
    const first = profile.models[0]?.criteria ?? [];
    return first.map((item) => ({ id: item.id, label: item.label }));
  }, [profile.models]);
  return <div className="min-h-0 flex-1 overflow-auto p-3"><table aria-label="Тепловая карта применимости моделей" className="w-full min-w-[980px] text-left text-[10px]"><thead className="sticky top-0 bg-white text-neutral-500"><tr><th className="px-2 py-2">Модель</th><th className="px-2 py-2">Итог</th>{criteria.map((item) => <th key={item.id} className="px-1 py-2 text-center">{item.label}</th>)}</tr></thead><tbody>{profile.models.map((model) => <tr key={model.model_id} className="border-t border-neutral-100"><td className="px-2 py-1.5"><span className="block font-medium text-neutral-800">{model.model_name}</span><span className="text-[9px] text-neutral-400">{model.family_name}</span></td><td className="px-2 py-1.5"><span className={`rounded px-1.5 py-0.5 ${COMPATIBILITY_BADGE[model.compatibility]}`}>{COMPATIBILITY_LABELS[model.compatibility]}</span></td>{criteria.map(({ id }) => { const item = model.criteria.find((candidate) => candidate.id === id); const visual = STATUS_CELL[item?.status ?? "unknown"]; return <td key={id} className="px-1 py-1.5 text-center"><span title={item ? `${item.observed}. ${item.conclusion}` : "Нет данных"} aria-label={`${model.model_name}: ${item?.label ?? id} — ${visual.label}`} className={`inline-flex h-6 w-7 items-center justify-center rounded font-semibold ${visual.className}`}>{visual.label}</span></td>; })}</tr>)}</tbody></table><div className="mt-3 flex flex-wrap gap-3 text-[10px] text-neutral-500">{Object.entries(STATUS_CELL).map(([id, item]) => <span key={id}><i className={`mr-1 inline-flex h-4 w-5 items-center justify-center rounded not-italic ${item.className}`}>{item.label}</i>{({ pass: "выполнено", attention: "нужно действие", fail: "блокирует", unknown: "неизвестно", not_required: "не требуется" } as Record<string, string>)[id]}</span>)}</div></div>;
}

function FamilyChart({ profile }: { profile: EdaModelMatrixResponse }) {
  const data = profile.families.map((item) => ({ ...item, name: item.family_name.replace("Экспоненциальное сглаживание / State Space", "ETS / State Space") }));
  return <div role="img" aria-label="Сводка применимости по семействам" className="min-h-0 flex-1 p-3"><ResponsiveContainer width="100%" height="100%"><BarChart data={data} layout="vertical" margin={{ left: 20, right: 18, top: 5, bottom: 5 }}><CartesianGrid strokeDasharray="3 3" stroke="var(--chart-border)" /><XAxis type="number" allowDecimals={false} tick={{ fontSize: 9 }} label={{ value: "Число моделей", position: "insideBottomRight", offset: -2, fontSize: 9 }} /><YAxis type="category" dataKey="name" width={132} tick={{ fontSize: 9 }} /><Tooltip /><Legend wrapperStyle={{ fontSize: 10 }} /><Bar dataKey="candidates" name="Совместимы" stackId="a" fill="var(--status-success-bright)" isAnimationActive={false} /><Bar dataKey="conditional" name="С оговорками" stackId="a" fill="var(--status-warning-bright)" isAnimationActive={false} /><Bar dataKey="blocked" name="Заблокированы" stackId="a" fill="var(--status-error-bright)" isAnimationActive={false} /></BarChart></ResponsiveContainer></div>;
}

function Shortlist({ profile }: { profile: EdaModelMatrixResponse }) {
  const rows = profile.models.filter((item) => profile.shortlist.includes(item.model_id));
  return <div className="grid min-h-0 flex-1 content-center gap-3 overflow-y-auto p-4 md:grid-cols-2">{rows.length ? rows.map((model) => <article key={model.model_id} className="rounded border border-neutral-200 p-3"><div className="flex items-start justify-between gap-2"><div><h5 className="text-xs font-semibold text-neutral-800">{model.model_name}</h5><p className="text-[10px] text-neutral-500">{model.family_name}</p></div><span className={`rounded px-1.5 py-0.5 text-[9px] ${COMPATIBILITY_BADGE[model.compatibility]}`}>{COMPATIBILITY_LABELS[model.compatibility]}</span></div><p className={`mt-2 text-[10px] font-medium ${model.platform_status === "ready" ? "text-green-700" : "text-amber-700"}`}>{model.platform_status === "ready" ? "Backend: готова к backtest" : "Backend: только каталог"}</p>{model.cautions.length ? <p className="mt-2 text-[10px] text-neutral-600">{model.cautions[0]}</p> : null}<p className="mt-2 text-[9px] text-neutral-400">{model.libraries.length ? model.libraries.join(" · ") : "встроенный baseline"}</p></article>) : <p className="col-span-2 rounded bg-amber-50 p-4 text-sm text-amber-800">При текущей задаче и схеме валидации shortlist пуст.</p>}</div>;
}

function DetailTable({ profile }: { profile: EdaModelMatrixResponse }) {
  return <div className="shrink-0 overflow-auto"><table aria-label="Детальные выводы матрицы моделей" className="w-full min-w-[900px] text-left text-xs"><thead className="bg-neutral-50 text-neutral-500"><tr><th className="px-2 py-2">Модель</th><th className="px-2 py-2">Статус</th><th className="px-2 py-2">Блокирует</th><th className="px-2 py-2">Оговорки</th><th className="px-2 py-2">Backend</th></tr></thead><tbody>{profile.models.map((model) => <tr key={model.model_id} className="border-t border-neutral-100 align-top"><td className="px-2 py-2 font-medium">{model.model_name}</td><td className="px-2 py-2">{COMPATIBILITY_LABELS[model.compatibility]}</td><td className="max-w-[260px] px-2 py-2 text-[10px] text-red-700">{model.blocking_reasons.join(" ") || "—"}</td><td className="max-w-[320px] px-2 py-2 text-[10px] text-amber-800">{model.cautions.join(" ") || "—"}</td><td className="px-2 py-2">{model.platform_status === "ready" ? "готов" : "только каталог"}</td></tr>)}</tbody></table></div>;
}

export function EdaModelMatrixOverview(props: Props) {
  return (
    <ExpandableChartsProvider>
      <EdaModelMatrixOverviewInner {...props} />
    </ExpandableChartsProvider>
  );
}

function EdaModelMatrixOverviewInner({ profile, loading, error, noDataset, parameters, onParametersChange }: Props) {
  const [view, setView] = useState<View>("matrix");
  // PGV-11: ref СВОЕЙ поверхности рендера (frozen геометрия
  // активного представления -- не первый SVG документа);
  // объявлен ДО ранних возвратов (урок PGV-10).
  const exportSectionRef = useRef<HTMLElement>(null);
  const { expandedChartId } = useExpandableChartState();
  return <section ref={exportSectionRef} className={`relative flex h-[468px] min-h-0 flex-col rounded-lg border border-neutral-200 bg-white feed-scroll ${expandedChartId ? "overflow-hidden" : "overflow-y-auto"}`}>
    <div className="shrink-0 border-b border-neutral-100 p-4"><div className="flex flex-wrap items-start justify-between gap-3"><div><h4 className="text-sm font-semibold text-neutral-800">Матрица применимости{profile ? ` «${profile.column}»` : ""}</h4>{profile ? <p className="mt-1 text-xs text-neutral-500">{TASK_LABELS[profile.task]} · h={profile.horizon} · каталог {profile.spec_version}</p> : null}<p className="mt-1 text-[10px] text-neutral-500">Реализации: <a className="text-brand underline" href="https://www.statsmodels.org/stable/tsa/" target="_blank" rel="noreferrer">statsmodels TSA</a> · <a className="text-brand underline" href="https://nixtlaverse.nixtla.io/statsforecast/index.html" target="_blank" rel="noreferrer">StatsForecast</a> · <a className="text-brand underline" href="https://nixtlaverse.nixtla.io/neuralforecast/docs/getting-started/introduction.html" target="_blank" rel="noreferrer">NeuralForecast</a></p></div><Controls parameters={parameters} onChange={onParametersChange} /></div>{profile?.recommendation ? <p className="mt-3 rounded bg-brand-light px-3 py-2 text-xs text-neutral-700">{profile.recommendation}</p> : null}{profile?.warnings.length ? <p className="mt-2 rounded bg-amber-50 px-3 py-2 text-xs text-amber-800">{profile.warnings.join(" ")}</p> : null}{/* Task w/n-4: переключатели представлений — бейдж-паттерн «Обзора» «Предобработки» (эталон «Генерации признаков»): tablist внутри шапки, контейнер mt-3 flex flex-wrap gap-2, бейджи rounded-full px-3 py-1. Guard сохраняет прежнюю видимость: только при готовых применимых данных. */}{!loading && !error && !noDataset && profile && profile.applicable ? <>
          <VisualExportButton
            viewId="eda.model_matrix.applicability"
            label="Скачать PNG: применимость моделей"
            compact
            getScreenSvg={() => serializeChartSvgSafe(() => exportSectionRef.current)}
          />
          <div role="tablist" aria-label="Представления матрицы моделей" className="mt-3 flex flex-wrap gap-2">{/* SVIS-07: ось счётчиков семейств подписана честно. */}<span data-testid="eda-model-matrix-axis-note" className="sr-only">Ось X — число моделей семейства</span>{TABS.map((tab) => <button key={tab.id} role="tab" aria-selected={view === tab.id} onClick={() => setView(tab.id)} className={`rounded-full border px-3 py-1 text-xs ${view === tab.id ? "border-neutral-300 bg-neutral-200 text-neutral-800" : "border-neutral-200 bg-neutral-50 text-neutral-500 hover:bg-neutral-100"}`}>{tab.label}</button>)}</div>
          </> : null}</div>
    {loading ? <div role="status" className="flex min-h-0 flex-1 items-center justify-center text-sm text-neutral-500">Проверяем требования 24 моделей…</div> : error ? <div role="alert" className="flex min-h-0 flex-1 items-center justify-center bg-red-50 px-8 text-center text-sm text-red-700">{error}</div> : noDataset ? <div role="status" className="flex min-h-0 flex-1 items-center justify-center text-sm text-neutral-600">Загрузите датасет, чтобы построить матрицу.</div> : !profile ? <div role="status" className="flex min-h-0 flex-1 items-center justify-center text-sm text-neutral-600">Выберите числовой исследуемый признак.</div> : !profile.applicable ? <div role="status" className="flex min-h-0 flex-1 items-center justify-center bg-amber-50 px-8 text-center text-sm text-amber-800">{profile.reason ?? "Матрица неприменима."}</div> : <>{view === "matrix" ? <ExpandableChartPanel chartId="model-matrix-heatmap" title="Тепловая карта применимости"><RequirementMatrix profile={profile} /></ExpandableChartPanel> : null}{view === "families" ? <ExpandableChartPanel chartId="model-matrix-families" title="Применимость по семействам"><FamilyChart profile={profile} /></ExpandableChartPanel> : null}{view === "shortlist" ? <Shortlist profile={profile} /> : null}{view === "details" ? <DetailTable profile={profile} /> : null}</>}
  </section>;
}
