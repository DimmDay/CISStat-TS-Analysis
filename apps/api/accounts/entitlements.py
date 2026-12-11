"""AUTH-08 Account policy. No role, browser clock or cached cookie plan."""

from collections.abc import Mapping
from datetime import UTC, datetime

from apps.api.plans import INTERNAL_CAPABILITIES, PLAN_DEFINITIONS, PlanName


def account_is_active(account, *, now=None):
    """Half-open lifetime; missing/malformed persisted attributes fail closed."""
    now = now if now is not None else datetime.now(UTC)
    if now.tzinfo is None:
        raise ValueError("aware account clock required")
    if account is None:
        return False
    status = account["status"] if isinstance(account, Mapping) else account.status
    if status != "active":
        return False
    deadline = (
        account["plan_expires_at"]
        if isinstance(account, Mapping)
        else account.plan_expires_at
    )
    if deadline is not None and deadline.tzinfo is None:
        raise ValueError("aware account expiry required")
    return deadline is None or now < deadline


def resource_limits(connection, account_id):
    """Optional additive schema: old deployment keeps its tariff defaults."""
    from .resource_limits import ResourceLimits

    if not connection.execute(
        "SELECT to_regclass('auth_account_resource_limits') AS present"
    ).fetchone()["present"]:
        return ResourceLimits()
    from apps.api.billing.resource_migrations import VERSION, CHECKSUM
    from apps.api.authentication.errors import AuthSchemaNotReady

    version = connection.execute(
        "SELECT checksum FROM auth_schema_versions WHERE version=%s", (VERSION,)
    ).fetchone()
    if not version or version["checksum"] != CHECKSUM:
        raise AuthSchemaNotReady()
    from .personal_access import binding

    active = binding(connection, account_id)
    if active is not None:
        return ResourceLimits(**active["policy"].limits.model_dump())
    row = connection.execute(
        "SELECT limits FROM auth_account_resource_limits WHERE account_id=%s",
        (account_id,),
    ).fetchone()
    return ResourceLimits.model_validate(row["limits"] if row else {})


def account_capabilities(account, *, now=None, connection=None):
    if not account_is_active(account, now=now):
        raise ValueError("inactive account")
    caps = (
        INTERNAL_CAPABILITIES
        if account.plan == "internal"
        else PLAN_DEFINITIONS[PlanName(account.plan)]
    )
    # No shared mutable policy objects between requests or consumers.
    effective = caps.model_copy(deep=True)
    if connection is not None:
        from .personal_access import binding

        active = binding(connection, account.account_id)
        if active is not None and (
            account.plan != active["policy"].plan
            or account.plan_expires_at != active["ends_at"]
        ):
            from apps.api.authentication.errors import AuthSchemaNotReady

            raise AuthSchemaNotReady()
        for name, value in (
            resource_limits(connection, account.account_id)
            .model_dump(exclude_none=True)
            .items()
        ):
            setattr(effective, name, value)
    return effective
