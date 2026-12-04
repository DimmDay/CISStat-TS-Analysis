"""Explicit0039 INTERNAL concurrency quota; never request-time DDL."""

import hashlib
from pathlib import Path
from apps.api.billing.resource_migrations import (
    apply_migration as previous_apply,
    check_schema as previous_check,
)
from apps.api.authentication.errors import AuthSchemaNotReady

VERSION = "0039_resource_unlimited"
SQL_TEXT = (
    (Path(__file__).resolve().parents[1] / "migrations" / f"{VERSION}.sql")
    .read_text(encoding="utf-8-sig")
    .replace("\r\n", "\n")
)
CHECKSUM = hashlib.sha256(SQL_TEXT.encode()).hexdigest()


def apply_migration(c):
    with c.transaction():
        previous_apply(c)
        row = c.execute(
            "SELECT checksum FROM auth_schema_versions WHERE version=%s", (VERSION,)
        ).fetchone()
        if row:
            if row["checksum"] != CHECKSUM:
                raise AuthSchemaNotReady()
            return False
        c.execute(SQL_TEXT, prepare=False)
        c.execute(
            "INSERT INTO auth_schema_versions(version,checksum) VALUES (%s,%s)",
            (VERSION, CHECKSUM),
        )
        return True


def check_schema(c):
    previous_check(c)
    row = c.execute(
        "SELECT checksum FROM auth_schema_versions WHERE version=%s", (VERSION,)
    ).fetchone()
    if not row or row["checksum"] != CHECKSUM:
        raise AuthSchemaNotReady()
    if not c.execute(
        "SELECT 1 FROM pg_trigger WHERE tgrelid='auth_resource_budgets'::regclass AND tgname='auth39_concurrency_guard' AND tgenabled IN ('O','A')"
    ).fetchone():
        raise AuthSchemaNotReady()
    if not c.execute(
        "SELECT 1 FROM pg_constraint WHERE conrelid='auth_resource_budgets'::regclass AND conname='auth39_cu_finite' AND convalidated"
    ).fetchone():
        raise AuthSchemaNotReady()
    if not c.execute(
        "SELECT 1 FROM pg_trigger WHERE tgrelid='auth_accounts'::regclass AND tgname='auth39_plan_guard' AND tgenabled IN ('O','A')"
    ).fetchone():
        raise AuthSchemaNotReady()


def main():
    import argparse, json
    from apps.api.authentication.storage import PostgresAccessStore

    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--apply", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        with PostgresAccessStore.from_env().transaction() as tx:
            changed = apply_migration(tx.connection) if args.apply else False
            check_schema(tx.connection)
        print(json.dumps(dict(schema=VERSION, ready=True, changed=changed)))
        return 0
    except Exception:
        print(json.dumps(dict(schema=VERSION, ready=False,
                              reason="schema_or_authority_unavailable")))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
