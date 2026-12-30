"""Named-admin resource commands, never client-supplied actor or holds."""

from pydantic import AwareDatetime, Field, field_validator, model_validator
from typing import Literal
from apps.api.accounts.resource_limits import ResourceLimits
from apps.api.accounts.team_contract import Body, normalize_email


class Lookup(Body):
    self: bool = Field(default=False, strict=True)
    email: str | None = None

    @field_validator("email", mode="before")
    @classmethod
    def email_value(cls, value):
        return normalize_email(value) if value is not None else None

    @model_validator(mode="after")
    def one_target(self):
        if self.self == (self.email is not None):
            raise ValueError("exactly one target required")
        return self


class Allocation(Body):
    expected_version: int = Field(ge=1, strict=True)
    idempotency_key: str = Field(min_length=1, max_length=128, repr=False)
    api_period: str = Field(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")
    reason: str = Field(min_length=1, max_length=256, pattern=r"\S")
    limits: ResourceLimits
    # NULL is authorized against persisted Account/scope by the service.
    concurrency: int | None = Field(ge=1, le=32, strict=True)
    credit_micro_cu: int = Field(default=0, ge=0, le=1000000000000, strict=True)
    credit_expires_at: AwareDatetime | None = None
    expand_parent_budgets: bool = Field(default=False, strict=True)

    @model_validator(mode="after")
    def expiry_requires_credit(self):
        if self.credit_expires_at is not None and not self.credit_micro_cu:
            raise ValueError("expiry requires positive credit")
        return self


class OperationRemoval(Body):
    expected_fence: int = Field(ge=1, le=9007199254740991, strict=True)
    idempotency_key: str = Field(min_length=1, max_length=128, repr=False)
    reason: str = Field(min_length=1, max_length=256, pattern=r'\S')


class HoldDecision(OperationRemoval):
    expected_reservation_version: int = Field(ge=1, le=9007199254740991, strict=True)
    decision: Literal['release','charge']
    accept_risk: bool = Field(strict=True)

    @field_validator('accept_risk')
    @classmethod
    def explicit_risk(cls,value):
        if not value:raise ValueError('explicit administrative acceptance required')
        return value
