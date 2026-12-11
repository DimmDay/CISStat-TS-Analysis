"""Trusted OS/Docker provisioning only. Never mount in HTTP or impersonate ADMIN."""

import json
import re
from datetime import datetime
from uuid import UUID, uuid4
from apps.api.authentication.storage import PostgresAccessStore
from apps.api.billing.policy import BudgetPolicy
from apps.api.billing.coordinator import audit
from apps.api.workers.connection import bind_connection
from .personal_access_contract import api_months
from .personal_access_migrations import check_schema


def enable_runtime(images, *, reason, store=None):
    if (
        not reason.strip()
        or len(reason) > 256
        or not isinstance(images, list)
        or not images
        or any(
            not isinstance(i, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", i)
            for i in images
        )
    ):
        raise ValueError("Verified image IDs/reason required")
    store = store or PostgresAccessStore.from_env()
    with store.transaction() as tx:
        c = tx.connection
        check_schema(c)
        c.execute("SELECT pg_advisory_xact_lock(2140001)")
        old = c.execute(
            "SELECT * FROM auth_personal_access_runtime WHERE slot"
        ).fetchone()
        if old is None:
            c.execute(
                "INSERT INTO auth_personal_access_runtime(slot,contract,compatible_images,actor,reason) VALUES(true,'arp.personal_access/1',%s::jsonb,'operator:local',%s)",
                (json.dumps(images), reason),
            )
            audit(
                c,
                "auth_account_changed",
                "personal_access_runtime",
                details=dict(
                    command="runtime_enabled",
                    contract="arp.personal_access/1",
                    compatible_images=images,
                    reason=reason,
                ),
            )
        return dict(contract="arp.personal_access/1", enabled=True, changed=old is None)


def create_source(
    *, starts_at, ends_at, analyses, api, cu_micro, concurrency, reason, store=None
):
    if (
        starts_at.tzinfo is None
        or ends_at.tzinfo is None
        or starts_at >= ends_at
        or (ends_at - starts_at).days > 730
    ):
        raise ValueError("Explicit bounded source window required")
    if (
        any(type(x) is not int or x < 0 for x in (analyses, api, cu_micro))
        or type(concurrency) is not int
        or not 1 <= concurrency <= 32
    ):
        raise ValueError("Explicit finite capacities required")
    store = store or PostgresAccessStore.from_env()
    policy = BudgetPolicy(store)
    with store.transaction() as tx:
        c = tx.connection
        check_schema(c)
        with bind_connection(c, store):
            source = policy.create_scope(
                "sponsor", starts_at=starts_at, ends_at=ends_at, reason=reason
            )
            for m, p, n in [
                ("analysis", "lifetime", analyses),
                ("cu", "lifetime", cu_micro),
                ("concurrency", "lifetime", concurrency),
            ] + [("api", m, api) for m in api_months(starts_at, ends_at)]:
                policy.set_budget(
                    source["scope_id"], m, period=p, limit_units=n, reason=reason
                )
        return dict(
            scope_id=str(source["scope_id"]), version=source["version"], approved=False
        )


def source_status(
    scope_id, *, expected_version, expected_approval_version, status, reason, store=None
):
    BudgetPolicy._reason(reason)
    if (
        status not in ("active", "paused", "closed")
        or type(expected_version) is not int
        or expected_version < 1
        or type(expected_approval_version) is not int
        or expected_approval_version < 0
    ):
        raise ValueError("Explicit CAS/status required")
    store = store or PostgresAccessStore.from_env()
    sid = UUID(str(scope_id))
    with store.transaction() as tx:
        c = tx.connection
        check_schema(c)
        s = c.execute(
            "SELECT * FROM auth_budget_scopes WHERE scope_id=%s FOR UPDATE", (sid,)
        ).fetchone()
        if (
            not s
            or s["kind"] != "sponsor"
            or s["parent_id"] is not None
            or s["version"] != expected_version
        ):
            raise ValueError("Root sponsor CAS required")
        old = c.execute(
            "SELECT * FROM auth_admin_access_funding_sources WHERE scope_id=%s FOR UPDATE",
            (sid,),
        ).fetchone()
        if (old["version"] if old else 0) != expected_approval_version:
            raise ValueError("Approval CAS required")
        if old and old["status"] == "closed":
            raise ValueError("Closed approval is terminal")
        if old:
            c.execute(
                "UPDATE auth_admin_access_funding_sources SET status=%s,version=version+1,actor=%s,reason=%s WHERE scope_id=%s",
                (status, "operator:local", reason, sid),
            )
        else:
            if status != "active":
                raise ValueError("Approve a new explicit source first")
            c.execute(
                "INSERT INTO auth_admin_access_funding_sources(scope_id,actor,reason) VALUES(%s,%s,%s)",
                (sid, "operator:local", reason),
            )
        audit(
            c,
            "auth_budget_changed",
            sid,
            details=dict(
                command="personal_source_approval", status=status, reason=reason
            ),
        )
        return dict(
            scope_id=str(sid),
            approval_version=expected_approval_version + 1,
            status=status,
        )


def inspect_source(scope_id, store=None):
    store = store or PostgresAccessStore.from_env()
    with store.read_snapshot() as tx:
        c = tx.connection
        check_schema(c)
        sid = UUID(str(scope_id))
        s = c.execute(
            "SELECT scope_id,kind,parent_id,status,starts_at,ends_at,version FROM auth_budget_scopes WHERE scope_id=%s",
            (sid,),
        ).fetchone()
        if not s:
            raise ValueError("Source not found")
        a = c.execute(
            "SELECT status,version FROM auth_admin_access_funding_sources WHERE scope_id=%s",
            (sid,),
        ).fetchone()
        rows = c.execute(
            "SELECT metric,period,version,limit_units,spent,reserved FROM auth_resource_budgets WHERE scope_id=%s ORDER BY metric,period",
            (sid,),
        ).fetchall()
        return dict(
            source=s,
            approval=a,
            budgets=[
                dict(
                    r,
                    available=(
                        None
                        if r["limit_units"] is None
                        else str(max(0, r["limit_units"] - r["spent"] - r["reserved"]))
                    ),
                )
                for r in rows
            ],
        )


def main():
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    q = sub.add_parser("create-source")
    q.add_argument("--starts-at", required=True)
    q.add_argument("--ends-at", required=True)
    for key in ("analyses", "api", "cu-micro", "concurrency"):
        q.add_argument("--" + key, type=int, required=True)
    q.add_argument("--reason", required=True)
    q = sub.add_parser("source-status")
    q.add_argument("--scope-id", required=True)
    q.add_argument("--expected-version", type=int, required=True)
    q.add_argument("--expected-approval-version", type=int, required=True)
    q.add_argument("--status", choices=["active", "paused", "closed"], required=True)
    q.add_argument("--reason", required=True)
    q = sub.add_parser("inspect-source")
    q.add_argument("--scope-id", required=True)
    a = vars(p.parse_args())
    act = a.pop("action")
    try:
        if act == "create-source":
            a["starts_at"] = datetime.fromisoformat(a["starts_at"])
            a["ends_at"] = datetime.fromisoformat(a["ends_at"])
            r = create_source(**a)
        elif act == "source-status":
            r = source_status(**a)
        else:
            r = inspect_source(**a)
        print(json.dumps(r, default=str))
        return 0
    except Exception as e:
        print(json.dumps(dict(passed=False, reason_type=type(e).__name__)))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
