// packages/ui/index.ts

// Главная страница (/) — исследовательская карта (Task 24).
// HomeHero: H1 + поддерживающий текст + сетка 3×2 из 6 маршрутов.
export { HomeHero } from "./components/HomeHero";
export { RouteCard } from "./components/RouteCard";
export type { RouteCardProps } from "./components/RouteCard";
export { HOME_ROUTES } from "./lib/home-stops";
export type { HomeRoute } from "./lib/home-stops";

// Главная страница (/) — секция «Возможности» (Task 27, правка 2026-08-20).
// HomeCapabilities: Block A (4 stat НАД заголовком) + заголовок H2 +
// Block B (3×2 карточек). Block C (manifesto) и section tag убраны по
// решению тимлида. Подключается ТОЛЬКО в standalone — в embedded
// пользователь уже внутри портала, маркетинговый контекст не нужен.
export { HomeCapabilities } from "./components/HomeCapabilities";
// HomeWavesBackground: декоративный фон главной страницы (мягкие волны,
// шаблон — скриншот «Вариант 1. Волны»), только standalone.
export { HomeWavesBackground } from "./components/HomeWavesBackground";
// NavigatorWavesBackground: декоративный фон страницы «Знакомство с
// платформой» /navigator (точный перенос авторского SVG 1600×3200),
// только standalone — по паттерну главной страницы.
export { NavigatorWavesBackground } from "./components/NavigatorWavesBackground";
// EducationPageBackground: сплошная фоновая коробка страницы
// «Обучение и база знаний» /education (#EFF6FD — токен --wave-home-2
// палитры волн главной, светлый байт-точно #EFF6FD / тёмная ревизия
// #17212C DKT-CERT; постановка тимлида 2026-09-21), только standalone —
// по паттерну фоновой коробки главной (rounded-2xl, aria-hidden).
export { EducationPageBackground } from "./components/EducationPageBackground";
// HomeFooter: футер главной страницы standalone (Task w/n, 2026-09-13).
// Шаблон — футер главной страницы портала CISStat (структура 1:1 из
// продового DOM; блок legal-дисклеймера под футером игнорируется).
// Пока только на главной и /navigator: фон параметризуется пропом
// backgroundColor, без пропа — тематический токен (светлая #CAD7F7,
// DKT-5: тёмная ревизия #171D2C), текст чёрный (в тёмной — ревизия
// neutral-900), углы rounded-2xl по паттерну фоновой коробки.
// Embedded не подключается.
export { HomeFooter } from "./components/HomeFooter";
export {
  FOOTER_COLUMNS,
  FOOTER_CONTACTS,
  FOOTER_COPYRIGHT,
  FOOTER_SEARCH_LABEL,
  FOOTER_SEARCH_PLACEHOLDER,
  FOOTER_LEGAL_LINKS,
  FOOTER_HOME_BACKGROUND_COLOR,
} from "./lib/homeFooter";
export type {
  FooterColumn,
  FooterLink,
  FooterContactItem,
} from "./lib/homeFooter";
export {
  CAPABILITIES_TITLE,
  CAPABILITIES_SUBTITLE,
  CAPABILITY_STATS,
  CAPABILITIES,
} from "./lib/capabilities";
export type { CapabilityStat, Capability } from "./lib/capabilities";

// Навигатор (/navigator) — герой-секция + Путеводитель.
// Перенесено в начало файла: Навигатор — это точка входа в продукт, без него
// непонятно, как читать остальные экспорты. По решению тимлида (вопрос 1a,
// 2026-08-17) — показывается всегда, без auth-ветвления.
export { NavigatorHero } from "./components/NavigatorHero";
export { TsAnalysisNavigator } from "./components/TsAnalysisNavigator";
export { PlatformIntroduction } from "./components/PlatformIntroduction";
export { AppliedTasksNavigator } from "./components/AppliedTasksNavigator";
export {
  NAVIGATOR_STOPS,
  NAVIGATOR_BADGES,
  NAVIGATOR_SECTION_ROUTES,
  AUDIENCE_TEXT,
  PURPOSE_TEXT,
  AUDIENCE_LABEL,
  PURPOSE_LABEL,
  OVERVIEW_EXAMPLE_METRICS,
} from "./lib/navigator-stops";
export {
  APPLIED_TASK_DOMAINS,
  APPLIED_TASK_KINDS,
  APPLIED_TASK_MATRIX,
  getAppliedTaskExamples,
} from "./lib/applied-tasks";
export type {
  AppliedTaskDomain,
  AppliedTaskDomainId,
  AppliedTaskExample,
  AppliedTaskKind,
  AppliedTaskKindId,
} from "./lib/applied-tasks";
export type {
  NavigatorStop,
  NavigatorStopItem,
  NumberedBadge,
  NavigatorSectionRoute,
  OverviewExampleMetric,
} from "./lib/navigator-stops";

export { PortalNavBar } from "./components/PortalNavBar";
export { Button } from "./components/Button";
export { Metric } from "./components/Metric";
export { DatasetPassportPanel } from "./components/DatasetPassportPanel";
export type { DatasetPassportPanelProps, PassportStage } from "./components/DatasetPassportPanel";
export { StatusIcon, STATUS_ICON } from "./components/StatusIcon";
export type { CheckStatus } from "./components/StatusIcon";
export { TsAnalysisPreprocessing } from "./components/TsAnalysisPreprocessing";
export { PreprocessingDecompositionOverview } from "./components/PreprocessingDecompositionOverview";
export type {
  PreprocessingDecompositionPoint,
  PreprocessingDecompositionProfile,
  PreprocessingDecompositionProfileResponse,
} from "./components/PreprocessingDecompositionOverview";
export { PreprocessingDecompositionPipeline } from "./components/PreprocessingDecompositionPipeline";
export { PreprocessingVarianceOverview } from "./components/PreprocessingVarianceOverview";
export type {
  VarianceMethod,
  VarianceDiagnostics,
  VarianceProfile,
  VarianceProfileResponse,
} from "./components/PreprocessingVarianceOverview";
export { PreprocessingVariancePipeline } from "./components/PreprocessingVariancePipeline";
export { PreprocessingSmoothingOverview } from "./components/PreprocessingSmoothingOverview";
export type {
  SmoothingMethod,
  SmoothingDiagnostics,
  SmoothingProfile,
  SmoothingProfileResponse,
} from "./components/PreprocessingSmoothingOverview";
export { PreprocessingSmoothingPipeline } from "./components/PreprocessingSmoothingPipeline";
export { PreprocessingStationarityOverview } from "./components/PreprocessingStationarityOverview";
export type {
  StationarityConsensus as PreprocessingStationarityConsensus,
  StationarityTransformMethod,
  StationarityProfileMethod,
  StationarityProfile,
  StationarityProfileResponse,
} from "./components/PreprocessingStationarityOverview";
export { PreprocessingStationarityPipeline } from "./components/PreprocessingStationarityPipeline";
export { PreprocessingSpectralOverview } from "./components/PreprocessingSpectralOverview";
export type {
  PreprocessingSpectralProfile,
  PreprocessingSpectralProfileResponse,
  SpectralCandidate,
  SpectralPoint,
  SpectralWelchPoint,
  SpectralWaveletPoint,
} from "./components/PreprocessingSpectralOverview";
export { PreprocessingSpectralPipeline } from "./components/PreprocessingSpectralPipeline";
export type { SpectralParameters } from "./components/PreprocessingSpectralPipeline";
export { PreprocessingFeatureEngineeringOverview } from "./components/PreprocessingFeatureEngineeringOverview";
export type {
  CalendarFeature,
  FeatureCatalogItem,
  FeatureFamily,
  FeatureGenerationProfile,
  FeatureGenerationProfileResponse,
} from "./components/PreprocessingFeatureEngineeringOverview";
export { PreprocessingFeatureEngineeringPipeline } from "./components/PreprocessingFeatureEngineeringPipeline";
export { PreprocessingScalingOverview } from "./components/PreprocessingScalingOverview";
export type {
  ScalingColumn,
  ScalingMethod,
  ScalingProfile,
  ScalingProfileResponse,
  ScalingRecipe,
} from "./components/PreprocessingScalingOverview";
export { PreprocessingScalingPipeline } from "./components/PreprocessingScalingPipeline";
export { TsAnalysisValidation } from "./components/TsAnalysisValidation";
export { ValidationSufficiencyOverview } from "./components/ValidationSufficiencyOverview";
export { ValidationSufficiencyPipeline } from "./components/ValidationSufficiencyPipeline";
export type { SufficiencyProfile, SufficiencyGroup, SufficiencyCheck } from "./components/ValidationSufficiencyOverview";
export { TsAnalysisEDA } from "./components/TsAnalysisEDA";
export { EdaDescriptiveOverview } from "./components/EdaDescriptiveOverview";
export type {
  DescriptiveColumnStats,
  DescriptiveStatsResponse,
  DescriptiveStatsValues,
} from "./components/EdaDescriptiveOverview";
export { EdaCorrelationOverview } from "./components/EdaCorrelationOverview";
export type {
  EdaCorrelationPoint,
  EdaCorrelationResponse,
} from "./components/EdaCorrelationOverview";
export { EdaIhOverview } from "./components/EdaIhOverview";
export type {
  EdaIhConditionalRow,
  EdaIhFeature,
  EdaIhParameters,
  EdaIhResponse,
  EdaIhSynergy,
} from "./components/EdaIhOverview";
export { EdaSeasonalityOverview } from "./components/EdaSeasonalityOverview";
export type {
  EdaSeasonalityCandidate,
  EdaSeasonalityParameters,
  EdaSeasonalityPhasePoint,
  EdaSeasonalityResponse,
  EdaSpectrumPoint,
} from "./components/EdaSeasonalityOverview";
export { EdaStationarityOverview } from "./components/EdaStationarityOverview";
export type {
  EdaStationarityParameters,
  EdaStationarityResponse,
  EdaStationarityRollingPoint,
  EdaStationarityTest,
  StationarityConsensus,
} from "./components/EdaStationarityOverview";
export { EdaDistributionOverview } from "./components/EdaDistributionOverview";
export type {
  DistributionNormalityStatus,
  EdaDistributionParameters,
  EdaDistributionResponse,
  EdaDistributionTest,
} from "./components/EdaDistributionOverview";
export { EdaStructuralBreaksOverview } from "./components/EdaStructuralBreaksOverview";
export type {
  EdaStructuralBreaksParameters,
  EdaStructuralBreaksResponse,
} from "./components/EdaStructuralBreaksOverview";
export { EdaFeatureSelectionOverview } from "./components/EdaFeatureSelectionOverview";
export type {
  EdaFeatureSelectionItem,
  EdaFeatureSelectionParameters,
  EdaFeatureSelectionResponse,
  FeatureDecision,
} from "./components/EdaFeatureSelectionOverview";
export { EdaValidationStrategyOverview } from "./components/EdaValidationStrategyOverview";
export type {
  EdaValidationAlternative,
  EdaValidationFold,
  EdaValidationStrategyParameters,
  EdaValidationStrategyResponse,
  ValidationStrategy,
} from "./components/EdaValidationStrategyOverview";
export { EdaModelMatrixOverview } from "./components/EdaModelMatrixOverview";
export type {
  EdaModelCriterion,
  EdaModelMatrixFamily,
  EdaModelMatrixModel,
  EdaModelMatrixParameters,
  EdaModelMatrixResponse,
  ModelCompatibility,
  ModelCriterionStatus,
  ModelMatrixTask,
} from "./components/EdaModelMatrixOverview";
export { TsAnalysisUpload } from "./components/TsAnalysisUpload";
export { StructuralClassSchema } from "./components/StructuralClassSchema";
export { classifyStructure } from "./lib/structuralClass";
export type { StructuralClass, StructuralClassResult, PanelBalance } from "./lib/structuralClass";
export { default as tailwindPreset } from "./tailwind-preset";

// Глобальный shell: активный датасет (гидрируется с сервера, см.
// apps/api/session_store.py) + прогресс по этапам. Клиентский лог
// удалён в PROGR-4 (§6.1): его нишу заняла персистентная трасса
// (слой 1 PROGR-3 + панель ProgressDrawer).
export { AppShellProvider, useAppShell } from "./context/AppShellContext";
export type { ActiveDataset } from "./context/AppShellContext";
// Панель «Прогресс» (Task PROGR-4, spec_progress.md §6 + аддендум §4.1-4.2).
export { ProgressDrawer } from "./components/ProgressDrawer";
// DOCLOG-4 (спека §12, §19.1): раздел «Документы исследования» -- общее
// представление поверх снимков DOCLOG-2 (состояния §12.3, негативные
// состояния AC17; preview -- sandboxed iframe, §12.3/AC16).
export { DocumentationWorkspace, type RunIdSource } from "./components/DocumentationWorkspace";
// PGV-15 (спека §10.2/§13): печатные семейства «Документов исследования» --
// пикер паспортов (one/all/compare по версии), предпросмотр и PNG/ZIP UI.
export { PassportDocumentsPanel } from "./components/PassportDocumentsPanel";
export { PrintDocumentsPanel } from "./components/PrintDocumentsPanel";
export {
  listPassportSources,
  listPrintDocuments,
  requestPassportDocument,
  passportDocumentErrorText,
} from "./lib/passportDocuments";
export type {
  PassportDocumentMode,
  PrintDocumentFamily,
  PrintDocumentSummary,
} from "./lib/passportDocuments";
// DOCLOG-E2E-RECHECK-1-FIX (C01): разрешение текущего исследования для
// перехода в «Документы» без ?run= (единый источник run_id -- /trace).
export { resolveCurrentRun } from "./lib/documentation";
export { DocumentPreview } from "./components/DocumentPreview";
export type { DocumentViewMode } from "./components/DocumentPreview";
// Точечная UI-правка (следом за DOCLOG-4): фон страницы «Документы» —
// усечённый сверху вариант фона «О платформе» (HomeWavesBackground).
export { DocumentationWavesBackground } from "./components/DocumentationWavesBackground";
export { ProgressCheckpointBar } from "./components/ProgressCheckpointBar";
export { ProgressStageFlow } from "./components/ProgressStageFlow";
export { ProgressTraceLog } from "./components/ProgressTraceLog";
// Наставник v1 (Task PROGR-6, spec_progress.md §7): панель «Следующий шаг»
// внутри «Прогресса» + инлайн-баннер предупреждений в Мастерах (§12 п.8).
export { MentorPanel } from "./components/MentorPanel";
export { MentorInlineWarning } from "./components/MentorInlineWarning";
// Admin-панель мониторинга (Task PROGR-8, spec_progress.md §10 + §9):
// агрегаты по корпусу + банк кейсов. Миграция AUTH-07
// (spec_auth_architecture.md строка 196): доступ -- named-сессия
// администратора с MFA (AdminGate на странице; X-API-Key из браузера
// не отправляется). Компонент самостоятелен (без AppShellProvider).
export { AdminProgressDashboard } from "./components/AdminProgressDashboard";

// DOCLOG-7 (спека §14.2/§15): «Администрирование → Журналы» -- область
// РЯДОМ с агрегатами «Прогресса» (§14.2 дословно). Три вкладки
// (telemetry/audit/delivery), whitelist-фильтры, cursor pagination,
// live tail с честной паузой, диагностический пакет, гранты поддержки.
// Компонент самостоятелен (без AppShellProvider) -- тот же паттерн,
// что AdminProgressDashboard.
export { AdminLogsDashboard } from "./components/AdminLogsDashboard";

// AUTH-07 «Общая админка обеих оболочек»: гейт доступа (named ADMIN-
// сессия; analyst/OWNER получают отказ) и общий лендинг /admin --
// используются страницами admin/* обеих оболочек.
export { AdminGate } from "./components/AdminGate";
export { AdminHome } from "./components/AdminHome";
// DOCLOG-8 (§6 D12, §12): контур мониторинга -- панель сверки прогноза
// с фактом + клиент API.
export { MonitoringComparisonPanel } from "./components/MonitoringComparisonPanel";
// DOCLOG-9 (§19 строка DOCLOG-9): панель выпуска по профилю организации
// (DOCX/PDF-A; профиль подтверждается валидатором и policy).
export { Doclog9ProfileControls } from "./components/Doclog9ProfileControls";
export type {
  ComparisonSummary,
  ComparisonDetail,
  MonitoringPair,
  MonitoringAggregates,
  MonitoringResult,
  MonitoringThreshold,
  MonitoringAlignment,
} from "./lib/monitoring";

// Sessions-aware Home: общий "Рабочий стол" + embedded-онбординг.
// Standalone-версия (с auth-веткой) живёт в apps/standalone/components --
// см. обсуждение с тимлидом про разные ответственности embedded/standalone.
export { WorkbenchSummary } from "./components/WorkbenchSummary";
export { EmbeddedHome } from "./components/EmbeddedHome";
export { STAGE_DEFS } from "./lib/stages";
export type { StageDef, StageStatus } from "./lib/stages";
export { apiUrl, sessionApiUrl, getApiBase, getApiMode } from "./lib/apiClient";
export type { ApiMode } from "./lib/apiClient";

// Навигация между модулями анализа (Загрузка/Валидация/Предобработка/...).
export { ModuleNav } from "./components/ModuleNav";
export { ModulePlaceholder } from "./components/ModulePlaceholder";

// Хаб «Задачи» (/tasks) — открытая вертикаль задач поверх пайплайна
// (spec_tasks_ia.md): реестр TASK_ROUTES + гейтинг по контракту входа
// (три состояния), сетка TaskCard с визуальной DNA RouteCard. Сессия —
// useAppShell().stages, без дополнительного бэкенда.
export { TasksHub } from "./components/TasksHub";
export { TaskCard } from "./components/TaskCard";
export type { TaskCardProps } from "./components/TaskCard";

// ── «Обучение и база знаний» (/education, Task EDU-1) ─────────────
// spec_education.md, Часть I, Этап 1 роллаута: страница-хаб базы знаний
// (второй бейдж первого ряда главной, HOME_ROUTES[1]) — Библиотека для
// чтения + Словарь терминов. Task EDU-2 (§2.2): третья секция —
// Траектория обучения (LearningTrackBuilder, обучающие стеки по
// направлениям). Слой знаний (lib/knowledge) — единый источник истины
// по методологии: UI рендерит только реестры.
export { EducationKnowledgeBase } from "./components/education/EducationKnowledgeBase";
export { LibrarySection } from "./components/education/LibrarySection";
export { GlossarySection } from "./components/education/GlossarySection";
export { LearningTrackBuilder } from "./components/education/LearningTrackBuilder";
export { LibraryArticleReader } from "./components/education/LibraryArticleReader";
export {
  getAllArticles,
  getPublishedArticles,
  getArticleById,
  getArticlesByStage,
  getArticlesByDirection,
  buildLearningStack,
  getDirectionArticleCounts,
  getGlossaryTerms,
  getTermById,
  searchKnowledge,
  describeNode,
  STAGE_ORDER_INDEX,
  DIRECTION_ORDER_INDEX,
} from "./lib/knowledge/knowledge";
export type { LearningStack } from "./lib/knowledge/knowledge";
export {
  KNOWLEDGE_STAGES,
  STAGE_LABELS_RU,
  STAGE_ICONS,
  KNOWLEDGE_DIRECTIONS,
  DIRECTION_LABELS_RU,
} from "./lib/knowledge/types";
export { KNOWLEDGE_ARTICLES } from "./lib/knowledge/articles";
export { GLOSSARY_TERMS } from "./lib/knowledge/glossary";
export { KNOWLEDGE_HELP_ENTRIES } from "./lib/knowledge/help";
export type {
  KnowledgeArticle,
  KnowledgeArticleStatus,
  KnowledgeBlock,
  KnowledgeCitation,
  KnowledgeDirection,
  KnowledgeStageId,
  GlossaryTerm,
  KnowledgeHelpEntry,
  KnowledgeHelpFacet,
} from "./lib/knowledge/types";

// Вертикальный срез задачи «Причины» (v2, XAI — spec_tasks_ia_addendum_v1_1.md
// §10/§10.1): паттерн C §11.2 (методы → факторы → деталь), данные —
// GET /v1/session/tasks/causes (apps/api/routers/tasks_session.py).
export { TasksCauses } from "./components/TasksCauses";
export {
  TASK_ROUTES,
  ARTIFACT_STAGE,
  artifactsFromStages,
  pipelineStartedFromStages,
  deriveTaskGateState,
  taskGateReason,
  awaitStageInfo,
  ctaStageInfo,
  taskRecommendedHint,
} from "./lib/task-stops";
export type {
  TaskRoute,
  TaskArtifact,
  TaskGateState,
  StagePointer,
} from "./lib/task-stops";

// Контракт Роль/План/Возможности (зеркало apps/api/plans.py) -- только для UX,
// реальная защита на бэкенде.
export { getCapabilities, PLAN_DEFINITIONS } from "./lib/plans";
export type { Role, PlanName, Capabilities } from "./lib/plans";
export { TrainModelButton } from "./components/TrainModelButton";

// Графики распределения (Recharts) -- пункт 3 контракта «Загрузки»,
// первая точка подключения на платформе. Экспортируется отдельно,
// чтобы переиспользовать на EDA/Preprocessing после одобрения
// стейкхолдерами (см. договорённость с тимлидом, следующий шаг --
// масштабирование за пределы «Загрузки»).
export {
  ScatterDistributionChart,
  HistogramDistributionChart,
  KdeDistributionChart,
  SamplingBadge,
} from "./components/DistributionCharts";
export type { DistributionChartData, ScatterPoint, HistogramBin, KdePoint } from "./components/DistributionCharts";

// График сравнения бэктестов (Recharts) -- вкладка «Моделирование»,
// второе подключение после «Загрузки» (2026-08-14). Данные -- уже
// накопленный backtestResults компонента, не новый запрос.
export { BacktestComparisonChart } from "./components/BacktestComparisonChart";
export { BacktestOofChart } from "./components/BacktestOofChart";

// График детализации проверки (Recharts) -- вкладка «Валидация», третье
// подключение после «Загрузки» и «Моделирования» (2026-08-14).
export { ValidationCheckChart } from "./components/ValidationCheckChart";
export type { ValidationCheckData, ValidationCheckItem } from "./components/ValidationCheckChart";
export { ValidationTypeMatrix } from "./components/ValidationTypeMatrix";
export { ValidationTypePipeline } from "./components/ValidationTypePipeline";
export { ValidationFormatPipeline } from "./components/ValidationFormatPipeline";
export { ValidationRangeOverview } from "./components/ValidationRangeOverview";
export { ValidationRangePipeline } from "./components/ValidationRangePipeline";
export type { RangeProfileItem, RangeProfileResponse } from "./components/ValidationRangeOverview";
export { ValidationConsistencyOverview } from "./components/ValidationConsistencyOverview";
export { ValidationConsistencyPipeline } from "./components/ValidationConsistencyPipeline";
export type {
  ConsistencyProfileItem,
  ConsistencyProfileResponse,
} from "./components/ValidationConsistencyOverview";
export { ValidationUniquenessOverview } from "./components/ValidationUniquenessOverview";
export { ValidationUniquenessPipeline } from "./components/ValidationUniquenessPipeline";
export type {
  UniquenessGroup,
  UniquenessProfile,
  UniquenessProfileResponse,
} from "./components/ValidationUniquenessOverview";
export { ValidationInclusionOverview } from "./components/ValidationInclusionOverview";
export { ValidationInclusionPipeline } from "./components/ValidationInclusionPipeline";
export type {
  InclusionProfileItem,
  InclusionProfileResponse,
} from "./components/ValidationInclusionOverview";
export { ValidationReferentialOverview } from "./components/ValidationReferentialOverview";
export { ValidationReferentialPipeline } from "./components/ValidationReferentialPipeline";
export { ValidationTextQualityOverview } from "./components/ValidationTextQualityOverview";
export { ValidationTextQualityPipeline } from "./components/ValidationTextQualityPipeline";
export { ValidationRegularityOverview } from "./components/ValidationRegularityOverview";
export { ValidationRegularityPipeline } from "./components/ValidationRegularityPipeline";
export type {
  ReferentialProfileItem,
  ReferentialProfileResponse,
} from "./components/ValidationReferentialOverview";
export type {
  TextQualityIssueCounts,
  TextQualityProfileItem,
  TextQualityProfileResponse,
} from "./components/ValidationTextQualityOverview";
export type {
  RegularityGroup,
  RegularityProfile,
  RegularityProfileResponse,
} from "./components/ValidationRegularityOverview";
export type {
  TypeValidationMode,
  ValidationSemanticType,
  ValidationTypeProfileItem,
} from "./components/ValidationTypeMatrix";

// Линейный график + бейджи декомпозиции (Recharts) -- остановка «График»
// вкладки «Загрузка», между «Превью датасета» и «Распределение»
// (2026-08-14).
//
// ⚠️ TODO: компоненты TimeSeriesLineChart.tsx и DecompositionBadges.tsx
//    физически отсутствуют в packages/ui/components/ на момент ремонта
//    этого файла. Экспорты закомментированы до их создания — иначе tsc
//    падает с "Cannot find module". Запланированы в задаче подключения
//    реальных графиков в окно «Обзор» Навигатора и в остановку «График»
//    вкладки «Загрузка». Бэкенд-эндпоинты уже готовы:
//      - GET /v1/session/dataset/timeseries
//      - GET /v1/session/dataset/decomposition
//    (см. apps/api/routers/session.py).
//
export { TimeSeriesLineChart } from "./components/TimeSeriesLineChart";
export type { TimeSeriesPoint, TimeSeriesChartData } from "./components/TimeSeriesLineChart";
export { DecompositionBadges } from "./components/DecompositionBadges";
export type { DecompositionData } from "./components/DecompositionBadges";

// График разложенного ряда (Тренд/Сезонность/Цикличность/Остаток) --
// дополнительный график под бейджами декомпозиции (2026-08-19).
export { DecompositionSeriesChart } from "./components/DecompositionSeriesChart";
export type { DecompositionSeriesData, DecompositionSeriesPoint } from "./components/DecompositionSeriesChart";

// ── Ниже: перенесено без изменений из origin/main (команда, "Моделирование") ──

export { TsAnalysisModeling } from "./components/TsAnalysisModeling";
export { TsAnalysisForecasting } from "./components/TsAnalysisForecasting";
export { ForecastChart } from "./components/ForecastChart";
export { ForecastAccuracyPanel } from "./components/ForecastAccuracyPanel";
export { ForecastHistoryList } from "./components/ForecastHistoryList";
export { ForecastExportMenu } from "./components/ForecastExportMenu";
export {
  CI_METHOD_LABELS,
  ALPHA_SOURCE_LABELS,
} from "./lib/forecasting";
export type {
  CardSummary,
  CiMethod,
  AlphaSource,
  ForecastPoint,
  ForecastRun,
  ForecastTraceEvent,
} from "./lib/forecasting";
export { ModelingTraceabilityOverview } from "./components/ModelingTraceabilityOverview";
export { ModelingWorkflowOverview } from "./components/ModelingWorkflowOverview";

// Типы моделирования (зеркало apps/api/schemas.py).
export type {
  DataProfile,
  ModelCandidate,
  CandidatesRequest,
  CandidatesResponse,
  CandidatesStatistics,
  ApplicabilityLevel,
  PipelineStage,
  ModelFamily,
  BacktestRequest,
  BacktestMetrics,
  BacktestResponse,
  TargetColumnRequest,
  TargetColumnResponse,
} from "./lib/modeling";
export {
  APPLICABILITY_RANK,
  APPLICABILITY_LABEL,
  APPLICABILITY_BADGE,
  MODEL_FAMILIES,
  PIPELINE_STAGES,
  DEFAULT_PROFILE,
  DOMAINS,
  FREQUENCIES,
  BACKTEST_WEIGHTS,
} from "./lib/modeling";

// Панель «Управление правилами» — рендерится внутри TsAnalysisValidation.
export { RulesManagementPanel } from "./components/RulesManagementPanel";

// Блок-схема «Пайплайн автопревью» (Task 22) — статичная информационная
// схема последовательности шагов автопревью в окне «Обзор» Навигатора.
// Рендерится только при активной паре «Загрузка» + «Автопревью и типы
// колонок» (см. TsAnalysisNavigator.tsx). Чисто презентационная, без
// состояния — данные о шагах вынесены в PIPELINE_STEPS для потенциального
// переиспользования в документации/onboarding-туре.
export { UploadAutoPreviewPipeline, PIPELINE_STEPS } from "./components/UploadAutoPreviewPipeline";
export type { PipelineStep } from "./components/UploadAutoPreviewPipeline";

// Статичный линейный график для окна «Обзор» остановки «График»
// (id="chart") секции «Этапы модуля» остановки «Загрузка» (Task 2026-08-29).
// Рендерится только при активной паре «Загрузка» + «График»
// (см. TsAnalysisNavigator.tsx). Чисто презентационный, БЕЗ зависимости
// от useAppShell / activeDataset / сети — данные берутся из
// детерминированного генератора демо-датасета demo_finance_ohlcv.csv
// (getDemoFinanceOhlcvVolumeSeries). Отображается при любых условиях,
// даже если сам датасет удалён из сессии.
export { NavigatorChartPreview } from "./components/NavigatorChartPreview";
export {
  NAVIGATOR_CHART_PREVIEW_DATASET_ID,
  NAVIGATOR_CHART_PREVIEW_DATASET_FILE,
  NAVIGATOR_CHART_PREVIEW_FEATURE,
} from "./components/NavigatorChartPreview";
export {
  getDemoFinanceOhlcvVolumeSeries,
} from "./lib/demoDatasets";
export type { NavigatorChartPoint } from "./lib/demoDatasets";

// Статичная блок-схема алгоритма автоопределения структуры для окна
// «Обзор» остановки «Подтверждение автоопределения» (id="structure_confirm")
// секции «Этапы модуля» остановки «Загрузка» (Task 2026-08-30).
// Рендерится только при активной паре «Загрузка» + «Подтверждение
// автоопределения» (см. TsAnalysisNavigator.tsx). Чисто презентационная,
// БЕЗ зависимости от useAppShell / activeDataset / сети — основана на
// РЕАЛЬНОЙ бэкенд-логике (apps/api/routers/session.py::
// get_structure_detection, app/data/detectors.py). Аналитик мгновенно
// понимает алгоритм: 3 параллельных детектора (date / entity / frequency)
// → StructureDetectionResponse → можно поправить вручную.
export { NavigatorStructureConfirmPreview } from "./components/NavigatorStructureConfirmPreview";

// Статичная блок-схема подсчёта счётчиков качества для окна «Обзор»
// остановки «Teaser качества» (id="quality_teaser") секции «Этапы
// модуля» остановки «Загрузка» (Task 2026-08-30).
// Рендерится только при активной паре «Загрузка» + «Teaser качества»
// (см. TsAnalysisNavigator.tsx). Чисто презентационная, БЕЗ зависимости
// от useAppShell / activeDataset / сети — основана на РЕАЛЬНОЙ
// бэкенд-логике (apps/api/upload_common.py::_compute_quality_teaser,
// apps/api/schemas.py::QualityTeaserOut, отдаётся внутри UploadResponse.quality).
// Аналитик мгновенно понимает: 4 счётчика (missing / outliers / rows /
// duplicates) → QualityTeaserOut → статус warning если любой из 3 > 0.
export { NavigatorQualityTeaserPreview } from "./components/NavigatorQualityTeaserPreview";

// Статичная блок-схема технической информации по колонкам для окна
// «Обзор» остановки «Техническая информация» (id="tech_info") секции
// «Этапы модуля» остановки «Загрузка» (Task 2026-08-31).
// Рендерится только при активной паре «Загрузка» + «Техническая
// информация» (см. TsAnalysisNavigator.tsx). Чисто презентационная,
// БЕЗ зависимости от useAppShell / activeDataset / сети — основана на
// РЕАЛЬНОЙ бэкенд-логике (apps/api/upload_common.py::_compute_column_info,
// apps/api/schemas.py::ColumnInfoOut, отдаётся внутри UploadResponse.columns_info).
// Аналитик мгновенно понимает: 4 ветки type_icon по dtype (datetime →
// numeric → categorical → text, if/elif chain) + 3 метрики (non_null /
// nulls / unique) → ColumnInfoOut[] → таблица 5 колонок во вкладке Загрузка.
export { NavigatorTechInfoPreview } from "./components/NavigatorTechInfoPreview";

// Статичная таблица превью 5+5 строк для окна «Обзор» остановки
// «Превью 5+5 строк» (id="preview_5_5") секции «Этапы модуля» остановки
// «Загрузка» (Task 2026-09-01).
// Рендерится только при активной паре «Загрузка» + «Превью 5+5 строк»
// (см. TsAnalysisNavigator.tsx). Чисто презентационная, БЕЗ зависимости
// от useAppShell / activeDataset / сети — данные берутся из
// детерминированного генератора демо-датасета demo_finance_ohlcv.csv
// (getDemoFinanceOhlcvPreview55, тот же seed, что у NavigatorChartPreview).
// Превью закреплено статично как пример и сохраняется вне зависимости,
// удалён датасет или нет.
export { NavigatorPreview55Preview } from "./components/NavigatorPreview55Preview";
export {
  NAVIGATOR_PREVIEW55_DATASET_FILE,
  NAVIGATOR_PREVIEW55_FEATURE,
} from "./components/NavigatorPreview55Preview";
export {
  getDemoFinanceOhlcvPreview55,
} from "./lib/demoDatasets";
export type { Preview55Data } from "./lib/demoDatasets";

// Статичная визуализация распределения для окна «Обзор» остановки
// «Визуализация распределения» (id="distribution") секции «Этапы модуля»
// остановки «Загрузка» (Task 2026-09-02).
// Рендерится только при активной паре «Загрузка» + «Визуализация
// распределения» (см. TsAnalysisNavigator.tsx). Чисто презентационная,
// БЕЗ зависимости от useAppShell / activeDataset / сети — данные берутся
// из детерминированного генератора демо-датасета demo_energy_consumption.csv
// (getDemoEnergyDistributionData, тот же seed, что у демо-датасета
// «Энергопотребление по регионам» во вкладке «Загрузка»). Переиспользует
// существующие ScatterDistributionChart/HistogramDistributionChart/
// KdeDistributionChart из DistributionCharts.tsx + 8 Metric-бейджей.
// Визуализация закреплена статично как пример и сохраняется вне
// зависимости, удалён датасет или нет.
export { NavigatorDistributionPreview } from "./components/NavigatorDistributionPreview";
export {
  NAVIGATOR_DISTRIBUTION_DATASET_FILE,
  NAVIGATOR_DISTRIBUTION_FEATURE,
} from "./components/NavigatorDistributionPreview";
export {
  getDemoEnergyDistributionData,
} from "./lib/demoDatasets";
export type {
  DistributionStats,
  DistributionPreviewData,
} from "./lib/demoDatasets";

// Раскрытие/схлопывание вложенных графиков «Обзора» (Task 97, Этап 1).
// Фундамент фичи: провайдер на уровень одного Обзора + панель одного
// визуального блока + иконка-бейдж. Подключение Обзоров — Этапы 2–4
// чек-листа ExpandableChartCoverage.test.ts; спецификация —
// spec_max_graf_fix.md в корне репозитория.
export { ExpandableChartsProvider } from "./components/ExpandableChartsProvider";
export { ExpandableChartPanel } from "./components/ExpandableChartPanel";
export type { ExpandableChartPanelProps } from "./components/ExpandableChartPanel";
export { ChartExpandToggle } from "./components/ChartExpandToggle";
export type { ChartExpandToggleProps } from "./components/ChartExpandToggle";
export {
  CHART_EXPAND_LABEL_COLLAPSED,
  CHART_EXPAND_LABEL_EXPANDED,
} from "./components/ChartExpandToggle";
export {
  useExpandableChartState,
  useExpandableChartActions,
} from "./hooks/useExpandableChart";
export type {
  ExpandableChartsState,
  ExpandableChartsActions,
} from "./hooks/useExpandableChart";

// ═══ Task DKT-1 — провайдер темы платформы (spec_dark_theme.md §4.3) ═══
// Контракт темы §5: localStorage["cisstat-theme"], класс .dark на <html>,
// инициализация localStorage → prefers-color-scheme → light. Обе оболочки
// используют ОДИН ключ и ОДИН класс (общий packages/ui). NO_FOUC_SCRIPT —
// блокирующий inline-скрипт в <head> layout до гидратации (§4.5).
export {
  ThemeProvider,
  useTheme,
  applyTheme,
  resolveInitialTheme,
  NO_FOUC_SCRIPT,
  THEME_STORAGE_KEY,
  THEME_DARK_CLASS,
  THEME_META_COLOR,
} from "./context/ThemeContext";
export type { Theme, ThemeContextValue } from "./context/ThemeContext";
export { ThemeToaster } from "./components/ThemeToaster";

// ── «Доступ и тарифы» (/pricing, Task ACCESS-TARIFFS-PAGE) ─────
// Публичная страница (четвёртый бейдж первого ряда главной,
// HOME_ROUTES[3]; та же цель у пункта шапки «Тарифы», подменю
// «О платформе» и ссылки «Обновить план →»). v1 — статическая
// информационная поверхность без API (постановка тимлида 02.01.2027):
// данные — lib/pricing.ts, строки таблицы тарифов выводятся из
// PLAN_DEFINITIONS (generated контракт), литеральных цен нет.
// Standalone-only: embedded маршрут не использует.
export { PricingPage } from "./components/PricingPage";
export { PricingPageBackground } from "./components/PricingPageBackground";
export {
  planFactsRows,
  PERSONAL_TRIAL_FACTS,
  PRICING_COMMERCIAL_EMAIL,
} from "./lib/pricing";
