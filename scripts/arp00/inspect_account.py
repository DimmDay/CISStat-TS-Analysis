#!/usr/bin/env python3
"""ARP-00 trusted local operator: one READ ONLY snapshot, no HTTP or repair.

Can also run from stdin in the existing API image after a reviewed git pull:
  docker compose -p cisstat-stack exec -T api python - --email user@example.test \
      < scripts/arp00/inspect_account.py
Only the container reads its configured authority. No DSN argument or dump.
"""

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sys
from uuid import UUID

# File invocation and stdin invocation (/app cwd) both use existing API modules.
if "__file__" in globals() and __file__ != "<stdin>":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

ACCOUNT_FIELDS = (
    "account_id,account_type,plan,status,entitlement_version,plan_expires_at"
)
IDENTITY_FIELDS = "i.subject_id,i.kind,i.platform_role,i.status,i.subject_version"


def json_value(value):
    if isinstance(value, (UUID, datetime)):
        return value.isoformat() if isinstance(value, datetime) else str(value)
    if isinstance(value, dict):
        return {k: json_value(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [json_value(v) for v in value]
    return value


def reason(code, level, resource_id=None, **details):
    return dict(
        code=code,
        level=level,
        **({"resource_id": str(resource_id)} if resource_id is not None else {}),
        **details
    )


def account_reasons(account, now):
    result = []
    if account["status"] != "active":
        result.append(
            reason("account_" + account["status"], "account", account["account_id"])
        )
    if account["plan_expires_at"] is not None and now >= account["plan_expires_at"]:
        result.append(reason("account_expired", "account", account["account_id"]))
    return result


def scope_reasons(scopes, now):
    result = []
    for scope in scopes:
        common = dict(level=scope["kind"], resource_id=scope["scope_id"])
        if scope["status"] != "active":
            result.append(reason("scope_" + scope["status"], **common))
        if now < scope["starts_at"]:
            result.append(reason("scope_not_started", **common))
        if scope["ends_at"] is not None and now >= scope["ends_at"]:
            result.append(reason("scope_expired", **common))
    return result


def _scopes(c, aid):
    from apps.api.accounts.personal_access import chain

    current = chain(c, aid)
    if current is not None:
        return current, "complete"
    return _legacy_scopes(c, aid)


def _legacy_scopes(c, aid):
    leaf = c.execute(
        "SELECT scope_id FROM auth_budget_scopes WHERE account_id=%s AND kind='grant'",
        (aid,),
    ).fetchone()
    sid = leaf["scope_id"] if leaf else aid
    rows, seen = [], set()
    for _ in range(4):
        if sid in seen:
            return list(reversed(rows)), "inconsistent"
        seen.add(sid)
        row = c.execute(
            "SELECT scope_id,kind,parent_id,account_id,status,starts_at,ends_at,version "
            "FROM auth_budget_scopes WHERE scope_id=%s",
            (sid,),
        ).fetchone()
        if row is None:
            return list(reversed(rows)), "inconsistent" if rows else "not_provisioned"
        rows.append(row)
        if row["parent_id"] is None:
            if not any(r["kind"] == "account" and r["account_id"] == aid for r in rows):
                return list(reversed(rows)), "inconsistent"
            return list(reversed(rows)), "complete"
        sid = row["parent_id"]
    return list(reversed(rows)), "inconsistent"


def _wallet(c, aid, now):
    wallet = c.execute(
        "SELECT wallet_id,status,version FROM auth_wallets WHERE account_id=%s", (aid,)
    ).fetchone()
    groups = c.execute(
        """SELECT source,(expires_at IS NOT NULL AND expires_at<=%s) AS past_expiry,
        count(*) AS lots,sum(issued) AS issued,sum(available) AS available,sum(reserved) AS reserved,
        sum(spent) AS spent,sum(expired) AS expired,sum(refund_pending) AS refund_pending,
        sum(refunded) AS refunded FROM auth_wallet_lots WHERE account_id=%s
        GROUP BY source,past_expiry ORDER BY source,past_expiry""",
        (now, aid),
    ).fetchall()
    amount = lambda name, pred=lambda _: True: str(
        sum(int(g[name]) for g in groups if pred(g))
    )
    return dict(
        status=wallet["status"] if wallet else "not_configured",
        wallet_id=wallet["wallet_id"] if wallet else None,
        version=wallet["version"] if wallet else None,
        available_micro_cu=amount("available", lambda g: not g["past_expiry"]),
        expired_available_micro_cu=amount("available", lambda g: g["past_expiry"]),
        reserved_micro_cu=amount("reserved"),
        by_source=[
            dict(
                source=g["source"],
                past_expiry=g["past_expiry"],
                lots=g["lots"],
                **{
                    k + "_micro_cu": str(g[k])
                    for k in (
                        "issued",
                        "available",
                        "reserved",
                        "spent",
                        "expired",
                        "refund_pending",
                        "refunded",
                    )
                }
            )
            for g in groups
        ],
    )


def _snapshot(c, *, email, account_id):
    from apps.api.authentication.lockdown import engaged

    facts = c.execute(
        "SELECT transaction_timestamp() AS now, "
        "current_setting('transaction_read_only') AS ro, "
        "current_setting('transaction_isolation') AS isolation"
    ).fetchone()
    now = facts["now"]
    result = dict(
        schema="arp00.account_diagnosis/1",
        status="complete",
        observed_at=now,
        transaction=dict(read_only=facts["ro"] == "on", isolation=facts["isolation"]),
        entry_lockdown=engaged(),
        admission="not_evaluated",
    )
    identities = []
    if email is not None:
        # Do not silently hide suspended or unverified identities as the UI lookup does.
        identities = c.execute(
            "SELECT "
            + IDENTITY_FIELDS
            + ",bool_or(e.email_verified) AS email_verified "
            "FROM auth_identities i JOIN auth_external_identities e USING(subject_id) "
            "WHERE lower(e.email)=%s GROUP BY i.subject_id ORDER BY i.subject_id LIMIT 2",
            (email,),
        ).fetchall()
        if not identities:
            return dict(result, status="email_not_found")
        if len(identities) > 1:
            return dict(result, status="email_ambiguous")
        result["identities"] = identities
        subject = identities[0]["subject_id"]
        if account_id is None:
            accounts = c.execute(
                "SELECT "
                + ",".join("a." + k for k in ACCOUNT_FIELDS.split(","))
                + ",m.status AS membership_status FROM auth_accounts a "
                "JOIN auth_memberships m USING(account_id) WHERE m.subject_id=%s "
                "ORDER BY a.account_id LIMIT 101",
                (subject,),
            ).fetchall()
            if len(accounts) != 1:
                return dict(
                    result,
                    status=(
                        "account_selection_required"
                        if accounts
                        else "membership_missing"
                    ),
                    accounts=accounts[:100],
                    truncated=len(accounts) > 100,
                )
            account_id = accounts[0]["account_id"]
    account = c.execute(
        "SELECT " + ACCOUNT_FIELDS + " FROM auth_accounts WHERE account_id=%s",
        (account_id,),
    ).fetchone()
    if account is None:
        return dict(result, status="account_not_found")
    members = c.execute(
        "SELECT subject_id,account_role,status FROM auth_memberships "
        "WHERE account_id=%s ORDER BY subject_id LIMIT 101",
        (account_id,),
    ).fetchall()
    if len(members) > 100:
        return dict(result, status="membership_selection_too_large", account=account)
    if email is None:
        identities = c.execute(
            "SELECT " + IDENTITY_FIELDS + " FROM auth_identities i "
            "JOIN auth_memberships m USING(subject_id) WHERE m.account_id=%s ORDER BY i.subject_id",
            (account_id,),
        ).fetchall()
    else:
        # Diagnose the searched identity, even when its membership was revoked/missing.
        members = [m for m in members if m["subject_id"] == identities[0]["subject_id"]]
    result.update(account=account, identities=identities, memberships=members)
    ar = account_reasons(account, now)
    selection = []
    for identity in identities:
        reasons = list(ar)
        if identity["status"] != "active":
            reasons.append(
                reason("identity_suspended", "identity", identity["subject_id"])
            )
        if identity["kind"] != "person":
            reasons.append(
                reason("identity_not_person", "identity", identity["subject_id"])
            )
        member = next(
            (m for m in members if m["subject_id"] == identity["subject_id"]), None
        )
        if member is None or member["status"] != "active":
            reasons.append(
                reason(
                    "membership_missing" if member is None else "membership_revoked",
                    "membership",
                    identity["subject_id"],
                )
            )
        # This is Account selection eligibility, never a successful login promise.
        selection.append(
            dict(
                subject_id=identity["subject_id"], eligible=not reasons, reasons=reasons
            )
        )
    result["account_selection"] = selection
    scopes, state = _scopes(c, account_id)
    trial = c.execute(
        "SELECT subject_id,account_id,pool_id,lot_id,issued_at,expires_at "
        "FROM auth_personal_trials WHERE account_id=%s",
        (account_id,),
    ).fetchall()
    # A missing trial chain is inconsistent, not a lazily provisioned ordinary root.
    from apps.api.accounts.personal_access import (
        binding,
        public_binding,
        budget_applies,
    )

    active = binding(c, account_id)
    if active:
        result["access_period"] = public_binding(active)
        result["legacy_scopes"] = _legacy_scopes(c, account_id)[0]
    if trial and not active and not any(s["kind"] == "grant" for s in scopes):
        state = "inconsistent"
    result.update(scopes=scopes, scope_state=state, trials=trial)
    allocation_reasons = ar + scope_reasons(scopes, now)
    if active:
        allocation_reasons.append(
            reason("personal_profile_managed", "resources", account_id)
        )
        if active["approval"]["status"] != "active":
            allocation_reasons.append(
                reason("funding_not_approved", "sponsor", active["funding_scope_id"])
            )
    if state == "inconsistent":
        allocation_reasons.append(
            reason("scope_chain_inconsistent", "resources", account_id)
        )
    target = c.execute(
        "SELECT 1 FROM auth_memberships m JOIN auth_identities i USING(subject_id) "
        "WHERE m.account_id=%s AND m.status='active' AND i.kind='person' AND i.status='active' LIMIT 1",
        (account_id,),
    ).fetchone()
    if not target:
        allocation_reasons.append(
            reason("resource_account_not_found", "resources", account_id)
        )
    forum = bool(
        c.execute(
            "SELECT 1 FROM auth_demo_grants WHERE account_id=%s", (account_id,)
        ).fetchone()
    )
    if forum:
        allocation_reasons.append(
            reason("resource_forum_managed", "resources", account_id)
        )
    result["allocation"] = dict(
        can_allocate=not allocation_reasons, reasons=allocation_reasons
    )
    result["forum_managed"] = forum
    if email is not None:
        ir = identities[0]
        lookup_reasons = []
        if not ir["email_verified"]:
            lookup_reasons.append(
                reason("email_unverified", "email_binding", ir["subject_id"])
            )
        if ir["kind"] != "person" or ir["status"] != "active":
            lookup_reasons.append(
                reason("resource_account_not_found", "identity", ir["subject_id"])
            )
        if not members or members[0]["status"] != "active":
            lookup_reasons.append(
                reason("resource_account_not_found", "membership", ir["subject_id"])
            )
        if forum:
            lookup_reasons.append(
                reason("resource_forum_managed", "account", account_id)
            )
        result["email_lookup"] = dict(
            eligible=not lookup_reasons, reasons=lookup_reasons
        )
    from apps.api.accounts.entitlements import resource_limits
    from apps.api.plans import PLAN_DEFINITIONS, INTERNAL_CAPABILITIES, PlanName

    limits = resource_limits(c, account_id)
    result["limits"] = limits.model_dump()
    base = (
        INTERNAL_CAPABILITIES
        if account["plan"] == "internal"
        else PLAN_DEFINITIONS[PlanName(account["plan"])]
    )
    result["numeric_policy"] = {
        k: getattr(limits, k) if getattr(limits, k) is not None else getattr(base, k)
        for k in type(limits).model_fields
    }
    budgets, observations = [], []
    for scope in scopes:
        for b in c.execute(
            "SELECT metric,period,limit_units,spent,reserved,version "
            "FROM auth_resource_budgets WHERE scope_id=%s AND (period='lifetime' OR period=%s) "
            "ORDER BY metric,period",
            (scope["scope_id"], now.strftime("%Y-%m")),
        ).fetchall():
            if not budget_applies(scope, b["metric"]):
                continue
            available = (
                None
                if b["limit_units"] is None
                else max(0, b["limit_units"] - b["spent"] - b["reserved"])
            )
            budgets.append(
                dict(
                    scope_id=scope["scope_id"],
                    scope_kind=scope["kind"],
                    metric=b["metric"],
                    period=b["period"],
                    version=b["version"],
                    limit_units=(
                        str(b["limit_units"]) if b["limit_units"] is not None else None
                    ),
                    spent=str(b["spent"]),
                    reserved=str(b["reserved"]),
                    available=str(available) if available is not None else None,
                )
            )
            if available == 0:
                observations.append(
                    reason(
                        "budget_exhausted",
                        scope["kind"],
                        scope["scope_id"],
                        metric=b["metric"],
                        period=b["period"],
                    )
                )
    wallet = _wallet(c, account_id, now)
    wallet["required_for_commercial_cu"] = account["plan"] not in ("internal", "demo")
    if wallet["required_for_commercial_cu"]:
        if wallet["status"] != "active":
            observations.append(
                reason(
                    (
                        "wallet_locked"
                        if wallet["status"] == "locked"
                        else "wallet_not_configured"
                    ),
                    "wallet",
                    account_id,
                )
            )
        if wallet["available_micro_cu"] == "0":
            observations.append(
                reason("cu_insufficient_for_positive_quote", "wallet", account_id)
            )
    result.update(
        wallet=wallet,
        budgets=budgets,
        api_period=now.strftime("%Y-%m"),
        resource_observations=observations,
        reservations=c.execute(
            "SELECT state,count(*) AS count FROM auth_reservations "
            "WHERE account_id=%s AND state IN ('pending','running') GROUP BY state ORDER BY state",
            (account_id,),
        ).fetchall(),
        workers=c.execute(
            "SELECT state,count(*) AS count FROM auth_worker_jobs "
            "WHERE account_id=%s AND state IN ('queued','running','uncertain') GROUP BY state ORDER BY state",
            (account_id,),
        ).fetchall(),
    )
    return result


def read_report(dsn, *, email=None, account_id=None, schema="public"):
    """Trusted in-process reader. schema is for isolated native test databases.

    An independent connection avoids reusing a caller's writable transaction.
    Never uses SELECT FOR UPDATE, lazy root creation, sweeper or admission.
    """
    import psycopg
    from psycopg import sql
    from psycopg.rows import dict_row
    from apps.api.billing.unlimited_migrations import check_schema

    email = normalized_email(email) if email is not None else None
    account_id = UUID(str(account_id)) if account_id is not None else None
    if email is None and account_id is None:
        raise ValueError("selector_required")
    with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as c:
        c.read_only = True
        c.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
        with c.transaction():
            c.execute("SET LOCAL statement_timeout='5s'")
            c.execute("SET LOCAL lock_timeout='3s'")
            c.execute("SET LOCAL TIME ZONE 'UTC'")
            c.execute(
                sql.SQL("SET LOCAL search_path TO {}, pg_catalog").format(
                    sql.Identifier(schema)
                )
            )
            from apps.api.authentication.errors import AuthSchemaNotReady

            if not c.execute(
                "SELECT 1 FROM pg_namespace WHERE nspname=%s", (schema,)
            ).fetchone():
                raise AuthSchemaNotReady()
            try:
                check_schema(c)
                return json_value(_snapshot(c, email=email, account_id=account_id))
            except psycopg.ProgrammingError:
                raise AuthSchemaNotReady() from None


def normalized_email(value):
    if (
        not isinstance(value, str)
        or not 3 <= len(value) <= 320
        or re.search(r"[\s\x00-\x1f\x7f]", value)
    ):
        raise ValueError("invalid_email")
    value = value.lower()
    if not re.fullmatch(r"[^@]+@[^@]+", value):
        raise ValueError("invalid_email")
    return value


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        # argparse's default repeats untrusted argument values.
        raise ValueError("invalid_arguments")


def main(argv=None):
    parser = SafeParser(
        description="Read-only Account diagnostic. No writes, no DSN arguments.",
        allow_abbrev=False,
    )
    parser.add_argument("--email", type=normalized_email)
    parser.add_argument("--account-id", type=UUID)
    try:
        args = parser.parse_args(argv)
        if args.email is None and args.account_id is None:
            raise ValueError("selector_required")
    except (ValueError, argparse.ArgumentError):
        print(json.dumps(dict(code="invalid_arguments")))
        return 2
    dsn = os.environ.get("CISSTAT_AUTH_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not dsn:
        print(json.dumps(dict(code="auth_store_unavailable")))
        return 1
    try:
        report = read_report(dsn, email=args.email, account_id=args.account_id)
    except Exception as exc:  # noqa: BLE001 -- never print driver or validation inputs
        from apps.api.authentication.errors import AuthSchemaNotReady

        code = (
            "auth_schema_not_ready"
            if isinstance(exc, AuthSchemaNotReady)
            else "diagnostic_unavailable"
        )
        print(json.dumps(dict(code=code)))
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "complete" else 3


if __name__ == "__main__":
    sys.exit(main())
