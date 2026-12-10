"""ARP-01/1 contracts and pure planning; no authority, persistence or runtime wiring.

Snapshots are internal inputs from a future transaction, never browser claims.
A successful plan authorizes nothing. ARP-03/04 must re-read, authorize, lock,
CAS and audit atomically before any access/resource change can be applied.
"""

from datetime import UTC, datetime, timedelta
import hashlib
import json
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    field_validator,
    model_validator,
)

from apps.api.accounts.resource_limits import ResourceLimits
from apps.api.plans import PLAN_DEFINITIONS, PlanName

VERSION = "arp.personal_access/1"
MAX_UNITS = 9223372036854775807
Count = Annotated[int, Field(strict=True, ge=0, le=MAX_UNITS)]
Version = Annotated[int, Field(strict=True, ge=1, le=MAX_UNITS)]
Money = Annotated[int, Field(strict=True, ge=0, le=1000000000000)]
Quota = Annotated[int, Field(strict=True, ge=0, le=1000000000)]
Concurrency = Annotated[int, Field(strict=True, ge=1, le=32)]
UtcInstant = Annotated[AwareDatetime, AfterValidator(lambda v: v.astimezone(UTC))]
Plan = Literal["starter", "professional", "enterprise"]
AccountType = Literal["mono", "multi"]
Metric = Literal["cu", "analysis", "api", "concurrency"]
ApiPeriod = Annotated[str, Field(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")]
BudgetPeriod = Annotated[str, Field(pattern=r"^(lifetime|[0-9]{4}-(0[1-9]|1[0-2]))$")]

CODES = frozenset(
    {
        "invalid_access_contract",
        "access_target_mismatch",
        "access_precondition_conflict",
        "account_suspended",
        "account_closed",
        "identity_suspended",
        "identity_not_person",
        "membership_revoked",
        "membership_missing",
        "forum_managed",
        "personal_plan_required",
        "wallet_locked",
        "resource_explicitly_inactive",
        "counter_scope_incompatible",
        "access_transition_busy",
        "access_period_invalid",
        "access_period_changed",
        "profile_limit_below_usage",
        "funding_not_approved",
        "funding_inactive",
        "funding_period_not_covered",
        "funding_budget_missing",
        "funding_precondition_conflict",
        "funding_capacity_not_finite",
        "funding_capacity_insufficient",
        "wallet_funding_insufficient",
        "wallet_amount_overflow",
    }
)


class ContractError(ValueError):
    def __init__(self, code):
        if code not in CODES:
            raise TypeError("unknown access contract code")
        self.code = code
        super().__init__(code)


class Record(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        strict=True,
        revalidate_instances="always",
        hide_input_in_errors=True,
    )


class NumericLimits(ResourceLimits):
    # Full replacement. Omission is invalid; explicit null inherits the plan.
    max_dataset_rows: int | None = Field(ge=1, le=1000000000, strict=True)
    max_api_calls_per_month: int | None = Field(ge=0, le=1000000000, strict=True)
    max_analyses_total: int | None = Field(ge=0, le=1000000000, strict=True)


class PersonalPolicy(Record):
    plan: Plan
    limits: NumericLimits
    concurrency: Concurrency


class TargetCommand(Record):
    contract_version: Literal["arp.personal_access/1"]
    account_id: UUID
    subject_id: UUID
    expected_account_version: Version
    expected_subject_version: Version
    expected_account_type: AccountType
    acknowledge_multi_account_id: UUID | None
    reason: str = Field(min_length=1, max_length=256, pattern=r"\S")
    idempotency_key: str = Field(min_length=16, max_length=128, repr=False)

    @model_validator(mode="after")
    def bind_multi_ack(self):
        if self.expected_account_type == "multi":
            if self.acknowledge_multi_account_id != self.account_id:
                raise ValueError("account-bound MULTI acknowledgment required")
        elif self.acknowledge_multi_account_id is not None:
            raise ValueError("MONO does not take a MULTI acknowledgment")
        return self


class EditPolicy(TargetCommand):
    operation: Literal["edit_policy"]
    expected_profile_version: Count  # 0 = no prepared profile yet
    policy: PersonalPolicy


class BudgetVersion(Record):
    metric: Metric
    period: BudgetPeriod
    version: Version

    @model_validator(mode="after")
    def correct_period(self):
        if (self.metric == "api") == (self.period == "lifetime"):
            raise ValueError("API requires UTC month; other budgets require lifetime")
        return self


class FundingExpectation(Record):
    scope_id: UUID
    expected_version: Version
    budgets: tuple[BudgetVersion, ...] = Field(min_length=3, max_length=16)

    @model_validator(mode="after")
    def unique_budgets(self):
        if len({(b.metric, b.period) for b in self.budgets}) != len(self.budgets):
            raise ValueError("duplicate funding budget")
        return self


class ResourceEnvelope(Record):
    analyses: Quota
    api_calls_per_month: Quota
    concurrency: Concurrency
    cu_micro: Money


class PromotionalCredit(Record):
    # Source and expires_at are server-derived: promotional; period.ends_at.
    micro_cu: Money


class IssueAccess(TargetCommand):
    operation: Literal["issue_access"]
    expected_profile_version: Version
    expected_access_version: Count
    expected_current_period_id: UUID | None
    start_mode: Literal["immediate"]
    ends_at: UtcInstant
    envelope: ResourceEnvelope
    credit: PromotionalCredit
    funding: FundingExpectation
    acknowledge_shared_funding: bool = Field(
        strict=True, json_schema_extra={"const": True}
    )

    @field_validator("acknowledge_shared_funding")
    @classmethod
    def explicit_shared_source(cls, value):
        if value is not True:
            raise ValueError("explicit shared funding acknowledgment required")
        return value

    @model_validator(mode="after")
    def coherent_request(self):
        if (self.expected_access_version == 0) != (
            self.expected_current_period_id is None
        ):
            raise ValueError("access head version and previous period must agree")
        if self.credit.micro_cu > self.envelope.cu_micro:
            raise ValueError("new credit exceeds explicit period envelope")
        return self


Command = Annotated[EditPolicy | IssueAccess, Field(discriminator="operation")]
COMMAND = TypeAdapter(Command)


class PreparedProfile(Record):
    account_id: UUID
    version: Version
    policy: PersonalPolicy


class AccountSnapshot(Record):
    """Internal transaction facts, not an accepted command or auth proof."""

    account_id: UUID
    subject_id: UUID
    subject_version: Version
    account_type: AccountType
    account_status: Literal["active", "suspended", "closed"]
    subject_status: Literal["active", "suspended"]
    subject_kind: Literal["person", "service"]
    membership_status: Literal["active", "revoked", "missing"]
    plan: Literal["starter", "professional", "enterprise", "internal", "demo"]
    plan_expires_at: UtcInstant | None
    entitlement_version: Version
    profile_version: Count
    access_version: Count
    current_period_id: UUID | None
    current_period_status: Literal["none", "active", "paused", "closed"]
    legacy_resource_restriction: Literal[
        "none", "not_started", "paused", "closed", "inconsistent"
    ]
    counter_scope_state: Literal["absent", "compatible", "incompatible"]
    forum_managed: bool
    analysis_spent: Count
    analysis_reserved: Count
    api_spent: Count
    api_reserved: Count
    api_period: ApiPeriod
    concurrency_reserved: Count
    wallet_status: Literal["active", "locked", "not_configured"]
    wallet_available_micro_cu: Count
    wallet_reserved_micro_cu: Count
    open_reservations: Count
    open_workers: Count


class FundingBudget(BudgetVersion):
    limit_units: Count | None
    spent: Count
    reserved: Count


class FundingSnapshot(Record):
    """Explicitly approved root sponsor with its live projection versions."""

    scope_id: UUID
    kind: Literal["sponsor"]
    parent_id: None
    version: Version
    approved_for_admin: bool
    status: Literal["active", "paused", "closed"]
    starts_at: UtcInstant
    ends_at: UtcInstant | None
    budgets: tuple[FundingBudget, ...] = Field(min_length=3, max_length=16)

    @model_validator(mode="after")
    def unique_budgets(self):
        if len({(b.metric, b.period) for b in self.budgets}) != len(self.budgets):
            raise ValueError("duplicate funding projection")
        return self


class TransitionPlan(Record):
    contract_version: Literal["arp.personal_access/1"] = VERSION
    runtime_effect: Literal["none"] = "none"
    legacy_history_action: Literal["retain"] = "retain"
    account_id: UUID
    account_type: AccountType
    profile_version: Version
    replaces_period_id: UUID | None
    starts_at: UtcInstant
    ends_at: UtcInstant
    api_periods: tuple[ApiPeriod, ...]
    remaining_analyses: Quota
    current_month_api_available: Quota
    concurrency_available: Concurrency
    funding_scope_id: UUID
    funding_is_shared: Literal[True] = True
    wallet_available_after_credit_micro_cu: Count
    issue_promotional_micro_cu: Money
    credit_expires_at: UtcInstant | None


def parse_command(raw):
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError("duplicate key")
            result[k] = v
        return result

    def nonfinite(_):
        raise ValueError("nonfinite JSON")

    try:
        if not isinstance(raw, str) or len(raw) > 65536:
            raise ValueError("bounded JSON required")
        data = json.loads(raw, object_pairs_hook=unique, parse_constant=nonfinite)
        return COMMAND.validate_json(json.dumps(data), strict=True)
    except (ValueError, TypeError, RecursionError):
        raise ContractError("invalid_access_contract") from None


def command_digest(command):
    # Revalidate instances produced with model_copy/model_construct as well.
    try:
        if not isinstance(command, (EditPolicy, IssueAccess)):
            raise ValueError("typed command required")
        validated = parse_command(command.model_dump_json(warnings="none"))
    except (ValueError, TypeError):
        raise ContractError("invalid_access_contract") from None
    body = json.dumps(
        validated.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256((VERSION + "\0" + body).encode()).hexdigest()


def api_months(start, end):
    month = start.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    result = []
    while month < end:
        result.append(month.strftime("%Y-%m"))
        month = (month.replace(day=28) + timedelta(days=4)).replace(day=1)
    return tuple(result)


def _revalidate(kind, value):
    try:
        if not isinstance(value, kind):
            raise ValueError("typed internal value required")
        return kind.model_validate(value.model_dump(warnings="none"))
    except (ValidationError, ValueError, TypeError):
        raise ContractError("invalid_access_contract") from None


def build_transition_plan(command, profile, account, funding, *, now):
    """Pure preflight specification. Does not authenticate, commit or issue access."""
    cmd = _revalidate(IssueAccess, command)
    profile = _revalidate(PreparedProfile, profile)
    a = _revalidate(AccountSnapshot, account)
    funding = _revalidate(FundingSnapshot, funding)
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ContractError("access_period_invalid")
    now = now.astimezone(UTC)
    if (
        cmd.account_id != a.account_id
        or profile.account_id != a.account_id
        or cmd.subject_id != a.subject_id
        or cmd.funding.scope_id != funding.scope_id
        or funding.scope_id == a.account_id
    ):
        raise ContractError("access_target_mismatch")
    if (
        cmd.expected_account_version != a.entitlement_version
        or cmd.expected_subject_version != a.subject_version
        or cmd.expected_account_type != a.account_type
        or cmd.expected_profile_version != a.profile_version
        or profile.version != a.profile_version
        or cmd.expected_access_version != a.access_version
        or cmd.expected_current_period_id != a.current_period_id
    ):
        raise ContractError("access_precondition_conflict")
    for denied, code in (
        (a.account_status != "active", "account_" + a.account_status),
        (a.subject_status != "active", "identity_suspended"),
        (a.subject_kind != "person", "identity_not_person"),
        (a.membership_status != "active", "membership_" + a.membership_status),
        (a.forum_managed, "forum_managed"),
        (
            a.plan not in ("starter", "professional", "enterprise"),
            "personal_plan_required",
        ),
        (a.wallet_status == "locked", "wallet_locked"),
        (a.counter_scope_state == "incompatible", "counter_scope_incompatible"),
        (
            a.current_period_status in ("paused", "closed")
            or a.legacy_resource_restriction != "none",
            "resource_explicitly_inactive",
        ),
    ):
        if denied:
            raise ContractError(code)
    if any(
        (
            a.open_reservations,
            a.open_workers,
            a.concurrency_reserved,
            a.wallet_reserved_micro_cu,
            a.analysis_reserved,
            a.api_reserved,
        )
    ):
        raise ContractError("access_transition_busy")
    if not now < cmd.ends_at <= now + timedelta(days=366):
        raise ContractError("access_period_invalid")
    if a.api_period != now.strftime("%Y-%m"):
        raise ContractError("access_period_changed")
    limits = profile.policy.limits
    base = PLAN_DEFINITIONS[PlanName(profile.policy.plan)]
    cap = lambda name: (
        getattr(limits, name)
        if getattr(limits, name) is not None
        else getattr(base, name)
    )
    analysis_cap = cap("max_analyses_total")
    api_cap = cap("max_api_calls_per_month")
    if (
        analysis_cap is not None
        and analysis_cap < a.analysis_spent + a.analysis_reserved
        or api_cap is not None
        and api_cap < a.api_spent + a.api_reserved
    ):
        raise ContractError("profile_limit_below_usage")
    if not funding.approved_for_admin:
        raise ContractError("funding_not_approved")
    if funding.status != "active":
        raise ContractError("funding_inactive")
    if (
        funding.starts_at > now
        or funding.ends_at is not None
        and funding.ends_at < cmd.ends_at
    ):
        raise ContractError("funding_period_not_covered")
    if funding.version != cmd.funding.expected_version:
        raise ContractError("funding_precondition_conflict")
    months = api_months(now, cmd.ends_at)
    required = {
        ("cu", "lifetime"): cmd.envelope.cu_micro,
        ("analysis", "lifetime"): cmd.envelope.analyses,
        ("concurrency", "lifetime"): cmd.envelope.concurrency,
        **{("api", m): cmd.envelope.api_calls_per_month for m in months},
    }
    observed = {(b.metric, b.period): b for b in funding.budgets}
    expected = {(b.metric, b.period): b.version for b in cmd.funding.budgets}
    for key, amount in required.items():
        row = observed.get(key)
        if row is None:
            raise ContractError("funding_budget_missing")
        if key not in expected or expected[key] != row.version:
            raise ContractError("funding_precondition_conflict")
        if row.limit_units is None:
            raise ContractError("funding_capacity_not_finite")
        if max(0, row.limit_units - row.spent - row.reserved) < amount:
            raise ContractError("funding_capacity_insufficient")
    # Unknown preconditions cannot assert a different budget set than the checked window.
    if set(expected) != set(required):
        raise ContractError("funding_precondition_conflict")
    wallet_after = a.wallet_available_micro_cu + cmd.credit.micro_cu
    if wallet_after > MAX_UNITS:
        raise ContractError("wallet_amount_overflow")
    if wallet_after < cmd.envelope.cu_micro:
        raise ContractError("wallet_funding_insufficient")
    return TransitionPlan(
        account_id=a.account_id,
        account_type=a.account_type,
        profile_version=profile.version,
        replaces_period_id=a.current_period_id,
        starts_at=now,
        ends_at=cmd.ends_at,
        api_periods=months,
        remaining_analyses=(
            min(
                cmd.envelope.analyses,
                analysis_cap - a.analysis_spent - a.analysis_reserved,
            )
            if analysis_cap is not None
            else cmd.envelope.analyses
        ),
        current_month_api_available=(
            min(
                cmd.envelope.api_calls_per_month, api_cap - a.api_spent - a.api_reserved
            )
            if api_cap is not None
            else cmd.envelope.api_calls_per_month
        ),
        concurrency_available=min(profile.policy.concurrency, cmd.envelope.concurrency),
        funding_scope_id=funding.scope_id,
        wallet_available_after_credit_micro_cu=wallet_after,
        issue_promotional_micro_cu=cmd.credit.micro_cu,
        credit_expires_at=cmd.ends_at if cmd.credit.micro_cu else None,
    )
