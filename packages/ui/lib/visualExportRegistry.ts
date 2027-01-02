// packages/ui/lib/visualExportRegistry.ts
//
// PGV-00 — machine-readable реестр научных render-sites платформы
// (spec_passport_graphics_visual.md §5: «view_id, module_id, stop_id,
// render_site, renderer_kind, source_adapter, required refs, view params,
// applicability, caption schema, export status and tests»).
//
// Назначение:
//   - полный denominator научных визуализаций для PNG-экспорта (Путь A)
//     и паспортов/сравнений (Путь B, P01/P02);
//   - источник истины coverage-оракула (visualExportRegistry.coverage.test.ts):
//     unknown/unmapped scientific site блокирует CERT;
//   - JSON-твин config/visual_registry.json — для бэкенда (PGV-01/02) и
//     doc-проверок (scripts/pgv00/check_documents.py); паритет гвардится jest.
//
// Границы PGV-00: реестр — инвентарь и план, НЕ runtime. PNG-рендер,
// VisualResult/VisualPrintSnapshot, producer-адаптеры — PGV-01…09.
// Существующие пути скачивания (ForecastExportMenu legacy PNG, D01–D12
// renditions) не меняются (spec §10.1/§12).

// ── Типы ─────────────────────────────────────────────────────────

export type VisualModuleId =
  | "navigator"
  | "upload"
  | "validation"
  | "preprocessing"
  | "eda"
  | "modeling"
  | "forecasting"
  | "tasks";

export type VisualRendererKind =
  | "recharts_svg" // Recharts/SVG-график (внутренний SVG допустим, PNG-only export, spec §1)
  | "html_table" // научная таблица (previews, матрицы, паспорт, D12)
  | "html_heatmap" // CSS color-scale матрица (пропуски, спектр, отбор признаков)
  | "html_cards" // научные метрики/карточки (счётчики качества, badges, accuracy)
  | "mixed"; // несколько renderer_kind в одном рендер-сайте

export type VisualExportStatus =
  | "planned" // PNG-экспорт запланирован задачами PGV-10…13
  | "legacy_client" // клиентский PNG из первого SVG (ForecastExportMenu); переезд на общий pipeline — PGV-12
  | "not_mounted"; // компонент существует, в UI v1 не смонтирован (честная маркировка, spec §3.6)

export interface VisualSiteRecord {
  /** Канонический идентификатор вида: <module>.<stop>.<view>. */
  view_id: string;
  module_id: VisualModuleId;
  /** Остановка: ветка модуля / пункт Навигатора / группа вида. */
  stop_id: string;
  /** Файл и опорная ветка рендера: "<repo-path>#<branch>". */
  render_site: string;
  /** Переиспользуемый renderer-компонент для печати (PGV-07), если отделён от mount-файла. */
  renderer_component?: string;
  /** Где смонтирован рендер-сайт (оркестратор/страница) — для ручной навигации. */
  mounted_at?: string;
  renderer_kind: VisualRendererKind;
  /** Planned producer-адаптер (PGV-03/04/13) — «pgv-XX/<adapter>». */
  source_adapter: string;
  /** Metadata, обязательные для print snapshot (spec §6: context/revision/target/date/…). */
  required_refs: string[];
  /** Параметры вида, фиксируемые при freeze (zoom/window/selection/entity/…). */
  view_params: string[];
  /** Область применимости: univariate / panel / univariate+panel / static_demo. */
  applicability: string;
  /** Версионированная схема подписи: pgv.caption/<family>/<n>. */
  caption_schema: string;
  export_status: VisualExportStatus;
  /** Тесты, закрепляющие запись (компонентные + coverage-оракул PGV-00). */
  tests: string[];
  /** Существенные оговорки (legacy, not_mounted, reused checkpoint и т.п.). */
  notes?: string;
}

export interface VisualExclusionRecord {
  /** Файл(ы) или glob-шаблон ("packages/ui/components/*Pipeline.tsx"). */
  targets: string[];
  /** Класс причины: decorative / ops_admin / controls / interactive_editor / operational_list / placeholder_soon. */
  reason_class: string;
  /** Явная причина исключения (spec §5: «Decoration exclusions имеют причины»). */
  reason: string;
}

// ── Общие наборы ─────────────────────────────────────────────────

const REG_TEST = "packages/ui/lib/visualExportRegistry.coverage.test.ts#PGV-00";

/** Metadata runtime-сессии, обязательные в print snapshot (spec §6). */
const REFS_RUNTIME = ["context_id", "data_revision", "target_column", "date_column"] as const;
/** Паспорт/сравнение: durable refs поверх runtime (spec §8). */
const REFS_SNAPSHOT = ["context_id", "snapshot_id", "data_revision", "schema_version"] as const;
/** Навигатор: статические научные preview на демо-датасете. */
const REFS_DEMO = ["demo_dataset_id"] as const;

// ── Каталоги остановок (источники истины: navigator-stops.ts + ветки модулей) ──

export const VISUAL_STOP_CATALOG: Record<VisualModuleId, string[]> = {
  navigator: [
    "upload.chart",
    "upload.distribution",
    "upload.passport",
    "upload.preview",
    "upload.preview_5_5",
    "upload.tech_info",
    "upload.structure_confirm",
    "upload.quality_teaser",
    "upload.source",
    "upload.formats",
    "validation.data_types",
    "validation.formats",
    "validation.ranges",
    "validation.consistency",
  ],
  // Ветки activeStop в TsAnalysisUpload.tsx.
  upload: ["overview", "chart", "distribution", "structure", "quality", "passport"],
  // CHECK_META (TsAnalysisValidation.tsx) + паспортная остановка модуля.
  validation: [
    "data_types",
    "formats",
    "ranges",
    "consistency",
    "uniqueness",
    "inclusion",
    "referential",
    "text_quality",
    "regularity",
    "sufficiency",
    "passport",
  ],
  // CHECKS (TsAnalysisPreprocessing.tsx) + паспортная остановка модуля.
  preprocessing: [
    "missing",
    "outliers",
    "regularity",
    "decomposition",
    "variance_stab",
    "smoothing",
    "stationarity",
    "spectral",
    "feature_eng",
    "scaling",
    "passport",
  ],
  // Субвиды TsAnalysisEDA.tsx (navigator-stops: eda.items) + паспорт.
  eda: [
    "descriptive",
    "correlation",
    "ih_analysis",
    "seasonality",
    "stationarity",
    "distribution",
    "structural",
    "feature_select",
    "validation_strategy",
    "model_matrix",
    "passport",
  ],
  // Групповые виды «Моделирования» (пункты Навигатора — семейства моделей, не views).
  modeling: ["workflow", "traceability", "backtest", "panel", "diagnostics"],
  forecasting: ["forecast", "accuracy", "monitoring"],
  tasks: ["causes"],
};

export const VISUAL_MODULE_IDS: VisualModuleId[] = [
  "navigator",
  "upload",
  "validation",
  "preprocessing",
  "eda",
  "modeling",
  "forecasting",
  "tasks",
];

export const VISUAL_RENDERER_KINDS: VisualRendererKind[] = [
  "recharts_svg",
  "html_table",
  "html_heatmap",
  "html_cards",
  "mixed",
];

export const VISUAL_EXPORT_STATUSES: VisualExportStatus[] = ["planned", "legacy_client", "not_mounted"];

export const PGV_REGISTRY_SCHEMA_VERSION = "pgv.visual_registry/1";

// ── Реестр: Навигатор (реальные научные preview, spec §1/§5) ─────

export const VISUAL_SITE_REGISTRY_NAVIGATOR: VisualSiteRecord[] = [
  {
    view_id: "navigator.upload.chart.series",
    module_id: "navigator",
    stop_id: "upload.chart",
    render_site: "packages/ui/components/NavigatorChartPreview.tsx#series",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/navigator_demo",
    required_refs: [...REFS_DEMO],
    view_params: ["static_layout"],
    applicability: "static_demo",
    caption_schema: "pgv.caption/navigator.chart/1",
    export_status: "planned",
    tests: ["packages/ui/components/NavigatorChartPreview.test.tsx", REG_TEST],
    notes: "Статический preview графика ряда на демо-датасете; PNG маркируется demo, не становится результатом исследования (spec §1).",
  },
  {
    view_id: "navigator.upload.distribution.scatter",
    module_id: "navigator",
    stop_id: "upload.distribution",
    render_site: "packages/ui/components/NavigatorDistributionPreview.tsx#scatter",
    // PGV-00-FIX (F-P0C2): recharts живёт в переиспользуемом DistributionCharts.tsx —
    // renderer_component даёт сильную паттерн-доказательность (слабый пин снят).
    renderer_component: "packages/ui/components/DistributionCharts.tsx#ScatterDistributionChart",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/navigator_demo",
    required_refs: [...REFS_DEMO],
    view_params: ["static_layout"],
    applicability: "static_demo",
    caption_schema: "pgv.caption/navigator.distribution/1",
    export_status: "planned",
    tests: ["packages/ui/components/NavigatorDistributionPreview.test.tsx", REG_TEST],
  },
  {
    view_id: "navigator.upload.distribution.histogram",
    module_id: "navigator",
    stop_id: "upload.distribution",
    render_site: "packages/ui/components/NavigatorDistributionPreview.tsx#histogram",
    // PGV-00-FIX (F-P0C2): см. scatter — сильная паттерн-доказательность.
    renderer_component: "packages/ui/components/DistributionCharts.tsx#HistogramDistributionChart",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/navigator_demo",
    required_refs: [...REFS_DEMO],
    view_params: ["static_layout"],
    applicability: "static_demo",
    caption_schema: "pgv.caption/navigator.distribution/1",
    export_status: "planned",
    tests: ["packages/ui/components/NavigatorDistributionPreview.test.tsx", REG_TEST],
  },
  {
    // PGV-00-FIX (F-P0C2, акт PGV-00-CERT): NavigatorDistributionPreview
    // монтирует ТРИ recharts-графика (scatter/histogram/KDE); KDE пропущен
    // поставкой PGV-00 — coverage-оракул работает на уровне файлов, а не
    // веток рендера. Spec §5: «scatter, histogram, KDE» — обязательный охват.
    view_id: "navigator.upload.distribution.kde",
    module_id: "navigator",
    stop_id: "upload.distribution",
    render_site: "packages/ui/components/NavigatorDistributionPreview.tsx#kde",
    renderer_component: "packages/ui/components/DistributionCharts.tsx#KdeDistributionChart",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/navigator_demo",
    required_refs: [...REFS_DEMO],
    view_params: ["static_layout"],
    applicability: "static_demo",
    caption_schema: "pgv.caption/navigator.distribution/1",
    export_status: "planned",
    tests: ["packages/ui/components/NavigatorDistributionPreview.test.tsx", REG_TEST],
  },
  {
    view_id: "navigator.upload.passport.groups",
    module_id: "navigator",
    stop_id: "upload.passport",
    render_site: "packages/ui/components/NavigatorPassportPreview.tsx#groups",
    renderer_kind: "mixed",
    source_adapter: "pgv-03/navigator_demo",
    required_refs: [...REFS_DEMO],
    view_params: ["static_layout"],
    applicability: "static_demo",
    caption_schema: "pgv.caption/navigator.passport/1",
    export_status: "planned",
    tests: ["packages/ui/components/NavigatorPassportPreview.test.tsx", REG_TEST],
  },
  {
    // PGV-00-FIX (F-P0C4, акт PGV-00-CERT): остановка «Автопревью и типы
    // колонок» (navigator-stops id=preview) рендерит статичную научную
    // блок-схему пайплайна автопревью (Upload→SessionStore по реальному
    // бэкенду) — родственник зарегистрированного StructuralClassSchema.
    // Раньше файл ошибочно попадал под glob-исключение мастеров коррекций
    // (класс controls); glob сужён до Validation*/Preprocessing*-мастеров.
    // renderer_kind html_cards — карточная блок-схема (без табличной
    // разметки в файле; кандидат html_table из плана §7.2 акта скорректирован
    // по фактической разметке и сигнатурному оракулу kind-vs-file).
    view_id: "navigator.upload.preview.schema",
    module_id: "navigator",
    stop_id: "upload.preview",
    render_site: "packages/ui/components/UploadAutoPreviewPipeline.tsx",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/navigator_demo",
    required_refs: [...REFS_DEMO],
    view_params: ["static_layout"],
    applicability: "static_demo",
    caption_schema: "pgv.caption/navigator.preview/1",
    export_status: "planned",
    tests: ["packages/ui/components/UploadAutoPreviewPipeline.test.tsx", REG_TEST],
  },
  {
    view_id: "navigator.upload.preview_5_5.rows",
    module_id: "navigator",
    stop_id: "upload.preview_5_5",
    render_site: "packages/ui/components/NavigatorPreview55Preview.tsx#rows",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/navigator_demo",
    required_refs: [...REFS_DEMO],
    view_params: ["static_layout"],
    applicability: "static_demo",
    caption_schema: "pgv.caption/navigator.preview55/1",
    export_status: "planned",
    tests: ["packages/ui/components/NavigatorPreview55Preview.test.tsx", REG_TEST],
  },
  {
    view_id: "navigator.upload.tech_info.columns",
    module_id: "navigator",
    stop_id: "upload.tech_info",
    render_site: "packages/ui/components/NavigatorTechInfoPreview.tsx#columns",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/navigator_demo",
    required_refs: [...REFS_DEMO],
    view_params: ["static_layout"],
    applicability: "static_demo",
    caption_schema: "pgv.caption/navigator.tech_info/1",
    export_status: "planned",
    tests: ["packages/ui/components/NavigatorTechInfoPreview.test.tsx", REG_TEST],
  },
  {
    view_id: "navigator.upload.structure_confirm.detection",
    module_id: "navigator",
    stop_id: "upload.structure_confirm",
    render_site: "packages/ui/components/NavigatorStructureConfirmPreview.tsx#detection",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/navigator_demo",
    required_refs: [...REFS_DEMO],
    view_params: ["static_layout"],
    applicability: "static_demo",
    caption_schema: "pgv.caption/navigator.structure/1",
    export_status: "planned",
    tests: ["packages/ui/components/NavigatorStructureConfirmPreview.test.tsx", REG_TEST],
  },
  {
    view_id: "navigator.upload.quality_teaser.counters",
    module_id: "navigator",
    stop_id: "upload.quality_teaser",
    render_site: "packages/ui/components/NavigatorQualityTeaserPreview.tsx#counters",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/navigator_demo",
    required_refs: [...REFS_DEMO],
    view_params: ["static_layout"],
    applicability: "static_demo",
    caption_schema: "pgv.caption/navigator.quality/1",
    export_status: "planned",
    tests: ["packages/ui/components/NavigatorQualityTeaserPreview.test.tsx", REG_TEST],
  },
  {
    view_id: "navigator.upload.source.card",
    module_id: "navigator",
    stop_id: "upload.source",
    render_site: "packages/ui/components/NavigatorSourceFileDbPreview.tsx#card",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/navigator_demo",
    required_refs: [...REFS_DEMO],
    view_params: ["static_layout"],
    applicability: "static_demo",
    caption_schema: "pgv.caption/navigator.source/1",
    export_status: "planned",
    tests: ["packages/ui/components/NavigatorSourceFileDbPreview.test.tsx", REG_TEST],
  },
  {
    view_id: "navigator.upload.formats.volume",
    module_id: "navigator",
    stop_id: "upload.formats",
    render_site: "packages/ui/components/NavigatorFormatsVolumePreview.tsx#volume",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/navigator_demo",
    required_refs: [...REFS_DEMO],
    view_params: ["static_layout"],
    applicability: "static_demo",
    caption_schema: "pgv.caption/navigator.formats/1",
    export_status: "planned",
    tests: ["packages/ui/components/NavigatorFormatsVolumePreview.test.tsx", REG_TEST],
  },
  {
    view_id: "navigator.validation.data_types.matrix",
    module_id: "navigator",
    stop_id: "validation.data_types",
    render_site: "packages/ui/components/NavigatorValidationDataTypesPreview.tsx#matrix",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/navigator_demo",
    required_refs: [...REFS_DEMO],
    view_params: ["static_layout"],
    applicability: "static_demo",
    caption_schema: "pgv.caption/navigator.validation/1",
    export_status: "planned",
    tests: ["packages/ui/components/NavigatorValidationDataTypesPreview.test.tsx", REG_TEST],
  },
  {
    view_id: "navigator.validation.formats.mask",
    module_id: "navigator",
    stop_id: "validation.formats",
    render_site: "packages/ui/components/NavigatorValidationFormatsPreview.tsx#mask",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/navigator_demo",
    required_refs: [...REFS_DEMO],
    view_params: ["static_layout"],
    applicability: "static_demo",
    caption_schema: "pgv.caption/navigator.validation/1",
    export_status: "planned",
    tests: ["packages/ui/components/NavigatorValidationFormatsPreview.test.tsx", REG_TEST],
  },
  {
    view_id: "navigator.validation.ranges.bounds",
    module_id: "navigator",
    stop_id: "validation.ranges",
    render_site: "packages/ui/components/NavigatorValidationRangesPreview.tsx#bounds",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/navigator_demo",
    required_refs: [...REFS_DEMO],
    view_params: ["static_layout"],
    applicability: "static_demo",
    caption_schema: "pgv.caption/navigator.validation/1",
    export_status: "planned",
    tests: ["packages/ui/components/NavigatorValidationRangesPreview.test.tsx", REG_TEST],
  },
  {
    view_id: "navigator.validation.consistency.rules",
    module_id: "navigator",
    stop_id: "validation.consistency",
    render_site: "packages/ui/components/NavigatorValidationConsistencyPreview.tsx#rules",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/navigator_demo",
    required_refs: [...REFS_DEMO],
    view_params: ["static_layout"],
    applicability: "static_demo",
    caption_schema: "pgv.caption/navigator.validation/1",
    export_status: "planned",
    tests: ["packages/ui/components/NavigatorValidationConsistencyPreview.test.tsx", REG_TEST],
  },
];

// ── Реестр: Загрузка (модуль, ветки activeStop) ──────────────────

export const VISUAL_SITE_REGISTRY_UPLOAD: VisualSiteRecord[] = [
  {
    view_id: "upload.overview.preview",
    module_id: "upload",
    stop_id: "overview",
    render_site: "packages/ui/components/TsAnalysisUpload.tsx#overview",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/upload_preview",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preview_rows", "selected_column"],
    applicability: "univariate",
    caption_schema: "pgv.caption/upload.preview/1",
    export_status: "planned",
    tests: ["packages/ui/components/TsAnalysisUpload.test.tsx", REG_TEST],
    notes: "Автопревью первых/последних строк датасета (HTML-таблица остановки «Обзор»).",
  },
  {
    view_id: "upload.overview.tech_table",
    module_id: "upload",
    stop_id: "overview",
    render_site: "packages/ui/components/TsAnalysisUpload.tsx#overview-tech",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/upload_preview",
    required_refs: [...REFS_RUNTIME],
    view_params: ["selected_column"],
    applicability: "univariate",
    caption_schema: "pgv.caption/upload.tech_info/1",
    export_status: "planned",
    tests: ["packages/ui/components/TsAnalysisUpload.test.tsx", REG_TEST],
    notes: "Техническая информация: dtype/non-null/уникальные значения по колонкам.",
  },
  {
    view_id: "upload.chart.series",
    module_id: "upload",
    stop_id: "chart",
    render_site: "packages/ui/components/TsAnalysisUpload.tsx#chart",
    renderer_component: "packages/ui/components/TimeSeriesLineChart.tsx",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/upload_timeseries",
    required_refs: [...REFS_RUNTIME],
    view_params: ["selected_column", "window", "zoom"],
    applicability: "univariate",
    caption_schema: "pgv.caption/upload.chart/1",
    export_status: "planned",
    tests: ["packages/ui/components/TsAnalysisUpload.test.tsx", REG_TEST],
    notes: "Линейный график исследуемого признака по реальной временной оси; требует confident date column.",
  },
  {
    view_id: "upload.chart.decomposition_shares",
    module_id: "upload",
    stop_id: "chart",
    render_site: "packages/ui/components/TsAnalysisUpload.tsx#chart",
    renderer_component: "packages/ui/components/DecompositionBadges.tsx",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/upload_decomposition",
    required_refs: [...REFS_RUNTIME],
    view_params: ["selected_column"],
    applicability: "univariate",
    caption_schema: "pgv.caption/upload.decomposition/1",
    export_status: "planned",
    tests: ["packages/ui/components/TsAnalysisUpload.test.tsx", REG_TEST],
    notes: "Доли дисперсии компонент (Тренд/Сезонность/Цикличность/Остаток) в % — вклад, не абсолютные величины.",
  },
  {
    view_id: "upload.chart.decomposition_series",
    module_id: "upload",
    stop_id: "chart",
    render_site: "packages/ui/components/TsAnalysisUpload.tsx#chart",
    renderer_component: "packages/ui/components/DecompositionSeriesChart.tsx",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/upload_decomposition",
    required_refs: [...REFS_RUNTIME],
    view_params: ["selected_column"],
    applicability: "univariate",
    caption_schema: "pgv.caption/upload.decomposition/1",
    export_status: "planned",
    tests: ["packages/ui/components/TsAnalysisUpload.test.tsx", REG_TEST],
  },
  {
    view_id: "upload.distribution.scatter",
    module_id: "upload",
    stop_id: "distribution",
    render_site: "packages/ui/components/TsAnalysisUpload.tsx#distribution",
    renderer_component: "packages/ui/components/DistributionCharts.tsx#ScatterDistributionChart",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/upload_distribution",
    required_refs: [...REFS_RUNTIME],
    view_params: ["selected_column", "sampling", "composition"],
    applicability: "univariate",
    caption_schema: "pgv.caption/upload.distribution/1",
    export_status: "planned",
    tests: ["packages/ui/components/TsAnalysisUpload.test.tsx", REG_TEST],
    notes: "PGV-DISTRIBUTION-3: composition=distribution-triptych/1 — общий лист scatter/histogram/KDE, одна кнопка. Без composition — исторический одиночный scatter.",
  },
  {
    view_id: "upload.distribution.histogram",
    module_id: "upload",
    stop_id: "distribution",
    render_site: "packages/ui/components/TsAnalysisUpload.tsx#distribution",
    renderer_component: "packages/ui/components/DistributionCharts.tsx#HistogramDistributionChart",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/upload_distribution",
    required_refs: [...REFS_RUNTIME],
    view_params: ["selected_column", "sampling", "bins"],
    applicability: "univariate",
    caption_schema: "pgv.caption/upload.distribution/1",
    export_status: "planned",
    tests: ["packages/ui/components/TsAnalysisUpload.test.tsx", REG_TEST],
  },
  {
    view_id: "upload.distribution.kde",
    module_id: "upload",
    stop_id: "distribution",
    render_site: "packages/ui/components/TsAnalysisUpload.tsx#distribution",
    renderer_component: "packages/ui/components/DistributionCharts.tsx#KdeDistributionChart",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/upload_distribution",
    required_refs: [...REFS_RUNTIME],
    view_params: ["selected_column", "sampling"],
    applicability: "univariate",
    caption_schema: "pgv.caption/upload.distribution/1",
    export_status: "planned",
    tests: ["packages/ui/components/TsAnalysisUpload.test.tsx", REG_TEST],
  },
  {
    view_id: "upload.structure.schema",
    module_id: "upload",
    stop_id: "structure",
    render_site: "packages/ui/components/StructuralClassSchema.tsx",
    mounted_at: "packages/ui/components/TsAnalysisUpload.tsx#structure",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/upload_structure",
    // PGV-01: data_revision обязателен (research-scope version, print schema).
    required_refs: ["context_id", "data_revision", "date_column", "grouping_column", "frequency_hint"],
    view_params: ["detection_confidence"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/upload.structure/1",
    export_status: "planned",
    tests: ["packages/ui/components/TsAnalysisUpload.test.tsx", REG_TEST],
    notes: "Научная схема класса структуры ряда (одномерный/панельный/иерархический) с определениями и решаемыми задачами.",
  },
  {
    view_id: "upload.quality.teaser",
    module_id: "upload",
    stop_id: "quality",
    render_site: "packages/ui/components/TsAnalysisUpload.tsx#quality",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/upload_quality",
    required_refs: [...REFS_RUNTIME],
    view_params: ["selected_column"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/upload.quality/1",
    export_status: "planned",
    tests: ["packages/ui/components/TsAnalysisUpload.test.tsx", REG_TEST],
    notes: "Teaser качества: счётчики пропусков/выбросов/дубликатов + баннер фактов.",
  },
  {
    view_id: "upload.passport.panel",
    module_id: "upload",
    stop_id: "passport",
    render_site: "packages/ui/components/DatasetPassportPanel.tsx#panel",
    mounted_at: "packages/ui/components/TsAnalysisUpload.tsx#passport",
    renderer_kind: "html_table",
    source_adapter: "pgv-04/passport_checkpoint",
    required_refs: [...REFS_SNAPSHOT],
    view_params: ["passport_stage"],
    applicability: "univariate",
    caption_schema: "pgv.caption/passport.panel/1",
    export_status: "planned",
    tests: ["packages/ui/components/DatasetPassportPanel.test.tsx", "packages/ui/components/TsAnalysisUpload.test.tsx", REG_TEST],
    notes: "Стартовый паспорт свойств ряда (v1.0); print-комплект паспортов — P01 (PGV-13).",
  },
  {
    view_id: "upload.passport.comparison",
    module_id: "upload",
    stop_id: "passport",
    render_site: "packages/ui/components/DatasetPassportPanel.tsx#compare",
    mounted_at: "packages/ui/components/TsAnalysisUpload.tsx#passport",
    renderer_kind: "html_table",
    source_adapter: "pgv-13/p02_comparison",
    required_refs: [...REFS_SNAPSHOT],
    view_params: ["from_stage", "to_stage"],
    applicability: "univariate",
    caption_schema: "pgv.caption/passport.comparison/1",
    export_status: "planned",
    tests: ["packages/ui/components/DatasetPassportPanel.test.tsx", "packages/ui/components/TsAnalysisUpload.test.tsx", REG_TEST],
    notes: "Сравнение паспортов (HTML) — печатная форма P02 (PGV-13); delta-цвет не носитель значимости (spec §9).",
  },
];

// ── Реестр: Валидация (CHECK_META + паспортная остановка) ────────

export const VISUAL_SITE_REGISTRY_VALIDATION: VisualSiteRecord[] = [
  {
    view_id: "validation.data_types.matrix",
    module_id: "validation",
    stop_id: "data_types",
    render_site: "packages/ui/components/ValidationTypeMatrix.tsx",
    mounted_at: "packages/ui/components/TsAnalysisValidation.tsx#data_types",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/validation_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["selected_column"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/validation.matrix/1",
    export_status: "planned",
    tests: ["packages/ui/components/ValidationTypeMatrix.test.tsx", "packages/ui/components/TsAnalysisValidation.test.tsx", REG_TEST],
  },
  {
    view_id: "validation.formats.chart",
    module_id: "validation",
    stop_id: "formats",
    render_site: "packages/ui/components/TsAnalysisValidation.tsx#fallback-chart",
    renderer_component: "packages/ui/components/ValidationCheckChart.tsx",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/validation_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["selected_column"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/validation.chart/1",
    export_status: "planned",
    tests: ["packages/ui/components/ValidationCheckChart.test.tsx", "packages/ui/components/TsAnalysisValidation.test.tsx", REG_TEST],
    notes: "Единый reusable chart — обзор проверок без профильного Обзора (ветка formats); не «первый SVG контейнера».",
  },
  {
    view_id: "validation.ranges.overview",
    module_id: "validation",
    stop_id: "ranges",
    render_site: "packages/ui/components/ValidationRangeOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisValidation.tsx#ranges",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/validation_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["selected_column", "denominators"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/validation.overview/1",
    export_status: "planned",
    tests: ["packages/ui/components/ValidationRangeOverview.test.tsx", "packages/ui/components/TsAnalysisValidation.test.tsx", REG_TEST],
  },
  {
    view_id: "validation.consistency.overview",
    module_id: "validation",
    stop_id: "consistency",
    render_site: "packages/ui/components/ValidationConsistencyOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisValidation.tsx#consistency",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/validation_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["denominators"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/validation.overview/1",
    export_status: "planned",
    tests: ["packages/ui/components/ValidationConsistencyOverview.test.tsx", "packages/ui/components/TsAnalysisValidation.test.tsx", REG_TEST],
  },
  {
    view_id: "validation.uniqueness.overview",
    module_id: "validation",
    stop_id: "uniqueness",
    render_site: "packages/ui/components/ValidationUniquenessOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisValidation.tsx#uniqueness",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/validation_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["denominators"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/validation.overview/1",
    export_status: "planned",
    tests: ["packages/ui/components/ValidationUniquenessOverview.test.tsx", "packages/ui/components/TsAnalysisValidation.test.tsx", REG_TEST],
  },
  {
    view_id: "validation.inclusion.overview",
    module_id: "validation",
    stop_id: "inclusion",
    render_site: "packages/ui/components/ValidationInclusionOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisValidation.tsx#inclusion",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/validation_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["denominators"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/validation.overview/1",
    export_status: "planned",
    tests: ["packages/ui/components/ValidationInclusionOverview.test.tsx", "packages/ui/components/TsAnalysisValidation.test.tsx", REG_TEST],
  },
  {
    view_id: "validation.referential.overview",
    module_id: "validation",
    stop_id: "referential",
    render_site: "packages/ui/components/ValidationReferentialOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisValidation.tsx#referential",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/validation_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["denominators"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/validation.overview/1",
    export_status: "planned",
    tests: ["packages/ui/components/ValidationReferentialOverview.test.tsx", "packages/ui/components/TsAnalysisValidation.test.tsx", REG_TEST],
  },
  {
    view_id: "validation.text_quality.overview",
    module_id: "validation",
    stop_id: "text_quality",
    render_site: "packages/ui/components/ValidationTextQualityOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisValidation.tsx#text_quality",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/validation_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["denominators"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/validation.overview/1",
    export_status: "planned",
    tests: ["packages/ui/components/ValidationTextQualityOverview.test.tsx", "packages/ui/components/TsAnalysisValidation.test.tsx", REG_TEST],
  },
  {
    view_id: "validation.regularity.overview",
    module_id: "validation",
    stop_id: "regularity",
    render_site: "packages/ui/components/ValidationRegularityOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisValidation.tsx#regularity",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/validation_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["denominators", "per_entity"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/validation.overview/1",
    export_status: "planned",
    tests: ["packages/ui/components/ValidationRegularityOverview.test.tsx", "packages/ui/components/TsAnalysisValidation.test.tsx", REG_TEST],
  },
  {
    view_id: "validation.sufficiency.overview",
    module_id: "validation",
    stop_id: "sufficiency",
    render_site: "packages/ui/components/ValidationSufficiencyOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisValidation.tsx#sufficiency",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/validation_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["denominators", "per_entity"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/validation.overview/1",
    export_status: "planned",
    tests: ["packages/ui/components/ValidationSufficiencyOverview.test.tsx", "packages/ui/components/TsAnalysisValidation.test.tsx", REG_TEST],
  },
  {
    view_id: "validation.passport.panel",
    module_id: "validation",
    stop_id: "passport",
    render_site: "packages/ui/components/DatasetPassportPanel.tsx#panel",
    mounted_at: "packages/ui/components/TsAnalysisValidation.tsx#passport",
    renderer_kind: "html_table",
    source_adapter: "pgv-04/passport_checkpoint",
    required_refs: [...REFS_SNAPSHOT],
    view_params: ["passport_stage"],
    applicability: "univariate",
    caption_schema: "pgv.caption/passport.panel/1",
    export_status: "planned",
    tests: ["packages/ui/components/DatasetPassportPanel.test.tsx", "packages/ui/components/TsAnalysisValidation.test.tsx", REG_TEST],
  },
  {
    view_id: "validation.passport.comparison",
    module_id: "validation",
    stop_id: "passport",
    render_site: "packages/ui/components/DatasetPassportPanel.tsx#compare",
    mounted_at: "packages/ui/components/TsAnalysisValidation.tsx#passport",
    renderer_kind: "html_table",
    source_adapter: "pgv-13/p02_comparison",
    required_refs: [...REFS_SNAPSHOT],
    view_params: ["from_stage", "to_stage"],
    applicability: "univariate",
    caption_schema: "pgv.caption/passport.comparison/1",
    export_status: "planned",
    tests: ["packages/ui/components/DatasetPassportPanel.test.tsx", "packages/ui/components/TsAnalysisValidation.test.tsx", REG_TEST],
  },
];

// ── Реестр: Предобработка (CHECKS + паспортная остановка) ────────

export const VISUAL_SITE_REGISTRY_PREPROCESSING: VisualSiteRecord[] = [
  {
    view_id: "preprocessing.missing.overview",
    module_id: "preprocessing",
    stop_id: "missing",
    render_site: "packages/ui/components/PreprocessingMissingOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisPreprocessing.tsx#missing",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/preprocessing_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "selected_column", "denominators"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/preprocessing.overview/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingMissingOverview.test.tsx", "packages/ui/components/TsAnalysisPreprocessing.test.tsx", REG_TEST],
  },
  {
    view_id: "preprocessing.missing.coverage_matrix",
    module_id: "preprocessing",
    stop_id: "missing",
    render_site: "packages/ui/components/PreprocessingMissingVisualizations.tsx#matrix",
    renderer_kind: "html_heatmap",
    source_adapter: "pgv-03/preprocessing_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "bins", "row_window"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/preprocessing.missing/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingMissingVisualizations.test.tsx", "packages/ui/components/TsAnalysisPreprocessing.test.tsx", REG_TEST],
    notes: "CSS-матрица доли пропусков по блокам строк (синий→красный); печать — легенда шкалы обязательна (spec §7).",
  },
  {
    view_id: "preprocessing.missing.correlation",
    module_id: "preprocessing",
    stop_id: "missing",
    render_site: "packages/ui/components/PreprocessingMissingVisualizations.tsx#correlation-table",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/preprocessing_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "selected_column", "indicator_column"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/preprocessing.missing/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingMissingVisualizations.test.tsx", REG_TEST],
    notes: "Таблица корреляции пропусков между колонками.",
  },
  {
    view_id: "preprocessing.outliers.overview",
    module_id: "preprocessing",
    stop_id: "outliers",
    render_site: "packages/ui/components/PreprocessingOutliersOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisPreprocessing.tsx#outliers",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/preprocessing_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "method", "strategy", "denominators"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/preprocessing.overview/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingOutliersOverview.test.tsx", "packages/ui/components/TsAnalysisPreprocessing.test.tsx", REG_TEST],
  },
  {
    view_id: "preprocessing.outliers.series_profile",
    module_id: "preprocessing",
    stop_id: "outliers",
    render_site: "packages/ui/components/PreprocessingOutliersVisualizations.tsx",
    renderer_kind: "mixed",
    source_adapter: "pgv-03/preprocessing_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "method", "strategy", "selected_column"],
    applicability: "univariate",
    caption_schema: "pgv.caption/preprocessing.outliers/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingOutliersVisualizations.test.tsx", "packages/ui/components/TsAnalysisPreprocessing.test.tsx", REG_TEST],
    notes: "Ряд с границами метода (Line) + профиль (Bar/Area) + svg-легенда границ; честные границы метода в подписи (OUTL-1).",
  },
  {
    view_id: "preprocessing.regularity.overview",
    module_id: "preprocessing",
    stop_id: "regularity",
    render_site: "packages/ui/components/PreprocessingRegularityOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisPreprocessing.tsx#regularity",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/preprocessing_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "per_entity"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/preprocessing.overview/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingRegularityOverview.test.tsx", "packages/ui/components/TsAnalysisPreprocessing.test.tsx", REG_TEST],
  },
  {
    view_id: "preprocessing.regularity.gap_map",
    module_id: "preprocessing",
    stop_id: "regularity",
    render_site: "packages/ui/components/PreprocessingRegularityVisualizations.tsx",
    renderer_kind: "mixed",
    source_adapter: "pgv-03/preprocessing_profile",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "per_entity"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/preprocessing.regularity/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingRegularityVisualizations.test.tsx", REG_TEST],
    notes: "Карта шагов/gaps (Scatter) + распределение интервалов (Bar).",
  },
  {
    view_id: "preprocessing.decomposition.overview",
    module_id: "preprocessing",
    stop_id: "decomposition",
    render_site: "packages/ui/components/PreprocessingDecompositionOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisPreprocessing.tsx#decomposition",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/preprocessing_decomposition",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "model", "period", "selected_column"],
    applicability: "univariate",
    caption_schema: "pgv.caption/preprocessing.decomposition/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingDecompositionOverview.test.tsx", "packages/ui/components/TsAnalysisPreprocessing.test.tsx", REG_TEST],
    notes: "Тренд/сезонность/остаток (Line) + вклады компонент (Bar×2).",
  },
  {
    view_id: "preprocessing.variance_stab.series",
    module_id: "preprocessing",
    stop_id: "variance_stab",
    render_site: "packages/ui/components/PreprocessingVarianceOverview.tsx#view=series",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/preprocessing_variance",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "selected_method", "lambda_value"],
    applicability: "univariate",
    caption_schema: "pgv.caption/preprocessing.variance/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingVarianceOverview.test.tsx", "packages/ui/components/TsAnalysisPreprocessing.test.tsx", REG_TEST],
    notes: "Пять переключаемых субвидов Обзора (series/rolling/methods/distribution/diagnostics) — каждый самостоятельный вид (spec §5 «каждый selectable subview»).",
  },
  {
    view_id: "preprocessing.variance_stab.rolling",
    module_id: "preprocessing",
    stop_id: "variance_stab",
    render_site: "packages/ui/components/PreprocessingVarianceOverview.tsx#view=rolling",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/preprocessing_variance",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "selected_method", "window"],
    applicability: "univariate",
    caption_schema: "pgv.caption/preprocessing.variance/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingVarianceOverview.test.tsx", REG_TEST],
  },
  {
    view_id: "preprocessing.variance_stab.methods",
    module_id: "preprocessing",
    stop_id: "variance_stab",
    render_site: "packages/ui/components/PreprocessingVarianceOverview.tsx#view=methods",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/preprocessing_variance",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "selected_method"],
    applicability: "univariate",
    caption_schema: "pgv.caption/preprocessing.variance/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingVarianceOverview.test.tsx", REG_TEST],
  },
  {
    view_id: "preprocessing.variance_stab.distribution",
    module_id: "preprocessing",
    stop_id: "variance_stab",
    render_site: "packages/ui/components/PreprocessingVarianceOverview.tsx#view=distribution",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/preprocessing_variance",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "selected_method", "bins"],
    applicability: "univariate",
    caption_schema: "pgv.caption/preprocessing.variance/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingVarianceOverview.test.tsx", REG_TEST],
  },
  {
    view_id: "preprocessing.variance_stab.diagnostics",
    module_id: "preprocessing",
    stop_id: "variance_stab",
    render_site: "packages/ui/components/PreprocessingVarianceOverview.tsx#view=diagnostics",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/preprocessing_variance",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "selected_method"],
    applicability: "univariate",
    caption_schema: "pgv.caption/preprocessing.variance/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingVarianceOverview.test.tsx", REG_TEST],
    notes: "Диагностика до/после: corr(mean,σ), Brown–Forsythe, отношение дисперсий блоков, ARCH-LM.",
  },
  {
    view_id: "preprocessing.smoothing.overview",
    module_id: "preprocessing",
    stop_id: "smoothing",
    render_site: "packages/ui/components/PreprocessingSmoothingOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisPreprocessing.tsx#smoothing",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/preprocessing_smoothing",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "method", "window", "selected_column"],
    applicability: "univariate",
    caption_schema: "pgv.caption/preprocessing.smoothing/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingSmoothingOverview.test.tsx", "packages/ui/components/TsAnalysisPreprocessing.test.tsx", REG_TEST],
    notes: "Ряд до/после (Line×3) + сравнение методов (Bar×2).",
  },
  {
    view_id: "preprocessing.stationarity.overview",
    module_id: "preprocessing",
    stop_id: "stationarity",
    render_site: "packages/ui/components/PreprocessingStationarityOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisPreprocessing.tsx#stationarity",
    renderer_kind: "mixed",
    source_adapter: "pgv-03/preprocessing_stationarity",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "test", "selected_column"],
    applicability: "univariate",
    caption_schema: "pgv.caption/preprocessing.stationarity/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingStationarityOverview.test.tsx", "packages/ui/components/TsAnalysisPreprocessing.test.tsx", REG_TEST],
    notes: "Ряды и разности (Line×4) + тестовые статистики (Bar×2) + таблица результатов ADF/KPSS.",
  },
  {
    view_id: "preprocessing.spectral.periodogram",
    module_id: "preprocessing",
    stop_id: "spectral",
    render_site: "packages/ui/components/PreprocessingSpectralOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisPreprocessing.tsx#spectral",
    renderer_kind: "mixed",
    source_adapter: "pgv-03/preprocessing_spectral",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "window", "selected_column"],
    applicability: "univariate",
    caption_schema: "pgv.caption/preprocessing.spectral/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingSpectralOverview.test.tsx", "packages/ui/components/TsAnalysisPreprocessing.test.tsx", REG_TEST],
    notes: "Периодограмма (Bar) + таблица доминантных частот + CSS-шкала мощностей; печать — color legend обязательна.",
  },
  {
    view_id: "preprocessing.feature_eng.overview",
    module_id: "preprocessing",
    stop_id: "feature_eng",
    render_site: "packages/ui/components/PreprocessingFeatureEngineeringOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisPreprocessing.tsx#feature_eng",
    renderer_kind: "mixed",
    source_adapter: "pgv-03/preprocessing_feature_eng",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "feature_family", "selected_column"],
    applicability: "univariate",
    caption_schema: "pgv.caption/preprocessing.feature_eng/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingFeatureEngineeringOverview.test.tsx", "packages/ui/components/TsAnalysisPreprocessing.test.tsx", REG_TEST],
    notes: "Сгенерированные признаки (Line×2) + вклады (Bar×2) + таблица состава производных колонок (реестр column_origin).",
  },
  {
    view_id: "preprocessing.scaling.overview",
    module_id: "preprocessing",
    stop_id: "scaling",
    render_site: "packages/ui/components/PreprocessingScalingOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisPreprocessing.tsx#scaling",
    renderer_kind: "mixed",
    source_adapter: "pgv-03/preprocessing_scaling",
    required_refs: [...REFS_RUNTIME],
    view_params: ["preprocessing_tab", "scaler", "selected_column"],
    applicability: "univariate",
    caption_schema: "pgv.caption/preprocessing.scaling/1",
    export_status: "planned",
    tests: ["packages/ui/components/PreprocessingScalingOverview.test.tsx", "packages/ui/components/TsAnalysisPreprocessing.test.tsx", REG_TEST],
    notes: "Ряды до/после (Line×3) + распределения (Bar) + таблицы параметров масштабирования.",
  },
  {
    view_id: "preprocessing.passport.panel",
    module_id: "preprocessing",
    stop_id: "passport",
    render_site: "packages/ui/components/DatasetPassportPanel.tsx#panel",
    mounted_at: "packages/ui/components/TsAnalysisPreprocessing.tsx#passport",
    renderer_kind: "html_table",
    source_adapter: "pgv-04/passport_checkpoint",
    required_refs: [...REFS_SNAPSHOT],
    view_params: ["preprocessing_tab", "passport_stage"],
    applicability: "univariate",
    caption_schema: "pgv.caption/passport.panel/1",
    export_status: "planned",
    tests: ["packages/ui/components/DatasetPassportPanel.test.tsx", "packages/ui/components/TsAnalysisPreprocessing.test.tsx", REG_TEST],
  },
  {
    view_id: "preprocessing.passport.comparison",
    module_id: "preprocessing",
    stop_id: "passport",
    render_site: "packages/ui/components/DatasetPassportPanel.tsx#compare",
    mounted_at: "packages/ui/components/TsAnalysisPreprocessing.tsx#passport",
    renderer_kind: "html_table",
    source_adapter: "pgv-13/p02_comparison",
    required_refs: [...REFS_SNAPSHOT],
    view_params: ["preprocessing_tab", "from_stage", "to_stage"],
    applicability: "univariate",
    caption_schema: "pgv.caption/passport.comparison/1",
    export_status: "planned",
    tests: ["packages/ui/components/DatasetPassportPanel.test.tsx", "packages/ui/components/TsAnalysisPreprocessing.test.tsx", REG_TEST],
    notes: "Сравнение v1.0 → v1.1 → v1.2 (метрики ADF/Ljung-Box/Jarque-Bera).",
  },
];

// ── Реестр: EDA (субвиды + паспортная остановка) ─────────────────

export const VISUAL_SITE_REGISTRY_EDA: VisualSiteRecord[] = [
  {
    view_id: "eda.descriptive.stats",
    module_id: "eda",
    stop_id: "descriptive",
    render_site: "packages/ui/components/EdaDescriptiveOverview.tsx#stats",
    mounted_at: "packages/ui/components/TsAnalysisEDA.tsx#subview=descriptive",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/eda_descriptive",
    required_refs: [...REFS_RUNTIME],
    view_params: ["eda_tab", "selected_column", "comparison_stage"],
    applicability: "univariate",
    caption_schema: "pgv.caption/eda.descriptive/1",
    export_status: "planned",
    tests: ["packages/ui/components/EdaDescriptiveOverview.test.tsx", "packages/ui/components/TsAnalysisEDA.test.tsx", REG_TEST],
    notes: "Mean/std/skew/kurtosis/квантили до/после предобработки.",
  },
  {
    view_id: "eda.descriptive.distribution.scatter",
    module_id: "eda",
    stop_id: "descriptive",
    render_site: "packages/ui/components/EdaDescriptiveOverview.tsx#distribution-scatter",
    renderer_component: "packages/ui/components/DistributionCharts.tsx#ScatterDistributionChart",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/eda_descriptive",
    required_refs: [...REFS_RUNTIME],
    view_params: ["eda_tab", "selected_column", "sampling"],
    applicability: "univariate",
    caption_schema: "pgv.caption/eda.distribution/1",
    export_status: "planned",
    tests: ["packages/ui/components/EdaDescriptiveOverview.test.tsx", REG_TEST],
    notes: "PGV-AC01: scatter/histogram/KDE отдельно и лист — верный target/units/sampling, не другой subplot.",
  },
  {
    view_id: "eda.descriptive.distribution.histogram",
    module_id: "eda",
    stop_id: "descriptive",
    render_site: "packages/ui/components/EdaDescriptiveOverview.tsx#distribution-histogram",
    renderer_component: "packages/ui/components/DistributionCharts.tsx#HistogramDistributionChart",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/eda_descriptive",
    required_refs: [...REFS_RUNTIME],
    view_params: ["eda_tab", "selected_column", "bins", "sampling"],
    applicability: "univariate",
    caption_schema: "pgv.caption/eda.distribution/1",
    export_status: "planned",
    tests: ["packages/ui/components/EdaDescriptiveOverview.test.tsx", REG_TEST],
  },
  {
    view_id: "eda.descriptive.distribution.kde",
    module_id: "eda",
    stop_id: "descriptive",
    render_site: "packages/ui/components/EdaDescriptiveOverview.tsx#distribution-kde",
    renderer_component: "packages/ui/components/DistributionCharts.tsx#KdeDistributionChart",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/eda_descriptive",
    required_refs: [...REFS_RUNTIME],
    view_params: ["eda_tab", "selected_column", "sampling"],
    applicability: "univariate",
    caption_schema: "pgv.caption/eda.distribution/1",
    export_status: "planned",
    tests: ["packages/ui/components/EdaDescriptiveOverview.test.tsx", REG_TEST],
  },
  {
    view_id: "eda.correlation.acf_pacf",
    module_id: "eda",
    stop_id: "correlation",
    render_site: "packages/ui/components/EdaCorrelationOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisEDA.tsx#subview=correlation",
    renderer_kind: "mixed",
    source_adapter: "pgv-03/eda_correlation",
    required_refs: [...REFS_RUNTIME],
    view_params: ["eda_tab", "lags", "selected_column"],
    applicability: "univariate",
    caption_schema: "pgv.caption/eda.correlation/1",
    export_status: "planned",
    tests: ["packages/ui/components/EdaCorrelationOverview.test.tsx", "packages/ui/components/TsAnalysisEDA.test.tsx", REG_TEST],
    notes: "ACF/PACF с доверительными интервалами + таблица значений; вход для ARIMA (p,q).",
  },
  {
    view_id: "eda.ih.metrics_table",
    module_id: "eda",
    stop_id: "ih_analysis",
    render_site: "packages/ui/components/EdaIhOverview.tsx#metrics-table",
    mounted_at: "packages/ui/components/TsAnalysisEDA.tsx#subview=ih_analysis",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/eda_ih",
    required_refs: [...REFS_RUNTIME],
    view_params: ["eda_tab", "factor_column", "bins"],
    applicability: "univariate",
    caption_schema: "pgv.caption/eda.ih/1",
    export_status: "planned",
    tests: ["packages/ui/components/EdaIhOverview.test.tsx", "packages/ui/components/TsAnalysisEDA.test.tsx", REG_TEST],
    notes: "Карта энтропийных метрик (Shannon/Sample/Permutation, mutual/transfer).",
  },
  {
    view_id: "eda.ih.conditional_map",
    module_id: "eda",
    stop_id: "ih_analysis",
    render_site: "packages/ui/components/EdaIhOverview.tsx#conditional-map",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/eda_ih",
    required_refs: [...REFS_RUNTIME],
    view_params: ["eda_tab", "factor_column", "bins"],
    applicability: "univariate",
    caption_schema: "pgv.caption/eda.ih/1",
    export_status: "planned",
    tests: ["packages/ui/components/EdaIhOverview.test.tsx", REG_TEST],
    notes: "PGV-AC02: IH HTML-матрица печатается полностью — bins/проценты/знаменатель/color legend; SVG-only сериализация не подходит (spec §2).",
  },
  {
    view_id: "eda.ih.results",
    module_id: "eda",
    stop_id: "ih_analysis",
    render_site: "packages/ui/components/EdaIhOverview.tsx#results",
    renderer_kind: "mixed",
    source_adapter: "pgv-03/eda_ih",
    required_refs: [...REFS_RUNTIME],
    view_params: ["eda_tab", "factor_column"],
    applicability: "univariate",
    caption_schema: "pgv.caption/eda.ih/1",
    export_status: "planned",
    tests: ["packages/ui/components/EdaIhOverview.test.tsx", REG_TEST],
    notes: "Таблица результатов IH-анализа + BarCharts метрик; пустые панели «Синергия»/«Условная карта» — честные состояния.",
  },
  {
    view_id: "eda.seasonality.spectrum",
    module_id: "eda",
    stop_id: "seasonality",
    render_site: "packages/ui/components/EdaSeasonalityOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisEDA.tsx#subview=seasonality",
    renderer_kind: "mixed",
    source_adapter: "pgv-03/eda_seasonality",
    required_refs: [...REFS_RUNTIME],
    view_params: ["eda_tab", "window", "selected_column"],
    applicability: "univariate",
    caption_schema: "pgv.caption/eda.seasonality/1",
    export_status: "planned",
    tests: ["packages/ui/components/EdaSeasonalityOverview.test.tsx", "packages/ui/components/TsAnalysisEDA.test.tsx", REG_TEST],
    notes: "FFT/периодограмма + таблица доминантных частот и множественной сезонности.",
  },
  {
    view_id: "eda.stationarity.tests",
    module_id: "eda",
    stop_id: "stationarity",
    render_site: "packages/ui/components/EdaStationarityOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisEDA.tsx#subview=stationarity",
    renderer_kind: "mixed",
    source_adapter: "pgv-03/eda_stationarity",
    required_refs: [...REFS_RUNTIME],
    view_params: ["eda_tab", "test", "selected_column"],
    applicability: "univariate",
    caption_schema: "pgv.caption/eda.stationarity/1",
    export_status: "planned",
    tests: ["packages/ui/components/EdaStationarityOverview.test.tsx", "packages/ui/components/TsAnalysisEDA.test.tsx", REG_TEST],
    notes: "Финальные ADF/KPSS/PP (Bar×3) + таблица с рекомендацией.",
  },
  {
    view_id: "eda.distribution.tests",
    module_id: "eda",
    stop_id: "distribution",
    render_site: "packages/ui/components/EdaDistributionOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisEDA.tsx#subview=distribution",
    renderer_kind: "mixed",
    source_adapter: "pgv-03/eda_distribution",
    required_refs: [...REFS_RUNTIME],
    view_params: ["eda_tab", "selected_column", "bins"],
    applicability: "univariate",
    caption_schema: "pgv.caption/eda.distribution/1",
    export_status: "planned",
    tests: ["packages/ui/components/EdaDistributionOverview.test.tsx", "packages/ui/components/TsAnalysisEDA.test.tsx", REG_TEST],
    notes: "Гистограмма/QQ-plot + тесты Jarque-Bera/Shapiro-Wilk/KS.",
  },
  {
    view_id: "eda.structural.breakpoints",
    module_id: "eda",
    stop_id: "structural",
    render_site: "packages/ui/components/EdaStructuralBreaksOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisEDA.tsx#subview=structural",
    renderer_kind: "mixed",
    source_adapter: "pgv-03/eda_structural_breaks",
    required_refs: [...REFS_RUNTIME],
    view_params: ["eda_tab", "method", "selected_column"],
    applicability: "univariate",
    caption_schema: "pgv.caption/eda.structural/1",
    export_status: "planned",
    tests: ["packages/ui/components/EdaStructuralBreaksOverview.test.tsx", "packages/ui/components/TsAnalysisEDA.test.tsx", REG_TEST],
    notes: "Точки regime change (CUSUM/Chow/PELT): график + таблицы точек и тестов.",
  },
  {
    view_id: "eda.feature_select.scores",
    module_id: "eda",
    stop_id: "feature_select",
    render_site: "packages/ui/components/EdaFeatureSelectionOverview.tsx#scores",
    mounted_at: "packages/ui/components/TsAnalysisEDA.tsx#subview=feature_select",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/eda_feature_selection",
    required_refs: [...REFS_RUNTIME],
    view_params: ["eda_tab", "method", "selected_column"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/eda.feature_select/1",
    export_status: "planned",
    tests: ["packages/ui/components/EdaFeatureSelectionOverview.test.tsx", "packages/ui/components/TsAnalysisEDA.test.tsx", REG_TEST],
    notes: "Важности/корреляции признаков (Bar×7): VIF, Granger и др.",
  },
  {
    view_id: "eda.feature_select.matrix",
    module_id: "eda",
    stop_id: "feature_select",
    render_site: "packages/ui/components/EdaFeatureSelectionOverview.tsx#matrix",
    renderer_kind: "html_heatmap",
    source_adapter: "pgv-03/eda_feature_selection",
    required_refs: [...REFS_RUNTIME],
    view_params: ["eda_tab", "method", "selected_column"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/eda.feature_select/1",
    export_status: "planned",
    tests: ["packages/ui/components/EdaFeatureSelectionOverview.test.tsx", REG_TEST],
    notes: "Корреляционная матрица (CSS-шкала) + таблица; одна color scale, row headers (spec §7).",
  },
  {
    view_id: "eda.validation_strategy.windows",
    module_id: "eda",
    stop_id: "validation_strategy",
    render_site: "packages/ui/components/EdaValidationStrategyOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisEDA.tsx#subview=validation_strategy",
    renderer_kind: "mixed",
    source_adapter: "pgv-03/eda_validation_strategy",
    required_refs: [...REFS_RUNTIME],
    view_params: ["eda_tab", "strategy", "horizon", "gap"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/eda.validation_strategy/1",
    export_status: "planned",
    tests: ["packages/ui/components/EdaValidationStrategyOverview.test.tsx", "packages/ui/components/TsAnalysisEDA.test.tsx", REG_TEST],
    notes: "Expanding/sliding window (Bar×3) + таблица параметров стратегии.",
  },
  {
    view_id: "eda.model_matrix.applicability",
    module_id: "eda",
    stop_id: "model_matrix",
    render_site: "packages/ui/components/EdaModelMatrixOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisEDA.tsx#subview=model_matrix",
    renderer_kind: "mixed",
    source_adapter: "pgv-03/eda_model_matrix",
    required_refs: [...REFS_RUNTIME],
    view_params: ["eda_tab", "family_filter"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/eda.model_matrix/1",
    export_status: "planned",
    tests: ["packages/ui/components/EdaModelMatrixOverview.test.tsx", "packages/ui/components/TsAnalysisEDA.test.tsx", REG_TEST],
    notes: "Применимость моделей (Bar×3) + таблицы модель→требование→статус ряда→вывод; not_applicable не фабрикуется.",
  },
  {
    view_id: "eda.passport.panel",
    module_id: "eda",
    stop_id: "passport",
    render_site: "packages/ui/components/DatasetPassportPanel.tsx#panel",
    mounted_at: "packages/ui/components/TsAnalysisEDA.tsx#passport",
    renderer_kind: "html_table",
    source_adapter: "pgv-04/passport_checkpoint",
    required_refs: [...REFS_SNAPSHOT],
    view_params: ["passport_stage"],
    applicability: "univariate",
    caption_schema: "pgv.caption/passport.panel/1",
    export_status: "planned",
    tests: ["packages/ui/components/DatasetPassportPanel.test.tsx", "packages/ui/components/TsAnalysisEDA.test.tsx", REG_TEST],
  },
  {
    view_id: "eda.passport.comparison",
    module_id: "eda",
    stop_id: "passport",
    render_site: "packages/ui/components/DatasetPassportPanel.tsx#compare",
    mounted_at: "packages/ui/components/TsAnalysisEDA.tsx#passport",
    renderer_kind: "html_table",
    source_adapter: "pgv-13/p02_comparison",
    required_refs: [...REFS_SNAPSHOT],
    view_params: ["from_stage", "to_stage"],
    applicability: "univariate",
    caption_schema: "pgv.caption/passport.comparison/1",
    export_status: "planned",
    tests: ["packages/ui/components/DatasetPassportPanel.test.tsx", "packages/ui/components/TsAnalysisEDA.test.tsx", REG_TEST],
    notes: "Сводка v1.0 → v1.3; экспорт в Excel — действующий путь, не PNG.",
  },
];

// ── Реестр: Моделирование ────────────────────────────────────────

export const VISUAL_SITE_REGISTRY_MODELING: VisualSiteRecord[] = [
  {
    view_id: "modeling.workflow.overview",
    module_id: "modeling",
    stop_id: "workflow",
    render_site: "packages/ui/components/ModelingWorkflowOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisModeling.tsx#workflow",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/modeling_workflow",
    // PGV-12 (честная коррекция refs): ответ GET /v1/session/modeling/
    // state несёт трассу сессии (context/revision/target) и per-model
    // фактуру; modeling_artifact_ref в ответе отсутствует -- refs не
    // фабрикуются (§6), артефактный ref результата -- execution.result_ref.
    required_refs: ["context_id", "data_revision", "target_column"],
    view_params: ["family_filter", "cohort", "modeling_stage", "diagnostic_filter", "applicability_filter", "baseline_filter", "availability_filter", "level_filter"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/modeling.workflow/1",
    export_status: "planned",
    tests: ["packages/ui/components/ModelingWorkflowOverview.test.tsx", "packages/ui/components/TsAnalysisModeling.test.tsx", REG_TEST],
    notes: "Научные таблицы workflow: модель/execution/folds/cohort (не controls/spinner, spec §5). PGV-12: «Скачать PNG» из GET /state (freeze в момент ответа).",
  },
  {
    view_id: "modeling.traceability.cards",
    module_id: "modeling",
    stop_id: "traceability",
    render_site: "packages/ui/components/ModelingTraceabilityOverview.tsx",
    mounted_at: "packages/ui/components/TsAnalysisModeling.tsx#traceability",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/modeling_traceability",
    // PGV-12: checkpoint ref момента подтверждения EDA handoff -- из
    // frozen context.checkpoint (не фабрикуется; PGV-12-коррекция:
    // event_refs в ответе /context отсутствует). Вид трассируемости --
    // research-поверхность контекста моделирования (scope research):
    // snapshot_id переносится в frozen data (extract), scope-refs
    // паспортных печатных видов -- PGV-13.
    required_refs: ["context_id", "data_revision", "target_column", "checkpoint_id"],
    view_params: ["node_filter"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/modeling.traceability/1",
    export_status: "planned",
    tests: ["packages/ui/components/ModelingTraceabilityOverview.test.tsx", "packages/ui/components/TsAnalysisModeling.test.tsx", REG_TEST],
    notes: "Карточки трассируемости узлов (trace-node); печатная форма решена в PGV-01 (html_cards → композиция). PGV-12: «Скачать PNG» из GET /context (freeze в момент ответа).",
  },
  {
    view_id: "modeling.backtest.comparison",
    module_id: "modeling",
    stop_id: "backtest",
    render_site: "packages/ui/components/BacktestComparisonChart.tsx",
    mounted_at: "packages/ui/components/TsAnalysisModeling.tsx#backtest",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/modeling_backtest",
    // PGV-12 (честная коррекция refs): срез session.modeling_artifacts
    // ['backtests'] не несёт id карточки/артефакта -- refs трассы
    // сессии; артефактный ref -- execution.result_ref (vr-...).
    required_refs: ["context_id", "data_revision", "target_column"],
    view_params: ["metric", "models", "folds", "modeling_tab"],
    applicability: "univariate",
    caption_schema: "pgv.caption/modeling.backtest/1",
    export_status: "planned",
    tests: ["packages/ui/components/BacktestComparisonChart.test.tsx", "packages/ui/components/TsAnalysisModeling.test.tsx", REG_TEST],
    notes: "Сравнение моделей по метрикам бэктеста (Bar); uncertainty/folds -- в подписи (spec §5). PGV-12: «Скачать PNG» (freeze -- sweep modeling_artifacts).",
  },
  {
    view_id: "modeling.backtest.oof",
    module_id: "modeling",
    stop_id: "backtest",
    render_site: "packages/ui/components/BacktestOofChart.tsx",
    mounted_at: "packages/ui/components/TsAnalysisModeling.tsx#backtest",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/modeling_backtest",
    required_refs: ["context_id", "data_revision", "target_column"],
    view_params: ["fold", "window", "model"],
    applicability: "univariate",
    caption_schema: "pgv.caption/modeling.backtest/1",
    export_status: "planned",
    tests: ["packages/ui/components/BacktestOofChart.test.tsx", REG_TEST],
    notes: "OOF-предсказания по fold'ам (Line); явные result refs/folds -- execution.result_ref + fold-состав frozen данных (spec §2). PGV-12: «Скачать PNG» (freeze -- sweep modeling_artifacts).",
  },
  {
    view_id: "modeling.panel.metrics",
    module_id: "modeling",
    stop_id: "panel",
    render_site: "packages/ui/components/TsAnalysisModeling.tsx#panel-entity-metrics",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/modeling_panel",
    // PGV-12 (AC14): entity scope -- dimensions.entity_ids из frozen
    // panel.entity_columns_order; entity_column -- имя колонки из
    // ЗАФИКСИРОВАННЫХ panel_columns сессии (без них панельный бэктест
    // не выполняется); panel_model_id -- из response.model_id.
    required_refs: ["context_id", "data_revision", "target_column", "panel_model_id", "entity_column"],
    view_params: ["entity"],
    applicability: "panel",
    caption_schema: "pgv.caption/modeling.panel/1",
    export_status: "planned",
    tests: ["packages/ui/components/TsAnalysisModeling.test.tsx", REG_TEST],
    notes: "Панельные модели FE/RE/Panel VAR/GMM: метрики по сущностям; panel entities не смешиваются (spec §9, PGV-AC14; dimensions.mode=panel). PGV-12: «Скачать PNG» из POST /panel/backtest.",
  },
  {
    view_id: "modeling.diagnostics.residuals",
    module_id: "modeling",
    stop_id: "diagnostics",
    // PGV-12 (честная коррекция поверхности): standalone
    // ResidualDiagnosticsPanel в UI v1 не смонтирован; отчёт диагностики
    // рендерится в workflow-обзоре (data-testid=diagnostics-report) --
    // печать следует смонтированной поверхности.
    render_site: "packages/ui/components/ModelingWorkflowOverview.tsx#diagnostics-report",
    mounted_at: "packages/ui/components/TsAnalysisModeling.tsx#diagnostics",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/modeling_diagnostics",
    // PGV-12: backtest_run_id -- ref OOF-источника отчёта (из ответа
    // POST /diagnostics); modeling_artifact_ref в ответе отсутствует.
    required_refs: ["context_id", "data_revision", "target_column", "backtest_run_id"],
    view_params: ["model"],
    applicability: "univariate",
    caption_schema: "pgv.caption/modeling.diagnostics/1",
    export_status: "planned",
    tests: ["packages/ui/components/ResidualDiagnosticsPanel.test.tsx", "packages/ui/components/ModelingWorkflowOverview.test.tsx", REG_TEST],
    notes: "Четыре теста по OOF (ljung_box/jarque_bera/arch_lm/durbin_watson) с lineage; standalone ResidualDiagnosticsPanel остаётся несмонтированным компонентом (честная маркировка), печатная поверхность -- workflow-обзор. PGV-12: «Скачать PNG» из POST /diagnostics.",
  },
];

// ── Реестр: Прогнозирование ──────────────────────────────────────

export const VISUAL_SITE_REGISTRY_FORECASTING: VisualSiteRecord[] = [
  {
    view_id: "forecasting.forecast.chart",
    module_id: "forecasting",
    stop_id: "forecast",
    render_site: "packages/ui/components/ForecastChart.tsx",
    mounted_at: "packages/ui/components/TsAnalysisForecasting.tsx#forecast",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/forecast_chart",
    required_refs: ["context_id", "data_revision", "target_column", "forecast_artifact_ref"],
    view_params: ["origin", "horizon", "alpha", "intervals", "history_window"],
    applicability: "univariate",
    caption_schema: "pgv.caption/forecast.chart/1",
    export_status: "planned",
    tests: ["packages/ui/components/ForecastChart.test.tsx", "packages/ui/components/TsAnalysisForecasting.test.tsx", "packages/ui/components/ForecastExportMenu.vars.test.ts", REG_TEST],
    notes: "Frozen origin/as-of, alpha/метод, inverse transform, интервалы — в подписи (spec §2/§5). PGV-12: PNG-кнопка ForecastExportMenu переехала на общий pipeline (serializeChartSvgSafe СВОГО узла + POST /visuals); CSV/JSON и recordClientExport audit сохранены (§10.1).",
  },
  {
    view_id: "forecasting.forecast.panel_chart",
    module_id: "forecasting",
    stop_id: "forecast",
    render_site: "packages/ui/components/TsAnalysisForecasting.tsx#panel-chart",
    renderer_kind: "recharts_svg",
    source_adapter: "pgv-03/forecast_chart",
    // PGV-12 (AC14): entity scope -- dimensions.entity_ids из frozen
    // ответа; entity_column -- из зафиксированных panel_columns сессии
    // (панельные ответы несут значения сущностей, не имя колонки).
    required_refs: ["context_id", "data_revision", "target_column", "panel_model_id", "entity_column"],
    view_params: ["entity", "origin", "horizon"],
    applicability: "panel",
    caption_schema: "pgv.caption/forecast.chart/1",
    export_status: "planned",
    tests: ["packages/ui/components/TsAnalysisForecasting.test.tsx", REG_TEST],
    notes: "Инлайн LineChart панельного прогноза (по-сущностной прогноз DeepAR-панели). PGV-12: «Скачать PNG» (dimensions.mode=panel).",
  },
  {
    view_id: "forecasting.forecast.panel_table",
    module_id: "forecasting",
    stop_id: "forecast",
    render_site: "packages/ui/components/TsAnalysisForecasting.tsx#panel-forecast-table",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/forecast_chart",
    required_refs: ["context_id", "data_revision", "target_column", "panel_model_id", "entity_column"],
    view_params: ["entity"],
    applicability: "panel",
    caption_schema: "pgv.caption/forecast.table/1",
    export_status: "planned",
    tests: ["packages/ui/components/TsAnalysisForecasting.test.tsx", REG_TEST],
    notes: "Таблица панельного прогноза (data-testid=panel-forecast-table). PGV-12: «Скачать PNG» (dimensions.mode=panel).",
  },
  {
    // PGV-00-FIX (F-P0C3, акт PGV-00-CERT): научные ветки «Наложение
    // прогнозов» и «Веер чувствительности» — представления артефактов
    // FORECAST-1 (не контролы); spec §5 включает comparisons в обязательный
    // охват Прогнозирования.
    view_id: "forecasting.forecast.comparison",
    module_id: "forecasting",
    stop_id: "forecast",
    render_site: "packages/ui/components/TsAnalysisForecasting.tsx#comparison-view",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/forecast_chart",
    // PGV-12: refs -- наложение НЕСКОЛЬКИХ артефактов, перечень
    // forecast_artifact_refs детерминирован (sorted, из frozen данных).
    required_refs: ["context_id", "data_revision", "forecast_artifact_refs"],
    view_params: ["model_name", "horizon"],
    applicability: "univariate",
    caption_schema: "pgv.caption/forecast.comparison/1",
    export_status: "planned",
    tests: ["packages/ui/components/TsAnalysisForecasting.test.tsx", REG_TEST],
    notes: "Наложение уже построенных прогнозов (data-testid=comparison-view): чипы научных прогонов model_name·horizon; сравнение — наложение артефактов без нового ранжирования (FORECAST-1 §5.6). Находка F-P0C3. PGV-12: «Скачать PNG» из POST /forecast/compare.",
  },
  {
    view_id: "forecasting.forecast.sensitivity",
    module_id: "forecasting",
    stop_id: "forecast",
    render_site: "packages/ui/components/TsAnalysisForecasting.tsx#sensitivity-view",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/forecast_chart",
    required_refs: ["context_id", "data_revision", "forecast_artifact_ref"],
    view_params: ["varied_axes", "param_space"],
    applicability: "univariate",
    caption_schema: "pgv.caption/forecast.sensitivity/1",
    export_status: "planned",
    tests: ["packages/ui/components/TsAnalysisForecasting.test.tsx", REG_TEST],
    notes: "Веер чувствительности (data-testid=sensitivity-view): комбинации param_space с финальными точками; усечение до 8 комбинаций честно помечено в UI. Находка F-P0C3. PGV-12: «Скачать PNG» из POST /forecast/{id}/sensitivity.",
  },
  // PGV-12: legacy клиентский PNG ForecastExportMenu переехал на
  // общий pipeline (§10.1) -- отдельный render site forecasting.forecast.
  // legacy_png СНЯТ С УЧЁТА (запись удалена): PNG меню морозится через
  // view forecasting.forecast.chart (serializeChartSvgSafe СВОЕГО узла),
  // downloadChartPng удалён; CSV/JSON и recordClientExport audit
  // сохранены (критерий §13). История пути -- worklog12/git.
  {
    view_id: "forecasting.accuracy.metrics",
    module_id: "forecasting",
    stop_id: "accuracy",
    render_site: "packages/ui/components/ForecastAccuracyPanel.tsx",
    mounted_at: "packages/ui/components/TsAnalysisForecasting.tsx#accuracy",
    renderer_kind: "html_cards",
    source_adapter: "pgv-03/forecast_accuracy",
    // PGV-01: data_revision обязателен (research-scope version, print schema).
    required_refs: ["context_id", "data_revision", "forecast_artifact_ref"],
    view_params: ["metric_set"],
    applicability: "univariate",
    caption_schema: "pgv.caption/forecast.accuracy/1",
    export_status: "planned",
    tests: ["packages/ui/components/ForecastAccuracyPanel.test.tsx", "packages/ui/components/TsAnalysisForecasting.test.tsx", REG_TEST],
    notes: "Метрики качества прогноза (dl-grid) + дисклеймер; честные null — «—».",
  },
  {
    view_id: "forecasting.monitoring.d12",
    module_id: "forecasting",
    stop_id: "monitoring",
    render_site: "packages/ui/components/MonitoringComparisonPanel.tsx",
    mounted_at: "packages/ui/components/DocumentationWorkspace.tsx#d12",
    renderer_kind: "html_table",
    source_adapter: "pgv-03/monitoring_d12",
    required_refs: ["research_run_id", "comparison_id", "forecast_vintage_ref", "actual_vintage_ref"],
    view_params: ["comparison_id"],
    applicability: "univariate+panel",
    caption_schema: "pgv.caption/forecast.d12/1",
    export_status: "planned",
    tests: ["packages/ui/components/doclog8-monitoring-ui.test.tsx", REG_TEST],
    notes: "D12 «Сверка прогноза с фактом»: frozen сверки, честные null (APE/MAPE/MASE), незрелые горизонты явным списком; смонтирована в «Документах исследования».",
  },
];

// ── Реестр: Задачи ───────────────────────────────────────────────

export const VISUAL_SITE_REGISTRY_TASKS: VisualSiteRecord[] = [
  {
    view_id: "tasks.causes.fold_importance",
    module_id: "tasks",
    stop_id: "causes",
    render_site: "packages/ui/components/TasksCauses.tsx",
    mounted_at: "apps/standalone/app/tasks/causes/page.tsx",
    renderer_kind: "mixed",
    source_adapter: "pgv-03/tasks_xai",
    required_refs: ["context_id", "data_revision", "target_column", "modeling_artifact_ref"],
    view_params: ["method"],
    applicability: "univariate",
    caption_schema: "pgv.caption/tasks.causes/1",
    export_status: "planned",
    tests: ["packages/ui/components/TasksCauses.test.tsx", REG_TEST],
    notes: "XAI «Причины»: агрегированные fold-importance (Bar) + таблица; granger/shap/pdp — not_computed не фабрикуется (spec §5).",
  },
];

// ── Сводный реестр ───────────────────────────────────────────────

export const VISUAL_SITE_REGISTRY: VisualSiteRecord[] = [
  ...VISUAL_SITE_REGISTRY_NAVIGATOR,
  ...VISUAL_SITE_REGISTRY_UPLOAD,
  ...VISUAL_SITE_REGISTRY_VALIDATION,
  ...VISUAL_SITE_REGISTRY_PREPROCESSING,
  ...VISUAL_SITE_REGISTRY_EDA,
  ...VISUAL_SITE_REGISTRY_MODELING,
  ...VISUAL_SITE_REGISTRY_FORECASTING,
  ...VISUAL_SITE_REGISTRY_TASKS,
];

// ── Явные исключения (spec §5: «Decoration exclusions имеют причины») ──

export const VISUAL_RENDER_SITE_EXCLUSIONS: VisualExclusionRecord[] = [
  {
    targets: ["packages/ui/components/PersonalAccountRuns.tsx"],
    reason_class: "controls",
    reason: "PA05: бизнес-список исследований, даты и availability действий кабинета; не научная таблица результатов и не render-site для PNG.",
  },
  {
    targets: ["packages/ui/components/PersonalAccountScreen.tsx"],
    reason_class: "controls",
    reason: "PA03: бизнес-таблица ресурсов и сроков личного аккаунта, не научная визуализация или результат исследования. Только этот компонент исключён из scientific render-sites.",
  },
  {
    // PGV-12 (честная коррекция поверхности diagnostics.residuals):
    // standalone панель диагностики существует и протестирована, но в
    // UI v1 НЕ смонтирована -- научных render sites в ней нет; печать
    // отчёта диагностики следует смонтированной поверхности
    // ModelingWorkflowOverview#diagnostics-report (реестр, PGV-12).
    targets: ["packages/ui/components/ResidualDiagnosticsPanel.tsx"],
    reason_class: "placeholder_soon",
    reason: "Standalone компонент диагностики остатков не смонтирован в UI v1 (честная маркировка §3.6); научная таблица диагностики печатается со смонтированной поверхности workflow-обзора -- modeling.diagnostics.residuals (PGV-12).",
  },
  {
    targets: [
      "packages/ui/components/HomeWavesBackground.tsx",
      "packages/ui/components/NavigatorWavesBackground.tsx",
      "packages/ui/components/DocumentationWavesBackground.tsx",
    ],
    reason_class: "decorative",
    reason: "Декоративные волны-фоны страниц (главная / Навигатор / Документы) — иллюстрация интерфейса без научных данных (spec §1: декоративные волны исключаются).",
  },
  {
    targets: ["packages/ui/components/NavigatorHero.tsx"],
    reason_class: "decorative",
    reason: "Декоративная иллюстрация-герой страницы «Знакомство с платформой».",
  },
  {
    targets: ["packages/ui/components/HomeFooter.tsx"],
    reason_class: "decorative",
    reason: "Футер главной страницы: svg-декор и градиентные плашки брендинга, не научная графика.",
  },
  {
    targets: ["packages/ui/components/AdminLogsDashboard.tsx", "packages/ui/components/DemoCampaignAdmin.tsx", "packages/ui/components/AdminResources.tsx", "packages/ui/components/AccountDiagnostics.tsx"],
    reason_class: "ops_admin",
    reason: "Операционные таблицы журналов/аудита/грантов администратора (DOCLOG-7) и ресурсных бюджетов демо-кампаний (AUTH-15), индивидуальных квот аккаунтов (ADMIN-RESOURCES), статусов/сроков доступа и кошелька (ARP-02 AccountDiagnostics); содержимое — технические события, не научные визуализации.",
  },
  {
    targets: ["packages/ui/components/DocumentationWorkspace.tsx"],
    reason_class: "controls",
    reason: "Каталог и контролы «Документов исследования» (список версий/действий); научное содержимое вынесено в зарегистрированные панели — D12 → forecasting.monitoring.d12; печатная композиция документов — общий DOCLOG-конвейер, не render-site UI.",
  },
  {
    targets: [
      "packages/ui/components/PreprocessingMissingManualEditor.tsx",
      "packages/ui/components/PreprocessingOutliersManualEditor.tsx",
      "packages/ui/components/DatasetViewEditor.tsx",
    ],
    reason_class: "interactive_editor",
    reason: "Интерактивные редакторы данных (виртуализированные сетки правки значений/колонок) — инструмент ввода, не печатная визуализация (MANUAL-MISSING-1/MANUAL-OUTLIERS-1/DATASET-VIEW-EDITOR-1).",
  },
  {
    targets: ["packages/ui/components/ForecastHistoryList.tsx"],
    reason_class: "operational_list",
    reason: "Операционная история forecast-заданий (очередь/статусы); научное содержимое прогноза зарегистрировано отдельно (ForecastChart/AccuracyPanel/panel_table).",
  },
  {
    targets: ["packages/ui/components/ModulePlaceholder.tsx"],
    reason_class: "placeholder_soon",
    reason: "Placeholder-маршруты «Скоро» (spec §1: placeholder/soon исключаются); появление научного содержимого = новая регистрация в реестре.",
  },
  {
    // PGV-00-FIX (F-P0C4): glob сужен с *Pipeline.tsx до двух семейств
    // мастеров — UploadAutoPreviewPipeline выведен из исключения и
    // зарегистрирован (navigator.upload.preview.schema).
    targets: [
      "packages/ui/components/Validation*Pipeline.tsx",
      "packages/ui/components/Preprocessing*Pipeline.tsx",
    ],
    reason_class: "controls",
    reason: "Мастера коррекций и описания методик Валидации/Предобработки (Validation*/Preprocessing* Pipeline) — контролы и параметры исправлений; научные результаты рендерят зарегистрированные Overview/Visualizations. Появление графика в мастере будет поймано pattern-сканом как unknown site. Сужено по F-P0C4 (акт PGV-00-CERT): UploadAutoPreviewPipeline — научная блок-схема пайплайна автопревью, зарегистрирована как navigator.upload.preview.schema, а не исключается.",
  },
  {
    // PGV-15 (спека §10.2): пикер/листинг печатных семейств «Документов
    // исследования» -- операционные таблицы версий/источников/статусов.
    // Научное содержимое печатных представлений P01/P02/V01 рендерит
    // серверный print-renderer контур (PGV-07/08/13/14) из frozen
    // payload, НЕ эти панели; таблицы пикера -- документный слой.
    targets: [
      "packages/ui/components/PassportDocumentsPanel.tsx",
      "packages/ui/components/PrintDocumentsPanel.tsx",
    ],
    reason_class: "operational_list",
    reason: "Пикер/листинг печатных документов PGV-15 (версии печатных ревизий, durable-источники паспортов, статусы jobs/renditions) -- операционные таблицы документного слоя; научная геометрия P01/P02/V01 рендерится print-renderer'ом из frozen inputs (PGV-13/14), а не этими панелями.",
  },
  {
    // SVIS-04: общие экранные primitives научных представлений --
    // переиспользуемые компоненты БЕЗ собственной сцены: не смонтированы
    // ни в один view реестра, данные и сцены приходят из будущих
    // подключений (SVIS-05+). Паттерны совпадают по техническим причинам:
    // recharts у ScientificChart (общий график), <table> у FigureFrame/
    // ScientificTable/ScientificChart -- sr-only ТЕКСТОВЫЕ альтернативы
    // (доступность, не научный рендер), inline-svg у ScientificHeatmap
    // (отрисовка по view-модели). Появление МОНТИРОВАННОЙ сцены на этих
    // компонентах обязано получить свою запись реестра в соответствующей
    // задаче SVIS-05+ -- pattern-скан это ловит и после монтажа.
    targets: [
      "packages/ui/components/scientific/FigureFrame.tsx",
      "packages/ui/components/scientific/ScientificChart.tsx",
      "packages/ui/components/scientific/ScientificHeatmap.tsx",
      "packages/ui/components/scientific/ScientificTable.tsx",
    ],
    reason_class: "placeholder_soon",
    reason: "SVIS-04: переиспользуемые primitives научных представлений (FigureFrame/ScientificChart/ScientificHeatmap/ScientificTable) без собственной сцены -- не смонтированы ни в один view реестра; таблицы внутри -- sr-only текстовые альтернативы доступности, не научный рендер; регистрация конкретных сцен происходит при подключении семейств SVIS-05+ (каждая сцена получит свою запись реестра).",
  },
  {
    // ACCESS-TARIFFS-PAGE (02.01.2027): публичная маркетинговая страница
    // «Доступ и тарифы» (/pricing, standalone-only). Единственный
    // pattern-совпадающий элемент — сравнительная таблица возможностей
    // тарифов (12 строк × 4 плана): статический информационный контент
    // из lib/pricing.ts (значения выводятся из PLAN_DEFINITIONS), без
    // научных данных и без исследования; печать этой страницы не
    // предусмотрена (v1 — статическая страница без API).
    targets: ["packages/ui/components/PricingPage.tsx"],
    reason_class: "controls",
    reason: "ACCESS-TARIFFS-PAGE: публичная страница «Доступ и тарифы» -- сравнительная таблица возможностей тарифов и статические Q/A, информационный маркетинговый контент без научных данных; не render-site для PNG, печать страницы не предусмотрена.",
  },
];

// ── Хелперы ──────────────────────────────────────────────────────

export function listVisualSiteViewIds(): string[] {
  return VISUAL_SITE_REGISTRY.map((site) => site.view_id);
}

export function getVisualSite(viewId: string): VisualSiteRecord | undefined {
  return VISUAL_SITE_REGISTRY.find((site) => site.view_id === viewId);
}

export function listVisualSitesByModule(moduleId: VisualModuleId): VisualSiteRecord[] {
  return VISUAL_SITE_REGISTRY.filter((site) => site.module_id === moduleId);
}

export interface VisualRegistrySummary {
  schema_version: string;
  total: number;
  modules: Record<VisualModuleId, number>;
  renderer_kinds: Record<VisualRendererKind, number>;
  export_statuses: Record<VisualExportStatus, number>;
}

/** Сводка реестра — denominator coverage для документа инвентаря и CERT. */
export function visualRegistrySummary(): VisualRegistrySummary {
  const modules = Object.fromEntries(VISUAL_MODULE_IDS.map((m) => [m, 0])) as Record<VisualModuleId, number>;
  const rendererKinds = Object.fromEntries(VISUAL_RENDERER_KINDS.map((k) => [k, 0])) as Record<VisualRendererKind, number>;
  const exportStatuses = Object.fromEntries(VISUAL_EXPORT_STATUSES.map((s) => [s, 0])) as Record<VisualExportStatus, number>;
  for (const site of VISUAL_SITE_REGISTRY) {
    modules[site.module_id] += 1;
    rendererKinds[site.renderer_kind] += 1;
    exportStatuses[site.export_status] += 1;
  }
  return {
    schema_version: PGV_REGISTRY_SCHEMA_VERSION,
    total: VISUAL_SITE_REGISTRY.length,
    modules,
    renderer_kinds: rendererKinds,
    export_statuses: exportStatuses,
  };
}

/** Сериализация реестра для JSON-твина (config/visual_registry.json). */
export function serializeVisualRegistry(): {
  schema_version: string;
  generated_from: string;
  pgv_task: string;
  registry_version: string;
  modules: Record<VisualModuleId, number>;
  total_sites: number;
  sites: VisualSiteRecord[];
  exclusions: VisualExclusionRecord[];
} {
  return {
    schema_version: PGV_REGISTRY_SCHEMA_VERSION,
    generated_from: "packages/ui/lib/visualExportRegistry.ts",
    pgv_task: "PGV-00",
    registry_version: visualRegistryVersion(),
    modules: visualRegistrySummary().modules,
    total_sites: VISUAL_SITE_REGISTRY.length,
    sites: VISUAL_SITE_REGISTRY,
    exclusions: VISUAL_RENDER_SITE_EXCLUSIONS,
  };
}

/**
 * PGV-16 COV-1 (spec §5 «Unknown/unmapped scientific site блокирует
 * CERT»): детерминированная версия реестра — 64-битный FNV-1a хэш
 * канонической сериализации сайтов. Без дат (байт-паритет
 * воспроизводим) и без node:crypto (файл входит в browser-бандл).
 * Python-гейт scripts/pgv16/coverage_gate.py пересчитывает ТОТ ЖЕ
 * хэш над тем же каноническим JSON — дрейф TS⇄JSON ловится гейтом.
 */
export function visualRegistryVersion(): string {
  // Хэш считается по байтам UTF-8 канонической JSON-сериализации
  // сайтов (JSON.stringify -- тот же канон, что в Python-гейте).
  return `pgv16-${fnv1a64Utf8(JSON.stringify(VISUAL_SITE_REGISTRY)).toString(16).padStart(16, "0")}`;
}

function fnv1a64Utf8(input: string): bigint {
  const bytes = new TextEncoder().encode(input);
  let hash = 0xcbf29ce484222325n;
  const fnvPrime = 0x100000001b3n;
  for (const byte of bytes) {
    hash ^= BigInt(byte);
    hash = (hash * fnvPrime) & 0xffffffffffffffffn;
  }
  return hash;
}

