"use client";

// packages/ui/components/NavigatorDistributionPreview.tsx
//
// Статичная визуализация распределения для окна «Обзор» остановки
// «Визуализация распределения» (id="distribution") секции «Этапы модуля»
// остановки «Загрузка» на странице Навигатор (Task 2026-09-02).
//
// ── Контракт ────────────────────────────────────────────────────────
//   • Визуализация — СТАТИЧНЫЕ графики распределения (точечный/
//     гистограмма/KDE) + бейджи описательной статистики
//     синтетического датасета demo_energy_consumption.csv (колонка
//     consumption_mwh, 300 значений: 5 регионов × 60 месяцев).
//   • Источник данных — детерминированный клиентский генератор
//     `getDemoEnergyDistributionData()` (переиспользует
//     generateEnergyConsumption, mulberry32 seed 20260820). Тот же seed,
//     что у демо-датасета «Энергопотребление по регионам» во вкладке
//     «Загрузка».
//   • Визуализация закреплена СТАТИЧНО как пример — НЕ зависит от
//     useAppShell, activeDataset, fetch, сети, сессии. Даже если
//     пользователь удалил датасет, графики и бейджи остаются на месте.
//
// ── SVIS-05 (upgrade_science_visual.md §6 SVIS-05) ──────────────────
//   «Демо используют те же presenters, маркируются как демо»: те же
//   DistributionCharts, что на экране «Загрузка», обёрнуты в общий
//   FigureFrame SVIS-04 (колонтитул §5.4 один раз на форму) с ОТДЕЛЬНОЙ
//   демо-меткой demoLabel (§5.4: Static demo сохраняет отдельную
//   демо-маркировку). Прежний запрет бейджа снят ЯВНЫМ решением задачи
//   SVIS-05: демо обязаны быть маркированы, синтетика не выдаётся за
//   результат исследования; demo-export остаётся закрытым (SC_V025).
//   Единицы демо-producer'ом не переданы — честная причина
//   producer_not_reported (закрытый набор SVIS-01).
//
// ── Раскладка (1:1 с экраном «Загрузка», TsAnalysisUpload SVIS-05) ──
//   FigureFrame (демо-метка + caption честного demo-источника)
//   └─ grid grid-cols-1 md:grid-cols-3 gap-4 из FigureSection:
//      Точечный график / Гистограмма / KDE (плотность)
//   └─ параграф «Тип распределения: <hint>»
//   └─ grid grid-cols-2 md:grid-cols-4 gap-3 — 8 Metric-бейджей
//
// ── a11y ────────────────────────────────────────────────────────────
//   Корень — figure с aria-label (демо-форма); графики — секции с
//   заголовками для скринридера (тот же presenter, что на экране).

import { useMemo } from "react";
import {
  ScatterDistributionChart,
  HistogramDistributionChart,
  KdeDistributionChart,
  SamplingBadge,
} from "./DistributionCharts";
import { FigureFrame, FigureSection } from "./scientific/FigureFrame";
import { buildDatasetSourceCaption, buildUnitsSubtitle } from "../lib/scientificUploadSource";
import { Metric } from "./Metric";
import { getDemoEnergyDistributionData } from "../lib/demoDatasets";

// ── Константы контракта (экспортированы для тестов) ──────────────────

export const NAVIGATOR_DISTRIBUTION_DATASET_FILE = "demo_energy_consumption.csv";
export const NAVIGATOR_DISTRIBUTION_FEATURE = "consumption_mwh";

// ── Эвристика «тип распределения» — упрощённая, основана на skewness ──
//
// Бэкенд (apps/api/...) строит distribution_hint из skewness/kurtosis, но
// для статичного примера достаточно простой эвристики:
//   |skew| < 0.5  → «Симметричное (близко к нормальному)»
//   skew ≥ 0.5   → «Правосторонняя асимметрия (длинный хвост справа)»
//   skew ≤ -0.5  → «Левосторонняя асимметрия (длинный хвост слева)»
//
// Те же пороги 0.5 — общепринятая практика интерпретации skewness
// (Bulmer 1979), не выдуманы.

function distributionHint(skewness: number | null): string {
  if (skewness === null) return "Недостаточно данных";
  if (Math.abs(skewness) < 0.5) return "Симметричное (близко к нормальному)";
  if (skewness >= 0.5) return "Правосторонняя асимметрия (длинный хвост справа)";
  return "Левосторонняя асимметрия (длинный хвост слева)";
}

// ── Форматирование чисел для Metric-бейджей ─────────────────────────
//
// ru-RU, максимум 2 знака после запятой — тот же формат, что
// TsAnalysisUpload.tsx::fmtStat. Для null → "—" (бэкенд так же
// сериализует NaN в null для коротких рядов).

function fmtStat(v: number | null): string {
  if (v === null || !Number.isFinite(v)) return "—";
  return v.toLocaleString("ru-RU", { maximumFractionDigits: 2 });
}

// Демо-producer (клиентский генератор) единицы не передаёт — честная
// причина закрытого набора SVIS-01 (единицы НЕ выводятся из значений).
const DEMO_UNITS_NOT_REPORTED = { value: null, reason: "producer_not_reported" } as const;

const DEMO_LABEL = "Демо-данные (синтетический пример)";

// ── Компонент ──────────────────────────────────────────────────────

export function NavigatorDistributionPreview() {
  // Данные детерминированы и не зависят от внешнего состояния —
  // useMemo страхует от повторной генерации при ре-рендерах родителя.
  const { distribution, stats } = useMemo(
    () => getDemoEnergyDistributionData(),
    []
  );

  return (
    <FigureFrame
      title={`Распределение признака «${NAVIGATOR_DISTRIBUTION_FEATURE}»`}
      subtitle={buildUnitsSubtitle(NAVIGATOR_DISTRIBUTION_FEATURE, DEMO_UNITS_NOT_REPORTED)}
      caption={buildDatasetSourceCaption({
        name: NAVIGATOR_DISTRIBUTION_DATASET_FILE,
        source_kind: "demo",
        source_description: "",
      })}
      demoLabel={DEMO_LABEL}
      ariaLabel={`Демо: распределение признака ${NAVIGATOR_DISTRIBUTION_FEATURE} синтетического датасета ${NAVIGATOR_DISTRIBUTION_DATASET_FILE} (не результат исследования)`}
      testId="figure-demo-distribution"
    >
      {/* 3 графика распределения в сетке 3 колонок — ТОТ ЖЕ presenter и
          та же раскладка FigureSection, что на экране «Загрузка» (SVIS-05). */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
        <FigureSection testId="figure-demo-section-scatter" title="Точечный график">
          <ScatterDistributionChart data={distribution} />
          <SamplingBadge data={distribution} />
        </FigureSection>
        <FigureSection testId="figure-demo-section-histogram" title="Гистограмма">
          <HistogramDistributionChart data={distribution} />
        </FigureSection>
        <FigureSection testId="figure-demo-section-kde" title="KDE (плотность)">
          <KdeDistributionChart data={distribution} />
        </FigureSection>
      </div>

      {/* Параграф «Тип распределения» — ТОТ ЖЕ, что на экране «Загрузка». */}
      <p className="text-sm mb-3">
        <span className="text-neutral-500">Тип распределения: </span>
        <strong className="text-neutral-900">
          {distributionHint(stats.skewness)}
        </strong>
      </p>

      {/* 8 Metric-бейджей в сетке 4 колонки — ТОТ ЖЕ лейблы и тот же fmtStat. */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <Metric label="Mean (среднее)" value={fmtStat(stats.mean)} />
        <Metric label="Median (медиана)" value={fmtStat(stats.median)} />
        <Metric label="Std (стандартное отклонение)" value={fmtStat(stats.std)} />
        <Metric label="Skewness (асимметрия)" value={fmtStat(stats.skewness)} />
        <Metric label="Kurtosis (эксцесс)" value={fmtStat(stats.kurtosis)} />
        <Metric label="Q1 (1 квартиль)" value={fmtStat(stats.q1)} />
        <Metric label="Q3 (3 квартиль)" value={fmtStat(stats.q3)} />
        <Metric label="IQR (межквартильный размах)" value={fmtStat(stats.iqr)} />
      </div>
    </FigureFrame>
  );
}
