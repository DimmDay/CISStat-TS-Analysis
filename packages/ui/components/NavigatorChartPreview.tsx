"use client";

// packages/ui/components/NavigatorChartPreview.tsx
//
// Статичный линейный график для окна «Обзор» остановки «График»
// (id="chart") секции «Этапы модуля» остановки «Загрузка» на странице
// Навигатор (Task 2026-08-29).
//
// ── Контракт ────────────────────────────────────────────────────────
//   • Источник данных — детерминированный синтетический датасет
//     demo_finance_ohlcv.csv (id="finance_ohlcv" в DEMO_DATASETS,
//     генератор generateFinanceOhlcv, mulberry32 seed 20260821,
//     500 торговых дней, без выходных).
//   • Признак: volume (5-я колонка CSV).
//   • График СТАТИЧНЫЙ: isAnimationActive={false}, нет загрузочного
//     состояния, нет «нет данных» — всегда готовый график.
//   • Отображается ПРИ ЛЮБЫХ УСЛОВИЯХ — НЕ зависит от useAppShell,
//     activeDataset, fetch, сети, сессии. Даже если пользователь удалил
//     датасет, график остаётся на месте (это и есть требование тимлида).
//
// ── SVIS-05 (upgrade_science_visual.md §6 SVIS-05) ──────────────────
//   «Демо используют те же presenters, маркируются как демо; их не
//   регистрировать результатами исследования и не открывать новый
//   demo-export без отдельного решения»:
//   • presenter — ТОТ ЖЕ TimeSeriesLineChart, что на экране «Загрузка»
//     (числовая UTC-ось SVIS-03, честные counts SVIS-03/05), обёрнут
//     в общий FigureFrame SVIS-04 (дословный колонтитул §5.4);
//   • ОТДЕЛЬНАЯ демо-маркировка demoLabel («Static demo сохраняет
//     отдельную демо-маркировку», §5.4) — синтетика не выдаётся за
//     результат исследования;
//   • caption — честный источник "demo" (закрытый набор SVIS-02);
//     единицы демо-producer'ом не переданы — честная причина
//     producer_not_reported (закрытый набор SVIS-01), не выдумка;
//   • demo-export остаётся закрытым (SC_V025 реестра сцен,
//     VisualExportOutOfScope): кнопок экспорта в демо нет.
//
// ── a11y ────────────────────────────────────────────────────────────
//   • Корень — figure с aria-label (датасет, признак, число точек);
//     прежний role="img" снят SVIS-05: это больше не «одно изображение»,
//     а научная форма с текстовым содержимым (колонтитул/counts/подписи),
//     читаемым скринридером по частям.

import { useMemo } from "react";
import {
  buildDatasetSourceCaption,
  buildUnitsSubtitle,
} from "../lib/scientificUploadSource";
import { FigureFrame } from "./scientific/FigureFrame";
import {
  TimeSeriesLineChart,
  parseIsoAsUtcMs,
  type TimeSeriesChartData,
} from "./TimeSeriesLineChart";
import { getDemoFinanceOhlcvVolumeSeries } from "../lib/demoDatasets";

// ── Константы контракта ─────────────────────────────────────────────
//
// Экспортированы, чтобы тесты и (потенциально) другие превью-компоненты
// Навигатора могли опираться на те же строки, что и реализация, без
// дублирования литералов.

export const NAVIGATOR_CHART_PREVIEW_DATASET_ID = "demo_finance_ohlcv";
export const NAVIGATOR_CHART_PREVIEW_DATASET_FILE = "demo_finance_ohlcv.csv";
export const NAVIGATOR_CHART_PREVIEW_FEATURE = "volume";

// Демо-producer (клиентский генератор) единицы не передаёт — честная
// причина закрытого набора SVIS-01, единицы НЕ выводятся из значений.
const DEMO_UNITS_NOT_REPORTED = { value: null, reason: "producer_not_reported" } as const;

const DEMO_LABEL = "Демо-данные (синтетический пример)";

// ── Компонент ───────────────────────────────────────────────────────

export function NavigatorChartPreview() {
  // Данные детерминированы и не зависят от внешнего состояния —
  // useMemo страхует от повторной генерации 500 точек при ре-рендерах
  // родителя (TsAnalysisNavigator ре-рендерится при клике по item-карточкам
  // и при изменении activeStopId/activeItemId).
  const points = useMemo(() => getDemoFinanceOhlcvVolumeSeries(), []);

  // Пустой ряд возможен только при структурных изменениях demoDatasets.ts
  // (например, переименовании колонки volume). Граaceful degradation:
  // показываем понятную заглушку вместо падения страницы Навигатор.
  const isEmpty = points.length === 0;

  // SVIS-05: тот же wire-формат, что у экранного источника «Загрузки»
  // (TimeSeriesChartData); t — числовая UTC-ось SVIS-03 (детерминированный
  // канон ISO-без-суффикса-как-UTC).
  const chartData: TimeSeriesChartData | null = isEmpty
    ? null
    : {
        column: NAVIGATOR_CHART_PREVIEW_FEATURE,
        date_column: "date",
        points: points.map((p) => ({ x: p.date, t: parseIsoAsUtcMs(p.date), y: p.volume })),
        sampled: false,
        sampling_method: null,
        original_count: points.length,
        was_resorted: false,
        units: DEMO_UNITS_NOT_REPORTED,
      };

  const ariaLabel =
    `Демо: линейный график признака ${NAVIGATOR_CHART_PREVIEW_FEATURE} ` +
    `синтетического датасета ${NAVIGATOR_CHART_PREVIEW_DATASET_FILE}, ` +
    `${points.length} точек (не результат исследования)`;

  return (
    <FigureFrame
      title={`Ряд признака «${NAVIGATOR_CHART_PREVIEW_FEATURE}»`}
      subtitle={buildUnitsSubtitle(NAVIGATOR_CHART_PREVIEW_FEATURE, DEMO_UNITS_NOT_REPORTED)}
      caption={buildDatasetSourceCaption({
        name: NAVIGATOR_CHART_PREVIEW_DATASET_FILE,
        source_kind: "demo",
        source_description: "",
      })}
      demoLabel={DEMO_LABEL}
      ariaLabel={ariaLabel}
      testId="figure-demo-chart"
    >
      {/* График / заглушка — тот же presenter, что на экране «Загрузка» */}
      {chartData ? (
        <TimeSeriesLineChart data={chartData} loading={false} />
      ) : (
        <div className="h-[280px] rounded-lg bg-brand-light flex items-center justify-center text-sm text-neutral-500 px-8 text-center">
          Демо-датасет временно недоступен
        </div>
      )}
    </FigureFrame>
  );
}
