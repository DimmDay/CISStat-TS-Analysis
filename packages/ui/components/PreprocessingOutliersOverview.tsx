"use client";
import { apiFetch } from "../lib/browserTransport";

import { useEffect, useState } from "react";
import { sessionApiUrl } from "../lib/apiClient";
import { OutlierLineChart, OutlierHistogramChart, OutlierDensityChart, OutlierBoxplotChart } from "./PreprocessingOutliersVisualizations";
// Task 97.4 (Этап 4, spec_max_graf_fix.md §8): тиражирование раскрытия
// графиков. Корень Обзора: relative всегда (правка A), overflow переключается
// по expandedChartId (правка C); чарт-блоки из PreprocessingOutliersVisualizations
// обёрнуты в ExpandableChartPanel на уровне ИСПОЛЬЗОВАНИЯ (§7.2), таблица
// колонок — без панели. detail_level не заказан (Этап 5 опционален) —
// раскрытие чисто визуальное.
import { ExpandableChartPanel } from "./ExpandableChartPanel";
import { ExpandableChartsProvider } from "./ExpandableChartsProvider";
import { useExpandableChartState } from "../hooks/useExpandableChart";

import {PreprocessingTabExport,usePreprocessingTabIdentity} from "./PreprocessingTabExport";
import {readPreprocessingResponse,type PreprocessingResponseIdentity} from "../lib/preprocessingScenes";
export interface OutlierBounds {
  lower: number;
  upper: number;
}

export interface OutlierProfileItem {
  column: string;
  sample_size: number;
  outlier_count: number;
  outlier_pct: number | null;
  recommended_method: "iqr" | "zscore" | "mad" | "percentile";
  bounds: OutlierBounds | null;
  outlier_examples: number[];
  insufficient_sample: boolean;
}

export interface OutlierProfileResponse extends PreprocessingResponseIdentity {
  rule_source: "system" | "not_applicable";
  mode: "auto" | "enabled" | "disabled";
  status: "done" | "warning" | "pending" | "skipped";
  status_reason: "not_required" | "disabled" | null;
  method: "iqr" | "zscore" | "mad" | "percentile";
  total_rows: number;
  total_numeric_columns: number;
  total_outliers: number;
  outlier_rate_pct: number | null;
  affected_columns: string[];
  columns: OutlierProfileItem[];
  // spec_status_original_series.md, задача A (PROGR-24-ORIGIN-A):
  // информационный профиль по производным колонкам -- ВНЕ статуса.
  // Носитель нейтральной плашки Обзора (задача B). None = производных
  // нет или старый API -- канал просто не рендерится.
  derived_summary?: DerivedOutlierSummary | null;
}

// spec_status_original_series.md, задача A: зеркало бэкенд-схемы
// DerivedOutlierSummaryOut (apps/api/schemas.py). Всплески разностного
// ряда отвечают на другой статистический вопрос («аномально ли
// ПРИРАЩЕНИЕ?») и не окрашивают остановку «Выбросы» исходного ряда.
export interface DerivedOutlierSummary {
  total_columns: number;
  total_numeric_columns: number;
  total_outliers: number;
  affected_columns: string[];
  columns: OutlierProfileItem[];
}

// Русская плюрализация для плашки спеки: 1 всплеск / 2–4 всплеска /
// 5+ всплесков (с исключениями 11–14).
export function spikesLabel(n: number): string {
  const mod10 = n % 10;
  const mod100 = n % 100;
  if (mod10 === 1 && mod100 !== 11) return `${n} всплеск`;
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return `${n} всплеска`;
  return `${n} всплесков`;
}

const METHOD_LABEL: Record<OutlierProfileItem["recommended_method"], string> = {
  iqr: "IQR (межквартильный размах)",
  zscore: "Z-score",
  mad: "Modified Z-score (MAD)",
  percentile: "Процентильный",
};

async function responseDetail(response: Response) {
  try {
    const body = await response.json();
    if (typeof body?.detail === "string") return body.detail;
  } catch {
    // Нейтральная ошибка ниже покрывает ответ без JSON.
  }
  return `Не удалось загрузить профиль выбросов (HTTP ${response.status})`;
}

const pctLabel = (value: number | null) => (value === null ? "—" : `${value.toFixed(1)}%`);

type OutliersView = "table" | "line" | "histogram" | "density" | "boxplot";
// Task w/n-3: переключатели представлений — эталонный бейдж-паттерн
// «Генерации признаков» (PreprocessingFeatureEngineeringOverview): серые
// pill-бейджи с рамкой, усиление фона при наведении; tablist живёт внутри
// шапки Обзора (mt-3 flex flex-wrap gap-2), семантика role="tab" +
// aria-selected. Единый паттерн для всех остановок «Предобработки».
const TABS: Array<{ id: OutliersView; label: string }> = [
  { id: "table", label: "Таблица" },
  { id: "line", label: "Линейный" },
  { id: "histogram", label: "Гистограмма" },
  { id: "density", label: "Плотность" },
  { id: "boxplot", label: "Boxplot" },
];

export function PreprocessingOutliersOverview({
  refreshKey = 0,
  method = "iqr",
  column = null,
}: {
  refreshKey?: number;
  method?: OutlierProfileItem["recommended_method"];
  /** Глобальный «Исследуемый признак» (useTargetColumn) -- та же колонка,
      что выбрана селектором вверху страницы «Предобработка». Используется
      только вкладками-графиками (Линейный/Гистограмма/Плотность/Boxplot);
      вкладка «Таблица» по-прежнему показывает профиль по ВСЕМ числовым
      колонкам сразу, как и раньше. */
  column?: string | null;
}) {
  return (
    <ExpandableChartsProvider>
      <PreprocessingOutliersOverviewInner refreshKey={refreshKey} method={method} column={column} />
    </ExpandableChartsProvider>
  );
}

function PreprocessingOutliersOverviewInner({
  refreshKey = 0,
  method = "iqr",
  column = null,
}: {
  refreshKey?: number;
  method?: OutlierProfileItem["recommended_method"];
  column?: string | null;
}) {
  const [profile, setProfile] = useState<OutlierProfileResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeView, setActiveView] = useState<OutliersView>("table");
  const { expandedChartId } = useExpandableChartState();
  const tabSource=usePreprocessingTabIdentity(`${activeView}:${refreshKey}:${column}:${method}`);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    void (async () => {
      try {
        const response = await apiFetch(
          sessionApiUrl(`/dataset/outlier-profile?method=${method}`),
          { credentials: "include" }
        );
        if (!response.ok) throw new Error(await responseDetail(response));
        const data: OutlierProfileResponse = await readPreprocessingResponse(response);
        if (active) setProfile(data);
      } catch (caught) {
        if (active) setError(caught instanceof Error ? caught.message : "Не удалось загрузить профиль выбросов");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => { active = false; };
  }, [refreshKey, method]);

  if (loading) {
    return <div className="flex h-[468px] items-center justify-center rounded-lg bg-brand-light text-sm text-neutral-500">Загрузка профиля выбросов…</div>;
  }
  if (error) {
    return <div role="alert" className="flex h-[468px] items-center justify-center rounded-lg bg-red-50 px-8 text-center text-sm text-red-700">{error}</div>;
  }
  if (!profile || profile.columns.length === 0) {
    return (
      <div className="flex h-[468px] items-center justify-center rounded-lg bg-brand-light px-8 text-center text-sm text-neutral-600">
        В активном датасете нет числовых колонок — проверка выбросов неприменима.
      </div>
    );
  }
  if (profile.status === "skipped") {
    return (
      <div role="status" className="flex h-[468px] items-center justify-center rounded-lg bg-neutral-50 px-8 text-center text-sm text-neutral-600">
        {profile.status_reason === "disabled"
          ? "Остановка «Выбросы» отключена аналитиком и не участвует в прогрессе."
          : "Проверка выбросов не требуется для этого датасета."}
      </div>
    );
  }

  return (
    <section className={`relative flex h-[468px] min-h-0 flex-col rounded-lg border border-neutral-200 bg-white feed-scroll ${expandedChartId ? "overflow-hidden" : "overflow-y-auto"}`}>
      <div className="shrink-0 border-b border-neutral-100 p-4">
        <div className="flex items-center justify-between gap-3">
          <h4 className="text-sm font-semibold text-neutral-800">Выбросы по числовым колонкам</h4>
          <PreprocessingTabExport stop="outliers" tab={activeView} sourceIdentity={activeView === "table" ? profile?.visualIdentity : tabSource.sourceIdentity} />
          <span className="text-xs text-neutral-400">{profile.columns.length} числовых колонок · метод: {METHOD_LABEL[profile.method]}</span>
        </div>
        <div className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-xs text-neutral-600">
          <span>Выбросов всего — {profile.total_outliers} ({pctLabel(profile.outlier_rate_pct)})</span>
          {profile.affected_columns.length > 0 && (
            <span>Затронутые колонки — {profile.affected_columns.join(", ")}</span>
          )}
        </div>
        {/* spec_status_original_series.md, задача B (п.1): нейтральная
            плашка о всплесках на производных колонках. Информативно,
            статус НЕ меняет: серый фон (не amber/red), вне свёртки
            «любой warning окрашивает стадию» (§12 п.10) -- окрашивание
            остановки делает сервер по канонической области (задача A).
            Живёт в шапке Обзора -- видна во всех вкладках-представлениях. */}
        {profile.derived_summary && profile.derived_summary.total_outliers > 0 && (
          <p role="note" className="mt-2 rounded border border-neutral-200 bg-neutral-50 px-2 py-1.5 text-xs text-neutral-600">
            На производных колонках: {spikesLabel(profile.derived_summary.total_outliers)} (информативно, статус не меняет)
            {profile.derived_summary.affected_columns.length > 0 &&
              ` — колонки: ${profile.derived_summary.affected_columns.join(", ")}`}
          </p>
        )}
        <div role="tablist" aria-label="Представления проверки выбросов" className="mt-3 flex flex-wrap gap-2">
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

      {activeView !== "table" && (
        <p className="shrink-0 border-b border-neutral-100 px-4 py-2 text-xs text-neutral-500">
          Признак: <span className="font-medium text-neutral-700">{column ?? "не выбран"}</span> — переключается общим селектором «Исследуемый признак» вверху страницы.
        </p>
      )}

      {activeView === "table" && (
        <div className="shrink-0 overflow-x-auto">
          <table aria-label="Выбросы по числовым колонкам" className="w-full min-w-[760px] text-left text-xs">
            <thead className="sticky top-0 bg-neutral-50 text-neutral-500">
              <tr>
                <th className="px-3 py-2">Колонка</th>
                <th className="px-3 py-2 text-right">Выбросов</th>
                <th className="px-3 py-2">Границы метода</th>
                <th className="px-3 py-2">Статус</th>
                <th className="px-3 py-2">Рекомендованный метод</th>
              </tr>
            </thead>
            <tbody>
              {profile.columns.map((item) => (
                <tr key={item.column} className="border-t border-neutral-100 text-neutral-700">
                  <td className="px-3 py-2">
                    <span className="block font-medium text-neutral-800">{item.column}</span>
                    {item.outlier_examples.length > 0 && (
                      <span className="block max-w-[220px] truncate text-[11px] text-neutral-400">
                        Строки: {item.outlier_examples.join(", ")}
                      </span>
                    )}
                    {item.insufficient_sample && (
                      <span className="block text-[11px] text-amber-700">Недостаточно наблюдений (&lt;10)</span>
                    )}
                  </td>
                  <td className="px-3 py-2 text-right font-mono">{item.outlier_count} ({pctLabel(item.outlier_pct)})</td>
                  <td className="px-3 py-2 text-neutral-600">
                    {item.bounds ? `${item.bounds.lower.toFixed(2)} … ${item.bounds.upper.toFixed(2)}` : "—"}
                  </td>
                  <td className="px-3 py-2">
                    <span className={`rounded px-2 py-1 font-medium ${item.outlier_count > 0 ? "bg-amber-50 text-amber-700" : "bg-green-50 text-green-700"}`}>
                      {item.outlier_count > 0 ? "Найдены проблемы" : "Пройдено"}
                    </span>
                  </td>
                  <td className="px-3 py-2 text-neutral-600">{METHOD_LABEL[item.recommended_method]}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {activeView === "line" && <ExpandableChartPanel chartId="outliers-line" title="Ряд с границами выбросов"><OutlierLineChart onExportIdentity={tabSource.onExportIdentity} column={column} method={method} refreshKey={refreshKey} /></ExpandableChartPanel>}
      {activeView === "histogram" && <ExpandableChartPanel chartId="outliers-histogram" title="Гистограмма с границами"><OutlierHistogramChart onExportIdentity={tabSource.onExportIdentity} column={column} method={method} refreshKey={refreshKey} /></ExpandableChartPanel>}
      {activeView === "density" && <ExpandableChartPanel chartId="outliers-density" title="Плотность с границами"><OutlierDensityChart onExportIdentity={tabSource.onExportIdentity} column={column} refreshKey={refreshKey} /></ExpandableChartPanel>}
      {activeView === "boxplot" && <ExpandableChartPanel chartId="outliers-boxplot" title="Boxplot выбросов"><OutlierBoxplotChart onExportIdentity={tabSource.onExportIdentity} column={column} method={method} refreshKey={refreshKey} /></ExpandableChartPanel>}
    </section>
  );
}
