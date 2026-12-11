"""ARP-03 bounded commands, deliberately not the trusted AccountChange patch."""

import json
from datetime import datetime
from typing import Literal, Annotated
from uuid import UUID
from pydantic import ConfigDict, TypeAdapter, BaseModel, BeforeValidator
from .personal_access_contract import TargetCommand, IssueAccess, EditPolicy


class LifecycleError(ValueError):
    def __init__(self):
        super().__init__("invalid_lifecycle_command")


class LifecycleChange(TargetCommand):
    # UUIDs arrive as JSON strings in FastAPI's Python validation mode. The
    # inherited version/count fields remain explicitly strict integers.
    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        strict=False,
        revalidate_instances="always",
        hide_input_in_errors=True,
    )
    contract_version: Literal["arp.lifecycle/1"]
    operation: Literal["suspend_account", "restore_account"]


class IssueAccessRequest(IssueAccess):
    model_config = LifecycleChange.model_config


class EditPolicyRequest(EditPolicy):
    model_config = LifecycleChange.model_config


class PersonalAccessReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    command_id: UUID
    account_id: UUID
    operation: Literal["edit_policy", "issue_access"]
    entitlement_version: int
    profile_version: int
    access_version: int
    period_id: UUID | None
    ends_at: datetime | None = None
    resource_period_issued: bool
    credited_micro_cu: str


LifecycleRequest = LifecycleChange | IssueAccessRequest | EditPolicyRequest
COMMAND = TypeAdapter(LifecycleRequest)


def parse_lifecycle(raw):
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
        if not isinstance(raw, str) or len(raw.encode("utf8")) > 16384:
            raise ValueError("bounded JSON required")
        data = json.loads(raw, object_pairs_hook=unique, parse_constant=nonfinite)
        return COMMAND.validate_json(json.dumps(data))
    except (ValueError, TypeError, RecursionError, UnicodeError):
        raise LifecycleError() from None


class LifecycleReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    command_id: UUID
    account_id: UUID
    operation: Literal["suspend_account", "restore_account"]
    entitlement_version: int
    status: Literal["active", "suspended"]
    plan_expires_at: datetime | None
    resource_period_issued: Literal[False] = False
    admission_evaluated: Literal[False] = False
    sessions_restored: Literal[False] = False


def http_command(value):
    return parse_lifecycle(json.dumps(value)) if isinstance(value, dict) else value


LifecyclePayload = Annotated[LifecycleRequest, BeforeValidator(http_command)]


IssueAccessPayload = Annotated[IssueAccessRequest, BeforeValidator(http_command)]
