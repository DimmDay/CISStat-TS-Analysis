"""Session-backed, traceable Modeling workflow for both web shells."""
from __future__ import annotations
from apps.api.scientific import ScientificRoute, scientific_guard
from apps.api.billing.compute_runtime import compute_route
from apps.api.workers.bridge import model_step, persist_model_job, model_job_id, cancel_model
from apps.api.workers.execution import execute_trial as worker_execute_trial

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
from importlib.metadata import PackageNotFoundError, version
import json
import time
from typing import Any, Literal, Optional
from uuid import uuid4

import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, Query, Request, Response, Depends
from pydantic import BaseModel, Field

from app.core.passport import prepare_passport_series, series_fingerprint
# DOCLOG-E2E-RECHECK-1-FIX (C03): единая точка producer→artifact
# промоушена результатов моделирования (sweep идемпотентен по
# producer_key -- повтор безопасен, пропущенное добирается).
from apps.api import promotion_integration as _promotion
from apps.api.backtesting import (
    BacktestExecutionError,
    build_backtest_plan,
    run_backtest_plan,
    run_vector_backtest_plan,
    run_volatility_backtest_plan,
    run_panel_backtest_plan,
)
from apps.api.multivariate_contract import (
    build_endogenous_system,
    multivariate_cohort_contract,
)
from apps.api.fold_preprocessing import prepare_modeling_target
from apps.api.feature_plan import (
    FeaturePlan,
    FeaturePlanError,
    KIND_EXOGENOUS,
    POLICY_RECURSIVE,
    ROLE_FUTURE_KNOWN,
    ROLE_HISTORIC,
    ROLE_STATIC,
    build_feature_plan_from_metadata,
    empty_feature_plan,
    with_regressor_specs,
)
from apps.api.model_execution import (
    MODEL_EXECUTION_CONTRACT_VERSION,
    MODEL_EXECUTION_REGISTRY,
)
from apps.api.model_jobs import (
    MODEL_JOB_CONTRACT_VERSION,
    deadline_expired,
    deadline_iso,
    gpu_runtime_available,
    job_signature,
    process_memory_mb,
    public_job,
    resource_policy_for,
    utc_now,
)
from apps.api.model_readiness import (
    MODELING_CAPABILITY_CONTRACT_VERSION,
    PRODUCTION_BACKTEST_MODEL_IDS,
    PRODUCTION_TUNING_MODEL_IDS,
    model_stage_capabilities,
)
from apps.api.modeling_comparison import (
    ComparisonContractError,
    build_comparison,
    diagnostics_signature,
)
from apps.api.modeling_selection import (
    SelectionContractError,
    SelectionPolicy,
    evaluate_selection,
)
from apps.api.modeling_tuning import (
    execute_tuning_trial,
    execute_tuning_plan_with_artifacts,
    execute_vector_tuning_plan_with_artifacts,
    execute_volatility_tuning_plan_with_artifacts,
    execute_panel_tuning_plan_with_artifacts,
    finalize_tuning_plan_with_artifacts,
    oof_signature,
    parameter_signature,
    prepare_tuning_grid,
)
from apps.api.eda_model_matrix import soft_history_warning
from apps.api.eda_validation_strategy import build_eda_validation_strategy
from apps.api.modeling_workflow import (
    build_modeling_context,
    build_panel_modeling_context,
    honest_system_profile,
)
from apps.api.routers.diagnostics import DiagnosticResult, _diagnose
from apps.api.routers.models import (
    _compute_candidates,
    _get_spec,
    _resolve_model_info,
    _run_backtest_with_series,
)
from apps.api.schemas import (
    BacktestResponse,
    CVConfig,
    CandidatesRequest,
    CandidatesResponse,
    DataProfileRequest,
    ModelingComparisonResponse,
    ModelStageCapability,
    PanelBacktestRequest,
    PanelBacktestResponse,
    PanelCandidatesResponse,
    PanelEntryConfirmResponse,
    PanelEntityForecast,
    PanelForecastRequest,
    PanelForecastResponse,
    PanelModelCard,
    PanelPassportBuildRequest,
    PanelPassportBuildResponse,
    TuneResponse,
    TuneTrialResult,
)
from apps.api.session_store import (
    SessionConflictError,
    get_or_create_session_id,
    get_session_store,
)


router = APIRouter(route_class=ScientificRoute, dependencies=[Depends(scientific_guard)])
# Task 126: v7 -- feature_contract получил иммутабельный FeaturePlan
# (plan_id/fingerprint) и точную привязку fold-матриц (matrix_hash).
MODELING_ARTIFACT_SCHEMA_VERSION = 7


def _package_version(name: str) -> str:
    try:
        return version(name)
    except PackageNotFoundError:
        return "not-installed"


class ModelingCandidatesRequest(BaseModel):
    min_level: str = "CONDITIONALLY_APPLICABLE"
    strategy: Literal["expanding", "sliding", "single"] = "expanding"
    horizon: int = Field(12, ge=1, le=10000)
    n_splits: int = Field(5, ge=1, le=20)
    gap: int = Field(0, ge=0, le=10000)
    train_window: int = Field(60, ge=2, le=100000)


class ModelingBacktestRequest(BaseModel):
    model_id: str
    train_ratio: Optional[float] = Field(None, ge=0.5, le=0.95)
    # Task 135: ЯВНОЕ преобразование цены в returns для volatility-моделей
    # (контракт Task 134: скрытый выбор запрещен).  Для level/multivariate
    # моделей параметр игнорируется.
    returns_method: Optional[Literal["log", "simple"]] = None


class ModelingBacktestDecisionRequest(BaseModel):
    model_id: str
    decision: Literal["exclude", "include"]
    reason: Optional[str] = Field(None, min_length=3, max_length=500)
    acknowledge: bool = False


class ModelingTuneRequest(BaseModel):
    model_id: str
    cv: Optional[CVConfig] = None
    max_trials: Optional[int] = Field(None, ge=1)
    # Task 135: qlike -- primary-метрика volatility-cohort (GARCH).
    metric: Literal["mae", "rmse", "mape", "mase", "qlike", "weighted_score"] = "rmse"
    random_state: int = 42
    # Task 135: ЯВНОЕ преобразование цены в returns для volatility-моделей
    # (контракт Task 134).  Для level/multivariate моделей игнорируется.
    returns_method: Optional[Literal["log", "simple"]] = None


class ModelingTuningSkipRequest(BaseModel):
    model_id: str
    reason: str = Field(..., min_length=3, max_length=500)
    acknowledge: bool = False


class ModelingPendingTuningSkipRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=500)
    acknowledge: bool = False


class ModelingTuningStepRequest(BaseModel):
    job_id: str = Field(..., min_length=1)
    expected_trial_index: int = Field(..., ge=0)


class ModelingJobStartRequest(BaseModel):
    operation: Literal["tuning"] = "tuning"
    model_id: str = Field(..., min_length=1)
    max_trials: Optional[int] = Field(None, ge=1)
    metric: Literal["mae", "rmse", "mape", "mase"] = "rmse"
    random_state: int = 42
    idempotency_key: Optional[str] = Field(None, min_length=3, max_length=128)


class ModelingJobStepRequest(BaseModel):
    expected_step: int = Field(..., ge=0)


class ModelingJobCancelRequest(BaseModel):
    reason: str = Field("Остановлено аналитиком", min_length=3, max_length=500)


class ModelingDiagnosticsRequest(BaseModel):
    model_id: str
    alpha: float = Field(0.05, gt=0, lt=1)
    ljung_box_lags: Optional[int] = Field(None, ge=1, le=50)
    arch_lags: Optional[int] = Field(None, ge=1, le=20)


class ModelingDiagnosticsEnsureRequest(BaseModel):
    model_ids: list[str] = Field(default_factory=list)


class SessionDiagnosticsResponse(BaseModel):
    model_id: str
    target_column: str
    n_observations: int
    residuals_count: int
    alpha: float
    params_source: Literal["model_default", "tuning"]
    params: dict[str, Any] = Field(default_factory=dict)
    parameter_signature: str
    tuning_id: Optional[str] = None
    backtest_run_id: str
    residuals_signature: str
    residuals_source: Literal["backtest_oof", "tuned_backtest_oof"]
    cohort_id: str
    preprocessing: dict[str, Any] = Field(default_factory=dict)
    diagnostics: list[DiagnosticResult]
    diagnostics_signature: str


class ModelingCompareRequest(BaseModel):
    model_ids: list[str] = Field(default_factory=list)


class ModelingSelectRequest(BaseModel):
    model_id: str
    selection_analysis_id: Optional[str] = None
    selection_signature: Optional[str] = None
    acknowledge_baseline_risk: bool = False
    acknowledge_selection_bias: bool = False
    acknowledge_ensemble_no_gain: bool = False


class ModelingSelectionEvaluationRequest(BaseModel):
    primary_metric: Literal["mae", "rmse", "qlike"] = "rmse"
    max_member_relative_gap: float = Field(0.10, ge=0, le=10)
    max_error_correlation: float = Field(0.80, ge=-1, le=1)
    min_oof_points: int = Field(8, ge=2, le=100000)
    min_ensemble_relative_improvement: float = Field(0.01, ge=0, le=1)
    min_fold_win_rate: float = Field(0.50, ge=0, le=1)
    practical_tie_relative: float = Field(0.01, ge=0, le=1)
    baseline_tolerance_ratio: float = Field(1.05, ge=1, le=10)


class ModelingCardRequest(BaseModel):
    notes: Optional[str] = Field(None, max_length=2000)


def _context(session, *, require_ready: bool = True, **kwargs) -> dict[str, Any]:
    from apps.api.scientific import bounded_default
    kwargs.setdefault("n_splits", bounded_default("folds", 5))
    kwargs.setdefault("horizon", bounded_default("horizon", 12))
    try:
        context = build_modeling_context(session, **kwargs)
        if require_ready and not context.get("ready"):
            raise ValueError("Modeling заблокирован критическими проверками; устраните причины из traceability")
        return context
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


def _validation_contract(context: dict[str, Any]) -> dict[str, Any]:
    return {
        key: context["validation_strategy"].get(key)
        for key in (
            "column", "applicable", "reason",
            "strategy", "horizon", "n_splits", "gap", "train_window",
            "initial_train_size", "effective_splits", "requested_splits",
            "n_observations", "folds", "order_source", "order_column",
            "frequency", "warnings",
        )
    }


def _seasonal_periods_list(profile: dict[str, Any]) -> list[int]:
    """Full multi-period spectral hand-off (Task 125), not truncated to [0].

    Every call site that previously did
    ``(profile.get("seasonal_periods") or [1])[0]`` keeps that same primary
    period (``periods[0]``) for the shared cohort's MASE/RMSSE scale (Task
    121 -- must stay identical across every model for a fair comparison).
    The full list additionally flows into ``run_backtest_plan``/
    ``execute_tuning_trial`` as ``seasonal_periods=`` so TBATS can use every
    detected period (e.g. [7, 365]); every other adapter ignores the extra
    params key.
    """
    periods = [int(value) for value in (profile.get("seasonal_periods") or [1])]
    return periods or [1]


def _action_context(session) -> dict[str, Any]:
    """Rebuild readiness using the validation contract chosen for this run."""
    saved = session.modeling_artifacts.get("validation_strategy", {})
    from apps.api.scientific import bounded_default
    kwargs = {
        "horizon": saved.get("horizon", bounded_default("horizon", 12)),
        "strategy": saved.get("strategy", "expanding"),
        "n_splits": saved.get("n_splits", bounded_default("folds", 5)),
        "gap": saved.get("gap", 0),
        "train_window": saved.get("train_window", 60),
    }
    return _context(session, **{key: value for key, value in kwargs.items() if value is not None})


def _diagnostics_values_are_finite(report: dict[str, Any]) -> bool:
    try:
        return all(
            value is None or np.isfinite(float(value))
            for item in report.get("diagnostics") or []
            for value in (item.get("statistic"), item.get("p_value"))
        )
    except (TypeError, ValueError):
        return False


def _migrate_modeling_artifacts(session) -> None:
    """Drop unverifiable pre-lineage artifacts without fabricating signatures."""
    artifacts = session.modeling_artifacts
    previous_version = artifacts.get("artifact_schema_version")
    if artifacts.get("artifact_schema_version") == MODELING_ARTIFACT_SCHEMA_VERSION:
        return

    tunings = artifacts.setdefault("tuning", {})
    invalid_tunings = sorted(
        model_id for model_id, tuning in tunings.items()
        if not tuning.get("tuning_id")
        or not tuning.get("cohort_id")
        or tuning.get("objective") != "level_forecast"
        or (tuning.get("cohort_contract") or {}).get("objective") != "level_forecast"
        or tuning.get("parameter_signature") != parameter_signature(
            model_id, tuning.get("best_params") or {},
        )
    )
    for model_id in invalid_tunings:
        tunings.pop(model_id, None)

    backtests = artifacts.setdefault("backtests", {})
    invalid_backtests: list[str] = []
    for model_id, backtest in backtests.items():
        traceable = bool(
            backtest.get("run_id")
            and backtest.get("cohort_id")
            and backtest.get("objective") == "level_forecast"
            and (backtest.get("cohort_contract") or {}).get("objective")
            == "level_forecast"
            and (backtest.get("execution_contract") or {}).get("runtime_available")
            is True
            and (backtest.get("execution_contract") or {}).get("library_versions")
            and backtest.get("parameter_signature") == parameter_signature(
                model_id, backtest.get("params") or {},
            )
            and backtest.get("oof_signature")
            == oof_signature(backtest.get("oof_predictions") or [])
        )
        # Task 126 (v7): активный feature_contract обязан быть привязан к
        # иммутабельному плану (plan_id + fingerprint).  Артефакты с policy
        # != none без точной идентичности плана несопоставимы с v7-cohort.
        feature_contract = (
            (backtest.get("cohort_contract") or {}).get("feature_contract") or {}
        )
        feature_policy = str(feature_contract.get("policy") or "none")
        traceable = traceable and (
            feature_policy == "none"
            or bool(
                feature_contract.get("plan_id")
                and feature_contract.get("fingerprint")
            )
        )
        tuning = tunings.get(model_id)
        if backtest.get("params_source") == "tuning":
            traceable = traceable and bool(
                tuning
                and tuning.get("cohort_id") == backtest.get("cohort_id")
                and tuning.get("tuning_id") == backtest.get("tuning_id")
                and tuning.get("parameter_signature")
                == backtest.get("parameter_signature")
            )
        elif tuning and tuning.get("cohort_id") == backtest.get("cohort_id"):
            traceable = False
        if not traceable:
            invalid_backtests.append(model_id)
    invalid_backtests.sort()
    for model_id in invalid_backtests:
        backtests.pop(model_id, None)
        tunings.pop(model_id, None)

    diagnostics = artifacts.setdefault("diagnostics", {})
    invalid_diagnostics: list[str] = []
    for model_id, report in diagnostics.items():
        backtest = backtests.get(model_id)
        if not backtest or (
            report.get("backtest_run_id") != backtest.get("run_id")
            or report.get("residuals_signature") != backtest.get("oof_signature")
            or report.get("parameter_signature") != backtest.get("parameter_signature")
            or report.get("cohort_id") != backtest.get("cohort_id")
            or report.get("diagnostics_signature") != diagnostics_signature(report)
            or not _diagnostics_values_are_finite(report)
        ):
            invalid_diagnostics.append(model_id)
    invalid_diagnostics.sort()
    for model_id in invalid_diagnostics:
        diagnostics.pop(model_id, None)

    contract_changed = previous_version != MODELING_ARTIFACT_SCHEMA_VERSION
    if invalid_backtests or invalid_tunings or invalid_diagnostics or contract_changed:
        for key in (
            "comparison", "selection_analysis", "ensemble_backtests",
            "ensemble_diagnostics", "selection",
        ):
            artifacts.pop(key, None)
        artifacts["model_cards"] = {}
        has_candidates = bool(artifacts.get("candidates"))
        has_baseline = any(
            item.get("family_id") == "baselines" for item in backtests.values()
        )
        session.modeling_pipeline["candidate_generation"] = (
            "done" if has_candidates else "in_progress"
        )
        session.modeling_pipeline["baseline_estimation"] = (
            "done" if has_baseline else ("in_progress" if has_candidates else "pending")
        )
        session.modeling_pipeline["backtest"] = "done" if backtests else "pending"
        session.modeling_pipeline["tuning"] = "done" if tunings else "pending"
        session.modeling_pipeline["diagnostics"] = (
            "done" if backtests and len(diagnostics) == len(backtests)
            else ("in_progress" if backtests else "pending")
        )
        for stage in ("comparison", "selection", "model_card"):
            session.modeling_pipeline[stage] = "pending"

    artifacts["artifact_schema_version"] = MODELING_ARTIFACT_SCHEMA_VERSION
    artifacts["artifact_migration"] = {
        "to_version": MODELING_ARTIFACT_SCHEMA_VERSION,
        "invalidated_backtests": invalid_backtests,
        "invalidated_tunings": invalid_tunings,
        "invalidated_diagnostics": invalid_diagnostics,
        "reason": (
            "unsigned_or_stale_execution_oof_lineage"
            if invalid_backtests or invalid_tunings or invalid_diagnostics
            else "model_capability_scope_contract_upgrade"
        ),
        "migrated_at": datetime.now(timezone.utc).isoformat(),
    }


def _session_feature_plan(
    session, prepared,
) -> tuple[Optional[FeaturePlan], dict[str, list[float]], list[str]]:
    """Task 126: session-wide leakage-safe FeaturePlan или его явное исключение.

    План строится из сохранённой metadata остановки «Генерация признаков» и
    включается в cohort (cohort_contract/cohort_id) только когда он ПОЛНОСТЬЮ
    верифицируем: source_column == моделируемая цель, все материализуемые
    колонки присутствуют в датасете, числовые, конечные и совпадают по длине
    с рядом.  Любая stale/битая деталь понижает путь до legacy-cohort с явным
    warning'ом -- тихая подмена состава признаков исключена по построению.

    Task 124 (финальная сертификация): произвольные fold-local regressors.
    Объявления ``session.modeling_feature_regressors`` (колонки датасета,
    поданные через PUT /feature-regressors) сливаются в план как
    family=exogenous с ролью из known_in_advance/static.  Материализуются
    ВСЕ объявленные роли: future_known/static -- симметричный канал
    train+future к supervised-адаптерам; historic -- ТОЛЬКО train-срез для
    fold-матриц аудита (будущее historic-колонки не материализуется
    никогда, в regressor-канал она не проходит).
    """
    meta = session.preprocessing_feature_generation or {}
    catalog = meta.get("feature_catalog") or []
    declarations = list(session.modeling_feature_regressors or [])
    warnings: list[str] = []
    if not catalog and not declarations:
        return None, {}, warnings
    source_column = str(meta.get("source_column") or "")
    if catalog and source_column != session.target_column:
        warnings.append(
            f"FeaturePlan исключён: генерация признаков сохранена для "
            f"'{source_column}', а моделируется '{session.target_column}'"
        )
        return None, {}, warnings
    target = str(session.target_column or "")
    if any(str(item.get("column") or "") == target for item in declarations):
        warnings.append(
            f"FeaturePlan исключён: объявленный регрессор совпадает с "
            f"моделируемой целью '{target}'"
        )
        return None, {}, warnings
    if catalog:
        try:
            plan = build_feature_plan_from_metadata(meta)
        except FeaturePlanError as exc:
            warnings.append(f"FeaturePlan исключён (fail-closed): {exc}")
            return None, {}, warnings
    else:
        # Регрессорный план без каталога генерации: только произвольные
        # колонки-регрессоры, политика платформы -- единый recursive-контракт.
        plan = empty_feature_plan(source_column=target)
    if declarations:
        try:
            plan = with_regressor_specs(plan, declarations, policy=POLICY_RECURSIVE)
        except FeaturePlanError as exc:
            warnings.append(f"FeaturePlan исключён (fail-closed): {exc}")
            return None, {}, warnings
    required_names = [
        spec.name for spec in plan.features
        if spec.role in {ROLE_FUTURE_KNOWN, ROLE_STATIC}
    ]
    historic_exogenous = [
        spec.name for spec in plan.features
        if spec.role == ROLE_HISTORIC and spec.kind == KIND_EXOGENOUS
    ]
    if not required_names and not historic_exogenous:
        # Только target-derived признаки: builder пересчитает их из train-среза.
        return plan, {}, warnings
    frame = session.dataframe
    missing = [
        name for name in [*required_names, *historic_exogenous]
        if name not in frame.columns
    ]
    if missing:
        warnings.append(
            f"FeaturePlan исключён: колонки {missing} отсутствуют в датасете "
            "(stale-генерация относительно активных данных)"
        )
        return None, {}, warnings
    columns: dict[str, list[float]] = {}
    for name in [*required_names, *historic_exogenous]:
        raw = frame[name]
        if len(raw) != len(prepared.series):
            warnings.append(
                f"FeaturePlan исключён: длина колонки '{name}' ({len(raw)}) "
                f"не совпадает с длиной ряда ({len(prepared.series)})"
            )
            return None, {}, warnings
        try:
            numeric = np.asarray([float(value) for value in raw], dtype=float)
        except (TypeError, ValueError):
            warnings.append(
                f"FeaturePlan исключён: колонка '{name}' нечисловая, а импутация "
                "future-known регрессоров запрещена"
            )
            return None, {}, warnings
        if name in required_names:
            if not np.isfinite(numeric).all():
                warnings.append(
                    f"FeaturePlan исключён: колонка '{name}' содержит NaN/Inf -- "
                    "импутация известного будущего не определена (fail-closed)"
                )
                return None, {}, warnings
        elif np.isinf(numeric).any():
            warnings.append(
                f"FeaturePlan исключён: колонка '{name}' содержит Inf -- "
                "historic-регрессор недоступен (fail-closed; NaN импутируются "
                "медианой train-среза fold'а)"
            )
            return None, {}, warnings
        columns[name] = numeric.tolist()
    return plan, columns, warnings


def _prepare_state(session, context: dict[str, Any], *, refresh_contract: bool = False) -> None:
    fingerprint = context["fingerprint"]
    if session.modeling_artifacts.get("source_fingerprint") != fingerprint:
        session.reset_modeling()
        session.modeling_artifacts = {
            "artifact_schema_version": MODELING_ARTIFACT_SCHEMA_VERSION,
            "source_fingerprint": fingerprint,
            "source_checkpoint": context["checkpoint"],
            "profile": context["profile"],
            "validation_strategy": _validation_contract(context),
            "traceability_summary": context["traceability"]["summary"],
            "backtests": {}, "tuning": {}, "diagnostics": {}, "model_cards": {},
        }
        for stage in ("problem_definition", "data_structure", "constraint_mapping"):
            session.modeling_pipeline[stage] = "done"
        session.modeling_pipeline["candidate_generation"] = "in_progress"
    else:
        _migrate_modeling_artifacts(session)
        if refresh_contract:
            session.modeling_artifacts["validation_strategy"] = _validation_contract(context)
            session.modeling_artifacts["profile"] = context["profile"]
            session.modeling_artifacts["runnable_shortlist"] = context["runnable_shortlist"]


def _multivariate_vector_context(
    session, prepared, context: dict[str, Any], *, period: int,
    plan_obj, feature_plan_columns: dict[str, list[float]],
    model_id: str,
) -> tuple[Any, Any, dict[str, list[float]], list[str]]:
    """Task 132/133: контекст векторного исполнения multivariate-модели.

    Собирает честную endogenous-систему (target + связанные числовые
    колонки, порядок объявления = порядок датафрейма), series-fingerprints
    и cohort-контракт Task 131; Task 133 -- exogenous-канал VARX:
    future-known/static экзогенные регрессоры FeaturePlan декларируются в
    cohort-контракте (policy="varx_future_known") и возвращаются движку
    для моделей с supports_future_features.  Общий helper backtest и
    tuning endpoints -- одинаковый cohort в рамках session.
    Возвращает (endogenous_system, backtest_plan, exogenous_columns,
    warnings).
    """
    system_profile = honest_system_profile(
        session.dataframe, date_column=session.date_column,
        target_column=session.target_column,
    )
    related_names = list(system_profile["related_series"])
    if not related_names:
        raise BacktestExecutionError(
            f"Модель '{model_id}' требует не менее 2 "
            f"endogenous-рядов: в датасете нет числовых колонок кроме "
            f"target '{session.target_column}'"
        )
    endogenous_system = build_endogenous_system(
        {
            session.target_column: [float(v) for v in prepared.series],
            **{
                name: [float(v) for v in session.dataframe[name].tolist()]
                for name in related_names
            },
        },
        timestamps=prepared.labels,
    )
    series_fingerprints = {
        session.target_column: context["fingerprint"],
        **{
            name: series_fingerprint(pd.Series(
                [float(v) for v in session.dataframe[name].tolist()],
                index=pd.to_datetime(prepared.labels),
            ))
            for name in related_names
        },
    }
    # Task 133 (VARX): future-known/static экзогенные регрессоры плана --
    # только для моделей с объявленным exogenous-каналом (VAR); VECM и
    # target-derived признаки честно не потребляются (warning движка).
    definition = MODEL_EXECUTION_REGISTRY.get(model_id)
    supports_exog = bool(
        definition is not None and definition.supports_future_features
    )
    varx_columns: dict[str, list[float]] = {}
    varx_future_known: list[str] = []
    varx_static: list[str] = []
    vector_warnings: list[str] = []
    if plan_obj is not None and supports_exog:
        for spec in plan_obj.features:
            if spec.kind != KIND_EXOGENOUS:
                continue
            if spec.role not in {ROLE_FUTURE_KNOWN, ROLE_STATIC}:
                continue
            if spec.name not in feature_plan_columns:
                continue
            varx_columns[spec.name] = feature_plan_columns[spec.name]
            if spec.role == ROLE_FUTURE_KNOWN:
                varx_future_known.append(spec.name)
            else:
                varx_static.append(spec.name)
    cohort_contract = multivariate_cohort_contract(
        endogenous_system, series_fingerprints=series_fingerprints,
        seasonal_period=int(period),
        exogenous_future_known=tuple(varx_future_known),
        exogenous_static=tuple(varx_static),
    )
    plan = build_backtest_plan(
        session.modeling_artifacts["validation_strategy"],
        n_observations=len(prepared.series),
        fingerprint=context["fingerprint"], target_column=session.target_column,
        seasonal_period=int(period),
        preprocessing_signature=prepared.preprocessing_signature,
        feature_plan=plan_obj, feature_columns=feature_plan_columns,
        objective="multivariate", series_fingerprints=series_fingerprints,
        cohort_contract_override=cohort_contract,
    )
    return endogenous_system, plan, varx_columns, vector_warnings


def _panel_neural_context(
    session, prepared, context: dict[str, Any], *, period: int,
    plan_obj, feature_plan_columns: dict[str, list[float]],
    model_id: str,
) -> tuple[Any, Any, list[str]]:
    """Task 142: контекст панельного исполнения panel-модели (DeepAR).

    Собирает честную панель (target + связанные числовые ряды датасета,
    порядок объявления = порядок датафрейма -- тот же honest-профиль, что
    у endogenous-системы Task 131), нейро-cohort-контракт Task 137
    (neural_cohort_contract: panel=true, n_series, min_series=5 --
    правило моделирования «несколько числовых колонок одного объекта не
    выдаются за панель» продублировано гейтом n_series) и план
    objective="level_forecast" с cohort_contract_override -- panel-cohort
    изолирован от univariate-планов на тех же folds (честный comparison).
    Возвращает (endogenous_system, backtest_plan, warnings).
    """
    from apps.api.model_impls.deepar import DEEPAR_LOSS_KEY, DEEPAR_MIN_SERIES
    from apps.api.neural_contract import (
        NeuralTrainingConfig,
        build_exogenous_plan,
        interval_levels_for_alpha,
        neural_cohort_contract,
    )

    system_profile = honest_system_profile(
        session.dataframe, date_column=session.date_column,
        target_column=session.target_column,
    )
    related_names = list(system_profile["related_series"])
    n_series = 1 + len(related_names)
    if n_series < DEEPAR_MIN_SERIES:
        raise BacktestExecutionError(
            f"Модель '{model_id}' требует панель из min_series="
            f"{DEEPAR_MIN_SERIES} рядов, в датасете числовых рядов "
            f"{n_series} (target '{session.target_column}' + related); "
            "несколько числовых колонок одного объекта не выдаются за "
            "панель (честность Task 142)"
        )
    endogenous_system = build_endogenous_system(
        {
            session.target_column: [float(v) for v in prepared.series],
            **{
                name: [float(v) for v in session.dataframe[name].tolist()]
                for name in related_names
            },
        },
        timestamps=prepared.labels,
    )
    series_fingerprints = {
        session.target_column: context["fingerprint"],
        **{
            name: series_fingerprint(pd.Series(
                [float(v) for v in session.dataframe[name].tolist()],
                index=pd.to_datetime(prepared.labels),
            ))
            for name in related_names
        },
    }
    definition = MODEL_EXECUTION_REGISTRY.get(model_id)
    if definition is None or not definition.runtime_available():
        raise BacktestExecutionError(
            f"Модель '{model_id}' недоступна для панельного исполнения"
        )
    cohort_contract = neural_cohort_contract(
        fingerprint=context["fingerprint"],
        n_series=n_series,
        min_series=DEEPAR_MIN_SERIES,
        exogenous=build_exogenous_plan(pd.DataFrame(
            {"unique_id": [], "ds": [], "y": []})),
        interval=interval_levels_for_alpha(0.05),
        # Task 142a: cohort-контракт декларирует ФАКТИЧЕСКУЮ
        # probabilistic-поверхность среза (distribution-голова;
        # единый источник истины ключа -- DEEPAR_LOSS_KEY адаптера)
        loss=DEEPAR_LOSS_KEY,
        config=NeuralTrainingConfig(seed=0, max_steps=1),
    )
    plan = build_backtest_plan(
        session.modeling_artifacts["validation_strategy"],
        n_observations=len(prepared.series),
        fingerprint=context["fingerprint"], target_column=session.target_column,
        seasonal_period=int(period),
        preprocessing_signature=prepared.preprocessing_signature,
        feature_plan=plan_obj, feature_columns=feature_plan_columns,
        series_fingerprints=series_fingerprints,
        cohort_contract_override=cohort_contract,
    )
    return endogenous_system, plan, []


def _volatility_context(
    session, prepared, context: dict[str, Any], *, period: int,
    returns_method: str,
) -> tuple[Any, Any]:
    """Task 135: контекст volatility-исполнения (контракт Task 134).

    Честная проводка без скрытого выбора:
    - prices = prepared.series (сырой source-ряд; преобразования уровня
      НЕ применяются: target волатильности -- условная дисперсия returns
      ИСХОДНОГО ряда, метод фиксирует returns_method запроса);
    - returns строятся контрактной price_to_returns (method -- обязательный
      keyword), VolatilityTarget валидирует сетку и анти-тампер;
    - валидационная стратегия ПЕРЕСОБИРАЕТСЯ на пространстве returns
      (n_prices - 1 наблюдений, тот же horizon/gap/splits/train_window):
      folds честно индексируют returns-ряд;
    - cohort-контракт -- volatility_cohort_contract (objective="volatility",
      primary=qlike, realized proxy, EWMA-baseline с decay).
    Возвращает (volatility_target, backtest_plan).
    """
    from apps.api.volatility_contract import (
        build_volatility_target,
        price_to_returns,
        volatility_cohort_contract,
    )

    level_validation = session.modeling_artifacts["validation_strategy"]
    prices = [float(value) for value in prepared.series]
    labels = [str(value) for value in prepared.labels]
    returns = price_to_returns(prices, method=returns_method)
    returns_frame = pd.DataFrame({
        session.date_column or "__date__": labels[1:],
        "__returns__": returns,
    })
    returns_validation = build_eda_validation_strategy(
        returns_frame, "__returns__",
        strategy=str(level_validation["strategy"]),
        horizon=int(level_validation["horizon"]),
        n_splits=int(level_validation.get("effective_splits")
                     or level_validation.get("requested_splits") or 1),
        gap=int(level_validation["gap"]),
        train_window=int(level_validation.get("train_window") or 60),
    )
    if not returns_validation.get("applicable"):
        raise BacktestExecutionError(
            "Валидационная стратегия неприменима к доходностям: "
            f"{returns_validation.get('reason')}"
        )
    target = build_volatility_target(
        prices, method=returns_method, timestamps=labels,
    )
    cohort = volatility_cohort_contract(
        target_column=session.target_column,
        fingerprint=context["fingerprint"],
        returns_method=returns_method,
        n_returns=target.n_returns,
        seasonal_period=int(period),
    )
    plan = build_backtest_plan(
        returns_validation, n_observations=target.n_returns,
        fingerprint=context["fingerprint"], target_column=session.target_column,
        seasonal_period=int(period),
        preprocessing_signature="none",
        objective="volatility",
        series_fingerprints={session.target_column: context["fingerprint"]},
        cohort_contract_override=cohort,
    )
    return target, plan


def _trace_backtest(
    raw: dict[str, Any], *, model_id: str, params: dict[str, Any],
    params_source: Literal["model_default", "tuning"], tuning_id: Optional[str] = None,
) -> BacktestResponse:
    """Attach immutable execution and OOF lineage to a backtest payload."""
    payload = dict(raw)
    payload.update({
        "run_id": str(uuid4()),
        "params": dict(params),
        "params_source": params_source,
        "parameter_signature": parameter_signature(model_id, params),
        "tuning_id": tuning_id,
        "oof_signature": oof_signature(payload.get("oof_predictions") or []),
    })
    return BacktestResponse(**payload)


def _invalidate_forecasts(session) -> None:
    """Прогнозы -- производные артефакты Model Card: уходят вместе с ней.

    Линейный lineage (fingerprint карты vs текущий ряд) уже сделал бы каждый
    старый прогноз неисполнимым; удаляем артефакты и сбрасываем стадию
    forecasting, чтобы честный статус пайплайна не противоречил артефактам.
    """
    if session.modeling_artifacts.pop("forecasts", None):
        session.stages["forecasting"] = "pending"


def _invalidate_after_model_run(session, model_id: str) -> None:
    """Remove every artifact that depended on an older OOF execution."""
    session.modeling_artifacts.setdefault("diagnostics", {}).pop(model_id, None)
    session.modeling_artifacts.pop("comparison", None)
    session.modeling_artifacts.pop("selection_analysis", None)
    session.modeling_artifacts.pop("ensemble_backtests", None)
    session.modeling_artifacts.pop("ensemble_diagnostics", None)
    session.modeling_artifacts.pop("selection", None)
    session.modeling_artifacts["model_cards"] = {}
    _invalidate_forecasts(session)
    session.modeling_pipeline["diagnostics"] = "in_progress"
    for stage in ("comparison", "selection", "model_card"):
        session.modeling_pipeline[stage] = "pending"


def _invalidate_after_diagnostics(session) -> None:
    """Diagnostics are a comparison input, so every downstream artifact is stale."""
    session.modeling_artifacts.pop("comparison", None)
    session.modeling_artifacts.pop("selection_analysis", None)
    session.modeling_artifacts.pop("ensemble_backtests", None)
    session.modeling_artifacts.pop("ensemble_diagnostics", None)
    session.modeling_artifacts.pop("selection", None)
    session.modeling_artifacts["model_cards"] = {}
    _invalidate_forecasts(session)
    session.modeling_pipeline["comparison"] = "in_progress"
    for stage in ("selection", "model_card"):
        session.modeling_pipeline[stage] = "pending"


def _ensure_execution_scope(session) -> Optional[dict[str, Any]]:
    """Build the immutable candidate scope used to decide stage completeness."""
    candidates_artifact = session.modeling_artifacts.get("candidates") or {}
    candidates = candidates_artifact.get("candidates") or []
    if not candidates:
        return None
    required = sorted({
        str(item["model_id"])
        for item in candidates
        if "backtest" in (item.get("available_actions") or [])
    })
    families = {
        str(item["model_id"]): str(item.get("family_id") or "")
        for item in candidates
    }
    previous = session.modeling_artifacts.get("execution_scope") or {}
    exclusions = {
        model_id: value
        for model_id, value in (previous.get("backtest_exclusions") or {}).items()
        if model_id in required and families.get(model_id) != "baselines"
    }
    tuning_skips = {
        model_id: value
        for model_id, value in (previous.get("tuning_skips") or {}).items()
        if model_id in required and model_id in PRODUCTION_TUNING_MODEL_IDS
    }
    scope = {
        "capability_contract_version": MODELING_CAPABILITY_CONTRACT_VERSION,
        "execution_contract_version": MODEL_EXECUTION_CONTRACT_VERSION,
        "objective": "level_forecast",
        "required_backtest_model_ids": required,
        "backtest_exclusions": exclusions,
        "tuning_skips": tuning_skips,
    }
    session.modeling_artifacts["execution_scope"] = scope
    return scope


def _refresh_execution_readiness(session) -> Optional[dict[str, Any]]:
    """Derive pipeline statuses from the complete scope, never from one success."""
    scope = _ensure_execution_scope(session)
    if scope is None:
        return None
    required = set(scope["required_backtest_model_ids"])
    excluded = set(scope["backtest_exclusions"])
    included = required - excluded
    backtests = session.modeling_artifacts.get("backtests") or {}
    completed = {
        model_id for model_id in included
        if (backtests.get(model_id) or {}).get("status") == "success"
    }
    pending = sorted(included - completed)
    candidates = (session.modeling_artifacts.get("candidates") or {}).get("candidates") or []
    families = {str(item["model_id"]): item.get("family_id") for item in candidates}
    baselines = {model_id for model_id in included if families.get(model_id) == "baselines"}
    pending_baselines = sorted(baselines - completed)
    tunable = completed & set(PRODUCTION_TUNING_MODEL_IDS)
    tuning = session.modeling_artifacts.get("tuning") or {}
    tuning_skips = set(scope["tuning_skips"])
    pending_tuning = sorted(tunable - set(tuning) - tuning_skips)
    diagnostics = session.modeling_artifacts.get("diagnostics") or {}
    completed_diagnostics = {
        model_id for model_id in completed
        if model_id in diagnostics
        and _diagnostics_matches_backtest(diagnostics[model_id], backtests[model_id])
    }
    pending_diagnostics = sorted(completed - completed_diagnostics)

    scope.update({
        "included_backtest_model_ids": sorted(included),
        "completed_backtest_model_ids": sorted(completed),
        "pending_backtest_model_ids": pending,
        "completed_tuning_model_ids": sorted(tunable & set(tuning)),
        "pending_tuning_model_ids": pending_tuning,
        "completed_diagnostics_model_ids": sorted(completed_diagnostics),
        "pending_diagnostics_model_ids": pending_diagnostics,
    })
    session.modeling_pipeline["baseline_estimation"] = (
        "done" if baselines and not pending_baselines else "in_progress"
    )
    session.modeling_pipeline["backtest"] = (
        "done" if required and not pending else "in_progress"
    )
    if session.modeling_pipeline["backtest"] == "done":
        session.modeling_pipeline["tuning"] = "done" if not pending_tuning else "in_progress"
        session.modeling_pipeline["diagnostics"] = (
            "done" if completed and not pending_diagnostics else "in_progress"
        )
    else:
        session.modeling_pipeline["tuning"] = "pending"
        session.modeling_pipeline["diagnostics"] = "pending"
    if "comparison" not in session.modeling_artifacts:
        session.modeling_pipeline["comparison"] = "pending"
    if (
        "selection_analysis" not in session.modeling_artifacts
        and "selection" not in session.modeling_artifacts
    ):
        session.modeling_pipeline["selection"] = "pending"
    if not session.modeling_artifacts.get("model_cards"):
        session.modeling_pipeline["model_card"] = "pending"
    return scope


def _get_session(request: Request, response: Response):
    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    return store, store.get_or_create(session_id)


def _tuning_job_signature(
    *, model_id: str, cohort_id: str, selected_grid: list[dict[str, Any]],
    metric: str, random_state: int,
) -> str:
    encoded = json.dumps({
        "model_id": model_id, "cohort_id": cohort_id,
        "selected_grid": selected_grid, "metric": metric,
        "random_state": random_state,
    }, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _notify_modeling_print(request, session, response, result, stage):
    body = result.model_dump(mode='json') if hasattr(result, 'model_dump') else result
    _promotion.notify_visual_result(request, session,
        view_ids=('modeling.workflow.overview',), response=body,
        params={'modeling_stage': stage}, http_response=response,
        computed_at=body.get('created_at') or body.get('generated_at') or (body.get('card') or {}).get('created_at'))


@router.get("/context")
def get_modeling_context(
    request: Request,
    response: Response,
    horizon: Optional[int] = Query(None, ge=1, le=10000),
    strategy: Optional[Literal["expanding", "sliding", "single"]] = None,
    n_splits: Optional[int] = Query(None, ge=1, le=20),
    gap: Optional[int] = Query(None, ge=0, le=10000),
    train_window: Optional[int] = Query(None, ge=2, le=100000),
):
    store, session = _get_session(request, response)
    previous_pipeline = deepcopy(session.modeling_pipeline)
    previous_artifacts = deepcopy(session.modeling_artifacts)
    saved = session.modeling_artifacts.get("validation_strategy") or session.eda_validation_strategy
    if saved.get("column") not in {None, session.target_column}:
        saved = {}
    from apps.api.scientific import bounded_default
    context = _context(
        session,
        horizon=horizon if horizon is not None else int(saved.get("horizon") or bounded_default("horizon", 12)),
        strategy=strategy or saved.get("strategy") or "expanding",
        n_splits=n_splits if n_splits is not None else int(
            saved.get("requested_splits") or saved.get("n_splits") or bounded_default("folds", 5)
        ),
        gap=gap if gap is not None else int(saved.get("gap") or 0),
        train_window=(
            train_window if train_window is not None else int(saved.get("train_window") or 60)
        ),
        require_ready=False,
    )
    _prepare_state(session, context, refresh_contract=True)
    if (
        session.modeling_pipeline != previous_pipeline
        or session.modeling_artifacts != previous_artifacts
    ):
        store.save(session)
    # PGV-12: freeze карточек трассируемости из фактического контекста
    # (best-effort; checkpoint refs -- из context.checkpoint без
    # фабрикации).
    _promotion.notify_visual_result(
        request, session,
        view_ids=("modeling.traceability.cards",),
        response=context,
        params={"node_filter": None},
        http_response=response,
    )
    return context


class FeatureRegressorDeclaration(BaseModel):
    """Объявление произвольного fold-local регрессора (Task 124).

    Роль выводится из ``known_in_advance``/``static`` тем же единственным
    авторитетом, что и в каталоге генерации признаков (Task 126).
    """

    column: str = Field(..., min_length=1)
    known_in_advance: bool
    static: bool = False


class FeatureRegressorsRequest(BaseModel):
    regressors: list[FeatureRegressorDeclaration] = Field(
        default_factory=list, max_length=64,
    )


class FeatureRegressorsResponse(BaseModel):
    regressors: list[FeatureRegressorDeclaration]
    warnings: list[str] = Field(default_factory=list)


def _normalize_regressor(item: FeatureRegressorDeclaration) -> dict[str, Any]:
    return {
        "column": item.column,
        "known_in_advance": item.known_in_advance,
        "static": item.static,
    }


@router.get("/feature-regressors", response_model=FeatureRegressorsResponse)
def get_modeling_feature_regressors(request: Request, response: Response):
    """Текущие объявления произвольных регрессоров supervised-моделей."""
    store, session = _get_session(request, response)
    return FeatureRegressorsResponse(regressors=[
        FeatureRegressorDeclaration(**dict(item))
        for item in session.modeling_feature_regressors
    ])


@router.put("/feature-regressors", response_model=FeatureRegressorsResponse)
def set_modeling_feature_regressors(
    payload: FeatureRegressorsRequest, request: Request, response: Response,
):
    """Заменить список произвольных регрессоров целиком (Task 124).

    Валидация fail-closed против активного датасета: колонка существует,
    числовая (Prophet add_regressor принимает только числа), не является
    моделируемой целью; static-объявление обязано быть константой по ряду.
    Дубликаты имён запрещены.  Смена объявлений меняет FeaturePlan
    fingerprint и cohort_id, поэтому reuse-логика автоматически инвалидирует
    бэктесты/тюнинг прошлых cohort'ов -- тихого переиспользования нет.
    """
    store, session = _get_session(request, response)
    seen: set[str] = set()
    for item in payload.regressors:
        if item.column in seen:
            raise HTTPException(
                status_code=422,
                detail=f"Дубликат объявления регрессора '{item.column}'",
            )
        seen.add(item.column)
        if item.static and not item.known_in_advance:
            raise HTTPException(
                status_code=422,
                detail=f"Регрессор '{item.column}': static-роль требует "
                    "known_in_advance=True",
            )
    if payload.regressors:
        frame = session.dataframe
        if frame is None:
            raise HTTPException(status_code=404, detail="В сессии нет активного датасета")
        if not session.target_column:
            raise HTTPException(
                status_code=422,
                detail="Моделируемая цель не выбрана: объявление регрессоров "
                    "доступно после выбора target",
            )
        for item in payload.regressors:
            if item.column == session.target_column:
                raise HTTPException(
                    status_code=422,
                    detail=f"Колонка '{item.column}' является моделируемой целью "
                        "и не может быть регрессором",
                )
            if item.column not in frame.columns:
                raise HTTPException(
                    status_code=422,
                    detail=f"Колонка '{item.column}' отсутствует в датасете",
                )
            if not pd.api.types.is_numeric_dtype(frame[item.column]):
                raise HTTPException(
                    status_code=422,
                    detail=f"Колонка '{item.column}' не числовая: regressor-канал "
                        "Prophet принимает только числовые регрессоры",
                )
            if item.static:
                values = frame[item.column].dropna().unique()
                if len(values) > 1:
                    raise HTTPException(
                        status_code=422,
                        detail=f"Static-регрессор '{item.column}' не константен "
                            "по ряду: static-роль требует построчного постоянства",
                    )
    session.modeling_feature_regressors = [
        _normalize_regressor(item) for item in payload.regressors
    ]
    session.touch()
    store.save(session)
    return FeatureRegressorsResponse(regressors=payload.regressors)


@router.get("/state")
def get_modeling_state(request: Request, response: Response):
    store, session = _get_session(request, response)
    previous_pipeline = deepcopy(session.modeling_pipeline)
    previous_artifacts = deepcopy(session.modeling_artifacts)
    stale = False
    try:
        context = _context(session, require_ready=False)
        _prepare_state(session, context)
        _refresh_execution_readiness(session)
        if (
            session.modeling_pipeline != previous_pipeline
            or session.modeling_artifacts != previous_artifacts
        ):
            store.save(session)
    except HTTPException:
        stale = bool(session.modeling_artifacts)
    state_response = {
        "pipeline": session.modeling_pipeline,
        "artifacts": session.modeling_artifacts,
        "stale": stale,
    }
    # PGV-12: freeze научных таблиц workflow из фактического ответа
    # (best-effort; AC06 -- экспорт не пересчитывает состояние).
    _promotion.notify_visual_result(
        request, session,
        view_ids=("modeling.workflow.overview", "modeling.backtest.oof", "modeling.backtest.comparison"),
        response=state_response,
        params={"family_filter": None, "cohort": None},
        http_response=response,
    )
    return state_response


@router.post("/candidates", response_model=CandidatesResponse)
def generate_modeling_candidates(
    payload: ModelingCandidatesRequest,
    request: Request,
    response: Response,
):
    store, session = _get_session(request, response)
    from apps.api.scientific import bounded_default
    context = _context(
        session, strategy=payload.strategy,
        horizon=payload.horizon if "horizon" in payload.model_fields_set else bounded_default("horizon", payload.horizon),
        n_splits=payload.n_splits if "n_splits" in payload.model_fields_set else bounded_default("folds", payload.n_splits), gap=payload.gap,
        train_window=payload.train_window,
    )
    _prepare_state(session, context, refresh_contract=True)
    result = _compute_candidates(CandidatesRequest(
        profile=DataProfileRequest(**context["profile"]),
        min_level=payload.min_level,
    ))
    from apps.api.scientific import filter_candidates
    result = filter_candidates(request, result)
    runnable = set(context["runnable_shortlist"])
    matrix_models = {
        item["model_id"]: item for item in context["model_matrix"].get("models", [])
    }
    # Ограничения EDA применяются ко всему каталогу, иначе реализованная, но
    # противопоказанная модель могла бы получить кнопку запуска в режиме all.
    for candidate in result.catalog:
        if candidate.platform_status != "ready" or candidate.model_id in runnable:
            continue
        matrix_item = matrix_models.get(candidate.model_id, {})
        reasons = matrix_item.get("blocking_reasons") or matrix_item.get("cautions") or []
        candidate.available_actions = []
        candidate.blocking_reason = (
            "; ".join(str(reason) for reason in reasons)
            or "Модель реализована, но заблокирована матрицей применимости для текущего ряда."
        )
        candidate.stage_capabilities = {
            stage: ModelStageCapability(**capability)
            for stage, capability in model_stage_capabilities(
                candidate.model_id, candidate.family_id,
                included=False, blocking_reason=candidate.blocking_reason,
            ).items()
        }
    catalog_by_id = {candidate.model_id: candidate for candidate in result.catalog}
    result.candidates = [catalog_by_id[candidate.model_id] for candidate in result.candidates]
    result.statistics.runnable_candidates = sum(
        "backtest" in candidate.available_actions for candidate in result.candidates
    )
    result.statistics.catalog_only_candidates = sum(
        candidate.platform_status == "catalog_only" for candidate in result.catalog
    )
    result.statistics.blocked_candidates = sum(
        candidate.platform_status == "ready" and not candidate.available_actions
        for candidate in result.catalog
    )
    session.modeling_artifacts["candidates"] = result.model_dump(mode="json")
    session.modeling_artifacts["runnable_shortlist"] = context["runnable_shortlist"]
    # Candidate generation is also used as an idempotent UI refresh. Preserve
    # auditable exclusions/defaults decisions; _ensure_execution_scope() below
    # filters them against the newly computed runnable capability scope.
    session.modeling_artifacts.setdefault("execution_scope", {
        "capability_contract_version": MODELING_CAPABILITY_CONTRACT_VERSION,
        "execution_contract_version": MODEL_EXECUTION_CONTRACT_VERSION,
        "objective": "level_forecast",
        "required_backtest_model_ids": [],
        "backtest_exclusions": {},
        "tuning_skips": {},
    })
    session.modeling_pipeline["candidate_generation"] = "done"
    _refresh_execution_readiness(session)
    session.touch()
    store.save(session)
    _notify_modeling_print(request, session, response, result, 'candidate_generation')
    return result


@router.post("/baselines")
def bootstrap_modeling_baselines(request: Request, response: Response):
    """Calculate the runnable baseline cohort in one session transaction."""
    store, session = _get_session(request, response)
    context = _action_context(session)
    _prepare_state(session, context)
    runnable = set(
        session.modeling_artifacts.get("runnable_shortlist")
        or context.get("runnable_shortlist", [])
    )
    baseline_ids = [
        model_id for model_id in ("naive", "seasonal_naive", "drift", "mean")
        if model_id in runnable and model_id in PRODUCTION_BACKTEST_MODEL_IDS
    ]
    from apps.api.scientific import baseline_cohort
    baseline_ids = baseline_cohort(request, baseline_ids)
    if not baseline_ids:
        raise HTTPException(
            status_code=409,
            detail="Матрица применимости не содержит исполнимого baseline",
        )
    period = (
        session.modeling_artifacts.get("profile", context["profile"])
        .get("seasonal_periods") or [1]
    )[0]
    validation = session.modeling_artifacts["validation_strategy"]
    prepared = prepare_modeling_target(
        session.dataframe, target_column=session.target_column,
        date_column=session.date_column,
        transformations=session.preprocessing_transformations,
        scaling_recipe=session.preprocessing_scaling_recipe,
    )
    plan_obj, feature_plan_columns, feature_plan_warnings = _session_feature_plan(session, prepared)
    plan = build_backtest_plan(
        validation, n_observations=len(prepared.series),
        fingerprint=context["fingerprint"], target_column=session.target_column,
        seasonal_period=int(period),
        preprocessing_signature=prepared.preprocessing_signature,
        feature_plan=plan_obj, feature_columns=feature_plan_columns,
    )
    saved = session.modeling_artifacts.get("backtests", {})
    reusable = {
        model_id: item for model_id, item in saved.items()
        if model_id in baseline_ids
        and item.get("family_id") == "baselines"
        and item.get("status") == "success"
        and item.get("cohort_id") == plan.cohort_id
        and item.get("run_id")
        and item.get("parameter_signature") == parameter_signature(
            model_id, item.get("params") or {},
        )
        and item.get("oof_signature") == oof_signature(item.get("oof_predictions") or [])
    }
    if set(reusable) == set(baseline_ids):
        _refresh_execution_readiness(session)
        session.touch()
        store.save(session)
        return {
            "status": "success", "cohort_id": plan.cohort_id,
            "backtests": reusable,
            "failures": session.modeling_artifacts.get("baseline_failures", {}),
            "reused": True,
        }
    calculated: dict[str, BacktestResponse] = {}
    failures: dict[str, str] = {}
    for model_id in baseline_ids:
        model_name, family_id = _resolve_model_info(model_id)
        try:
            raw = run_backtest_plan(
                model_id=model_id, model_name=model_name, family_id=family_id,
                series=prepared.series, labels=prepared.labels, plan=plan,
                seasonal_period=int(period), params={},
                preprocessing_warnings=[*prepared.warnings, *feature_plan_warnings],
                fold_preprocessor=prepared.fold_preprocessor,
            )
            calculated[model_id] = _trace_backtest(
                raw, model_id=model_id, params={}, params_source="model_default",
            )
        except (BacktestExecutionError, ValueError, RuntimeError, ArithmeticError) as exc:
            failures[model_id] = str(exc)
    if not calculated:
        session.modeling_artifacts["baseline_failures"] = failures
        session.touch()
        store.save(session)
        detail = next(iter(failures.values()), "нет исполнимых baseline")
        raise HTTPException(
            status_code=422,
            detail=f"Ни один baseline не рассчитан: {detail}",
        )

    for model_id in calculated:
        session.modeling_artifacts.setdefault("diagnostics", {}).pop(model_id, None)
    _invalidate_after_model_run(session, next(iter(calculated)))
    serialized = {
        model_id: result.model_dump(mode="json")
        for model_id, result in calculated.items()
    }
    session.modeling_artifacts.setdefault("backtests", {}).update(serialized)
    session.modeling_artifacts["baseline_failures"] = failures
    if _refresh_execution_readiness(session) is None:
        session.modeling_pipeline["baseline_estimation"] = "done"
        session.modeling_pipeline["backtest"] = "done"
    session.touch()
    store.save(session)
    # C03: промоушен бэктестов в durable-слой (идемпотентный sweep)
    _promotion.notify_modeling_artifacts_updated(request, session)
    return {
        "status": "success", "cohort_id": plan.cohort_id,
        "backtests": serialized, "failures": failures,
    }


@router.post("/backtest", response_model=BacktestResponse)
def run_modeling_backtest(
    payload: ModelingBacktestRequest,
    request: Request,
    response: Response,
):
    store, session = _get_session(request, response)
    context = _action_context(session)
    _prepare_state(session, context)
    if payload.model_id not in PRODUCTION_BACKTEST_MODEL_IDS:
        raise HTTPException(
            status_code=422,
            detail=f"Production backtest для модели '{payload.model_id}' не реализован; фиктивные метрики запрещены",
        )
    runnable = set(session.modeling_artifacts.get("runnable_shortlist") or context.get("runnable_shortlist", []))
    if payload.model_id not in runnable:
        raise HTTPException(
            status_code=422,
            detail=f"Модель '{payload.model_id}' заблокирована матрицей применимости для текущего ряда",
        )
    if payload.train_ratio is not None:
        raise HTTPException(
            status_code=422,
            detail="Ручной train_ratio запрещён: backtest исполняет точные folds из EDA validation strategy",
        )
    period = (session.modeling_artifacts.get("profile", context["profile"]).get("seasonal_periods") or [1])[0]
    periods = _seasonal_periods_list(session.modeling_artifacts.get("profile", context["profile"]))
    model_info = _resolve_model_info(payload.model_id)
    validation = session.modeling_artifacts["validation_strategy"]
    try:
        prepared = prepare_modeling_target(
            session.dataframe, target_column=session.target_column,
            date_column=session.date_column,
            transformations=session.preprocessing_transformations,
            scaling_recipe=session.preprocessing_scaling_recipe,
        )
        plan_obj, feature_plan_columns, feature_plan_warnings = _session_feature_plan(session, prepared)
        definition = MODEL_EXECUTION_REGISTRY.get(payload.model_id)
        vector_run = (
            definition is not None
            and definition.objective == "multivariate"
            and definition.runtime_available()
        )
        # Task 135: volatility-модель исполняется volatility-движком
        # (контракт Task 134); returns_method запроса ОБЯЗАТЕЛЕН --
        # скрытый выбор преобразования цены в returns запрещен.
        volatility_run = (
            definition is not None
            and definition.objective == "volatility"
            and definition.runtime_available()
        )
        # Task 142: panel-модель (DeepAR) исполняется панельным движком --
        # main-движок не передаёт related_series, vector-движок жёстко
        # требует objective=multivariate; панель = target + связанные
        # числовые ряды датасета (честный n_series-гейт в контексте).
        panel_run = (
            definition is not None
            and definition.input_kind == "panel"
            and definition.runtime_available()
        )
        if volatility_run:
            if payload.returns_method is None:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "volatility-модель требует явного returns_method "
                        "(log/simple): скрытый выбор преобразования цены в "
                        "returns запрещен контрактом Task 134"
                    ),
                )
            if payload.returns_method not in {"log", "simple"}:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        f"returns_method={payload.returns_method!r} недопустим: "
                        "допустимы log/simple"
                    ),
                )
        if vector_run:
            # Task 132/133: multivariate-модель исполняется векторным
            # движком; общий helper собирает систему, fingerprints,
            # cohort-контракт (с честной декларацией VARX-канала) и план.
            endogenous_system, plan, varx_columns, vector_extra_warnings = \
                _multivariate_vector_context(
                    session, prepared, context, period=int(period),
                    plan_obj=plan_obj, feature_plan_columns=feature_plan_columns,
                    model_id=payload.model_id,
                )
        elif panel_run:
            # Task 142: panel-модель исполняется панельным движком;
            # helper собирает панель (target + related), нейро-cohort-контракт
            # Task 137 и план objective="level_forecast" с override.
            endogenous_system, plan, panel_extra_warnings = \
                _panel_neural_context(
                    session, prepared, context, period=int(period),
                    plan_obj=plan_obj, feature_plan_columns=feature_plan_columns,
                    model_id=payload.model_id,
                )
        elif volatility_run:
            vol_target, plan = _volatility_context(
                session, prepared, context, period=int(period),
                returns_method=payload.returns_method,
            )
        else:
            plan = build_backtest_plan(
                validation, n_observations=len(prepared.series),
                fingerprint=context["fingerprint"], target_column=session.target_column,
                seasonal_period=int(period),
                preprocessing_signature=prepared.preprocessing_signature,
                feature_plan=plan_obj, feature_columns=feature_plan_columns,
            )
        tuned = session.modeling_artifacts.get("tuning", {}).get(payload.model_id, {})
        tuned_matches = bool(tuned) and tuned.get("cohort_id") == plan.cohort_id
        tuned_params = tuned.get("best_params", {}) if tuned_matches else {}
        preprocessing_warnings = [*prepared.warnings, *feature_plan_warnings]
        if vector_run:
            preprocessing_warnings = [
                *preprocessing_warnings, *vector_extra_warnings,
            ]
        if panel_run:
            preprocessing_warnings = [
                *preprocessing_warnings, *panel_extra_warnings,
            ]
        if volatility_run and (
            prepared.fold_preprocessor is not None
            or prepared.preprocessing_signature != "none"
        ):
            preprocessing_warnings = [
                *preprocessing_warnings,
                "Преобразования уровня не применены volatility-моделью: target -- "
                "условная дисперсия returns исходного ряда "
                f"(method={payload.returns_method}, контракт Task 134).",
            ]
        if tuned and not tuned_params:
            preprocessing_warnings.append(
                "Сохранённые tuned-параметры относятся к другому cohort и не применены."
            )
        # Task 144: модель в мягком окне истории (soft_min <= train первого
        # fold < min_observations) исполняется, но результат снабжается
        # явным предупреждением в warnings (паттерн horizon-warning
        # spec_forecasting2 §5.1). Текст и порог -- единая точка истины
        # (eda_model_matrix.soft_history_warning); для моделей без
        # soft-порога возвращает None, так что все остальные ветки
        # (vector/panel/volatility) не затронуты.
        spec_model = _get_spec().get_model(payload.model_id)
        if spec_model is not None and plan.folds:
            soft_warning = soft_history_warning(
                spec_model, len(plan.folds[0].train_indices),
            )
            if soft_warning:
                preprocessing_warnings.append(soft_warning)
        if volatility_run:
            raw_result = run_volatility_backtest_plan(
                model_id=payload.model_id, model_name=model_info[0],
                family_id=model_info[1],
                target=vol_target, plan=plan,
                seasonal_period=int(period), params=tuned_params,
                preprocessing_warnings=preprocessing_warnings,
            )
        elif vector_run:
            raw_result = run_vector_backtest_plan(
                model_id=payload.model_id, model_name=model_info[0],
                family_id=model_info[1],
                system=endogenous_system, plan=plan,
                seasonal_period=int(period), params=tuned_params,
                exogenous=varx_columns,
                preprocessing_warnings=preprocessing_warnings,
                fold_preprocessor=prepared.fold_preprocessor,
            )
        elif panel_run:
            raw_result = run_panel_backtest_plan(
                model_id=payload.model_id, model_name=model_info[0],
                family_id=model_info[1],
                system=endogenous_system, plan=plan,
                seasonal_period=int(period), params=tuned_params,
                preprocessing_warnings=preprocessing_warnings,
                fold_preprocessor=prepared.fold_preprocessor,
            )
        else:
            raw_result = run_backtest_plan(
                model_id=payload.model_id, model_name=model_info[0], family_id=model_info[1],
                series=prepared.series, labels=prepared.labels,
                plan=plan, seasonal_period=int(period), params=tuned_params,
                seasonal_periods=periods,
                preprocessing_warnings=preprocessing_warnings,
                fold_preprocessor=prepared.fold_preprocessor,
            )
        result = _trace_backtest(
            raw_result, model_id=payload.model_id, params=tuned_params,
            params_source="tuning" if tuned_matches else "model_default",
            tuning_id=tuned.get("tuning_id") if tuned_matches else None,
        )
    except BacktestExecutionError as exc:
        session.modeling_artifacts.setdefault("backtest_failures", {})[payload.model_id] = {
            "model_id": payload.model_id, "cohort_id": getattr(locals().get("plan"), "cohort_id", None),
            "error": str(exc), "failed_at": datetime.now(timezone.utc).isoformat(),
        }
        session.touch()
        store.save(session)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    _invalidate_after_model_run(session, payload.model_id)
    session.modeling_artifacts.setdefault("backtests", {})[payload.model_id] = result.model_dump(mode="json")
    scope = _ensure_execution_scope(session)
    if scope:
        scope["backtest_exclusions"].pop(payload.model_id, None)
    if _refresh_execution_readiness(session) is None:
        if model_info[1] == "baselines":
            session.modeling_pipeline["baseline_estimation"] = "done"
        session.modeling_pipeline["backtest"] = "done"
        session.modeling_pipeline["tuning"] = "done" if tuned_matches else "in_progress"
    session.touch()
    store.save(session)
    # C03: промоушен бэктеста в durable-слой (идемпотентный sweep)
    _promotion.notify_modeling_artifacts_updated(request, session)
    return result


@router.post("/backtest/exclude")
def decide_modeling_backtest_scope(
    payload: ModelingBacktestDecisionRequest,
    request: Request,
    response: Response,
):
    """Explicitly exclude/restore one non-baseline model in the signed run scope."""
    store, session = _get_session(request, response)
    context = _action_context(session)
    _prepare_state(session, context)
    scope = _ensure_execution_scope(session)
    if scope is None or payload.model_id not in scope["required_backtest_model_ids"]:
        raise HTTPException(status_code=409, detail="Модель отсутствует в текущем runnable scope")
    candidate = next(
        item for item in session.modeling_artifacts["candidates"]["candidates"]
        if item["model_id"] == payload.model_id
    )
    if candidate.get("family_id") == "baselines":
        raise HTTPException(status_code=409, detail="Обязательный baseline нельзя исключить")
    if payload.decision == "exclude":
        if not payload.acknowledge or not payload.reason:
            raise HTTPException(
                status_code=409,
                detail="Исключение требует явного подтверждения и причины",
            )
        scope["backtest_exclusions"][payload.model_id] = {
            "reason": payload.reason,
            "acknowledged": True,
            "decided_at": datetime.now(timezone.utc).isoformat(),
        }
        scope["tuning_skips"].pop(payload.model_id, None)
    else:
        scope["backtest_exclusions"].pop(payload.model_id, None)
    _invalidate_after_diagnostics(session)
    refreshed = _refresh_execution_readiness(session)
    session.touch()
    store.save(session)
    return {"model_id": payload.model_id, "decision": payload.decision, "execution_scope": refreshed}


@router.post("/tuning/skip")
def skip_modeling_tuning(
    payload: ModelingTuningSkipRequest,
    request: Request,
    response: Response,
):
    """Record an auditable choice to retain model-default parameters."""
    store, session = _get_session(request, response)
    context = _action_context(session)
    _prepare_state(session, context)
    if payload.model_id not in PRODUCTION_TUNING_MODEL_IDS:
        raise HTTPException(status_code=422, detail="Для модели отдельный production tuning неприменим")
    if not payload.acknowledge:
        raise HTTPException(status_code=409, detail="Пропуск tuning требует явного подтверждения")
    if payload.model_id not in session.modeling_artifacts.get("backtests", {}):
        raise HTTPException(status_code=409, detail="Сначала выполните backtest модели")
    if payload.model_id in session.modeling_artifacts.get("tuning", {}):
        raise HTTPException(status_code=409, detail="Модель уже имеет текущий tuning result")
    scope = _ensure_execution_scope(session)
    if scope is None or payload.model_id not in scope["required_backtest_model_ids"]:
        raise HTTPException(status_code=409, detail="Модель отсутствует в текущем runnable scope")
    scope["tuning_skips"][payload.model_id] = {
        "reason": payload.reason,
        "acknowledged": True,
        "decided_at": datetime.now(timezone.utc).isoformat(),
    }
    _invalidate_after_diagnostics(session)
    refreshed = _refresh_execution_readiness(session)
    session.touch()
    store.save(session)
    # AUDIT-7A (план §15 «skipped имеет обоснование»): reason -- ЭХО
    # запроса в ответе: хук трассы читает payload из ТЕЛА ОТВЕТА --
    # обоснование решения попадает в факт трассы (до задачи ответ reason
    # не возвращал -- в факте оставался только model_id).
    return {
        "model_id": payload.model_id,
        "status": "skipped",
        "reason": payload.reason,
        "execution_scope": refreshed,
    }


@router.post("/tuning/skip-pending")
def skip_all_pending_modeling_tuning(
    payload: ModelingPendingTuningSkipRequest,
    request: Request,
    response: Response,
):
    """Atomically retain defaults for the complete pending tuning scope."""
    store, session = _get_session(request, response)
    context = _action_context(session)
    _prepare_state(session, context)
    if not payload.acknowledge:
        raise HTTPException(
            status_code=409,
            detail="Сохранение defaults для всех моделей требует явного подтверждения",
        )
    scope = _refresh_execution_readiness(session)
    if scope is None:
        raise HTTPException(status_code=409, detail="Execution scope ещё не сформирован")
    pending_backtests = list(scope["pending_backtest_model_ids"])
    if pending_backtests:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Сначала завершите полный backtest scope",
                "pending_backtests": pending_backtests,
            },
        )
    pending_tuning = list(scope["pending_tuning_model_ids"])
    tuning_jobs = [
        *(session.modeling_artifacts.get("tuning_jobs") or {}).values(),
        *(session.modeling_artifacts.get("model_jobs") or {}).values(),
    ]
    active_tuning = sorted({
        str(job.get("model_id"))
        for job in tuning_jobs
        if job.get("status") == "in_progress"
        and job.get("model_id") in pending_tuning
    })
    if active_tuning:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Нельзя сохранить defaults во время выполняющегося tuning",
                "active_tuning": active_tuning,
            },
        )
    if not pending_tuning:
        return {
            "model_ids": [],
            "status": "unchanged",
            "reason": payload.reason,
            "execution_scope": scope,
        }

    decided_at = datetime.now(timezone.utc).isoformat()
    for model_id in pending_tuning:
        scope["tuning_skips"][model_id] = {
            "reason": payload.reason,
            "acknowledged": True,
            "decided_at": decided_at,
        }
    _invalidate_after_diagnostics(session)
    refreshed = _refresh_execution_readiness(session)
    session.touch()
    store.save(session)
    # AUDIT-7A (план §15 «skipped имеет обоснование»): reason -- ЭХО
    # запроса в ответе (тот же класс, что /tuning/skip): обоснование
    # атомарного решения попадает в факт трассы.
    return {
        "model_ids": pending_tuning,
        "status": "skipped",
        "reason": payload.reason,
        "execution_scope": refreshed,
    }


@router.post("/tune", response_model=TuneResponse)
@compute_route
def tune_modeling_candidate(
    payload: ModelingTuneRequest,
    request: Request,
    response: Response,
):
    store, session = _get_session(request, response)
    context = _action_context(session)
    _prepare_state(session, context)
    from apps.api.routers.models import _get_spec
    if payload.model_id not in PRODUCTION_TUNING_MODEL_IDS:
        raise HTTPException(
            status_code=422,
            detail=f"Production tuning для модели '{payload.model_id}' не реализован",
        )
    runnable = set(session.modeling_artifacts.get("runnable_shortlist") or context.get("runnable_shortlist", []))
    if payload.model_id not in runnable:
        raise HTTPException(
            status_code=422,
            detail=f"Модель '{payload.model_id}' заблокирована матрицей применимости для текущего ряда",
        )
    validation = session.modeling_artifacts["validation_strategy"]
    if payload.cv is not None:
        raise HTTPException(
            status_code=422,
            detail="Ручная CV config запрещена: session tuning исполняет точный BacktestPlan из EDA",
        )
    model = _get_spec().get_model(payload.model_id)
    if model is None:
        raise HTTPException(status_code=404, detail=f"Модель '{payload.model_id}' не найдена")
    if model.param_space is None:
        raise HTTPException(status_code=422, detail=f"Для модели '{payload.model_id}' param_space не задан")
    period = (session.modeling_artifacts.get("profile", context["profile"]).get("seasonal_periods") or [1])[0]
    periods = _seasonal_periods_list(session.modeling_artifacts.get("profile", context["profile"]))
    model_info = _resolve_model_info(payload.model_id)
    try:
        prepared = prepare_modeling_target(
            session.dataframe, target_column=session.target_column,
            date_column=session.date_column,
            transformations=session.preprocessing_transformations,
            scaling_recipe=session.preprocessing_scaling_recipe,
        )
        plan_obj, feature_plan_columns, feature_plan_warnings = _session_feature_plan(session, prepared)
        definition = MODEL_EXECUTION_REGISTRY.get(payload.model_id)
        vector_run = (
            definition is not None
            and definition.objective == "multivariate"
            and definition.runtime_available()
        )
        # Task 135: volatility-модель тюнится volatility-движком; метрика
        # ранжирования -- qlike (primary cohort'а) или rmse/mae по realized
        # proxy; returns_method запроса ОБЯЗАТЕЛЕН (Task 134).
        volatility_run = (
            definition is not None
            and definition.objective == "volatility"
            and definition.runtime_available()
        )
        if volatility_run:
            if payload.returns_method is None:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "volatility-модель требует явного returns_method "
                        "(log/simple): скрытый выбор преобразования цены в "
                        "returns запрещен контрактом Task 134"
                    ),
                )
            if payload.returns_method not in {"log", "simple"}:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        f"returns_method={payload.returns_method!r} недопустим: "
                        "допустимы log/simple"
                    ),
                )
        vector_warnings: list[str] = []
        # Task 142: panel-модель тюнится панельным движком (тот же cohort,
        # что и backtest; честный n_series-гейт панели в контексте).
        panel_run = (
            definition is not None
            and definition.input_kind == "panel"
            and definition.runtime_available()
        )
        if vector_run:
            # Task 133: векторный tuning -- каждый trial исполняется
            # векторным движком на EndogenousSystem (тот же cohort, что и
            # backtest; честная декларация VARX-канала в контракте).
            endogenous_system, plan, varx_columns, vector_warnings = \
                _multivariate_vector_context(
                    session, prepared, context, period=int(period),
                    plan_obj=plan_obj, feature_plan_columns=feature_plan_columns,
                    model_id=payload.model_id,
                )
            execution = execute_vector_tuning_plan_with_artifacts(
                model_id=payload.model_id, model_name=model_info[0],
                family_id=model_info[1],
                param_space=model.param_space, system=endogenous_system,
                plan=plan, seasonal_period=int(period),
                max_trials=payload.max_trials,
                metric=payload.metric, random_state=payload.random_state,
                exogenous=varx_columns,
                fold_preprocessor=prepared.fold_preprocessor,
                preprocessing_warnings=[
                    *prepared.warnings, *feature_plan_warnings, *vector_warnings,
                ],
            )
        elif panel_run:
            endogenous_system, plan, panel_warnings = \
                _panel_neural_context(
                    session, prepared, context, period=int(period),
                    plan_obj=plan_obj, feature_plan_columns=feature_plan_columns,
                    model_id=payload.model_id,
                )
            execution = execute_panel_tuning_plan_with_artifacts(
                model_id=payload.model_id, model_name=model_info[0],
                family_id=model_info[1],
                param_space=model.param_space, system=endogenous_system,
                plan=plan, seasonal_period=int(period),
                max_trials=payload.max_trials,
                metric=payload.metric, random_state=payload.random_state,
                fold_preprocessor=prepared.fold_preprocessor,
                preprocessing_warnings=[
                    *prepared.warnings, *feature_plan_warnings, *panel_warnings,
                ],
            )
        elif volatility_run:
            vol_target, plan = _volatility_context(
                session, prepared, context, period=int(period),
                returns_method=payload.returns_method,
            )
            execution = execute_volatility_tuning_plan_with_artifacts(
                model_id=payload.model_id, model_name=model_info[0],
                family_id=model_info[1],
                param_space=model.param_space, target=vol_target,
                plan=plan, seasonal_period=int(period),
                max_trials=payload.max_trials,
                metric=payload.metric, random_state=payload.random_state,
                preprocessing_warnings=[
                    *prepared.warnings,
                    *feature_plan_warnings,
                    *(
                        [
                            "Преобразования уровня не применены volatility-моделью: "
                            "target -- условная дисперсия returns исходного ряда "
                            f"(method={payload.returns_method}, контракт Task 134)."
                        ]
                        if prepared.fold_preprocessor is not None
                        or prepared.preprocessing_signature != "none"
                        else []
                    ),
                ],
            )
        else:
            plan = build_backtest_plan(
                validation, n_observations=len(prepared.series),
                fingerprint=context["fingerprint"], target_column=session.target_column,
                seasonal_period=int(period),
                preprocessing_signature=prepared.preprocessing_signature,
                feature_plan=plan_obj, feature_columns=feature_plan_columns,
            )
            execution = execute_tuning_plan_with_artifacts(
                model_id=payload.model_id, model_name=model_info[0], family_id=model_info[1],
                param_space=model.param_space, series=prepared.series, labels=prepared.labels,
                plan=plan, seasonal_period=int(period), max_trials=payload.max_trials,
                metric=payload.metric, random_state=payload.random_state,
                seasonal_periods=periods,
                fold_preprocessor=prepared.fold_preprocessor,
                preprocessing_warnings=[*prepared.warnings, *feature_plan_warnings],
            )
        result = execution.response
        promoted = _trace_backtest(
            execution.best_backtest, model_id=payload.model_id,
            params=result.best_params, params_source="tuning",
            tuning_id=result.tuning_id,
        )
        result = result.model_copy(update={"promoted_backtest": promoted})
    except BacktestExecutionError as exc:
        session.modeling_artifacts.setdefault("tuning_failures", {})[payload.model_id] = {
            "model_id": payload.model_id,
            "cohort_id": getattr(locals().get("plan"), "cohort_id", None),
            "error": str(exc), "failed_at": datetime.now(timezone.utc).isoformat(),
        }
        session.touch()
        store.save(session)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    _invalidate_after_model_run(session, payload.model_id)
    session.modeling_artifacts.setdefault("backtests", {})[payload.model_id] = promoted.model_dump(mode="json")
    session.modeling_artifacts.setdefault("tuning", {})[payload.model_id] = result.model_dump(mode="json")
    scope = _ensure_execution_scope(session)
    if scope:
        scope["tuning_skips"].pop(payload.model_id, None)
    if _refresh_execution_readiness(session) is None:
        session.modeling_pipeline["tuning"] = "done"
        session.modeling_pipeline["diagnostics"] = "in_progress"
    session.touch()
    store.save(session)
    # C03: промоушен продвинутого бэктеста в durable-слой (sweep)
    _promotion.notify_modeling_artifacts_updated(request, session)
    return result


def _model_job_view(
    session, job: dict[str, Any], *, idempotent_replay: bool = False,
) -> dict[str, Any]:
    view = public_job(job, idempotent_replay=idempotent_replay)
    result_ref = job.get("result_ref") or {}
    if result_ref.get("artifact") == "tuning":
        view["result"] = (
            session.modeling_artifacts.get("tuning", {})
            .get(result_ref.get("model_id"))
        )
    return view


def _model_job_export_view(request, session, response, job, **options):
    shown = _model_job_view(session, job, **options)
    if job.get('status') == 'completed' and shown.get('result'):
        _notify_modeling_print(request, session, response, shown['result'], 'tuning')
    return shown


def _find_replayable_model_job(
    session, *, signature: str, idempotency_key: Optional[str],
) -> Optional[dict[str, Any]]:
    jobs = session.modeling_artifacts.get("model_jobs") or {}
    if idempotency_key:
        keyed = next(
            (item for item in jobs.values()
             if item.get("idempotency_key") == idempotency_key),
            None,
        )
        if keyed and keyed.get("job_signature") != signature:
            raise HTTPException(
                status_code=409,
                detail="Idempotency key уже связан с другим model job plan",
            )
        if keyed and keyed.get("status") in {"in_progress", "completed"}:
            return keyed
    return next(
        (item for item in jobs.values()
         if item.get("job_signature") == signature
         and item.get("status") in {"in_progress", "completed"}),
        None,
    )


def _prepare_tuning_job_inputs(session, context, payload: ModelingJobStartRequest):
    from apps.api.routers.models import _get_spec

    if payload.model_id not in PRODUCTION_TUNING_MODEL_IDS:
        raise HTTPException(
            status_code=422,
            detail=f"Production tuning для модели '{payload.model_id}' не реализован",
        )
    runnable = set(
        session.modeling_artifacts.get("runnable_shortlist")
        or context.get("runnable_shortlist", [])
    )
    if payload.model_id not in runnable:
        raise HTTPException(
            status_code=422,
            detail=f"Модель '{payload.model_id}' заблокирована матрицей применимости для текущего ряда",
        )
    model = _get_spec().get_model(payload.model_id)
    if model is None:
        raise HTTPException(status_code=404, detail=f"Модель '{payload.model_id}' не найдена")
    if model.param_space is None:
        raise HTTPException(
            status_code=422,
            detail=f"Для модели '{payload.model_id}' param_space не задан",
        )
    period = (
        session.modeling_artifacts.get("profile", context["profile"])
        .get("seasonal_periods") or [1]
    )[0]
    periods = _seasonal_periods_list(session.modeling_artifacts.get("profile", context["profile"]))
    prepared = prepare_modeling_target(
        session.dataframe, target_column=session.target_column,
        date_column=session.date_column,
        transformations=session.preprocessing_transformations,
        scaling_recipe=session.preprocessing_scaling_recipe,
    )
    plan_obj, feature_plan_columns, feature_plan_warnings = _session_feature_plan(session, prepared)
    plan = build_backtest_plan(
        session.modeling_artifacts["validation_strategy"],
        n_observations=len(prepared.series), fingerprint=context["fingerprint"],
        target_column=session.target_column, seasonal_period=int(period),
        preprocessing_signature=prepared.preprocessing_signature,
        feature_plan=plan_obj, feature_columns=feature_plan_columns,
    )
    try:
        grid = prepare_tuning_grid(
            model.param_space, max_trials=payload.max_trials,
            metric=payload.metric, random_state=payload.random_state,
        )
    except BacktestExecutionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    descriptor = MODEL_EXECUTION_REGISTRY.describe(payload.model_id)
    policy = resource_policy_for(descriptor["resource_capabilities"])
    if not descriptor.get("deterministic", False):
        raise HTTPException(
            status_code=422,
            detail=f"Model job '{payload.model_id}' не гарантирует deterministic seed",
        )
    if policy["gpu"] == "required" and not gpu_runtime_available():
        raise HTTPException(
            status_code=422,
            detail=f"Model job '{payload.model_id}' требует GPU runtime",
        )
    return model, int(period), periods, prepared, plan, grid, descriptor, policy


@router.post("/jobs/start")
def start_modeling_job(
    payload: ModelingJobStartRequest,
    request: Request,
    response: Response,
):
    """Create or resume one deterministic, persistent long-running model job."""
    store, session = _get_session(request, response)
    context = _action_context(session)
    _prepare_state(session, context)
    _, _, _, _, plan, grid, descriptor, policy = _prepare_tuning_job_inputs(
        session, context, payload,
    )
    work_plan = [
        {
            "trial_index": index,
            "params": params,
            "execution_contract_signature": descriptor["signature"],
        }
        for index, params in enumerate(grid.selected)
    ]
    signature = job_signature(
        operation=payload.operation, model_id=payload.model_id,
        cohort_id=plan.cohort_id, work_plan=work_plan,
        random_state=payload.random_state, resource_policy=policy,
    )
    replay = _find_replayable_model_job(
        session, signature=signature, idempotency_key=payload.idempotency_key,
    )
    if replay:
        return _model_job_export_view(request, session, response, replay, idempotent_replay=True)

    now = utc_now().isoformat()
    job_id = model_job_id(request,session,signature,payload.idempotency_key)
    job = {
        "job_id": job_id,
        "job_signature": signature,
        "contract_version": MODEL_JOB_CONTRACT_VERSION,
        "operation": payload.operation,
        "model_id": payload.model_id,
        "cohort_id": plan.cohort_id,
        "dependency_group": descriptor["dependency_group"],
        "execution_contract_signature": descriptor["signature"],
        "resource_policy": policy,
        "random_state": payload.random_state,
        "idempotency_key": payload.idempotency_key,
        "selected_grid": grid.selected,
        "grid_size": grid.grid_size,
        "truncated": grid.truncated,
        "metric": payload.metric,
        "next_step": 0,
        "total_steps": len(grid.selected),
        "folds_per_step": len(plan.folds),
        "epochs_per_step": 0,
        "progress_phase": "trials",
        "trials": [],
        "failures": [],
        "best_metric": None,
        "best_backtest": None,
        "duration_ms": 0.0,
        "status": "in_progress",
        "result_ref": None,
        "error": None,
        "cancellation": None,
        "created_at": now,
        "updated_at": now,
        "deadline_at": deadline_iso(
            total_timeout_seconds=policy["total_timeout_seconds"],
        ),
    }
    jobs = session.modeling_artifacts.setdefault("model_jobs", {})
    jobs[job_id] = job
    scope = _ensure_execution_scope(session)
    if scope:
        scope["tuning_skips"].pop(payload.model_id, None)
    if _refresh_execution_readiness(session) is None:
        session.modeling_pipeline["tuning"] = "in_progress"
    session.touch()
    try:
        job = persist_model_job(request,store,session,job,family="model_jobs",plan=plan)
    except SessionConflictError:
        current = store.get(session.session_id)
        if current is not None:
            replay = _find_replayable_model_job(
                current, signature=signature,
                idempotency_key=payload.idempotency_key,
            )
            if replay:
                return _model_job_export_view(request, current, response, replay, idempotent_replay=True)
        raise
    return _model_job_export_view(request, session, response, job)


@router.get("/jobs/{job_id}")
def get_modeling_job(job_id: str, request: Request, response: Response):
    """Read persisted progress so a client can resume after reload/restart."""
    _, session = _get_session(request, response)
    job = (session.modeling_artifacts.get("model_jobs") or {}).get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Model job не найден или устарел")
    return _model_job_export_view(request, session, response, job)


@router.post("/jobs/{job_id}/cancel")
def cancel_modeling_job(
    job_id: str,
    payload: ModelingJobCancelRequest,
    request: Request,
    response: Response,
):
    """Persist cooperative cancellation between bounded work units."""
    store, session = _get_session(request, response)
    job = (session.modeling_artifacts.get("model_jobs") or {}).get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Model job не найден или устарел")
    if job.get("status") == "completed":
        raise HTTPException(status_code=409, detail="Завершённый model job нельзя отменить")
    if job.get("status") == "cancelled":
        return _model_job_export_view(request, session, response, job, idempotent_replay=True)
    now = utc_now().isoformat()
    job["status"] = "cancelled"
    job["updated_at"] = now
    job["cancellation"] = {"reason": payload.reason, "cancelled_at": now}
    session.touch()
    try:
        cancel_model(request,store,session,job)
    except SessionConflictError:
        current = store.get(session.session_id)
        latest = (
            (current.modeling_artifacts.get("model_jobs") or {}).get(job_id)
            if current is not None else None
        )
        if latest and latest.get("status") == "cancelled":
            return _model_job_export_view(request, current, response, latest, idempotent_replay=True)
        raise
    return _model_job_export_view(request, session, response, job)


@router.post("/jobs/{job_id}/step")
@model_step("model_jobs")
def step_modeling_job(
    job_id: str,
    payload: ModelingJobStepRequest,
    request: Request,
    response: Response,
):
    """Execute one bounded work unit and atomically checkpoint its progress."""
    store, session = _get_session(request, response)
    job = (session.modeling_artifacts.get("model_jobs") or {}).get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Model job не найден или устарел")
    if job.get("status") == "completed":
        return _model_job_export_view(request, session, response, job, idempotent_replay=True)
    if job.get("status") in {"cancelled", "failed", "stale"}:
        raise HTTPException(
            status_code=409,
            detail=f"Model job имеет terminal status={job.get('status')}",
        )
    current_step = int(job.get("next_step", 0))
    if payload.expected_step < current_step:
        return _model_job_export_view(request, session, response, job, idempotent_replay=True)
    if payload.expected_step > current_step:
        raise HTTPException(
            status_code=409,
            detail=f"Model job ожидает step {current_step}, получен {payload.expected_step}",
        )
    if deadline_expired(job):
        job["status"] = "failed"
        job["error"] = "Превышен общий timeout model job"
        job["updated_at"] = utc_now().isoformat()
        session.touch()
        store.save(session)
        raise HTTPException(status_code=408, detail=job["error"])

    context = _action_context(session)
    _prepare_state(session, context)
    replay_payload = ModelingJobStartRequest(
        operation="tuning", model_id=job["model_id"],
        max_trials=max(1, int(job["total_steps"])), metric=job["metric"],
        random_state=int(job["random_state"]),
        idempotency_key=job.get("idempotency_key"),
    )
    _, period, periods, prepared, plan, _, descriptor, policy = _prepare_tuning_job_inputs(
        session, context, replay_payload,
    )
    work_plan = [
        {
            "trial_index": index,
            "params": params,
            "execution_contract_signature": descriptor["signature"],
        }
        for index, params in enumerate(job["selected_grid"])
    ]
    expected_signature = job_signature(
        operation=job["operation"], model_id=job["model_id"],
        cohort_id=plan.cohort_id, work_plan=work_plan,
        random_state=job["random_state"], resource_policy=policy,
    )
    if (
        plan.cohort_id != job.get("cohort_id")
        or descriptor["signature"] != job.get("execution_contract_signature")
        or expected_signature != job.get("job_signature")
    ):
        job["status"] = "stale"
        job["error"] = "EDA cohort, adapter или resource policy изменились"
        job["updated_at"] = utc_now().isoformat()
        session.touch()
        store.save(session)
        raise HTTPException(status_code=409, detail=f"{job['error']}; запустите job заново")

    model_name, family_id = _resolve_model_info(job["model_id"])
    params = job["selected_grid"][current_step]
    wall_started = time.monotonic()
    cpu_started = time.process_time()
    try:
        trial, raw_backtest = worker_execute_trial(
            model_id=job["model_id"], model_name=model_name, family_id=family_id,
            params=params, series=prepared.series, labels=prepared.labels,
            plan=plan, seasonal_period=period, metric=job["metric"],
            seasonal_periods=periods,
            fold_preprocessor=prepared.fold_preprocessor,
            preprocessing_warnings=prepared.warnings,
            random_state=int(job["random_state"]),
        )
        elapsed_seconds = time.monotonic() - wall_started
        cpu_seconds = time.process_time() - cpu_started
        memory_mb = process_memory_mb()
        if elapsed_seconds > float(policy["step_timeout_seconds"]):
            raise BacktestExecutionError("Work unit превысил step timeout")
        if cpu_seconds > float(policy["step_timeout_seconds"]):
            raise BacktestExecutionError("Work unit превысил CPU time budget")
        if memory_mb > float(policy["memory_limit_mb"]):
            raise BacktestExecutionError("Work unit превысил memory budget")
        job["trials"].append(trial.model_dump(mode="json"))
        metric_value = float(getattr(trial.metrics, job["metric"]))
        if job.get("best_metric") is None or metric_value < float(job["best_metric"]):
            job["best_metric"] = metric_value
            job["best_backtest"] = raw_backtest
    except (BacktestExecutionError, ValueError, RuntimeError, ArithmeticError) as exc:
        job["failures"].append(f"params={params}: {exc}")
    job["duration_ms"] = float(job.get("duration_ms", 0.0)) + (
        time.monotonic() - wall_started
    ) * 1000
    job["next_step"] = current_step + 1
    job["updated_at"] = utc_now().isoformat()

    if job["next_step"] >= int(job["total_steps"]):
        try:
            execution = finalize_tuning_plan_with_artifacts(
                model_id=job["model_id"], model_name=model_name,
                family_id=family_id,
                trials=[TuneTrialResult(**item) for item in job["trials"]],
                trial_backtests=[], failures=job["failures"],
                grid_size=job["grid_size"], selected_count=job["total_steps"],
                truncated=job["truncated"], plan=plan, metric=job["metric"],
                duration_ms=job["duration_ms"],
                fold_preprocessor=prepared.fold_preprocessor,
                preprocessing_warnings=prepared.warnings,
                best_backtest=job.get("best_backtest"),
            )
        except BacktestExecutionError as exc:
            job["status"] = "failed"
            job["error"] = str(exc)
        else:
            result = execution.response
            promoted = _trace_backtest(
                execution.best_backtest, model_id=job["model_id"],
                params=result.best_params, params_source="tuning",
                tuning_id=result.tuning_id,
            )
            result = result.model_copy(update={"promoted_backtest": promoted})
            _invalidate_after_model_run(session, job["model_id"])
            session.modeling_artifacts.setdefault("backtests", {})[
                job["model_id"]
            ] = promoted.model_dump(mode="json")
            session.modeling_artifacts.setdefault("tuning", {})[
                job["model_id"]
            ] = result.model_dump(mode="json")
            scope = _ensure_execution_scope(session)
            if scope:
                scope["tuning_skips"].pop(job["model_id"], None)
            _refresh_execution_readiness(session)
            job["status"] = "completed"
            job["result_ref"] = {
                "artifact": "tuning", "model_id": job["model_id"],
                "tuning_id": result.tuning_id,
            }
            # Completed jobs retain only progress and immutable artifact links.
            job["selected_grid"] = []
            job["trials"] = []
            job["best_backtest"] = None

    session.touch()
    try:
        store.save(session)
    except SessionConflictError:
        current = store.get(session.session_id)
        latest = (
            (current.modeling_artifacts.get("model_jobs") or {}).get(job_id)
            if current is not None else None
        )
        if latest and int(latest.get("next_step", 0)) > current_step:
            return _model_job_export_view(request, current, response, latest, idempotent_replay=True)
        raise
    if job.get("status") == "failed":
        raise HTTPException(status_code=422, detail=job.get("error"))
    # C03: промоушен артефактов шага job-тюнинга (идемпотентный sweep;
    # возврат ответа не меняется)
    _promotion.notify_modeling_artifacts_updated(request, session)
    return _model_job_export_view(request, session, response, job)


@router.post("/tuning/start")
def start_modeling_tuning(
    payload: ModelingTuneRequest,
    request: Request,
    response: Response,
):
    """Persist a deterministic tuning plan without executing a long request."""
    store, session = _get_session(request, response)
    context = _action_context(session)
    _prepare_state(session, context)
    from apps.api.routers.models import _get_spec
    if payload.model_id not in PRODUCTION_TUNING_MODEL_IDS:
        raise HTTPException(
            status_code=422,
            detail=f"Production tuning для модели '{payload.model_id}' не реализован",
        )
    runnable = set(
        session.modeling_artifacts.get("runnable_shortlist")
        or context.get("runnable_shortlist", [])
    )
    if payload.model_id not in runnable:
        raise HTTPException(
            status_code=422,
            detail=f"Модель '{payload.model_id}' заблокирована матрицей применимости для текущего ряда",
        )
    if payload.cv is not None:
        raise HTTPException(
            status_code=422,
            detail="Ручная CV config запрещена: session tuning исполняет точный BacktestPlan из EDA",
        )
    model = _get_spec().get_model(payload.model_id)
    if model is None:
        raise HTTPException(status_code=404, detail=f"Модель '{payload.model_id}' не найдена")
    if model.param_space is None:
        raise HTTPException(
            status_code=422,
            detail=f"Для модели '{payload.model_id}' param_space не задан",
        )
    period = (
        session.modeling_artifacts.get("profile", context["profile"])
        .get("seasonal_periods") or [1]
    )[0]
    prepared = prepare_modeling_target(
        session.dataframe, target_column=session.target_column,
        date_column=session.date_column,
        transformations=session.preprocessing_transformations,
        scaling_recipe=session.preprocessing_scaling_recipe,
    )
    plan_obj, feature_plan_columns, feature_plan_warnings = _session_feature_plan(session, prepared)
    plan = build_backtest_plan(
        session.modeling_artifacts["validation_strategy"],
        n_observations=len(prepared.series), fingerprint=context["fingerprint"],
        target_column=session.target_column, seasonal_period=int(period),
        preprocessing_signature=prepared.preprocessing_signature,
        feature_plan=plan_obj, feature_columns=feature_plan_columns,
    )
    try:
        prepared_grid = prepare_tuning_grid(
            model.param_space, max_trials=payload.max_trials,
            metric=payload.metric, random_state=payload.random_state,
        )
    except BacktestExecutionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    signature = _tuning_job_signature(
        model_id=payload.model_id, cohort_id=plan.cohort_id,
        selected_grid=prepared_grid.selected, metric=payload.metric,
        random_state=payload.random_state,
    )
    job_id = model_job_id(request,session,signature)
    job = {
        "job_id": job_id, "job_signature": signature,
        "model_id": payload.model_id, "cohort_id": plan.cohort_id,
        "metric": payload.metric, "random_state": payload.random_state,
        "selected_grid": prepared_grid.selected,
        "grid_size": prepared_grid.grid_size,
        "truncated": prepared_grid.truncated,
        "next_trial_index": 0, "trials": [], "trial_backtests": [],
        "failures": [], "duration_ms": 0.0, "status": "in_progress",
        "tuning_response": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    jobs = session.modeling_artifacts.setdefault("tuning_jobs", {})
    for stale_id in [
        key for key, value in jobs.items()
        if value.get("model_id") == payload.model_id
    ]:
        jobs.pop(stale_id, None)
    jobs[job_id] = job
    scope = _ensure_execution_scope(session)
    if scope:
        scope["tuning_skips"].pop(payload.model_id, None)
    if _refresh_execution_readiness(session) is None:
        session.modeling_pipeline["tuning"] = "in_progress"
    session.touch()
    job = persist_model_job(request,store,session,job,family="tuning_jobs",plan=plan)
    job_id = job["job_id"]
    return {
        "job_id": job_id, "job_signature": signature, "status": "in_progress",
        "completed_trials": 0, "total_trials": len(prepared_grid.selected),
        "tuning_response": None,
    }


@router.post("/tuning/step")
@model_step("tuning_jobs")
def step_modeling_tuning(
    payload: ModelingTuningStepRequest,
    request: Request,
    response: Response,
):
    """Execute and persist one trial, keeping every HTTP request bounded."""
    store, session = _get_session(request, response)
    jobs = session.modeling_artifacts.get("tuning_jobs", {})
    job = jobs.get(payload.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Tuning job не найден или устарел")
    if job.get("status") == "completed":
        _notify_modeling_print(request, session, response, job["tuning_response"], "tuning")
        return {
            "job_id": payload.job_id, "job_signature": job["job_signature"],
            "status": "completed", "completed_trials": job["next_trial_index"],
            "total_trials": len(job["selected_grid"]),
            "tuning_response": job["tuning_response"],
        }
    current_index = int(job.get("next_trial_index", 0))
    if payload.expected_trial_index != current_index:
        raise HTTPException(
            status_code=409,
            detail=(
                "Tuning step рассинхронизирован: "
                f"ожидался trial {current_index}, получен {payload.expected_trial_index}"
            ),
        )

    context = _action_context(session)
    _prepare_state(session, context)
    from apps.api.routers.models import _get_spec
    model_id = str(job["model_id"])
    model = _get_spec().get_model(model_id)
    if model is None or model.param_space is None:
        raise HTTPException(status_code=409, detail="Спецификация tuning job больше недоступна")
    period = (
        session.modeling_artifacts.get("profile", context["profile"])
        .get("seasonal_periods") or [1]
    )[0]
    periods = _seasonal_periods_list(session.modeling_artifacts.get("profile", context["profile"]))
    prepared = prepare_modeling_target(
        session.dataframe, target_column=session.target_column,
        date_column=session.date_column,
        transformations=session.preprocessing_transformations,
        scaling_recipe=session.preprocessing_scaling_recipe,
    )
    plan_obj, feature_plan_columns, feature_plan_warnings = _session_feature_plan(session, prepared)
    plan = build_backtest_plan(
        session.modeling_artifacts["validation_strategy"],
        n_observations=len(prepared.series), fingerprint=context["fingerprint"],
        target_column=session.target_column, seasonal_period=int(period),
        preprocessing_signature=prepared.preprocessing_signature,
        feature_plan=plan_obj, feature_columns=feature_plan_columns,
    )
    expected_signature = _tuning_job_signature(
        model_id=model_id, cohort_id=plan.cohort_id,
        selected_grid=job["selected_grid"], metric=job["metric"],
        random_state=job["random_state"],
    )
    if plan.cohort_id != job.get("cohort_id") or expected_signature != job.get("job_signature"):
        job["status"] = "stale"
        session.touch()
        store.save(session)
        raise HTTPException(
            status_code=409,
            detail="EDA cohort или tuning policy изменились; запустите tuning заново",
        )

    model_name, family_id = _resolve_model_info(model_id)
    params = job["selected_grid"][current_index]
    started = time.monotonic()
    try:
        trial, raw_backtest = worker_execute_trial(
            model_id=model_id, model_name=model_name, family_id=family_id,
            params=params, series=prepared.series, labels=prepared.labels,
            plan=plan, seasonal_period=int(period), metric=job["metric"],
            seasonal_periods=periods,
            fold_preprocessor=prepared.fold_preprocessor,
            preprocessing_warnings=prepared.warnings,
            random_state=int(job["random_state"]),
        )
        job["trials"].append(trial.model_dump(mode="json"))
        job["trial_backtests"].append(raw_backtest)
    except (BacktestExecutionError, ValueError, RuntimeError, ArithmeticError) as exc:
        job["failures"].append(f"params={params}: {exc}")
    job["duration_ms"] = float(job.get("duration_ms", 0.0)) + (
        time.monotonic() - started
    ) * 1000
    job["next_trial_index"] = current_index + 1
    total_trials = len(job["selected_grid"])
    if job["next_trial_index"] < total_trials:
        session.touch()
        store.save(session)
        return {
            "job_id": payload.job_id, "job_signature": job["job_signature"],
            "status": "in_progress", "completed_trials": job["next_trial_index"],
            "total_trials": total_trials, "tuning_response": None,
        }

    try:
        execution = finalize_tuning_plan_with_artifacts(
            model_id=model_id, model_name=model_name, family_id=family_id,
            trials=[TuneTrialResult(**item) for item in job["trials"]],
            trial_backtests=job["trial_backtests"], failures=job["failures"],
            grid_size=job["grid_size"], selected_count=total_trials,
            truncated=job["truncated"], plan=plan, metric=job["metric"],
            duration_ms=job["duration_ms"],
            fold_preprocessor=prepared.fold_preprocessor,
            preprocessing_warnings=prepared.warnings,
        )
    except BacktestExecutionError as exc:
        job["status"] = "failed"
        session.touch()
        store.save(session)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    result = execution.response
    promoted = _trace_backtest(
        execution.best_backtest, model_id=model_id, params=result.best_params,
        params_source="tuning", tuning_id=result.tuning_id,
    )
    result = result.model_copy(update={"promoted_backtest": promoted})
    _invalidate_after_model_run(session, model_id)
    session.modeling_artifacts.setdefault("backtests", {})[model_id] = promoted.model_dump(mode="json")
    session.modeling_artifacts.setdefault("tuning", {})[model_id] = result.model_dump(mode="json")
    scope = _ensure_execution_scope(session)
    if scope:
        scope["tuning_skips"].pop(model_id, None)
    if _refresh_execution_readiness(session) is None:
        session.modeling_pipeline["tuning"] = "done"
        session.modeling_pipeline["diagnostics"] = "in_progress"
    job["status"] = "completed"
    job["tuning_response"] = result.model_dump(mode="json")
    # Raw per-trial OOF payloads are no longer needed after promotion.
    job["trial_backtests"] = []
    session.touch()
    store.save(session)
    _notify_modeling_print(request, session, response, job['tuning_response'], 'tuning')
    return {
        "job_id": payload.job_id, "job_signature": job["job_signature"],
        "status": "completed", "completed_trials": job["next_trial_index"],
        "total_trials": total_trials, "tuning_response": job["tuning_response"],
    }


def _build_session_diagnostics(
    session, payload: ModelingDiagnosticsRequest,
) -> SessionDiagnosticsResponse:
    """Build diagnostics from a traceable OOF backtest without mutating session."""
    backtest = session.modeling_artifacts.get("backtests", {}).get(payload.model_id)
    if not backtest:
        raise HTTPException(status_code=409, detail="Сначала выполните backtest модели на EDA folds")
    points = backtest.get("oof_predictions") or []
    if not points:
        raise HTTPException(status_code=409, detail="Backtest не содержит OOF-остатков для диагностики")
    current_oof_signature = oof_signature(points)
    current_parameter_signature = parameter_signature(
        payload.model_id, backtest.get("params") or {},
    )
    if (
        not backtest.get("run_id")
        or not backtest.get("cohort_id")
        or backtest.get("oof_signature") != current_oof_signature
        or backtest.get("parameter_signature") != current_parameter_signature
    ):
        raise HTTPException(
            status_code=409,
            detail="Backtest не содержит валидную OOF lineage; повторите backtest или tuning",
        )
    tuning = session.modeling_artifacts.get("tuning", {}).get(payload.model_id)
    if backtest.get("params_source") == "tuning":
        if (
            not tuning
            or tuning.get("cohort_id") != backtest.get("cohort_id")
            or tuning.get("tuning_id") != backtest.get("tuning_id")
            or tuning.get("parameter_signature") != backtest.get("parameter_signature")
            or tuning.get("parameter_signature") != parameter_signature(
                payload.model_id, tuning.get("best_params") or {},
            )
        ):
            raise HTTPException(
                status_code=409,
                detail="Promoted backtest не соответствует текущему tuning run; повторите tuning",
            )
    elif tuning and tuning.get("cohort_id") == backtest.get("cohort_id"):
        raise HTTPException(
            status_code=409,
            detail="Backtest устарел относительно текущего tuning run; повторите tuning",
        )
    residuals = np.asarray([point["residual"] for point in points], dtype=float)
    try:
        diagnostics = _diagnose(residuals, payload.alpha, payload.ljung_box_lags, payload.arch_lags)
    except (ValueError, TypeError, ArithmeticError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    result_payload = {
        "model_id": payload.model_id, "target_column": session.target_column,
        "n_observations": int(residuals.size), "residuals_count": int(residuals.size),
        "alpha": payload.alpha,
        "params_source": backtest.get("params_source", "model_default"),
        "params": backtest.get("params", {}),
        "parameter_signature": backtest.get("parameter_signature"),
        "tuning_id": backtest.get("tuning_id"),
        "backtest_run_id": backtest.get("run_id"),
        "residuals_signature": current_oof_signature,
        "residuals_source": (
            "tuned_backtest_oof" if backtest.get("params_source") == "tuning"
            else "backtest_oof"
        ),
        "cohort_id": backtest.get("cohort_id"),
        "preprocessing": backtest.get("preprocessing", {}),
        "diagnostics": [item.model_dump(mode="json") for item in diagnostics],
    }
    result_payload["diagnostics_signature"] = diagnostics_signature(result_payload)
    return SessionDiagnosticsResponse(**result_payload)


def _diagnostics_matches_backtest(
    report: dict[str, Any], backtest: dict[str, Any],
) -> bool:
    return bool(
        report.get("backtest_run_id") == backtest.get("run_id")
        and report.get("residuals_signature") == backtest.get("oof_signature")
        and report.get("parameter_signature") == backtest.get("parameter_signature")
        and report.get("cohort_id") == backtest.get("cohort_id")
        and report.get("diagnostics_signature") == diagnostics_signature(report)
        and _diagnostics_values_are_finite(report)
    )


def _prepare_session_diagnostics(
    session,
    model_ids: list[str],
    backtests: dict[str, dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], dict[str, SessionDiagnosticsResponse], list[str]]:
    """Build a complete diagnostics snapshot without mutating the session."""
    saved = session.modeling_artifacts.get("diagnostics", {})
    prepared = dict(saved)
    calculated: dict[str, SessionDiagnosticsResponse] = {}
    reused_model_ids: list[str] = []
    for model_id in model_ids:
        report = saved.get(model_id)
        if report and _diagnostics_matches_backtest(report, backtests[model_id]):
            reused_model_ids.append(model_id)
            continue
        calculated[model_id] = _build_session_diagnostics(
            session, ModelingDiagnosticsRequest(model_id=model_id),
        )
    prepared.update({
        model_id: report.model_dump(mode="json")
        for model_id, report in calculated.items()
    })
    return prepared, calculated, reused_model_ids


def _commit_prepared_diagnostics(
    session,
    prepared: dict[str, dict[str, Any]],
    calculated: dict[str, SessionDiagnosticsResponse],
) -> None:
    if not calculated:
        return
    _invalidate_after_diagnostics(session)
    session.modeling_artifacts["diagnostics"] = prepared
    session.modeling_pipeline["diagnostics"] = "done"
    session.modeling_pipeline["comparison"] = "in_progress"


@router.post("/diagnostics", response_model=SessionDiagnosticsResponse)
def diagnose_modeling_candidate(
    payload: ModelingDiagnosticsRequest,
    request: Request,
    response: Response,
):
    store, session = _get_session(request, response)
    context = _action_context(session)
    _prepare_state(session, context)
    result = _build_session_diagnostics(session, payload)
    _invalidate_after_diagnostics(session)
    session.modeling_artifacts.setdefault("diagnostics", {})[payload.model_id] = result.model_dump(mode="json")
    if _refresh_execution_readiness(session) is None:
        session.modeling_pipeline["diagnostics"] = "done"
    session.modeling_pipeline["comparison"] = "in_progress"
    session.touch()
    store.save(session)
    # PGV-12: freeze отчёта диагностики остатков (печать следует
    # смонтированной поверхности workflow-обзора, data-testid=
    # diagnostics-report; backtest_run_id -- ref OOF-источника).
    _promotion.notify_visual_result(
        request, session,
        view_ids=("modeling.diagnostics.residuals",),
        response=result.model_dump(mode="json"),
        params={"model": payload.model_id},
        http_response=response,
    )
    return result


@router.post("/diagnostics/ensure")
def ensure_modeling_diagnostics(
    payload: ModelingDiagnosticsEnsureRequest,
    request: Request,
    response: Response,
):
    """Atomically ensure current diagnostics for every requested backtest."""
    store, session = _get_session(request, response)
    context = _action_context(session)
    _prepare_state(session, context)
    if len(payload.model_ids) != len(set(payload.model_ids)):
        raise HTTPException(status_code=422, detail="model_ids содержит дубликаты")
    backtests = session.modeling_artifacts.get("backtests", {})
    model_ids = payload.model_ids or list(backtests)
    if not model_ids:
        raise HTTPException(status_code=409, detail="Нет backtests для диагностики")
    missing = [model_id for model_id in model_ids if model_id not in backtests]
    if missing:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Не все запрошенные backtests существуют",
                "missing_backtests": missing,
            },
        )

    diagnostics, calculated, reused_model_ids = _prepare_session_diagnostics(
        session, model_ids, backtests,
    )
    _commit_prepared_diagnostics(session, diagnostics, calculated)
    _refresh_execution_readiness(session)
    session.touch()
    store.save(session)
    return {
        "model_ids": model_ids,
        "calculated_model_ids": list(calculated),
        "reused_model_ids": reused_model_ids,
        "diagnostics": {model_id: diagnostics[model_id] for model_id in model_ids},
    }


@router.post("/compare", response_model=ModelingComparisonResponse)
def compare_modeling_candidates(
    payload: ModelingCompareRequest,
    request: Request,
    response: Response,
):
    store, session = _get_session(request, response)
    context = _action_context(session)
    _prepare_state(session, context)
    saved = session.modeling_artifacts.get("backtests", {})
    if len(payload.model_ids) != len(set(payload.model_ids)):
        raise HTTPException(status_code=422, detail="model_ids содержит дубликаты")
    scope = _refresh_execution_readiness(session)
    if scope:
        expected_model_ids = list(scope["included_backtest_model_ids"])
        pending_backtests = list(scope["pending_backtest_model_ids"])
        if pending_backtests:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": "Runnable scope обработан не полностью",
                    "pending_backtests": pending_backtests,
                },
            )
        pending_tuning = list(scope["pending_tuning_model_ids"])
        if pending_tuning:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": "Tuning не выполнен и не пропущен явно",
                    "pending_tuning": pending_tuning,
                },
            )
        if payload.model_ids and set(payload.model_ids) != set(expected_model_ids):
            raise HTTPException(
                status_code=409,
                detail={
                    "message": "Comparison должен использовать полный execution scope",
                    "missing_scope_models": sorted(
                        set(expected_model_ids) - set(payload.model_ids)
                    ),
                    "unexpected_scope_models": sorted(
                        set(payload.model_ids) - set(expected_model_ids)
                    ),
                },
            )
        model_ids = expected_model_ids
    else:
        model_ids = payload.model_ids or list(saved)
    missing_backtests = [model_id for model_id in model_ids if model_id not in saved]
    if missing_backtests:
        raise HTTPException(
            status_code=409,
            detail={"message": "Не все запрошенные backtests существуют", "missing_backtests": missing_backtests},
        )
    results = [saved[model_id] for model_id in model_ids]
    if len(results) < 2:
        raise HTTPException(status_code=409, detail="Для сравнения нужны минимум два сопоставимых бэктеста")
    if not any(item.get("family_id") == "baselines" for item in results):
        raise HTTPException(
            status_code=409,
            detail="Comparable pool должен содержать минимум один рассчитанный baseline",
        )
    incomplete = [item["model_id"] for item in results if item.get("status") != "success"]
    if incomplete:
        raise HTTPException(status_code=409, detail=f"Неполные backtest нельзя сравнивать: {incomplete}")
    cohorts = {item.get("cohort_id") for item in results}
    if None in cohorts or len(cohorts) != 1:
        raise HTTPException(status_code=409, detail="Бэктесты рассчитаны на разных разбиениях и несопоставимы")
    untraceable = [
        item["model_id"] for item in results
        if not item.get("run_id") or not item.get("parameter_signature")
        or item.get("parameter_signature") != parameter_signature(
            item["model_id"], item.get("params") or {},
        )
        or item.get("oof_signature") != oof_signature(item.get("oof_predictions") or [])
    ]
    if untraceable:
        raise HTTPException(
            status_code=409,
            detail=f"Бэктесты не имеют валидной execution/OOF lineage: {untraceable}",
        )
    tunings = session.modeling_artifacts.get("tuning", {})
    stale_tuned = []
    for item in results:
        tuning = tunings.get(item["model_id"])
        if tuning and tuning.get("cohort_id") == item.get("cohort_id") and (
            item.get("params_source") != "tuning"
            or item.get("tuning_id") != tuning.get("tuning_id")
            or item.get("parameter_signature") != tuning.get("parameter_signature")
            or tuning.get("parameter_signature") != parameter_signature(
                item["model_id"], tuning.get("best_params") or {},
            )
        ):
            stale_tuned.append(item["model_id"])
    if stale_tuned:
        raise HTTPException(
            status_code=409,
            detail=f"Бэктесты устарели относительно текущего tuning run: {stale_tuned}",
        )
    # Comparison owns its complete prerequisite contract. Preparing diagnostics
    # here keeps Redis read/modify/write and comparison in one HTTP request, so
    # old clients and concurrent session reloads cannot observe a half-ready pool.
    prepared_diagnostics, calculated_diagnostics, _ = _prepare_session_diagnostics(
        session, model_ids, saved,
    )
    stale_diagnostics = []
    for backtest in results:
        model_id = backtest["model_id"]
        report = prepared_diagnostics[model_id]
        if not _diagnostics_matches_backtest(report, backtest):
            stale_diagnostics.append(model_id)
    if stale_diagnostics:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Diagnostics не соответствуют текущим backtest runs",
                "stale_diagnostics": stale_diagnostics,
            },
        )
    candidate_catalog = _compute_candidates(CandidatesRequest(
        profile=DataProfileRequest(**context["profile"]),
        min_level="NOT_APPLICABLE",
    )).catalog
    applicability_levels = {
        candidate.model_id: candidate.level for candidate in candidate_catalog
    }
    missing_applicability = [
        model_id for model_id in model_ids if model_id not in applicability_levels
    ]
    if missing_applicability:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Для comparison отсутствует оценка применимости",
                "missing_applicability": missing_applicability,
            },
        )
    try:
        result = build_comparison(
            fingerprint=context["fingerprint"], cohort_id=next(iter(cohorts)),
            backtests=results, diagnostics=prepared_diagnostics,
            applicability_levels=applicability_levels,
            comparison_id=str(uuid4()),
            seasonal_period=int(
                (session.modeling_artifacts.get("profile", context["profile"])
                 .get("seasonal_periods") or [1])[0]
            ),
            execution_scope=(
                {
                    "capability_contract_version": scope["capability_contract_version"],
                    "execution_contract_version": scope["execution_contract_version"],
                    "objective": scope["objective"],
                    "included_backtest_model_ids": scope["included_backtest_model_ids"],
                    "backtest_exclusions": scope["backtest_exclusions"],
                    "tuning_skips": scope["tuning_skips"],
                }
                if scope else {}
            ),
        )
    except ComparisonContractError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    _commit_prepared_diagnostics(
        session, prepared_diagnostics, calculated_diagnostics,
    )
    session.modeling_artifacts["comparison"] = result.model_dump(mode="json")
    session.modeling_artifacts.pop("selection_analysis", None)
    session.modeling_artifacts.pop("ensemble_backtests", None)
    session.modeling_artifacts.pop("ensemble_diagnostics", None)
    session.modeling_artifacts.pop("selection", None)
    session.modeling_artifacts["model_cards"] = {}
    _invalidate_forecasts(session)
    session.modeling_pipeline["comparison"] = "done"
    session.modeling_pipeline["selection"] = "in_progress"
    session.modeling_pipeline["model_card"] = "pending"
    _refresh_execution_readiness(session)
    session.modeling_pipeline["comparison"] = "done"
    session.modeling_pipeline["selection"] = "in_progress"
    session.touch()
    store.save(session)
    _notify_modeling_print(request, session, response, result, 'comparison')
    return result


@router.post("/selection/evaluate")
def evaluate_modeling_selection(
    payload: ModelingSelectionEvaluationRequest,
    request: Request,
    response: Response,
):
    """Build a traceable recommendation and actually test ensemble OOF."""
    store, session = _get_session(request, response)
    _action_context(session)
    comparison = session.modeling_artifacts.get("comparison")
    if not comparison:
        raise HTTPException(status_code=409, detail="Сначала выполните сравнение моделей")
    policy = SelectionPolicy(**payload.model_dump())
    try:
        result = evaluate_selection(
            comparison=comparison,
            backtests=session.modeling_artifacts.get("backtests", {}),
            diagnostics=session.modeling_artifacts.get("diagnostics", {}),
            policy=policy,
        )
    except (SelectionContractError, ValueError, TypeError, ArithmeticError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    session.modeling_artifacts["selection_analysis"] = result
    session.modeling_artifacts["ensemble_backtests"] = {}
    session.modeling_artifacts["ensemble_diagnostics"] = {}
    ensemble = result.get("ensemble") or {}
    if ensemble.get("backtest"):
        ensemble_id = ensemble["backtest"]["model_id"]
        session.modeling_artifacts["ensemble_backtests"][ensemble_id] = ensemble["backtest"]
        session.modeling_artifacts["ensemble_diagnostics"][ensemble_id] = ensemble["diagnostics"]
    session.modeling_artifacts.pop("selection", None)
    session.modeling_artifacts["model_cards"] = {}
    _invalidate_forecasts(session)
    session.modeling_pipeline["selection"] = "in_progress"
    session.modeling_pipeline["model_card"] = "pending"
    session.touch()
    store.save(session)
    _notify_modeling_print(request, session, response, {'comparison': comparison, 'analysis': result}, 'selection')
    return result


@router.post("/select")
def select_modeling_candidate(
    payload: ModelingSelectRequest,
    request: Request,
    response: Response,
):
    store, session = _get_session(request, response)
    _action_context(session)
    comparison = session.modeling_artifacts.get("comparison")
    analysis = session.modeling_artifacts.get("selection_analysis")
    if not comparison or not analysis:
        raise HTTPException(
            status_code=409,
            detail="Сначала выполните comparison и верифицируйте selection/ensemble trigger",
        )
    if (
        analysis.get("comparison_signature") != comparison.get("comparison_signature")
        or payload.selection_analysis_id != analysis.get("selection_analysis_id")
        or payload.selection_signature != analysis.get("selection_signature")
    ):
        raise HTTPException(status_code=409, detail="Selection analysis устарел или не подтверждён подписью")
    if not payload.acknowledge_selection_bias:
        raise HTTPException(
            status_code=409,
            detail="Подтвердите отсутствие независимого final holdout: оценка использует selection OOF",
        )
    candidate = next(
        (item for item in comparison["ranking"] if item["model_id"] == payload.model_id), None,
    )
    ensemble = analysis.get("ensemble") or {}
    ensemble_backtest = ensemble.get("backtest")
    is_ensemble = bool(ensemble_backtest and ensemble_backtest.get("model_id") == payload.model_id)
    if candidate is None and not is_ensemble:
        raise HTTPException(status_code=404, detail="Кандидат отсутствует в текущем selection analysis")
    if is_ensemble and ensemble.get("status") != "recommended" and not payload.acknowledge_ensemble_no_gain:
        raise HTTPException(
            status_code=409,
            detail="Ансамбль не доказал улучшение; требуется явный override",
        )
    primary_metric = analysis["policy"]["primary_metric"]
    baseline_loss = float(analysis["best_baseline"]["primary_loss"])
    selected_loss = float(
        ensemble_backtest["metrics"][primary_metric]
        if is_ensemble else candidate["metrics"][primary_metric]
    )
    baseline_comparison = (
        ensemble.get("baseline_comparison")
        if is_ensemble
        else (analysis.get("baseline_comparisons") or {}).get(payload.model_id)
    )
    if not baseline_comparison:
        raise HTTPException(
            status_code=409,
            detail="Selection analysis не содержит horizon-consistent baseline verdict",
        )
    if (
        baseline_comparison.get("metric") != primary_metric
        or not np.isclose(
            float(baseline_comparison.get("model_loss")), selected_loss,
            rtol=1e-12, atol=1e-12,
        )
        or not np.isclose(
            float(baseline_comparison.get("baseline_loss")), baseline_loss,
            rtol=1e-12, atol=1e-12,
        )
    ):
        raise HTTPException(status_code=409, detail="Baseline verdict не соответствует selection loss")
    baseline_risk = not bool(baseline_comparison.get("eligible"))
    if baseline_risk and not payload.acknowledge_baseline_risk:
        raise HTTPException(status_code=409, detail="Подтвердите выбор, уступающий лучшему фактическому OOF baseline")
    diagnostics = (
        ensemble.get("diagnostics") if is_ensemble else candidate["diagnostics"]
    )
    backtest_run_id = (
        ensemble_backtest["run_id"] if is_ensemble else candidate["backtest_run_id"]
    )
    result = {
        "selected_model_id": payload.model_id,
        "selected_kind": "ensemble" if is_ensemble else "single",
        "selection_analysis_id": analysis["selection_analysis_id"],
        "selection_signature": analysis["selection_signature"],
        "comparison_id": comparison["comparison_id"],
        "comparison_signature": comparison["comparison_signature"],
        "backtest_run_id": backtest_run_id,
        "diagnostics_signature": diagnostics["diagnostics_signature"],
        "selected_at": datetime.now(timezone.utc).isoformat(),
        "user_override": payload.model_id != analysis["recommended_candidate"]["model_id"],
        "baseline_risk_acknowledged": payload.acknowledge_baseline_risk,
        "selection_bias_acknowledged": payload.acknowledge_selection_bias,
        "independent_holdout": False,
        "primary_metric": primary_metric,
        "primary_loss": selected_loss,
        "best_baseline_loss": baseline_loss,
        "best_baseline_model_id": analysis["best_baseline"]["model_id"],
        "baseline_loss_ratio": baseline_comparison.get("loss_ratio"),
        "baseline_relative_improvement": baseline_comparison.get("relative_improvement"),
        "baseline_tolerance_ratio": baseline_comparison["tolerance_ratio"],
        "baseline_comparison": baseline_comparison,
        "ensemble_status": ensemble.get("status"),
        "ensemble_recommended": ensemble.get("status") == "recommended",
        "ensemble_members": ensemble.get("member_ids") if is_ensemble else [],
    }
    session.modeling_artifacts["selection"] = result
    session.modeling_pipeline["selection"] = "done"
    session.modeling_pipeline["model_card"] = "in_progress"
    session.touch()
    store.save(session)
    _notify_modeling_print(request, session, response, {'comparison': comparison, 'analysis': analysis, 'selection': result}, 'selection')
    return result


@router.post("/card")
def create_model_card(
    payload: ModelingCardRequest,
    request: Request,
    response: Response,
):
    store, session = _get_session(request, response)
    context = _action_context(session)
    _prepare_state(session, context)
    selection = session.modeling_artifacts.get("selection")
    comparison = session.modeling_artifacts.get("comparison")
    if not selection or not comparison:
        raise HTTPException(status_code=409, detail="Сначала сравните и выберите модель")
    model_id = selection["selected_model_id"]
    is_ensemble = selection.get("selected_kind") == "ensemble"
    selection_analysis = session.modeling_artifacts.get("selection_analysis") or {}
    if (
        selection.get("comparison_signature") != comparison.get("comparison_signature")
        or selection.get("selection_analysis_id") != selection_analysis.get("selection_analysis_id")
        or selection.get("selection_signature") != selection_analysis.get("selection_signature")
    ):
        raise HTTPException(status_code=409, detail="Selection lineage устарела; повторите верификацию")
    if is_ensemble:
        backtest = session.modeling_artifacts.get("ensemble_backtests", {}).get(model_id)
        diagnostics = session.modeling_artifacts.get("ensemble_diagnostics", {}).get(model_id)
        if not backtest or not diagnostics:
            raise HTTPException(status_code=409, detail="Ensemble selection artifact устарел")
        ensemble = selection_analysis.get("ensemble") or {}
        ranked = {
            "family_id": "ensemble",
            "applicability_level": "CONDITIONALLY_APPLICABLE",
            "model_name": backtest["model_name"],
            "metrics": backtest["metrics"],
            "normalized_metrics": {},
            "weighted_score": None,
            "fold_stability": {
                "metric": selection_analysis.get("policy", {}).get("primary_metric", "rmse"),
                "fold_values": [
                    fold["metrics"][selection_analysis.get("policy", {}).get("primary_metric", "rmse")]
                    for fold in backtest.get("folds") or []
                ],
                "top1_rate": ensemble.get("fold_win_rate"),
            },
            "baseline_eligible": bool(
                (ensemble.get("baseline_comparison") or {}).get("eligible")
            ),
            "baseline_note": "сравнение с лучшим фактическим OOF baseline",
        }
        tuning = None
        candidate = None
    else:
        ranked = next(item for item in comparison["ranking"] if item["model_id"] == model_id)
        backtest = session.modeling_artifacts["backtests"][model_id]
        tuning = session.modeling_artifacts.get("tuning", {}).get(model_id)
        diagnostics = session.modeling_artifacts.get("diagnostics", {}).get(model_id)
        candidate = next((item for item in session.modeling_artifacts.get("candidates", {}).get("candidates", []) if item["model_id"] == model_id), None)
    series = prepare_passport_series(session.dataframe, session.target_column, session.date_column)
    folds = backtest.get("folds") or []
    first_fold = folds[0] if folds else None
    last_fold = folds[-1] if folds else None
    diagnostics_items = (diagnostics or {}).get("diagnostics", [])
    passed = [item["test"] for item in diagnostics_items if item["applicable"] and item["status"] == "pass"]
    failed = [item for item in diagnostics_items if item["applicable"] and item["status"] in {"warning", "fail"}]
    limitations = ["Оценка основана на историческом временном разбиении; будущий режим может отличаться."]
    if not selection.get("independent_holdout"):
        limitations.append(
            "Независимый final holdout не использован: tuning и selection опираются на один OOF cohort."
        )
    if not diagnostics:
        limitations.append("Диагностика остатков для выбранной модели не зафиксирована.")
    limitations.append("Prediction intervals и их coverage ещё не реализованы в production backtest.")
    card_id = str(uuid4())
    card = {
        "model_info": {
            "model_id": model_id, "family": ranked["family_id"],
            "applicability_level": ranked["applicability_level"],
            "description": (candidate or {}).get("message", ranked["model_name"]),
            "selection_kind": selection.get("selected_kind", "single"),
            "ensemble_members": selection.get("ensemble_members", []),
            "version": (backtest.get("execution_contract") or {}).get(
                "model_version", "legacy-unknown",
            ),
            "library_versions": (backtest.get("execution_contract") or {}).get(
                "library_versions", {
                    "numpy": _package_version("numpy"),
                    "pandas": _package_version("pandas"),
                    "statsmodels": _package_version("statsmodels"),
                },
            ),
            "execution_contract": backtest.get("execution_contract", {}),
        },
        "data_summary": {
            "n_observations": len(series), "n_series": context["profile"]["n_series"],
            "frequency": context["profile"]["frequency"], "domain": context["profile"]["domain"],
            "target_column": session.target_column, "date_column": session.date_column,
            "source_checkpoint": context["checkpoint"]["checkpoint_id"],
            "fingerprint": context["fingerprint"],
        },
        "hyperparameters": backtest.get("params", {}),
        "training": {
            "train_start": (
                first_fold.get("train_start_label") if first_fold else str(series.index[0])
            ),
            "train_end": (
                last_fold.get("train_end_label") if last_fold
                else str(series.index[backtest["n_train"] - 1])
            ),
            "validation_method": backtest.get("strategy", context["validation_strategy"]["strategy"]),
            "n_folds": backtest.get("n_folds", context["validation_strategy"]["n_splits"]),
            "horizon": backtest.get("horizon"),
            "gap": backtest.get("gap", 0),
            "cohort_id": backtest.get("cohort_id"),
            "backtest_run_id": backtest.get("run_id"),
            "params_source": backtest.get("params_source"),
            "parameter_signature": backtest.get("parameter_signature"),
            "tuning_id": backtest.get("tuning_id"),
            "oof_signature": backtest.get("oof_signature"),
            "folds": folds,
            "preprocessing": backtest.get("preprocessing", {}),
            "training_time_seconds": round(backtest["duration_ms"] / 1000, 6),
            "gpu_used": False,
        },
        "performance": {
            "backtest_metrics": backtest["metrics"],
            "normalized_comparison_metrics": ranked.get("normalized_metrics", {}),
            "weighted_score": ranked.get("weighted_score"),
            "fold_stability": ranked.get("fold_stability"),
            "residuals_source": (diagnostics or {}).get("residuals_source", "backtest_oof"),
            "residuals_signature": (diagnostics or {}).get("residuals_signature"),
            "oof_predictions": backtest.get("oof_predictions", []),
            "cv_metrics": (tuning or {}).get("best_metrics") or {},
            "baseline_comparison": {
                "source": "exact_aligned_selection_oof",
                "mase": ranked["metrics"].get("mase"),
                "mase_context": comparison.get("mase_context"),
                "primary_metric": selection.get("primary_metric"),
                "selected_loss": selection.get("primary_loss"),
                "best_baseline_model_id": selection.get("best_baseline_model_id"),
                "best_baseline_loss": selection.get("best_baseline_loss"),
                "loss_ratio": selection.get("baseline_loss_ratio"),
                "relative_improvement": selection.get("baseline_relative_improvement"),
                "tolerance_ratio": selection.get("baseline_tolerance_ratio"),
                "eligible": (selection.get("baseline_comparison") or {}).get("eligible"),
                "risk_acknowledged": selection.get("baseline_risk_acknowledged"),
                "note": "MASE показана отдельно; eligibility основана на aligned OOF primary loss.",
            },
            "prediction_interval_coverage": None, "winkler_score": None,
        },
        "diagnostics": {"passed": passed, "failed": failed, "report": diagnostics},
        "limitations": limitations,
        "recommendations": ["Переобучать preprocessing и модель внутри каждого train fold.", "Мониторить ошибку и дрейф после ввода прогноза в эксплуатацию."],
        "feature_importance": None,
        "traceability": {
            "total_sources": context["traceability"]["summary"]["total"],
            "summary": context["traceability"]["summary"],
            "checkpoint_id": context["checkpoint"]["checkpoint_id"],
            "comparison_id": comparison.get("comparison_id"),
            "comparison_signature": comparison.get("comparison_signature"),
            "execution_scope": comparison.get("execution_scope", {}),
            "diagnostics_signature": (diagnostics or {}).get("diagnostics_signature"),
            "selection_analysis_id": selection.get("selection_analysis_id"),
            "selection_signature": selection.get("selection_signature"),
            "independent_holdout": selection.get("independent_holdout", False),
        },
        "notes": payload.notes,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    result = {"card_id": card_id, "card": card}
    session.modeling_artifacts.setdefault("model_cards", {})[card_id] = result
    session.modeling_pipeline["model_card"] = "done"
    session.set_stage("modeling", "done")
    session.touch()
    store.save(session)
    # C03: промоушен карточки модели в durable-слой (sweep)
    _promotion.notify_modeling_artifacts_updated(request, session)
    _notify_modeling_print(request, session, response, result, 'model_card')
    return result


@router.get("/card")
def list_model_cards(request: Request, response: Response):
    """Список карт сессии (сводки) -- источник селектора прогнозирования;
    полные карты остаются в артефактах сессии (GET /card/{card_id})."""
    _store, session = _get_session(request, response)
    cards = session.modeling_artifacts.get("model_cards", {}) or {}
    summaries = []
    for card_id, entry in cards.items():
        card = (entry or {}).get("card") or {}
        model_info = card.get("model_info") or {}
        summaries.append({
            "card_id": card_id,
            "model_id": model_info.get("model_id"),
            "model_name": model_info.get("description") or model_info.get("model_id"),
            "selection_kind": model_info.get("selection_kind", "single"),
            "horizon": (card.get("training") or {}).get("horizon"),
            "fingerprint": (card.get("data_summary") or {}).get("fingerprint"),
            "created_at": card.get("created_at"),
        })
    summaries.sort(key=lambda item: item.get("created_at") or "")
    return {"cards": summaries}


@router.get("/card/{card_id}")
def get_model_card(card_id: str, request: Request, response: Response):
    _store, session = _get_session(request, response)
    card = session.modeling_artifacts.get("model_cards", {}).get(card_id)
    if card is None:
        raise HTTPException(status_code=404, detail="Model Card не найден")
    return card


# ══════════════════════════════════════════════════════════════════════════════
# PANEL-MODELS-3c: панельный сессионный контур (entity-pivot, этап 3).
#
# Изоляция от однорядного контура (R4 спеки PANEL-MODELS-3): собственные
# пути /panel/*, собственный checkpoint panel_entry (гейт
# build_panel_modeling_context этапа 3a), собственный движок
# run_panel_entity_backtest_plan; prepare_passport_series /
# modeling_entry НЕ затрагиваются.  Исполнители: panel_fe / panel_re /
# panel_var (этап 3b) и deepar_panel -- настоящий DeepAR entity-pivot
# (этап 3c: long-format unique_id = значение entity-колонки, ОДИН
# глобальный фит, по-сущностной прогноз, probabilistic-поверхность).
# ══════════════════════════════════════════════════════════════════════════════

PANEL_ENTITY_MODEL_IDS = ("panel_fe", "panel_re", "panel_var", "deepar_panel", "panel_gmm")

_PANEL_PASSPORT_MODEL_KEYS = {
    "panel_fe": "fixed_effects",
    "panel_re": "random_effects",
    "panel_var": "panel_var",
    "deepar_panel": "deepar_panel",
    "panel_gmm": "gmm",
}


def _panel_session_or_422(request: Request, response: Response):
    store = get_session_store()
    session = store.get_or_create(get_or_create_session_id(request, response))
    if session.dataframe is None:
        raise HTTPException(
            status_code=422,
            detail="Для панельного контура нужен датасет в сессии",
        )
    return session


def _panel_columns_or_422(session) -> dict[str, Any]:
    columns = (session.modeling_artifacts or {}).get("panel_columns")
    if not columns:
        raise HTTPException(
            status_code=422,
            detail=(
                "Панельные колонки не зафиксированы: сначала постройте "
                "паспорт панели (POST /panel/passport)"
            ),
        )
    return dict(columns)


def _panel_frame_or_422(session, columns: dict[str, Any]):
    from app.preprocessing.panel import PanelContractError, build_panel_frame

    try:
        return build_panel_frame(
            session.dataframe,
            date_column=str(columns["date_column"]),
            entity_column=str(columns["entity_column"]),
            value_columns=[str(name) for name in columns["value_columns"]],
            target_column=str(columns["target_column"]),
        )
    except PanelContractError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Панель не проходит контракт: {exc}",
        ) from exc


def _panel_context_or_http(session, columns: dict[str, Any]) -> dict[str, Any]:
    """Гейт панельного контура: checkpoint panel_entry + свежесть."""
    from app.preprocessing.panel import PanelContractError

    try:
        return build_panel_modeling_context(
            session,
            date_column=str(columns["date_column"]),
            entity_column=str(columns["entity_column"]),
            value_columns=[str(name) for name in columns["value_columns"]],
            target_column=str(columns["target_column"]),
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except PanelContractError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Панель не проходит контракт: {exc}",
        ) from exc


def _panel_entity_frequency(dates: pd.Series) -> str:
    inferred = pd.infer_freq(pd.DatetimeIndex(pd.Series(dates).sort_values()))
    if inferred is None:
        raise HTTPException(
            status_code=422,
            detail="Частота сетки сущности не распознана (регулярность нарушена)",
        )
    return inferred


def _panel_future_dates(last_date: pd.Timestamp, frequency: str, horizon: int) -> list[str]:
    future = pd.date_range(start=last_date, periods=int(horizon) + 1, freq=frequency)
    return [str(value) for value in future[1:]]


@router.post("/panel/passport", response_model=PanelPassportBuildResponse)
def build_panel_passport_for_session(
    payload: PanelPassportBuildRequest,
    request: Request,
    response: Response,
):
    """Построить PanelPassport и зафиксировать снимок (stage="panel_entry").

    Зеркало capture_dataset_passport(modeling_entry), но для ПАНЕЛИ:
    fail-closed контракт 3a, честная фактура, advisory-факты не блокируют.
    Однорядный passport-контур не затрагивается (R4)."""
    from app.preprocessing.panel import (
        PanelContractError,
        build_panel_passport as build_passport,
        panel_fingerprint,
    )

    session = _panel_session_or_422(request, response)
    store = get_session_store()
    columns = payload.model_dump()
    try:
        passport = build_passport(
            session.dataframe,
            date_column=payload.date_column,
            entity_column=payload.entity_column,
            value_columns=list(payload.value_columns),
            target_column=payload.target_column,
        )
    except PanelContractError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Панель не проходит контракт: {exc}",
        ) from exc
    fingerprint = panel_fingerprint(
        session.dataframe,
        date_column=payload.date_column,
        entity_column=payload.entity_column,
        value_columns=list(payload.value_columns),
        target_column=payload.target_column,
    )
    latest = session.latest_panel_passport()
    if (
        latest is not None
        and latest.fingerprint == fingerprint
        and isinstance(latest.passport, dict)
        and latest.passport.get("entity_column") == payload.entity_column
        and latest.passport.get("date_column") == payload.date_column
        and list(latest.passport.get("value_columns") or []) == list(payload.value_columns)
        and latest.passport.get("target_column") == payload.target_column
    ):
        raise HTTPException(
            status_code=409,
            detail="Свойства панели не изменились с последнего расчёта паспорта",
        )
    snapshot = session.append_panel_passport_snapshot(
        passport=passport.to_dict(), fingerprint=fingerprint,
    )
    session.modeling_artifacts["panel_columns"] = columns
    session.touch()
    store.save(session)
    # PGV-04: C03-прецедент для панели -- промоушен паспортного артефакта
    # в момент build (basis-артефакт чекпоинта; best-effort: сбой --
    # receipt, ответ не меняется)
    _promotion.notify_passport_captured(request, session, stage="panel_entry")
    return PanelPassportBuildResponse(
        snapshot_id=snapshot.snapshot_id,
        stage=snapshot.stage,
        passport=snapshot.passport,
        fingerprint=snapshot.fingerprint,
        created_at=snapshot.captured_at,
    )


@router.post("/panel/passport/confirm", response_model=PanelEntryConfirmResponse)
def confirm_panel_entry_checkpoint(
    request: Request,
    response: Response,
):
    """Подтвердить checkpoint panel_entry (pre-flight панельного контура).

    Свежесть: fingerprint панели пересчитывается в момент подтверждения --
    изменение данных между построением паспорта и подтверждением честно
    отклоняется (409)."""
    from app.preprocessing.panel import panel_fingerprint

    session = _panel_session_or_422(request, response)
    store = get_session_store()
    snapshot = session.latest_panel_passport()
    if snapshot is None:
        raise HTTPException(
            status_code=422,
            detail="Сначала постройте паспорт панели (POST /panel/passport)",
        )
    columns = (session.modeling_artifacts or {}).get("panel_columns") or {}
    if columns:
        current_fingerprint = panel_fingerprint(
            session.dataframe,
            date_column=str(columns["date_column"]),
            entity_column=str(columns["entity_column"]),
            value_columns=[str(name) for name in columns["value_columns"]],
            target_column=str(columns["target_column"]),
        )
        if current_fingerprint != snapshot.fingerprint:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Панель изменилась после построения паспорта -- "
                    "перестройте паспорт (checkpoint panel_entry не подтверждён)"
                ),
            )
    checkpoint = session.latest_panel_entry_checkpoint()
    if checkpoint is not None and checkpoint.fingerprint == snapshot.fingerprint:
        raise HTTPException(
            status_code=409,
            detail="Checkpoint panel_entry уже подтверждён для текущей панели",
        )
    created_checkpoint = session.append_panel_entry_checkpoint(
        snapshot,
        previous_snapshot_id=snapshot.snapshot_id,
        created_snapshot=False,
    )
    session.touch()
    store.save(session)
    # PGV-04: durable-чекпоинт панельного handoff в момент подтверждения
    # (AC14: entity-контекст панели; best-effort как у однорядного)
    _promotion.notify_passport_checkpoint_confirmed(
        request, session, checkpoint=created_checkpoint, created_snapshot=False,
    )
    return PanelEntryConfirmResponse(
        checkpoint_id=created_checkpoint.checkpoint_id,
        snapshot_id=snapshot.snapshot_id,
        fingerprint=snapshot.fingerprint,
        confirmed_at=created_checkpoint.confirmed_at,
        reused_snapshot=True,
    )


@router.get("/panel/candidates", response_model=PanelCandidatesResponse)
def panel_candidates(request: Request, response: Response):
    """Карточки панельного семейства №9 с гейтами паспорта и runtime
    реестра (UI «Моделирование», панельная секция)."""
    session = _panel_session_or_422(request, response)
    columns = _panel_columns_or_422(session)
    context = _panel_context_or_http(session, columns)
    passport = context["passport"]
    models_block = passport.get("models") or {}
    spec = _get_spec()
    spec_models: dict[str, Any] = {}
    for family in spec.families:
        if family.id != "panel":
            continue
        for model in family.models:
            spec_models[model.id] = model
    cards: list[PanelModelCard] = []
    for model_id in PANEL_ENTITY_MODEL_IDS:
        gate = models_block.get(_PANEL_PASSPORT_MODEL_KEYS[model_id]) or {}
        spec_model = spec_models.get(model_id)
        try:
            descriptor = MODEL_EXECUTION_REGISTRY.describe(model_id)
            runtime_available = bool(descriptor.get("runtime_available"))
            engine = descriptor.get("engine")
        except Exception:  # noqa: BLE001 -- карточка честно отражает отсутствие
            runtime_available = False
            engine = None
        applicable = bool(gate.get("applicable")) and runtime_available
        reasons = list(gate.get("reasons") or [])
        if gate.get("applicable") and not runtime_available:
            reasons.append(
                "Нейро-runtime недоступен: dependency-группа neural не "
                "установлена (apps/api/requirements-neural.txt)"
                if model_id == "deepar_panel"
                else "Исполнитель недоступен в этой среде"
            )
        cards.append(PanelModelCard(
            model_id=model_id,
            name=getattr(spec_model, "name", model_id),
            applicable=applicable,
            reasons=reasons,
            gates=gate.get("gates") or {},
            engine=engine,
            runtime_available=runtime_available,
            supports_prediction_intervals=bool(
                getattr(spec_model, "supports_prediction_intervals", False)
            ),
            description=getattr(spec_model, "description", "") or "",
        ))
    warnings: list[str] = []
    capacity = passport.get("capacity") or {}
    if capacity.get("warning"):
        warnings.append(str(capacity["warning"]))
    return PanelCandidatesResponse(
        panel={
            "n_entities": passport.get("n_entities"),
            "balance": passport.get("balance"),
            "n_dates_common": passport.get("n_dates_common"),
            "t_per_entity": passport.get("t_per_entity"),
            "n_valid": passport.get("n_valid"),
            "sufficiency": passport.get("sufficiency"),
            "cross_sectional_dependence": passport.get("cross_sectional_dependence"),
            "capacity": capacity,
        },
        checkpoint={
            "checkpoint_id": context["checkpoint"]["checkpoint_id"],
            "fingerprint": context["fingerprint"],
            "confirmed_at": context["checkpoint"]["confirmed_at"],
        },
        models=cards,
        warnings=warnings,
    )


@router.post("/panel/backtest", response_model=PanelBacktestResponse)
def panel_backtest(
    payload: PanelBacktestRequest,
    request: Request,
    response: Response,
):
    """Панельный бэктест (run_panel_entity_backtest_plan): fold-local фиты
    на train-префиксах, per-entity + pooled метрики, cohort panel_entity."""
    from apps.api.backtesting import BacktestExecutionError, run_panel_entity_backtest_plan

    session = _panel_session_or_422(request, response)
    store = get_session_store()
    try:
        descriptor = MODEL_EXECUTION_REGISTRY.describe(payload.model_id)
    except Exception as exc:  # noqa: BLE001 -- неизвестная модель
        raise HTTPException(
            status_code=422,
            detail=f"Модель '{payload.model_id}' не зарегистрирована: {exc}",
        ) from exc
    if descriptor.get("input_kind") != "panel_entity":
        raise HTTPException(
            status_code=422,
            detail=(
                f"Модель '{payload.model_id}' не относится к панельному "
                "сущностному контуру (input_kind != panel_entity)"
            ),
        )
    if not descriptor.get("runtime_available"):
        raise HTTPException(
            status_code=422,
            detail=(
                f"Исполнитель '{payload.model_id}' недоступен в этой среде "
                "(dependency-группа не установлена)"
            ),
        )
    columns = _panel_columns_or_422(session)
    context = _panel_context_or_http(session, columns)
    frame = _panel_frame_or_422(session, columns)
    model_name, _ = _resolve_model_info(payload.model_id)
    validation = payload.validation.model_dump()
    try:
        result = run_panel_entity_backtest_plan(
            model_id=payload.model_id,
            model_name=model_name,
            family_id="panel",
            frame=frame,
            validation=validation,
            seasonal_period=int(payload.seasonal_period),
            params=payload.params,
        )
    except BacktestExecutionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    session.modeling_artifacts.setdefault("panel_backtests", {})[payload.model_id] = result
    session.touch()
    store.save(session)
    response_model = PanelBacktestResponse(**result)
    # PGV-12: freeze per-entity метрик панельного бэктеста (AC14 --
    # entity scope перечислен frozen panel.entity_columns_order).
    _promotion.notify_visual_result(
        request, session,
        view_ids=("modeling.panel.metrics",),
        response=response_model.model_dump(mode="json"),
        params={"entity": None},
        http_response=response,
    )
    return response_model


@router.post("/panel/forecast", response_model=PanelForecastResponse)
def panel_forecast(
    payload: PanelForecastRequest,
    request: Request,
    response: Response,
):
    """Прогноз панельной модели на ПОЛНОЙ панели.

    FE/RE -- сценарный (пути экзогенных по каждой сущности; горизонт =
    длина сценария); Panel VAR -- рекурсивный по общей сетке;
    deepar_panel -- по-сущностной прогноз глобальной модели с
    probabilistic-поверхностью (DistributionLoss, native quantiles);
    panel_gmm (PANEL-GMM-4) -- по-сущностной динамический прогноз:
    панель БЕЗ экзогенных прогнозирует от собственной динамики,
    с экзогенными -- сценарные пути (опциональны)."""
    from app.modeling.panel_models import (
        PanelModelError,
        fit_fixed_effects,
        fit_panel_gmm,
        fit_panel_var,
        fit_random_effects,
        panel_fe_re_scenario_forecast,
        panel_gmm_forecast,
        panel_var_forecast,
    )
    from apps.api.model_impls.deepar import (
        NeuralRuntimeCapacityError,
        _deepar_panel_fit_predict,
    )
    from apps.api.neural_contract import NeuralContractError

    session = _panel_session_or_422(request, response)
    store = get_session_store()
    try:
        descriptor = MODEL_EXECUTION_REGISTRY.describe(payload.model_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=422,
            detail=f"Модель '{payload.model_id}' не зарегистрирована: {exc}",
        ) from exc
    if descriptor.get("input_kind") != "panel_entity":
        raise HTTPException(
            status_code=422,
            detail=(
                f"Модель '{payload.model_id}' не относится к панельному "
                "сущностному контуру (input_kind != panel_entity)"
            ),
        )
    if not descriptor.get("runtime_available"):
        raise HTTPException(
            status_code=422,
            detail=(
                f"Исполнитель '{payload.model_id}' недоступен в этой среде "
                "(dependency-группа не установлена)"
            ),
        )
    columns = _panel_columns_or_422(session)
    context = _panel_context_or_http(session, columns)
    frame = _panel_frame_or_422(session, columns)
    model_name, _ = _resolve_model_info(payload.model_id)
    data = frame.frame
    entities = sorted(data[frame.entity_column].astype(str).unique().tolist())
    warnings: list[str] = []
    entity_records: list[PanelEntityForecast] = []
    variables_block: dict[str, list[dict[str, Any]]] | None = None
    method: str | None = None

    try:
        if payload.model_id in {"panel_fe", "panel_re"}:
            exog_columns = [
                str(name) for name in frame.value_columns
                if name != frame.target_column
            ]
            if not exog_columns:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "Статическая панель FE/RE прогнозирует ТОЛЬКО сценарно: "
                        "нужны экзогенные колонки в панели; без них -- "
                        "динамические панели это контур GMM (PANEL-GMM-4, в "
                        "разработке)"
                    ),
                )
            paths = payload.exog_paths or {}
            missing = [entity for entity in entities if str(entity) not in paths]
            if missing:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "Сценарные пути экзогенных обязательны для КАЖДОЙ "
                        f"сущности; отсутствуют: {missing[:5]}"
                    ),
                )
            scenario_lengths = {
                len(values)
                for entity in entities
                for values in paths[str(entity)].values()
            }
            if len(scenario_lengths) != 1:
                raise HTTPException(
                    status_code=422,
                    detail="Длины сценарных путей должны совпадать по всем сущностям",
                )
            horizon = scenario_lengths.pop()
            fit = (
                fit_fixed_effects(frame)
                if payload.model_id == "panel_fe"
                else fit_random_effects(frame)
            )
            for entity in entities:
                entity_rows = data[
                    data[frame.entity_column].astype(str) == str(entity)
                ].sort_values(frame.date_column)
                frequency = _panel_entity_frequency(entity_rows[frame.date_column])
                last_date = pd.Timestamp(entity_rows[frame.date_column].iloc[-1])
                scenario = panel_fe_re_scenario_forecast(
                    fit,
                    frame=frame,
                    entity=str(entity),
                    exog_paths={
                        str(name): [float(value) for value in values]
                        for name, values in paths[str(entity)].items()
                    },
                    confidence=payload.confidence,
                )
                entity_records.append(PanelEntityForecast(
                    entity=str(entity),
                    dates=_panel_future_dates(last_date, frequency, horizon),
                    point=[float(value) for value in scenario.point],
                    lower=[float(value) for value in scenario.lower],
                    upper=[float(value) for value in scenario.upper],
                ))
            warnings.extend(fit.warnings)
            warnings.append(
                "Сценарный прогноз: пути экзогенных заданы аналитиком "
                "(what-if); статическая панель без сценариев не прогнозирует "
                "(динамика -- GMM-контур, PANEL-GMM-4)"
            )
            method = scenario.method
        elif payload.model_id == "panel_var":
            fit = fit_panel_var(frame, lags=1)
            var_forecast = panel_var_forecast(
                fit, frame=frame, horizon=payload.horizon,
            )
            variables_block = {}
            common_dates = sorted(data[frame.date_column].unique())
            frequency = _panel_entity_frequency(pd.Series(common_dates))
            last_date = pd.Timestamp(common_dates[-1])
            future_dates = _panel_future_dates(last_date, frequency, payload.horizon)
            for name in frame.value_columns:
                variables_block[str(name)] = [
                    {
                        "date": future_dates[step_index],
                        "value": float(step["values"][name]),
                    }
                    for step_index, step in enumerate(var_forecast.steps)
                    if step_index < len(future_dates)
                ]
            warnings.append(
                "Panel VAR: рекурсивный прогноз общей сетки от популяционного "
                "уровня последних состояний; IRF -- вне задачи (PANEL-GMM-4)"
            )
            warnings.extend(fit.warnings)
            method = "recursive_panel_var"
        elif payload.model_id == "panel_gmm":
            # PANEL-GMM-4: по-сущностной динамический прогноз. Панель БЕЗ
            # экзогенных прогнозирует от собственной динамики (замыкание
            # honest limitation FE/RE); с экзогенными пути ОПЦИОНАЛЬНЫ --
            # заданы аналитиком (what-if) или отсутствуют (чистая динамика).
            gmm_params = dict(payload.params or {})
            fit = fit_panel_gmm(
                frame,
                lags=int(gmm_params.get("lags", 1)),
                two_step=bool(gmm_params.get("two_step", False)),
            )
            paths = payload.exog_paths or {}
            missing = [
                entity for entity in entities
                if fit.exog_columns and str(entity) not in paths
            ]
            if missing:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "Модель с экзогенными требует сценарные пути для "
                        f"КАЖДОЙ сущности; отсутствуют: {missing[:5]} "
                        "(чистая динамика доступна для панелей без "
                        "экзогенных колонок)"
                    ),
                )
            for entity in entities:
                entity_rows = data[
                    data[frame.entity_column].astype(str) == str(entity)
                ].sort_values(frame.date_column)
                frequency = _panel_entity_frequency(entity_rows[frame.date_column])
                last_date = pd.Timestamp(entity_rows[frame.date_column].iloc[-1])
                entity_paths = (
                    {
                        str(name): [float(value) for value in values]
                        for name, values in paths[str(entity)].items()
                    }
                    if fit.exog_columns and str(entity) in paths
                    else None
                )
                forecast = panel_gmm_forecast(
                    fit,
                    frame=frame,
                    entity=str(entity),
                    horizon=payload.horizon,
                    exog_paths=entity_paths,
                    confidence=payload.confidence,
                )
                entity_records.append(PanelEntityForecast(
                    entity=str(entity),
                    dates=_panel_future_dates(last_date, frequency, payload.horizon),
                    point=[float(value) for value in forecast.point],
                    lower=[float(value) for value in forecast.lower],
                    upper=[float(value) for value in forecast.upper],
                ))
            warnings.extend(fit.warnings)
            if fit.exog_columns:
                warnings.append(
                    "Динамический прогноз GMM: пути экзогенных заданы "
                    "аналитиком (what-if); AR-часть -- рекурсия от "
                    "последних наблюдений сущности"
                )
            else:
                warnings.append(
                    "Динамический прогноз GMM: панель без экзогенных -- "
                    "прогноз от собственной динамики (динамическая панель, "
                    "PANEL-GMM-4)"
                )
            method = "dynamic_panel_gmm"
        else:
            try:
                deepar_payload = _deepar_panel_fit_predict(
                    frame,
                    horizon=payload.horizon,
                    params=payload.params,
                    random_state=42,
                )
            except NeuralRuntimeCapacityError as exc:
                raise HTTPException(
                    status_code=503,
                    detail=f"Нейро-runtime недоступен: {exc}",
                ) from exc
            except NeuralContractError as exc:
                raise HTTPException(
                    status_code=422,
                    detail=f"DeepAR (panel): {exc}",
                ) from exc
            for entity in entities:
                entity_rows = data[
                    data[frame.entity_column].astype(str) == str(entity)
                ].sort_values(frame.date_column)
                frequency = _panel_entity_frequency(entity_rows[frame.date_column])
                last_date = pd.Timestamp(entity_rows[frame.date_column].iloc[-1])
                block = deepar_payload["forecasts"][str(entity)]
                entity_records.append(PanelEntityForecast(
                    entity=str(entity),
                    dates=_panel_future_dates(last_date, frequency, payload.horizon),
                    point=block["point"],
                    lower=block["lower"],
                    upper=block["upper"],
                ))
            warnings.append(
                "DeepAR-панель: ОДИН глобальный фит на всех сущностях "
                "(кросс-сущностный трансфер); интервалы -- нативные квантили "
                "DistributionLoss (StudentT), НЕ conformal"
            )
            method = "entity_pivot_global_neural"
    except PanelModelError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    response_model = PanelForecastResponse(
        model_id=payload.model_id,
        model_name=model_name,
        horizon=int(payload.horizon),
        panel={
            "n_entities": frame.n_entities,
            "balance": frame.balance,
            "n_dates_common": frame.n_dates_common,
            "t_per_entity": dict(frame.t_per_entity),
            "target_column": frame.target_column,
        },
        entities=entity_records,
        variables=variables_block,
        warnings=warnings,
        method=method,
        generated_at=datetime.now(timezone.utc).isoformat(),
        fingerprint=context["fingerprint"],
        checkpoint_id=context["checkpoint"]["checkpoint_id"],
    )
    session.modeling_artifacts.setdefault("panel_forecasts", {})[payload.model_id] = (
        response_model.model_dump(mode="json")
    )
    session.touch()
    store.save(session)
    # PGV-03: два вида панельного прогноза -- один выпуск, раздельные
    # срезы (панели не смешиваются с single-series, AC14)
    _promotion.notify_visual_result(
        request, session,
        view_ids=(
            "forecasting.forecast.panel_chart",
            "forecasting.forecast.panel_table",
        ),
        response=response_model.model_dump(mode="json"),
        params={"entity": None, "origin": response_model.generated_at, "horizon": payload.horizon},
        http_response=response,
    )
    return response_model
