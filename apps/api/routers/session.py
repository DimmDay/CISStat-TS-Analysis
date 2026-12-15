# apps/api/routers/session.py
"""
Сессия анализа (AnalysisSession) -- ОБЩИЙ роутер, НЕ дублируется под
/v1/public и /v1/internal. Причина: сессия идентифицируется cookie
браузера, а не API-ключом -- нужна одинаково embedded- и
standalone-фронтенду, включая неавторизованного посетителя standalone,
у которого никакого API-ключа ещё нет. Дублировать под двумя
префиксами означало бы наступить на те же грабли "N копий одной
функции", о которых предупреждает docs/MIGRATION_ARCHITECTURE.md §7.2.

Используется Home page (packages/ui/components/EmbeddedHome.tsx,
apps/standalone/components/StandaloneHome.tsx) для sessions-aware
логики "рабочий стол vs онбординг/маркетинг".
"""
from apps.api.scientific import ScientificRoute, scientific_guard
from apps.api.scientific_dataset_meta import column_units as trusted_column_units
from apps.api.scientific_preprocessing_meta import (  # SVIS-06
    frequency_axis_facts,
    scaled_units_decl,
    transformed_units_decl,
)
import logging
import math
import re
from pathlib import Path
from typing import Any, Optional, Union

import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, Query, Request, Response, Depends

# PROGR-24-ORIGIN-A (spec_status_original_series.md): реестр происхождения
# колонок и каноническая область гейтов качества -- единая точка регистрации
# (хелпер до/после apply) и область профилей «Пропусков»/«Выбросов»/
# «Регулярности» и проверок «Валидации».
from apps.api.column_origin import (
    canonical_columns,
    derived_columns_in_frame,
    operation_added_columns,
    register_derived_columns,
    scope_frame,
    unregister_derived_columns,
)
from apps.api.chart_data import MAX_ZOOM_POINTS, build_histogram, build_kde, build_kde_meta, build_scatter_series, build_timeseries_points
from apps.api.decomposition_data import build_decomposition, build_decomposition_series
from apps.api.eda_correlation import build_eda_correlation
from apps.api.eda_distribution import build_eda_distribution
from apps.api.eda_feature_selection import build_eda_feature_selection
from apps.api.eda_ih import build_eda_ih
from apps.api.eda_seasonality import build_eda_seasonality
from apps.api.eda_stationarity import build_eda_stationarity
from apps.api.billing.compute_runtime import compute_route
from apps.api.eda_structural_breaks import build_eda_structural_breaks
from apps.api.eda_validation_strategy import build_eda_validation_strategy
from apps.api.eda_model_matrix import build_eda_model_matrix
from apps.api.preprocessing_stationarity import (
    build_stationarity_profile,
    preview_stationarity_transformation,
)
from apps.api.preprocessing_spectral import (
    build_preprocessing_spectral_profile,
    preview_spectral_selection,
)
from apps.api.preprocessing_feature_engineering import (
    build_feature_generation_profile,
    preview_feature_generation,
)
from apps.api.preprocessing_scaling import (
    build_scaling_profile,
    preview_scaling_recipe,
)
# DOCLOG-E2E-RECHECK-1-FIX (C03): единая точка producer→artifact
# промоушена -- научные результаты фиксируются в durable-слое в момент
# capture/check/apply (см. apps/api/promotion_integration.py).
from apps.api import promotion_integration as _promotion
from apps.api.schemas import (
    ColumnDetectionOut,
    ColumnStatsOut,
    ColumnStatsValues,
    ConsistencyCorrectionResultOut,
    ConsistencyProfileItemOut,
    DatasetConsistencyCorrectionRequest,
    DatasetConsistencyCorrectionResponse,
    DatasetConsistencyProfileResponse,
    DatasetEdaCorrelationResponse,
    DatasetEdaDistributionResponse,
    DatasetEdaFeatureSelectionResponse,
    DatasetEdaIhResponse,
    DatasetEdaSeasonalityResponse,
    DatasetEdaStationarityResponse,
    DatasetEdaStructuralBreaksResponse,
    DatasetEdaValidationStrategyResponse,
    DatasetEdaModelMatrixResponse,
    DatasetStatsResponse,
    DatasetSummaryOut,
    DatasetFormatCorrectionRequest,
    DatasetFormatCorrectionResponse,
    DatasetFormatProfileResponse,
    DatasetInclusionCorrectionRequest,
    DatasetInclusionCorrectionResponse,
    DatasetInclusionProfileResponse,
    DatasetMissingCorrectionRequest,
    DatasetMissingCorrectionResponse,
    DatasetMissingCorrelationResponse,
    DatasetMissingDistributionResponse,
    DatasetMissingEditorRowsResponse,
    DatasetMissingManualCorrectionsRequest,
    DatasetMissingManualCorrectionsResponse,
    MissingEditorColumnOut,
    MissingEditorRowOut,
    DatasetOutlierCorrectionRequest,
    DatasetOutlierCorrectionResponse,
    DatasetOutlierBoxplotResponse,
    DatasetOutlierDensityResponse,
    DatasetOutlierEditorRowsResponse,
    DatasetOutlierHistogramResponse,
    DatasetOutlierLineResponse,
    DatasetOutlierManualCorrectionsRequest,
    DatasetOutlierManualCorrectionsResponse,
    DatasetOutlierProfileResponse,
    DatasetPassportCaptureResponse,
    DatasetPassportCompareResponse,
    DatasetPassportStatusResponse,
    DatasetMissingMatrixResponse,
    DatasetMissingProfileResponse,
    DerivedMissingSummaryOut,
    DerivedOutlierSummaryOut,
    DatasetPreprocessingCheckModesRequest,
    DatasetPreprocessingCheckModesResponse,
    DatasetPreprocessingDecompositionProfileResponse,
    DatasetPreprocessingDecompositionRequest,
    DatasetPreprocessingDecompositionResponse,
    DatasetPreprocessingVarianceProfileResponse,
    DatasetPreprocessingVarianceRequest,
    DatasetPreprocessingVarianceResponse,
    DatasetPreprocessingSmoothingProfileResponse,
    DatasetPreprocessingSmoothingRequest,
    DatasetPreprocessingSmoothingResponse,
    DatasetPreprocessingStationarityProfileResponse,
    DatasetPreprocessingStationarityRequest,
    DatasetPreprocessingStationarityResponse,
    DatasetPreprocessingSpectralProfileResponse,
    DatasetPreprocessingSpectralSelectionRequest,
    DatasetPreprocessingSpectralSelectionResponse,
    DatasetPreprocessingFeatureGenerationProfileResponse,
    DatasetPreprocessingFeatureGenerationRequest,
    DatasetPreprocessingFeatureGenerationResponse,
    DatasetPreprocessingScalingProfileResponse,
    DatasetPreprocessingScalingRecipeRequest,
    DatasetPreprocessingScalingRecipeResponse,
    DatasetRangeCorrectionRequest,
    DatasetRangeCorrectionResponse,
    DatasetRangeProfileResponse,
    DatasetPreprocessingRegularityProfileResponse,
    DatasetRegularityCorrectionRequest,
    DatasetRegularityCorrectionResponse,
    DatasetRegularityIntervalsResponse,
    DatasetRegularityProfileResponse,
    DatasetRegularityTimelineResponse,
    DatasetSufficiencyPlanRequest,
    DatasetSufficiencyPlanResponse,
    DatasetSufficiencyProfileResponse,
    DatasetReferentialCorrectionRequest,
    DatasetReferentialCorrectionResponse,
    DatasetReferentialProfileResponse,
    DatasetTextQualityCorrectionRequest,
    DatasetTextQualityCorrectionResponse,
    DatasetTextQualityProfileResponse,
    DatasetTypeConversionRequest,
    DatasetTypeConversionResponse,
    DatasetTypeSchemaRequest,
    DatasetTypeSchemaResponse,
    DatasetUniquenessCorrectionRequest,
    DatasetUniquenessCorrectionResponse,
    DatasetUniquenessProfileResponse,
    DatasetValidationRulesRequest,
    DatasetValidationRulesResponse,
    DatasetValidationCheckModesRequest,
    DatasetValidationCheckModesResponse,
    DatasetValidateResponse,
    DecompositionResponse,
    DecompositionSeriesPoint,
    DecompositionSeriesResponse,
    DetectionCandidateOut,
    DistributionChartResponse,
    DateColumnCandidateOut,
    DateColumnRequest,
    DateColumnResponse,
    EntityFilterRequest,
    EntityFilterResponse,
    HistogramBin,
    KdePoint,
    PanelAggregateRequest,
    PanelAggregateResponse,
    PanelBalanceResponse,
    ScatterPoint,
    SessionStateResponse,
    StructureDetectionResponse,
    FrequencyDetectionOut,
    FormatCorrectionResultOut,
    FormatProfileItemOut,
    InclusionCorrectionResultOut,
    InclusionProfileItemOut,
    MissingCorrectionResultOut,
    MissingProfileItemOut,
    MissingRowHistogramItemOut,
    OutlierBoxplotGroupOut,
    OutlierCorrectionResultOut,
    OutlierBoundsOut,
    OutlierDensityPointOut,
    OutlierHistogramBinOut,
    OutlierProfileItemOut,
    OutlierScatterPointOut,
    RangeCorrectionResultOut,
    RangeProfileItemOut,
    RegularityProfileOut,
    SufficiencyProfileOut,
    ReferentialCorrectionResultOut,
    ReferentialProfileItemOut,
    TextQualityCorrectionResultOut,
    TextQualityProfileItemOut,
    TargetColumnRequest,
    TargetColumnResponse,
    TimeSeriesGap,
    TimeSeriesPoint,
    TimeSeriesResponse,
    TypeConversionResultOut,
    UnitDeclaration,
    UniquenessProfileOut,
    UploadResponse,
    ValidationCheckItem,
    ValidationCheckResult,
    ValidationTypeProfileOut,
    DatasetRowsResponse,
    DatasetDerivedColumnsResponse,
    DatasetDerivedColumnsDeleteRequest,
    DatasetDerivedColumnsDeleteResponse,
    DerivedColumnOut,
)
from app.core.passport import (
    calculate_ts_passport,
    prepare_passport_series,
    series_fingerprint,
)
# PGV-06 (§9): сравнение паспортов -- ТОЛЬКО через versioned adapter
# общего pure comparison resolver'а (без прямой ссылки на приватный
# движок; формулы -- в app/core/passport, не в orchestration).
from apps.api.passport_comparison import compare_passports_via_engine
from app.data.detectors import (
    detect_column_frequency,
    score_all_columns_as_date,
    score_all_columns_as_entity_group,
    smart_to_datetime,
)
from validation.engine import profile_consistency, profile_formats, profile_inclusion, profile_ranges, profile_uniqueness, validate_dataframe
from validation.inclusion import coerce_inclusion_rule_to_series
from validation.referential import profile_referential
from validation.regularity import normalize_frequency, profile_regularity, regularity_intervals, regularity_timeline
from validation.sufficiency import DEFAULT_THRESHOLDS, profile_sufficiency
from validation.text_quality import profile_text_quality
from validation.rule_resolver import CHECK_IDS, resolve_validation_rules
from apps.api.consistency_correction import preview_consistency_corrections
from apps.api.format_correction import preview_format_corrections
from apps.api.inclusion_correction import preview_inclusion_corrections
from apps.api.missing_correction import preview_missing_corrections
from app.preprocessing.missing import (
    missing_correlation,
    missing_distribution_comparison,
    missing_matrix,
    missing_per_row_histogram,
    missing_summary,
    profile_missing,
    _semantic_class,  # MANUAL-MISSING-1: ЕДИНАЯ классификация семантики (вторая реализация запрещена)
)
from apps.api.outliers_correction import detect_mask_on_residual, outlier_boxplot_groups, preview_outlier_corrections
from app.preprocessing.outliers import detect_outlier_mask, method_bounds, outliers_summary, profile_outliers
from apps.api.range_correction import preview_range_corrections
from apps.api.referential_correction import preview_referential_corrections
from apps.api.regularity_correction import preview_regularity_correction
from apps.api.preprocessing_decomposition import (
    build_preprocessing_decomposition,
    preview_decomposition_outputs,
)
from apps.api.preprocessing_variance import (
    build_variance_profile,
    preview_variance_transformation,
)
from apps.api.preprocessing_smoothing import (
    build_smoothing_profile,
    preview_smoothing_transformation,
)
from apps.api.research_runs import get_dataset_file_store, record_run_event
from apps.api.sufficiency_plan import preview_sufficiency_plan
from apps.api.text_quality_correction import preview_text_quality_corrections
from apps.api.trace_events import make_trace_event, stamp_envelope
from apps.api.type_conversion import preview_type_conversions
from apps.api.uniqueness_correction import preview_uniqueness_correction
from apps.api.session_store import (
    AnalysisSession,
    DatasetInfo,
    PASSPORT_STAGES,
    format_size_label,
    get_or_create_session_id,
    get_session_store,
)
from apps.api.target_column_rule import (
    USER_SOURCE,
    auto_fix_and_seed,
    numeric_columns as _get_numeric_columns,
    suggest_target_column,
)
from apps.api.upload_common import _compute_column_info, _compute_parse_warnings, _compute_quality_teaser

logger = logging.getLogger(__name__)


def _sufficiency_plan_is_current(
    plan: dict,
    profile: dict,
    dataframe: pd.DataFrame,
) -> bool:
    """Не позволяет старому решению скрыть изменившийся профиль ряда."""
    if not plan or plan.get("strategy") not in {"restrict_models", "flag_groups", "drop_groups"}:
        return False
    eligible = [item["group"] for item in profile["groups"] if item["failed_checks"] == 0]
    insufficient = [item["group"] for item in profile["groups"] if item["failed_checks"] > 0]
    capabilities = [
        {
            "group": item["group"],
            "available": item["available_capabilities"],
            "unavailable": item["unavailable_capabilities"],
        }
        for item in profile["groups"]
    ]
    return bool(
        profile["applicable"]
        and plan.get("target_column") == profile.get("target_column")
        and plan.get("date_column") == profile.get("date_column")
        and plan.get("entity_column") == profile.get("entity_column")
        and plan.get("thresholds") == profile.get("thresholds")
        and plan.get("seasonal_period") == profile.get("seasonal_period")
        and plan.get("eligible_groups") == eligible
        and plan.get("insufficient_groups") == insufficient
        and plan.get("capabilities") == capabilities
        and (
            plan.get("strategy") != "flag_groups"
            or "_sufficiency_eligible" in dataframe.columns
        )
    )

router = APIRouter(route_class=ScientificRoute, dependencies=[Depends(scientific_guard)])

DEMO_DATASET_PATH = Path(__file__).resolve().parent.parent / "demo_data" / "sales_demo.csv"


def _effective_validation_check_modes(session: AnalysisSession) -> dict[str, str]:
    """Return all check modes; missing persisted values are backward-compatible auto."""
    allowed_modes = {"auto", "enabled", "disabled"}
    return {
        check_id: (
            session.validation_check_modes.get(check_id, "auto")
            if session.validation_check_modes.get(check_id, "auto") in allowed_modes
            else "auto"
        )
        for check_id in CHECK_IDS
    }


# Остановки степпера «Предобработка» (TsAnalysisPreprocessing.tsx :: CHECKS).
# Список фиксирован здесь (а не выведен динамически), т.к. большинство
# остановок ещё не имеют backend-реализации -- у режима пока нет эффекта
# для них, но словарь модели/persist готов заранее, чтобы не пришлось
# менять формат сессии, когда очередная остановка получит бэкенд.
PREPROCESSING_CHECK_IDS = (
    "missing", "outliers", "regularity", "decomposition", "variance_stab",
    "smoothing", "stationarity", "spectral", "feature_eng", "scaling",
)


def _effective_preprocessing_check_modes(session: AnalysisSession) -> dict[str, str]:
    """Тот же контракт, что _effective_validation_check_modes, для другого степпера."""
    allowed_modes = {"auto", "enabled", "disabled"}
    return {
        check_id: (
            session.preprocessing_check_modes.get(check_id, "auto")
            if session.preprocessing_check_modes.get(check_id, "auto") in allowed_modes
            else "auto"
        )
        for check_id in PREPROCESSING_CHECK_IDS
    }


# ── PROGR-24-ORIGIN-A (spec_status_original_series.md): каноническая
# область профилей качества и информационный канал производных ──────────
# Гейты (пропуски/выбросы/регулярность/валидация) считают по
# canonical_columns(session) -- исходному ряду; по производным колонкам
# профиль считается ОТДЕЛЬНО и отдаётся полем derived_summary, ВНЕ статуса
# и вне свёртки «любой warning окрашивает стадию».


def _derived_missing_summary(
    df: pd.DataFrame, derived_names: list[str]
) -> Optional[DerivedMissingSummaryOut]:
    """Информационный профиль пропусков производных колонок (вне статуса).

    None = производных колонок в датафрейме нет -- поле отсутствует и в
    старых клиентах не требует обработки (обратная совместимость)."""
    if not derived_names:
        return None
    profiles = profile_missing(scope_frame(df, derived_names))
    return DerivedMissingSummaryOut(
        total_columns=len(derived_names),
        total_missing=sum(item["missing_count"] for item in profiles),
        affected_columns=[item["column"] for item in profiles if item["missing_count"] > 0],
        columns=[MissingProfileItemOut(**item) for item in profiles],
    )


def _derived_outlier_summary(
    df: pd.DataFrame,
    derived_names: list[str],
    method: str = "iqr",
    param: Any = None,
) -> Optional[DerivedOutlierSummaryOut]:
    """Информационный профиль выбросов производных колонок (вне статуса).

    method/param -- те же, что у основного профиля ответа, чтобы канал был
    сопоставим с ним по шкале (всплески разностного ряда -- другой
    статистический вопрос, но счёт в тех же единицах профиля)."""
    if not derived_names:
        return None
    profiles = profile_outliers(scope_frame(df, derived_names), method=method, param=param)
    summary = outliers_summary(profiles, total_rows=len(df))
    return DerivedOutlierSummaryOut(
        total_columns=len(derived_names),
        total_numeric_columns=summary["total_numeric_columns"],
        total_outliers=summary["total_outliers"],
        affected_columns=list(summary["affected_columns"]),
        columns=[OutlierProfileItemOut(**item) for item in profiles],
    )


def _preprocessing_missing_status(
    mode: str, total_columns: int, total_missing: int
) -> tuple[str, Optional[str]]:
    """Статус степпера остановки «Пропуски» с учётом режима.

    В отличие от валидационных проверок (ranges/formats/...), у «Пропусков»
    нет отдельного настраиваемого правила -- проверка либо безусловно
    выполнима (в датасете есть хотя бы одна колонка), либо нет. Поэтому
    auto и enabled расходятся ТОЛЬКО в... нигде: включить проверку
    принудительно, когда датасету физически нечего проверять, нельзя
    заставить появиться колонки -- то есть "needs_rule"-аналога здесь не
    существует, и enabled ведёт себя как auto. Единственная развилка,
    которую вносит режим, -- explicit disabled.
    """
    if mode == "disabled":
        return "skipped", "disabled"
    if total_columns == 0:
        return "skipped", "not_required"
    return ("warning" if total_missing > 0 else "done"), None


def _preprocessing_outliers_status(
    mode: str, total_numeric_columns: int, total_outliers: int
) -> tuple[str, Optional[str]]:
    """Тот же контракт, что _preprocessing_missing_status: у «Выбросов»
    тоже нет отдельного настраиваемого правила (метод/параметр -- это
    выбор способа СЧИТАТЬ, а не условие применимости), поэтому auto и
    enabled расходятся так же, как и для «Пропусков» -- НИГДЕ, кроме
    explicit disabled. Единственное отличие от missing: "не применимо"
    здесь наступает при отсутствии ЧИСЛОВЫХ колонок, а не колонок вообще
    -- метод статистически не определён для текста/категорий."""
    if mode == "disabled":
        return "skipped", "disabled"
    if total_numeric_columns == 0:
        return "skipped", "not_required"
    return ("warning" if total_outliers > 0 else "done"), None


def _preprocessing_regularity_status(
    mode: str, applicable: bool, total_violations: int
) -> tuple[str, Optional[str]]:
    """Тот же контракт auto/enabled/disabled, что у Пропусков/Выбросов.
    «Регулярность» тоже не имеет отдельного настраиваемого правила --
    applicable решается автодетекцией колонки даты внутри profile_regularity
    (найдена ли колонка с датой и ≥2 корректных временных метки), а не
    выбором аналитика. "Не применимо" -- когда эта автодетекция не нашла
    подходящую временную ось (например, чисто кросс-секционные данные без
    даты вовсе, или дата единственна и не даёт ни одного интервала)."""
    if mode == "disabled":
        return "skipped", "disabled"
    if not applicable:
        return "skipped", "not_required"
    return ("warning" if total_violations > 0 else "done"), None


def _preprocessing_decomposition_status(
    mode: str, applicable: bool, warnings: int
) -> tuple[str, Optional[str]]:
    """Успешный STL — done; диагностические проблемы остатка — warning."""
    if mode == "disabled":
        return "skipped", "disabled"
    if not applicable:
        return "skipped", "not_required"
    return ("warning" if warnings > 0 else "done"), None


def _preprocessing_variance_status(
    mode: str, applicable: bool, needs_stabilization: bool
) -> tuple[str, Optional[str]]:
    """warning означает найденную потребность, а не ошибку transform."""
    if mode == "disabled":
        return "skipped", "disabled"
    if not applicable:
        return "skipped", "not_required"
    return ("warning" if needs_stabilization else "done"), None


def _preprocessing_smoothing_status(
    mode: str, applicable: bool, needs_smoothing: bool
) -> tuple[str, Optional[str]]:
    """warning означает диагностическую потребность сравнить фильтры."""
    if mode == "disabled":
        return "skipped", "disabled"
    if not applicable:
        return "skipped", "not_required"
    return ("warning" if needs_smoothing else "done"), None


def _preprocessing_stationarity_status(
    mode: str, applicable: bool, needs_transformation: bool
) -> tuple[str, Optional[str]]:
    """warning означает потребность в аналитическом решении о преобразовании."""
    if mode == "disabled":
        return "skipped", "disabled"
    if not applicable:
        return "skipped", "not_required"
    return ("warning" if needs_transformation else "done"), None


def _preprocessing_spectral_status(
    mode: str, applicable: bool,
) -> tuple[str, Optional[str]]:
    """Спектр — аналитическая остановка: отсутствие пика не является ошибкой."""
    if mode == "disabled":
        return "skipped", "disabled"
    if not applicable:
        return "skipped", "not_required"
    return "done", None


def _preprocessing_feature_generation_status(
    mode: str, applicable: bool, generated: bool,
) -> tuple[str, Optional[str]]:
    """До apply остановка требует решения; применённый актуальный набор — done."""
    if mode == "disabled":
        return "skipped", "disabled"
    if not applicable:
        return "skipped", "not_required"
    return ("done" if generated else "warning"), None


def _preprocessing_scaling_status(
    mode: str, applicable: bool, configured: bool,
) -> tuple[str, Optional[str]]:
    """Scaling зависит от модели; warning означает несохранённый рецепт."""
    if mode == "disabled":
        return "skipped", "disabled"
    if not applicable:
        return "skipped", "not_required"
    return ("done" if configured else "warning"), None


def _to_response(session: AnalysisSession) -> SessionStateResponse:
    dataset = None
    if session.dataset:
        dataset = DatasetSummaryOut(
            dataset_id=session.dataset.dataset_id,
            name=session.dataset.name,
            rows=session.dataset.rows,
            columns=session.dataset.columns,
            size_label=session.dataset.size_label,
        )
    return SessionStateResponse(
        has_active_dataset=session.dataset is not None,
        dataset=dataset,
        stages=session.stages,
        last_active_stage=session.last_active_stage,
        target_column=session.target_column,
        target_column_source=session.target_column_source,
        date_column=session.date_column,
        # AUDIT-C: серверный контекст расчёта и ревизия данных -- клиент
        # читает, не вычисляет (план §6 GREEN: «API отдаёт устойчивый
        # контекст, UI его получает»).
        context_id=session.current_context_id(),
        data_revision=session.data_revision,
        updated_at=session.updated_at,
    )


@router.get("/current", response_model=SessionStateResponse)
def get_current_session(request: Request, response: Response):
    """Вызывается Home page при монтировании -- решает "рабочий стол vs
    онбординг/маркетинг" по has_active_dataset. Создаёт cookie сессии
    при первом визите, если её ещё нет (пустая сессия, всё pending)."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    return _to_response(session)


@router.post("/demo", response_model=SessionStateResponse)
def load_demo_dataset(request: Request, response: Response):
    """«Попробовать на демо-данных» -- кнопка на Home (embedded онбординг,
    по решению тимлида: снимает барьер "нет своего файла под рукой")."""
    if not DEMO_DATASET_PATH.exists():
        raise HTTPException(status_code=500, detail="Демо-датасет не найден на сервере")

    df = pd.read_csv(DEMO_DATASET_PATH)
    from apps.api.scientific import enforce_dataframe
    enforce_dataframe(request, df)
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    # DOCLOG-0 (§15.1): привязка владельца при загрузке демо-датасета
    # (та же семантика, что у register_uploaded_dataframe):
    # first-write-wins, субъект-суррогат = псевдоним cookie.
    session.ensure_owner_binding()

    from apps.api.authentication.demo_lifecycle import prepare_analysis
    prepare_analysis()
    demo_name = "demo_sales.csv (демо-датасет)"
    demo_size_label = format_size_label(DEMO_DATASET_PATH.stat().st_size)
    # PROGR-5 (§12 п.3): демо регистрируется в файловом слое как
    # builtin_demo (файл встроен в приложение, restore перечитывает его
    # без копии). Best-effort: сбой диска не роняет демо-загрузку.
    try:
        fingerprint = get_dataset_file_store().register_demo(
            DEMO_DATASET_PATH,
            name=demo_name,
            rows=len(df),
            columns=len(df.columns),
            size_label=demo_size_label,
        )
    except Exception:
        logger.warning(
            "Demo: регистрация в файловом слое не удалась (restore невозможен)",
            exc_info=True,
        )
        fingerprint = ""

    session.set_dataset(
        DatasetInfo(
            dataset_id="demo-sales",
            name=demo_name,
            rows=len(df),
            columns=len(df.columns),
            size_label=demo_size_label,
            dataset_fingerprint=fingerprint,
            # SVIS-02: демо-датасет -- честное происхождение "demo";
            # синтетика -- платформенный факт (build_dataset_block).
            source_kind="demo",
            source_description="Встроенный демонстрационный датасет платформы",
        ),
        df,
    )
    # PROGR-25-A (правка R2 акта): то же правило авто-фиксации, что и
    # при upload -- единая точка target_column_rule.auto_fix_and_seed.
    # Встроенный sales_demo.csv имеет ДВЕ числовые (sales, profit) --
    # честная неоднозначность: фиксации и события нет, селектор остаётся
    # путём выбора; датасет с единственной числовой фиксируется как
    # source="auto".
    auto_fix_and_seed(session)
    # КОНТРАКТ SessionStore: мутация -- обязательно save().
    store.save(session)
    return _to_response(session)


@router.get("/dataset", response_model=UploadResponse)
def get_session_dataset(request: Request, response: Response):
    """
    Восстанавливает превью/техинфо/качество для уже загруженного в сессию
    датасета -- нужно, когда пользователь попадает на «Загрузку» не через
    сам аплоад, а по кнопке «Продолжить» с Home при уже активном датасете
    в сессии (см. WorkbenchSummary). Пересчитывает из session.dataframe --
    тот же DataFrame, что видел исходный upload, не запрашивает файл заново.
    """
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataset is None or session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    df = session.dataframe
    head_rows = df.head(5).values.tolist()
    tail_rows = df.tail(5).values.tolist()
    head = [[str(cell) for cell in row] for row in head_rows]
    tail = [[str(cell) for cell in row] for row in tail_rows]
    head = [[str(col) for col in df.columns.tolist()]] + head

    payload = UploadResponse(
        dataset_id=session.dataset.dataset_id,
        name=session.dataset.name,
        rows=session.dataset.rows,
        columns=session.dataset.columns,
        preview={"head": head, "tail": tail},
        columns_info=_compute_column_info(df),
        quality=_compute_quality_teaser(df),
        size_label=session.dataset.size_label,
        parse_warnings=_compute_parse_warnings(df),
        # SVIS-05: честное происхождение датасета (SVIS-02 DatasetInfo);
        # legacy-документы без маркировки дают "" -- экран показывает
        # честное «источник не зафиксирован», не выдуманный kind
        source_kind=getattr(session.dataset, "source_kind", "") or "",
        source_description=getattr(session.dataset, "source_description", "") or "",
        error=None,
    )
    # PGV-03: три вида остановки «Обзор» -- один ответ, раздельные срезы
    _promotion.notify_visual_result(
        request, session,
        view_ids=(
            "upload.overview.preview",
            "upload.overview.tech_table",
            "upload.quality.teaser",
        ),
        response=payload.model_dump(mode="json"),
        http_response=response,
    )
    return payload


# Капа размера страницы GET /dataset/rows (UI-UPLOAD-FULL-1): защита
# бэкенда от запросов-мегапейджей; фронт ходит страницами по 200.
FULL_ROWS_MAX_LIMIT = 1000


@router.get("/dataset/rows", response_model=DatasetRowsResponse)
def get_dataset_rows(
    request: Request,
    response: Response,
    offset: int = Query(0, ge=0, description="Смещение окна от начала датасета"),
    limit: int = Query(
        200,
        ge=1,
        le=FULL_ROWS_MAX_LIMIT,
        description=f"Размер окна (1..{FULL_ROWS_MAX_LIMIT})",
    ),
):
    """
    Окно строк ПОЛНОГО датасета -- вкладка «Весь датасет» остановки
    «Превью датасета» (UI-UPLOAD-FULL-1, 2026-10-14, постановка тимлида).
    Дополняет остановку «Обзор» контракта: раньше аналитик видел только
    head/tail превью, теперь может прокрутить весь датасет от начала до
    конца (фронт -- виртуализация по позиции ползунка, окна строк
    догружаются отсюда по мере прокрутки).

    Данные -- session.dataframe (ТОТ ЖЕ DataFrame, что видел upload, не
    перечитываем файл). Представление ячеек -- str(cell), ровно как в
    превью /dataset: значения вкладок «Превью» и «Весь датасет» совпадают
    посимвольно (пинится тестом tests/api/test_dataset_rows.py).
    """
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataset is None or session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    df = session.dataframe
    total_rows = int(len(df))
    window = df.iloc[offset : offset + limit]
    rows = [[str(cell) for cell in row] for row in window.values.tolist()]
    returned = len(rows)
    return DatasetRowsResponse(
        columns=[str(col) for col in df.columns.tolist()],
        rows=rows,
        offset=offset,
        limit=limit,
        total_rows=total_rows,
        returned=returned,
        has_more=(offset + returned) < total_rows,
    )


@router.get("/dataset/derived-columns", response_model=DatasetDerivedColumnsResponse)
def get_dataset_derived_columns(request: Request, response: Response):
    """
    Read-only реестр производных колонок сессии -- метаданные для кнопки
    «Редактор датасета» Мастеров остановок, добавляющих колонки
    (DATASET-VIEW-EDITOR-1, 2026-10-16, проект решения в worklog10.md).

    Источник истины -- session.derived_columns (PROGR-24-ORIGIN-A,
    ЕДИНАЯ ТОЧКА register_derived_columns во всех apply-эндпоинтах,
    добавляющих колонки; происхождение НЕ угадывается по суффиксу имени).
    Ответ -- derived_columns_in_frame(session): реестр ∩ фактические
    колонки датафрейма -- append-only совместимость (запись о колонке,
    удалённой мимо реестра, в ответ не попадает). Сортировка по
    created_at -- порядок появления колонок в датасете.

    СТРОГО read-only: НИ touch, НИ save, НИ set_dataframe -- чтение
    сессии не меняет data_revision (мутационная безопасность R6 проекта
    решения, пинится тестом tests/api/test_dataset_derived_columns.py).
    Строки НЕ отдаёт: единственный источник строк -- GET /dataset/rows,
    читающий живой session.dataframe (уже включает производные колонки).

    Совместимость (column_origin.py): старые сессии без реестра и свежие
    загрузки отдают columns: [] -- честное отсутствие, НЕ ноль-заглушка.
    """
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataset is None or session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    registry = session.derived_columns or {}
    columns_out: list[DerivedColumnOut] = []
    for name in derived_columns_in_frame(session):
        meta = registry.get(name, {})
        columns_out.append(
            DerivedColumnOut(
                column=name,
                stage=str(meta.get("stage", "")),
                source=str(meta.get("source", "")),
                created_at=str(meta.get("created_at", "")),
            )
        )
    columns_out.sort(key=lambda entry: entry.created_at)
    return DatasetDerivedColumnsResponse(columns=columns_out, total=len(columns_out))


@router.post("/dataset/derived-columns/delete", response_model=DatasetDerivedColumnsDeleteResponse)
def delete_dataset_derived_columns(
    payload: DatasetDerivedColumnsDeleteRequest,
    request: Request,
    response: Response,
):
    """
    Сохранение удаления добавленных (производных) колонок из «Редактора
    датасета» (дефект-репорт к DATASET-VIEW-EDITOR-1, 2026-10-16:
    аналитик скрывает колонку кнопкой ×, но сохранить удаление не может --
    справа от «Вернуть все колонки» нет кнопки «Сохранить», и ни один
    контракт не мутирует).

    Удалять МОЖНО ТОЛЬКО добавленные колонки, присутствующие в датафрейме
    (derived_columns_in_frame = реестр ∩ кадр): исходные (канонические)
    колонки НЕ удаляемы -- 422, датасет не мутирует (главная гарантия
    безопасности источника данных, пинится
    tests/api/test_dataset_derived_columns_delete.py). Смешанный запрос
    отклоняется ЦЕЛИКОМ: частичное применение маскировало бы отказ по
    остальным именам.

    Мутация -- ЕДИНАЯ ТОЧКА set_dataframe (ревизия данных повышается
    ТОЛЬКО при фактическом изменении контента, no-op не выдаётся за
    изменённые данные) + каскад реестра unregister_derived_columns
    (намеренное удаление снимает записи; append-only совместимость для
    удалений мимо реестра сохраняется) + обновление счётчиков
    session.dataset + touch + save.

    Строки НЕ отдаёт: источник строк -- GET /dataset/rows, читающий уже
    обновлённый session.dataframe.
    """
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataset is None or session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    # Дубли имени схлопываем с сохранением порядка (drop по дубликату
    # поднял бы KeyError, ответ не должен удваивать факт).
    targets = list(dict.fromkeys(str(name) for name in payload.columns))
    if not targets:
        raise HTTPException(status_code=422, detail="Не указаны колонки для удаления")

    deletable = set(derived_columns_in_frame(session))
    offending = [name for name in targets if name not in deletable]
    if offending:
        raise HTTPException(
            status_code=422,
            detail=(
                "Удалять можно только добавленные колонки, присутствующие в датасете "
                "(исходные колонки не удаляются): " + ", ".join(offending)
            ),
        )

    next_df = session.dataframe.drop(columns=targets)
    # AUDIT-C: единая точка замены DataFrame -- ревизия данных повышается
    # ТОЛЬКО при фактическом изменении контента.
    session.set_dataframe(next_df, reason="dataset:derived_columns_delete")
    # Каскад реестра: намеренное удаление через редактор снимает записи
    # (unregister_derived_columns); удаления мимо реестра по-прежнему
    # append-only-совместимы (запись остаётся, область = реестр ∩ кадр).
    unregister_derived_columns(session, targets)
    if session.dataset is not None:
        session.dataset.rows = len(next_df)
        session.dataset.columns = len(next_df.columns)
    session.touch()
    store.save(session)

    remaining_total = len(derived_columns_in_frame(session))
    return DatasetDerivedColumnsDeleteResponse(deleted=targets, remaining_total=remaining_total)


def _distribution_hint(skew: Optional[float], kurtosis: Optional[float]) -> str:
    """Грубая эвристика по форме распределения -- ориентир для аналитика
    на вкладке «Загрузка», НЕ замена KS-теста с фиттингом распределений
    в «Моделировании» (тот делает содержательный статистический вывод)."""
    if skew is None or kurtosis is None:
        return "Недостаточно данных для оценки формы распределения"
    if abs(skew) < 0.5 and abs(kurtosis) < 1:
        return "Близко к нормальному"
    if skew >= 0.5:
        return "Правосторонняя асимметрия (длинный правый хвост)"
    if skew <= -0.5:
        return "Левосторонняя асимметрия (длинный левый хвост)"
    if kurtosis >= 1:
        return "Островершинное (тяжёлые хвосты)"
    return "Плосковершинное"


@router.get("/dataset/stats", response_model=DatasetStatsResponse)
def get_dataset_stats(request: Request, response: Response):
    """
    Описательная статистика по числовым колонкам -- пункт 4 контракта
    вкладки «Загрузка» (Mean/Median/Std/Skewness/Kurtosis/Q1/Q3/IQR).
    Считается по ПОЛНОМУ столбцу из session.dataframe, не по превью
    (5+5 строк недостаточно для содержательной статистики).

    ИСПРАВЛЕНО: раньше колонки с <2 непустых значений молча пропадали
    из ответа без объяснения ("Статистика недоступна для этой колонки" --
    неинформативно на реальных разреженных данных, см. чат). Теперь
    колонка ВСЕГДА присутствует в ответе, с честным non_null_count;
    stats=None только когда значений действительно недостаточно.
    """
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    df = session.dataframe
    min_for_stats = 2
    columns_out: list[ColumnStatsOut] = []
    for col in df.select_dtypes(include="number").columns:
        series = df[col].dropna()
        non_null_count = len(series)
        if non_null_count < min_for_stats:
            columns_out.append(ColumnStatsOut(name=str(col), non_null_count=non_null_count, stats=None))
            continue
        q1, q3 = float(series.quantile(0.25)), float(series.quantile(0.75))
        raw_skew = float(series.skew())
        raw_kurt = float(series.kurt())  # pandas: excess kurtosis (0 = нормальное)
        skew = raw_skew if math.isfinite(raw_skew) else None
        kurt = raw_kurt if math.isfinite(raw_kurt) else None
        columns_out.append(
            ColumnStatsOut(
                name=str(col),
                non_null_count=non_null_count,
                stats=ColumnStatsValues(
                    mean=float(series.mean()),
                    median=float(series.median()),
                    std=float(series.std()),
                    skewness=skew,
                    kurtosis=kurt,
                    q1=q1,
                    q3=q3,
                    iqr=q3 - q1,
                    distribution_hint=_distribution_hint(skew, kurt),
                ),
            )
        )
    payload = DatasetStatsResponse(columns=columns_out, min_non_null_for_stats=min_for_stats)
    # PGV-03: freeze описательной статистики EDA (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("eda.descriptive.stats",),
        response=payload.model_dump(mode="json"),
        http_response=response,
    )
    return payload


@router.get("/dataset/eda-correlation", response_model=DatasetEdaCorrelationResponse)
def get_dataset_eda_correlation(
    column: str,
    request: Request,
    response: Response,
    max_lags: int = Query(40, ge=1, le=200),
):
    """ACF/PACF выбранного признака по полному текущему датасету."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(
            status_code=422,
            detail=f"Колонка '{column}' не числовая — ACF/PACF недоступны",
        )
    payload = DatasetEdaCorrelationResponse(
        **build_eda_correlation(session.dataframe, column=column, max_lags=max_lags)
    )
    # PGV-03: freeze print-input вида из фактического ответа (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("eda.correlation.acf_pacf",),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column, "lags": max_lags},
        http_response=response,
    )
    return payload


@router.get("/dataset/eda-ih", response_model=DatasetEdaIhResponse)
def get_dataset_eda_ih(
    column: str,
    request: Request,
    response: Response,
    sharpness: float = Query(0.25, gt=0, le=1),
    min_samples: int = Query(20, ge=2, le=500),
    top_k: int = Query(10, ge=1, le=20),
    max_lag: int = Query(3, ge=0, le=20),
    permutations: int = Query(49, ge=9, le=199),
):
    """Information-Entropy профиль факторов относительно выбранной цели."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{column}' отсутствует в датасете")
    payload = DatasetEdaIhResponse(**build_eda_ih(
        session.dataframe,
        column=column,
        sharpness=sharpness,
        min_samples=min_samples,
        top_k=top_k,
        max_lag=max_lag,
        permutations=permutations,
    ))
    # PGV-03: три вида остановки IH -- один ответ, раздельные срезы
    _promotion.notify_visual_result(
        request, session,
        view_ids=(
            "eda.ih.metrics_table",
            "eda.ih.conditional_map",
            "eda.ih.results",
        ),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column, "factor_column": column, "bins": None},
        http_response=response,
    )
    return payload


@router.get("/dataset/eda-seasonality", response_model=DatasetEdaSeasonalityResponse)
def get_dataset_eda_seasonality(
    column: str,
    request: Request,
    response: Response,
    min_cycles: int = Query(3, ge=2, le=10),
    max_candidates: int = Query(5, ge=1, le=10),
):
    """FFT, периодограмма и фазовая проверка выбранного ряда."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(
            status_code=422,
            detail=f"Колонка '{column}' не числовая — спектральный анализ недоступен",
        )
    payload = DatasetEdaSeasonalityResponse(
        units=_trusted_units_out(session, column),  # SVIS-07: value-ось фаз
        **build_eda_seasonality(
        session.dataframe,
        column=column,
        min_cycles=min_cycles,
        max_candidates=max_candidates,
    ))
    # PGV-03: freeze спектра/периодограммы (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("eda.seasonality.spectrum",),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column, "window": None},
        http_response=response,
    )
    return payload


@router.get("/dataset/eda-stationarity", response_model=DatasetEdaStationarityResponse)
def get_dataset_eda_stationarity(
    column: str,
    request: Request,
    response: Response,
    alpha: float = Query(0.05, ge=0.01, le=0.10),
    rolling_window: int = Query(12, ge=3, le=200),
):
    """ADF/KPSS/PP/ZA и скользящие диагностики выбранного ряда."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(
            status_code=422,
            detail=f"Колонка '{column}' не числовая — проверка стационарности недоступна",
        )
    payload = DatasetEdaStationarityResponse(
        units=_trusted_units_out(session, column),  # SVIS-07: value-оси ряда/σ
        **build_eda_stationarity(
        session.dataframe,
        column=column,
        alpha=alpha,
        rolling_window=rolling_window,
    ))
    # PGV-03: freeze результатов тестов стационарности (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("eda.stationarity.tests",),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column, "test": None},
        http_response=response,
    )
    return payload


@router.get("/dataset/eda-distribution", response_model=DatasetEdaDistributionResponse)
def get_dataset_eda_distribution(
    column: str,
    request: Request,
    response: Response,
    alpha: float = Query(0.05, ge=0.01, le=0.10),
    bins: int = Query(20, ge=5, le=100),
):
    """Форма распределения и комплементарные проверки нормальности."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(
            status_code=422,
            detail=f"Колонка '{column}' не числовая — анализ распределения недоступен",
        )
    payload = DatasetEdaDistributionResponse(
        units=_trusted_units_out(session, column),  # SVIS-07: value-оси гистограммы/Q–Q
        **build_eda_distribution(
        session.dataframe,
        column=column,
        alpha=alpha,
        bins=bins,
    ))
    # PGV-03: freeze результатов проверок распределения (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("eda.distribution.tests",),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column, "bins": bins},
        http_response=response,
    )
    return payload


@router.get("/dataset/eda-structural-breaks", response_model=DatasetEdaStructuralBreaksResponse)
@compute_route
def get_dataset_eda_structural_breaks(
    column: str,
    request: Request,
    response: Response,
    alpha: float = Query(0.05, ge=0.01, le=0.10),
    min_segment: int = Query(20, ge=5, le=200),
    penalty_multiplier: float = Query(2.0, gt=0, le=10),
    detail_level: str = Query(
        "compact", pattern="^(compact|expanded)$",
        description="Потолок точек отображения (Task 97.3, spec §6.2); методология не меняется",
    ),
):
    """CUSUM, PELT и локальная Chow-диагностика выбранного ряда."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(
            status_code=422,
            detail=f"Колонка '{column}' не числовая — анализ структурных сдвигов недоступен",
        )
    payload = DatasetEdaStructuralBreaksResponse(
        units=_trusted_units_out(session, column),  # SVIS-07: value-ось «Режимы»
        **build_eda_structural_breaks(
        session.dataframe,
        column=column,
        alpha=alpha,
        min_segment=min_segment,
        penalty_multiplier=penalty_multiplier,
        detail_level=detail_level,
    ))
    # PGV-03: freeze рядов/точек сдвигов (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("eda.structural.breakpoints",),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column, "method": None},
        http_response=response,
    )
    return payload


@router.get("/dataset/eda-feature-selection", response_model=DatasetEdaFeatureSelectionResponse)
def get_dataset_eda_feature_selection(
    column: str, request: Request, response: Response,
    alpha: float = Query(0.05, ge=0.01, le=0.10),
    max_lag: int = Query(3, ge=1, le=12),
    correlation_threshold: float = Query(0.3, gt=0, le=1),
    vif_threshold: float = Query(5.0, ge=1, le=100),
    difference_order: int = Query(0, ge=0, le=1),
):
    """Связь с целью, VIF и Granger/FDR без мутации датасета."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая — отбор признаков недоступен")
    payload = DatasetEdaFeatureSelectionResponse(**build_eda_feature_selection(
        session.dataframe, column, alpha, max_lag, correlation_threshold, vif_threshold, difference_order,
    ))
    # PGV-03: два вида отбора признаков -- один ответ, раздельные срезы
    _promotion.notify_visual_result(
        request, session,
        view_ids=("eda.feature_select.scores", "eda.feature_select.matrix"),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column, "method": None},
        http_response=response,
    )
    return payload


@router.get("/dataset/eda-validation-strategy", response_model=DatasetEdaValidationStrategyResponse)
def get_dataset_eda_validation_strategy(
    column: str, request: Request, response: Response,
    strategy: str = Query("expanding", pattern="^(expanding|sliding|single)$"),
    horizon: int = Query(12, ge=1, le=200),
    n_splits: int = Query(5, ge=2, le=10),
    gap: int = Query(0, ge=0, le=200),
    train_window: int = Query(60, ge=20, le=5000),
):
    """План folds без shuffle; последний расчёт сохраняется как EDA hand-off."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая — временная валидация недоступна")
    plan = build_eda_validation_strategy(
        session.dataframe,
        column=column,
        strategy=strategy,
        horizon=horizon,
        n_splits=n_splits,
        gap=gap,
        train_window=train_window,
    )
    # Это последний явно рассчитанный аналитиком EDA-план. Сохраняем его
    # как session hand-off, чтобы Modeling не подменил sliding/single и gap
    # своими дефолтами после навигации или reload.
    session.eda_validation_strategy = dict(plan)
    session.touch()
    store.save(session)
    payload = DatasetEdaValidationStrategyResponse(**plan)
    # PGV-03: freeze плана folds (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("eda.validation_strategy.windows",),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column, "strategy": strategy, "horizon": horizon, "gap": gap},
        http_response=response,
    )
    return payload


@router.get("/dataset/eda-model-matrix", response_model=DatasetEdaModelMatrixResponse)
def get_dataset_eda_model_matrix(
    column: str, request: Request, response: Response,
    task: str = Query("forecast", pattern="^(forecast|multivariate|volatility)$"),
    horizon: int = Query(12, ge=1, le=200),
    validation_strategy: str = Query("expanding", pattern="^(expanding|sliding|single)$"),
    n_splits: int = Query(5, ge=2, le=10),
    gap: int = Query(0, ge=0, le=200),
    train_window: int = Query(60, ge=20, le=5000),
):
    """Многокритериальная применимость каталога без обучения моделей."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая — матрица моделей недоступна")
    payload = DatasetEdaModelMatrixResponse(**build_eda_model_matrix(
        session.dataframe,
        column=column,
        task=task,
        horizon=horizon,
        validation_strategy=validation_strategy,
        n_splits=n_splits,
        gap=gap,
        train_window=train_window,
    ))
    # PGV-03: freeze матрицы применимости (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("eda.model_matrix.applicability",),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column, "family_filter": None},
        http_response=response,
    )
    return payload


@router.get("/dataset/panel-balance", response_model=PanelBalanceResponse)
def get_panel_balance(date_col: str, entity_col: str, request: Request, response: Response):
    """
    Balanced/Unbalanced для панельных данных -- пункт 8 контракта
    (структурный класс, визуальная схема на остановке «Структура»).
    Требует ПОЛНЫЙ датасет -- сравнивает множество дат у каждой группы,
    превью (5+5 строк) для этого недостаточно, поэтому отдельный
    эндпоинт поверх session.dataframe, а не клиентская эвристика.

    Read-only -- не мутирует AnalysisSession, save() не требуется.
    """
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    df = session.dataframe
    if date_col not in df.columns or entity_col not in df.columns:
        raise HTTPException(status_code=422, detail="Указанная колонка отсутствует в датасете")

    date_sets = df.groupby(entity_col)[date_col].apply(lambda s: frozenset(s.dropna()))
    n_entities = len(date_sets)
    n_distinct_date_sets = date_sets.nunique() if n_entities > 0 else 0

    return PanelBalanceResponse(
        balanced=n_distinct_date_sets <= 1,
        n_entities=n_entities,
        n_distinct_date_sets=int(n_distinct_date_sets),
    )


# ── UPLOAD-RECOMP-2 (2026-10-20), §3.3: панельные микросервисы ──────────
# Платформа корректно классифицирует панель, но не давала ни одного
# in-place действия: EDA просит «выберите одну сущность», паспорт ряда
# отказывает на повторяющихся датах. Два preview/apply-преобразования по
# сертифицированному паттерну (regularity_correction/sufficiency_plan:
# payload.apply, честный summary) сводят панель к однорядному контуру.
#
# Методологические запреты (спека §3.3, без исключений): молчаливая
# агрегация не выполняется нигде вне явного apply («агрегация меняет
# статистический объект»); автоматических вызовов из других модулей
# нет; трасса не расширяется (канон node_status не тронут -- границы
# задачи), факты модуля -- новая вселенная transformEpoch на фронте.

# Паспортный минимум однорядного контура (app/core/passport.py
# _MIN_PASSPORT_POINTS): после фильтра сущности панель обязана
# собираться в честный ряд; меньше -- отказ ДО apply (и preview, и
# apply), чтобы аналитик не «сжёг» обратимое преобразование.
ENTITY_FILTER_MIN_ROWS = 30
# Капа списка доступных значений сущности для селектора UI (честный
# флаг truncated при переполнении; сущности за капой не теряются для
# apply -- ограничен только список в ответе).
ENTITY_FILTER_VALUES_CAP = 1000


@router.post("/dataset/entity-filter", response_model=EntityFilterResponse)
def filter_dataset_by_entity(
    payload: EntityFilterRequest,
    request: Request,
    response: Response,
):
    """Микросервис «Фильтр сущности»: оставить строки одной сущности --
    панель превращается в обычный временной ряд (открываются декомпозиция,
    ACF/PACF, классические модели и прогноз).

    value=None + apply=False -- опрос доступных значений (селектор UI);
    value + apply=False -- preview (сессия не мутирует НИ БАЙТОМ);
    apply=True -- сохранение в сессии (паспорта инвалидируются
    существующим set_dataframe)."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    df = session.dataframe
    if payload.entity_col not in df.columns:
        raise HTTPException(status_code=422, detail=f"Группирующая колонка '{payload.entity_col}' отсутствует в датасете")

    # Значения сущности -- строковое представление ячеек (тот же
    # принцип паритета представлений, что и /dataset/rows).
    value_strings = df[payload.entity_col].map(lambda v: "" if pd.isna(v) else str(v))
    available = sorted(set(value_strings[value_strings != ""].tolist()))
    truncated = len(available) > ENTITY_FILTER_VALUES_CAP
    available_out = available[:ENTITY_FILTER_VALUES_CAP]

    n_rows_before = int(len(df))
    date_col = payload.date_col or session.date_column

    if payload.value is None:
        return EntityFilterResponse(
            applied=False,
            entity_col=payload.entity_col,
            value=None,
            available_values=available_out,
            available_values_truncated=truncated,
            n_rows_before=n_rows_before,
            n_rows_after=None,
        )

    if payload.value not in available_out and payload.value not in available:
        raise HTTPException(status_code=422, detail=f"Значение '{payload.value}' отсутствует в колонке '{payload.entity_col}'")

    filtered = df[value_strings == payload.value]
    n_rows_after = int(len(filtered))

    if n_rows_after < ENTITY_FILTER_MIN_ROWS:
        raise HTTPException(
            status_code=422,
            detail=(
                f"После фильтра остаётся {n_rows_after} строк -- меньше паспортного минимума "
                f"({ENTITY_FILTER_MIN_ROWS}) для однорядного контура; "
                "выберите сущность с большей историей или используйте агрегацию по времени"
            ),
        )

    summary: dict = {
        "n_dates": None,
        "date_min": None,
        "date_max": None,
        "frequency": None,
    }
    if date_col and date_col in filtered.columns:
        parsed = smart_to_datetime(filtered[date_col])
        valid = parsed.dropna()
        if len(valid) > 0:
            summary["n_dates"] = int(valid.nunique())

            def _fmt_bound(ts: pd.Timestamp) -> str:
                # Полночь -- дата-only (канон превью), иначе честный ISO с
                # временем (почасовые/минутные сетки).
                if ts.hour == 0 and ts.minute == 0 and ts.second == 0:
                    return ts.strftime("%Y-%m-%d")
                return ts.isoformat(sep=" ")

            summary["date_min"] = _fmt_bound(valid.min())
            summary["date_max"] = _fmt_bound(valid.max())
            freq = detect_column_frequency(filtered[date_col])
            summary["frequency"] = freq.get("selected")

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента.
        before_columns = list(df.columns)
        session.set_dataframe(filtered.copy(), reason="upload:entity_filter")
        # PROGR-24-ORIGIN-A: фильтр строк не добавляет колонок --
        # разность списков пуста (no-op регистрации).
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="upload",
            source=f"entity_filter:{payload.entity_col}",
        )
        if session.dataset is not None:
            session.dataset.rows = n_rows_after
            session.dataset.columns = len(filtered.columns)
        session.touch()
        store.save(session)

    return EntityFilterResponse(
        applied=payload.apply,
        entity_col=payload.entity_col,
        value=payload.value,
        n_rows_before=n_rows_before,
        n_rows_after=n_rows_after,
        **summary,
    )


@router.post("/dataset/panel-aggregate", response_model=PanelAggregateResponse)
def aggregate_dataset_by_date(
    payload: PanelAggregateRequest,
    request: Request,
    response: Response,
):
    """Микросервис «Агрегация по времени»: для каждой даты свести
    значения всех сущностей агрегатом (mean/sum/median/min/max по
    числовым колонкам, first по нечисловым) -- панель превращается в
    один агрегированный ряд. Используйте mean для уровней (цены,
    индексы), sum -- только для аддитивных величин (объёмы).

    Группировка ТОЛЬКО по date_col; entity-колонка удаляется из
    результата с честной пометкой. Честная политика пропусков: даты без
    ни одного валидного значения отбрасываются со счётчиком
    n_dates_skipped. Preview (apply=False) не мутирует сессию."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    df = session.dataframe
    if payload.date_col not in df.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{payload.date_col}' отсутствует в датасете")

    parsed = smart_to_datetime(df[payload.date_col])
    n_rows_dropped_invalid_date = int(len(df) - int(parsed.notna().sum()))
    if int(parsed.notna().sum()) == 0:
        raise HTTPException(status_code=422, detail=f"Колонка '{payload.date_col}' не содержит ни одной валидной даты")

    numeric_columns = [str(c) for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and str(c) != payload.date_col]
    if not numeric_columns:
        raise HTTPException(status_code=422, detail="В датасете нет числовых колонок для агрегации по времени")

    entity_col = payload.entity_col or session.date_column
    drop_columns = [
        str(c)
        for c in df.columns
        if str(c) == entity_col and str(c) != payload.date_col
    ]
    work = df.drop(columns=drop_columns)
    numeric_in_work = [c for c in numeric_columns if c not in drop_columns]
    first_columns = [str(c) for c in work.columns if str(c) != payload.date_col and c not in numeric_in_work]

    # groupby по ПАРСЕННОЙ дате: строки с невалидной датой отбрасываются
    # честным счётчиком, агрегат по валидной сетке.
    work = work.assign(_agg_date=parsed)
    work = work[work["_agg_date"].notna()]
    grouped = work.groupby("_agg_date", sort=True)
    agg_map = {c: payload.func for c in numeric_in_work}
    agg_map.update({c: "first" for c in first_columns})
    aggregated = grouped.agg(agg_map)
    aggregated = aggregated.reset_index().rename(columns={"_agg_date": payload.date_col})

    # Честная политика пропусков: дата, где ВСЕ числовые значения --
    # NaN (нет ни одного валидного наблюдения), отбрасывается.
    if numeric_in_work:
        keep_mask = aggregated[numeric_in_work].notna().any(axis=1)
        n_dates_skipped = int((~keep_mask).sum())
        aggregated = aggregated[keep_mask]
    else:
        n_dates_skipped = 0
    n_dates = int(len(aggregated))

    summary = {
        "n_rows_before": int(len(df)),
        "n_rows_after": n_dates,
        "n_dates": n_dates,
        "n_dates_skipped": n_dates_skipped,
        "n_rows_dropped_invalid_date": n_rows_dropped_invalid_date,
        "dropped_columns": drop_columns,
        "numeric_columns": numeric_in_work,
        "first_kept_columns": first_columns,
    }

    if payload.apply:
        before_columns = list(df.columns)
        session.set_dataframe(aggregated.copy(), reason=f"upload:panel_aggregate:{payload.func}")
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="upload",
            source=f"panel_aggregate:{payload.func}",
        )
        if session.dataset is not None:
            session.dataset.rows = n_dates
            session.dataset.columns = len(aggregated.columns)
        session.touch()
        store.save(session)
        return PanelAggregateResponse(applied=True, date_col=payload.date_col, func=payload.func, **summary)

    return PanelAggregateResponse(applied=False, date_col=payload.date_col, func=payload.func, **summary)


def _trusted_units_out(session: Any, column: str) -> "UnitDeclaration":
    """SVIS-05: единицы колонки из доверенного слоя SVIS-02 (XOR
    {value}|{reason}); единицы НЕ выводятся из значений колонки.
    Экран подписывает оси только этим фактом, честное unknown --
    без декларации аналитика."""
    return UnitDeclaration(**trusted_column_units(session, column))


@router.get("/dataset/distribution", response_model=DistributionChartResponse)
def get_dataset_distribution(
    column: str,
    request: Request,
    response: Response,
    start: int | None = None,
    end: int | None = None,
):
    """
    Данные для трёх графиков остановки «Распределение» вкладки «Загрузка»
    (точечный/гистограмма/KDE) -- пункт 3 контракта, ранее placeholder
    (см. TsAnalysisUpload.tsx). Реальный расчёт (numpy/scipy) над ПОЛНЫМ
    столбцом сессии -- тот же принцип, что и в get_dataset_stats.

    start/end (опционально) -- позиции в очищенном от NaN столбце (0-based,
    полуоткрытый интервал [start, end)). Нужны для zoom: когда пользователь
    приближает часть точечного графика на фронтенде, запрашивается более
    узкий диапазон с полным разрешением (без LTTB-сэмплинга, либо с более
    мягким порогом), а не тот же общий сэмплированный набор точек.

    Гистограмма и KDE ВСЕГДА считаются по полному столбцу (или по диапазону
    start/end, если он задан) -- сэмплинг применяется только к scatter,
    иначе форма распределения на гистограмме/KDE была бы искажена самим
    фактом прореживания точек для scatter.
    """
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    df = session.dataframe
    if column not in df.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(df[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая -- график распределения недоступен")

    series = df[column].dropna()
    non_null_count = len(series)

    if start is not None or end is not None:
        range_start = max(0, start or 0)
        range_end = min(non_null_count, end if end is not None else non_null_count)
        if range_start >= range_end:
            raise HTTPException(status_code=422, detail="Некорректный диапазон start/end")
        zoomed = series.iloc[range_start:range_end]
        # Диапазон уже узкий (пользователь приблизил область на фронтенде) --
        # полное разрешение имеет смысл вплоть до MAX_ZOOM_POINTS, не
        # TARGET_SAMPLED_POINTS общего обзора.
        scatter = build_scatter_series(
            zoomed, max_points=MAX_ZOOM_POINTS, full_threshold=MAX_ZOOM_POINTS
        )
        # x в scatter должен остаться в координатах ПОЛНОГО ряда, а не
        # локального среза -- иначе точки "поплывут" при сравнении с
        # предыдущим (не увеличенным) графиком.
        for p in scatter["points"]:
            p["x"] += range_start
        stats_series = zoomed
    else:
        scatter = build_scatter_series(series)
        stats_series = series

    if non_null_count == 0:
        empty_distribution = DistributionChartResponse(
            column=column,
            non_null_count=0,
            scatter=[],
            scatter_sampled=False,
            scatter_sampling_method=None,
            scatter_original_count=0,
            histogram=[],
            kde=None,
            # SVIS-05: честные единицы и различённая причина отсутствия KDE
            units=_trusted_units_out(session, column),
            kde_not_applicable_reason="KDE не определена: нет непустых значений",
        )
        # PGV-03: «meaningful empty result может экспортироваться с
        # подписью» (§10.1) -- пустой срез честно морозится.
        _promotion.notify_visual_result(
            request, session,
            view_ids=(
                "upload.distribution.scatter",
                "upload.distribution.histogram",
                "upload.distribution.kde",
                "eda.descriptive.distribution.scatter",
                "eda.descriptive.distribution.histogram",
                "eda.descriptive.distribution.kde",
            ),
            response=empty_distribution.model_dump(mode="json"),
            # PGV-DISTRIBUTION-3: version the producer identity so an old
            # single-view artifact cannot alias this complete frozen response.
            params={"selected_column": column, "start": start, "end": end,
                    "source_presentation_version": "distribution-triptych/1"},
            http_response=response,
        )
        return empty_distribution

    kde_meta = build_kde_meta(stats_series)
    payload = DistributionChartResponse(
        column=column,
        non_null_count=non_null_count,
        min=float(stats_series.min()),
        max=float(stats_series.max()),
        scatter=[ScatterPoint(**p) for p in scatter["points"]],
        scatter_sampled=scatter["sampled"],
        scatter_sampling_method=scatter["sampling_method"],
        scatter_original_count=scatter["original_count"],
        histogram=[HistogramBin(**b) for b in build_histogram(stats_series)],
        kde=[KdePoint(**p) for p in kde_meta["points"]] if kde_meta["points"] is not None else None,
        # SVIS-05: доверенные единицы + факты расчёта KDE (метод/полоса)
        units=_trusted_units_out(session, column),
        kde_method=kde_meta["method"],
        kde_bandwidth=kde_meta["bandwidth"],
        kde_bandwidth_rule=kde_meta["bandwidth_rule"],
        kde_not_applicable_reason=kde_meta["not_applicable_reason"],
    )
    # PGV-03: шесть видов распределения -- один ответ, раздельные срезы
    # (3 upload + 3 eda.descriptive; AC01: не другой subplot)
    _promotion.notify_visual_result(
        request, session,
        view_ids=(
            "upload.distribution.scatter",
            "upload.distribution.histogram",
            "upload.distribution.kde",
            "eda.descriptive.distribution.scatter",
            "eda.descriptive.distribution.histogram",
            "eda.descriptive.distribution.kde",
        ),
        response=payload.model_dump(mode="json"),
        # PGV-DISTRIBUTION-3: version the producer identity so an old
            # single-view artifact cannot alias this complete frozen response.
            params={"selected_column": column, "start": start, "end": end,
                    "source_presentation_version": "distribution-triptych/1"},
        http_response=response,
    )
    return payload


@router.get("/dataset/structure-detection", response_model=StructureDetectionResponse)
def get_structure_detection(request: Request, response: Response):
    """
    Реальная (контентная) детекция date-колонки и группирующей колонки --
    остановка «Структура» вкладки «Загрузка».

    До этого изменения (найдено пользователем 2026-08-14 на реальном
    FAO-датасете): фронт (buildDetectionFromColumns в TsAnalysisUpload.tsx)
    использовал ПОЗИЦИОННУЮ заглушку -- если ни одна колонка не была
    датой по pandas dtype (что для "голых" числовых лет вроде Year
    никогда не так), кандидатами в дату становились первые 3 колонки
    файла с искусственно убывающим score (0.9/0.7/0.5), независимо от
    содержимого -- отсюда абсурдные кандидаты вроде Country/Price.

    Использует app/data/detectors.py::score_all_columns_as_date /
    score_all_columns_as_entity_group -- уже существовавшую,
    протестированную логику (regex-паттерны дат, ключевые слова
    рус/англ, диапазон годов 1800-2100), которая была подключена к
    legacy Streamlit app.py, но не к этому API (см. комментарий в
    apps/api/upload_common.py, признающий этот пробел явно).
    """
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    df = session.dataframe
    date_scores = score_all_columns_as_date(df)
    best_date = date_scores[0] if date_scores and date_scores[0]["score"] > 0 else None

    entity_scores = score_all_columns_as_entity_group(df, date_col=best_date["name"] if best_date else None)
    best_entity = next((c for c in entity_scores if c["score"] > 0), None)

    # Реальная частота (2026-08-14, найден пользователем: заглушка
    # "D — ежедневная" на фронте показывалась для годового FAO-датасета).
    frequency = None
    if best_date is not None:
        freq_result = detect_column_frequency(df[best_date["name"]])
        frequency = FrequencyDetectionOut(**freq_result)

    payload = StructureDetectionResponse(
        date_col=ColumnDetectionOut(
            selected=best_date["name"] if best_date else "(не использовать)",
            confidence=round((best_date["score"] if best_date else 0) * 100),
            candidates=[DetectionCandidateOut(**c) for c in date_scores],
        ),
        entity_col=ColumnDetectionOut(
            selected=best_entity["name"] if best_entity else "(нет)",
            confidence=round((best_entity["score"] if best_entity else 0) * 100),
            candidates=[DetectionCandidateOut(**c) for c in entity_scores],
        ),
        frequency=frequency,
    )
    # PGV-03: freeze схемы структуры (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("upload.structure.schema",),
        response=payload.model_dump(mode="json"),
        http_response=response,
    )
    return payload


@router.get("/dataset/timeseries", response_model=TimeSeriesResponse)
def get_dataset_timeseries(column: str, date_column: str, request: Request, response: Response):
    """
    Линейный график исследуемого признака с РЕАЛЬНЫМИ датами на оси X --
    остановка «График» вкладки «Загрузка» (между «Превью датасета» и
    «Распределение», согласовано с тимлидом 2026-08-14).

    date_column -- ОБЯЗАТЕЛЬНЫЙ параметр (в отличие от /dataset/distribution,
    где x=позиция): фронт передаёт detection.dateCol.selected, уже
    вычисленный на остановке «Структура» (та же эвристика переиспользуется,
    не задваивается). Если фронт не уверен в date-колонке -- пусть покажет
    честное состояние "нет обнаруженной даты", не шлёт запрос вслепую.
    """
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    df = session.dataframe
    if column not in df.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{column}' отсутствует в датасете")
    if date_column not in df.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{date_column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(df[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая -- график недоступен")

    result = build_timeseries_points(df[date_column], df[column])
    from apps.api.scientific_dataset_meta import get_column_meta
    description = get_column_meta(session, column) or {}
    payload = TimeSeriesResponse(
        column=column,
        display_name=description.get('display_name'),
        date_column=date_column,
        points=[TimeSeriesPoint(**p) for p in result["points"]],
        sampled=result["sampled"],
        sampling_method=result["sampling_method"],
        original_count=result["original_count"],
        was_resorted=result["was_resorted"],
        observed_start=result["observed_start"],
        observed_end=result["observed_end"],
        selected_count=result["selected_count"],
        # SVIS-03: честная временная геометрия (аддитивно, роут прежний)
        input_count=result["input_count"],
        valid_count=result["valid_count"],
        excluded_bad_date=result["excluded_bad_date"],
        excluded_missing_value=result["excluded_missing_value"],
        excluded_non_finite_value=result["excluded_non_finite_value"],
        time_kind=result["time_kind"],
        duplicate_date_count=result["duplicate_date_count"],
        duplicate_row_count=result["duplicate_row_count"],
        render_mode=result["render_mode"],
        gaps=[TimeSeriesGap(**g) for g in result["gaps"]],
        gap_rule=result["gap_rule"],
        median_interval_days=result["median_interval_days"],
        displayed_count=result["displayed_count"],
        lttb_kept_count=result["lttb_kept_count"],
        forced_extra_count=result["forced_extra_count"],
        # SVIS-05: доверенные единицы признака (XOR, trusted-слой SVIS-02)
        units=_trusted_units_out(session, column),
    )
    # PGV-03: freeze линейного графика ряда (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("upload.chart.series",),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column},
        http_response=response,
        presentation_generated_at=_promotion._now_iso(),
    )
    return payload


@router.get("/dataset/decomposition", response_model=DecompositionResponse)
def get_dataset_decomposition(column: str, date_column: str, request: Request, response: Response):
    """
    Бейджи декомпозиции Тренд/Сезонность/Цикличность/Остаток -- "уровень
    шума в данных" на старте анализа, под графиком остановки «График»
    (согласовано с тимлидом 2026-08-14). Считается ПО КНОПКЕ на фронте
    (не авто при заходе на остановку) -- STL не мгновенная на statsmodels.

    Реального ValueError изнутри statsmodels здесь быть не должно --
    apps/api/decomposition_data.py::build_decomposition сам гейтит частоту/
    число точек/панельные дубли ДО вызова STL и возвращает applicable=False
    с honest reason вместо пробрасывания исключения наружу. Если что-то
    всё же случится -- это баг build_decomposition, а не ожидаемый путь.
    """
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    df = session.dataframe
    if column not in df.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{column}' отсутствует в датасете")
    if date_column not in df.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{date_column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(df[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая -- декомпозиция недоступна")

    result = build_decomposition(df[date_column], df[column], column)
    payload = DecompositionResponse(**result, units=_trusted_units_out(session, column))
    # PGV-03: freeze бейджей декомпозиции (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("upload.chart.decomposition_shares",),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column},
        http_response=response,
    )
    return payload


@router.get("/dataset/decomposition-series", response_model=DecompositionSeriesResponse)
def get_dataset_decomposition_series(column: str, date_column: str, request: Request, response: Response):
    """
    Реальные ряды компонент декомпозиции (Тренд/Сезонность/Цикличность/
    Остаток) для графика под бейджами -- согласовано с тимлидом
    2026-08-19: "визуализировать данный декомпозированный ряд на
    дополнительном графике... каждый своим цветом, легенда: цвет —
    составляющая". Исходный линейный график (/dataset/timeseries)
    остаётся без изменений, это ДОПОЛНИТЕЛЬНЫЙ график.

    Переиспользует app/preprocessing/decomposition.py::apply_decomposition
    (существующая функция -- ДО этой задачи вызывалась только косвенно
    через compute_decomposition_stats, сами ряды trend/seasonal/resid
    нигде наружу не отдавались). Тот же гейт применимости, что и в
    /dataset/decomposition (общий _prepare_decomposable_series) --
    бейджи и график согласованно говорят "неприменимо" на одних данных.

    Считается ПО ТОЙ ЖЕ КНОПКЕ «Считать декомпозицию» на фронте, что и
    бейджи (один клик -- оба результата), не отдельный запрос по требованию.
    """
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    df = session.dataframe
    if column not in df.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{column}' отсутствует в датасете")
    if date_column not in df.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{date_column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(df[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая -- декомпозиция недоступна")

    result = build_decomposition_series(df[date_column], df[column], column)
    payload = DecompositionSeriesResponse(**result, units=_trusted_units_out(session, column))
    # PGV-03: freeze рядов компонент декомпозиции (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("upload.chart.decomposition_series",),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column},
        http_response=response,
    )
    return payload


def _session_validation_rules(session: AnalysisSession) -> tuple[dict, dict]:
    """Разрешает session > template > system для всех 10 проверок."""
    return resolve_validation_rules(
        session.dataframe,
        template_id=session.validation_template_id,
        session_overrides=session.validation_rule_overrides,
        type_schema=session.type_schema,
    )


def _validation_type_profile(
    df: pd.DataFrame,
    type_schema: dict[str, str],
    validation_result: dict,
) -> list[ValidationTypeProfileOut]:
    violations_by_column = {
        str(column): int(count)
        for column, count in validation_result.get("schema_errors_by_column", {}).items()
    }

    profile: list[ValidationTypeProfileOut] = []
    for item in _compute_column_info(df):
        expected_type = type_schema.get(item.name)
        violations = violations_by_column.get(item.name, 0) if expected_type is not None else None
        profile.append(ValidationTypeProfileOut(
            **item.model_dump(),
            expected_type=expected_type,
            validation_status=(
                "profile" if expected_type is None
                else "mismatch" if violations else "matched"
            ),
            violations=violations,
        ))
    return profile


@router.get("/dataset/validate", response_model=DatasetValidateResponse)
def get_dataset_validate(request: Request, response: Response, column: str | None = None):
    """
    Реальная валидация активного датасета сессии по 10 проверкам вкладки
    «Валидация» (см. TsAnalysisValidation.tsx::CHECKS) -- ранее ВСЕ 10
    были статическим моком (захардкоженный массив, ни одного fetch).

    Resolver объединяет правила в фиксированном порядке: session overrides
    > выбранный YAML-шаблон > безопасные системные правила. Системная схема
    типов использует dtype, приводимость значений и семантику имени; она
    позволяет первому общему запуску вернуть явный pass/fail без ручной
    настройки. Профиль переиспользует ту же _compute_column_info, что и
    ответ загрузки.

    Если resolver не может воспроизводимо определить правило, режим auto
    возвращает нейтральный ``skipped``. Режим enabled оставляет ``pending``
    и требует настройки, а disabled исключает остановку из оценки.

    column сохранён для обратной совместимости как опциональный per-column
    скоуп выбранного target_column (см. GET/POST /target-column). Общая
    кнопка UI не передаёт column и проверяет весь датасет; достаточность
    при этом использует активный target_column сессии. Часть
    проверок при прямом вызове API
    учитывают column (ranges/formats/inclusion/referential/text_quality/
    sufficiency), часть принципиально dataset-wide (data_types/
    consistency/uniqueness/regularity) -- см. ValidationCheckResult.scope
    в ответе и докстринг _run_all_checks. Несуществующая колонка -- 404,
    не молчаливый игнор параметра.

    Этап пайплайна (R6, вариант C, 2026-09-15): успешное завершение
    запуска выставляет stages.validation = "done" -- артефакт слоя задач
    «validated» произведён (task-stops.ts: ARTIFACT_STAGE.validated ->
    этап "validation"). Семантика «работа выполнена» (зеркало
    моделирования: model_card создан -> modeling done), НЕ «данные
    чисты» (это отдельное поле is_valid). Свежесть гарантирует
    set_dataset: новый датасет сбрасывает этапы в pending.
    """
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    df = session.dataframe
    if column is not None and column not in df.columns:
        raise HTTPException(status_code=404, detail=f"Колонка '{column}' отсутствует в датасете")
    # PROGR-24-ORIGIN-A (spec_status_original_series.md): проверки качества
    # применяются к каноническому исходному ряду. Явный запрос per-column
    # проверки на производной колонке -- методологическая подмена понятий
    # (выброс/пропуск на разностном ряде -- другой статистический вопрос),
    # честная 422 вместо молчаливой проверки не той величины.
    if column is not None and str(column) in session.derived_columns:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Колонка '{column}' -- производная (остановка "
                f"'{session.derived_columns[str(column)].get('stage', '?')}'); "
                "проверки качества применяются к исходному ряду "
                "(spec_status_original_series.md)"
            ),
        )

    rules, rule_sources = _session_validation_rules(session)
    # Каноническая область: остановка ниже по течению не может менять статус
    # остановки выше. Правила, ссылающиеся на отсутствующие в области
    # колонки, движком валидации пропускаются без ошибки (engine.py).
    scope_df = scope_frame(df, canonical_columns(session))
    result = validate_dataframe(scope_df, rules, target_column=column)

    # Общий запуск остаётся dataset-wide для остальных критериев, но
    # достаточность по смыслу относится к активному прогнозируемому ряду.
    # Явный query column имеет приоритет, иначе используется выбор сессии.
    # PROGR-24-ORIGIN-A (исключение, документировано): sufficiency считается
    # по ПОЛНОМУ датафрейму -- это проверка готовности к моделированию о
    # ВЫБРАННОМ target (target может легитимно быть производной колонкой),
    # а не гейт качества канонического ряда; спека §«Что нужно решить» п.2:
    # в моделировании производные колонки -- законные кандидаты.
    sufficiency_target = column or session.target_column
    current_sufficiency = profile_sufficiency(
        df, rules, target_column=sufficiency_target,
    )
    if current_sufficiency["applicable"]:
        sufficiency_items = [
            {"label": item["group"], "count": item["failed_checks"]}
            for item in current_sufficiency["groups"] if item["failed_checks"] > 0
        ]
        failed_count = int(current_sufficiency["total_failed_checks"])
        result["checks"]["sufficiency"] = {
            "status": "warning" if failed_count else "done",
            "count": failed_count,
            "items": sufficiency_items,
            "scope": "column",
        }
    else:
        result["checks"]["sufficiency"] = {
            "status": "pending", "count": None, "items": [], "scope": "column",
        }

    # Достаточность может быть закрыта не изменением данных, а явно
    # подтверждённым безопасным планом (ограничение моделей/маркировка).
    # План признаётся актуальным только пока совпадают оси и состав
    # достаточных/ограниченных групп; устаревшее решение не маскирует риск.
    plan = session.sufficiency_plan
    if plan and plan.get("strategy") in {"restrict_models", "flag_groups"}:
        if _sufficiency_plan_is_current(plan, current_sufficiency, df):
            result["checks"]["sufficiency"] = {
                "status": "done", "count": 0, "items": [], "scope": "column",
            }

    modes = _effective_validation_check_modes(session)
    checks: dict[str, ValidationCheckResult] = {}
    for check_id, raw in result["checks"].items():
        mode = modes[check_id]
        status = raw["status"]
        count = raw["count"]
        items = raw["items"]
        status_reason = None
        error = raw.get("error")

        if mode == "disabled":
            status = "skipped"
            count = None
            items = []
            error = None
            status_reason = "disabled"
        elif status == "pending" and not error:
            if mode == "auto":
                status = "skipped"
                status_reason = "not_required"
            else:
                status_reason = "needs_rule"

        checks[check_id] = ValidationCheckResult(
            status=status,
            count=count,
            items=[ValidationCheckItem(**item) for item in items],
            scope=raw.get("scope", "dataset"),
            error=error,
            rule_source=(
                "not_applicable"
                if status in {"pending", "skipped"} and not error
                else rule_sources.get(check_id, "not_applicable")
            ),
            mode=mode,
            status_reason=status_reason,
        )

    policy_is_valid = all(
        check.status not in {"warning"}
        and check.error is None
        and not (check.status == "pending" and check.status_reason == "needs_rule")
        for check in checks.values()
    )

    payload = DatasetValidateResponse(
        is_valid=policy_is_valid,
        rules_source=(
            "session" if session.type_schema or session.validation_rule_overrides
            else "template" if session.validation_template_id != "system"
            else "system"
        ),
        validation_template_id=session.validation_template_id,
        column=column,
        total_rows=result["summary"]["total_rows"],
        total_columns=result["summary"]["total_columns"],
        type_validation_mode=(
            "schema" if rules.get("schema", {}).get("columns") else "profile"
        ),
        type_profile=_validation_type_profile(
            df,
            {
                name: spec.get("type")
                for name, spec in rules.get("schema", {}).get("columns", {}).items()
                if isinstance(spec, dict) and spec.get("type")
            },
            result,
        ),
        checks=checks,
    )

    # C03 (DOCLOG-E2E-RECHECK-1-FIX): полный результат проверки качества
    # (правила/пороги/знаменатели/режимы) продвигается в durable-слой в
    # момент вычисления (§9.3 акта «check») -- D03 «Протокол качества»
    # собирается из frozen-артефакта, а не только из клиентских
    # наблюдений. Best-effort: сбой -- receipt, ответ не меняется.
    _promotion.notify_validation_result(
        request, session, result_payload=payload.model_dump(mode="json")
    )

    # PGV-03: 10 видов остановки «Валидация» -- каждый check честно
    # морозится своим VisualResult (матрица/обзоры со знаменателями,
    # AC05); same best-effort контракт.
    # Structure may be shown without persisting session.date_column. Capture
    # the date already resolved by this validation, never infer it at export
    # or silently confirm Structure. It also participates in result_ref.
    print_date_column = session.date_column or current_sufficiency.get("date_column")
    if not isinstance(print_date_column, str) or print_date_column not in scope_df.columns:
        print_date_column = None
    _promotion.notify_visual_result(
        request, session,
        view_ids=(
            "validation.data_types.matrix",
            "validation.formats.chart",
            "validation.ranges.overview",
            "validation.consistency.overview",
            "validation.uniqueness.overview",
            "validation.inclusion.overview",
            "validation.referential.overview",
            "validation.text_quality.overview",
            "validation.regularity.overview",
            "validation.sufficiency.overview",
        ),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column, "date_column": print_date_column},
        http_response=response,
    )

    # R6/вариант C (2026-09-15): артефакт слоя задач «validated» произведён
    # -- stages.validation = "done". До этого момента ни один роутер не
    # выставлял этот этап (мина сертификации IA-1: задача с
    # requires:["validated"] была бы навсегда awaiting). Контракт
    # SessionStore: мутация -- обязательно save().
    session.set_stage("validation", "done")
    session.touch()
    get_session_store().save(session)

    return payload


@router.get("/dataset/validation-rules", response_model=DatasetValidationRulesResponse)
def get_dataset_validation_rules(request: Request, response: Response):
    """Возвращает выбранный шаблон и локальные overrides сессии."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    return DatasetValidationRulesResponse(
        template_id=session.validation_template_id,
        overrides=session.validation_rule_overrides,
    )


@router.get(
    "/dataset/validation-check-modes",
    response_model=DatasetValidationCheckModesResponse,
)
def get_dataset_validation_check_modes(request: Request, response: Response):
    """Возвращает эффективный режим каждой остановки текущей сессии."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    return DatasetValidationCheckModesResponse(
        modes=_effective_validation_check_modes(session)
    )


@router.put(
    "/dataset/validation-check-modes",
    response_model=DatasetValidationCheckModesResponse,
)
def save_dataset_validation_check_modes(
    payload: DatasetValidationCheckModesRequest,
    request: Request,
    response: Response,
):
    """Сохраняет partial-обновление режимов; auto удаляет явный override."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    unknown = sorted(set(payload.modes) - set(CHECK_IDS))
    if unknown:
        raise HTTPException(
            status_code=422,
            detail=f"Неизвестные проверки: {', '.join(unknown)}",
        )
    next_modes = dict(session.validation_check_modes)
    for check_id, mode in payload.modes.items():
        if mode == "auto":
            next_modes.pop(check_id, None)
        else:
            next_modes[check_id] = mode
    session.validation_check_modes = next_modes
    session.touch()
    store.save(session)
    return DatasetValidationCheckModesResponse(
        modes=_effective_validation_check_modes(session)
    )


@router.get("/dataset/format-profile", response_model=DatasetFormatProfileResponse)
def get_dataset_format_profile(request: Request, response: Response):
    """Профиль regex-проверок из активных правил текущей сессии."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, rule_sources = _session_validation_rules(session)
    try:
        columns = profile_formats(session.dataframe, rules)
    except (ValueError, TypeError, re.error) as ex:
        raise HTTPException(status_code=422, detail=f"Некорректное правило формата: {ex}") from ex
    return DatasetFormatProfileResponse(
        rule_source=rule_sources.get("formats", "not_applicable") if columns else "not_applicable",
        columns=[FormatProfileItemOut(**item) for item in columns],
    )


@router.post("/dataset/format-corrections", response_model=DatasetFormatCorrectionResponse)
def correct_dataset_formats(
    payload: DatasetFormatCorrectionRequest,
    request: Request,
    response: Response,
):
    """Preview/apply четырёх стратегий исправления из Streamlit.

    Preview не мутирует сессию. Apply сохраняет полностью подготовленную
    копию атомарно; regex всегда берётся из resolved rules, а не из клиента.
    """
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, _rule_sources = _session_validation_rules(session)
    before_columns = list(session.dataframe.columns)
    try:
        corrected_df, raw_results = preview_format_corrections(
            session.dataframe, rules, payload.columns, payload.strategy
        )
        next_profile = profile_formats(corrected_df, rules)
    except (ValueError, TypeError, re.error) as ex:
        raise HTTPException(status_code=422, detail=str(ex)) from ex

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(corrected_df, reason="validation:format_corrections")
        # PROGR-24-ORIGIN-A: флаг-колонки _format_valid -- производные
        # (гейты качества не возвращаются на флаги своей же остановки).
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="validation",
            source=f"format_correction:{payload.strategy}:{','.join(payload.columns)}",
        )
        if session.dataset is not None:
            session.dataset.rows = len(corrected_df)
            session.dataset.columns = len(corrected_df.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт применённой коррекции -- в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="formats",
            operation="format_corrections",
            corrected_dataframe=corrected_df,
            recipe={
                "strategy": payload.strategy,
                "columns": list(payload.columns),
                "total_changed": sum(item["changed_count"] for item in raw_results),
            },
            reason="validation:format_corrections",
        )

    return DatasetFormatCorrectionResponse(
        applied=payload.apply,
        strategy=payload.strategy,
        total_violations=sum(item["invalid_count"] for item in raw_results),
        total_changed=sum(item["changed_count"] for item in raw_results),
        total_still_invalid=sum(item["still_invalid"] for item in raw_results),
        added_columns=[item["flag_column"] for item in raw_results if item["flag_column"]],
        columns=[FormatCorrectionResultOut(**item) for item in raw_results],
        profile=[FormatProfileItemOut(**item) for item in next_profile],
    )


@router.get("/dataset/range-profile", response_model=DatasetRangeProfileResponse)
def get_dataset_range_profile(request: Request, response: Response):
    """Полный профиль применимых min/max-правил активной сессии."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, rule_sources = _session_validation_rules(session)
    try:
        columns = profile_ranges(session.dataframe, rules)
    except (ValueError, TypeError) as ex:
        raise HTTPException(status_code=422, detail=f"Некорректное правило диапазона: {ex}") from ex
    return DatasetRangeProfileResponse(
        rule_source=rule_sources.get("ranges", "not_applicable") if columns else "not_applicable",
        columns=[RangeProfileItemOut(**item) for item in columns],
    )


@router.post("/dataset/range-corrections", response_model=DatasetRangeCorrectionResponse)
def correct_dataset_ranges(
    payload: DatasetRangeCorrectionRequest,
    request: Request,
    response: Response,
):
    """Preview/apply безопасных стратегий исправления диапазонов."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, _rule_sources = _session_validation_rules(session)
    before_columns = list(session.dataframe.columns)
    try:
        corrected_df, raw_results, rows_removed = preview_range_corrections(
            session.dataframe, rules, payload.columns, payload.strategy
        )
        next_profile = profile_ranges(corrected_df, rules)
    except (ValueError, TypeError) as ex:
        raise HTTPException(status_code=422, detail=str(ex)) from ex

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(corrected_df, reason="validation:range_corrections")
        # PROGR-24-ORIGIN-A: флаг-колонки _range_flag -- производные.
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="validation",
            source=f"range_correction:{payload.strategy}:{','.join(payload.columns)}",
        )
        if session.dataset is not None:
            session.dataset.rows = len(corrected_df)
            session.dataset.columns = len(corrected_df.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт применённой коррекции -- в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="ranges",
            operation="range_corrections",
            corrected_dataframe=corrected_df,
            recipe={
                "strategy": payload.strategy,
                "columns": list(payload.columns),
                "total_changed": sum(item["changed_count"] for item in raw_results),
                "rows_removed": rows_removed,
            },
            reason="validation:range_corrections",
        )

    return DatasetRangeCorrectionResponse(
        applied=payload.apply,
        strategy=payload.strategy,
        total_violations=sum(item["invalid_count"] for item in raw_results),
        total_changed=sum(item["changed_count"] for item in raw_results),
        total_still_invalid=sum(item["still_invalid"] for item in raw_results),
        rows_removed=rows_removed,
        added_columns=[item["flag_column"] for item in raw_results if item["flag_column"]],
        columns=[RangeCorrectionResultOut(**item) for item in raw_results],
        profile=[RangeProfileItemOut(**item) for item in next_profile],
    )


@router.get("/dataset/missing-profile", response_model=DatasetMissingProfileResponse)
def get_dataset_missing_profile(request: Request, response: Response):
    """Полный профиль пропусков активной сессии -- остановка «Пропуски»
    модуля «Предобработка» (packages/ui/components/TsAnalysisPreprocessing.tsx).

    В отличие от валидационных проверок (ranges/formats/...), здесь нет
    понятия "правило не задано": пропуски проверяются безусловно для любого
    датасета. rule_source == "not_applicable" только когда в датасете нет
    ни одной колонки (например, после чрезмерного удаления строк/колонок) --
    честный сигнал "нечего проверять", а не 0 пропусков.
    """
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    # PROGR-24-ORIGIN-A: гейт качества применяется к каноническому исходному
    # ряду; производные колонки (разности/сглаживание/флаги) не возвращают
    # свои пропуски на эту остановку -- их профиль честен, но вне статуса.
    derived_names = derived_columns_in_frame(session)
    df = scope_frame(session.dataframe, canonical_columns(session))
    summary = missing_summary(df)
    columns = profile_missing(df)
    histogram = missing_per_row_histogram(df)
    mode = _effective_preprocessing_check_modes(session)["missing"]
    status, status_reason = _preprocessing_missing_status(
        mode, summary["total_columns"], summary["total_missing"]
    )
    payload = DatasetMissingProfileResponse(
        rule_source="system" if columns else "not_applicable",
        mode=mode,
        status=status,
        status_reason=status_reason,
        total_rows=summary["total_rows"],
        total_columns=summary["total_columns"],
        total_missing=summary["total_missing"],
        missing_rate_pct=summary["missing_rate_pct"],
        rows_with_missing=summary["rows_with_missing"],
        rows_with_missing_pct=summary["rows_with_missing_pct"],
        empty_rows=summary["empty_rows"],
        columns=[MissingProfileItemOut(**item) for item in columns],
        row_histogram=[MissingRowHistogramItemOut(**item) for item in histogram],
        derived_summary=_derived_missing_summary(session.dataframe, derived_names),
    )
    # PGV-03: freeze профиля пропусков (знаменатели -- AC05; best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("preprocessing.missing.overview",),
        response=payload.model_dump(mode="json"),
        http_response=response,
    )
    return payload


@router.get(
    "/dataset/preprocessing-check-modes",
    response_model=DatasetPreprocessingCheckModesResponse,
)
def get_dataset_preprocessing_check_modes(request: Request, response: Response):
    """Возвращает эффективный режим каждой остановки «Предобработки» --
    аналог GET /dataset/validation-check-modes (Task 47), другой степпер."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    return DatasetPreprocessingCheckModesResponse(
        modes=_effective_preprocessing_check_modes(session)
    )


@router.put(
    "/dataset/preprocessing-check-modes",
    response_model=DatasetPreprocessingCheckModesResponse,
)
def save_dataset_preprocessing_check_modes(
    payload: DatasetPreprocessingCheckModesRequest,
    request: Request,
    response: Response,
):
    """Сохраняет partial-обновление режимов остановок «Предобработки»;
    auto удаляет явный override -- тот же контракт, что у валидации."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    unknown = sorted(set(payload.modes) - set(PREPROCESSING_CHECK_IDS))
    if unknown:
        raise HTTPException(
            status_code=422,
            detail=f"Неизвестные остановки: {', '.join(unknown)}",
        )
    next_modes = dict(session.preprocessing_check_modes)
    for check_id, mode in payload.modes.items():
        if mode == "auto":
            next_modes.pop(check_id, None)
        else:
            next_modes[check_id] = mode
    session.preprocessing_check_modes = next_modes
    session.touch()
    store.save(session)
    return DatasetPreprocessingCheckModesResponse(
        modes=_effective_preprocessing_check_modes(session)
    )


@router.get("/dataset/missing-matrix", response_model=DatasetMissingMatrixResponse)
def get_dataset_missing_matrix(request: Request, response: Response):
    """Матрица пропусков, забинованная по строкам -- см. missing_matrix()
    в app/preprocessing/missing.py. Не зависит от режима остановки: это
    диагностический вид «Обзора», доступен независимо от auto/enabled/
    disabled (та же логика, что у самого профиля -- реальные данные
    честны всегда, режим управляет только участием в прогрессе)."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    result = missing_matrix(session.dataframe)
    payload = DatasetMissingMatrixResponse(**result)
    # PGV-03: freeze матрицы покрытия пропусков (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("preprocessing.missing.coverage_matrix",),
        response=payload.model_dump(mode="json"),
        http_response=response,
    )
    return payload


@router.get("/dataset/missing-correlation", response_model=DatasetMissingCorrelationResponse)
def get_dataset_missing_correlation(request: Request, response: Response):
    """Корреляция индикаторов пропуска между колонками -- MAR-диагностика,
    см. missing_correlation() в app/preprocessing/missing.py."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    result = missing_correlation(session.dataframe)
    payload = DatasetMissingCorrelationResponse(**result)
    # PGV-03: freeze MAR-корреляции индикаторов (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("preprocessing.missing.correlation",),
        response=payload.model_dump(mode="json"),
        http_response=response,
    )
    return payload


@router.get("/dataset/missing-distribution", response_model=DatasetMissingDistributionResponse)
def get_dataset_missing_distribution(
    value_column: str,
    indicator_column: str,
    request: Request,
    response: Response,
):
    """Boxplot-сводка «влияет ли пропуск в indicator_column на распределение
    value_column» -- см. missing_distribution_comparison() в
    app/preprocessing/missing.py."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    try:
        result = missing_distribution_comparison(session.dataframe, value_column, indicator_column)
    except ValueError as ex:
        raise HTTPException(status_code=422, detail=str(ex)) from ex
    payload = DatasetMissingDistributionResponse(**result)

    _promotion.notify_visual_result(
        request, session, view_ids=("preprocessing.missing.overview",),
        response=payload.model_dump(mode="json"),
        params={**{"value_column": value_column, "column": value_column, "indicator_column": indicator_column, "units": _trusted_units_out(session, value_column).model_dump(mode="json")}, "preprocessing_source_id": "missing-distribution"},
        http_response=response,
    )
    return payload


@router.post("/dataset/missing-corrections", response_model=DatasetMissingCorrectionResponse)
def correct_dataset_missing(
    payload: DatasetMissingCorrectionRequest,
    request: Request,
    response: Response,
):
    """Preview/apply безопасных стратегий исправления пропусков -- тот же
    контракт (preview на копии → confirm → apply → сессия обновляется
    атомарно), что и /dataset/range-corrections."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    before_columns = list(session.dataframe.columns)
    try:
        corrected_df, raw_results, rows_removed = preview_missing_corrections(
            session.dataframe, payload.columns, payload.strategy
        )
    except (ValueError, TypeError) as ex:
        raise HTTPException(status_code=422, detail=str(ex)) from ex

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(corrected_df, reason="validation:missing_corrections")
        # PROGR-24-ORIGIN-A: флаг-колонки остановки «Пропуски» -- производные
        # (та же логика, что и у флагов «Выбросов»); кэп-стратегии без новых
        # колонок не пишут в реестр ничего.
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="missing",
            source=f"missing_correction:{payload.strategy}:{','.join(payload.columns)}",
        )
        if session.dataset is not None:
            session.dataset.rows = len(corrected_df)
            session.dataset.columns = len(corrected_df.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт применённой коррекции -- в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="missing",
            operation="missing_corrections",
            corrected_dataframe=corrected_df,
            recipe={
                "strategy": payload.strategy,
                "columns": list(payload.columns),
                "total_changed": sum(item["changed_count"] for item in raw_results),
                "rows_removed": rows_removed,
            },
            reason="validation:missing_corrections",
        )

    # PROGR-24-ORIGIN-A: профиль после операции -- в канонической области
    # (флаг-колонки операции в него не возвращаются); производные -- в
    # derived_summary, вне статуса.
    operation_added = operation_added_columns(before_columns, corrected_df)
    derived_after = sorted(set(session.derived_columns) | set(operation_added))
    scope_after = [name for name in corrected_df.columns if str(name) not in set(derived_after)]
    next_profile = profile_missing(scope_frame(corrected_df, scope_after))

    return DatasetMissingCorrectionResponse(
        applied=payload.apply,
        strategy=payload.strategy,
        total_missing=sum(item["missing_count"] for item in raw_results),
        total_changed=sum(item["changed_count"] for item in raw_results),
        total_still_missing=sum(item["still_missing"] for item in raw_results),
        rows_removed=rows_removed,
        added_columns=[item["flag_column"] for item in raw_results if item["flag_column"]],
        columns=[MissingCorrectionResultOut(**item) for item in raw_results],
        profile=[MissingProfileItemOut(**item) for item in next_profile],
        derived_summary=_derived_missing_summary(corrected_df, derived_after),
    )


# ── Ручное исправление пропусков (MANUAL-MISSING-1, 2026-10-15) ──────
# Перенос legacy-функционала app.py (~7760-7930): фильтр строк
# («Все/Пропуски/Без пропусков») → st.data_editor → «💾 Сохранить»
# (df_work.update(edited_df)). Редактор остановки «Пропуски»: аналитик
# восстановил данные из-за ошибки ввода и правит ячейки руками.


def _editor_cell_value(value: Any, semantic: str) -> Optional[Union[str, float]]:
    """JSON-нативное представление ячейки редактора: None для NaN/None
    (честное отличие от строкового 'nan'/'None' превью /dataset), число
    в numeric-колонке, строка в остальных."""
    if value is None or (isinstance(value, float) and math.isnan(value)) or (
        not isinstance(value, (int, float, str, bool)) and pd.isna(value)
    ):
        return None
    if semantic == "numeric":
        return float(value)
    return str(value)


@router.get("/dataset/missing-editor-rows", response_model=DatasetMissingEditorRowsResponse)
def get_dataset_missing_editor_rows(
    request: Request,
    response: Response,
    offset: int = Query(0, ge=0, description="Смещение окна ВНУТРИ области фильтра"),
    limit: int = Query(
        200,
        ge=1,
        le=FULL_ROWS_MAX_LIMIT,
        description=f"Размер окна (1..{FULL_ROWS_MAX_LIMIT})",
    ),
    missing_only: bool = Query(
        False,
        description="True -- только строки хотя бы с одним пропуском (legacy-маска «Пропуски»)",
    ),
):
    """Окно строк для редактора ручного исправления пропусков
    (остановка «Пропуски» модуля «Предобработка», MANUAL-MISSING-1).

    Пагинация поверх ОБЛАСТИ ФИЛЬТРА (не датафрейма): missing_only=True
    возвращает строки df.isnull().any(axis=1) -- legacy-маска фильтра
    «Пропуски» из app.py; каждая строка несёт ПОЗИЦИОННЫЙ row_index
    исходного датафрейма, по которому адресуются правки
    (POST /dataset/missing-manual-corrections). Ячейки -- JSON-нативно
    (None = NaN), semantic колонок -- ТА ЖЕ _semantic_class, что у
    профиля остановки (вторая реализация семантики запрещена)."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    df = session.dataframe
    columns_meta = [
        {
            "column": str(col),
            "dtype": str(df[col].dtype),
            "semantic": _semantic_class(df[col]),
        }
        for col in df.columns
    ]
    semantics = [meta["semantic"] for meta in columns_meta]

    if missing_only:
        mask = df.isnull().any(axis=1)
        total_rows = int(mask.sum())
        positions = df.index[mask].tolist()[offset : offset + limit]
        window = df.loc[positions]
        position_indices = [int(df.index.get_loc(idx)) for idx in positions]
    else:
        total_rows = int(len(df))
        window = df.iloc[offset : offset + limit]
        position_indices = list(range(offset, offset + len(window)))

    rows = []
    for pos, (_, row) in zip(position_indices, window.iterrows()):
        rows.append(
            {
                "row_index": pos,
                "cells": [_editor_cell_value(row.iloc[i], semantics[i]) for i in range(len(semantics))],
            }
        )
    returned = len(rows)
    return DatasetMissingEditorRowsResponse(
        columns=[MissingEditorColumnOut(**meta) for meta in columns_meta],
        rows=[MissingEditorRowOut(**row) for row in rows],
        offset=offset,
        limit=limit,
        total_rows=total_rows,
        returned=returned,
        has_more=(offset + returned) < total_rows,
    )


@router.post("/dataset/missing-manual-corrections", response_model=DatasetMissingManualCorrectionsResponse)
def apply_dataset_missing_manual_corrections(
    payload: DatasetMissingManualCorrectionsRequest,
    request: Request,
    response: Response,
):
    """Применение ячеечных правок редактора пропусков (MANUAL-MISSING-1).

    Правки применяются к КОПИИ датафрейма по ПОЗИЦИОННЫМ row_index;
    last-wins на дубли (row, column) в одном запросе. None/"" = очистка
    ячейки в NaN (контекст исправления пропусков: аналитик честно
    помечает пропуск); numeric-колонки принимают только приводимые к
    float значения (честная 422 с колонкой и строкой -- иначе молчаливая
    коэрция выдала бы мусор за исправление).

    total_changed -- ФАКТИЧЕСКИ изменившиеся ячейки (перебор того же
    значения не считается). Сохранение -- единая точка set_dataframe
    (AUDIT-C): no-op apply не повышает data_revision. Ячеечные правки
    структурно не добавляют колонок, поэтому register_derived_columns
    не вызывается (реестру производных нечего регистрировать) --
    в отличие от /dataset/missing-corrections с флаг-стратегией.
    apply=False -- валидация и счётчики БЕЗ сохранения (датасет и
    ревизия не трогаются)."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    df = session.dataframe
    total_missing_before = int(df.isnull().sum().sum())
    semantics = {str(col): _semantic_class(df[col]) for col in df.columns}
    n_rows = int(len(df))

    # last-wins на дубли (row, column): аналитик правил ту же ячейку
    # несколько раз за сессию правки -- финальное значение побеждает,
    # ФАКТ изменения -- один (ячейка одна).
    merged: dict[tuple[int, str], Any] = {}
    order: list[tuple[int, str]] = []
    for edit in payload.edits:
        key = (edit.row_index, edit.column)
        if key not in merged:
            order.append(key)
        merged[key] = edit.value

    work = df.copy()
    total_changed = 0
    for row_index, column in order:
        if column not in semantics:
            raise HTTPException(status_code=422, detail=f"Колонка '{column}' не найдена в датасете")
        if row_index >= n_rows or row_index < 0:
            raise HTTPException(
                status_code=422,
                detail=f"Строка {row_index} за пределами датасета ({n_rows} строк)",
            )
        raw = merged[(row_index, column)]
        col_idx = work.columns.get_loc(column)
        current = work.iat[row_index, col_idx]

        if semantics[column] == "numeric":
            if raw is None or (isinstance(raw, str) and raw.strip() == ""):
                new_value: Any = np.nan
            else:
                if isinstance(raw, bool):
                    raise HTTPException(
                        status_code=422,
                        detail=f"Значение '{raw}' в колонке '{column}' (строка {row_index + 1}) не приводится к числу",
                    )
                try:
                    new_value = float(raw)  # type: ignore[arg-type]
                except (TypeError, ValueError):
                    raise HTTPException(
                        status_code=422,
                        detail=f"Значение '{raw}' в колонке '{column}' (строка {row_index + 1}) не приводится к числу",
                    )
        else:
            # нечисловые колонки: строка как есть, пустое = NaN; число
            # из JSON -- честная строка (без молчаливой смены типа)
            if raw is None or (isinstance(raw, str) and raw.strip() == ""):
                new_value = np.nan
            else:
                new_value = str(raw)

        if pd.isna(current) and pd.isna(new_value):
            continue  # NaN → NaN: ячейка не менялась
        if not pd.isna(current) and not pd.isna(new_value) and current == new_value:
            continue  # перебор того же значения: не считаем изменением
        try:
            work.iat[row_index, col_idx] = new_value
        except (TypeError, ValueError) as ex:
            raise HTTPException(
                status_code=422,
                detail=f"Значение '{new_value}' не совместимо с колонкой '{column}' (строка {row_index + 1}): {ex}",
            )
        total_changed += 1

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(work, reason="validation:missing_manual_corrections")
        if session.dataset is not None:
            session.dataset.rows = len(work)
            session.dataset.columns = len(work.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт ручной правки -- в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="missing",
            operation="missing_manual_corrections",
            corrected_dataframe=work,
            recipe={
                "strategy": "manual",
                "total_changed": total_changed,
                "edits_requested": len(payload.edits),
            },
            reason="validation:missing_manual_corrections",
        )

    # Профиль ПОСЛЕ (гипотетический при apply=False) -- в канонической
    # области: производные колонки вне статуса (PROGR-24-ORIGIN-A).
    derived_after = sorted(set(session.derived_columns))
    scope_after = [str(name) for name in work.columns if str(name) not in set(derived_after)]
    next_profile = profile_missing(scope_frame(work, scope_after))

    return DatasetMissingManualCorrectionsResponse(
        applied=payload.apply,
        total_edited_requested=len(payload.edits),
        total_changed=total_changed,
        total_missing_before=total_missing_before,
        total_missing_after=int(work.isnull().sum().sum()),
        profile=[MissingProfileItemOut(**item) for item in next_profile],
        derived_summary=_derived_missing_summary(work, derived_after),
    )


# ── Ручное исправление выбросов (MANUAL-OUTLIERS-1, 2026-10-15) ───────
# Паттерн MANUAL-MISSING-1 для остановки «Выбросы»: перенос legacy app.py
# (radio «Все/Только выбросы/Только норма» → st.data_editor с маркировкой
# «Выброс/Норма» → «💾 Сохранить», блок ~8256-8334) с улучшениями.
# Маска «Только с выбросами» -- числовые колонки КАНОНИЧЕСКОЙ области в
# КАРДОЧНОЙ шкале iqr-1.5 (профиль фиксированным методом карточки,
# PROGR-23; производные вне статуса, PROGR-24-ORIGIN-A): редактор живёт
# в той же шкале, что карточка Обзора и статус остановки, -- окно фильтра
# сходится с тем, что аналитик видит на остановке.


def _outlier_row_mask(df: pd.DataFrame, canonical: list[str]) -> pd.Series:
    """Булева маска «хотя бы один выброс в строке»: ИЛИ по числовым
    колонкам канонической области, кард-шкала iqr-1.5 (та же
    detect_outlier_mask, что у профиля остановки -- вторая реализация
    обнаружения запрещена). Нечисловые/производные колонки маску не
    строят; недостаточная выборка -- колонка молчит (detect возвращает
    all-False, как у профиля)."""
    mask = pd.Series(False, index=df.index)
    for column in canonical:
        if column in df.columns and pd.api.types.is_numeric_dtype(df[column]):
            mask |= detect_outlier_mask(df[column], "iqr", None)
    return mask


@router.get("/dataset/outlier-editor-rows", response_model=DatasetOutlierEditorRowsResponse)
def get_dataset_outlier_editor_rows(
    request: Request,
    response: Response,
    offset: int = Query(0, ge=0, description="Смещение окна ВНУТРИ области фильтра"),
    limit: int = Query(
        200,
        ge=1,
        le=FULL_ROWS_MAX_LIMIT,
        description=f"Размер окна (1..{FULL_ROWS_MAX_LIMIT})",
    ),
    outliers_only: bool = Query(
        False,
        description="True -- только строки хотя бы с одним выбросом "
        "(legacy-маска «Только выбросы»; кард-шкала iqr-1.5 канонической области)",
    ),
):
    """Окно строк для редактора ручного исправления выбросов
    (остановка «Выбросы» модуля «Предобработка», MANUAL-OUTLIERS-1,
    паттерн MANUAL-MISSING-1).

    Пагинация поверх ОБЛАСТИ ФИЛЬТРА: outliers_only=True возвращает
    строки маски «хотя бы один выброс» (числовые колонки канонической
    области, iqr-1.5 -- та же шкала, что у карточки Обзора); каждая
    строка несёт ПОЗИЦИОННЫЙ row_index исходного датафрейма, по которому
    адресуются правки (POST /dataset/outlier-manual-corrections).
    Ячейки -- JSON-нативно (_editor_cell_value MANUAL-MISSING-1:
    None = NaN), semantic колонок -- ТА ЖЕ _semantic_class, что у
    профиля остановки (вторая реализация семантики запрещена). Сами
    строки -- ВЕСЬ датафрейм (все колонки): править можно любую ячейку,
    маска определяет только область фильтра."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    df = session.dataframe
    columns_meta = [
        {
            "column": str(col),
            "dtype": str(df[col].dtype),
            "semantic": _semantic_class(df[col]),
        }
        for col in df.columns
    ]
    semantics = [meta["semantic"] for meta in columns_meta]

    if outliers_only:
        mask = _outlier_row_mask(df, canonical_columns(session))
        total_rows = int(mask.sum())
        positions = df.index[mask].tolist()[offset : offset + limit]
        window = df.loc[positions]
        position_indices = [int(df.index.get_loc(idx)) for idx in positions]
    else:
        total_rows = int(len(df))
        window = df.iloc[offset : offset + limit]
        position_indices = list(range(offset, offset + len(window)))

    rows = []
    for pos, (_, row) in zip(position_indices, window.iterrows()):
        rows.append(
            {
                "row_index": pos,
                "cells": [_editor_cell_value(row.iloc[i], semantics[i]) for i in range(len(semantics))],
            }
        )
    returned = len(rows)
    return DatasetOutlierEditorRowsResponse(
        columns=[MissingEditorColumnOut(**meta) for meta in columns_meta],
        rows=[MissingEditorRowOut(**row) for row in rows],
        offset=offset,
        limit=limit,
        total_rows=total_rows,
        returned=returned,
        has_more=(offset + returned) < total_rows,
    )


@router.post("/dataset/outlier-manual-corrections", response_model=DatasetOutlierManualCorrectionsResponse)
def apply_dataset_outlier_manual_corrections(
    payload: DatasetOutlierManualCorrectionsRequest,
    request: Request,
    response: Response,
):
    """Применение ячеечных правок редактора выбросов (MANUAL-OUTLIERS-1,
    паттерн MANUAL-MISSING-1).

    Тот же контракт применения, что у /dataset/missing-manual-corrections:
    правки на КОПИИ по ПОЗИЦИОННЫМ row_index; last-wins на дубли
    (row, column); None/"" = очистка в NaN (в контексте выбросов честно:
    аналитик может решить, что значение -- ошибка ввода без замены,
    пропуск подхватит остановка «Пропуски»); numeric-колонки принимают
    только приводимые к float значения (честная 422 с колонкой и
    строкой); total_changed -- ФАКТИЧЕСКИ изменившиеся ячейки
    (перебор того же значения не считается); сохранение -- единая точка
    set_dataframe (AUDIT-C: no-op apply не повышает ревизию).
    register_derived_columns НЕ вызывается -- ячеечные правки структурно
    не добавляют колонок (реестру нечего регистрировать).
    apply=False -- валидация и счётчики БЕЗ сохранения.

    Счётчики выбросов и профиль ПОСЛЕ -- кард-шкала (iqr-1.5)
    канонической области: редактор живёт в шкале карточки Обзора
    (PROGR-23), у мастера выбросов шкала выбирается методом -- здесь
    метода нет, честная фиксированная шкала."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    df = session.dataframe
    total_outliers_before = int(_outlier_row_mask(df, canonical_columns(session)).sum())
    semantics = {str(col): _semantic_class(df[col]) for col in df.columns}
    n_rows = int(len(df))

    # last-wins на дубли (row, column): аналитик правил ту же ячейку
    # несколько раз за сессию правки -- финальное значение побеждает,
    # ФАКТ изменения -- один (ячейка одна).
    merged: dict[tuple[int, str], Any] = {}
    order: list[tuple[int, str]] = []
    for edit in payload.edits:
        key = (edit.row_index, edit.column)
        if key not in merged:
            order.append(key)
        merged[key] = edit.value

    work = df.copy()
    total_changed = 0
    for row_index, column in order:
        if column not in semantics:
            raise HTTPException(status_code=422, detail=f"Колонка '{column}' не найдена в датасете")
        if row_index >= n_rows or row_index < 0:
            raise HTTPException(
                status_code=422,
                detail=f"Строка {row_index} за пределами датасета ({n_rows} строк)",
            )
        raw = merged[(row_index, column)]
        col_idx = work.columns.get_loc(column)
        current = work.iat[row_index, col_idx]

        if semantics[column] == "numeric":
            if raw is None or (isinstance(raw, str) and raw.strip() == ""):
                new_value: Any = np.nan
            else:
                if isinstance(raw, bool):
                    raise HTTPException(
                        status_code=422,
                        detail=f"Значение '{raw}' в колонке '{column}' (строка {row_index + 1}) не приводится к числу",
                    )
                try:
                    new_value = float(raw)  # type: ignore[arg-type]
                except (TypeError, ValueError):
                    raise HTTPException(
                        status_code=422,
                        detail=f"Значение '{raw}' в колонке '{column}' (строка {row_index + 1}) не приводится к числу",
                    )
        else:
            # нечисловые колонки: строка как есть, пустое = NaN; число
            # из JSON -- честная строка (без молчаливой смены типа)
            if raw is None or (isinstance(raw, str) and raw.strip() == ""):
                new_value = np.nan
            else:
                new_value = str(raw)

        if pd.isna(current) and pd.isna(new_value):
            continue  # NaN → NaN: ячейка не менялась
        if not pd.isna(current) and not pd.isna(new_value) and current == new_value:
            continue  # перебор того же значения: не считаем изменением
        try:
            work.iat[row_index, col_idx] = new_value
        except (TypeError, ValueError) as ex:
            raise HTTPException(
                status_code=422,
                detail=f"Значение '{new_value}' не совместимо с колонкой '{column}' (строка {row_index + 1}): {ex}",
            )
        total_changed += 1

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(work, reason="validation:outlier_manual_corrections")
        if session.dataset is not None:
            session.dataset.rows = len(work)
            session.dataset.columns = len(work.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт ручной правки -- в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="outliers",
            operation="outlier_manual_corrections",
            corrected_dataframe=work,
            recipe={
                "strategy": "manual",
                "total_changed": total_changed,
                "edits_requested": len(payload.edits),
            },
            reason="validation:outlier_manual_corrections",
        )

    # Профиль ПОСЛЕ (гипотетический при apply=False) -- кард-шкала
    # (iqr-1.5) в канонической области: производные колонки вне статуса
    # (PROGR-24-ORIGIN-A).
    derived_after = sorted(set(session.derived_columns))
    scope_after = [str(name) for name in work.columns if str(name) not in set(derived_after)]
    next_profile = profile_outliers(scope_frame(work, scope_after), method="iqr", param=None)

    return DatasetOutlierManualCorrectionsResponse(
        applied=payload.apply,
        total_edited_requested=len(payload.edits),
        total_changed=total_changed,
        total_outliers_before=total_outliers_before,
        total_outliers_after=int(_outlier_row_mask(work, scope_after).sum()),
        profile=[OutlierProfileItemOut(**item) for item in next_profile],
    )


@router.get("/dataset/outlier-profile", response_model=DatasetOutlierProfileResponse)
def get_dataset_outlier_profile(
    request: Request,
    response: Response,
    method: str = "iqr",
    param_low: Optional[float] = None,
    param_high: Optional[float] = None,
):
    """Профиль выбросов активной сессии -- остановка «Выбросы» модуля
    «Предобработка». Всегда на СЫРЫХ значениях (безусловная диагностика,
    как и /dataset/missing-profile) -- см. обоснование в докстринге
    app/preprocessing/outliers.py, почему обнаружение на остатке
    STL-декомпозиции не может быть единственным/обязательным способом
    и потому не подмешивается в этот эндпоинт.

    param_low/param_high используются только для method="percentile"
    (пара границ в процентах); для iqr/zscore/mad общий параметр не
    нужен в query -- профиль всегда строится с их дефолтами (1.5/3.0/3.5),
    настройка точного порога -- задача мастера (POST .../outlier-corrections),
    не обзора.
    """
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if method not in {"iqr", "zscore", "mad", "percentile"}:
        raise HTTPException(status_code=422, detail=f"Неизвестный метод: {method}")

    param = (param_low, param_high) if method == "percentile" and param_low is not None and param_high is not None else None
    # PROGR-24-ORIGIN-A: гейт применяется к каноническому исходному ряду.
    # Всплески на производных колонках (разности после «Стационарности»,
    # флаг-колонки) отвечают на другой статистический вопрос и не окрашивают
    # остановку «Выбросы» исходного ряда (класс C5 ROGR-22-REPRO-G345 --
    # «жёлтая карточка навсегда» -- устраняется причиной). Их профиль
    # считается отдельно и отдаётся полем derived_summary, ВНЕ статуса.
    derived_names = derived_columns_in_frame(session)
    df = scope_frame(session.dataframe, canonical_columns(session))
    columns = profile_outliers(df, method=method, param=param)
    summary = outliers_summary(columns, total_rows=len(df))
    mode = _effective_preprocessing_check_modes(session)["outliers"]
    status, status_reason = _preprocessing_outliers_status(
        mode, summary["total_numeric_columns"], summary["total_outliers"]
    )
    payload = DatasetOutlierProfileResponse(
        rule_source="system" if columns else "not_applicable",
        mode=mode,
        status=status,
        status_reason=status_reason,
        method=method,
        total_rows=summary["total_rows"],
        total_numeric_columns=summary["total_numeric_columns"],
        total_outliers=summary["total_outliers"],
        outlier_rate_pct=summary["outlier_rate_pct"],
        affected_columns=summary["affected_columns"],
        columns=[OutlierProfileItemOut(**item) for item in columns],
        derived_summary=_derived_outlier_summary(
            session.dataframe, derived_names, method=method, param=param
        ),
    )
    # PGV-03: freeze обзора выбросов (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("preprocessing.outliers.overview",),
        response=payload.model_dump(mode="json"),
        params={"selected_column": None, "method": method, "strategy": None},
        http_response=response,
    )
    return payload


@router.post("/dataset/outlier-corrections", response_model=DatasetOutlierCorrectionResponse)
def correct_dataset_outliers(
    payload: DatasetOutlierCorrectionRequest,
    request: Request,
    response: Response,
):
    """Preview/apply безопасных стратегий исправления выбросов -- тот же
    контракт (preview на копии → confirm → apply → сессия обновляется
    атомарно), что и /dataset/missing-corrections.

    use_residual=True + date_column -- явно запрошенное аналитиком
    обнаружение на остатке STL-декомпозиции вместо сырых значений (см.
    detect_mask_on_residual). Если декомпозиция для пары (date_column,
    единственная выбранная колонка) неприменима -- 422 с понятной
    причиной, а не 500; при use_residual разрешена ровно ОДНА колонка
    за раз (декомпозиция -- операция на одном ряде, смешивать несколько
    колонок с разными остатками в одном запросе было бы нечестной
    агрегацией)."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    masks_override = None
    if payload.use_residual:
        if not payload.date_column:
            raise HTTPException(status_code=422, detail="Для use_residual нужно указать date_column")
        if len(payload.columns) != 1:
            raise HTTPException(status_code=422, detail="use_residual поддерживает ровно одну колонку за раз")
        try:
            mask = detect_mask_on_residual(
                session.dataframe, payload.columns[0], payload.date_column, payload.method, payload.param
            )
        except ValueError as ex:
            raise HTTPException(status_code=422, detail=str(ex)) from ex
        masks_override = {payload.columns[0]: mask}

    before_columns = list(session.dataframe.columns)
    try:
        corrected_df, raw_results, rows_removed = preview_outlier_corrections(
            session.dataframe, payload.columns, payload.strategy, payload.method, payload.param, masks_override
        )
    except (ValueError, TypeError) as ex:
        raise HTTPException(status_code=422, detail=str(ex)) from ex

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(corrected_df, reason="validation:outlier_corrections")
        # PROGR-24-ORIGIN-A (Р6): флаг-колонки самой остановки «Выбросы» --
        # производные по построению; без регистрации они возвращались бы в
        # профиль следующего пересчёта (петля «+4 выброса от флаг-колонки»
        # PROGR-22-REPRO). Кэп/медиана/удаление строк колонок не добавляют --
        # хелпер сверяет списки и в этом случае не пишет ничего.
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="outliers",
            source=f"outlier_correction:{payload.strategy}:{','.join(payload.columns)}",
        )
        if session.dataset is not None:
            session.dataset.rows = len(corrected_df)
            session.dataset.columns = len(corrected_df.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт применённой коррекции -- в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="outliers",
            operation="outlier_corrections",
            corrected_dataframe=corrected_df,
            recipe={
                "strategy": payload.strategy,
                "method": payload.method,
                "param": payload.param,
                "used_residual": bool(payload.use_residual),
                "columns": list(payload.columns),
                "total_changed": sum(item["changed_count"] for item in raw_results),
                "rows_removed": rows_removed,
            },
            reason="validation:outlier_corrections",
        )

    # G345-фикс (PROGR-23): честный исход операции в КАРТОЧНОЙ шкале --
    # профиль фиксированным методом карточки (iqr-1.5, param=None -> дефолт;
    # фронт запрашивает карточку только им), НЕ шкалой мастера из запроса.
    # PROGR-24-ORIGIN-A: карточная шкала считается по канонической области
    # ПОСЛЕ операции (для apply -- факт, для preview -- гипотеза по копии):
    # флаг-колонки самой операции учтены как производные уже здесь, чтобы
    # preview и apply сошлись в одной шкале.
    operation_added = operation_added_columns(before_columns, corrected_df)
    derived_after = sorted(set(session.derived_columns) | set(operation_added))
    card_scope = [name for name in corrected_df.columns if str(name) not in set(derived_after)]
    card_profile = profile_outliers(
        scope_frame(corrected_df, card_scope), method="iqr", param=None
    )
    card_summary = outliers_summary(card_profile, total_rows=len(corrected_df))
    card_mode = _effective_preprocessing_check_modes(session)["outliers"]
    card_status, _ = _preprocessing_outliers_status(
        card_mode, card_summary["total_numeric_columns"], card_summary["total_outliers"]
    )

    # Профиль мастера после операции -- тоже в канонической области
    # (производные не предлагаются заново), шкала мастера сохранена.
    master_scope = card_scope
    next_profile = profile_outliers(
        scope_frame(corrected_df, master_scope), method=payload.method, param=payload.param
    )

    return DatasetOutlierCorrectionResponse(
        applied=payload.apply,
        strategy=payload.strategy,
        method=payload.method,
        used_residual=payload.use_residual,
        total_outliers=sum(item["outlier_count"] for item in raw_results),
        total_changed=sum(item["changed_count"] for item in raw_results),
        total_still_outliers=sum(item["still_outliers"] for item in raw_results),
        rows_removed=rows_removed,
        added_columns=[item["flag_column"] for item in raw_results if item["flag_column"]],
        columns=[OutlierCorrectionResultOut(**item) for item in raw_results],
        profile=[OutlierProfileItemOut(**item) for item in next_profile],
        status=card_status,
        total_outliers_after=card_summary["total_outliers"],
        derived_summary=_derived_outlier_summary(
            corrected_df, derived_after, method=payload.method, param=payload.param
        ),
    )


@router.get("/dataset/outlier-line", response_model=DatasetOutlierLineResponse)
def get_dataset_outlier_line(
    column: str,
    request: Request,
    response: Response,
    method: str = "iqr",
    param_low: Optional[float] = None,
    param_high: Optional[float] = None,
):
    """«Линейный» график вкладки визуализаций остановки «Выбросы» --
    переиспользует build_scatter_series (apps/api/chart_data.py, тот же
    контракт, что и график распределения на вкладке «Загрузка»): точки
    по позиции строки, с гарантированным сохранением глобальных
    min/max и IQR-выбросов при LTTB-сэмплинге больших датасетов.

    bounds -- границы метода (method_bounds, тот же источник, что у
    гистограммы) в единицах исходной величины: фронтенд рисует их
    горизонтальными линиями. Дефект 2026-09-25 («график не изменился
    после кэпирования»): кэпирование прижимает выбросы К границе, а не
    удаляет их -- без границ на графике результат исправления
    визуально не отличим от исходного ряда, хотя счётчик уже честно
    показывает 0 (прижатые значения лежат НА границе)."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая")
    if method not in {"iqr", "zscore", "mad", "percentile"}:
        raise HTTPException(status_code=422, detail=f"Неизвестный метод: {method}")

    series = session.dataframe[column]
    param = (param_low, param_high) if method == "percentile" and param_low is not None and param_high is not None else None
    result = build_scatter_series(series.dropna())
    bounds = method_bounds(series, method, param)
    payload = DatasetOutlierLineResponse(
        **result,
        bounds=OutlierBoundsOut(**bounds) if bounds else None,
        units=_trusted_units_out(session, column),  # SVIS-06
    )
    # PGV-03: freeze профильного ряда выбросов (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("preprocessing.outliers.series_profile",),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column, "method": method, "strategy": None},
        http_response=response,
    )
    return payload


@router.get("/dataset/outlier-histogram", response_model=DatasetOutlierHistogramResponse)
def get_dataset_outlier_histogram(
    column: str,
    request: Request,
    response: Response,
    method: str = "iqr",
    param_low: Optional[float] = None,
    param_high: Optional[float] = None,
):
    """Гистограмма -- переиспользует build_histogram (chart_data.py);
    bounds добавляет вертикальные границы метода, если применимо (перенос
    fig_hist.add_vline из легаси app.py, ~строки 8253-8257)."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая")
    if method not in {"iqr", "zscore", "mad", "percentile"}:
        raise HTTPException(status_code=422, detail=f"Неизвестный метод: {method}")

    series = session.dataframe[column]
    param = (param_low, param_high) if method == "percentile" and param_low is not None and param_high is not None else None
    bins = build_histogram(series.dropna())
    bounds = method_bounds(series, method, param)
    payload = DatasetOutlierHistogramResponse(
        bins=[OutlierHistogramBinOut(**item) for item in bins],
        bounds=OutlierBoundsOut(**bounds) if bounds else None,
        units=_trusted_units_out(session, column),  # SVIS-06
    )

    _promotion.notify_visual_result(
        request, session, view_ids=("preprocessing.outliers.series_profile",),
        response=payload.model_dump(mode="json"),
        params={**{"column": column, "method": method, "param_low": param_low, "param_high": param_high}, "preprocessing_source_id": "outlier-histogram"},
        http_response=response,
    )
    return payload


@router.get("/dataset/outlier-density", response_model=DatasetOutlierDensityResponse)
def get_dataset_outlier_density(column: str, request: Request, response: Response):
    """Плотность (KDE) -- переиспользует build_kde (chart_data.py),
    тот же перенос scipy.stats.gaussian_kde, что и в легаси EDA-разделе
    app.py (~строки 1237-1248)."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая")
    points = build_kde(session.dataframe[column].dropna())
    payload = DatasetOutlierDensityResponse(
        points=points,
        units=_trusted_units_out(session, column),  # SVIS-06
    )

    _promotion.notify_visual_result(
        request, session, view_ids=("preprocessing.outliers.series_profile",),
        response=payload.model_dump(mode="json"),
        params={**{"column": column}, "preprocessing_source_id": "outlier-density"},
        http_response=response,
    )
    return payload


@router.get("/dataset/outlier-boxplot", response_model=DatasetOutlierBoxplotResponse)
def get_dataset_outlier_boxplot(
    column: str,
    request: Request,
    response: Response,
    method: str = "iqr",
    param_low: Optional[float] = None,
    param_high: Optional[float] = None,
):
    """Boxplot «Выброс» vs «Норма» -- переиспользует outlier_boxplot_groups
    (перенос px.box(df_plot, y=viz_col, color='Status') из легаси, см.
    apps/api/outliers_correction.py)."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая")
    if method not in {"iqr", "zscore", "mad", "percentile"}:
        raise HTTPException(status_code=422, detail=f"Неизвестный метод: {method}")

    series = session.dataframe[column]
    param = (param_low, param_high) if method == "percentile" and param_low is not None and param_high is not None else None
    mask = detect_outlier_mask(series, method, param)
    groups = outlier_boxplot_groups(series, mask)
    payload = DatasetOutlierBoxplotResponse(
        column=column,
        outliers=OutlierBoxplotGroupOut(**groups["outliers"]) if groups["outliers"] else None,
        normal=OutlierBoxplotGroupOut(**groups["normal"]) if groups["normal"] else None,
        units=_trusted_units_out(session, column),  # SVIS-06
    )

    _promotion.notify_visual_result(
        request, session, view_ids=("preprocessing.outliers.series_profile",),
        response=payload.model_dump(mode="json"),
        params={**{"column": column, "method": method, "param_low": param_low, "param_high": param_high}, "preprocessing_source_id": "outlier-boxplot"},
        http_response=response,
    )
    return payload


@router.get("/dataset/inclusion-profile", response_model=DatasetInclusionProfileResponse)
def get_dataset_inclusion_profile(request: Request, response: Response):
    """Профиль явных допустимых наборов активной сессии."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, rule_sources = _session_validation_rules(session)
    columns = profile_inclusion(session.dataframe, rules)
    return DatasetInclusionProfileResponse(
        rule_source=rule_sources.get("inclusion", "not_applicable") if columns else "not_applicable",
        columns=[InclusionProfileItemOut(**item) for item in columns],
    )


@router.post(
    "/dataset/inclusion-corrections",
    response_model=DatasetInclusionCorrectionResponse,
)
def correct_dataset_inclusion(
    payload: DatasetInclusionCorrectionRequest,
    request: Request,
    response: Response,
):
    """Preview/apply стратегий исправления значений вне допустимого набора."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, _rule_sources = _session_validation_rules(session)
    before_columns = list(session.dataframe.columns)
    try:
        corrected_df, raw_results, rows_removed = preview_inclusion_corrections(
            session.dataframe, rules, payload.columns, payload.strategy
        )
        next_profile = profile_inclusion(corrected_df, rules)
    except (ValueError, TypeError) as ex:
        raise HTTPException(status_code=422, detail=str(ex)) from ex

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(corrected_df, reason="validation:inclusion_corrections")
        # PROGR-24-ORIGIN-A: флаг-колонки _inclusion_valid -- производные.
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="validation",
            source=f"inclusion_correction:{payload.strategy}:{','.join(payload.columns)}",
        )
        if session.dataset is not None:
            session.dataset.rows = len(corrected_df)
            session.dataset.columns = len(corrected_df.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт применённой коррекции -- в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="inclusion",
            operation="inclusion_corrections",
            corrected_dataframe=corrected_df,
            recipe={
                "strategy": payload.strategy,
                "columns": list(payload.columns),
                "total_changed": sum(item["changed_count"] for item in raw_results),
                "rows_removed": rows_removed,
            },
            reason="validation:inclusion_corrections",
        )

    return DatasetInclusionCorrectionResponse(
        applied=payload.apply,
        strategy=payload.strategy,
        total_violations=sum(item["invalid_count"] for item in raw_results),
        total_changed=sum(item["changed_count"] for item in raw_results),
        total_still_invalid=sum(item["still_invalid"] for item in raw_results),
        rows_removed=rows_removed,
        added_columns=[item["flag_column"] for item in raw_results if item["flag_column"]],
        columns=[InclusionCorrectionResultOut(**item) for item in raw_results],
        profile=[InclusionProfileItemOut(**item) for item in next_profile],
    )


@router.get(
    "/dataset/referential-profile",
    response_model=DatasetReferentialProfileResponse,
)
def get_dataset_referential_profile(request: Request, response: Response):
    """Профиль дочерних ключей относительно явных справочников сессии."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, rule_sources = _session_validation_rules(session)
    profile = profile_referential(session.dataframe, rules)
    applicable = [item for item in profile if item["applicable"]]
    return DatasetReferentialProfileResponse(
        rule_source=(
            rule_sources.get("referential", "not_applicable")
            if applicable else "not_applicable"
        ),
        rules=[ReferentialProfileItemOut(**item) for item in profile],
    )


@router.post(
    "/dataset/referential-corrections",
    response_model=DatasetReferentialCorrectionResponse,
)
def correct_dataset_referential(
    payload: DatasetReferentialCorrectionRequest,
    request: Request,
    response: Response,
):
    """Preview/apply стратегий устранения «сиротских» дочерних ключей."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, _rule_sources = _session_validation_rules(session)
    before_columns = list(session.dataframe.columns)
    try:
        corrected_df, raw_results, rows_removed = preview_referential_corrections(
            session.dataframe, rules, payload.rule_indices, payload.strategy
        )
        next_profile = profile_referential(corrected_df, rules)
    except (ValueError, TypeError) as ex:
        raise HTTPException(status_code=422, detail=str(ex)) from ex

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(corrected_df, reason="validation:referential_corrections")
        # PROGR-24-ORIGIN-A: флаг-колонки _ref_valid -- производные.
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="validation",
            source=f"referential_correction:{payload.strategy}",
        )
        if session.dataset is not None:
            session.dataset.rows = len(corrected_df)
            session.dataset.columns = len(corrected_df.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт применённой коррекции -- в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="referential",
            operation="referential_corrections",
            corrected_dataframe=corrected_df,
            recipe={
                "strategy": payload.strategy,
                "rule_indices": list(payload.rule_indices),
                "total_changed": sum(item["changed_count"] for item in raw_results),
                "rows_removed": rows_removed,
            },
            reason="validation:referential_corrections",
        )

    return DatasetReferentialCorrectionResponse(
        applied=payload.apply,
        strategy=payload.strategy,
        total_violations=sum(item["invalid_count"] for item in raw_results),
        total_changed=sum(item["changed_count"] for item in raw_results),
        total_still_invalid=sum(item["still_invalid"] for item in raw_results),
        rows_removed=rows_removed,
        added_columns=[item["flag_column"] for item in raw_results if item["flag_column"]],
        rules=[ReferentialCorrectionResultOut(**item) for item in raw_results],
        profile=[ReferentialProfileItemOut(**item) for item in next_profile],
    )


@router.get(
    "/dataset/text-quality-profile",
    response_model=DatasetTextQualityProfileResponse,
)
def get_dataset_text_quality_profile(request: Request, response: Response):
    """Полный профиль целостности всех текстовых колонок сессии."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, rule_sources = _session_validation_rules(session)
    columns = profile_text_quality(session.dataframe, rules)
    return DatasetTextQualityProfileResponse(
        rule_source=(
            rule_sources.get("text_quality", "not_applicable")
            if columns else "not_applicable"
        ),
        columns=[TextQualityProfileItemOut(**item) for item in columns],
    )


@router.post(
    "/dataset/text-quality-corrections",
    response_model=DatasetTextQualityCorrectionResponse,
)
def correct_dataset_text_quality(
    payload: DatasetTextQualityCorrectionRequest,
    request: Request,
    response: Response,
):
    """Preview/apply пяти стратегий очистки текста из Streamlit."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, _rule_sources = _session_validation_rules(session)
    before_columns = list(session.dataframe.columns)
    try:
        corrected_df, raw_results, rows_removed = preview_text_quality_corrections(
            session.dataframe, rules, payload.columns, payload.strategy
        )
        next_profile = profile_text_quality(corrected_df, rules)
    except (ValueError, TypeError) as ex:
        raise HTTPException(status_code=422, detail=str(ex)) from ex

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(corrected_df, reason="validation:text_quality_corrections")
        # PROGR-24-ORIGIN-A: флаг-колонки _text_valid -- производные.
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="validation",
            source=f"text_quality_correction:{payload.strategy}:{','.join(payload.columns)}",
        )
        if session.dataset is not None:
            session.dataset.rows = len(corrected_df)
            session.dataset.columns = len(corrected_df.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт применённой коррекции -- в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="text_quality",
            operation="text_quality_corrections",
            corrected_dataframe=corrected_df,
            recipe={
                "strategy": payload.strategy,
                "columns": list(payload.columns),
                "total_changed": sum(item["changed_count"] for item in raw_results),
                "rows_removed": rows_removed,
            },
            reason="validation:text_quality_corrections",
        )

    return DatasetTextQualityCorrectionResponse(
        applied=payload.apply,
        strategy=payload.strategy,
        total_violations=sum(item["invalid_count"] for item in raw_results),
        total_changed=sum(item["changed_count"] for item in raw_results),
        total_still_invalid=sum(item["still_invalid"] for item in raw_results),
        rows_removed=rows_removed,
        added_columns=[item["flag_column"] for item in raw_results if item["flag_column"]],
        columns=[TextQualityCorrectionResultOut(**item) for item in raw_results],
        profile=[TextQualityProfileItemOut(**item) for item in next_profile],
    )


@router.get(
    "/dataset/regularity-profile",
    response_model=DatasetRegularityProfileResponse,
)
def get_dataset_regularity_profile(request: Request, response: Response):
    """Единый профиль временной оси, дублей, сортировки и разрывов."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    # PROGR-24-ORIGIN-A: гейт качества -- по канонической области.
    # Производные колонки не участвуют в автодетекции оси/сущности.
    rules, rule_sources = _session_validation_rules(session)
    profile = profile_regularity(
        scope_frame(session.dataframe, canonical_columns(session)), rules
    )
    return DatasetRegularityProfileResponse(
        rule_source=(
            rule_sources.get("regularity", "not_applicable")
            if profile["applicable"] else "not_applicable"
        ),
        profile=RegularityProfileOut(**profile),
    )


@router.post(
    "/dataset/regularity-corrections",
    response_model=DatasetRegularityCorrectionResponse,
)
def correct_dataset_regularity(
    payload: DatasetRegularityCorrectionRequest,
    request: Request,
    response: Response,
):
    """Preview/apply исправления временной сетки без скрытой деградации."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, _rule_sources = _session_validation_rules(session)
    before_columns = list(session.dataframe.columns)
    try:
        corrected_df, summary = preview_regularity_correction(
            session.dataframe, rules, payload.strategy, payload.frequency
        )
    except (ValueError, TypeError) as ex:
        raise HTTPException(status_code=422, detail=str(ex)) from ex

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(corrected_df, reason="validation:regularity_corrections")
        # PROGR-24-ORIGIN-A: ресемплинг может добавлять производные колонки
        # временной сетки -- регистрируем разностью списков (no-op без новых).
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="validation",
            source=f"regularity_correction:{payload.strategy}",
        )
        if session.dataset is not None:
            session.dataset.rows = len(corrected_df)
            session.dataset.columns = len(corrected_df.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт применённого преобразования --
        # в durable-слой (ресемплинг временной сетки -- часть D04)
        _promotion.notify_corrections_applied(
            request, session,
            node_id="regularity",
            operation="regularity_corrections",
            corrected_dataframe=corrected_df,
            recipe={
                "strategy": payload.strategy,
                "frequency": getattr(payload, "frequency", None),
            },
            reason="validation:regularity_corrections",
        )

    return DatasetRegularityCorrectionResponse(applied=payload.apply, **summary)


@router.get(
    "/dataset/preprocessing/regularity-profile",
    response_model=DatasetPreprocessingRegularityProfileResponse,
)
def get_dataset_preprocessing_regularity_profile(request: Request, response: Response):
    """Остановка «Регулярность» модуля «Предобработка» -- переиспользует
    profile_regularity (validation/regularity.py) БЕЗ per-колоночных
    правил «Валидации» (rules=None): применимость и обнаружение здесь
    безусловны, как и у «Пропусков»/«Выбросов» -- автодетекция колонки
    даты/сущности, а не настроенное аналитиком правило. Путь НЕ совпадает
    с /dataset/regularity-profile (это отдельный, ранее реализованный
    Validation-check с DQ Score и своими режимами) -- тот же профиль,
    другое место в UI и другая система режимов (preprocessing_check_modes)."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    # PROGR-24-ORIGIN-A: каноническая область (см. /dataset/regularity-profile).
    profile = profile_regularity(
        scope_frame(session.dataframe, canonical_columns(session)), rules=None
    )
    mode = _effective_preprocessing_check_modes(session)["regularity"]
    status, status_reason = _preprocessing_regularity_status(
        mode, profile["applicable"], profile["total_violations"]
    )
    payload = DatasetPreprocessingRegularityProfileResponse(
        mode=mode,
        status=status,
        status_reason=status_reason,
        profile=RegularityProfileOut(**profile),
    )
    # PGV-10: freeze профиля регулярности (best-effort, «наука первична»)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("preprocessing.regularity.overview",),
        response=payload.model_dump(mode="json"),
        http_response=response,
    )
    return payload


@router.get(
    "/dataset/preprocessing/regularity-intervals",
    response_model=DatasetRegularityIntervalsResponse,
)
def get_dataset_preprocessing_regularity_intervals(
    request: Request, response: Response, group: Optional[str] = None
):
    """Гистограмма интервалов между наблюдениями -- график «Интервалы»
    Обзора (см. regularity_intervals в validation/regularity.py): та же
    величина, на которой основано обнаружение разрывов (modal ×
    gap_threshold_multiplier), визуализированная напрямую."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    result = regularity_intervals(session.dataframe, rules=None, group=group)
    payload = DatasetRegularityIntervalsResponse(**result)

    _promotion.notify_visual_result(
        request, session, view_ids=("preprocessing.regularity.gap_map",),
        response=payload.model_dump(mode="json"),
        params={**{"group": group}, "preprocessing_source_id": "regularity-intervals"},
        http_response=response,
    )
    return payload


@router.get(
    "/dataset/preprocessing/regularity-timeline",
    response_model=DatasetRegularityTimelineResponse,
)
def get_dataset_preprocessing_regularity_timeline(request: Request, response: Response):
    """Таймлайн событий (разрыв/дубль/нарушение сортировки) вдоль
    временной оси -- график «Таймлайн» Обзора (см. regularity_timeline)."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    result = regularity_timeline(session.dataframe, rules=None)
    payload = DatasetRegularityTimelineResponse(**result)
    # PGV-10: freeze таймлайна событий (mixed-сайт gap_map)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("preprocessing.regularity.gap_map",),
        response=payload.model_dump(mode="json"),
        http_response=response,
    )
    return payload


@router.post(
    "/dataset/preprocessing/regularity-corrections",
    response_model=DatasetRegularityCorrectionResponse,
)
def correct_dataset_preprocessing_regularity(
    payload: DatasetRegularityCorrectionRequest,
    request: Request,
    response: Response,
):
    """Preview/apply для остановки «Регулярность» «Предобработки» --
    переиспользует preview_regularity_correction (apps/api/regularity_correction.py)
    БЕЗ per-колоночных правил «Валидации» (rules=None), тот же контракт
    (preview на копии → confirm → apply → сессия обновляется атомарно),
    что и у /dataset/missing-corrections / /dataset/outlier-corrections."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    before_columns = list(session.dataframe.columns)
    try:
        corrected_df, summary = preview_regularity_correction(
            session.dataframe, rules=None, strategy=payload.strategy, frequency=payload.frequency
        )
    except (ValueError, TypeError) as ex:
        raise HTTPException(status_code=422, detail=str(ex)) from ex

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(corrected_df, reason="preprocessing:regularity_correction")
        # PROGR-24-ORIGIN-A: остановка «Регулярность» «Предобработки».
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="regularity",
            source=f"preprocessing_regularity_correction:{payload.strategy}",
        )
        if session.dataset is not None:
            session.dataset.rows = len(corrected_df)
            session.dataset.columns = len(corrected_df.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт -- в durable-слой («Регулярность»
        # «Предобработки» -- та же цепочка D04)
        _promotion.notify_corrections_applied(
            request, session,
            node_id="regularity",
            operation="preprocessing_regularity_corrections",
            corrected_dataframe=corrected_df,
            recipe={
                "strategy": payload.strategy,
                "frequency": getattr(payload, "frequency", None),
            },
            reason="preprocessing:regularity_correction",
        )

    return DatasetRegularityCorrectionResponse(applied=payload.apply, **summary)


@router.get(
    "/dataset/preprocessing/decomposition-profile",
    response_model=DatasetPreprocessingDecompositionProfileResponse,
)
def get_dataset_preprocessing_decomposition_profile(
    column: str,
    request: Request,
    response: Response,
    period: Optional[int] = Query(None, ge=2),
    robust: bool = True,
    detail_level: str = Query(
        "compact", pattern="^(compact|expanded)$",
        description="Потолок точек отображения STL (Task 97.3, spec §6.2); расчёт всегда по полному ряду",
    ),
):
    """Диагностика остановки «Декомпозиция ряда».

    Вычисляет STL по выбранному числовому target после строгих гейтов
    полноты, уникальности дат и регулярности. Псевдо-«цикл» старого
    upload-виджета намеренно не возвращается: STL определяет только
    trend/seasonal/resid.
    """
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая")

    profile = build_preprocessing_decomposition(
        session.dataframe, column=column, period=period, robust=robust,
        detail_level=detail_level,
    )
    mode = _effective_preprocessing_check_modes(session)["decomposition"]
    status, status_reason = _preprocessing_decomposition_status(
        mode, profile["applicable"], len(profile["warnings"]),
    )
    payload = DatasetPreprocessingDecompositionProfileResponse(
        mode=mode, status=status, status_reason=status_reason, profile=profile,
        units=_trusted_units_out(session, column),  # SVIS-06: STL аддитивен
    )
    # PGV-10: freeze STL-диагностики (detail_level -- honest truncated)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("preprocessing.decomposition.overview",),
        response=payload.model_dump(mode="json"),
        params={
            "selected_column": column, "period": period,
            "robust": robust, "detail_level": detail_level,
        },
        http_response=response,
    )
    return payload


@router.post(
    "/dataset/preprocessing/decomposition-outputs",
    response_model=DatasetPreprocessingDecompositionResponse,
)
def create_dataset_preprocessing_decomposition_outputs(
    payload: DatasetPreprocessingDecompositionRequest,
    request: Request,
    response: Response,
):
    """Preview/apply добавления компонент и скорректированных рядов.

    Исходная целевая колонка не перезаписывается: это сохраняет
    воспроизводимость и позволяет строить обратное преобразование.
    """
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    before_columns = list(session.dataframe.columns)
    try:
        corrected_df, summary = preview_decomposition_outputs(
            session.dataframe,
            column=payload.column,
            period=payload.period,
            robust=payload.robust,
            outputs=payload.outputs,
        )
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(corrected_df, reason="preprocessing:decomposition")
        # PROGR-24-ORIGIN-A: компоненты STL (trend/seasonal/resid) --
        # производные колонки остановки «Декомпозиция».
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="decomposition",
            source=f"decomposition:{payload.column}:period={payload.period}",
        )
        if session.dataset is not None:
            session.dataset.rows = len(corrected_df)
            session.dataset.columns = len(corrected_df.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт STL-преобразования -- в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="decomposition",
            operation="preprocessing_decomposition",
            corrected_dataframe=corrected_df,
            recipe={
                "column": payload.column,
                "period": payload.period,
                "robust": bool(payload.robust),
                "outputs": list(payload.outputs),
                "output_column": summary.get("output_column"),
            },
            reason="preprocessing:decomposition",
        )
    return DatasetPreprocessingDecompositionResponse(applied=payload.apply, **summary)


@router.get(
    "/dataset/preprocessing/variance-profile",
    response_model=DatasetPreprocessingVarianceProfileResponse,
)
def get_dataset_preprocessing_variance_profile(
    column: str,
    request: Request,
    response: Response,
    method: str = "auto",
    lambda_value: Optional[float] = Query(None, ge=-5, le=5),
):
    """Профиль уровня–масштаба и preview выбранной power-трансформации."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая")
    if method not in {"auto", "box_cox", "yeo_johnson", "log", "log1p", "sqrt"}:
        raise HTTPException(status_code=422, detail=f"Неподдерживаемый метод стабилизации: {method}")

    profile = build_variance_profile(
        session.dataframe, column=column, method=method, lambda_value=lambda_value,
    )
    mode = _effective_preprocessing_check_modes(session)["variance_stab"]
    status, status_reason = _preprocessing_variance_status(
        mode, profile["applicable"], profile["needs_stabilization"],
    )
    selected_method = profile.get("selected_method")  # SVIS-06: факт метода
    payload = DatasetPreprocessingVarianceProfileResponse(
        mode=mode, status=status, status_reason=status_reason, profile=profile,
        units=_trusted_units_out(session, column),  # SVIS-06
        transformed_units=(
            UnitDeclaration(**transformed_units_decl(selected_method))
            if selected_method is not None
            else None
        ),
    )
    # PGV-10: freeze пяти субвидов Обзора стабилизации дисперсии
    _promotion.notify_visual_result(
        request, session,
        view_ids=(
            "preprocessing.variance_stab.series",
            "preprocessing.variance_stab.rolling",
            "preprocessing.variance_stab.methods",
            "preprocessing.variance_stab.distribution",
            "preprocessing.variance_stab.diagnostics",
        ),
        response=payload.model_dump(mode="json"),
        params={
            "selected_column": column, "selected_method": method,
            "lambda_value": lambda_value,
        },
        http_response=response,
    )
    return payload


@router.post(
    "/dataset/preprocessing/variance-transformations",
    response_model=DatasetPreprocessingVarianceResponse,
)
def create_dataset_preprocessing_variance_transformation(
    payload: DatasetPreprocessingVarianceRequest,
    request: Request,
    response: Response,
):
    """Preview/apply без перезаписи target; apply сохраняет inverse metadata."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    before_columns = list(session.dataframe.columns)
    try:
        corrected_df, summary = preview_variance_transformation(
            session.dataframe, payload.column, payload.method, payload.lambda_value,
        )
    except (ValueError, TypeError, FloatingPointError, OverflowError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(corrected_df, reason="preprocessing:variance_transformation")
        # PROGR-24-ORIGIN-A: преобразованный ряд (log/Box-Cox/...) --
        # производная колонка остановки «Стабилизация дисперсии».
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="variance_stab",
            source=f"variance:{payload.method}:{payload.column}",
        )
        session.preprocessing_transformations[summary["output_column"]] = dict(summary["metadata"])
        if session.dataset is not None:
            session.dataset.rows = len(corrected_df)
            session.dataset.columns = len(corrected_df.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт стабилизации дисперсии -- в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="variance_stab",
            operation="preprocessing_variance",
            corrected_dataframe=corrected_df,
            recipe={
                "method": payload.method,
                "lambda_value": payload.lambda_value,
                "column": payload.column,
                "output_column": summary.get("output_column"),
            },
            reason="preprocessing:variance_transformation",
        )
    return DatasetPreprocessingVarianceResponse(applied=payload.apply, **summary)


@router.get(
    "/dataset/preprocessing/smoothing-profile",
    response_model=DatasetPreprocessingSmoothingProfileResponse,
)
def get_dataset_preprocessing_smoothing_profile(
    column: str,
    request: Request,
    response: Response,
    method: str = "auto",
    window: int = Query(7, ge=3, le=501),
    span: int = Query(7, ge=2, le=501),
    frac: float = Query(0.2, gt=0, le=1),
    polyorder: int = Query(2, ge=1, le=10),
):
    """Профиль высокочастотной мощности и сравнение фильтров.

    Auto выбирает EMA как безопасный каузальный baseline. Ранжирование
    по полному ряду не объявляется оптимизацией прогнозной точности.
    """
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая")
    if method not in {"auto", "sma", "ema", "wma", "median", "savgol", "lowess"}:
        raise HTTPException(status_code=422, detail=f"Неподдерживаемый метод сглаживания: {method}")

    profile = build_smoothing_profile(
        session.dataframe,
        column=column,
        method=method,
        window=window,
        span=span,
        frac=frac,
        polyorder=polyorder,
    )
    mode = _effective_preprocessing_check_modes(session)["smoothing"]
    status, status_reason = _preprocessing_smoothing_status(
        mode, profile["applicable"], profile["needs_smoothing"],
    )
    smoothing_facts = frequency_axis_facts(  # SVIS-06: факт шага
        profile.get("frequency"), profile.get("order_source", "time_column")
    )
    payload = DatasetPreprocessingSmoothingProfileResponse(
        mode=mode, status=status, status_reason=status_reason, profile=profile,
        units=_trusted_units_out(session, column),  # SVIS-06
        frequency_units=UnitDeclaration(**smoothing_facts["frequency_units"]),
        period_units=UnitDeclaration(**smoothing_facts["period_units"]),
    )
    # PGV-03: freeze профиля сглаживания (best-effort)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("preprocessing.smoothing.overview",),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column, "method": method, "window": window},
        http_response=response,
    )
    return payload


@router.post(
    "/dataset/preprocessing/smoothing-transformations",
    response_model=DatasetPreprocessingSmoothingResponse,
)
def create_dataset_preprocessing_smoothing_transformation(
    payload: DatasetPreprocessingSmoothingRequest,
    request: Request,
    response: Response,
):
    """Preview/apply новой колонки; target не перезаписывается.

    LOWESS/Savitzky–Golay требуют отдельного подтверждения некаузального
    offline-режима. Метаданные остаются в AnalysisSession.
    """
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    before_columns = list(session.dataframe.columns)
    try:
        corrected_df, summary = preview_smoothing_transformation(
            session.dataframe,
            payload.column,
            payload.method,
            window=payload.window,
            span=payload.span,
            frac=payload.frac,
            polyorder=payload.polyorder,
            confirm_non_causal=payload.confirm_non_causal,
        )
    except (ValueError, TypeError, FloatingPointError, OverflowError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(corrected_df, reason="preprocessing:smoothing")
        # PROGR-24-ORIGIN-A: сглаженный ряд -- производная колонка
        # остановки «Сглаживание».
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="smoothing",
            source=f"smoothing:{payload.method}:{payload.column}",
        )
        session.preprocessing_transformations[summary["output_column"]] = dict(summary["metadata"])
        if session.dataset is not None:
            session.dataset.rows = len(corrected_df)
            session.dataset.columns = len(corrected_df.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт сглаживания -- в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="smoothing",
            operation="preprocessing_smoothing",
            corrected_dataframe=corrected_df,
            recipe={
                "method": payload.method,
                "column": payload.column,
                "window": payload.window,
                "span": payload.span,
                "frac": payload.frac,
                "polyorder": payload.polyorder,
                "confirm_non_causal": bool(payload.confirm_non_causal),
                "output_column": summary.get("output_column"),
            },
            reason="preprocessing:smoothing",
        )
    return DatasetPreprocessingSmoothingResponse(applied=payload.apply, **summary)


@router.get(
    "/dataset/preprocessing/stationarity-profile",
    response_model=DatasetPreprocessingStationarityProfileResponse,
)
def get_dataset_preprocessing_stationarity_profile(
    column: str,
    request: Request,
    response: Response,
    method: str = "auto",
    alpha: float = Query(0.05, ge=0.01, le=0.10),
    seasonal_period: int = Query(12, ge=2, le=10000),
    rolling_window: int = Query(12, ge=3, le=500),
):
    """ADF/KPSS-консенсус и сравнение минимальных преобразований."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая")
    allowed = {
        "auto", "linear_detrend", "first_difference", "second_difference",
        "seasonal_difference", "combined_difference", "log_difference",
    }
    if method not in allowed:
        raise HTTPException(status_code=422, detail=f"Неподдерживаемый метод обеспечения стационарности: {method}")
    profile = build_stationarity_profile(
        session.dataframe, column, method, alpha=alpha,
        seasonal_period=seasonal_period, rolling_window=rolling_window,
    )
    mode = _effective_preprocessing_check_modes(session)["stationarity"]
    status, status_reason = _preprocessing_stationarity_status(
        mode, profile["applicable"], profile["needs_transformation"],
    )
    payload = DatasetPreprocessingStationarityProfileResponse(
        mode=mode, status=status, status_reason=status_reason, profile=profile,
        units=_trusted_units_out(session, column),  # SVIS-06
    )
    # PGV-10: freeze стационарности (mixed: ряд + сравнение тестов)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("preprocessing.stationarity.overview",),
        response=payload.model_dump(mode="json"),
        params={
            "selected_column": column, "alpha": alpha,
            "seasonal_period": seasonal_period,
            "rolling_window": rolling_window,
        },
        http_response=response,
    )
    return payload


@router.post(
    "/dataset/preprocessing/stationarity-transformations",
    response_model=DatasetPreprocessingStationarityResponse,
)
def create_dataset_preprocessing_stationarity_transformation(
    payload: DatasetPreprocessingStationarityRequest,
    request: Request,
    response: Response,
):
    """Preview/apply новой колонки с явной потерей неопределённого префикса."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    before_columns = list(session.dataframe.columns)
    try:
        corrected_df, summary = preview_stationarity_transformation(
            session.dataframe, payload.column, payload.method,
            seasonal_period=payload.seasonal_period,
            confirm_non_causal=payload.confirm_non_causal,
        )
    except (ValueError, TypeError, FloatingPointError, OverflowError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(corrected_df, reason="preprocessing:stationarity_transformation")
        # PROGR-24-ORIGIN-A: разностный/детрендированный ряд -- производная
        # колонка остановки «Стационарность» (ядро класса C5 G345: её
        # всплески больше не возвращаются на остановку «Выбросы»). Раньше
        # регистрация происходила неявно через preprocessing_transformations,
        # который не участвовал в области профилей.
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="stationarity",
            source=f"stationarity:{payload.method}:{payload.column}",
        )
        session.preprocessing_transformations[summary["output_column"]] = dict(summary["metadata"])
        if session.dataset is not None:
            session.dataset.rows = len(corrected_df)
            session.dataset.columns = len(corrected_df.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт приведения к стационарности --
        # в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="stationarity",
            operation="preprocessing_stationarity",
            corrected_dataframe=corrected_df,
            recipe={
                "method": payload.method,
                "column": payload.column,
                "seasonal_period": payload.seasonal_period,
                "confirm_non_causal": bool(payload.confirm_non_causal),
                "output_column": summary.get("output_column"),
            },
            reason="preprocessing:stationarity_transformation",
        )
    return DatasetPreprocessingStationarityResponse(applied=payload.apply, **summary)


@router.get(
    "/dataset/preprocessing/spectral-profile",
    response_model=DatasetPreprocessingSpectralProfileResponse,
)
def get_dataset_preprocessing_spectral_profile(
    column: str,
    request: Request,
    response: Response,
    min_cycles: int = Query(3, ge=2, le=10),
    max_candidates: int = Query(6, ge=1, le=10),
    welch_segment_length: Optional[int] = Query(None, ge=8, le=4096),
    wavelet_scales: int = Query(24, ge=8, le=64),
    detail_level: str = Query(
        "compact", pattern="^(compact|expanded)$",
        description="Потолок оси времени CWT-скалограммы (Task 97.3, spec §6.2); расчёт не меняется",
    ),
):
    """Глобальный FFT/periodogram, робастный Welch и CWT во времени."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая")
    try:
        profile = build_preprocessing_spectral_profile(
            session.dataframe,
            column,
            min_cycles=min_cycles,
            max_candidates=max_candidates,
            welch_segment_length=welch_segment_length,
            wavelet_scales=wavelet_scales,
            saved_selection=session.preprocessing_spectral_selection,
            detail_level=detail_level,
        )
    except (ValueError, TypeError, FloatingPointError, OverflowError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    mode = _effective_preprocessing_check_modes(session)["spectral"]
    status, status_reason = _preprocessing_spectral_status(mode, profile["applicable"])
    spectral_facts = frequency_axis_facts(  # SVIS-06: факт шага
        profile.get("frequency"), profile.get("order_source", "time_column")
    )
    payload = DatasetPreprocessingSpectralProfileResponse(
        mode=mode, status=status, status_reason=status_reason, profile=profile,
        units=_trusted_units_out(session, column),  # SVIS-06
        frequency_units=UnitDeclaration(**spectral_facts["frequency_units"]),
        period_units=UnitDeclaration(**spectral_facts["period_units"]),
    )
    # PGV-10: freeze спектрального профиля (mixed: PSD + диапазоны)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("preprocessing.spectral.periodogram",),
        response=payload.model_dump(mode="json"),
        params={
            "selected_column": column, "detail_level": detail_level,
            "min_cycles": min_cycles, "max_candidates": max_candidates,
        },
        http_response=response,
    )
    return payload


@router.post(
    "/dataset/preprocessing/spectral-selections",
    response_model=DatasetPreprocessingSpectralSelectionResponse,
)
def save_dataset_preprocessing_spectral_selection(
    payload: DatasetPreprocessingSpectralSelectionRequest,
    request: Request,
    response: Response,
):
    """Preview/apply списка периодов без изменения строк или колонок."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if payload.column not in session.dataframe.columns:
        raise HTTPException(status_code=422, detail=f"Колонка '{payload.column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[payload.column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{payload.column}' не числовая")
    try:
        summary = preview_spectral_selection(
            session.dataframe,
            payload.column,
            payload.periods,
            min_cycles=payload.min_cycles,
            max_candidates=payload.max_candidates,
            welch_segment_length=payload.welch_segment_length,
            confirm_unconfirmed=payload.confirm_unconfirmed,
        )
    except (ValueError, TypeError, FloatingPointError, OverflowError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if payload.apply:
        session.preprocessing_spectral_selection = dict(summary["metadata"])
        session.touch()
        store.save(session)
    return DatasetPreprocessingSpectralSelectionResponse(applied=payload.apply, **summary)


@router.get(
    "/dataset/preprocessing/feature-generation-profile",
    response_model=DatasetPreprocessingFeatureGenerationProfileResponse,
)
def get_dataset_preprocessing_feature_generation_profile(
    column: str,
    request: Request,
    response: Response,
):
    """Рекомендации и пять визуальных срезов безопасной матрицы X."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая")
    try:
        profile = build_feature_generation_profile(
            session.dataframe,
            column,
            spectral_selection=session.preprocessing_spectral_selection,
            saved_generation=session.preprocessing_feature_generation,
        )
    except (ValueError, TypeError, FloatingPointError, OverflowError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    mode = _effective_preprocessing_check_modes(session)["feature_eng"]
    status, status_reason = _preprocessing_feature_generation_status(
        mode, profile["applicable"], profile["generated"],
    )
    payload = DatasetPreprocessingFeatureGenerationProfileResponse(
        mode=mode, status=status, status_reason=status_reason, profile=profile,
        units=_trusted_units_out(session, column),  # SVIS-06
    )
    # PGV-10: freeze генерации признаков (mixed: превью + каталог)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("preprocessing.feature_eng.overview",),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column},
        http_response=response,
    )
    return payload


@router.post(
    "/dataset/preprocessing/feature-generations",
    response_model=DatasetPreprocessingFeatureGenerationResponse,
)
def create_dataset_preprocessing_feature_generation(
    payload: DatasetPreprocessingFeatureGenerationRequest,
    request: Request,
    response: Response,
):
    """Preview/apply каузальных признаков; apply атомарно меняет DataFrame."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if payload.column not in session.dataframe.columns:
        raise HTTPException(status_code=422, detail=f"Колонка '{payload.column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[payload.column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{payload.column}' не числовая")
    before_columns = list(session.dataframe.columns)
    try:
        featured_df, summary = preview_feature_generation(
            session.dataframe,
            payload.column,
            lags=payload.lags,
            rolling_windows=payload.rolling_windows,
            rolling_statistics=payload.rolling_statistics,
            difference_lags=payload.difference_lags,
            calendar_features=payload.calendar_features,
            fourier_periods=payload.fourier_periods,
            fourier_harmonics=payload.fourier_harmonics,
            include_time_index=payload.include_time_index,
            drop_warmup_rows=payload.drop_warmup_rows,
        )
    except (ValueError, TypeError, FloatingPointError, OverflowError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(featured_df, reason="preprocessing:feature_generation")
        # PROGR-24-ORIGIN-A: лаги/rolling/Fourier/calendar -- производные
        # колонки остановки «Генерация признаков» (там их законное место,
        # спека §«Что нужно решить» п.2; в гейты качества они не возвращаются).
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="feature_eng",
            source=f"feature_generation:{payload.column}",
        )
        session.preprocessing_feature_generation = dict(summary["metadata"])
        if session.dataset is not None:
            session.dataset.rows = len(featured_df)
            session.dataset.columns = len(featured_df.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт генерации признаков -- в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="feature_eng",
            operation="preprocessing_feature_generation",
            corrected_dataframe=featured_df,
            recipe={
                "column": payload.column,
                "lags": list(payload.lags or []),
                "rolling_windows": list(payload.rolling_windows or []),
                "rolling_statistics": list(payload.rolling_statistics or []),
                "difference_lags": list(payload.difference_lags or []),
                "calendar_features": list(payload.calendar_features or []),
                "fourier_periods": list(payload.fourier_periods or []),
                "fourier_harmonics": payload.fourier_harmonics,
                "include_time_index": bool(payload.include_time_index),
                "drop_warmup_rows": bool(payload.drop_warmup_rows),
            },
            reason="preprocessing:feature_generation",
        )
    return DatasetPreprocessingFeatureGenerationResponse(applied=payload.apply, **summary)


@router.get(
    "/dataset/preprocessing/scaling-profile",
    response_model=DatasetPreprocessingScalingProfileResponse,
)
def get_dataset_preprocessing_scaling_profile(
    column: str,
    request: Request,
    response: Response,
):
    """Матрица масштабов и preview рекомендуемого fold-safe рецепта."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if column not in session.dataframe.columns:
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' отсутствует в датасете")
    if not pd.api.types.is_numeric_dtype(session.dataframe[column]):
        raise HTTPException(status_code=422, detail=f"Колонка '{column}' не числовая")
    try:
        profile = build_scaling_profile(
            session.dataframe,
            column,
            feature_generation=session.preprocessing_feature_generation,
            saved_recipe=session.preprocessing_scaling_recipe,
        )
    except (ValueError, TypeError, FloatingPointError, OverflowError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    mode = _effective_preprocessing_check_modes(session)["scaling"]
    status, status_reason = _preprocessing_scaling_status(
        mode, profile["applicable"], profile["configured"],
    )
    recommended_method = profile.get("recommended_method")  # SVIS-06: факт метода
    payload = DatasetPreprocessingScalingProfileResponse(
        mode=mode, status=status, status_reason=status_reason, profile=profile,
        units=_trusted_units_out(session, column),  # SVIS-06
        transformed_units=(
            UnitDeclaration(**scaled_units_decl(recommended_method))
            if recommended_method is not None
            else None
        ),
    )
    # PGV-10: freeze масштабирования (mixed: превью + сравнение масштабов)
    _promotion.notify_visual_result(
        request, session,
        view_ids=("preprocessing.scaling.overview",),
        response=payload.model_dump(mode="json"),
        params={"selected_column": column},
        http_response=response,
    )
    return payload


@router.post(
    "/dataset/preprocessing/scaling-recipes",
    response_model=DatasetPreprocessingScalingRecipeResponse,
)
def create_dataset_preprocessing_scaling_recipe(
    payload: DatasetPreprocessingScalingRecipeRequest,
    request: Request,
    response: Response,
):
    """Preview/apply рецепта; DataFrame намеренно не материализуется."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if payload.target_column not in session.dataframe.columns:
        raise HTTPException(status_code=422, detail=f"Колонка '{payload.target_column}' отсутствует в датасете")
    try:
        summary = preview_scaling_recipe(
            session.dataframe,
            payload.target_column,
            columns=payload.columns,
            method=payload.method,
            feature_range=payload.feature_range,
            quantile_range=payload.quantile_range,
            output_distribution=payload.output_distribution,
            n_quantiles=payload.n_quantiles,
            confirm_nonlinear=payload.confirm_nonlinear,
        )
    except (ValueError, TypeError, FloatingPointError, OverflowError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if payload.apply:
        session.preprocessing_scaling_recipe = dict(summary["recipe"])
        session.touch()
        store.save(session)
    return DatasetPreprocessingScalingRecipeResponse(applied=payload.apply, **summary)


@router.get(
    "/dataset/sufficiency-profile",
    response_model=DatasetSufficiencyProfileResponse,
)
def get_dataset_sufficiency_profile(request: Request, response: Response):
    """Профиль применимости классов моделей по длине валидного ряда."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, rule_sources = _session_validation_rules(session)
    profile = profile_sufficiency(
        session.dataframe, rules, target_column=session.target_column,
    )
    active_plan = (
        session.sufficiency_plan
        if _sufficiency_plan_is_current(session.sufficiency_plan, profile, session.dataframe)
        else {}
    )
    return DatasetSufficiencyProfileResponse(
        rule_source=(
            rule_sources.get("sufficiency", "not_applicable")
            if profile["applicable"] else "not_applicable"
        ),
        plan=active_plan,
        profile=SufficiencyProfileOut(**profile),
    )


@router.post(
    "/dataset/sufficiency-plan",
    response_model=DatasetSufficiencyPlanResponse,
)
def save_dataset_sufficiency_plan(
    payload: DatasetSufficiencyPlanRequest,
    request: Request,
    response: Response,
):
    """Предпросмотр или сохранение решения без генерации ложных данных."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, _rule_sources = _session_validation_rules(session)
    before_columns = list(session.dataframe.columns)
    try:
        corrected_df, summary = preview_sufficiency_plan(
            session.dataframe,
            rules,
            payload.strategy,
            target_column=session.target_column,
        )
    except (ValueError, TypeError) as ex:
        raise HTTPException(status_code=422, detail=str(ex)) from ex

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(corrected_df, reason="validation:sufficiency_plan")
        # PROGR-24-ORIGIN-A: план достаточности (ограничение/маркировка)
        # может материализовать флаг-колонки -- регистрируем разностью.
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="validation",
            source=f"sufficiency_plan:{payload.strategy}",
        )
        if session.dataset is not None:
            session.dataset.rows = len(corrected_df)
            session.dataset.columns = len(corrected_df.columns)
        profile = summary["profile"]
        session.sufficiency_plan = {
            "strategy": payload.strategy,
            "target_column": profile.get("target_column"),
            "date_column": profile.get("date_column"),
            "entity_column": profile.get("entity_column"),
            "thresholds": profile.get("thresholds", []),
            "seasonal_period": profile.get("seasonal_period"),
            "eligible_groups": [
                item["group"] for item in profile.get("groups", []) if item["failed_checks"] == 0
            ],
            "insufficient_groups": [
                item["group"] for item in profile.get("groups", []) if item["failed_checks"] > 0
            ],
            "capabilities": [
                {
                    "group": item["group"],
                    "available": item["available_capabilities"],
                    "unavailable": item["unavailable_capabilities"],
                }
                for item in profile.get("groups", [])
            ],
        }
        session.touch()
        store.save(session)

    return DatasetSufficiencyPlanResponse(applied=payload.apply, **summary)


@router.get("/dataset/consistency-profile", response_model=DatasetConsistencyProfileResponse)
def get_dataset_consistency_profile(request: Request, response: Response):
    """Профиль хронологических и предметных правил активной сессии."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, rule_sources = _session_validation_rules(session)
    profile = profile_consistency(session.dataframe, rules)
    applicable = [item for item in profile if item["applicable"]]
    return DatasetConsistencyProfileResponse(
        rule_source=(
            rule_sources.get("consistency", "not_applicable")
            if applicable else "not_applicable"
        ),
        rules=[ConsistencyProfileItemOut(**item) for item in profile],
    )


@router.post(
    "/dataset/consistency-corrections",
    response_model=DatasetConsistencyCorrectionResponse,
)
def correct_dataset_consistency(
    payload: DatasetConsistencyCorrectionRequest,
    request: Request,
    response: Response,
):
    """Preview/apply безопасных стратегий логики и хронологии."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, _rule_sources = _session_validation_rules(session)
    before_columns = list(session.dataframe.columns)
    try:
        corrected_df, raw_results, rows_removed = preview_consistency_corrections(
            session.dataframe, rules, payload.rule_indices, payload.strategy
        )
        next_profile = profile_consistency(corrected_df, rules)
    except (ValueError, TypeError) as ex:
        raise HTTPException(status_code=422, detail=str(ex)) from ex

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(corrected_df, reason="validation:consistency_corrections")
        # PROGR-24-ORIGIN-A: флаг-колонки правил консистентности -- производные.
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="validation",
            source=f"consistency_correction:{payload.strategy}",
        )
        if session.dataset is not None:
            session.dataset.rows = len(corrected_df)
            session.dataset.columns = len(corrected_df.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт применённой коррекции -- в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="consistency",
            operation="consistency_corrections",
            corrected_dataframe=corrected_df,
            recipe={
                "strategy": payload.strategy,
                "rule_indices": list(payload.rule_indices),
                "total_changed": sum(item["changed_count"] for item in raw_results),
                "rows_removed": rows_removed,
            },
            reason="validation:consistency_corrections",
        )

    return DatasetConsistencyCorrectionResponse(
        applied=payload.apply,
        strategy=payload.strategy,
        total_violations=sum(item["invalid_count"] for item in raw_results),
        total_changed=sum(item["changed_count"] for item in raw_results),
        total_still_invalid=sum(item["still_invalid"] for item in raw_results),
        rows_removed=rows_removed,
        added_columns=[item["flag_column"] for item in raw_results if item["flag_column"]],
        rules=[ConsistencyCorrectionResultOut(**item) for item in raw_results],
        profile=[ConsistencyProfileItemOut(**item) for item in next_profile],
    )


@router.get("/dataset/uniqueness-profile", response_model=DatasetUniquenessProfileResponse)
def get_dataset_uniqueness_profile(request: Request, response: Response):
    """Ключ, метрики и группы дубликатов активного датасета."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, rule_sources = _session_validation_rules(session)
    profile = profile_uniqueness(session.dataframe, rules)
    return DatasetUniquenessProfileResponse(
        rule_source=(
            rule_sources.get("uniqueness", "not_applicable")
            if profile["applicable"] else "not_applicable"
        ),
        profile=UniquenessProfileOut(**profile),
    )


@router.post(
    "/dataset/uniqueness-corrections",
    response_model=DatasetUniquenessCorrectionResponse,
)
def correct_dataset_uniqueness(
    payload: DatasetUniquenessCorrectionRequest,
    request: Request,
    response: Response,
):
    """Preview/apply стратегий устранения дубликатов из Streamlit."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    rules, _rule_sources = _session_validation_rules(session)
    before_columns = list(session.dataframe.columns)
    try:
        corrected_df, summary = preview_uniqueness_correction(
            session.dataframe, rules, payload.strategy
        )
        next_profile = profile_uniqueness(corrected_df, rules)
    except (ValueError, TypeError) as ex:
        raise HTTPException(status_code=422, detail=str(ex)) from ex

    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(corrected_df, reason="validation:uniqueness_corrections")
        # PROGR-24-ORIGIN-A: флаг-колонка дубликатов -- производная.
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="validation",
            source=f"uniqueness_correction:{payload.strategy}",
        )
        if session.dataset is not None:
            session.dataset.rows = len(corrected_df)
            session.dataset.columns = len(corrected_df.columns)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт применённой коррекции -- в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="uniqueness",
            operation="uniqueness_corrections",
            corrected_dataframe=corrected_df,
            recipe={
                "strategy": payload.strategy,
                "summary": {
                    key: summary[key]
                    for key in sorted(summary)
                    if isinstance(summary.get(key), (int, float, str, bool)) or summary.get(key) is None
                },
            },
            reason="validation:uniqueness_corrections",
        )

    return DatasetUniquenessCorrectionResponse(
        applied=payload.apply,
        strategy=payload.strategy,
        profile=UniquenessProfileOut(**next_profile),
        **summary,
    )


@router.put("/dataset/validation-rules", response_model=DatasetValidationRulesResponse)
def save_dataset_validation_rules(
    payload: DatasetValidationRulesRequest,
    request: Request,
    response: Response,
):
    """Сохраняет выбор правил только в текущей AnalysisSession."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    allowed_sections = {
        "schema", "formats", "ranges", "consistency", "uniqueness",
        "inclusion", "referential", "text_quality", "regularity", "sufficiency",
    }
    unknown = sorted(set(payload.overrides) - allowed_sections)
    if unknown:
        raise HTTPException(status_code=422, detail=f"Неизвестные разделы правил: {', '.join(unknown)}")

    list_sections = {"ranges", "consistency", "referential"}
    dict_sections = allowed_sections - list_sections
    malformed = [
        section for section, value in payload.overrides.items()
        if (section in list_sections and not isinstance(value, list))
        or (section in dict_sections and not isinstance(value, dict))
        or (section in list_sections and any(not isinstance(item, dict) for item in value))
    ]
    if malformed:
        raise HTTPException(
            status_code=422,
            detail=f"Некорректная структура разделов правил: {', '.join(sorted(malformed))}",
        )

    # Пустой раздел не считается переопределением: иначе, например,
    # ranges=[] маскировал бы шаблон и одновременно ошибочно помечал
    # сводный источник как session.
    normalized_overrides = {
        section: value for section, value in payload.overrides.items() if value
    }

    for index, rule in enumerate(normalized_overrides.get("ranges", []), start=1):
        keywords = rule.get("keywords")
        min_value = rule.get("min")
        max_value = rule.get("max")
        if not isinstance(keywords, list) or not keywords or any(
            not isinstance(keyword, str) or not keyword.strip() for keyword in keywords
        ):
            raise HTTPException(
                status_code=422,
                detail=f"Для правила диапазона {index} задайте хотя бы одно ключевое слово",
            )
        for label, value in (("минимум", min_value), ("максимум", max_value)):
            if value is not None and (
                not isinstance(value, (int, float)) or isinstance(value, bool)
            ):
                raise HTTPException(
                    status_code=422,
                    detail=f"{label.capitalize()} правила диапазона {index} должен быть числом",
                )
        if min_value is None and max_value is None:
            raise HTTPException(
                status_code=422,
                detail=f"Для правила диапазона {index} задайте минимум или максимум",
            )
        if min_value is not None and max_value is not None and min_value > max_value:
            raise HTTPException(
                status_code=422,
                detail=f"В правиле диапазона {index} минимум не может превышать максимум",
            )

    allowed_consistency_types = {"chronology", "comparison"}
    allowed_comparison_operators = {"<", "<=", ">", ">=", "==", "!="}
    for index, rule in enumerate(normalized_overrides.get("consistency", []), start=1):
        name = rule.get("name")
        rule_type = rule.get("type")
        columns = rule.get("columns")
        if not isinstance(name, str) or not name.strip():
            raise HTTPException(
                status_code=422,
                detail=f"Для правила логики {index} задайте название",
            )
        if rule_type not in allowed_consistency_types:
            raise HTTPException(
                status_code=422,
                detail=f"Тип правила логики {index} не поддерживается",
            )
        expected_columns = 1 if rule_type == "chronology" else 2
        if not isinstance(columns, list) or len(columns) != expected_columns or any(
            not isinstance(column, str) or not column.strip() for column in columns
        ):
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Для правила логики {index} задайте "
                    f"{expected_columns} {'колонку' if expected_columns == 1 else 'колонки'}"
                ),
            )
        missing_columns = [column for column in columns if column not in session.dataframe.columns]
        group_column = rule.get("group_column")
        if group_column is not None:
            if rule_type != "chronology" or not isinstance(group_column, str) or not group_column.strip():
                raise HTTPException(
                    status_code=422,
                    detail=f"Некорректная группирующая колонка правила логики {index}",
                )
            if group_column not in session.dataframe.columns:
                missing_columns.append(group_column)
        if missing_columns:
            raise HTTPException(
                status_code=422,
                detail=f"Колонка '{missing_columns[0]}' отсутствует в датасете",
            )
        if rule_type == "comparison" and rule.get("operator") not in allowed_comparison_operators:
            raise HTTPException(
                status_code=422,
                detail=f"Задайте допустимый оператор правила логики {index}",
            )

    uniqueness = normalized_overrides.get("uniqueness")
    if uniqueness is not None:
        key_columns = uniqueness.get("composite_key")
        if not isinstance(key_columns, list) or any(
            not isinstance(column, str) or not column.strip() for column in key_columns
        ):
            raise HTTPException(
                status_code=422,
                detail="Колонки составного ключа должны быть непустыми строками",
            )
        if len(key_columns) != len(set(key_columns)):
            raise HTTPException(
                status_code=422,
                detail="Колонки составного ключа не могут повторяться",
            )
        missing_columns = [column for column in key_columns if column not in session.dataframe.columns]
        if missing_columns:
            raise HTTPException(
                status_code=422,
                detail=f"Колонка '{missing_columns[0]}' отсутствует в датасете",
            )

    referential_columns: list[str] = []
    for index, rule in enumerate(normalized_overrides.get("referential", []), start=1):
        name = rule.get("name")
        child_column = rule.get("child_column") or rule.get("column")
        allowed_values = rule.get("allowed_values")
        if not isinstance(name, str) or not name.strip():
            raise HTTPException(
                status_code=422,
                detail=f"Для правила ссылочной целостности {index} задайте название",
            )
        if not isinstance(child_column, str) or not child_column.strip():
            raise HTTPException(
                status_code=422,
                detail=f"Для правила ссылочной целостности {index} задайте дочернюю колонку",
            )
        if child_column not in session.dataframe.columns:
            raise HTTPException(
                status_code=422,
                detail=f"Колонка '{child_column}' отсутствует в датасете",
            )
        if child_column in referential_columns:
            raise HTTPException(
                status_code=422,
                detail=f"Для колонки '{child_column}' уже задано правило ссылочной целостности",
            )
        referential_columns.append(child_column)
        if not isinstance(allowed_values, list) or not allowed_values:
            raise HTTPException(
                status_code=422,
                detail=f"Для правила '{name}' задайте непустой список родительских ключей",
            )
        if any(value is None or type(value) not in {str, int, float, bool} for value in allowed_values):
            raise HTTPException(
                status_code=422,
                detail=f"Справочник правила '{name}' содержит неподдерживаемое значение",
            )
        coerced_values, coerced_default = coerce_inclusion_rule_to_series(
            session.dataframe[child_column], allowed_values, rule.get("default_value")
        )
        if len({(type(value).__name__, str(value)) for value in coerced_values}) != len(coerced_values):
            raise HTTPException(
                status_code=422,
                detail=f"Справочник правила '{name}' содержит повторы",
            )
        if "default_value" in rule and rule["default_value"] is not None:
            if coerced_default not in coerced_values:
                raise HTTPException(
                    status_code=422,
                    detail=f"Значение по умолчанию правила '{name}' должно входить в справочник",
                )

    for column, config in normalized_overrides.get("inclusion", {}).items():
        if column not in session.dataframe.columns:
            raise HTTPException(
                status_code=422,
                detail=f"Колонка '{column}' отсутствует в датасете",
            )
        allowed_values = config.get("allowed_values") if isinstance(config, dict) else config
        if not isinstance(allowed_values, list) or not allowed_values:
            raise HTTPException(
                status_code=422,
                detail=f"Для колонки '{column}' задайте непустой список допустимых значений",
            )
        if any(value is None or type(value) not in {str, int, float, bool} for value in allowed_values):
            raise HTTPException(
                status_code=422,
                detail=f"Допустимый набор колонки '{column}' содержит неподдерживаемое значение",
            )
        if len({(type(value).__name__, str(value)) for value in allowed_values}) != len(allowed_values):
            raise HTTPException(
                status_code=422,
                detail=f"Допустимый набор колонки '{column}' содержит повторы",
            )
        if isinstance(config, dict) and "default_value" in config and config["default_value"] is not None:
            default_value = config["default_value"]
            if not any(type(default_value) is type(value) and default_value == value for value in allowed_values):
                raise HTTPException(
                    status_code=422,
                    detail=f"Значение по умолчанию колонки '{column}' должно входить в допустимый набор",
                )

    # Regex из редактора правил валидируется до изменения сессии. Клиент
    # может выбирать только реальные колонки активного DataFrame.
    for column, config in normalized_overrides.get("formats", {}).items():
        if column not in session.dataframe.columns:
            raise HTTPException(
                status_code=422,
                detail=f"Колонка '{column}' отсутствует в датасете",
            )
        pattern = config.get("pattern") if isinstance(config, dict) else config
        threshold = config.get("threshold", 95) if isinstance(config, dict) else 95
        if not isinstance(pattern, str) or not pattern.strip():
            raise HTTPException(status_code=422, detail=f"Для колонки '{column}' не задан regex")
        try:
            re.compile(pattern)
        except re.error as ex:
            raise HTTPException(
                status_code=422,
                detail=f"Некорректный regex для колонки '{column}': {ex}",
            ) from ex
        if not isinstance(threshold, (int, float)) or isinstance(threshold, bool) or not 0 <= threshold <= 100:
            raise HTTPException(
                status_code=422,
                detail=f"Порог для колонки '{column}' должен быть от 0 до 100",
            )

    regularity = normalized_overrides.get("regularity")
    if regularity is not None:
        allowed_regularity_keys = {
            "date_column", "date_col", "entity_column", "entity_col",
            "frequency", "gap_threshold_multiplier",
        }
        unknown_regularity = sorted(set(regularity) - allowed_regularity_keys)
        if unknown_regularity:
            raise HTTPException(
                status_code=422,
                detail=f"Неизвестные параметры равномерности: {', '.join(unknown_regularity)}",
            )
        date_column = regularity.get("date_column") or regularity.get("date_col")
        entity_column = regularity.get("entity_column") or regularity.get("entity_col")
        for label, column in (("Временная", date_column), ("Группирующая", entity_column)):
            if column is not None and (not isinstance(column, str) or not column.strip()):
                raise HTTPException(status_code=422, detail=f"{label} колонка задана некорректно")
            if column and column not in session.dataframe.columns:
                raise HTTPException(status_code=422, detail=f"Колонка '{column}' отсутствует в датасете")
        if date_column and entity_column and date_column == entity_column:
            raise HTTPException(
                status_code=422,
                detail="Временная и группирующая колонки должны различаться",
            )
        if "frequency" in regularity:
            try:
                normalize_frequency(regularity.get("frequency"))
            except ValueError as ex:
                raise HTTPException(status_code=422, detail=str(ex)) from ex
        multiplier = regularity.get("gap_threshold_multiplier", 1.5)
        if (
            not isinstance(multiplier, (int, float))
            or isinstance(multiplier, bool)
            or multiplier <= 1
        ):
            raise HTTPException(
                status_code=422,
                detail="Множитель порога разрыва должен быть числом больше 1",
            )

    sufficiency = normalized_overrides.get("sufficiency")
    if sufficiency is not None:
        allowed_sufficiency_keys = {
            "date_column", "date_col", "entity_column", "entity_col",
            "target_column", "value_column", "frequency", "seasonal_period",
            *DEFAULT_THRESHOLDS.keys(),
        }
        unknown_sufficiency = sorted(set(sufficiency) - allowed_sufficiency_keys)
        if unknown_sufficiency:
            raise HTTPException(
                status_code=422,
                detail=f"Неизвестные параметры достаточности: {', '.join(unknown_sufficiency)}",
            )
        axes = {
            "Временная": sufficiency.get("date_column") or sufficiency.get("date_col"),
            "Группирующая": sufficiency.get("entity_column") or sufficiency.get("entity_col"),
            "Целевая": sufficiency.get("target_column") or sufficiency.get("value_column"),
        }
        for label, column in axes.items():
            if column is not None and (not isinstance(column, str) or not column.strip()):
                raise HTTPException(status_code=422, detail=f"{label} колонка задана некорректно")
            if column and column not in session.dataframe.columns:
                raise HTTPException(status_code=422, detail=f"Колонка '{column}' отсутствует в датасете")
        selected_axes = [column for column in axes.values() if column]
        if len(selected_axes) != len(set(selected_axes)):
            raise HTTPException(
                status_code=422,
                detail="Временная, группирующая и целевая колонки должны различаться",
            )
        target_column = axes["Целевая"]
        if target_column and not pd.api.types.is_numeric_dtype(session.dataframe[target_column]):
            raise HTTPException(status_code=422, detail="Целевая колонка достаточности должна быть числовой")
        if "frequency" in sufficiency:
            try:
                normalize_frequency(sufficiency.get("frequency"))
            except ValueError as ex:
                raise HTTPException(status_code=422, detail=str(ex)) from ex
        for key in (*DEFAULT_THRESHOLDS.keys(), "seasonal_period"):
            if key not in sufficiency:
                continue
            value = sufficiency[key]
            if not isinstance(value, int) or isinstance(value, bool):
                raise HTTPException(
                    status_code=422,
                    detail=f"Параметр '{key}' должен быть целым положительным числом",
                )
            if value < 1:
                raise HTTPException(
                    status_code=422,
                    detail=f"Параметр '{key}' должен быть положительным",
                )

    text_quality = normalized_overrides.get("text_quality")
    if text_quality is not None:
        min_length = text_quality.get("min_length", 1)
        max_length = text_quality.get("max_length", 500)
        if not isinstance(min_length, int) or isinstance(min_length, bool) or min_length < 0:
            raise HTTPException(
                status_code=422,
                detail="Минимальная длина текста должна быть неотрицательным целым числом",
            )
        if not isinstance(max_length, int) or isinstance(max_length, bool) or max_length < 1:
            raise HTTPException(
                status_code=422,
                detail="Максимальная длина текста должна быть положительным целым числом",
            )
        if min_length > max_length:
            raise HTTPException(
                status_code=422,
                detail="Минимальная длина текста не может превышать максимальную",
            )
        garbage_chars = text_quality.get("garbage_chars", [])
        if not isinstance(garbage_chars, list) or any(not isinstance(value, str) for value in garbage_chars):
            raise HTTPException(
                status_code=422,
                detail="Мусорные маркеры должны быть списком строк",
            )
        allowed_patterns = text_quality.get("allowed_patterns", {})
        if not isinstance(allowed_patterns, dict):
            raise HTTPException(status_code=422, detail="Шаблоны текста должны быть объектом колонка → regex")
        for column, pattern in allowed_patterns.items():
            if column not in session.dataframe.columns:
                raise HTTPException(
                    status_code=422,
                    detail=f"Колонка '{column}' отсутствует в датасете",
                )
            if not isinstance(pattern, str) or not pattern.strip():
                raise HTTPException(status_code=422, detail=f"Для колонки '{column}' не задан regex")
            try:
                re.compile(pattern)
            except re.error as ex:
                raise HTTPException(
                    status_code=422,
                    detail=f"Некорректный regex для колонки '{column}': {ex}",
                ) from ex

    # Вызов resolver одновременно валидирует template_id и структуру,
    # прежде чем состояние сессии будет изменено.
    resolve_validation_rules(
        session.dataframe,
        template_id=payload.template_id,
        session_overrides=normalized_overrides,
        type_schema=session.type_schema,
    )
    session.validation_template_id = payload.template_id
    session.validation_rule_overrides = normalized_overrides
    session.sufficiency_plan = {}
    session.touch()
    store.save(session)
    return DatasetValidationRulesResponse(
        template_id=session.validation_template_id,
        overrides=session.validation_rule_overrides,
    )


@router.put("/dataset/type-schema", response_model=DatasetTypeSchemaResponse)
def save_dataset_type_schema(
    payload: DatasetTypeSchemaRequest,
    request: Request,
    response: Response,
):
    """Сохраняет явно выбранные ожидаемые типы в текущей сессии."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    columns = [item.column for item in payload.columns]
    if len(columns) != len(set(columns)):
        raise HTTPException(status_code=422, detail="Одна колонка не может повторяться в схеме")
    missing = [column for column in columns if column not in session.dataframe.columns]
    if missing:
        raise HTTPException(
            status_code=422,
            detail=f"Колонки отсутствуют в датасете: {', '.join(missing)}",
        )

    session.type_schema = {item.column: item.target_type for item in payload.columns}
    session.touch()
    store.save(session)
    return DatasetTypeSchemaResponse(columns=payload.columns)


@router.post("/dataset/convert-types", response_model=DatasetTypeConversionResponse)
def convert_dataset_types(
    payload: DatasetTypeConversionRequest,
    request: Request,
    response: Response,
):
    """Preview/apply преобразований dtype для активного датасета.

    Preview (apply=False) всегда работает на глубокой копии и не сохраняет
    сессию. Apply транзакционен: при invalid_policy="reject" хотя бы одно
    неприводимое значение отменяет ВСЕ операции; coerce заменяет только
    такие значения на NA/NaT. datetime использует smart_to_datetime из
    app.data.detectors, поэтому числовые годы не превращаются в 1970 год.
    """
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")

    before_columns = list(session.dataframe.columns)
    try:
        converted_df, raw_results = preview_type_conversions(
            session.dataframe,
            [item.model_dump() for item in payload.conversions],
        )
    except ValueError as ex:
        raise HTTPException(status_code=422, detail=str(ex)) from ex

    total_invalid = sum(item["invalid_count"] for item in raw_results)
    if payload.apply and payload.invalid_policy == "reject" and total_invalid > 0:
        failed = [item for item in raw_results if item["invalid_count"] > 0]
        summary = "; ".join(
            f"Колонка '{item['column']}': {item['invalid_count']} значений не удалось преобразовать"
            for item in failed
        )
        raise HTTPException(status_code=422, detail=summary)

    target_column_reset = False
    if payload.apply:
        # AUDIT-C: единая точка замены DataFrame -- ревизия данных
        # повышается ТОЛЬКО при фактическом изменении контента
        # (no-op apply не выдаётся за изменённые данные, план §6 п.2).
        session.set_dataframe(converted_df, reason="validation:convert_types")
        # PROGR-24-ORIGIN-A: конвертация типов меняет dtype на месте,
        # колонок не добавляет -- хелпер сверит списки и будет no-op;
        # вызов оставлен для единообразия единой точки регистрации.
        register_derived_columns(
            session,
            before_columns=before_columns,
            stage="validation",
            source="convert_types",
        )
        session.type_schema.update({
            item.column: item.target_type for item in payload.conversions
        })
        if session.target_column is not None and not pd.api.types.is_numeric_dtype(
            converted_df[session.target_column]
        ):
            # PROGR-AUDIT-H1 (горячая дорожка F02, контракт
            # docs/progress_audit_contract.md §3.1): сброс цели --
            # первоклассный факт ВЫДЕЛЕННЫМ типом target_column_cleared,
            # а не только флаг target_column_reset в payload
            # correction_applied узла data_types (который подсистема
            # цели не читает -- F02/P03: run-метаданные и Наставник
            # утверждали выбор, которого больше нет).
            # Payload §3.1 п.3: {target_column: null, reset_reason,
            # source, before_target}; source="system" -- решение
            # принимается кодом точки (нечисловая колонка не может быть
            # целью), before_target сохраняет прежний выбор для аудита.
            # Двухслойность (канон R3, образец auto_fix_and_seed
            # PROGR-25-C): слой 1 (append_trace_event) + зеркало слоя 2
            # (record_run_event -- общий event_id, run.target_column=None
            # той же точкой); хронология «сброс -> исход коррекции»:
            # correction_applied хука приходит после ответа.
            # Регистрация ТИПА не ждала AUDIT-S (оговорка-разблокировка
            # Донастройки Части 1); событие -- v1-форма (envelope-поля --
            # задачи AUDIT-C/6A/6B/7A, контракт §7 «читатели раньше
            # писателей»).
            before_target = session.target_column
            session.target_column = None
            # PROGR-25-A: источник выбора сбрасывается вместе с целью --
            # иначе устаревший "auto" указывал бы на несуществующий выбор.
            session.target_column_source = None
            session.reset_passports()
            session.sufficiency_plan = {}
            target_column_reset = True
            if session.dataset is not None:
                session.ensure_run_id()
            cleared = make_trace_event(
                "target_column_cleared",
                stage="validation",
                node_id=None,
                run_id=session.run_id,
                actor="system",
                target_column=None,
                reset_reason="type_conversion",
                source="system",
                before_target=before_target,
            )
            # AUDIT-C (контракт §12.7): событие несёт серверный контекст
            # расчёта момента сброса (ensure_run_id выше -- контекст
            # определён; после сброса target-компонент пуст -- честное
            # «цели нет» в компонентах). None -- v1-форма (переход
            # «читатели раньше писателей», контракт §7).
            cleared = stamp_envelope(
                cleared, context_id=session.current_context_id()
            )
            session.append_trace_event(cleared)
            record_run_event(session, cleared)
        session.touch()
        store.save(session)
        # C03: версия данных + рецепт конвертации типов -- в durable-слой
        _promotion.notify_corrections_applied(
            request, session,
            node_id="data_types",
            operation="convert_types",
            corrected_dataframe=converted_df,
            recipe={
                "conversions": [
                    {"column": item.column, "target_type": item.target_type}
                    for item in payload.conversions
                ],
                "invalid_policy": payload.invalid_policy,
                "target_column_reset": target_column_reset,
            },
            reason="validation:convert_types",
        )

    return DatasetTypeConversionResponse(
        applied=payload.apply,
        invalid_policy=payload.invalid_policy,
        total_invalid=total_invalid,
        target_column_reset=target_column_reset,
        columns=[TypeConversionResultOut(**item) for item in raw_results],
        type_profile=[
            ValidationTypeProfileOut(**item.model_dump())
            for item in _compute_column_info(converted_df)
        ],
    )


# ────────────────────────────────────────────────────────────────────
# Phase 0.5: target column (мост Upload → Backtest)
# ────────────────────────────────────────────────────────────────────


# PROGR-25-A: правило исследуемого признака (кандидаты, рекомендация,
# авто-фиксация + посев события) вынесено в ЕДИНУЮ точку --
# apps/api/target_column_rule.py (прецедент column_origin.py,
# PROGR-24-ORIGIN-A). Примитив _get_numeric_columns доступен ниже по
# алиасу-импорту (точки вызова без изменений); _suggest_target_column и
# _DATE_LIKE_KEYWORDS сняты: имя-исключение date-подобных заменено
# факт-вычетами (session.date_column + реестр производных, правка R4
# акта сертификации: канон PROGR-24 -- не по суффиксу).


@router.get("/target-column", response_model=TargetColumnResponse)
def get_target_column(request: Request, response: Response):
    """Получить текущую target_column + список доступных числовых колонок.

    Используется UI для:
      1. Отрисовать селектор с доступными колонками
      2. Подсветить текущий выбор (target_column из сессии)
      3. Решить, показывать ли селектор вообще (has_dataset=False → скрыть)

    Не возвращает 404 при отсутствии датасета -- UI должен уметь
    обрабатывать состояние "датасета нет, выбор невозможен". Возврат
    target_column=None, available_columns=[], has_dataset=False.
    """
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)

    if session.dataframe is None:
        return TargetColumnResponse(
            target_column=None,
            suggested_column=None,
            available_columns=[],
            has_dataset=False,
        )

    numeric_columns = _get_numeric_columns(session.dataframe)
    return TargetColumnResponse(
        target_column=session.target_column,
        target_column_source=session.target_column_source,
        suggested_column=suggest_target_column(session),
        available_columns=numeric_columns,
        has_dataset=True,
    )


@router.post("/target-column", response_model=TargetColumnResponse)
def set_target_column(
    payload: TargetColumnRequest,
    request: Request,
    response: Response,
):
    """Установить выбранную пользователем прогнозируемую колонку.

    Это мост Upload → Backtest: после выбора target_column зеркальный
    эндпоинт /v1/internal/models/backtest будет использовать РЕАЛЬНЫЙ ряд
    из session.dataframe[target_column] вместо синтетического.

    ВАЛИДАЦИЯ:
      1. Датасет должен быть загружен -- иначе 400 (нечего выбирать)
      2. Колонка должна существовать в df -- иначе 404
      3. Колонка должна быть числовой -- иначе 422 (TS-target обязан быть numeric)

    После валидации мутирует session.target_column и ОБЯЗАТЕЛЬНО
    вызывает store.save() (контракт SessionStore, см. session_store.py).
    """
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)

    if session.dataframe is None:
        raise HTTPException(
            status_code=400,
            detail="Сначала загрузите датасет — целевую колонку нельзя выбрать без активного датасета",
        )

    df = session.dataframe
    column = payload.column

    # 2. Существование колонки
    if column not in [str(c) for c in df.columns]:
        raise HTTPException(
            status_code=404,
            detail=f"Колонка '{column}' не найдена в датасете. "
            f"Доступные колонки: {list(df.columns)}",
        )

    # 3. Числовой тип (TS-target обязан быть numeric)
    if not pd.api.types.is_numeric_dtype(df[column]):
        raise HTTPException(
            status_code=422,
            detail=f"Колонка '{column}' не является числовой (тип: {df[column].dtype}). "
            f"Целевая колонка для прогноза обязана быть числовой. "
            f"Доступные числовые колонки: {_get_numeric_columns(df)}",
        )

    if column == session.date_column:
        raise HTTPException(
            status_code=422,
            detail="Колонки даты и целевого значения должны различаться",
        )

    passport_history_reset = bool(session.passport_history) and column != session.target_column
    session.set_target_column(column)
    # PROGR-25-A: ручной выбор -- источник "user" (last-wins после авто).
    session.target_column_source = USER_SOURCE
    session.sufficiency_plan = {}
    # КОНТРАКТ SessionStore: мутация -- обязательно save().
    store.save(session)
    # C03: смена цели меняет контекст исследования -- версия данных
    # регистрируется для нового контекста (те же байты, идемпотентно)
    _promotion.notify_data_version_registered(
        request, session, reason="target_column_changed"
    )

    numeric_columns = _get_numeric_columns(df)
    return TargetColumnResponse(
        target_column=session.target_column,
        target_column_source=session.target_column_source,
        suggested_column=suggest_target_column(session),
        available_columns=numeric_columns,
        has_dataset=True,
        passport_history_reset=passport_history_reset,
    )


# ────────────────────────────────────────────────────────────────────
# Date column + паспорта свойств ряда (Task 91, этап 3)
# ────────────────────────────────────────────────────────────────────

def _date_column_candidates(df: pd.DataFrame) -> list[dict[str, object]]:
    return [
        {"name": str(item["name"]), "score": float(item["score"])}
        for item in score_all_columns_as_date(df)
    ]


def _date_column_response(
    session: AnalysisSession,
    *,
    passport_history_reset: bool = False,
) -> DateColumnResponse:
    if session.dataframe is None:
        return DateColumnResponse(
            date_column=None,
            suggested_column=None,
            candidates=[],
            has_dataset=False,
            passport_history_reset=False,
        )
    candidates = _date_column_candidates(session.dataframe)
    suggested = (
        str(candidates[0]["name"])
        if candidates and float(candidates[0]["score"]) >= 0.7
        else None
    )
    return DateColumnResponse(
        date_column=session.date_column,
        suggested_column=suggested,
        candidates=[DateColumnCandidateOut(**item) for item in candidates],
        has_dataset=True,
        passport_history_reset=passport_history_reset,
    )


@router.get("/date-column", response_model=DateColumnResponse)
def get_date_column(request: Request, response: Response):
    """Текущая временная колонка и ранжированные кандидаты детектора."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    return _date_column_response(session)


@router.post("/date-column", response_model=DateColumnResponse)
def set_date_column(
    payload: DateColumnRequest,
    request: Request,
    response: Response,
):
    """Сохраняет общую date_column и инвалидирует несопоставимые паспорта.

    UPLOAD-RECOMP-2 (2026-10-20, §3.1): подтверждение структуры
    аналитиком. При confirmed=True снимается искусственный гейт
    score>=0.7 -- аналитик взял ответственность за выбор (семантика
    PROGR-14-A «явный выбор снимает»); содержательные требования
    сохраняются всегда (колонка существует, != target, >= 2 валидных
    даты). column == "(не использовать)" при подтверждении --
    легитимный выбор «временной колонки нет» (date_column=None).
    confirmed=False -- прежний контракт (обратная совместимость)."""
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(
            status_code=400,
            detail="Сначала загрузите датасет — временную колонку нельзя выбрать без данных",
        )
    column = payload.column
    df = session.dataframe

    # UPLOAD-RECOMP-2: маркер «(не использовать)» -- подтверждение
    # отсутствия временной колонки. Допустим ТОЛЬКО при явном
    # подтверждении аналитика (прежний контракт -- 422).
    if column == "(не использовать)":
        if not payload.confirmed:
            raise HTTPException(
                status_code=422,
                detail="Маркер «(не использовать)» требует явного подтверждения аналитика",
            )
        passport_history_reset = bool(session.passport_history) and session.date_column is not None
        session.set_date_column(None)
        store.save(session)
        # C03: смена структуры меняет контекст -- версия данных
        # регистрируется для нового контекста (идемпотентно)
        _promotion.notify_data_version_registered(
            request, session, reason="structure_confirmed"
        )
        return _date_column_response(
            session,
            passport_history_reset=passport_history_reset,
        )

    if column not in [str(item) for item in df.columns]:
        raise HTTPException(status_code=404, detail=f"Колонка '{column}' не найдена в датасете")
    if column == session.target_column:
        raise HTTPException(
            status_code=422,
            detail="Колонки даты и целевого значения должны различаться",
        )
    score = next(
        (
            float(item["score"])
            for item in score_all_columns_as_date(df)
            if str(item["name"]) == column
        ),
        0.0,
    )
    # UPLOAD-RECOMP-2 §3.1: низкий detector score больше не блокирует
    # ЯВНОЕ подтверждение аналитика; без confirmed -- прежний контракт.
    if score < 0.7 and not payload.confirmed:
        raise HTTPException(
            status_code=422,
            detail=f"Колонка '{column}' не распознана как временная",
        )
    # Риск R1 (спека §6): низко-score колонка может быть необратимой к
    # временному типу (год-only с текстовым мусором) -- crash-guard
    # прежнего гейта здесь снят, честный 422 вместо 500.
    try:
        parsed = smart_to_datetime(df[column])
    except (ValueError, TypeError) as ex:
        raise HTTPException(
            status_code=422,
            detail=f"Колонка '{column}' не приводится к временному типу: {ex}",
        ) from ex
    if int(parsed.notna().sum()) < 2:
        raise HTTPException(
            status_code=422,
            detail=f"Колонка '{column}' содержит меньше двух валидных дат",
        )

    passport_history_reset = bool(session.passport_history) and column != session.date_column
    session.set_date_column(column)
    store.save(session)
    # C03: подтверждение структуры меняет контекст -- версия данных
    # регистрируется для нового контекста (идемпотентно)
    _promotion.notify_data_version_registered(
        request, session, reason="structure_confirmed"
    )
    return _date_column_response(
        session,
        passport_history_reset=passport_history_reset,
    )


def _require_passport_series(session: AnalysisSession) -> pd.Series:
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    if not session.target_column:
        raise HTTPException(status_code=404, detail="Не выбрана целевая колонка ряда")
    if not session.date_column:
        raise HTTPException(status_code=404, detail="Не выбрана временная колонка ряда")
    if session.target_column not in session.dataframe.columns:
        raise HTTPException(status_code=422, detail="Целевая колонка отсутствует в текущем датасете")
    if session.date_column not in session.dataframe.columns:
        raise HTTPException(status_code=422, detail="Временная колонка отсутствует в текущем датасете")
    try:
        return prepare_passport_series(
            session.dataframe,
            session.target_column,
            session.date_column,
        )
    except ValueError as ex:
        raise HTTPException(status_code=422, detail=str(ex)) from ex


def _passport_point_status(
    session: AnalysisSession,
    stage: str,
    current_fingerprint: Optional[str],
) -> dict[str, object]:
    history = [item for item in session.passport_history if item.stage == stage]
    latest = history[-1] if history else None
    return {
        "captured": latest is not None,
        "captured_at": latest.captured_at if latest else None,
        "is_stale": (
            current_fingerprint != latest.fingerprint
            if latest is not None and current_fingerprint is not None
            else None
        ),
        "fingerprint": latest.fingerprint if latest else None,
        "history_count": len(history),
    }


def _passport_checkpoint_status(
    session: AnalysisSession,
    stage: str,
    current_fingerprint: Optional[str],
) -> dict[str, object]:
    history = [item for item in session.passport_checkpoints if item.stage == stage]
    latest = history[-1] if history else None
    return {
        "captured": latest is not None,
        "captured_at": latest.confirmed_at if latest else None,
        "is_stale": (
            current_fingerprint != latest.fingerprint
            if latest is not None and current_fingerprint is not None
            else None
        ),
        "fingerprint": latest.fingerprint if latest else None,
        "history_count": len(history),
        "checkpoint_id": latest.checkpoint_id if latest else None,
        "snapshot_id": latest.snapshot_id if latest else None,
        "source_stage": latest.source_stage if latest else None,
        "reused_snapshot": not latest.created_snapshot if latest else None,
    }


@router.get(
    "/dataset/passport/status",
    response_model=DatasetPassportStatusResponse,
)
def get_dataset_passport_status(request: Request, response: Response):
    """Единый readiness/staleness источник для четырёх frontend-панелей."""
    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    current_fingerprint: Optional[str] = None
    reason: Optional[str] = None
    try:
        current_fingerprint = series_fingerprint(_require_passport_series(session))
    except HTTPException as ex:
        reason = str(ex.detail)
    return DatasetPassportStatusResponse(
        has_dataset=session.dataframe is not None,
        target_column=session.target_column,
        date_column=session.date_column,
        series_ready=current_fingerprint is not None,
        reason=reason,
        current_fingerprint=current_fingerprint,
        start=_passport_point_status(session, "start", current_fingerprint),
        validation=_passport_point_status(session, "validation", current_fingerprint),
        exit=_passport_point_status(session, "exit", current_fingerprint),
        modeling_entry=_passport_checkpoint_status(
            session,
            "modeling_entry",
            current_fingerprint,
        ),
    )


def _capture_baseline(session: AnalysisSession, stage: str):
    if stage == "start":
        return session.latest_passport("start")
    if stage == "validation":
        return session.latest_passport("validation") or session.latest_passport("start")
    return (
        session.latest_passport("exit")
        or session.latest_passport("validation")
        or session.latest_passport("start")
    )


@router.get(
    "/dataset/passport/compare",
    response_model=DatasetPassportCompareResponse,
)
def compare_dataset_passports(
    request: Request,
    response: Response,
    to: str = Query(...),
    from_stage: Optional[str] = Query(None, alias="from"),
):
    """Сравнение пары либо полной траектории до выбранной точки.

    Неизменившийся ``modeling_entry`` не добавляется как дублирующая
    колонка с нулевыми delta: ответ содержит checkpoint, а path остаётся
    траекторией уникальных физических снимков.
    """
    if to not in {"validation", "exit", "modeling_entry"}:
        raise HTTPException(
            status_code=422,
            detail="Параметр to: validation, exit или modeling_entry",
        )
    if from_stage not in {None, "start", "validation"}:
        raise HTTPException(status_code=422, detail="Параметр from: start или validation")
    if to == "validation" and from_stage not in {None, "start"}:
        raise HTTPException(status_code=422, detail="validation сравнивается только со start")
    if to == "modeling_entry" and from_stage is not None:
        raise HTTPException(
            status_code=422,
            detail="modeling_entry возвращает полную траекторию без параметра from",
        )

    session_id = get_or_create_session_id(request, response)
    session = get_session_store().get_or_create(session_id)
    if session.dataframe is None:
        raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
    snapshots = {
        stage: session.latest_passport(stage)
        for stage in ("start", "validation", "exit")
    }
    checkpoint_payload = None

    if to == "validation":
        path = ["start", "validation"]
    elif from_stage is not None:
        path = [from_stage, "exit"]
    elif to == "exit":
        path = ["start"]
        if snapshots["validation"] is not None:
            path.append("validation")
        path.append("exit")
    else:
        checkpoint = session.latest_passport_checkpoint("modeling_entry")
        if checkpoint is None:
            raise HTTPException(
                status_code=409,
                detail="Не подтверждён паспорт modeling_entry",
            )
        modeling_snapshot = session.passport_snapshot(checkpoint.snapshot_id)
        if modeling_snapshot is None:
            raise HTTPException(
                status_code=409,
                detail="Снимок паспорта для modeling_entry недоступен",
            )

        # Берём версии трёх предыдущих точек, существовавшие в момент
        # handoff. Более поздний возврат в Предобработку не должен менять
        # уже зафиксированное сравнение EDA задним числом.
        snapshots = {
            stage: next(
                (
                    item
                    for item in reversed(session.passport_history)
                    if item.stage == stage and item.captured_at <= checkpoint.confirmed_at
                ),
                None,
            )
            for stage in ("start", "validation", "exit")
        }
        path = [stage for stage in ("start", "validation", "exit") if snapshots[stage] is not None]
        unchanged_from_previous = checkpoint.previous_snapshot_id == checkpoint.snapshot_id
        if not unchanged_from_previous:
            path.append("modeling_entry")
            snapshots["modeling_entry"] = modeling_snapshot
        checkpoint_payload = {
            "checkpoint_id": checkpoint.checkpoint_id,
            "stage": checkpoint.stage,
            "snapshot_id": checkpoint.snapshot_id,
            "source_stage": checkpoint.source_stage,
            "reused_snapshot": not checkpoint.created_snapshot,
            "unchanged_from_previous": unchanged_from_previous,
            "confirmed_at": checkpoint.confirmed_at,
        }

    missing = [stage for stage in path if snapshots[stage] is None]
    if missing:
        raise HTTPException(
            status_code=409,
            detail=f"Не зафиксированы паспорта: {', '.join(missing)}",
        )

    comparisons = []
    for old_stage, new_stage in zip(path, path[1:]):
        old = snapshots[old_stage]
        new = snapshots[new_stage]
        comparisons.append({
            "from_stage": old_stage,
            "to_stage": new_stage,
            "from_snapshot_id": old.snapshot_id,
            "to_snapshot_id": new.snapshot_id,
            "comparison": compare_passports_via_engine(old.passport, new.passport),
        })
    return DatasetPassportCompareResponse(
        target_column=session.target_column or snapshots[path[0]].target_column,
        date_column=session.date_column,
        path=path,
        comparisons=comparisons,
        checkpoint=checkpoint_payload,
    )


@router.post(
    "/dataset/passport/{stage}",
    response_model=DatasetPassportCaptureResponse,
)
def capture_dataset_passport(
    stage: str,
    request: Request,
    response: Response,
):
    """Фиксирует снимок либо EDA-checkpoint с контролем порядка."""
    if stage not in PASSPORT_STAGES:
        raise HTTPException(status_code=404, detail=f"Неизвестная точка паспорта: {stage}")
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    series = _require_passport_series(session)

    start = session.latest_passport("start")
    validation = session.latest_passport("validation")
    exit_snapshot = session.latest_passport("exit")
    modeling_checkpoint = session.latest_passport_checkpoint("modeling_entry")
    if stage == "start" and (
        validation is not None
        or exit_snapshot is not None
        or modeling_checkpoint is not None
    ):
        raise HTTPException(status_code=409, detail="Нельзя менять start после следующей точки")
    if stage in {"validation", "exit", "modeling_entry"} and start is None:
        raise HTTPException(status_code=409, detail="Сначала зафиксируйте паспорт start")
    if stage == "validation" and exit_snapshot is not None:
        raise HTTPException(status_code=409, detail="Нельзя фиксировать validation после exit")

    fingerprint = series_fingerprint(series)

    if stage == "modeling_entry":
        if modeling_checkpoint is not None and modeling_checkpoint.fingerprint == fingerprint:
            raise HTTPException(
                status_code=409,
                detail="Паспорт для моделирования уже подтверждён для текущего ряда",
            )

        previous_snapshot = session.passport_history[-1]
        snapshot = next(
            (
                item
                for item in reversed(session.passport_history)
                if item.fingerprint == fingerprint
                and item.target_column == session.target_column
                and item.date_column == session.date_column
            ),
            None,
        )
        created_snapshot = snapshot is None
        if snapshot is None:
            numeric_columns = [
                column
                for column in _get_numeric_columns(session.dataframe)
                if column != session.date_column
            ]
            passport = calculate_ts_passport(
                series,
                df_filtered=session.dataframe,
                ct_f={"num": numeric_columns},
                target_col=session.target_column,
            )
            if "error" in passport:
                raise HTTPException(status_code=422, detail=str(passport["error"]))
            snapshot = session.append_passport_snapshot(stage, passport, fingerprint)

        checkpoint = session.append_passport_checkpoint(
            stage,
            snapshot,
            previous_snapshot_id=previous_snapshot.snapshot_id,
            created_snapshot=created_snapshot,
        )
        store.save(session)
        # C03: промоушен паспорта в durable-слой в момент capture
        # (best-effort: сбой -- receipt, ответ не меняется). PGV-04:
        # stage = ФАКТИЧЕСКИЙ stage снимка -- при reused handoff
        # (snapshot_id указывает на исходный снимок start/validation/
        # exit) промоушен идемпотентно находит существующий артефакт по
        # passport:{snapshot_id} вместо честного отказа «снимок
        # modeling_entry отсутствует» (receipt-шум легитимного состояния).
        _promotion.notify_passport_captured(request, session, stage=snapshot.stage)
        # PGV-04: durable-чекпоинт EDA handoff в момент подтверждения
        # (включая reused snapshot; честный недобор точек траектории --
        # info-skip, retry sweep-точкой доберёт без capture)
        _promotion.notify_passport_checkpoint_confirmed(
            request, session, checkpoint=checkpoint, created_snapshot=created_snapshot,
        )
        return DatasetPassportCaptureResponse(
            snapshot_id=snapshot.snapshot_id,
            stage=stage,
            passport=snapshot.passport,
            fingerprint=snapshot.fingerprint,
            target_column=snapshot.target_column,
            date_column=snapshot.date_column,
            captured_at=checkpoint.confirmed_at,
            checkpoint_id=checkpoint.checkpoint_id,
            source_stage=checkpoint.source_stage,
            reused_snapshot=not checkpoint.created_snapshot,
        )

    baseline = _capture_baseline(session, stage)
    if stage != "start" and baseline is not None and baseline.fingerprint == fingerprint:
        raise HTTPException(
            status_code=409,
            detail="Свойства ряда не изменились с последнего расчёта",
        )

    numeric_columns = [
        column
        for column in _get_numeric_columns(session.dataframe)
        if column != session.date_column
    ]
    passport = calculate_ts_passport(
        series,
        df_filtered=session.dataframe,
        ct_f={"num": numeric_columns},
        target_col=session.target_column,
    )
    if "error" in passport:
        raise HTTPException(status_code=422, detail=str(passport["error"]))
    snapshot = session.append_passport_snapshot(stage, passport, fingerprint)
    store.save(session)
    # C03: промоушен паспорта в durable-слой в момент capture
    # (best-effort: сбой -- receipt, ответ не меняется)
    _promotion.notify_passport_captured(request, session, stage=snapshot.stage)
    return DatasetPassportCaptureResponse(
        snapshot_id=snapshot.snapshot_id,
        stage=snapshot.stage,
        passport=snapshot.passport,
        fingerprint=snapshot.fingerprint,
        target_column=snapshot.target_column,
        date_column=snapshot.date_column,
        captured_at=snapshot.captured_at,
    )


@router.post("/stage/{stage}", response_model=SessionStateResponse)
def set_stage(stage: str, status: str, request: Request, response: Response):
    """
    Отмечает этап пайплайна как in_progress/done.

    ОХВАТ ЭТОЙ ЗАДАЧИ: сейчас этот эндпоинт вызывается только неявно,
    через set_dataset() внутри upload_common.py (upload автоматически
    ставит stages.upload = "done"). Остальные модули (Валидация,
    Предобработка, EDA, Моделирование, Прогнозирование) ЕЩЁ НЕ вызывают
    его явно при переходе пользователя на страницу -- подключить по
    мере того, как каждый из них перестаёт быть ModulePlaceholder
    (см. README.md, таблицу "что доделать"). До этого момента
    lastActiveStage на Home всегда будет "upload", пока пользователь не
    дойдёт до готового модуля дальше по пайплайну.
    """
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    if status not in ("pending", "in_progress", "done"):
        raise HTTPException(status_code=422, detail="status должен быть pending|in_progress|done")
    session.set_stage(stage, status)
    # КОНТРАКТ SessionStore: мутация -- обязательно save().
    store.save(session)
    return _to_response(session)
