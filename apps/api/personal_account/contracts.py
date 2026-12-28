"""PA-01 user reading contracts: personal_account.overview/1 and runs/1 wire.

Spec: spec_personal_account.md §6.3 (precision, value states, safe labels),
§11 (runs list rules), §12 (minimal DTO surface). Service layer only — this
package never registers HTTP routes (PA-02 does). Numbers that may exceed the
JS safe integer are decimal strings; CU arithmetic is integer micro-CU only.
"""
from __future__ import annotations

import base64
import binascii
import json
import re
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from apps.api.authentication.context import auth_error

OVERVIEW_SCHEMA_VERSION = "personal_account.overview/1"
RUNS_SCHEMA_VERSION = "personal_account.runs/1"
CURSOR_SCHEMA_VERSION = "pa01.cursor/1"

# 1 CU = 1 000 000 micro-CU (§6.3). Integer storage/wire, decimal-string DTO.
MICRO_CU = 1_000_000
# §6.4: the current web dropzone limit; the 52 MiB proxy body ceiling is a
# different layer and must never be advertised as a file limit.
WEB_UPLOAD_CHANNEL_BYTES = 4_194_304

DEFAULT_PAGE_LIMIT = 20
MAX_PAGE_LIMIT = 50
MAX_CURSOR_CHARS = 512

VALUE_STATES = ("finite", "unlimited", "not_applicable", "not_configured", "unavailable")
HISTORY_MODES = ("saved_history", "current_session_only")
ACCESS_ORIGINS = ("personal_trial", "personal_access_period", "campaign_demo", "standard")
ENFORCEMENT_KINDS = ("server", "client_channel")
RUN_ACTIONS = ("open", "resume", "restore", "view")
AVAILABILITY_STATES = ("allowed", "blocked", "unknown")

METRIC_NAMES = (
    "compute_budget_cu",
    "researches",
    "concurrent_computations",
    "dataset_rows",
    "dataset_file_bytes",
    "api_calls_month",
    "demo_requests",
    "team_seats",
)
METRIC_SPECS = {
    "compute_budget_cu": {"unit": "micro_cu", "accounting": "wallet_and_budget_scopes"},
    "researches": {"unit": "count", "accounting": "lifetime_counter"},
    "concurrent_computations": {"unit": "slots", "accounting": "concurrency_budget"},
    "dataset_rows": {"unit": "rows", "accounting": "per_dataset_limit"},
    "dataset_file_bytes": {"unit": "bytes", "accounting": "upload_channel_limit"},
    "api_calls_month": {"unit": "count", "accounting": "monthly_counter"},
    "demo_requests": {"unit": "count", "accounting": "demo_counter"},
    "team_seats": {"unit": "seats", "accounting": "memberships"},
}

# Closed structured reason catalog (§12.2: структурированные reason codes).
# Values are presentation-safe; no driver text, SQL, ENV or credentials.
REASON_CODES = {
    "account_expired": "Срок действия аккаунта истёк",
    "account_inactive": "Аккаунт недоступен",
    "wallet_required": "Кошелёк CU не провижинирован",
    "wallet_locked": "Баланс CU заблокирован",
    "budget_not_configured": "Бюджетная граница не настроена",
    "provisioning_missing": "Ресурс не настроен",
    "source_unavailable": "Данные источника временно недоступны",
    "limited_by_shared_resource": "Ограничено общим ресурсом команды/кампании",
    "owner_only_detail": "Детализация доступна владельцу аккаунта",
    "api_not_included": "Публичный API не включён",
    "history_not_included": "Сохранение истории не входит в текущие возможности",
    "run_completed": "Исследование завершено",
    "session_pointer_unknown": "Текущая рабочая сессия не определена",
    "source_state_unknown": "Доступность исходника не проверена",
    "source_missing": "Исходный файл отсутствует; загрузите данные повторно",
    "current_dataset_unknown": "Текущий датасет не измерен",
    "per_dataset_limit": "Предел действует на каждый датасет",
    "per_file_limit": "Предел действует на каждый новый файл",
    "campaign_inactive": "Демо-кампания недоступна",
    "demo_expired": "Демо-доступ завершён",
    "unknown": "Причина неизвестна",
}

# §6.3 allowlist of user-facing source labels. Plan labels are generated from
# the existing ACCOUNT_PLANS vocabulary; nothing free-form is accepted.
_BASE_SOURCE_LABELS = (
    "Индивидуальный период доступа",
    "Личный пробный период",
    "Демо-кампания",
    "Ресурсы команды",
    "Включено по подписке",
    "Купленный пакет CU",
    "Промо",
    "Ограничение загрузки в веб-интерфейсе",
)


def plan_source_label(plan: str) -> str:
    from apps.api.authentication.sessions import ACCOUNT_PLANS

    if plan not in ACCOUNT_PLANS:
        raise ValueError(f"unknown plan: {plan!r}")
    return f"Тариф {ACCOUNT_PLANS[plan]}"


SAFE_SOURCE_LABELS = frozenset(
    set(_BASE_SOURCE_LABELS)
    | {plan_source_label(p) for p in ("internal", "demo", "starter", "professional", "enterprise")}
)

_DECIMAL_RE = re.compile(r"\A[0-9]+\Z")
_ISO_RE = re.compile(r"\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")


# ── Точность: целые micro-CU и десятичные строки, никогда не float ──


def decimal_string(value) -> str:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("integer micro-CU value required; floats are never carried")
    if value < 0:
        raise ValueError("micro-CU value must be non-negative")
    return str(value)


def parse_decimal_string(text) -> int:
    if not isinstance(text, str) or not _DECIMAL_RE.match(text):
        raise ValueError("decimal string of digits required")
    return int(text)


def cu_display(micro: str) -> str:
    """Presentation helper: up to 6 fractional digits, never rounding a
    positive remainder down to zero (§6.3)."""
    total = parse_decimal_string(micro)
    whole, frac = divmod(total, MICRO_CU)
    if frac == 0:
        return str(whole)
    digits = f"{frac:06d}".rstrip("0")
    return f"{whole}.{digits}"


# ── Значения и строки метрик (§6.3: состояния чисел) ──


def metric_value(state, value=None, *, reason=None) -> dict:
    if state not in VALUE_STATES:
        raise ValueError(f"unknown metric value state: {state!r}")
    if state == "finite":
        if value is None or isinstance(value, bool) or not isinstance(value, (int, str)):
            raise ValueError("finite value requires an integer or decimal string")
        if reason is not None:
            raise ValueError("finite value carries no reason code")
        if isinstance(value, str):
            parse_decimal_string(value)
        return {"state": state, "value": value, "reason": None}
    if value is not None:
        raise ValueError(f"{state} must not invent a value (null without state is not «безлимит»)")
    if reason is not None and reason not in REASON_CODES:
        raise ValueError(f"reason code outside catalog: {reason!r}")
    return {"state": state, "value": None, "reason": reason}


def metric_row(
    metric,
    *,
    unit,
    accounting,
    issued,
    used,
    available,
    period=None,
    source_labels=(),
    bottleneck=None,
    enforcement="server",
) -> dict:
    if metric not in METRIC_NAMES:
        raise ValueError(f"unknown metric: {metric!r}")
    spec = METRIC_SPECS[metric]
    if unit != spec["unit"] or accounting != spec["accounting"]:
        raise ValueError(f"metric {metric} must use unit/accounting {spec}")
    row = {
        "metric": metric,
        "unit": unit,
        "accounting": accounting,
        "issued": issued,
        "used": used,
        "available": available,
        "period": period,
        "source_labels": tuple(source_labels),
        "bottleneck": bottleneck,
        "enforcement": enforcement,
    }
    for key in ("issued", "used", "available"):
        item = row[key]
        if not isinstance(item, dict) or set(item) != {"state", "value", "reason"}:
            raise ValueError(f"{key} must be a metric value dict")
        metric_value(item["state"], item["value"], reason=item["reason"])
    if row["period"] is not None and not isinstance(row["period"], str):
        raise ValueError("period must be a string or None")
    labels = tuple(row["source_labels"])
    if any(label not in SAFE_SOURCE_LABELS for label in labels):
        raise ValueError("source labels outside the safe allowlist")
    if row["enforcement"] not in ENFORCEMENT_KINDS:
        raise ValueError("enforcement must be server or client_channel")
    if bottleneck is not None:
        if set(bottleneck) != {"level", "reason"} or bottleneck["level"] not in ("own", "shared"):
            raise ValueError("bottleneck must be {level, reason}")
        if bottleneck["reason"] is not None and bottleneck["reason"] not in REASON_CODES:
            raise ValueError("bottleneck reason outside catalog")
    return row


def _remainder(level) -> Optional[int]:
    limit = level.get("limit_units")
    if limit is None:
        return None
    return max(0, int(limit) - int(level.get("reserved", 0)) - int(level.get("spent", 0)))


def _bottleneck_for(levels, own_available):
    """The binding level is a ceiling, not an addition (§6.2). Shared levels
    are surfaced with the safe phrase; own levels keep their own label."""
    finite = [(level, _remainder(level)) for level in levels if _remainder(level) is not None]
    if not finite:
        return None
    level, rest = min(finite, key=lambda item: (item[1], item[0].get("kind", "")))
    if own_available is not None and rest >= own_available:
        return None
    if level.get("kind") == "shared":
        return {"level": "shared", "reason": "limited_by_shared_resource"}
    return {"level": "own", "reason": None}


# ── Строки ресурсов кабинета (§6.1) ──


def cu_row(*, wallet, budget_levels, is_owner, wallet_source_labels=()) -> dict:
    """CU budget row: wallet lots of the displayed contour plus budget-scope
    ceilings as the minimum, never a sum (§6.2)."""
    if wallet is None and not budget_levels:
        row = metric_row(
            "compute_budget_cu",
            unit="micro_cu",
            accounting="wallet_and_budget_scopes",
            issued=metric_value("not_configured", reason="provisioning_missing"),
            used=metric_value("not_configured", reason="provisioning_missing"),
            available=metric_value("not_configured", reason="provisioning_missing"),
        )
        row["reserved"] = metric_value("not_configured", reason="provisioning_missing")
        row["expires_at"] = None
        return row
    if wallet is None:
        issued = metric_value("not_configured", reason="provisioning_missing")
        used = metric_value("not_configured", reason="provisioning_missing")
        reserved_value = metric_value("not_configured", reason="provisioning_missing")
        expires_at = None
        finite = [r for r in (_remainder(level) for level in budget_levels) if r is not None]
        if finite:
            available = metric_value("finite", decimal_string(min(finite)))
            bottleneck = _bottleneck_for(budget_levels, min(finite))
        else:
            available = metric_value("not_configured", reason="provisioning_missing")
            bottleneck = None
    else:
        issued = metric_value("finite", decimal_string(int(wallet["issued"])))
        used = metric_value("finite", decimal_string(int(wallet["spent"])))
        reserved_value = metric_value("finite", decimal_string(int(wallet["reserved"])))
        expires_at = wallet.get("next_expiry")
        own_available = int(wallet["available"])
        finite = [r for r in (_remainder(level) for level in budget_levels) if r is not None]
        floor = min(finite) if finite else own_available
        available = metric_value("finite", decimal_string(min(own_available, floor)))
        bottleneck = _bottleneck_for(budget_levels, own_available)
        if bottleneck is None and not finite:
            bottleneck = {"level": "own", "reason": "budget_not_configured"}
    if is_owner:
        labels = tuple(
            dict.fromkeys(
                [level["label"] for level in budget_levels if level.get("label")]
                + list(wallet_source_labels)
            )
        )
    else:
        labels = ()
    row = metric_row(
        "compute_budget_cu",
        unit="micro_cu",
        accounting="wallet_and_budget_scopes",
        issued=issued,
        used=used,
        available=available,
        source_labels=labels,
        bottleneck=bottleneck,
    )
    row["reserved"] = reserved_value
    row["expires_at"] = expires_at
    return row


def analyses_row(*, limit, spent, levels) -> dict:
    # A starter plan can have no plan-level lifetime ceiling while its saved
    # trial/period has a finite own budget. Never int(None) or infer a new grant.
    if limit is None:
        own = next((level for level in levels if level.get("kind") == "own"), None)
        if own is not None and own.get("limit_units") is not None:
            limit = int(own["limit_units"])
    own_rest = None if limit is None else max(0, int(limit) - int(spent))
    finite = [r for r in (_remainder(level) for level in levels) if r is not None]
    if limit is None and not finite:
        issued = metric_value("unlimited")
        available = metric_value("unlimited")
        bottleneck = None
    else:
        floor = min([r for r in ([own_rest] if own_rest is not None else []) + finite])
        issued = metric_value("unlimited") if limit is None else metric_value("finite", int(limit))
        available = metric_value("finite", int(max(0, floor)))
        bottleneck = _bottleneck_for(levels, own_rest)
    return metric_row(
        "researches",
        unit="count",
        accounting="lifetime_counter",
        issued=issued,
        used=metric_value("finite", int(spent)),
        available=available,
        period="lifetime",
        bottleneck=bottleneck,
    )


def api_row(*, can_use_api, limit, spent, month) -> dict:
    period = f"month:{month}"
    if not can_use_api:
        return metric_row(
            "api_calls_month",
            unit="count",
            accounting="monthly_counter",
            issued=metric_value("not_applicable", reason="api_not_included"),
            used=metric_value("not_applicable", reason="api_not_included"),
            available=metric_value("not_applicable", reason="api_not_included"),
            period=period,
        )
    if limit is None:
        issued = metric_value("unlimited")
        available = metric_value("unlimited")
    else:
        issued = metric_value("finite", int(limit))
        available = metric_value("finite", int(max(0, int(limit) - int(spent))))
    return metric_row(
        "api_calls_month",
        unit="count",
        accounting="monthly_counter",
        issued=issued,
        used=metric_value("finite", int(spent)),
        available=available,
        period=period,
    )


def concurrency_row(*, limit_units, reserved, proven_unlimited) -> dict:
    if limit_units is None and proven_unlimited:
        issued = metric_value("unlimited")
        available = metric_value("unlimited")
    elif limit_units is None:
        issued = metric_value("unavailable", reason="budget_not_configured")
        available = metric_value("unavailable", reason="budget_not_configured")
    else:
        issued = metric_value("finite", int(limit_units))
        available = metric_value("finite", int(max(0, int(limit_units) - int(reserved))))
    return metric_row(
        "concurrent_computations",
        unit="slots",
        accounting="concurrency_budget",
        issued=issued,
        used=metric_value("finite", int(reserved)),
        available=available,
        period="lifetime",
    )


def dataset_rows_row(*, limit, current_rows) -> dict:
    issued = metric_value("unlimited") if limit is None else metric_value("finite", int(limit))
    used = (
        metric_value("finite", int(current_rows))
        if current_rows is not None
        else metric_value("unavailable", reason="current_dataset_unknown")
    )
    return metric_row(
        "dataset_rows",
        unit="rows",
        accounting="per_dataset_limit",
        issued=issued,
        used=used,
        available=metric_value("not_applicable", reason="per_dataset_limit"),
    )


def file_bytes_row(*, limit, enforcement, source_label) -> dict:
    return metric_row(
        "dataset_file_bytes",
        unit="bytes",
        accounting="upload_channel_limit",
        issued=metric_value("finite", decimal_string(int(limit))),
        used=metric_value("unavailable", reason="current_dataset_unknown"),
        available=metric_value("not_applicable", reason="per_file_limit"),
        source_labels=(source_label,),
        enforcement=enforcement,
    )


def demo_requests_row(*, participant_limit, participant_used, campaign_limit, campaign_used) -> dict:
    participant_rest = max(0, int(participant_limit) - int(participant_used))
    campaign_rest = max(0, int(campaign_limit) - int(campaign_used))
    bottleneck = (
        {"level": "shared", "reason": "limited_by_shared_resource"}
        if campaign_rest < participant_rest
        else None
    )
    return metric_row(
        "demo_requests",
        unit="count",
        accounting="demo_counter",
        issued=metric_value("finite", int(participant_limit)),
        used=metric_value("finite", int(participant_used)),
        available=metric_value("finite", int(min(participant_rest, campaign_rest))),
        period="campaign",
        source_labels=("Демо-кампания",),
        bottleneck=bottleneck,
    )


def seats_row(*, seats, active_members) -> dict:
    return metric_row(
        "team_seats",
        unit="seats",
        accounting="memberships",
        issued=metric_value("finite", int(seats)),
        used=metric_value("finite", int(active_members)),
        available=metric_value("finite", int(max(0, int(seats) - int(active_members)))),
        period="lifetime",
    )


# ── Строки сохранённых исследований и курсор (§11.1, §12.3) ──


def _availability(run, *, current_session_id, history_allowed, source_state="unknown") -> list[dict]:
    status = run["status"]
    is_current = (
        current_session_id is not None
        and run.get("session_id") == current_session_id
    )
    restore_reasons = []
    if status == "completed":
        restore_reasons.append("run_completed")
    if not history_allowed:
        restore_reasons.append("history_not_included")
    if source_state == "missing":
        restore_reasons.append("source_missing")
    entries = [
        {
            "action": "open",
            "state": "allowed" if is_current and status == "active" else "unknown",
            "reasons": [] if is_current else ["session_pointer_unknown"],
        },
        {
            "action": "resume",
            "state": "allowed" if is_current and status == "paused" else "unknown",
            "reasons": [] if is_current else ["session_pointer_unknown"],
        },
        {
            "action": "restore",
            "state": "blocked" if restore_reasons else "allowed" if source_state == "available" else "unknown",
            "reasons": restore_reasons or ([] if source_state == "available" else ["source_state_unknown"]),
        },
        {
            "action": "view",
            "state": "allowed" if history_allowed or is_current else "blocked",
            "reasons": [] if history_allowed or is_current else ["history_not_included"],
        },
    ]
    return entries


def runs_row(run, *, current_session_id, history_allowed, source_state="unknown") -> dict:
    """Safe §11.1 row: durable facts plus honest availability. No emails,
    tokens, dataset fingerprints, session identifiers or payloads."""
    return {
        "run_id": str(run["run_id"]),
        "dataset_name": run.get("dataset_name") or "",
        "target_column": run.get("target_column"),
        "created_at": run["created_at"],
        "last_active_at": run["last_active_at"],
        "status": run["status"],
        "author": run.get("owner_subject"),
        "working_data": "session_pointer" if current_session_id and run.get("session_id") == current_session_id else {"available": "raw_available", "missing": "source_missing"}.get(source_state, "unknown"),
        "availability": _availability(
            run, current_session_id=current_session_id, history_allowed=history_allowed, source_state=source_state
        ),
    }


def encode_cursor(*, account_id, tenant_id, status, last_active_at, run_id) -> str:
    payload = {
        "v": 1,
        "schema": CURSOR_SCHEMA_VERSION,
        "account_id": account_id,
        "tenant_id": tenant_id,
        "status": status,
        "la": last_active_at,
        "rid": run_id,
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_cursor(cursor, *, account_id, tenant_id, status):
    """The cursor is bound to Account, tenant and the applied filter (§11.1);
    any mismatch is the same safe denial as an unknown object (AC-23)."""
    def deny():
        auth_error(404, "invalid_request")

    if not isinstance(cursor, str) or not cursor or len(cursor) > MAX_CURSOR_CHARS:
        deny()
    padded = cursor + "=" * (-len(cursor) % 4)
    try:
        payload = json.loads(base64.urlsafe_b64decode(padded.encode()).decode())
    except (binascii.Error, UnicodeDecodeError, json.JSONDecodeError, ValueError):
        deny()
    if not isinstance(payload, dict) or payload.get("v") != 1 or payload.get("schema") != CURSOR_SCHEMA_VERSION:
        deny()
    if payload.get("account_id") != account_id or payload.get("tenant_id") != tenant_id:
        deny()
    if payload.get("status") != status:
        deny()
    la, rid = payload.get("la"), payload.get("rid")
    if not isinstance(la, str) or not _ISO_RE.match(la) or not isinstance(rid, str) or not rid:
        deny()
    try:
        datetime.fromisoformat(la)
    except ValueError:
        deny()
    return {"last_active_at": la, "run_id": rid}


def page_limit(value) -> int:
    """Initial page 20, maximum 50 (§11.1)."""
    if value is None:
        return DEFAULT_PAGE_LIMIT
    if isinstance(value, str):
        if not _DECIMAL_RE.match(value):
            raise ValueError("limit must be a positive integer")
        value = int(value)
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= MAX_PAGE_LIMIT:
        raise ValueError(f"limit must be within 1..{MAX_PAGE_LIMIT}")
    return value


# ── Wire-модели (extra=forbid: неизвестные поля отклоняются) ──


class _Frozen(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class MetricValue(_Frozen):
    state: Literal["finite", "unlimited", "not_applicable", "not_configured", "unavailable"]
    value: Optional[str | int] = None
    reason: Optional[str] = None

    @model_validator(mode="after")
    def _check(self):
        if self.state == "finite":
            if self.value is None or self.reason is not None:
                raise ValueError("finite value requires a value and forbids a reason")
        elif self.value is not None:
            raise ValueError(f"{self.state} must not invent a value")
        if self.reason is not None and self.reason not in REASON_CODES:
            raise ValueError("reason code outside catalog")
        return self


class Bottleneck(_Frozen):
    level: Literal["own", "shared"]
    reason: Optional[str] = None

    @model_validator(mode="after")
    def _check(self):
        if self.reason is not None and self.reason not in REASON_CODES:
            raise ValueError("bottleneck reason outside catalog")
        return self


class MetricRow(_Frozen):
    metric: Literal[tuple(METRIC_NAMES)]  # type: ignore[arg-type]
    unit: str
    accounting: str
    issued: MetricValue
    used: MetricValue
    available: MetricValue
    period: Optional[str] = None
    source_labels: tuple[str, ...] = ()
    bottleneck: Optional[Bottleneck] = None
    enforcement: Literal["server", "client_channel"] = "server"
    reserved: Optional[MetricValue] = None
    expires_at: Optional[str] = None

    @model_validator(mode="after")
    def _check(self):
        spec = METRIC_SPECS[self.metric]
        if self.unit != spec["unit"] or self.accounting != spec["accounting"]:
            raise ValueError(f"metric {self.metric} must use unit/accounting {spec}")
        if any(label not in SAFE_SOURCE_LABELS for label in self.source_labels):
            raise ValueError("source labels outside the safe allowlist")
        return self


class OverviewContext(_Frozen):
    subject_id: str
    account_id: str
    tenant_id: str
    account_type: Literal["mono", "multi"]
    plan: str
    membership_role: Literal["owner", "member"]
    entitlement_version: int


class AccessOrigin(_Frozen):
    origin: Literal["personal_trial", "personal_access_period", "campaign_demo", "standard"]
    starts_at: Optional[str] = None
    ends_at: Optional[str] = None
    source_label: str

    @field_validator("source_label")
    @classmethod
    def _safe(cls, value):
        if value not in SAFE_SOURCE_LABELS:
            raise ValueError("source labels outside the safe allowlist")
        return value


class OverviewState(_Frozen):
    account_active: bool
    can_operate: bool
    reasons: tuple[str, ...] = ()

    @field_validator("reasons")
    @classmethod
    def _catalog(cls, value):
        if any(code not in REASON_CODES for code in value):
            raise ValueError("reason code outside catalog")
        return value


class SessionClocks(_Frozen):
    session_id: str
    issued_at: str
    auth_time: Optional[str]
    last_seen_at: str
    idle_expires_at: str
    absolute_expires_at: str
    timing_kind: Literal["personal", "demo"]


class BaselineLimitsBlock(_Frozen):
    max_rows: int
    max_folds: int
    max_horizon: int
    max_seasonal_period: int
    max_models: int


class CapabilitiesBlock(_Frozen):
    can_run_baseline_models: bool
    can_tune_models: bool
    can_train_custom_models: bool
    can_save_history: bool
    can_use_api: bool
    can_upload_own_data: bool
    watermark_exports: bool
    restricted_stage_ids: tuple[str, ...] = ()
    baseline_limits: Optional[BaselineLimitsBlock] = None
    max_dataset_rows: Optional[int] = None
    max_api_calls_per_month: Optional[int] = None
    max_analyses_total: Optional[int] = None


class Diagnostics(_Frozen):
    errors: tuple[str, ...] = ()

    @field_validator("errors")
    @classmethod
    def _allowlist(cls, value):
        if any(code not in REASON_CODES for code in value):
            raise ValueError("diagnostics errors outside the reason allowlist")
        return value


def _demo_time(value):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("demo timestamp requires an explicit timezone")
    return parsed


class PersonalTrialProjection(_Frozen):
    state: Literal["active", "ended", "superseded"]
    issued_at: str
    expires_at: str

    @model_validator(mode="after")
    def _dates(self):
        if _demo_time(self.issued_at) >= _demo_time(self.expires_at):
            raise ValueError("invalid trial interval")
        return self


class CampaignDemoProjection(_Frozen):
    issued_at: str
    expires_at: str
    campaign_starts_at: str
    campaign_ends_at: str
    retention_hours: int = Field(ge=1, le=720, strict=True)
    cleanup_not_before: str

    @model_validator(mode="after")
    def _dates(self):
        if (_demo_time(self.issued_at) >= _demo_time(self.expires_at)
                or _demo_time(self.campaign_starts_at) >= _demo_time(self.campaign_ends_at)
                or _demo_time(self.cleanup_not_before) < _demo_time(self.expires_at)):
            raise ValueError("invalid campaign/grant/retention interval")
        return self


class DemoProjection(_Frozen):
    personal_trial: Optional[PersonalTrialProjection] = None
    campaign: Optional[CampaignDemoProjection] = None


class PersonalAccountOverview(_Frozen):
    schema_version: Literal["personal_account.overview/1"]
    observed_at: str
    server_now: str
    context: OverviewContext
    access_origin: AccessOrigin
    state: OverviewState
    session: SessionClocks
    capabilities: CapabilitiesBlock
    resources: tuple[MetricRow, ...]
    diagnostics: Diagnostics
    # PA04 additive projection: current Account only, no source credentials.
    demo: Optional[DemoProjection] = None


class AvailabilityEntry(_Frozen):
    action: Literal["open", "resume", "restore", "view"]
    state: Literal["allowed", "blocked", "unknown"]
    reasons: tuple[str, ...] = ()

    @field_validator("reasons")
    @classmethod
    def _catalog(cls, value):
        if any(code not in REASON_CODES for code in value):
            raise ValueError("reason code outside catalog")
        return value


class RunRow(_Frozen):
    workspace_saved_at: Optional[str] = None
    working_data: Literal["session_pointer", "raw_available", "source_missing", "unknown"] = "unknown"
    run_id: str
    dataset_name: str
    target_column: Optional[str]
    created_at: str
    last_active_at: str
    status: Literal["active", "paused", "completed", "abandoned"]
    author: Optional[str] = None
    availability: tuple[AvailabilityEntry, ...]


class RunsFilters(_Frozen):
    status: Optional[Literal["active", "paused", "completed", "abandoned"]] = None


class PersonalAccountRuns(_Frozen):
    schema_version: Literal["personal_account.runs/1"]
    observed_at: str
    server_now: str
    account_id: str
    tenant_id: str
    history_mode: Literal["saved_history", "current_session_only"]
    filters: RunsFilters
    notice: tuple[str, ...] = ()
    rows: tuple[RunRow, ...]
    next_cursor: Optional[str] = None

    @field_validator("notice")
    @classmethod
    def _catalog(cls, value):
        if any(code not in REASON_CODES for code in value):
            raise ValueError("notice codes outside the reason allowlist")
        return value

    @model_validator(mode="after")
    def _cursor_needs_rows(self):
        if self.next_cursor is not None and not self.rows:
            raise ValueError("a continuation cursor without rows is inconsistent")
        return self
