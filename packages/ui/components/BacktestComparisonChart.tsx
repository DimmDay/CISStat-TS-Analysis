"use client";

// packages/ui/components/BacktestComparisonChart.tsx
//
// Реальный график сравнения результатов бэктеста -- вкладка
// «Моделирование», центральная колонка, после сводки метрик пула
// кандидатов. Второе подключение Recharts на платформе после
// DistributionCharts.tsx (Загрузка) -- по решению тимлида 2026-08-14:
// "Прогнозирование/Кандидаты в Моделировании — реальные данные уже
// есть, графика нет. Добавить сразу (быстро, честно, как Upload)".
//
// Данные -- НЕ новый API-запрос: тот же backtestResults (Record<model_id,
// BacktestResponse>), который TsAnalysisModeling.tsx уже накапливает при
// каждом клике «Запустить бэктест» (см. runBacktest). График появляется
// только когда есть хотя бы один реальный результат -- не мок.
//
// SVIS-08 (upgrade_science_visual.md §6): направление «лучше» -- явная
// строка из факта метрики; условия сопоставимости пула (цель/горизонт/
// folds/шкала/cohort) -- из фактических полей; выбор лучшей НЕ
// кодируется цветом (все столбцы одной палитры, порядок выражает
// сортировку текстом); полные названия моделей -- постоянно, в
// сопроводительной таблице; неопределённая метрика -- честная «—» с
// причиной, не 0.
//
// Палитра -- та же brand из tailwind-preset.ts, что и в
// DistributionCharts.tsx (см. её докстринг).

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { BacktestResponse } from "../lib/modeling";
import {
  comparisonConditionsLines,
  comparisonSortNote,
  metricDirectionNote,
} from "../lib/scientificModelingSource";
// PGV-12: «Скачать PNG» сравнения бэктестов (recharts -- сериализация
// СВОЕГО chart-узла; freeze -- sweep modeling_artifacts, AC06).
import { VisualExportChartScope } from "./VisualExportButton";

const BRAND = "var(--chart-brand)";
const AXIS_TICK_STYLE = { fontSize: 11, fill: "var(--chart-axis-text)" };

interface BacktestChartRow {
  model_id: string;
  model_name: string;
  mase_score: number | null;
  mae: number;
  rmse: number;
  mape: number | null;
  mase: number | null;
  data_source: string | null | undefined;
}

const COMPANION_COLUMNS: Array<{ key: keyof BacktestChartRow; label: string }> = [
  { key: "mae", label: "MAE" },
  { key: "rmse", label: "RMSE" },
  { key: "mape", label: "MAPE, %" },
  { key: "mase", label: "MASE" },
];

function formatMetric(value: number | null | undefined): string | null {
  if (value == null || !Number.isFinite(Number(value))) return null;
  return Number(value).toFixed(3);
}

export function BacktestComparisonChart({
  backtestResults,
}: {
  backtestResults: Record<string, BacktestResponse>;
}) {
  const entries = Object.values(backtestResults);

  if (entries.length === 0) {
    return (
      <div className="h-[180px] border border-neutral-200 rounded flex items-center justify-center text-xs text-neutral-500 bg-neutral-50">
        Запустите бэктест хотя бы для одной модели, чтобы увидеть сравнение
      </div>
    );
  }

  const rows: BacktestChartRow[] = entries
    .map((bt) => ({
      model_id: bt.model_id,
      model_name: bt.model_name,
      mase_score: bt.metrics.mase != null ? Number(bt.metrics.mase) : null,
      mae: bt.metrics.mae,
      rmse: bt.metrics.rmse,
      mape: bt.metrics.mape,
      mase: bt.metrics.mase,
      data_source: bt.data_source,
    }))
    // Ниже = лучше -- сортировка по возрастанию ошибки, лучшая модель
    // первая; модели без MASE -- в конце (сортировка выражена ТЕКСТОМ
    // под графиком, не цветом).
    .sort((a, b) => {
      if (a.mase_score == null && b.mase_score == null) return 0;
      if (a.mase_score == null) return 1;
      if (b.mase_score == null) return -1;
      return a.mase_score - b.mase_score;
    });

  const chartRows = rows.filter(
    (row): row is BacktestChartRow & { mase_score: number } => row.mase_score != null,
  ) as Array<BacktestChartRow & { mase_score: number }>;

  if (chartRows.length === 0) {
    return <div className="h-[180px] border border-neutral-200 rounded flex items-center justify-center text-xs text-neutral-500 bg-neutral-50">MASE не определена для выполненных бэктестов</div>;
  }

  const sortNote = comparisonSortNote("mase");
  // Условия сопоставимости -- из фактических полей пула (SVIS-08);
  // legacy-ответы без полей -- честное «не заявлено».
  const conditionLines = comparisonConditionsLines(
    entries as unknown as Array<Record<string, unknown>>,
  );
  const directionNote = metricDirectionNote("mase");

  return (
    <VisualExportChartScope key={entries[0]?.visualIdentity?.result_ref ?? "pending"} viewId="modeling.backtest.comparison" label="сравнение бэктестов" selection={{modeling_tab:"metrics"}} sourceIdentity={entries[0]?.visualIdentity} captureIdentity={false} disabled={!entries[0]?.visualIdentity || entries.some(e=>e.visualIdentity?.result_ref!==entries[0]?.visualIdentity?.result_ref)}>
    <div>
      <div className="h-[180px] border border-neutral-200 rounded bg-white px-1 pt-2 pb-1">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartRows} margin={{ top: 4, right: 8, bottom: 0, left: -20 }}>
            <CartesianGrid stroke="var(--chart-grid)" vertical={false} />
            <XAxis
              dataKey="model_name"
              tick={AXIS_TICK_STYLE}
              tickFormatter={(name: string) =>
                name.length > 14 ? `${name.slice(0, 13)}…` : name
              }
              interval={0}
            />
            <YAxis tick={AXIS_TICK_STYLE} width={38} domain={[0, "auto"]} />
            <Tooltip
              formatter={(value: number, name: string) => {
                if (name === "mase_score") return [`${value.toFixed(3)}`, `OOF MASE (${directionNote ?? "направление не названо"})`];
                return [value, name];
              }}
              labelFormatter={(label: string) => label}
              content={({ active, payload }) => {
                if (!active || !payload?.length) return null;
                const row = payload[0].payload as BacktestChartRow & { mase_score: number };
                return (
                  <div className="rounded border border-neutral-200 bg-white px-2 py-1.5 text-[11px] shadow-sm">
                    <p className="font-semibold text-neutral-800 mb-1">{row.model_name}</p>
                    <p className="text-neutral-600">
                      OOF MASE: <span className="font-mono font-semibold">{row.mase_score.toFixed(3)}</span>{" "}
                      <span className="text-neutral-400">({directionNote ?? "направление не названо"})</span>
                    </p>
                    <p className="text-neutral-500 mt-0.5">
                      MAE {row.mae?.toFixed(2)} · RMSE {row.rmse?.toFixed(2)} · MAPE {row.mape != null && Number.isFinite(row.mape) ? `${row.mape.toFixed(1)}%` : "— (не определена)"} · MASE{" "}
                      {row.mase != null ? row.mase.toFixed(2) : "— (не определена)"}
                    </p>
                    {row.data_source && (
                      <p className="text-[10px] text-neutral-400 mt-0.5">
                        {row.data_source === "session" ? "Реальные данные" : "Синтетический ряд"}
                      </p>
                    )}
                  </div>
                );
              }}
            />
            {/* SVIS-08: выбор лучшей НЕ кодируется цветом -- все столбцы
                одной палитры; порядок (по возрастанию MASE) и текст под
                графиком несут сортировку. */}
            <Bar dataKey="mase_score" fill={BRAND} radius={[2, 2, 0, 0]} isAnimationActive={false} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <p className="text-[11px] text-neutral-500 mt-1.5" data-testid="comparison-sort-note">
        {sortNote ?? "Сортировка: направление не названо"}
        {" · лучшая — первая по порядку "}
        {`из ${rows.length} протестированных (цветом не кодируется)`}
      </p>
      <p className="text-[11px] text-neutral-500 mt-1" data-testid="comparison-conditions">
        {conditionLines.join(" · ") || "Условия сопоставимости: не заявлены (legacy-ответ)"}
      </p>

      {/* SVIS-08: сопроводительная таблица -- полные названия моделей
          доступны постоянно (не только в tooltip оси), все метрики пула
          с честными отсутствиями. */}
      <div className="mt-2 overflow-x-auto">
        <table className="w-full text-[11px] border border-neutral-200 rounded" data-testid="comparison-names-table">
          <thead>
            <tr className="text-left text-neutral-500 bg-neutral-50">
              <th className="px-2 py-1 font-medium">Модель</th>
              {COMPANION_COLUMNS.map((column) => {
                const direction = metricDirectionNote(column.key as string);
                return (
                  <th key={column.key} className="px-2 py-1 font-medium">
                    {column.label}
                    {direction ? ` (${direction})` : ""}
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.model_id} className="border-t border-neutral-100">
                <td className="px-2 py-1 font-medium text-neutral-700">{row.model_name}</td>
                {COMPANION_COLUMNS.map((column) => {
                  const value = row[column.key] as number | null | undefined;
                  const formatted = formatMetric(value);
                  if (formatted === null) {
                    return (
                      <td
                        key={column.key}
                        className="px-2 py-1 font-mono text-neutral-400"
                        data-testid="metric-missing"
                        title={`${column.label} не определена для этой модели (не 0)`}
                      >
                        —
                      </td>
                    );
                  }
                  return (
                    <td key={column.key} className="px-2 py-1 font-mono text-neutral-700">
                      {formatted}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
    </VisualExportChartScope>
  );
}
