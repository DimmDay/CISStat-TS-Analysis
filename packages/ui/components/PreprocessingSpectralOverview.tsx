"use client";

import { useState } from "react";
import {
  Bar, BarChart, CartesianGrid, ComposedChart, Line, ReferenceLine,
  ResponsiveContainer, Scatter, Tooltip, XAxis, YAxis,
} from "recharts";
// Task 97.2 (Этап 2, spec_max_graf_fix.md §4.4): интеграция раскрытия графиков.
// Корень Обзора: relative всегда (правка A), overflow переключается по
// expandedChartId (правка C); график-вкладки (FFT/Welch/CWT-скалограмма/фаза)
// обёрнуты в ExpandableChartPanel, таблица кандидатов — без панели.
// Task 97.3 (Этап 3, spec_max_graf_fix.md §6.3): панель CWT-скалограммы при
// раскрытии дозагружает detail_level=expanded — ось времени CWT растёт
// MAX_WAVELET_TIME_POINTS → MAX_WAVELET_TIME_POINTS_EXPANDED (×2, §6.2);
// FFT/Welch/фаза плотного down-сэмплинга не имеют — раскрытие чисто
// визуальное (§6.3.6). Пока запрос летит, показывается компактная
// скалограмма + лёгкий индикатор сверху панели (§6.3.3).
import { ExpandableChartPanel } from "./ExpandableChartPanel";
import { ExpandableChartsProvider } from "./ExpandableChartsProvider";
import { useExpandableChartState } from "../hooks/useExpandableChart";
import {PreprocessingTabExport} from "./PreprocessingTabExport";
import type {VisualSourceIdentity} from "../lib/visualExports";
import type {PreprocessingResponseIdentity} from "../lib/preprocessingScenes";
import { serializeChartSvgSafe } from "../lib/serializeChartSvg";
import { useRef } from "react";
import { useChartDetailData } from "../hooks/useChartDetailData";
import type { SpectralParameters } from "./PreprocessingSpectralPipeline";
import {
  buildFrequencyAxisTitle,
  buildPeriodTooltipLabel,
  buildUnitsSubtitle,
  type SpUnitsLike,
} from "../lib/scientificPreprocessingSource"; // SVIS-06


export interface SpectralPoint {
  frequency: number; period: number; amplitude: number | null; power: number | null; is_peak: boolean;
}
export interface SpectralWelchPoint extends SpectralPoint { power_share: number }
export interface SpectralCandidate {
  rank: number; period: number; period_rounded: number; frequency: number; amplitude: number; power: number;
  power_share: number; prominence: number; spectral_snr: number; autocorrelation: number; seasonal_strength: number;
  cycles: number; confirmed: boolean; calendar_hint: string | null; harmonic_of: number | null;
}
export interface SpectralPhasePoint { phase: number; mean: number; lower: number; upper: number; count: number }
export interface SpectralWaveletPoint {
  x: string; index: number; period: number; power: number; normalized_power: number; edge_affected: boolean;
}
export interface PreprocessingSpectralProfile {
  column: string; applicable: boolean; reason: string | null; n_observations: number; missing_count: number;
  min_cycles: number; max_candidates: number; max_period: number | null; detrend: "linear"; window: "hann";
  order_source: "time_column" | "row_order"; order_column: string | null; order_warning: string | null; frequency: string | null;
  spectral_entropy: number | null; dominant_period: number | null; dominant_strength: number | null; confirmed_periods: number;
  frequency_resolution: number | null; nyquist_frequency: number | null; welch_segment_length: number | null; welch_segments: number;
  wavelet_method: string; wavelet_period_min: number | null; wavelet_period_max: number | null;
  analysis_only: boolean; causal: boolean; modeling_safe: boolean; saved_periods: number[];
  fft: SpectralPoint[]; periodogram: SpectralPoint[]; welch: SpectralWelchPoint[];
  bands: Array<{ id: "low" | "mid" | "high"; label: string; frequency_min: number; frequency_max: number; power_share: number }>;
  candidates: SpectralCandidate[]; phase_period: number | null; phase_profile: SpectralPhasePoint[];
  wavelet: SpectralWaveletPoint[]; wavelet_global: Array<{ period: number; power_share: number }>;
  recommendations: string[]; warnings: string[]; methodology_note: string;
}
export interface PreprocessingSpectralProfileResponse extends PreprocessingResponseIdentity {
  mode: "auto" | "enabled" | "disabled"; status: "done" | "warning" | "pending" | "skipped";
  status_reason: "not_required" | "disabled" | null; profile: PreprocessingSpectralProfile;
  /** SVIS-06: единицы признака (доверенный слой SVIS-02) и факты шага дискретизации. */
  units?: { value: string | null; reason: string | null } | null;
  frequency_units?: { value: string | null; reason: string | null } | null;
  period_units?: { value: string | null; reason: string | null } | null;
}

type View = "global" | "welch" | "wavelet" | "phase" | "candidates";
const TABS: Array<{ id: View; label: string }> = [
  { id: "global", label: "FFT / Periodogram" },
  { id: "welch", label: "Welch PSD" },
  { id: "wavelet", label: "CWT" },
  { id: "phase", label: "Фазовый профиль" },
  { id: "candidates", label: "Кандидаты" },
];

const number = (value: number | null | undefined, digits = 3) => value === null || value === undefined || !Number.isFinite(value) ? "—" : value.toLocaleString("ru-RU", { maximumFractionDigits: digits });
const percent = (value: number | null | undefined) => value === null || value === undefined ? "—" : `${(100 * value).toFixed(1)}%`;

function SpectrumChart({ data, dataKey, label, color, frequencyUnits, periodUnits }: { data: SpectralPoint[]; dataKey: "amplitude" | "power"; label: string; color: string; frequencyUnits: SpUnitsLike | null; periodUnits: SpUnitsLike | null }) {
  const peaks = data.filter((point) => point.is_peak);
  // SVIS-06: ось частоты — факт шага дискретизации; период в тултипе
  // подписан единицей только при известном факте.
  return <div className="flex min-h-0 min-w-0 flex-col"><p className="px-2 text-[10px] font-medium text-neutral-600">{label}</p><div className="min-h-0 flex-1" role="img" aria-label={label}><ResponsiveContainer width="100%" height="100%"><ComposedChart data={data} margin={{ top: 8, right: 10, bottom: 12, left: -15 }}><CartesianGrid strokeDasharray="3 3" stroke="var(--chart-border)" /><XAxis dataKey="frequency" type="number" domain={[0, 0.5]} tick={{ fontSize: 9 }} label={{ value: buildFrequencyAxisTitle(frequencyUnits), position: "insideBottomRight", offset: -6, fontSize: 9 }} /><YAxis tick={{ fontSize: 9 }} width={48} /><Tooltip labelFormatter={(_, payload) => { const point = payload?.[0]?.payload as SpectralPoint | undefined; return point ? buildPeriodTooltipLabel(point.period, periodUnits) : ""; }} /><Line type="monotone" dataKey={dataKey} stroke={color} dot={false} isAnimationActive={false} /><Scatter data={peaks} dataKey={dataKey} fill="var(--status-error)" isAnimationActive={false} /></ComposedChart></ResponsiveContainer></div></div>;
}

function GlobalView({ profile, frequencyUnits, periodUnits }: { profile: PreprocessingSpectralProfile; frequencyUnits: SpUnitsLike | null; periodUnits: SpUnitsLike | null }) {
  // Task 97.4c: grid-rows-1 — без явного шаблона строк auto-ряд «залипает»
  // на пиксельной высоте svg раскрытого состояния (см. DistributionCharts
  // PreprocessingVarianceOverview) и после схлопывания переполняет окно.
  return <div role="img" aria-label="Глобальные FFT и periodogram спектры" className="grid min-h-0 flex-1 grid-cols-2 grid-rows-1 gap-2 px-2 pt-3"><SpectrumChart data={profile.fft} dataKey="amplitude" label="FFT amplitude" color="var(--chart-blue)" frequencyUnits={frequencyUnits} periodUnits={periodUnits} /><SpectrumChart data={profile.periodogram} dataKey="power" label="Hann periodogram" color="var(--chart-violet)" frequencyUnits={frequencyUnits} periodUnits={periodUnits} /></div>;
}

function WelchView({ profile, periodUnits }: { profile: PreprocessingSpectralProfile; periodUnits: SpUnitsLike | null }) {
  // Task 97.4c: grid-rows-1 — аналогично GlobalView (ряд minmax(0,1fr) от
  // контейнера, а не от контента svg раскрытого состояния).
  return <div role="img" aria-label="Welch PSD и частотные диапазоны" className="grid min-h-0 flex-1 grid-cols-[minmax(0,2fr)_minmax(170px,1fr)] grid-rows-1 gap-2 px-3 pt-3"><div className="min-h-0"><ResponsiveContainer width="100%" height="100%"><ComposedChart data={profile.welch} margin={{ top: 8, right: 12, bottom: 12, left: -8 }}><CartesianGrid strokeDasharray="3 3" stroke="var(--chart-border)" /><XAxis dataKey="frequency" type="number" domain={[0, 0.5]} tick={{ fontSize: 9 }} /><YAxis tick={{ fontSize: 9 }} width={52} /><Tooltip labelFormatter={(_, payload) => { const point = payload?.[0]?.payload as SpectralWelchPoint | undefined; return point ? buildPeriodTooltipLabel(point.period, periodUnits) : ""; }} /><Line dataKey="power" name="Median Welch PSD" stroke="var(--chart-cyan)" dot={false} isAnimationActive={false} /></ComposedChart></ResponsiveContainer></div><div className="min-h-0"><ResponsiveContainer width="100%" height="100%"><BarChart data={profile.bands} layout="vertical" margin={{ top: 12, right: 16, bottom: 12, left: 12 }}><CartesianGrid strokeDasharray="3 3" stroke="var(--chart-border)" /><XAxis type="number" domain={[0, 1]} tickFormatter={(value) => `${Math.round(100 * value)}%`} tick={{ fontSize: 9 }} /><YAxis dataKey="label" type="category" width={58} tick={{ fontSize: 9 }} /><Tooltip formatter={(value: number | string) => typeof value === "number" ? percent(value) : value} /><Bar dataKey="power_share" name="Доля мощности" fill="var(--status-success)" isAnimationActive={false} /></BarChart></ResponsiveContainer></div></div>;
}

function WaveletView({ profile }: { profile: PreprocessingSpectralProfile }) {
  const timeIndices = [...new Set(profile.wavelet.map((point) => point.index))];
  const columns = Math.max(1, timeIndices.length);
  return <div role="img" aria-label="CWT скалограмма" className="flex min-h-0 flex-1 flex-col px-4 pt-3"><div className="mb-1 flex justify-between text-[10px] text-neutral-500"><span>Высокие частоты / короткие периоды</span><span>{profile.wavelet_method}</span></div><div className="grid min-h-0 flex-1 overflow-hidden rounded border border-neutral-200" style={{ gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))` }}>{profile.wavelet.map((point) => <span key={`${point.period}-${point.index}`} title={`${point.x}: период ${number(point.period)}, мощность ${number(point.power)}`} style={{ backgroundColor: `rgba(37, 99, 235, ${0.04 + 0.96 * point.normalized_power})`, opacity: point.edge_affected ? 0.5 : 1 }} />)}</div><div className="mt-1 flex justify-between text-[10px] text-neutral-500"><span>Низкие частоты / длинные периоды</span><span>бледные края — edge-affected</span></div><div className="mt-2 flex h-3 overflow-hidden rounded"><span className="flex-1 bg-blue-50" /><span className="flex-1 bg-blue-300" /><span className="flex-1 bg-blue-600" /></div></div>;
}

function PhaseView({ profile }: { profile: PreprocessingSpectralProfile }) {
  if (!profile.phase_profile.length || profile.phase_period === null) return <p role="status" className="flex min-h-0 flex-1 items-center justify-center p-8 text-center text-sm text-neutral-500">Нет периода-кандидата для фазового профиля.</p>;
  return <div role="img" aria-label={`Фазовый профиль периода ${profile.phase_period}`} className="min-h-0 flex-1 px-3 pt-3"><ResponsiveContainer width="100%" height="100%"><ComposedChart data={profile.phase_profile} margin={{ top: 8, right: 16, bottom: 8, left: -8 }}><CartesianGrid strokeDasharray="3 3" stroke="var(--chart-border)" /><XAxis dataKey="phase" type="number" domain={[1, profile.phase_period]} tick={{ fontSize: 10 }} /><YAxis tick={{ fontSize: 10 }} width={52} /><Tooltip /><ReferenceLine y={0} stroke="var(--chart-axis-muted)" /><Line dataKey="upper" name="Верхняя 95%" stroke="var(--chart-axis-muted)" strokeDasharray="4 3" dot={false} isAnimationActive={false} /><Line dataKey="lower" name="Нижняя 95%" stroke="var(--chart-axis-muted)" strokeDasharray="4 3" dot={false} isAnimationActive={false} /><Line dataKey="mean" name="Среднее фазы" stroke="var(--status-success)" strokeWidth={2} isAnimationActive={false} /></ComposedChart></ResponsiveContainer></div>;
}

function CandidatesView({ profile }: { profile: PreprocessingSpectralProfile }) {
  if (!profile.candidates.length) return <p role="status" className="flex min-h-0 flex-1 items-center justify-center p-8 text-center text-sm text-neutral-500">Локальные пики не обнаружены.</p>;
  return <div className="shrink-0 overflow-x-auto"><table aria-label="Спектральные периоды-кандидаты" className="w-full min-w-[860px] text-left text-xs"><thead className="sticky top-0 bg-neutral-50 text-neutral-500"><tr><th className="px-2 py-2">#</th><th className="px-2 py-2 text-right">Период</th><th className="px-2 py-2">Смысл</th><th className="px-2 py-2 text-right">Циклов</th><th className="px-2 py-2 text-right">Power</th><th className="px-2 py-2 text-right">SNR</th><th className="px-2 py-2 text-right">ACF</th><th className="px-2 py-2 text-right">Сила</th><th className="px-2 py-2">Решение</th></tr></thead><tbody>{profile.candidates.map((item) => <tr key={`${item.rank}-${item.period}`} className="border-t border-neutral-100"><td className="px-2 py-2">{item.rank}</td><td className="px-2 py-2 text-right tabular-nums">{number(item.period)}</td><td className="px-2 py-2">{item.calendar_hint ?? (item.harmonic_of ? `гармоника ${number(item.harmonic_of)}` : "—")}</td><td className="px-2 py-2 text-right">{number(item.cycles, 1)}</td><td className="px-2 py-2 text-right">{number(item.power_share, 1)}%</td><td className="px-2 py-2 text-right">{number(item.spectral_snr, 1)}</td><td className="px-2 py-2 text-right">{number(item.autocorrelation)}</td><td className="px-2 py-2 text-right">{number(item.seasonal_strength)}</td><td className={`px-2 py-2 font-medium ${item.confirmed ? "text-green-700" : "text-neutral-500"}`}>{item.confirmed ? "подтверждён" : "кандидат"}</td></tr>)}</tbody></table></div>;
}

interface Props { sourceIdentity?:VisualSourceIdentity|null;
  profile: PreprocessingSpectralProfile | null; loading: boolean; error: string | null; noDataset: boolean;
  /** SVIS-06: единицы признака и факты шага дискретизации из конверта
   * ответа (доверенный слой SVIS-02 / frequency_axis_facts). */
  units?: SpUnitsLike | null;
  frequencyUnits?: SpUnitsLike | null;
  periodUnits?: SpUnitsLike | null;
  /** Параметры compact-запроса контейнера — expanded обязан считать тот же
   * профиль (методология совпадает, §6.4). Не заданы — запрос по умолчанию. */
  parameters?: SpectralParameters | null;
  /** Волна 2 plan_review_charts.md (RCH-2): сумма spectralRefreshKey +
   * datasetVersion контейнера — ТЕМ же сигналом обновления, что профиль
   * остановки (инвариант OUTL-1). В URL не попадает: fingerprint — только
   * компонент ключа кэша раскрытия (§6.3.5), бэкенд не меняется. */
  refreshKey?: number;
}

export function PreprocessingSpectralOverview(props: Props) {
  return (
    <ExpandableChartsProvider>
      <PreprocessingSpectralOverviewInner {...props} />
    </ExpandableChartsProvider>
  );
}

function PreprocessingSpectralOverviewInner({ sourceIdentity, profile, loading, error, noDataset, parameters, refreshKey = 0, units = null, frequencyUnits = null, periodUnits = null }: Props) {
  const [view, setView] = useState<View>("global");
  const { expandedChartId } = useExpandableChartState();
  const exportSectionRef = useRef<HTMLElement>(null);
  // Task 97.3 (§6.3): дозагрузка expanded только для CWT-скалограммы —
  // самой плотной визуализации пилота. Хук до ранних return'ов.
  // Волна 2 plan_review_charts.md (RCH-2): fingerprint = String(refreshKey) —
  // ключ кэша раскрытия обязан включать версию мутации датасета: параметры
  // покрывают ручной пересчёт, но НЕ применение исправления в другой
  // остановке (бывший комментарий «fingerprint не нужен: всё входит в ключ
  // кэша» написан ДО эпохи datasetVersion/PREPR-4 — ключ кэша переживал
  // apply, раскрытие отдавало stale expanded-payload). Плюс глобальная
  // инвалидация: handleApplied контейнера вызывает
  // invalidateChartDetailCache() в единственной точке истины (apply).
  // Регресс 97.4b: эндпоинт возвращает конверт статуса
  // PreprocessingSpectralProfileResponse {mode, status, profile} —
  // разворачиваем .profile, иначе WaveletView читает envelope.wavelet
  // (undefined) и падает на undefined.map → белое поле после дозагрузки.
  const waveletDetail = useChartDetailData<PreprocessingSpectralProfileResponse>({
    path: "/dataset/preprocessing/spectral-profile",
    profileKey: "spectral-wavelet",
    params: {
      column: profile?.column,
      min_cycles: parameters?.minCycles,
      max_candidates: parameters?.maxCandidates,
      wavelet_scales: parameters?.waveletScales,
      welch_segment_length: parameters?.welchSegmentLength ?? null,
    },
    fingerprint: String(refreshKey),
    enabled: expandedChartId === "spectral-wavelet",
  });
  if (loading) return <div role="status" className="flex h-[468px] items-center justify-center rounded-lg bg-brand-light text-sm text-neutral-500">Строим FFT, Welch и CWT…</div>;
  if (error) return <div role="alert" className="flex h-[468px] items-center justify-center rounded-lg bg-red-50 px-8 text-center text-sm text-red-700">{error}</div>;
  if (noDataset) return <div role="status" className="flex h-[468px] items-center justify-center rounded-lg bg-neutral-50 text-sm text-neutral-600">Загрузите датасет для спектрального анализа.</div>;
  if (!profile) return <div role="status" className="flex h-[468px] items-center justify-center rounded-lg bg-neutral-50 text-sm text-neutral-600">Выберите числовой исследуемый признак.</div>;
  if (!profile.applicable) return <div role="status" className="flex h-[468px] items-center justify-center rounded-lg bg-amber-50 px-8 text-center text-sm text-amber-800">{profile.reason ?? "Спектральный анализ неприменим."}</div>;
  return <section ref={exportSectionRef} data-testid="export-chart-container" className={`relative flex h-[468px] min-h-0 flex-col rounded-lg border border-neutral-200 bg-white feed-scroll ${expandedChartId ? "overflow-hidden" : "overflow-y-auto"}`}><div className="shrink-0 border-b border-neutral-100 p-4"><div className="flex items-start justify-between gap-4"><div><h4 className="text-sm font-semibold">Частотная структура «{profile.column}»</h4><p className="mt-1 text-xs text-neutral-500" data-testid="spectral-units-subtitle">{buildUnitsSubtitle(units)} · {profile.order_column ? `Порядок: ${profile.order_column}` : "Порядок строк"}{profile.frequency ? ` · ${profile.frequency}` : ""} · n={profile.n_observations} · Δf={number(profile.frequency_resolution, 5)}</p></div><div className="grid grid-cols-3 gap-2 text-center text-[10px]"><span className="rounded bg-neutral-50 px-2 py-1">P*<strong className="block text-xs">{number(profile.dominant_period)}</strong></span><span className="rounded bg-neutral-50 px-2 py-1">Подтверждено<strong className="block text-xs">{profile.confirmed_periods}</strong></span><span className="rounded bg-neutral-50 px-2 py-1">Entropy<strong className="block text-xs">{number(profile.spectral_entropy)}</strong></span></div></div><PreprocessingTabExport stop="spectral" tab={view} sourceIdentity={view === "wavelet" && waveletDetail.data ? waveletDetail.data.visualIdentity : sourceIdentity} /><div role="tablist" aria-label="Представления спектрального анализа" className="mt-3 flex flex-wrap gap-2">{TABS.map((tab) => <button key={tab.id} role="tab" aria-selected={view === tab.id} onClick={() => setView(tab.id)} className={`rounded-full border px-3 py-1 text-xs ${view === tab.id ? "border-neutral-300 bg-neutral-200 text-neutral-800" : "border-neutral-200 bg-neutral-50 text-neutral-500 hover:bg-neutral-100"}`}>{tab.label}</button>)}</div></div>{view === "global" && <ExpandableChartPanel chartId="spectral-global" title="FFT и периодограмма"><GlobalView profile={profile} frequencyUnits={frequencyUnits} periodUnits={periodUnits} /></ExpandableChartPanel>}{view === "welch" && <ExpandableChartPanel chartId="spectral-welch" title="Welch PSD и диапазоны"><WelchView profile={profile} periodUnits={periodUnits} /></ExpandableChartPanel>}{view === "wavelet" && <ExpandableChartPanel chartId="spectral-wavelet" title="CWT-скалограмма">{waveletDetail.loading && <div aria-hidden="true" className="absolute left-0 right-0 top-0 z-30 h-0.5 animate-pulse bg-brand" />}<WaveletView profile={waveletDetail.data?.profile ?? profile} /></ExpandableChartPanel>}{/* Панель фазы — только при наличии данных, иначе бейдж раскрытия на пустом status-сообщении */}{view === "phase" && (profile.phase_profile.length > 0 && profile.phase_period !== null ? <ExpandableChartPanel chartId="spectral-phase" title="Фазовый профиль"><PhaseView profile={profile} /></ExpandableChartPanel> : <PhaseView profile={profile} />)}{view === "candidates" && <CandidatesView profile={profile} />}<div className="shrink-0 border-t border-neutral-100 px-4 py-3 text-[10px] text-neutral-500"><p>{profile.methodology_note}</p>{profile.warnings.map((warning) => <p key={warning} className="mt-1 text-amber-700">{warning}</p>)}<p className="mt-2">Официальные источники: <a className="text-brand underline" href="https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.periodogram.html" target="_blank" rel="noreferrer">SciPy periodogram</a> · <a className="text-brand underline" href="https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.welch.html" target="_blank" rel="noreferrer">SciPy Welch</a> · <a className="text-brand underline" href="https://pywavelets.readthedocs.io/en/stable/ref/cwt.html" target="_blank" rel="noreferrer">PyWavelets CWT</a> · <a className="text-brand underline" href="https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.lombscargle.html" target="_blank" rel="noreferrer">SciPy Lomb–Scargle</a></p></div></section>;
}
