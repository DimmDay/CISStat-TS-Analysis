// SVIS-00 — инвентарь научных сцен и корпус приёмки.
//
// Канонический источник истины (план upgrade_science_visual.md §6 SVIS-00,
// §8; корректировка спецификации spec_passport_graphics_visual.md §6.2).
// Модуль самодостаточен (без импортов, паттерн scientificPresentation.ts):
// действующий реестр pgv.visual_registry/1 передаётся параметром в
// buildSceneInventory/validateSceneInventory, поэтому модуль работает
// одинаково в ts-jest и в strip-types генераторе scripts/svis00.
//
// Знаменатель приёмки SOURCE/FREEZE/PRINT: каждая сцена (92 сайта реестра
// 1:1 + подвиды) имеет статус по каждой ступени лестницы и критерии-ссылки
// на сценарии §8 (sc01…sc23) и корпус именованных датасетов. Неизвестная
// сцена остаётся в знаменателе и блокирует полное закрытие (SVIS-CERT).
// Registry coverage (PGV-00/16) остаётся гейтом классификации маунтов и
// не выдаётся за проверку научного качества.

export const SCENE_INVENTORY_SCHEMA_VERSION = "pgv.scientific_scene_inventory/1";
export const SCENE_INVENTORY_GENERATED_FROM = "packages/ui/lib/scientificScenes.ts";
export const SCENE_INVENTORY_PGV_TASK = "SVIS-00";

export const SC_ACCEPTANCE_LADDER = ["SOURCE", "FREEZE", "PRINT"] as const;
export const SC_STATUS_VALUES = ["pending", "accepted", "not_applicable"] as const;
export const SC_SCENE_KINDS = ["view", "subview"] as const;
export const SC_SECTION_KINDS = [
  "recharts_svg",
  "inline_svg",
  "html_table",
  "html_heatmap",
  "html_cards",
] as const;
export const SC_CORPUS_SOURCE_KINDS = ["existing_generator", "existing_fixture", "recipe"] as const;
export const SC_PASSPORT_MODES = ["single", "set", "compare", "workflow"] as const;
export const SC_PASSPORT_UNIVERSES = ["single", "panel", "not_applicable"] as const;
export const SC_PASSPORT_STAGES = ["start", "validation", "exit", "modeling_entry", "panel_entry"];
export const SC_FUTURE_TASK_IDS = [
  "SVIS-00",
  "SVIS-01",
  "SVIS-02",
  "SVIS-03",
  "SVIS-04",
  "SVIS-05",
  "SVIS-06",
  "SVIS-07",
  "SVIS-08",
  "SVIS-09",
  "SVIS-10",
  "SVIS-11",
  "SVIS-12",
  "SVIS-13",
  "SVIS-14",
  "SVIS-15",
  "SVIS-16",
  "SVIS-CERT",
] as const;

/** 26 кодов нарушений; паритет TS/Python/twin держится общим корпусом мутаций. */
export const SC_VIOLATION_CODES = [
  "SC_V001_SCHEMA_VERSION_UNKNOWN",
  "SC_V002_SCENE_ID_DUPLICATE",
  "SC_V003_SCENE_ID_MALFORMED",
  "SC_V004_VIEW_REF_UNKNOWN",
  "SC_V005_REGISTRY_VIEW_UNCOVERED",
  "SC_V006_STATUS_UNKNOWN",
  "SC_V007_STATUS_REASON_MISSING",
  "SC_V008_CRITERIA_EMPTY",
  "SC_V009_CRITERIA_REF_UNKNOWN",
  "SC_V010_MIXED_SECTIONS_INVALID",
  "SC_V011_SECTION_KIND_UNKNOWN",
  "SC_V012_SECTION_ID_DUPLICATE",
  "SC_V013_CORPUS_RECORD_INVALID",
  "SC_V014_CORPUS_SOURCE_UNKNOWN",
  "SC_V015_SCENARIO_COVERED_BY_UNKNOWN",
  "SC_V016_SCENARIO_CATALOG_INVALID",
  "SC_V017_PASSPORT_MATRIX_INCOMPLETE",
  "SC_V018_PASSPORT_ROW_INVALID",
  "SC_V019_COUNTERS_MISMATCH",
  "SC_V020_FIELD_TYPE_INVALID",
  "SC_V021_FIELD_UNKNOWN",
  "SC_V022_ADAPTER_REF_UNKNOWN",
  "SC_V023_COMPONENT_REF_INVALID",
  "SC_V024_STATE_AXIS_INVALID",
  "SC_V025_DEMO_EXPORT_FORBIDDEN",
  "SC_V026_INVENTORY_VERSION_MISMATCH",
] as const;

/** §5.4/§1 плана: демо-предпросмотр не создаёт результат исследования. */
const DEMO_NOT_APPLICABLE_REASON =
  "static_demo: демо-предпросмотр не создаёт результат исследования; " +
  "экспорт демо запрещён до отдельного решения (план §1, SVIS-05)";
/** Паспорта фиксируются durable-слоем; V01-freeze к сайтам не применяется. */
const PASSPORT_FREEZE_REASON =
  "паспорта фиксируются durable-слоем снимков/checkpoints (PGV-04/13); " +
  "V01-freeze не применяется; приёмка SOURCE/FREEZE/PRINT — паспортная " +
  "вертикаль SVIS-16 (passport_matrix)";

// ---------------------------------------------------------------------------
// Структурные типы (самодостаточные; совместимы с VisualSiteRecord реестра).
// ---------------------------------------------------------------------------

export interface SceneRegistryViewLike {
  view_id: string;
  module_id: string;
  renderer_kind: string;
  applicability: string;
  render_site: string;
  renderer_component?: string;
  source_adapter: string;
  required_refs: string[];
  view_params: string[];
  tests: string[];
  notes?: string;
}

export type SceneStatus = "pending" | "accepted" | "not_applicable";

export interface SceneAcceptance {
  source: SceneStatus;
  freeze: SceneStatus;
  print: SceneStatus;
  reasons?: Partial<Record<"source" | "freeze" | "print", string>>;
}

export interface SceneStateAxis {
  axis_id: string;
  values: string[];
  default: string[];
  note?: string;
}

export interface SceneSection {
  section_id: string;
  kind: string;
  title: string;
}

export interface ScientificSceneRecord {
  scene_id: string;
  scene_kind: string;
  view_id: string;
  module_id: string;
  renderer_kind: string;
  applicability: string;
  component: string;
  renderer_component?: string;
  response_source: string;
  semantic_owner: string;
  view_params: string[];
  required_refs: string[];
  print_sections: string[];
  states: SceneStateAxis[];
  sections: SceneSection[];
  acceptance: SceneAcceptance;
  criteria: string[];
  tests: string[];
  notes?: string;
}

export interface CorpusRecord {
  corpus_id: string;
  title: string;
  source: { kind: string; reference: string; materialized?: string[] };
  covers_scenarios: string[];
  plan_ref?: string;
  expected_properties: string[];
  notes?: string;
}

export interface PassportMatrixRecord {
  matrix_id: string;
  title: string;
  object: string;
  stage: string | null;
  universe: string;
  mode: string;
  source: string;
  print_form: string;
  delivery: string;
  confirmation: string;
  acceptance: SceneAcceptance;
  criteria: string[];
  points: string[];
  notes?: string;
}

export interface ScenarioCoverageRef {
  kind: "corpus" | "scene" | "passport_matrix" | "future_task";
  id: string;
}

export interface ScenarioRecord {
  scenario_id: string;
  title: string;
  covered_by: ScenarioCoverageRef[];
}

export interface SceneCounters {
  registry_sites: number;
  view_scenes: number;
  subview_scenes: number;
  mixed_sites: number;
  mixed_sections: number;
  expandable_panel_views: number;
  corpus_datasets: number;
  passport_matrix_rows: number;
  scenarios: number;
  acceptance: Record<"source" | "freeze" | "print", Record<SceneStatus, number>>;
}

export interface ScientificSceneInventory {
  schema_version: string;
  inventory_version: string;
  generated_from: string;
  pgv_task: string;
  acceptance_ladder: string[];
  status_values: string[];
  scene_kinds: string[];
  section_kinds: string[];
  future_task_ids: string[];
  violation_codes: string[];
  counters: SceneCounters;
  scenes: ScientificSceneRecord[];
  corpus: CorpusRecord[];
  passport_matrix: PassportMatrixRecord[];
  scenario_catalog: ScenarioRecord[];
}

export interface SceneViolation {
  code: string;
  path: string;
  message: string;
}

// ---------------------------------------------------------------------------
// Секции 16 mixed-сайтов (состав сверен с фактическими компонентами).
// ---------------------------------------------------------------------------

const MIXED_SECTIONS_BY_VIEW: Record<string, SceneSection[]> = {
  "navigator.upload.passport.groups": [
    { section_id: "header", kind: "html_cards", title: "Заголовок паспорта и код фиксации POST /dataset/passport/start" },
    { section_id: "readiness_grid", kind: "html_cards", title: "4 предусловия расчёта паспорта с честными отказами" },
    { section_id: "pipeline_steps", kind: "html_cards", title: "4 шага пайплайна фиксации (prepare → fingerprint → calculate → append)" },
    { section_id: "property_stats", kind: "html_cards", title: "Группа «Статистика ряда»: basic_stats, infer_freq" },
    { section_id: "property_structure_trend", kind: "html_cards", title: "Группа «Структура и тренд»: ADF, R², slope, корреляции" },
    { section_id: "property_autocorr_season", kind: "html_cards", title: "Группа «Автокорреляция и сезонность»: Ljung-Box, STL, ACF" },
    { section_id: "property_distribution_spectrum", kind: "html_cards", title: "Группа «Распределение и спектр»: Jarque-Bera, Хёрст, FFT" },
    { section_id: "snapshot_chain", kind: "html_cards", title: "Цепочка снимков v1.0 → история паспортов" },
    { section_id: "errors_block", kind: "html_cards", title: "Честные отказы расчёта (короткий ряд, без изменений)" },
    { section_id: "caption", kind: "html_cards", title: "Честный статус применимости свойств" },
  ],
  "preprocessing.outliers.series_profile": [
    { section_id: "outlier_line", kind: "recharts_svg", title: "Ряд с пунктирными границами метода (Line + ReferenceLine ×2)" },
    { section_id: "outlier_histogram", kind: "recharts_svg", title: "Гистограмма с границами метода (Bar + ReferenceLine ×2)" },
    { section_id: "outlier_density", kind: "recharts_svg", title: "Плотность KDE (Area, gradient)" },
    { section_id: "outlier_boxplot", kind: "inline_svg", title: "BoxAndWhiskers ×2 («Выброс»/«Норма»), общий домен" },
  ],
  "preprocessing.regularity.gap_map": [
    { section_id: "regularity_intervals", kind: "recharts_svg", title: "Распределение интервалов + порог разрыва (модальный ×1.5)" },
    { section_id: "regularity_timeline", kind: "recharts_svg", title: "Таймлайн нарушений gap/duplicate/sort_violation (Scatter)" },
  ],
  "preprocessing.stationarity.overview": [
    { section_id: "header_summary", kind: "html_cards", title: "Консенсус до/после, ось/частота/метод, рекомендации" },
    { section_id: "series", kind: "recharts_svg", title: "Исходный уровень и ряд после преобразования (Line ×2)" },
    { section_id: "rolling", kind: "recharts_svg", title: "Rolling mean/σ до-после (Line ×4)" },
    { section_id: "tests", kind: "recharts_svg", title: "p-значения ADF/PP/ZA/KPSS до/после (Bar ×2) + α" },
    { section_id: "acf", kind: "recharts_svg", title: "ACF(1) до/после (Bar ×2) + доверительная граница" },
    { section_id: "candidates", kind: "html_table", title: "Таблица сравнения преобразований (метод/консенсус/потери/p)" },
  ],
  "preprocessing.spectral.periodogram": [
    { section_id: "header_summary", kind: "html_cards", title: "Чипы P*/подтверждение/энтропия + методология" },
    { section_id: "global", kind: "recharts_svg", title: "FFT-амплитуды и Hann-периодограмма (Line + Scatter пиков)" },
    { section_id: "welch", kind: "recharts_svg", title: "Welch PSD + доли мощности по диапазонам (Bar)" },
    { section_id: "wavelet", kind: "html_heatmap", title: "Скалограмма CWT (CSS-grid) + 3-ступенчатая легенда" },
    { section_id: "phase", kind: "recharts_svg", title: "Средняя фаза + 95% границы (Composed)" },
    { section_id: "candidates", kind: "html_table", title: "Таблица периодов-кандидатов (Power/SNR/ACF/сила/решение)" },
  ],
  "preprocessing.feature_eng.overview": [
    { section_id: "header_summary", kind: "html_cards", title: "Чипы признаков/lookback/спектр + рекомендация" },
    { section_id: "preview", kind: "recharts_svg", title: "Target + лаг/rolling/Fourier на правой оси (Line ×4)" },
    { section_id: "lags", kind: "recharts_svg", title: "Pearson corr по лагам с подкраской выбранных (Bar)" },
    { section_id: "availability", kind: "recharts_svg", title: "Покрытие признаков после warm-up top-20 (Bar)" },
    { section_id: "cycles", kind: "recharts_svg", title: "Календарные/Fourier циклы (Line ×N, панель при данных)" },
    { section_id: "catalog", kind: "html_table", title: "Каталог признаков: формула/lookback/known_in_advance/coverage" },
  ],
  "preprocessing.scaling.overview": [
    { section_id: "header_summary", kind: "html_cards", title: "Чипы рецепта/разброса/метода + рекомендация" },
    { section_id: "preview", kind: "recharts_svg", title: "Исходная и scaled серия (Line ×2, dual-axis)" },
    { section_id: "ranges", kind: "recharts_svg", title: "log10 σ до/после по колонкам (Bar ×2)" },
    { section_id: "distribution", kind: "recharts_svg", title: "Плотность до/после (Line ×2)" },
    { section_id: "correlations", kind: "html_table", title: "Изменение парных корреляций (Пара/До/После/Δ)" },
    { section_id: "methods", kind: "html_table", title: "Сравнение методов масштабирования (центр-масштаб/выбросы/контракт)" },
  ],
  "eda.correlation.acf_pacf": [
    { section_id: "header_summary", kind: "html_cards", title: "Порядок/частота/n + select макс. лага + предупреждения" },
    { section_id: "acf", kind: "recharts_svg", title: "ACF по лагам + 95% границы (Composed, Cell-подкраска)" },
    { section_id: "pacf", kind: "recharts_svg", title: "PACF по лагам + 95% границы (Composed)" },
    { section_id: "table", kind: "html_table", title: "Значения ACF/PACF и статусы по лагам" },
  ],
  "eda.ih.results": [
    { section_id: "header_summary", kind: "html_cards", title: "H(Y)/факторы/перестановки + 4 параметра расчёта" },
    { section_id: "ranking", kind: "recharts_svg", title: "R(Y|X) и R adj. со значимостью (Bar ×2)" },
    { section_id: "synergy", kind: "recharts_svg", title: "Прирост и ΔR взаимодействия до 8 пар (Bar ×2)" },
    { section_id: "table", kind: "html_table", title: "ResultsTable: Фактор/Тип/N/R/R adj./MI/H(X)/Бины/p-q (FDR)" },
  ],
  "eda.seasonality.spectrum": [
    { section_id: "header_summary", kind: "html_cards", title: "Порядок/частота/n/detrend/Hann + параметры" },
    { section_id: "fft", kind: "recharts_svg", title: "FFT-амплитуды с пиками (Composed)" },
    { section_id: "periodogram", kind: "recharts_svg", title: "Мощность периодограммы с пиками (Composed)" },
    { section_id: "phase", kind: "recharts_svg", title: "Средняя фаза + 95% границы (панель при кандидате)" },
    { section_id: "candidates", kind: "html_table", title: "Таблица периодов: энергия/SNR/ACF/сила/статус" },
  ],
  "eda.stationarity.tests": [
    { section_id: "header_summary", kind: "html_cards", title: "Консенсус + α/окно + предупреждения KPSS" },
    { section_id: "series", kind: "recharts_svg", title: "Ряд + rolling μ с ZA-разрывом (Composed)" },
    { section_id: "rolling_std", kind: "recharts_svg", title: "Rolling σ с границей разрыва" },
    { section_id: "pvalues", kind: "recharts_svg", title: "p-значения тестов с подкраской решения (Bar) + α" },
    { section_id: "tests", kind: "html_table", title: "ADF/PP/ZA/KPSS: H0/статистика/p/лаги/решение" },
  ],
  "eda.distribution.tests": [
    { section_id: "header_summary", kind: "html_cards", title: "Бейдж нормальности + форма/асимметрия/эксцесс + α/bins" },
    { section_id: "histogram", kind: "recharts_svg", title: "Гистограмма + нормальная форма (Composed)" },
    { section_id: "density", kind: "recharts_svg", title: "KDE + нормальная плотность (Line ×2)" },
    { section_id: "qq", kind: "recharts_svg", title: "QQ-plot: опорная прямая + квантили (Scatter)" },
    { section_id: "cdf", kind: "recharts_svg", title: "Эмпирическая CDF + нормальная (Line ×2)" },
    { section_id: "tests", kind: "html_table", title: "Shapiro/Jarque-Bera/Lilliefors: статистика/p/Холм/решение" },
  ],
  "eda.structural.breakpoints": [
    { section_id: "header_summary", kind: "html_cards", title: "CUSUM p/кандидаты/поддержано + α/сегмент/PELT-штраф" },
    { section_id: "regimes", kind: "recharts_svg", title: "Ряд + кусочно-линейная аппроксимация (Composed)" },
    { section_id: "cusum", kind: "recharts_svg", title: "CUSUM остатков + границы (Line ×3)" },
    { section_id: "sensitivity", kind: "recharts_svg", title: "PELT-точки × множитель штрафа (Scatter)" },
    { section_id: "segments", kind: "html_table", title: "Сегменты: период/N/среднее/σ/наклон" },
    { section_id: "candidates", kind: "html_table", title: "Кандидаты: Δ уровня/Δ наклона/RSS/p Холма/устойчивость" },
  ],
  "eda.validation_strategy.windows": [
    { section_id: "header_summary", kind: "html_cards", title: "Стратегия/h/folds/gap + 5 selects + методология" },
    { section_id: "folds", kind: "html_cards", title: "CSS-таймлайн полос Train/Gap/Test по каждому fold" },
    { section_id: "train", kind: "recharts_svg", title: "train_size по folds (Bar)" },
    { section_id: "alternatives", kind: "html_cards", title: "Карточки expanding/sliding/single с причинами" },
    { section_id: "table", kind: "html_table", title: "Границы folds (Fold/Train/N/Gap/Test/N)" },
  ],
  "eda.model_matrix.applicability": [
    { section_id: "header_summary", kind: "html_cards", title: "Задача/горизонт/spec_version + методология" },
    { section_id: "matrix", kind: "html_heatmap", title: "Матрица моделей×критерии со статус-ячейками + легенда" },
    { section_id: "families", kind: "recharts_svg", title: "Стек по семействам: candidates/conditional/blocked (Bar ×3)" },
    { section_id: "shortlist", kind: "html_cards", title: "Карточки shortlist: совместимость/backend/оговорки" },
    { section_id: "details", kind: "html_table", title: "Детальные выводы: модель/статус/блокирует/оговорки/backend" },
  ],
  "tasks.causes.fold_importance": [
    { section_id: "page_header", kind: "html_cards", title: "Заголовок «Причины» и подзаголовок драйверов" },
    { section_id: "methodology_badges", kind: "html_cards", title: "Бейджи «Когда использовать»/«Что нужно для запуска»" },
    { section_id: "methods_column", kind: "html_cards", title: "Радио-список XAI-методов с честными not_computed-причинами" },
    { section_id: "factors_column", kind: "html_cards", title: "Факторы с mean_share% + provenance бэктеста" },
    { section_id: "factor_detail_chart", kind: "recharts_svg", title: "Топ-12 mean_share с подсветкой выбранного (Bar)" },
    { section_id: "fold_table", kind: "html_table", title: "Per-fold важность выбранного фактора (fold/доля/hash)" },
  ],
};

// ---------------------------------------------------------------------------
// Переключаемые состояния (screen-axes поверх view_params реестра).
// ---------------------------------------------------------------------------

const EXPANDABLE_PANEL_VIEW_IDS = [
  "preprocessing.missing.overview",
  "preprocessing.outliers.overview",
  "preprocessing.decomposition.overview",
  "preprocessing.variance_stab.series",
  "preprocessing.variance_stab.rolling",
  "preprocessing.variance_stab.methods",
  "preprocessing.variance_stab.distribution",
  "preprocessing.variance_stab.diagnostics",
  "preprocessing.smoothing.overview",
  "preprocessing.stationarity.overview",
  "preprocessing.spectral.periodogram",
  "preprocessing.feature_eng.overview",
  "preprocessing.scaling.overview",
  "eda.descriptive.stats",
  "eda.descriptive.distribution.scatter",
  "eda.descriptive.distribution.histogram",
  "eda.descriptive.distribution.kde",
  "eda.correlation.acf_pacf",
  "eda.ih.results",
  "eda.ih.metrics_table",
  "eda.ih.conditional_map",
  "eda.seasonality.spectrum",
  "eda.stationarity.tests",
  "eda.distribution.tests",
  "eda.structural.breakpoints",
  "eda.validation_strategy.windows",
  "eda.feature_select.scores",
  "eda.feature_select.matrix",
  "eda.model_matrix.applicability",
  "tasks.causes.fold_importance",
];

const EXPANDABLE_AXIS: SceneStateAxis = {
  axis_id: "panel_display",
  values: ["normal", "expanded"],
  default: ["normal"],
  note: "ExpandableChartPanel: расширенный вид той же сцены; состав научных данных не меняется",
};

const VIEW_STATES_BY_ID: Record<string, SceneStateAxis[]> = {
  "upload.distribution.scatter": [
    {axis_id: "composition", values: ["single", "distribution-triptych/1"], default: ["distribution-triptych/1"], note: "PGV-DISTRIBUTION-3: один общий лист трёх графиков; single сохранён для истории"},
  ],
  "eda.correlation.acf_pacf": [
    { axis_id: "display", values: ["acf", "pacf", "table"], default: ["acf"], note: "переключаемое представление; секции acf/pacf/table" },
    { axis_id: "max_lags", values: ["20", "40", "60", "100"], default: ["20"], note: "параметр расчёта ACF/PACF" },
  ],
  "upload.chart.decomposition_series": [
    {
      axis_id: "components",
      values: ["trend", "seasonal", "cyclical", "resid"],
      default: ["trend", "seasonal"],
      note: "decomposition-toggle-*: видимые компоненты; скрытые не попадают в SVG/легенду",
    },
  ],
  "upload.overview.preview": [
    {
      axis_id: "overview_tab",
      values: ["preview", "full"],
      default: ["preview"],
      note: "вкладка «Типы колонок» — отдельная сцена upload.overview.tech_table",
    },
  ],
  "forecasting.forecast.panel_chart": [
    { axis_id: "panel_section", values: ["collapsed", "open"], default: ["collapsed"], note: "PanelForecastSection: свёрнут/развёрнут" },
    { axis_id: "entities_visible", values: ["subset", "all"], default: ["subset"], note: "visibleEntities: по-сущностные линии панели; по умолчанию первые 3" },
  ],
  "modeling.panel.metrics": [
    { axis_id: "panel_contour", values: ["collapsed", "open"], default: ["collapsed"], note: "PanelContourSection: свёрнут/развёрнут" },
  ],
};

// ---------------------------------------------------------------------------
// Критерии: ссылки на сценарии §8 (sc01…sc23) и корпус датасетов.
// ---------------------------------------------------------------------------

const CRITERIA_BY_SCENE_ID: Record<string, string[]> = {
  "navigator.upload.chart.series": ["sc06"],
  "navigator.upload.distribution.scatter": ["sc06"],
  "navigator.upload.distribution.histogram": ["sc06"],
  "navigator.upload.distribution.kde": ["sc06"],
  "navigator.upload.passport.groups": ["sc06"],
  "navigator.upload.preview.schema": ["sc06"],
  "navigator.upload.preview_5_5.rows": ["sc06"],
  "navigator.upload.tech_info.columns": ["sc06"],
  "navigator.upload.structure_confirm.detection": ["sc06"],
  "navigator.upload.quality_teaser.counters": ["sc06"],
  "navigator.upload.source.card": ["sc06"],
  "navigator.upload.formats.volume": ["sc06"],
  "navigator.validation.data_types.matrix": ["sc06"],
  "navigator.validation.formats.mask": ["sc06"],
  "navigator.validation.ranges.bounds": ["sc06"],
  "navigator.validation.consistency.rules": ["sc06"],
  "upload.overview.preview": ["sc07", "sc10", "sc13", "sc17"],
  "upload.overview.tech_table": ["sc05", "sc10", "sc13"],
  "upload.chart.series": ["sc01", "sc02", "sc03", "sc04", "sc05", "sc07", "sc13", "sc15", "sc17"],
  "upload.chart.decomposition_shares": ["sc08", "sc13"],
  "upload.chart.decomposition_series": ["sc08", "sc13", "sc15"],
  "upload.distribution.scatter": ["sc07", "sc13", "sc15"],
  "upload.distribution.histogram": ["sc07", "sc10", "sc13", "sc15"],
  "upload.distribution.kde": ["sc07", "sc11", "sc13", "sc15"],
  "upload.structure.schema": ["sc03", "sc13"],
  "upload.quality.teaser": ["sc02", "sc13"],
  "upload.passport.panel": ["sc18", "sc21"],
  "upload.passport.comparison": ["sc19", "sc20"],
  "validation.data_types.matrix": ["sc10", "sc13"],
  "validation.formats.chart": ["sc01", "sc04", "sc13", "sc15"],
  "validation.ranges.overview": ["sc10", "sc13"],
  "validation.consistency.overview": ["sc10", "sc13"],
  "validation.uniqueness.overview": ["sc10", "sc13"],
  "validation.inclusion.overview": ["sc10", "sc13"],
  "validation.referential.overview": ["sc10", "sc13"],
  "validation.text_quality.overview": ["sc10", "sc13"],
  "validation.regularity.overview": ["sc01", "sc02", "sc10", "sc13"],
  "validation.sufficiency.overview": ["sc10", "sc13"],
  "validation.passport.panel": ["sc18", "sc21"],
  "validation.passport.comparison": ["sc19", "sc20"],
  "preprocessing.missing.overview": ["sc02", "sc10", "sc15"],
  "preprocessing.missing.coverage_matrix": ["sc10", "sc11", "sc12"],
  "preprocessing.missing.correlation": ["sc10", "sc11"],
  "preprocessing.outliers.overview": ["sc10", "sc13"],
  "preprocessing.outliers.series_profile": ["sc10", "sc12", "sc13"],
  "preprocessing.regularity.overview": ["sc01", "sc02", "sc10"],
  "preprocessing.regularity.gap_map": ["sc01", "sc02", "sc12"],
  "preprocessing.decomposition.overview": ["sc08", "sc13", "sc15"],
  "preprocessing.variance_stab.series": ["sc08", "sc11", "sc15"],
  "preprocessing.variance_stab.rolling": ["sc08", "sc11", "sc15"],
  "preprocessing.variance_stab.methods": ["sc08", "sc15"],
  "preprocessing.variance_stab.distribution": ["sc08", "sc11", "sc15"],
  "preprocessing.variance_stab.diagnostics": ["sc10", "sc11"],
  "preprocessing.smoothing.overview": ["sc08", "sc12", "sc15"],
  "preprocessing.stationarity.overview": ["sc02", "sc10", "sc12", "sc15"],
  "preprocessing.spectral.periodogram": ["sc08", "sc11", "sc12"],
  "preprocessing.feature_eng.overview": ["sc05", "sc10", "sc12"],
  "preprocessing.scaling.overview": ["sc05", "sc08", "sc12", "sc15"],
  "preprocessing.passport.panel": ["sc18", "sc21"],
  "preprocessing.passport.comparison": ["sc19", "sc20"],
  "eda.descriptive.stats": ["sc05", "sc10", "sc13"],
  "eda.descriptive.distribution.scatter": ["sc07", "sc11", "sc13", "sc15"],
  "eda.descriptive.distribution.histogram": ["sc07", "sc10", "sc11", "sc13", "sc15"],
  "eda.descriptive.distribution.kde": ["sc07", "sc11", "sc13", "sc15"],
  "eda.correlation.acf_pacf": ["sc08", "sc09", "sc11", "sc12", "sc15"],
  "eda.ih.metrics_table": ["sc10", "sc11"],
  "eda.ih.conditional_map": ["sc10", "sc11"],
  "eda.ih.results": ["sc08", "sc10", "sc12"],
  "eda.seasonality.spectrum": ["sc04", "sc08", "sc12"],
  "eda.stationarity.tests": ["sc08", "sc10", "sc12", "sc15"],
  "eda.distribution.tests": ["sc09", "sc11", "sc12", "sc15"],
  "eda.structural.breakpoints": ["sc08", "sc10", "sc12"],
  "eda.feature_select.scores": ["sc08", "sc11"],
  "eda.feature_select.matrix": ["sc11", "sc12"],
  "eda.validation_strategy.windows": ["sc08", "sc10", "sc12"],
  "eda.model_matrix.applicability": ["sc08", "sc10", "sc12"],
  "eda.passport.panel": ["sc18", "sc21"],
  "eda.passport.comparison": ["sc19", "sc20"],
  "modeling.workflow.overview": ["sc10", "sc13"],
  "modeling.traceability.cards": ["sc10", "sc13"],
  "modeling.backtest.comparison": ["sc08", "sc09"],
  "modeling.backtest.oof": ["sc08", "sc09", "sc13"],
  "modeling.panel.metrics": ["sc03", "sc08", "sc10"],
  "modeling.diagnostics.residuals": ["sc09", "sc10"],
  "forecasting.forecast.chart": ["sc09", "sc13", "sc15", "sc17"],
  "forecasting.forecast.panel_chart": ["sc03", "sc08", "sc09"],
  "forecasting.forecast.panel_table": ["sc03", "sc10"],
  "forecasting.forecast.comparison": ["sc08", "sc09"],
  "forecasting.forecast.sensitivity": ["sc08", "sc09"],
  "forecasting.accuracy.metrics": ["sc09", "sc10"],
  "forecasting.monitoring.d12": ["sc02", "sc10", "sc13"],
  "tasks.causes.fold_importance": ["sc08", "sc10", "sc12"],
  "upload.overview.preview#full": ["sc07", "sc10", "sc13"],
};

/** Честные находки SVIS-00 о расхождениях реестра с фактической разметкой. */
const SCENE_NOTES_BY_ID: Record<string, string> = {
  "navigator.upload.passport.groups":
    "Находка SVIS-00: registry renderer_kind=mixed, фактическая разметка — только html_cards (0 графиков/таблиц); реестр не менялся, печатные секции cards",
  "preprocessing.regularity.gap_map":
    "Находка SVIS-00: обе секции recharts_svg; registry renderer_kind=mixed оставлен без изменений",
  "eda.stationarity.tests":
    "Находка SVIS-00: фактически BarChart×1 p-значений + Line×2; note реестра «Bar×3» расходится",
  "eda.validation_strategy.windows":
    "Находка SVIS-00: фактически BarChart×1 + CSS-таймлайн folds; note реестра «Bar×3» расходится",
  "preprocessing.spectral.periodogram":
    "Находка SVIS-00: глобальный спектр Line+Scatter (Composed); Bar — только Welch-диапазоны",
  "eda.distribution.tests":
    "Находка SVIS-00: фактический набор тестов shapiro/jarque_bera/lilliefors (KS отсутствует)",
};

// ---------------------------------------------------------------------------
// Корпус именованных синтетических датасетов (план §6 SVIS-00, §8).
// ---------------------------------------------------------------------------

const CORPUS_RECORDS: CorpusRecord[] = [
  {
    corpus_id: "corpus_regular_monthly_n150",
    title: "Регулярный месячный ряд (штатный генератор, n=150)",
    source: {
      kind: "existing_generator",
      reference: "dataset_forecast_monitor.py::generate_series (rng 20260916, 2013-01…2025-06, тренд+сезонность+шум)",
      materialized: [
        "docs/doclogcert_2026_10_26/samples/forecast_monitor_synthetic_n150.csv",
        "tests/fixtures/golden_dataset.csv",
      ],
    },
    covers_scenarios: ["sc13"],
    expected_properties: [
      "150 месячных наблюдений с фиксированным seed",
      "нет пропусков и выбросов по умолчанию",
      "детерминирован между Python- и TS-генераторами",
    ],
    notes: "Базовый датасет AUTH-CERT/PGV приёмок; create_golden_dataset.py даёт n=110 вариант",
  },
  {
    corpus_id: "corpus_irregular_intervals",
    title: "Нерегулярные даты с интервалами 1 и 30 дней",
    source: { kind: "recipe", reference: "даты с чередованием интервалов 1 и 30 дней; значения валидны без NaN" },
    covers_scenarios: ["sc01"],
    expected_properties: [
      "горизонтальные расстояния отражают шкалу времени, а не категории",
      "валидные пары без NaN",
    ],
  },
  {
    corpus_id: "corpus_missing_gaps",
    title: "NaN/NaT, пропущенный период, разрыв окна",
    source: {
      kind: "existing_fixture",
      reference: "tests/fixtures/sample_bad_data.csv + recipe: NaN/NaT, пропущенный период календаря, разрыв окна",
      materialized: ["tests/fixtures/sample_bad_data.csv"],
    },
    covers_scenarios: ["sc02"],
    expected_properties: [
      "причины и количества исключений известны (original_count честен)",
      "ложного непрерывного сигнала нет",
    ],
  },
  {
    corpus_id: "corpus_duplicate_dates",
    title: "Дубли одной даты в одном ряду",
    source: { kind: "recipe", reference: "даты 01.01, 01.01, 01.02, 01.02 со значениями 1, 100, 2, 200 (без entity)" },
    covers_scenarios: ["sc03"],
    expected_properties: [
      "повторное наблюдение и разные сущности различимы",
      "автоматическое усреднение запрещено",
    ],
  },
  {
    corpus_id: "corpus_panel_two_entities",
    title: "Панель: две сущности на одну дату",
    source: { kind: "recipe", reference: "entity-колонка с двумя значениями; обе сущности имеют одну дату" },
    covers_scenarios: ["sc03"],
    expected_properties: [
      "нет одной соединяющей линии через разные сущности",
      "агрегация только по явному решению",
    ],
  },
  {
    corpus_id: "corpus_multi_unit_features",
    title: "Два признака с одинаковыми числами и разными единицами",
    source: { kind: "recipe", reference: "две колонки с идентичными значениями и разными единицами измерения" },
    covers_scenarios: ["sc05"],
    expected_properties: [
      "смена признака меняет metadata/identity",
      "старый PNG не выдаётся под новой подписью",
    ],
  },
  {
    corpus_id: "corpus_derived_columns",
    title: "Производные колонки с provenance",
    source: { kind: "recipe", reference: "исходная колонка + производная (масштаб/лог/признак) с provenance метода" },
    covers_scenarios: ["sc05"],
    expected_properties: [
      "происхождение производной колонки явное",
      "единица после преобразования известна или честно unknown",
    ],
    notes: "Прогон SVIS-02 (provenance предобработки)",
  },
  {
    corpus_id: "corpus_constant_series",
    title: "Константный ряд (σ=0)",
    source: { kind: "recipe", reference: "ряд с постоянным значением; вариативность отсутствует" },
    covers_scenarios: ["sc11", "sc19"],
    expected_properties: [
      "KDE честно не определена",
      "нулевой знаменатель relative delta объясняется явно (passport_comparison)",
      "NA и 0 различимы",
    ],
  },
  {
    corpus_id: "corpus_negative_zero_crossing",
    title: "Отрицательные значения и границы интервала через ноль",
    source: { kind: "recipe", reference: "ряд с отрицательными значениями; прогнозные границы ниже/выше/через ноль; знакопеременная корреляция" },
    covers_scenarios: ["sc09", "sc11"],
    expected_properties: [
      "реальная лента между lower и upper",
      "отсутствующие bounds не становятся нулём",
      "signed domain/center палитры корректны",
    ],
  },
  {
    corpus_id: "corpus_long_russian_names",
    title: "Длинные русские названия датасета и признака",
    source: { kind: "recipe", reference: "названия датасета/признака >60 символов с кириллицей" },
    covers_scenarios: [],
    plan_ref: "план §6 SVIS-00 (корпус); читаемость подписей — критерий §5.3/SVIS-11",
    expected_properties: [
      "подписи переносятся без обрезки",
      "колонтитул/заголовки не перекрывают научное содержание",
    ],
  },
  {
    corpus_id: "corpus_large_volume",
    title: "Большой объём выше потолка preview",
    source: { kind: "recipe", reference: "ряд >=50000 строк с LTTB/оконным ограничением" },
    covers_scenarios: ["sc07"],
    expected_properties: [
      "исходный объём, пригодная выборка и показанные точки различаются",
      "ограничения сообщаются фактически",
    ],
  },
  {
    corpus_id: "corpus_db_truncation",
    title: "DB-источник с усечением head/tail",
    source: { kind: "recipe", reference: "DB-загрузка с preview-лимитом: первые/последние строки, пропуск середины обозначен" },
    covers_scenarios: ["sc07"],
    expected_properties: [
      "пропуск середины обозначен явно",
      "truncation не выдаётся за полный ряд",
    ],
  },
  {
    corpus_id: "corpus_legacy_v1_snapshot",
    title: "Старый снимок v1 (legacy)",
    source: {
      kind: "existing_fixture",
      reference: "tests/fixtures/scientific_presentation/legacy_visual_result_v1.json, legacy_print_snapshot_v1.json",
      materialized: [
        "tests/fixtures/scientific_presentation/legacy_visual_result_v1.json",
        "tests/fixtures/scientific_presentation/legacy_print_snapshot_v1.json",
      ],
    },
    covers_scenarios: ["sc16"],
    expected_properties: [
      "legacy не получает новые метаданные задним числом",
      "ограничения legacy объяснены (mapped/unresolved)",
    ],
  },
  {
    corpus_id: "corpus_timezone_annual",
    title: "Годовые метки, date-only, UTC и не-UTC timezone",
    source: { kind: "recipe", reference: "четыре ряда: годовые метки, date-only, UTC, не-UTC timezone" },
    covers_scenarios: ["sc04"],
    expected_properties: [
      "метка/наблюдение не переезжают в другой период",
      "подписи дат детерминированы",
    ],
  },
];

// ---------------------------------------------------------------------------
// Каталог §8 «Минимальный общий acceptance-корпус» (23 сценария).
// ---------------------------------------------------------------------------

const SCENARIO_RECORDS: ScenarioRecord[] = [
  { scenario_id: "sc01", title: "Нерегулярные даты с интервалами 1 и 30 дней: расстояния отражают шкалу времени", covered_by: [
    { kind: "corpus", id: "corpus_irregular_intervals" },
    { kind: "scene", id: "upload.chart.series" },
    { kind: "scene", id: "validation.formats.chart" },
    { kind: "scene", id: "preprocessing.regularity.overview" },
  ] },
  { scenario_id: "sc02", title: "NaN/NaT, пропущенный период, разрыв окна: причины и количества известны", covered_by: [
    { kind: "corpus", id: "corpus_missing_gaps" },
    { kind: "scene", id: "upload.quality.teaser" },
    { kind: "scene", id: "preprocessing.missing.overview" },
    { kind: "scene", id: "preprocessing.stationarity.overview" },
  ] },
  { scenario_id: "sc03", title: "Дубли и две entity на одной дате: нет соединяющей линии без явного решения", covered_by: [
    { kind: "corpus", id: "corpus_duplicate_dates" },
    { kind: "corpus", id: "corpus_panel_two_entities" },
    { kind: "scene", id: "upload.structure.schema" },
    { kind: "scene", id: "modeling.panel.metrics" },
  ] },
  { scenario_id: "sc04", title: "Год, date-only, UTC и другая timezone: метки не переезжают в другой период", covered_by: [
    { kind: "corpus", id: "corpus_timezone_annual" },
    { kind: "scene", id: "upload.chart.series" },
    { kind: "scene", id: "eda.seasonality.spectrum" },
  ] },
  { scenario_id: "sc05", title: "2 признака с одинаковыми числами и разными единицами: identity меняется", covered_by: [
    { kind: "corpus", id: "corpus_multi_unit_features" },
    { kind: "corpus", id: "corpus_derived_columns" },
    { kind: "scene", id: "upload.overview.tech_table" },
    { kind: "scene", id: "eda.descriptive.stats" },
  ] },
  { scenario_id: "sc06", title: "Dataset/source неизвестны или источник синтетический: честная маркировка", covered_by: [
    { kind: "corpus", id: "corpus_regular_monthly_n150" },
    { kind: "scene", id: "navigator.upload.chart.series" },
    { kind: "future_task", id: "SVIS-05" },
  ] },
  { scenario_id: "sc07", title: "LTTB/window/DB limit/head-tail: объём, выборка и показанные точки различаются", covered_by: [
    { kind: "corpus", id: "corpus_large_volume" },
    { kind: "corpus", id: "corpus_db_truncation" },
    { kind: "scene", id: "upload.overview.preview" },
    { kind: "scene", id: "upload.distribution.scatter" },
    { kind: "scene", id: "upload.overview.preview#full" },
  ] },
  { scenario_id: "sc08", title: "Toggle серий, ACF→PACF, сортировка таблицы, entity/filter: frozen selection соответствует экрану", covered_by: [
    { kind: "scene", id: "eda.correlation.acf_pacf" },
    { kind: "scene", id: "upload.chart.decomposition_series" },
    { kind: "scene", id: "forecasting.forecast.panel_chart" },
    { kind: "scene", id: "modeling.panel.metrics" },
    { kind: "scene", id: "eda.validation_strategy.windows" },
  ] },
  { scenario_id: "sc09", title: "Forecast bounds ниже/выше/через ноль, alpha≠0.05: реальный интервал и уровень", covered_by: [
    { kind: "corpus", id: "corpus_negative_zero_crossing" },
    { kind: "scene", id: "forecasting.forecast.chart" },
    { kind: "scene", id: "modeling.backtest.oof" },
    { kind: "scene", id: "eda.distribution.tests" },
  ] },
  { scenario_id: "sc10", title: "Таблица с 1/4/20 колонками и null: заголовки, единицы, NA, точность", covered_by: [
    { kind: "scene", id: "upload.overview.preview" },
    { kind: "scene", id: "validation.data_types.matrix" },
    { kind: "scene", id: "modeling.workflow.overview" },
    { kind: "scene", id: "forecasting.monitoring.d12" },
  ] },
  { scenario_id: "sc11", title: "Signed correlation / доля / NA / constant matrix: domain/center/palette, NA≠0", covered_by: [
    { kind: "corpus", id: "corpus_constant_series" },
    { kind: "scene", id: "preprocessing.missing.coverage_matrix" },
    { kind: "scene", id: "eda.feature_select.matrix" },
    { kind: "scene", id: "eda.ih.conditional_map" },
  ] },
  { scenario_id: "sc12", title: "Mixed с двумя chart sections и таблицей: каждая секция со своим ID/контентом", covered_by: [
    { kind: "scene", id: "preprocessing.stationarity.overview" },
    { kind: "scene", id: "eda.ih.results" },
    { kind: "scene", id: "tasks.causes.fold_importance" },
    { kind: "scene", id: "navigator.upload.passport.groups" },
    { kind: "future_task", id: "SVIS-10" },
  ] },
  { scenario_id: "sc13", title: "Fresh upload, restore, старый UI после обновления данных: result token/CAS ловит смешение", covered_by: [
    { kind: "corpus", id: "corpus_regular_monthly_n150" },
    { kind: "scene", id: "upload.chart.series" },
    { kind: "future_task", id: "SVIS-13" },
  ] },
  { scenario_id: "sc14", title: "A4 после figure, изменение только подписи/единицы: новая версия печатного входа", covered_by: [
    { kind: "passport_matrix", id: "pm-17-profile-choice" },
    { kind: "future_task", id: "SVIS-09" },
    { kind: "future_task", id: "SVIS-11" },
  ] },
  { scenario_id: "sc15", title: "Узкий экран/expanded и A4: научное содержание одинаково, layout не влияет на выборку", covered_by: [
    { kind: "scene", id: "eda.correlation.acf_pacf" },
    { kind: "scene", id: "preprocessing.stationarity.overview" },
    { kind: "future_task", id: "SVIS-04" },
  ] },
  { scenario_id: "sc16", title: "Старый snapshot v1 после обновления: не меняется и не дополняется задним числом", covered_by: [
    { kind: "corpus", id: "corpus_legacy_v1_snapshot" },
    { kind: "future_task", id: "SVIS-09" },
  ] },
  { scenario_id: "sc17", title: "Верхний колонтитул V01/P01/P02, включая продолжения/gap-страницу: дословно, один раз на страницу", covered_by: [
    { kind: "passport_matrix", id: "pm-01-p01-single-start" },
    { kind: "passport_matrix", id: "pm-06-p01-set-trajectory" },
    { kind: "passport_matrix", id: "pm-08-p02-compare-checkpoint" },
    { kind: "scene", id: "upload.chart.series" },
    { kind: "future_task", id: "SVIS-10" },
  ] },
  { scenario_id: "sc18", title: "Start/validation/exit/modeling_entry и panel_entry, несколько версий: каждый скачивается отдельно, single не подменяется latest или D02", covered_by: [
    { kind: "passport_matrix", id: "pm-01-p01-single-start" },
    { kind: "passport_matrix", id: "pm-04-p01-single-modeling_entry" },
    { kind: "passport_matrix", id: "pm-05-p01-single-panel_entry" },
    { kind: "passport_matrix", id: "pm-10-p01-history-version" },
    { kind: "passport_matrix", id: "pm-18-d02-not-p01" },
    { kind: "scene", id: "upload.passport.panel" },
  ] },
  { scenario_id: "sc19", title: "Comparison на остановке и историческая пара/траектория: те же ordered refs, direction, дельты; нулевой базис объяснён", covered_by: [
    { kind: "passport_matrix", id: "pm-08-p02-compare-checkpoint" },
    { kind: "passport_matrix", id: "pm-09-p02-compare-two-refs" },
    { kind: "passport_matrix", id: "pm-11-p02-history-pair" },
    { kind: "scene", id: "upload.passport.comparison" },
  ] },
  { scenario_id: "sc20", title: "P01/P02 single-page/multi-page и комплект из одного паспорта: формат определяется output_format", covered_by: [
    { kind: "passport_matrix", id: "pm-01-p01-single-start" },
    { kind: "passport_matrix", id: "pm-06-p01-set-trajectory" },
    { kind: "passport_matrix", id: "pm-07-p01-set-explicit-refs" },
    { kind: "future_task", id: "SVIS-16" },
  ] },
  { scenario_id: "sc21", title: "Паспорта до подтверждения EDA, исторический комплект без checkpoint: без выдуманного modeling_entry", covered_by: [
    { kind: "passport_matrix", id: "pm-07-p01-set-explicit-refs" },
    { kind: "future_task", id: "SVIS-16" },
  ] },
  { scenario_id: "sc22", title: "Готовый P01/P02 после reload/restore/возврата в Документы: файл и metadata JSON доступны повторно", covered_by: [
    { kind: "passport_matrix", id: "pm-16-metadata-after-reload" },
    { kind: "future_task", id: "SVIS-16" },
  ] },
  { scenario_id: "sc23", title: "Audit/store failure, malicious SVG, timeout/disconnect: нет выдачи bytes, науки на export и ложного settlement", covered_by: [
    { kind: "future_task", id: "SVIS-13" },
    { kind: "future_task", id: "SVIS-CERT" },
  ] },
];

// ---------------------------------------------------------------------------
// Паспортная матрица §5.5 (SVIS-16): объект/версия/стадия/confirmation →
// rs-ref → P01/P02 → профиль/ревизия → готовый PNG/ZIP/JSON.
// ---------------------------------------------------------------------------

const PM_PENDING: SceneAcceptance = { source: "pending", freeze: "pending", print: "pending" };

const PASSPORT_MATRIX_RECORDS: PassportMatrixRecord[] = [
  {
    matrix_id: "pm-01-p01-single-start",
    title: "P01 single: паспорт «Загрузка» (start)",
    object: "паспорт свойств ряда стадии start",
    stage: "start",
    universe: "single",
    mode: "single",
    source: "POST /dataset/passport/start → durable rs-record pgv-passport:{snapshot_id}",
    print_form: "P01",
    delivery: "PNG либо ZIP страниц + metadata JSON (output_format решает)",
    confirmation: "created (reused при равном fingerprint)",
    acceptance: PM_PENDING,
    criteria: ["sc17", "sc18", "sc20"],
    points: ["builders P01 pgv.passport_documents/3", "profile входит в identity"],
  },
  {
    matrix_id: "pm-02-p01-single-validation",
    title: "P01 single: паспорт «Валидация» (validation)",
    object: "паспорт свойств ряда стадии validation",
    stage: "validation",
    universe: "single",
    mode: "single",
    source: "POST /dataset/passport/validation → durable rs-record",
    print_form: "P01",
    delivery: "PNG либо ZIP + metadata JSON",
    confirmation: "created",
    acceptance: PM_PENDING,
    criteria: ["sc18", "sc20"],
    points: ["метаданные фактического снимка после валидации"],
  },
  {
    matrix_id: "pm-03-p01-single-exit",
    title: "P01 single: паспорт «Предобработка» (exit)",
    object: "паспорт свойств ряда стадии exit",
    stage: "exit",
    universe: "single",
    mode: "single",
    source: "POST /dataset/passport/exit → durable rs-record",
    print_form: "P01",
    delivery: "PNG либо ZIP + metadata JSON",
    confirmation: "created",
    acceptance: PM_PENDING,
    criteria: ["sc18", "sc20"],
    points: ["исходные/производные единицы и capture-time"],
  },
  {
    matrix_id: "pm-04-p01-single-modeling_entry",
    title: "P01 single: паспорт «Для моделирования» (modeling_entry)",
    object: "паспорт стадии modeling_entry + выбранное подтверждение",
    stage: "modeling_entry",
    universe: "single",
    mode: "single",
    source: "durable rs-record исходного снимка; подтверждение — отдельно (не четвёртый паспорт)",
    print_form: "P01",
    delivery: "PNG либо ZIP + metadata JSON",
    confirmation: "created | reused (явный факт выбранного подтверждения)",
    acceptance: PM_PENDING,
    criteria: ["sc18", "sc20"],
    points: ["§5.5: физический снимок + факт подтверждения"],
  },
  {
    matrix_id: "pm-05-p01-single-panel_entry",
    title: "P01 single: панельный паспорт (panel_entry)",
    object: "панельный снимок + подтверждение panel_entry",
    stage: "panel_entry",
    universe: "panel",
    mode: "single",
    source: "POST /v1/session/modeling/panel/passport[/confirm] → durable rs-record",
    print_form: "P01",
    delivery: "PNG либо ZIP + metadata JSON",
    confirmation: "created (unchanged=False по конвенции подтверждения)",
    acceptance: PM_PENDING,
    criteria: ["sc18", "sc20"],
    points: ["entity/date/target и охват сущностей явны; не смешивать с single-universe"],
  },
  {
    matrix_id: "pm-06-p01-set-trajectory",
    title: "P01 set: комплект траектории по checkpoint",
    object: "frozen stage_refs подтверждения (start/validation/exit/panel)",
    stage: null,
    universe: "not_applicable",
    mode: "set",
    source: "checkpoint_id → frozen stage_refs; missing → явные gap-записи",
    print_form: "P01",
    delivery: "ZIP комплект (mode=set сохраняет формат комплекта)",
    confirmation: "checkpoint + flags created/reused",
    acceptance: PM_PENDING,
    criteria: ["sc17", "sc19", "sc20"],
    points: ["stage-alias дедупликация по snapshot_ref", "каждый физический паспорт с новой страницы"],
  },
  {
    matrix_id: "pm-07-p01-set-explicit-refs",
    title: "P01 set: комплект явно выбранных rs-ref без checkpoint",
    object: "явные snapshot_refs (накопленные паспорта до EDA)",
    stage: null,
    universe: "not_applicable",
    mode: "set",
    source: "snapshot_refs (API поддерживает; UI добавляет SVIS-16)",
    print_form: "P01",
    delivery: "ZIP комплект + metadata JSON",
    confirmation: "не фабрикуется (отсутствующие подтверждения не выдумываются)",
    acceptance: PM_PENDING,
    criteria: ["sc20", "sc21"],
    points: ["не смешивать с checkpoint-траекторией"],
  },
  {
    matrix_id: "pm-08-p02-compare-checkpoint",
    title: "P02 compare: сравнение по checkpoint-траектории",
    object: "frozen comparison траектории",
    stage: null,
    universe: "not_applicable",
    mode: "compare",
    source: "checkpoint_id → frozen pgv.passport_comparison/1",
    print_form: "P02",
    delivery: "PNG либо ZIP + metadata JSON",
    confirmation: "confirmation печатается отдельной строкой",
    acceptance: PM_PENDING,
    criteria: ["sc17", "sc19"],
    points: ["нулевой знаменатель relative delta объясняется явно"],
  },
  {
    matrix_id: "pm-09-p02-compare-two-refs",
    title: "P02 compare: ровно два явных снимка (направление A→B)",
    object: "пара исторических/текущих rs-ref",
    stage: null,
    universe: "not_applicable",
    mode: "compare",
    source: "snapshot_refs (ровно 2); направление A→B показано",
    print_form: "P02",
    delivery: "PNG либо ZIP + metadata JSON",
    confirmation: "n/a",
    acceptance: PM_PENDING,
    criteria: ["sc19"],
    points: ["context/target/schema/universe и ограничения сопоставимости"],
  },
  {
    matrix_id: "pm-10-p01-history-version",
    title: "P01 single: историческая версия из истории паспортов",
    object: "выбранный исторический rs-ref",
    stage: null,
    universe: "not_applicable",
    mode: "single",
    source: "list_passport_snapshots → выбранный rs-ref (без «последнего» по умолчанию)",
    print_form: "P01",
    delivery: "PNG либо ZIP + metadata JSON",
    confirmation: "исторический факт снимка",
    acceptance: PM_PENDING,
    criteria: ["sc18"],
    points: ["доступ не зависит от активного DataFrame/current-context CAS"],
  },
  {
    matrix_id: "pm-11-p02-history-pair",
    title: "P02 compare: историческая пара версий",
    object: "две исторические версии",
    stage: null,
    universe: "not_applicable",
    mode: "compare",
    source: "два явных rs-ref из истории",
    print_form: "P02",
    delivery: "PNG либо ZIP + metadata JSON",
    confirmation: "n/a",
    acceptance: PM_PENDING,
    criteria: ["sc19"],
    points: ["N-way UI не обещается без отдельного решения"],
  },
  {
    matrix_id: "pm-12-reused-confirmation",
    title: "Reused-подтверждение без дубликата физического паспорта",
    object: "modeling_entry reused-алиас исходного снимка",
    stage: "modeling_entry",
    universe: "single",
    mode: "workflow",
    source: "checkpoint.flags.reused=true → тот же физический rs-ref (AC11)",
    print_form: "P01",
    delivery: "подтверждение печатается отдельно, копия не создаётся",
    confirmation: "reused",
    acceptance: PM_PENDING,
    criteria: ["sc18"],
    points: ["reused ≠ unchanged: ссылка на физический источник"],
  },
  {
    matrix_id: "pm-13-unchanged-tristate",
    title: "Unchanged tri-state с основанием (VIS-02)",
    object: "confirmation.unchanged true/false/unknown",
    stage: "modeling_entry",
    universe: "single",
    mode: "workflow",
    source: "unchanged_basis: доказательство refs > явный флаг > неизвестность",
    print_form: "P01",
    delivery: "честные фразы трёх состояний в печати",
    confirmation: "unchanged: true/false/null + основание",
    acceptance: PM_PENDING,
    criteria: ["sc19"],
    points: ["явный false не превращается в true"],
  },
  {
    matrix_id: "pm-14-panel-build-confirm",
    title: "Панельный паспорт: build → confirm → скачивание сохранённого источника",
    object: "PanelContourSection workflow",
    stage: "panel_entry",
    universe: "panel",
    mode: "workflow",
    source: "POST panel/passport → facts → POST panel/passport/confirm",
    print_form: "P01",
    delivery: "P01 сохранённого панельного снимка/подтверждения",
    confirmation: "panel-entry-confirmed",
    acceptance: PM_PENDING,
    criteria: ["sc18"],
    points: ["экспорт не запускает capture автоматически"],
  },
  {
    matrix_id: "pm-15-set-partial-gaps",
    title: "Missing/corrupt в комплекте: partial с явными gap-записями",
    object: "комплект с отсутствующим/повреждённым снимком",
    stage: null,
    universe: "not_applicable",
    mode: "set",
    source: "content_status missing_artifact|corrupt → gap-записи",
    print_form: "P01",
    delivery: "partial-форма без выдуманных значений",
    confirmation: "n/a",
    acceptance: PM_PENDING,
    criteria: ["sc20"],
    points: ["uniform-detail нормализация, без фабрикации паспорта"],
  },
  {
    matrix_id: "pm-16-metadata-after-reload",
    title: "Metadata JSON и основной файл после reload (F21)",
    object: "готовый P01/P02 job",
    stage: null,
    universe: "not_applicable",
    mode: "workflow",
    source: "ready job metadata_url + повторный листинг документов",
    print_form: "P01",
    delivery: "основной файл + metadata JSON доступны повторно; новые jobs чтением не создаются",
    confirmation: "n/a",
    acceptance: PM_PENDING,
    criteria: ["sc22"],
    points: ["sidecar и main-job listing собираются разными путями — риск F21"],
  },
  {
    matrix_id: "pm-17-profile-choice",
    title: "Явный выбор профиля печати (A4 portrait/landscape/figure)",
    object: "профиль печатной формы",
    stage: null,
    universe: "not_applicable",
    mode: "workflow",
    source: "profileId в builder identity; сейчас default figure-landscape",
    print_form: "P01",
    delivery: "выбор сохраняется в документе/preview",
    confirmation: "n/a",
    acceptance: PM_PENDING,
    criteria: ["sc14", "sc20"],
    points: ["целевой default P01/P02 — A4 portrait (SVIS-11/16)"],
  },
  {
    matrix_id: "pm-18-d02-not-p01",
    title: "D02 не подменяет P01 (AC22)",
    object: "D-каталог D02 «Паспорт источника»",
    stage: null,
    universe: "not_applicable",
    mode: "workflow",
    source: "kinds=[D02] rs-записи — самостоятельный вид D-каталога",
    print_form: "P01",
    delivery: "single не подменяется latest или D02",
    confirmation: "n/a",
    acceptance: PM_PENDING,
    criteria: ["sc18"],
    points: ["явная подпись разведения D02/P01 + тест-гвард"],
  },
];

// ---------------------------------------------------------------------------
// Помощники версии (тот же FNV-1a/64 канон, что у реестра PGV-16).
// ---------------------------------------------------------------------------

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

/** Версия инвентаря — FNV-1a/64 канонической сериализации ядра данных. */
export function sceneInventoryVersion(core: {
  scenes: ScientificSceneRecord[];
  corpus: CorpusRecord[];
  passport_matrix: PassportMatrixRecord[];
  scenario_catalog: ScenarioRecord[];
}): string {
  const canonical = JSON.stringify({
    scenes: core.scenes,
    corpus: core.corpus,
    passport_matrix: core.passport_matrix,
    scenario_catalog: core.scenario_catalog,
  });
  return `sv00-${fnv1a64Utf8(canonical).toString(16).padStart(16, "0")}`;
}

const SECTION_PRINT_KIND: Record<string, string> = {
  recharts_svg: "chart",
  inline_svg: "chart",
  html_table: "table",
  html_heatmap: "heatmap",
  html_cards: "cards",
};

const PRINT_SECTIONS_OVERRIDES: Record<string, string[]> = {
  "eda.ih.conditional_map": ["ih_conditional"],
  "upload.passport.panel": ["passport_record"],
  "validation.passport.panel": ["passport_record"],
  "preprocessing.passport.panel": ["passport_record"],
  "eda.passport.panel": ["passport_record"],
  "upload.passport.comparison": ["passport_comparison"],
  "validation.passport.comparison": ["passport_comparison"],
  "preprocessing.passport.comparison": ["passport_comparison"],
  "eda.passport.comparison": ["passport_comparison"],
};

function derivePrintSections(rendererKind: string, sections: SceneSection[]): string[] {
  if (rendererKind === "mixed") {
    const derived: string[] = [];
    for (const section of sections) {
      const kind = SECTION_PRINT_KIND[section.kind];
      if (kind && !derived.includes(kind)) derived.push(kind);
    }
    return derived;
  }
  const kind = SECTION_PRINT_KIND[rendererKind];
  return kind ? [kind] : [];
}

function semanticOwnerFor(viewId: string, adapter: string): string {
  if (adapter === "pgv-03/navigator_demo") {
    return "packages/ui/lib/demoDatasets.ts::DEMO_DATASETS (static demo, не результат исследования)";
  }
  if (adapter === "pgv-04/passport_checkpoint") {
    return "apps/api/passport_checkpoints.py::build_passport_checkpoint_payload";
  }
  if (adapter === "pgv-13/p02_comparison") {
    return "apps/api/passport_comparison.py::compare_passports_via_engine";
  }
  if (adapter.startsWith("pgv-03/")) {
    return `apps/api/visual_producers.py::ADAPTER_SPECS[${viewId}]`;
  }
  return `apps/api/visual_producers.py (адаптер ${adapter})`;
}

function acceptanceForView(viewId: string, adapter: string): SceneAcceptance {
  if (viewId.startsWith("navigator.")) {
    return {
      source: "pending",
      freeze: "not_applicable",
      print: "not_applicable",
      reasons: { freeze: DEMO_NOT_APPLICABLE_REASON, print: DEMO_NOT_APPLICABLE_REASON },
    };
  }
  if (adapter.startsWith("pgv-04/") || adapter.startsWith("pgv-13/")) {
    return {
      source: "pending",
      freeze: "not_applicable",
      print: "pending",
      reasons: { freeze: PASSPORT_FREEZE_REASON },
    };
  }
  return { source: "pending", freeze: "pending", print: "pending" };
}

const SUBVIEW_SCENE_ID = "upload.overview.preview#full";

// ---------------------------------------------------------------------------
// buildSceneInventory: полный знаменатель из действующего реестра.
// ---------------------------------------------------------------------------

export function buildSceneInventory(registry: SceneRegistryViewLike[]): ScientificSceneInventory {
  const scenes: ScientificSceneRecord[] = registry.map((site) => {
    const specific = (VIEW_STATES_BY_ID[site.view_id] ?? []).filter(
      (axis) => axis.axis_id !== "panel_display",
    );
    const states = EXPANDABLE_PANEL_VIEW_IDS.includes(site.view_id)
      ? [EXPANDABLE_AXIS, ...specific]
      : specific;
    const sections =
      site.renderer_kind === "mixed" ? (MIXED_SECTIONS_BY_VIEW[site.view_id] ?? []) : [];
    const printSections =
      PRINT_SECTIONS_OVERRIDES[site.view_id] ?? derivePrintSections(site.renderer_kind, sections);
    const record: ScientificSceneRecord = {
      scene_id: site.view_id,
      scene_kind: "view",
      view_id: site.view_id,
      module_id: site.module_id,
      renderer_kind: site.renderer_kind,
      applicability: site.applicability,
      component: site.render_site,
      response_source: site.source_adapter,
      semantic_owner: semanticOwnerFor(site.view_id, site.source_adapter),
      view_params: [...site.view_params],
      required_refs: [...site.required_refs],
      print_sections: printSections,
      states,
      sections,
      acceptance: acceptanceForView(site.view_id, site.source_adapter),
      criteria: CRITERIA_BY_SCENE_ID[site.view_id] ?? [],
      tests: [...site.tests],
    };
    if (site.renderer_component) record.renderer_component = site.renderer_component;
    const notes = SCENE_NOTES_BY_ID[site.view_id];
    if (notes) record.notes = notes;
    return record;
  });

  const basePreview = scenes.find((s) => s.scene_id === "upload.overview.preview");
  if (!basePreview) {
    throw new Error("registry view upload.overview.preview is required for the subview scene");
  }
  scenes.push({
    scene_id: SUBVIEW_SCENE_ID,
    scene_kind: "subview",
    view_id: "upload.overview.preview",
    module_id: basePreview.module_id,
    renderer_kind: "html_table",
    applicability: basePreview.applicability,
    component: "packages/ui/components/TsAnalysisUpload.tsx#overview-full",
    response_source: basePreview.response_source,
    semantic_owner: basePreview.semantic_owner,
    view_params: ["preview_rows", "selected_column"],
    required_refs: [...basePreview.required_refs],
    print_sections: ["table"],
    states: [],
    sections: [],
    acceptance: {
      source: "pending",
      freeze: "pending",
      print: "pending",
      reasons: {},
    },
    criteria: CRITERIA_BY_SCENE_ID[SUBVIEW_SCENE_ID] ?? [],
    tests: ["packages/ui/components/upload-full-dataset-tab.test.tsx"],
    notes: "Вкладка «Весь датасет»: виртуализованная полная таблица того же render-site (overviewTab=full)",
  });

  const core = {
    scenes,
    corpus: CORPUS_RECORDS,
    passport_matrix: PASSPORT_MATRIX_RECORDS,
    scenario_catalog: SCENARIO_RECORDS,
  };
  const inventory: ScientificSceneInventory = {
    schema_version: SCENE_INVENTORY_SCHEMA_VERSION,
    inventory_version: sceneInventoryVersion(core),
    generated_from: SCENE_INVENTORY_GENERATED_FROM,
    pgv_task: SCENE_INVENTORY_PGV_TASK,
    acceptance_ladder: [...SC_ACCEPTANCE_LADDER],
    status_values: [...SC_STATUS_VALUES],
    scene_kinds: [...SC_SCENE_KINDS],
    section_kinds: [...SC_SECTION_KINDS],
    future_task_ids: [...SC_FUTURE_TASK_IDS],
    violation_codes: [...SC_VIOLATION_CODES],
    counters: computeCounters(scenes, CORPUS_RECORDS, PASSPORT_MATRIX_RECORDS, SCENARIO_RECORDS, registry.length),
    scenes,
    corpus: CORPUS_RECORDS,
    passport_matrix: PASSPORT_MATRIX_RECORDS,
    scenario_catalog: SCENARIO_RECORDS,
  };
  return inventory;
}

export function serializeSceneInventory(
  registry: SceneRegistryViewLike[],
): ScientificSceneInventory {
  return buildSceneInventory(registry);
}

// ---------------------------------------------------------------------------
// Счётчики-знаменатель и статус закрытия.
// ---------------------------------------------------------------------------

function emptyStatusCounts(): Record<SceneStatus, number> {
  return { pending: 0, accepted: 0, not_applicable: 0 };
}

export function computeCounters(
  scenes: ScientificSceneRecord[],
  corpus: CorpusRecord[],
  passportMatrix: PassportMatrixRecord[],
  scenarioCatalog: ScenarioRecord[],
  registrySites: number,
): SceneCounters {
  const acceptance: SceneCounters["acceptance"] = {
    source: emptyStatusCounts(),
    freeze: emptyStatusCounts(),
    print: emptyStatusCounts(),
  };
  const allRecords: { acceptance: SceneAcceptance }[] = [...scenes, ...passportMatrix];
  for (const record of allRecords) {
    for (const ladder of ["source", "freeze", "print"] as const) {
      // Невалидный статус уже отражён SC_V006; счётчик честно не растёт.
      if (!SC_STATUS_VALUES_SET.has(record.acceptance[ladder])) continue;
      acceptance[ladder][record.acceptance[ladder]] += 1;
    }
  }
  return {
    registry_sites: registrySites,
    view_scenes: scenes.filter((s) => s.scene_kind === "view").length,
    subview_scenes: scenes.filter((s) => s.scene_kind === "subview").length,
    mixed_sites: scenes.filter((s) => s.renderer_kind === "mixed").length,
    mixed_sections: scenes.reduce((acc, s) => acc + s.sections.length, 0),
    expandable_panel_views: scenes.filter((s) =>
      s.states.some((a) => a.axis_id === "panel_display"),
    ).length,
    corpus_datasets: corpus.length,
    passport_matrix_rows: passportMatrix.length,
    scenarios: scenarioCatalog.length,
    acceptance,
  };
}

export interface SceneClosureStatus {
  full_closure_allowed: boolean;
  pending: Record<"source" | "freeze" | "print", number>;
  accepted: Record<"source" | "freeze" | "print", number>;
  not_applicable: Record<"source" | "freeze" | "print", number>;
}

/** Неизвестная/pending сцена остаётся в знаменателе и блокирует закрытие. */
export function sceneClosureStatus(inventory: {
  scenes: ScientificSceneRecord[];
  passport_matrix: PassportMatrixRecord[];
}): SceneClosureStatus {
  const counters = computeCounters(
    inventory.scenes,
    [],
    inventory.passport_matrix,
    [],
    0,
  );
  return {
    full_closure_allowed:
      counters.acceptance.source.pending === 0 &&
      counters.acceptance.freeze.pending === 0 &&
      counters.acceptance.print.pending === 0,
    pending: {
      source: counters.acceptance.source.pending,
      freeze: counters.acceptance.freeze.pending,
      print: counters.acceptance.print.pending,
    },
    accepted: {
      source: counters.acceptance.source.accepted,
      freeze: counters.acceptance.freeze.accepted,
      print: counters.acceptance.print.accepted,
    },
    not_applicable: {
      source: counters.acceptance.source.not_applicable,
      freeze: counters.acceptance.freeze.not_applicable,
      print: counters.acceptance.print.not_applicable,
    },
  };
}

// ---------------------------------------------------------------------------
// Валидатор: 26 кодов SC_V001…SC_V026, полный сбор нарушений.
// ---------------------------------------------------------------------------

const VIEW_ID_RE = /^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$/;
const SUBVIEW_SUFFIX_RE = /^[a-z][a-z0-9_]*$/;
const AXIS_ID_RE = /^[a-z][a-z0-9_]*$/;
const SECTION_ID_RE = /^[a-z][a-z0-9_]*$/;
const CORPUS_ID_RE = /^corpus_[a-z0-9_]+$/;
const MATRIX_ID_RE = /^pm-\d{2}-[a-z0-9_-]+$/;
const COMPONENT_RE = /^(packages|apps)\/[A-Za-z0-9_/.-]+\.(tsx|ts)(#[A-Za-z0-9_./=-]+)?$/;

const SCENE_FIELDS = [
  "scene_id",
  "scene_kind",
  "view_id",
  "module_id",
  "renderer_kind",
  "applicability",
  "component",
  "renderer_component",
  "response_source",
  "semantic_owner",
  "view_params",
  "required_refs",
  "print_sections",
  "states",
  "sections",
  "acceptance",
  "criteria",
  "tests",
  "notes",
];
const CORPUS_FIELDS = [
  "corpus_id",
  "title",
  "source",
  "covers_scenarios",
  "plan_ref",
  "expected_properties",
  "notes",
];
const MATRIX_FIELDS = [
  "matrix_id",
  "title",
  "object",
  "stage",
  "universe",
  "mode",
  "source",
  "print_form",
  "delivery",
  "confirmation",
  "acceptance",
  "criteria",
  "points",
  "notes",
];
const TOP_FIELDS = [
  "schema_version",
  "inventory_version",
  "generated_from",
  "pgv_task",
  "acceptance_ladder",
  "status_values",
  "scene_kinds",
  "section_kinds",
  "future_task_ids",
  "violation_codes",
  "counters",
  "scenes",
  "corpus",
  "passport_matrix",
  "scenario_catalog",
];

export const SC_REQUIRED_MATRIX_IDS = PASSPORT_MATRIX_RECORDS.map((m) => m.matrix_id);

function isStringArray(value: unknown): value is string[] {
  return Array.isArray(value) && value.every((v) => typeof v === "string");
}

function checkUnknownFields(
  violations: SceneViolation[],
  record: Record<string, unknown>,
  known: string[],
  path: string,
): void {
  for (const key of Object.keys(record)) {
    if (!known.includes(key)) {
      violations.push({
        code: "SC_V021_FIELD_UNKNOWN",
        path: `${path}.${key}`,
        message: `unknown field "${key}"`,
      });
    }
  }
}

export function validateSceneInventory(
  inventory: unknown,
  registry: SceneRegistryViewLike[],
): SceneViolation[] {
  const violations: SceneViolation[] = [];
  const inv = inventory as Record<string, unknown>;
  if (typeof inv !== "object" || inv === null || Array.isArray(inv)) {
    violations.push({ code: "SC_V001_SCHEMA_VERSION_UNKNOWN", path: "$", message: "inventory must be an object" });
    return violations;
  }
  checkUnknownFields(violations, inv, TOP_FIELDS, "$");

  if (inv.schema_version !== SCENE_INVENTORY_SCHEMA_VERSION) {
    violations.push({
      code: "SC_V001_SCHEMA_VERSION_UNKNOWN",
      path: "schema_version",
      message: `expected ${SCENE_INVENTORY_SCHEMA_VERSION}`,
    });
  }

  const scenes = (Array.isArray(inv.scenes) ? inv.scenes : []) as Record<string, unknown>[];
  const corpus = (Array.isArray(inv.corpus) ? inv.corpus : []) as Record<string, unknown>[];
  const matrix = (Array.isArray(inv.passport_matrix) ? inv.passport_matrix : []) as Record<string, unknown>[];
  const catalog = (Array.isArray(inv.scenario_catalog) ? inv.scenario_catalog : []) as Record<string, unknown>[];

  // Реестр и известные ссылки.
  const registryById = new Map(registry.map((site) => [site.view_id, site]));
  const coveredViewIds = new Set<string>();
  const seenSceneIds = new Map<string, number>();

  // Сцены.
  scenes.forEach((scene, index) => {
    const path = `scenes[${index}]`;
    checkUnknownFields(violations, scene, SCENE_FIELDS, path);
    const sceneId = typeof scene.scene_id === "string" ? scene.scene_id : "";
    const viewId = typeof scene.view_id === "string" ? scene.view_id : "";
    const sceneKind = typeof scene.scene_kind === "string" ? scene.scene_kind : "";
    const rendererKind = typeof scene.renderer_kind === "string" ? scene.renderer_kind : "";

    if (!SC_SCENE_KINDS_SET.has(sceneKind)) {
      violations.push({ code: "SC_V020_FIELD_TYPE_INVALID", path: `${path}.scene_kind`, message: `unknown scene_kind "${sceneKind}"` });
    }
    if (!sceneId || seenSceneIds.has(sceneId)) {
      violations.push({
        code: "SC_V002_SCENE_ID_DUPLICATE",
        path: `${path}.scene_id`,
        message: seenSceneIds.has(sceneId) ? `duplicate scene_id "${sceneId}"` : "empty scene_id",
      });
    }
    seenSceneIds.set(sceneId, index);

    if (sceneKind === "view") {
      if (sceneId !== viewId || !VIEW_ID_RE.test(sceneId)) {
        violations.push({ code: "SC_V003_SCENE_ID_MALFORMED", path: `${path}.scene_id`, message: "view-scene scene_id must equal canonical view_id" });
      }
    } else if (sceneKind === "subview") {
      const hash = sceneId.indexOf("#");
      if (hash <= 0 || sceneId.slice(0, hash) !== viewId || !SUBVIEW_SUFFIX_RE.test(sceneId.slice(hash + 1))) {
        violations.push({ code: "SC_V003_SCENE_ID_MALFORMED", path: `${path}.scene_id`, message: "subview scene_id must be <view_id>#<suffix>" });
      }
    }

    const site = registryById.get(viewId);
    if (!site) {
      violations.push({ code: "SC_V004_VIEW_REF_UNKNOWN", path: `${path}.view_id`, message: `unknown view_id "${viewId}"` });
    } else {
      coveredViewIds.add(viewId);
      if (scene.response_source !== site.source_adapter) {
        violations.push({ code: "SC_V022_ADAPTER_REF_UNKNOWN", path: `${path}.response_source`, message: `expected registry source_adapter "${site.source_adapter}"` });
      }
      if (scene.renderer_kind !== site.renderer_kind) {
        violations.push({ code: "SC_V020_FIELD_TYPE_INVALID", path: `${path}.renderer_kind`, message: "renderer_kind must match registry" });
      }
    }

    const component = typeof scene.component === "string" ? scene.component : "";
    if (!COMPONENT_RE.test(component)) {
      violations.push({ code: "SC_V023_COMPONENT_REF_INVALID", path: `${path}.component`, message: "component must be <repo-path>.tsx#<anchor>" });
    }
    if (typeof scene.semantic_owner !== "string" || !scene.semantic_owner) {
      violations.push({ code: "SC_V020_FIELD_TYPE_INVALID", path: `${path}.semantic_owner`, message: "semantic_owner must be a non-empty string" });
    }
    if (!isStringArray(scene.view_params) || !isStringArray(scene.required_refs) || !isStringArray(scene.tests)) {
      violations.push({ code: "SC_V020_FIELD_TYPE_INVALID", path: `${path}.view_params/required_refs/tests`, message: "must be string arrays" });
    }
    if (!isStringArray(scene.print_sections) || scene.print_sections.length === 0) {
      violations.push({ code: "SC_V020_FIELD_TYPE_INVALID", path: `${path}.print_sections`, message: "print_sections must be a non-empty string array" });
    }

    // Секции: только mixed, минимум 2, уникальные id, известные kind.
    const sections = Array.isArray(scene.sections) ? (scene.sections as Record<string, unknown>[]) : [];
    if (rendererKind === "mixed" && sections.length < 2) {
      violations.push({ code: "SC_V010_MIXED_SECTIONS_INVALID", path: `${path}.sections`, message: "mixed site must enumerate >=2 sections" });
    }
    if (rendererKind !== "mixed" && sections.length > 0) {
      violations.push({ code: "SC_V010_MIXED_SECTIONS_INVALID", path: `${path}.sections`, message: "non-mixed scene must not declare sections" });
    }
    const seenSectionIds = new Set<string>();
    sections.forEach((section, sIndex) => {
      const sPath = `${path}.sections[${sIndex}]`;
      checkUnknownFields(violations, section, ["section_id", "kind", "title"], sPath);
      const sectionId = typeof section.section_id === "string" ? section.section_id : "";
      if (!SECTION_ID_RE.test(sectionId)) {
        violations.push({ code: "SC_V012_SECTION_ID_DUPLICATE", path: `${sPath}.section_id`, message: "malformed section_id" });
      } else if (seenSectionIds.has(sectionId)) {
        violations.push({ code: "SC_V012_SECTION_ID_DUPLICATE", path: `${sPath}.section_id`, message: `duplicate section_id "${sectionId}"` });
      }
      seenSectionIds.add(sectionId);
      if (!SC_SECTION_KINDS_SET.has(String(section.kind))) {
        violations.push({ code: "SC_V011_SECTION_KIND_UNKNOWN", path: `${sPath}.kind`, message: `unknown section kind "${section.kind}"` });
      }
      if (typeof section.title !== "string" || !section.title) {
        violations.push({ code: "SC_V020_FIELD_TYPE_INVALID", path: `${sPath}.title`, message: "title must be a non-empty string" });
      }
    });

    // Состояния.
    const states = Array.isArray(scene.states) ? (scene.states as Record<string, unknown>[]) : [];
    const seenAxisIds = new Set<string>();
    states.forEach((axis, aIndex) => {
      const aPath = `${path}.states[${aIndex}]`;
      checkUnknownFields(violations, axis, ["axis_id", "values", "default", "note"], aPath);
      const axisId = typeof axis.axis_id === "string" ? axis.axis_id : "";
      if (!AXIS_ID_RE.test(axisId)) {
        violations.push({ code: "SC_V024_STATE_AXIS_INVALID", path: `${aPath}.axis_id`, message: "malformed axis_id" });
      } else if (seenAxisIds.has(axisId)) {
        violations.push({ code: "SC_V024_STATE_AXIS_INVALID", path: `${aPath}.axis_id`, message: `duplicate axis_id "${axisId}"` });
      }
      seenAxisIds.add(axisId);
      if (!isStringArray(axis.values) || axis.values.length === 0) {
        violations.push({ code: "SC_V024_STATE_AXIS_INVALID", path: `${aPath}.values`, message: "values must be a non-empty string array" });
      } else if (!isStringArray(axis.default) || axis.default.length === 0 || !axis.default.every((d) => (axis.values as string[]).includes(d))) {
        violations.push({ code: "SC_V024_STATE_AXIS_INVALID", path: `${aPath}.default`, message: "default must be a non-empty subset of values" });
      }
    });

    checkAcceptance(violations, scene.acceptance, `${path}.acceptance`);
    if (
      viewId.startsWith("navigator.") &&
      (scene.acceptance as SceneAcceptance | undefined)?.freeze !== "not_applicable"
    ) {
      violations.push({ code: "SC_V025_DEMO_EXPORT_FORBIDDEN", path: `${path}.acceptance.freeze`, message: "static_demo scenes must keep FREEZE not_applicable" });
    }
    if (
      viewId.startsWith("navigator.") &&
      (scene.acceptance as SceneAcceptance | undefined)?.print !== "not_applicable"
    ) {
      violations.push({ code: "SC_V025_DEMO_EXPORT_FORBIDDEN", path: `${path}.acceptance.print`, message: "static_demo scenes must keep PRINT not_applicable" });
    }
    checkCriteriaRefs(violations, scene.criteria, `${path}.criteria`, corpus, catalog);
  });

  // Покрытие реестра.
  for (const site of registry) {
    if (!coveredViewIds.has(site.view_id)) {
      violations.push({ code: "SC_V005_REGISTRY_VIEW_UNCOVERED", path: "scenes", message: `registry view "${site.view_id}" is not covered by any scene` });
    }
  }

  // Корпус.
  const seenCorpusIds = new Set<string>();
  corpus.forEach((entry, index) => {
    const path = `corpus[${index}]`;
    checkUnknownFields(violations, entry, CORPUS_FIELDS, path);
    const corpusId = typeof entry.corpus_id === "string" ? entry.corpus_id : "";
    if (!CORPUS_ID_RE.test(corpusId)) {
      violations.push({ code: "SC_V013_CORPUS_RECORD_INVALID", path: `${path}.corpus_id`, message: "malformed corpus_id" });
    } else if (seenCorpusIds.has(corpusId)) {
      violations.push({ code: "SC_V013_CORPUS_RECORD_INVALID", path: `${path}.corpus_id`, message: `duplicate corpus_id "${corpusId}"` });
    }
    seenCorpusIds.add(corpusId);
    if (!isStringArray(entry.covers_scenarios)) {
      violations.push({ code: "SC_V020_FIELD_TYPE_INVALID", path: `${path}.covers_scenarios`, message: "covers_scenarios must be a string array" });
    } else if (entry.covers_scenarios.length === 0 && !(typeof entry.plan_ref === "string" && entry.plan_ref)) {
      violations.push({ code: "SC_V013_CORPUS_RECORD_INVALID", path: `${path}.covers_scenarios`, message: "empty coverage requires plan_ref" });
    }
    checkCriteriaRefs(violations, entry.covers_scenarios, `${path}.covers_scenarios`, corpus, catalog, true);
    if (!isStringArray(entry.expected_properties) || entry.expected_properties.length === 0) {
      violations.push({ code: "SC_V020_FIELD_TYPE_INVALID", path: `${path}.expected_properties`, message: "expected_properties must be a non-empty string array" });
    }
    checkCorpusSource(violations, entry.source, path);
  });

  // Каталог сценариев §8.
  const expectedScenarioIds = Array.from({ length: 23 }, (_, i) => `sc${String(i + 1).padStart(2, "0")}`);
  const seenScenarioIds = new Set<string>();
  catalog.forEach((scenario, index) => {
    const path = `scenario_catalog[${index}]`;
    checkUnknownFields(violations, scenario, ["scenario_id", "title", "covered_by"], path);
    const scenarioId = typeof scenario.scenario_id === "string" ? scenario.scenario_id : "";
    if (seenScenarioIds.has(scenarioId)) {
      violations.push({ code: "SC_V016_SCENARIO_CATALOG_INVALID", path: `${path}.scenario_id`, message: `duplicate scenario_id "${scenarioId}"` });
    }
    seenScenarioIds.add(scenarioId);
    const coveredBy = Array.isArray(scenario.covered_by) ? (scenario.covered_by as Record<string, unknown>[]) : [];
    if (coveredBy.length === 0) {
      violations.push({ code: "SC_V016_SCENARIO_CATALOG_INVALID", path: `${path}.covered_by`, message: "scenario must have at least one coverage ref" });
    }
    coveredBy.forEach((ref, rIndex) => {
      const rPath = `${path}.covered_by[${rIndex}]`;
      checkUnknownFields(violations, ref, ["kind", "id"], rPath);
      const kind = String(ref.kind);
      if (!["corpus", "scene", "passport_matrix", "future_task"].includes(kind)) {
        violations.push({ code: "SC_V016_SCENARIO_CATALOG_INVALID", path: `${rPath}.kind`, message: `unknown coverage kind "${kind}"` });
        return;
      }
      if (kind === "corpus") {
        if (!seenCorpusIds.has(String(ref.id))) {
          violations.push({ code: "SC_V015_SCENARIO_COVERED_BY_UNKNOWN", path: `${rPath}.id`, message: `unknown corpus id "${ref.id}"` });
        }
      } else if (kind === "scene") {
        if (!seenSceneIds.has(String(ref.id))) {
          violations.push({ code: "SC_V015_SCENARIO_COVERED_BY_UNKNOWN", path: `${rPath}.id`, message: `unknown scene id "${ref.id}"` });
        }
      } else if (kind === "passport_matrix") {
        // Резолвится после проверки матрицы ниже.
        if (!matrix.some((row) => row.matrix_id === ref.id)) {
          violations.push({ code: "SC_V015_SCENARIO_COVERED_BY_UNKNOWN", path: `${rPath}.id`, message: `unknown passport_matrix id "${ref.id}"` });
        }
      } else if (!SC_FUTURE_TASK_IDS.includes(String(ref.id) as never)) {
        violations.push({ code: "SC_V015_SCENARIO_COVERED_BY_UNKNOWN", path: `${rPath}.id`, message: `unknown future task "${ref.id}"` });
      }
    });
  });
  if (
    catalog.length !== expectedScenarioIds.length ||
    !expectedScenarioIds.every((id) => seenScenarioIds.has(id))
  ) {
    violations.push({ code: "SC_V016_SCENARIO_CATALOG_INVALID", path: "scenario_catalog", message: "catalog must contain exactly sc01…sc23" });
  }

  // Паспортная матрица.
  const seenMatrixIds = new Set<string>();
  matrix.forEach((row, index) => {
    const path = `passport_matrix[${index}]`;
    checkUnknownFields(violations, row, MATRIX_FIELDS, path);
    const matrixId = typeof row.matrix_id === "string" ? row.matrix_id : "";
    if (!MATRIX_ID_RE.test(matrixId)) {
      violations.push({ code: "SC_V018_PASSPORT_ROW_INVALID", path: `${path}.matrix_id`, message: "malformed matrix_id" });
    } else if (seenMatrixIds.has(matrixId)) {
      violations.push({ code: "SC_V018_PASSPORT_ROW_INVALID", path: `${path}.matrix_id`, message: `duplicate matrix_id "${matrixId}"` });
    }
    seenMatrixIds.add(matrixId);
    const mode = String(row.mode);
    if (!SC_PASSPORT_MODES_SET.has(mode)) {
      violations.push({ code: "SC_V018_PASSPORT_ROW_INVALID", path: `${path}.mode`, message: `unknown mode "${mode}"` });
    }
    if (!SC_PASSPORT_UNIVERSES_SET.has(String(row.universe))) {
      violations.push({ code: "SC_V018_PASSPORT_ROW_INVALID", path: `${path}.universe`, message: `unknown universe "${row.universe}"` });
    }
    if (String(row.print_form) !== "P01" && String(row.print_form) !== "P02") {
      violations.push({ code: "SC_V018_PASSPORT_ROW_INVALID", path: `${path}.print_form`, message: "print_form must be P01 or P02" });
    }
    if (row.stage !== null && typeof row.stage !== "string") {
      violations.push({ code: "SC_V018_PASSPORT_ROW_INVALID", path: `${path}.stage`, message: "stage must be a string or null" });
    } else if (typeof row.stage === "string" && !SC_PASSPORT_STAGES.includes(row.stage)) {
      violations.push({ code: "SC_V018_PASSPORT_ROW_INVALID", path: `${path}.stage`, message: `unknown stage "${row.stage}"` });
    }
    if ((mode === "set" || mode === "compare") && row.stage !== null) {
      violations.push({ code: "SC_V018_PASSPORT_ROW_INVALID", path: `${path}.stage`, message: `${mode} rows reference a checkpoint/refs, not a stage` });
    }
    for (const field of ["title", "object", "source", "delivery", "confirmation"] as const) {
      if (typeof row[field] !== "string" || !row[field]) {
        violations.push({ code: "SC_V018_PASSPORT_ROW_INVALID", path: `${path}.${field}`, message: "must be a non-empty string" });
      }
    }
    if (!isStringArray(row.points) || row.points.length === 0) {
      violations.push({ code: "SC_V018_PASSPORT_ROW_INVALID", path: `${path}.points`, message: "points must be a non-empty string array" });
    }
    checkAcceptance(violations, row.acceptance, `${path}.acceptance`);
    checkCriteriaRefs(violations, row.criteria, `${path}.criteria`, corpus, catalog);
  });
  for (const required of SC_REQUIRED_MATRIX_IDS) {
    if (!seenMatrixIds.has(required)) {
      violations.push({ code: "SC_V017_PASSPORT_MATRIX_INCOMPLETE", path: "passport_matrix", message: `required matrix row "${required}" is missing` });
    }
  }

  // Счётчики.
  const counters = inv.counters as Record<string, unknown> | undefined;
  if (
    typeof counters !== "object" ||
    counters === null ||
    JSON.stringify(counters) !== JSON.stringify(computeCounters(
      scenes as unknown as ScientificSceneRecord[],
      corpus as unknown as CorpusRecord[],
      matrix as unknown as PassportMatrixRecord[],
      catalog as unknown as ScenarioRecord[],
      registry.length,
    ))
  ) {
    violations.push({ code: "SC_V019_COUNTERS_MISMATCH", path: "counters", message: "counters disagree with arrays" });
  }

  // Версия инвентаря.
  const recomputed = sceneInventoryVersion({
    scenes: scenes as unknown as ScientificSceneRecord[],
    corpus: corpus as unknown as CorpusRecord[],
    passport_matrix: matrix as unknown as PassportMatrixRecord[],
    scenario_catalog: catalog as unknown as ScenarioRecord[],
  });
  if (inv.inventory_version !== recomputed) {
    violations.push({ code: "SC_V026_INVENTORY_VERSION_MISMATCH", path: "inventory_version", message: `expected ${recomputed}` });
  }

  return violations;
}

const SC_SCENE_KINDS_SET = new Set<string>(SC_SCENE_KINDS);
const SC_SECTION_KINDS_SET = new Set<string>(SC_SECTION_KINDS);
const SC_PASSPORT_MODES_SET = new Set<string>(SC_PASSPORT_MODES);
const SC_PASSPORT_UNIVERSES_SET = new Set<string>(SC_PASSPORT_UNIVERSES);

function checkAcceptance(violations: SceneViolation[], acceptance: unknown, path: string): void {
  if (typeof acceptance !== "object" || acceptance === null) {
    violations.push({ code: "SC_V020_FIELD_TYPE_INVALID", path, message: "acceptance must be an object" });
    return;
  }
  const acc = acceptance as Record<string, unknown>;
  checkUnknownFields(violations, acc, ["source", "freeze", "print", "reasons"], path);
  for (const ladder of ["source", "freeze", "print"] as const) {
    const status = acc[ladder];
    if (!SC_STATUS_VALUES_SET.has(String(status))) {
      violations.push({ code: "SC_V006_STATUS_UNKNOWN", path: `${path}.${ladder}`, message: `unknown status "${status}"` });
      continue;
    }
    const reasons = (acc.reasons ?? {}) as Record<string, unknown>;
    if (status === "not_applicable" && typeof reasons[ladder] !== "string") {
      violations.push({ code: "SC_V007_STATUS_REASON_MISSING", path: `${path}.reasons.${ladder}`, message: "not_applicable requires a reason" });
    }
    if (status === "accepted" && typeof reasons[ladder] !== "string") {
      violations.push({ code: "SC_V007_STATUS_REASON_MISSING", path: `${path}.reasons.${ladder}`, message: "accepted requires evidence in reasons" });
    }
  }
}

function checkCriteriaRefs(
  violations: SceneViolation[],
  refs: unknown,
  path: string,
  corpus: Record<string, unknown>[],
  catalog: Record<string, unknown>[],
  allowEmpty = false,
): void {
  if (!isStringArray(refs)) {
    violations.push({ code: "SC_V020_FIELD_TYPE_INVALID", path, message: "criteria must be a string array" });
    return;
  }
  if (refs.length === 0 && !allowEmpty) {
    violations.push({ code: "SC_V008_CRITERIA_EMPTY", path, message: "criteria must not be empty" });
    return;
  }
  const known = new Set<string>([
    ...corpus.map((c) => String(c.corpus_id)),
    ...catalog.map((s) => String(s.scenario_id)),
  ]);
  for (const ref of refs) {
    if (!known.has(ref)) {
      violations.push({ code: "SC_V009_CRITERIA_REF_UNKNOWN", path, message: `unknown criteria ref "${ref}"` });
    }
  }
}

function checkCorpusSource(violations: SceneViolation[], source: unknown, path: string): void {
  if (typeof source !== "object" || source === null) {
    violations.push({ code: "SC_V014_CORPUS_SOURCE_UNKNOWN", path: `${path}.source`, message: "source must be an object" });
    return;
  }
  const src = source as Record<string, unknown>;
  checkUnknownFields(violations, src, ["kind", "reference", "materialized"], `${path}.source`);
  if (!SC_CORPUS_SOURCE_KINDS_SET.has(String(src.kind))) {
    violations.push({ code: "SC_V014_CORPUS_SOURCE_UNKNOWN", path: `${path}.source.kind`, message: `unknown source kind "${src.kind}"` });
  }
  if (typeof src.reference !== "string" || !src.reference) {
    violations.push({ code: "SC_V014_CORPUS_SOURCE_UNKNOWN", path: `${path}.source.reference`, message: "reference must be a non-empty string" });
  }
  if (src.kind === "recipe" && Array.isArray(src.materialized) && src.materialized.length > 0) {
    violations.push({ code: "SC_V014_CORPUS_SOURCE_UNKNOWN", path: `${path}.source.materialized`, message: "recipe must not claim materialized artifacts" });
  }
}

const SC_STATUS_VALUES_SET = new Set<string>(SC_STATUS_VALUES);
const SC_CORPUS_SOURCE_KINDS_SET = new Set<string>(SC_CORPUS_SOURCE_KINDS);
// EXPANDABLE-ось применяется до определения SC_STATUS_VALUES_SET — хранится
// отдельным набором для buildSceneInventory (выше) без дублирования.
void SC_STATUS_VALUES_SET;

// ---------------------------------------------------------------------------
// applySceneMutation: минимальный движок патчей для общего корпуса мутаций.
// ---------------------------------------------------------------------------

export interface SceneMutation {
  op: "set" | "remove" | "append";
  path: (string | number)[];
  value?: unknown;
}

export function applySceneMutation(
  inventory: unknown,
  mutation: SceneMutation,
): Record<string, unknown> {
  const root: unknown = JSON.parse(JSON.stringify(inventory));
  const path = mutation.path;
  if (mutation.op === "append") {
    const target = path.reduce(
      (node, key) => (node as Record<string, unknown>)[key as string],
      root,
    ) as unknown[];
    target.push(mutation.value);
    return root as Record<string, unknown>;
  }
  let node: unknown = root;
  for (let i = 0; i < path.length - 1; i += 1) {
    node = (node as Record<string, unknown>)[path[i] as string];
  }
  const parent = node as Record<string, unknown>;
  const last = path[path.length - 1];
  if (mutation.op === "set") {
    parent[last as string] = mutation.value;
  } else if (Array.isArray(parent)) {
    parent.splice(last as number, 1);
  } else {
    delete parent[last as string];
  }
  return root as Record<string, unknown>;
}


