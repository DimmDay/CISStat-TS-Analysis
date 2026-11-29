"""Numeric research ceilings only; no entitlement feature grants."""

from pydantic import BaseModel, ConfigDict, Field


class ResourceLimits(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    max_dataset_rows: int | None = Field(default=None, ge=1, le=1000000000, strict=True)
    max_api_calls_per_month: int | None = Field(
        default=None, ge=0, le=1000000000, strict=True
    )
    max_analyses_total: int | None = Field(
        default=None, ge=0, le=1000000000, strict=True
    )
