"""ARP-02 bounded read-only diagnostics. IDs select targets, never assert authority."""

from typing import Literal
from uuid import UUID
from pydantic import AwareDatetime, BaseModel, ConfigDict, model_validator
from apps.api.billing.resource_contract import Lookup
from apps.api.accounts.resource_limits import ResourceLimits


class DiagnosticLookup(Lookup):
    account_id: UUID | None = None


class DiagnosticRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class DiagnosticAccount(DiagnosticRecord):
    account_id: UUID
    account_type: Literal["mono", "multi"]
    plan: Literal["demo", "starter", "professional", "enterprise", "internal"]
    status: Literal["active", "suspended", "closed"]
    entitlement_version: int
    plan_expires_at: AwareDatetime | None
    membership_status: Literal["active", "revoked"]


class DiagnosticIdentity(DiagnosticRecord):
    subject_id: UUID
    subject_version: int
    kind: Literal["person", "service"]
    status: Literal["active", "suspended"]
    email_verified: bool | None


class DiagnosticIssue(DiagnosticRecord):
    code: Literal[
        "personal_profile_managed",
        "funding_not_approved",
        "account_expired",
        "account_suspended",
        "account_closed",
        "identity_suspended",
        "identity_not_person",
        "membership_revoked",
        "email_unverified",
        "scope_expired",
        "scope_not_started",
        "scope_paused",
        "scope_closed",
        "scope_chain_inconsistent",
        "resource_account_not_found",
        "resource_forum_managed",
        "wallet_locked",
        "wallet_not_configured",
        "cu_insufficient_for_positive_quote",
        "budget_exhausted",
    ]
    level: Literal[
        "access_period",
        "account",
        "identity",
        "membership",
        "sponsor",
        "campaign",
        "grant",
        "wallet",
        "resources",
    ]
    resource_id: UUID | None
    at: AwareDatetime | None
    metric: Literal["cu", "api", "analysis", "concurrency"] | None = None
    period: str | None = None


class DiagnosticScope(DiagnosticRecord):
    scope_id: UUID
    parent_id: UUID | None
    kind: Literal["sponsor", "campaign", "account", "grant", "access_period"]
    status: Literal["active", "paused", "closed"]
    counter_only: bool = False
    state: Literal["active", "paused", "closed", "not_started", "expired"]
    starts_at: AwareDatetime
    ends_at: AwareDatetime | None


class DiagnosticWallet(DiagnosticRecord):
    enabled: bool
    status: Literal["active", "locked", "not_configured"]
    available_micro_cu: str
    reserved_micro_cu: str
    expired_available_micro_cu: str


class DiagnosticTrial(DiagnosticRecord):
    issued_at: AwareDatetime
    expires_at: AwareDatetime


class AccessPeriodProjection(DiagnosticRecord):
    period_id: UUID
    profile_version: int
    access_version: int
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    funding_scope_id: UUID


class AccountDiagnosis(DiagnosticRecord):
    observed_at: AwareDatetime
    account_eligible: bool
    allocation_eligible: bool
    has_resource_view: bool
    admission_evaluated: Literal[False]
    snapshot_read_only: bool
    snapshot_isolation: Literal["repeatable read"]
    entry_lockdown: bool
    account_issues: list[DiagnosticIssue]
    resource_issues: list[DiagnosticIssue]
    observations: list[DiagnosticIssue]
    scopes: list[DiagnosticScope]
    legacy_scopes: list[DiagnosticScope] = []
    access_period: AccessPeriodProjection | None = None
    prepared_profile_version: int = 0
    scope_state: Literal["complete", "not_provisioned", "inconsistent"]
    wallet: DiagnosticWallet
    trial: DiagnosticTrial | None
    configured_limits: ResourceLimits
    policy_limits: ResourceLimits


class DiagnosticsResponse(DiagnosticRecord):
    schema_version: Literal["arp.diagnostics/1"] = "arp.diagnostics/1"
    label: str
    identity: DiagnosticIdentity
    accounts: list[DiagnosticAccount]
    selected_account_id: UUID | None
    report: AccountDiagnosis | None
    truncated: bool
