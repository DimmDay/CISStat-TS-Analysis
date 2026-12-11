"""ARP-05 allowlisted form DTOs; no runtime imports or authority."""

from uuid import UUID
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, AwareDatetime
from .diagnostics_contract import (
    DiagnosticAccount,
    DiagnosticIdentity,
    AccessPeriodProjection,
)
from .personal_access_contract import PersonalPolicy


class FormRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class ProfileContextRequest(FormRecord):
    account_id: UUID
    subject_id: UUID
    funding_scope_id: UUID | None = None


class FundingSourceChoice(FormRecord):
    scope_id: UUID
    version: int
    starts_at: AwareDatetime
    ends_at: AwareDatetime | None


class FundingBudgetView(FormRecord):
    metric: Literal["cu", "analysis", "api", "concurrency"]
    period: str
    version: int
    limit_units: str | None
    spent: str
    reserved: str
    available: str | None


class FundingSourceView(FundingSourceChoice):
    budgets: list[FundingBudgetView] = Field(max_length=128)


class ProfileContextResponse(FormRecord):
    schema_version: Literal["arp.profile-context/1"] = "arp.profile-context/1"
    observed_at: AwareDatetime
    account: DiagnosticAccount
    identity: DiagnosticIdentity
    prepared_profile_version: int
    prepared_policy: PersonalPolicy | None
    initial_policy: PersonalPolicy
    active_policy: PersonalPolicy | None
    access_period: AccessPeriodProjection | None
    runtime_enabled: bool
    sources: list[FundingSourceChoice] = Field(max_length=100)
    sources_truncated: bool
    source: FundingSourceView | None
