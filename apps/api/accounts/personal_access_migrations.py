"""Explicit additive 0040. No request-time DDL, automatic approval or activation."""

import hashlib
from pathlib import Path
from apps.api.billing.unlimited_migrations import (
    apply_migration as previous_apply,
    check_schema as previous_check,
)
from apps.api.authentication.errors import AuthSchemaNotReady

VERSION = "0040_admin_personal_access"
SQL_TEXT = (
    (Path(__file__).resolve().parents[1] / "migrations" / f"{VERSION}.sql")
    .read_text(encoding="utf-8-sig")
    .replace("\r\n", "\n")
)
CHECKSUM = hashlib.sha256(SQL_TEXT.encode()).hexdigest()
TABLES = (
    "auth_personal_access_commands",
    "auth_personal_profile_revisions",
    "auth_personal_profile_heads",
    "auth_account_access_periods",
    "auth_account_access_heads",
    "auth_account_access_events",
    "auth_admin_access_funding_sources",
    "auth_personal_access_runtime",
)


def apply_migration(c):
    with c.transaction():
        previous_apply(c)
        row = c.execute(
            "SELECT checksum FROM auth_schema_versions WHERE version=%s", (VERSION,)
        ).fetchone()
        if row:
            if row["checksum"] != CHECKSUM:
                raise AuthSchemaNotReady()
            check_schema(c)
            return False
        c.execute(SQL_TEXT, prepare=False)
        c.execute(
            "INSERT INTO auth_schema_versions(version,checksum) VALUES(%s,%s)",
            (VERSION, CHECKSUM),
        )
        check_schema(c)
        return True


def check_schema(c):
    previous_check(c)
    row = c.execute(
        "SELECT checksum FROM auth_schema_versions WHERE version=%s", (VERSION,)
    ).fetchone()
    if not row or row["checksum"] != CHECKSUM:
        raise AuthSchemaNotReady()
    for t in TABLES:
        c.execute("SELECT * FROM " + t + " LIMIT 0")
    for table, name in [
        ("auth_budget_scopes", "auth40_scope_kind"),
        ("auth_budget_scopes", "auth40_scope_account"),
        ("auth_budget_scopes", "auth40_period_scope"),
    ]:
        if not c.execute(
            "SELECT 1 FROM pg_constraint WHERE conrelid=%s::regclass AND conname=%s AND convalidated",
            (table, name),
        ).fetchone():
            raise AuthSchemaNotReady()
    for table, name in [
        ("auth_account_access_heads", "auth40_access_head"),
        ("auth_personal_profile_heads", "auth40_profile_head"),
        ("auth_account_access_heads", "auth40_binding"),
        ("auth_account_access_periods", "auth40_binding"),
        ("auth_reservations", "auth40_reservation"),
        ("auth_resource_budgets", "auth40_period_budget"),
    ]:
        if not c.execute(
            "SELECT 1 FROM pg_trigger WHERE tgrelid=%s::regclass AND tgname=%s AND tgenabled IN ('O','A')",
            (table, name),
        ).fetchone():
            raise AuthSchemaNotReady()

    expected = {
        "auth_personal_access_commands": ["auth40_immutable", "auth40_command_effect"],
        "auth_personal_profile_revisions": [
            "auth40_immutable",
            "auth40_profile_command",
        ],
        "auth_account_access_periods": [
            "auth40_immutable",
            "auth40_binding",
            "auth40_period_event",
        ],
        "auth_account_access_events": ["auth40_immutable", "auth40_event"],
        "auth_personal_access_runtime": ["auth40_immutable"],
        "auth_admin_access_funding_sources": ["auth40_funding"],
        "auth_resource_budgets": ["auth40_period_budget"],
        "auth_accounts": ["auth40_binding"],
        "auth_account_resource_limits": ["auth40_binding"],
        "auth_reservation_allocations": ["auth40_allocations"],
        "auth_reservations": ["auth40_reservation", "auth40_reserved_allocations"],
    }
    for table, names in expected.items():
        rows = c.execute(
            "SELECT tgname FROM pg_trigger WHERE tgrelid=%s::regclass AND NOT tgisinternal AND tgenabled IN ('O','A')",
            (table,),
        ).fetchall()
        if set(names) - {r["tgname"] for r in rows}:
            raise AuthSchemaNotReady()
    for table in TABLES:
        if c.execute(
            "SELECT 1 FROM pg_constraint WHERE conrelid=%s::regclass AND NOT convalidated LIMIT 1",
            (table,),
        ).fetchone():
            raise AuthSchemaNotReady()


def main():
    import argparse, json
    from apps.api.authentication.storage import PostgresAccessStore

    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--apply", action="store_true")
    g.add_argument("--check", action="store_true")
    a = p.parse_args()
    try:
        with PostgresAccessStore.from_env().transaction() as tx:
            changed = apply_migration(tx.connection) if a.apply else False
            check_schema(tx.connection)
        print(json.dumps(dict(schema=VERSION, ready=True, changed=changed)))
        return 0
    except Exception:
        print(
            json.dumps(
                dict(
                    schema=VERSION,
                    ready=False,
                    reason="schema_or_authority_unavailable",
                )
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
