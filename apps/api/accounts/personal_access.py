"""One authoritative funded-period reader. Missing/invalid head never falls back."""

from datetime import datetime, UTC
from uuid import UUID
from .personal_access_contract import PersonalPolicy
from apps.api.authentication.errors import AuthSchemaNotReady
from apps.api.authentication.context import auth_error

RUNTIME_CONTRACT = "arp.personal_access/1"


def budget_applies(scope, metric):
    return not (scope.get("counter_only") and metric == "cu")


def installed(c):
    present = c.execute(
        "SELECT COALESCE(to_regclass('auth_account_access_heads'),to_regclass('auth_account_access_periods'),to_regclass('auth_personal_profile_revisions')) AS present"
    ).fetchone()["present"]
    row = c.execute(
        "SELECT checksum FROM auth_schema_versions WHERE version=%s",
        ("0040_admin_personal_access",),
    ).fetchone()
    if not present and not row:
        return False
    from .personal_access_migrations import check_schema

    check_schema(c)
    return True


def binding(c, aid, *, validate_lifetime=False, now=None):
    aid = UUID(str(aid))
    if not installed(c):
        return None
    h = c.execute(
        "SELECT * FROM auth_account_access_heads WHERE account_id=%s", (aid,)
    ).fetchone()
    if not h:
        if c.execute(
            "SELECT 1 FROM auth_account_access_periods WHERE account_id=%s LIMIT 1",
            (aid,),
        ).fetchone():
            raise AuthSchemaNotReady()
        return None
    p = c.execute(
        "SELECT * FROM auth_account_access_periods WHERE account_id=%s AND period_id=%s",
        (aid, h["period_id"]),
    ).fetchone()
    if not p:
        raise AuthSchemaNotReady()
    r = c.execute(
        "SELECT policy FROM auth_personal_profile_revisions WHERE account_id=%s AND version=%s",
        (aid, p["profile_version"]),
    ).fetchone()
    if not r:
        raise AuthSchemaNotReady()
    policy = PersonalPolicy.model_validate_json(__import__("json").dumps(r["policy"]))
    own = c.execute(
        "SELECT * FROM auth_budget_scopes WHERE scope_id=%s", (aid,)
    ).fetchone()
    period = c.execute(
        "SELECT * FROM auth_budget_scopes WHERE scope_id=%s", (p["scope_id"],)
    ).fetchone()
    source = c.execute(
        "SELECT * FROM auth_budget_scopes WHERE scope_id=%s", (p["funding_scope_id"],)
    ).fetchone()
    approved = c.execute(
        "SELECT * FROM auth_admin_access_funding_sources WHERE scope_id=%s",
        (p["funding_scope_id"],),
    ).fetchone()
    if (
        not own
        or own["kind"] != "account"
        or own["account_id"] != aid
        or own["ends_at"] is not None
        or not period
        or period["kind"] != "access_period"
        or period["account_id"] != aid
        or period["parent_id"] != p["funding_scope_id"]
        or period["starts_at"] != p["starts_at"]
        or period["ends_at"] != p["ends_at"]
        or not source
        or source["kind"] != "sponsor"
        or source["parent_id"] is not None
        or not approved
    ):
        raise AuthSchemaNotReady()
    scopes = [source, dict(own, counter_only=True), period]
    if validate_lifetime:
        now = now or c.execute("SELECT clock_timestamp() AS now").fetchone()["now"]
        if approved["status"] != "active":
            auth_error(403, "funding_not_approved")
        if any(
            s["status"] != "active"
            or now < s["starts_at"]
            or s["ends_at"] is not None
            and now >= s["ends_at"]
            for s in scopes
        ):
            auth_error(403, "budget_scope_inactive")
    return dict(
        p, access_version=h["version"], policy=policy, scopes=scopes, approval=approved
    )


def chain(c, aid, *, lock=False):
    b = binding(c, aid)
    if b is None:
        return None
    if lock:
        # Same sponsor -> account -> access_period order as the coordinator.
        for s in b["scopes"]:
            c.execute(
                "SELECT scope_id FROM auth_budget_scopes WHERE scope_id=%s FOR UPDATE",
                (s["scope_id"],),
            ).fetchone()
        b = binding(c, aid, validate_lifetime=True)
    return b["scopes"]


def public_binding(b):
    if b is None:
        return None
    return {
        k: b[k]
        for k in (
            "period_id",
            "profile_version",
            "access_version",
            "starts_at",
            "ends_at",
            "funding_scope_id",
        )
    }
