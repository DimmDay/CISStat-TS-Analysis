#!/usr/bin/env python3
"""Seed/verify disposable records across an actual database restart.

CISSTAT_AUTH_TEST_DSN only (seed/verify). The JSON contains IDs/versions,
no DSN or secrets. This helper never touches public auth tables; its
schema name is server-generated.

Actions:
  seed      -- seed probe records into the DSN from CISSTAT_AUTH_TEST_DSN
               (manual diagnostics; CI uses roundtrip).
  verify    -- verify durability of the seeded records after an operator-
               initiated restart (manual diagnostics).
  roundtrip -- self-contained durability oracle (CI step, CI-REDFIX
               09.12.2026): starts a disposable real PostgreSQL server
               (pgserver, same precedent as scripts/authcert), seeds the
               probe records, performs an ACTUAL database-server process
               restart (postmaster fast shutdown -> start -> recovery),
               then verifies readiness and durability. The service
               container is never restarted: on GitHub-hosted runners
               `docker restart` of a service container leaves the
               published endpoint permanently unreachable (run #135 on
               7deeaaf8, both postgres 16/18 matrices: readiness did not
               recover within the 120s deadline in a single attempt).
"""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from apps.api.authentication.storage import PostgresAccessStore

READY_DEADLINE_SECONDS = 120.0
READY_POLL_SECONDS = 0.25


def _require_dsn() -> str:
    dsn = os.environ.get("CISSTAT_AUTH_TEST_DSN")
    if not dsn:
        raise SystemExit("CISSTAT_AUTH_TEST_DSN required")
    return dsn


def _seed_records(dsn: str) -> dict:
    """Create the disposable schema and the durability probe records."""
    import psycopg
    from psycopg import sql

    schema = "auth02_restart_" + uuid4().hex
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
    store = PostgresAccessStore(dsn, schema=schema)
    store.migrate()
    with store.transaction() as tx:
        identity = tx.identities.create()
        tx.identities.link_external(
            identity.subject_id, "restart-probe", "external-sub"
        )
        account = tx.accounts.create(identity.subject_id)
        identity = tx.identities.set_status(
            identity.subject_id,
            "suspended",
            expected_version=identity.subject_version,
        )
    return {
        "schema": schema,
        "subject": str(identity.subject_id),
        "subject_version": identity.subject_version,
        "account": str(account.account_id),
        "tenant": str(account.tenant_id),
        "entitlement_version": account.entitlement_version,
    }


def _drop_schema(dsn: str, schema: str) -> None:
    import psycopg
    from psycopg import sql

    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(
            sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema))
        )


def _wait_ready(store: PostgresAccessStore) -> None:
    """Wait for post-restart readiness on a deadline.

    `docker restart` (and any server process restart) returns before
    PostgreSQL accepts connections; each readiness attempt is cheap
    (connect_timeout=3 in PostgresAccessStore._connection) and the loop
    exits on the first success, so the budget only bounds a genuinely
    broken service. The last readiness payload is included in the
    failure message: a silent wall with no diagnostic is itself a
    defect (CI-GATES-FOLLOWUP lesson)."""
    last: dict = {}
    deadline = time.monotonic() + READY_DEADLINE_SECONDS
    while True:
        probe = store.readiness()
        if probe.get("ok"):
            return
        last = probe
        if time.monotonic() >= deadline:
            raise SystemExit(
                "test database not ready after restart: last readiness "
                + json.dumps(last, ensure_ascii=False)
            )
        time.sleep(READY_POLL_SECONDS)


def _verify_records(dsn: str, state: dict) -> None:
    if not re.fullmatch(r"auth02_restart_[a-f0-9]{32}", state["schema"]):
        raise SystemExit("unexpected test schema")
    store = PostgresAccessStore(dsn, schema=state["schema"])
    _wait_ready(store)
    with store.transaction(readonly=True) as tx:
        identity = tx.identities.by_external("restart-probe", "external-sub")
        account = tx.accounts.get(state["account"])
        assert (
            str(identity.subject_id) == state["subject"]
            and identity.subject_version == state["subject_version"]
        )
        assert identity.status == "suspended"
        assert (
            str(account.tenant_id) == state["tenant"]
            and account.entitlement_version == state["entitlement_version"]
        )
        assert (
            tx.accounts.memberships(account.account_id)[0].subject_id
            == identity.subject_id
        )
    _drop_schema(dsn, state["schema"])


def _roundtrip() -> None:
    import pgserver

    pgdir = Path(tempfile.mkdtemp(prefix="auth02-restart-pg-"))
    server = pgserver.get_server(pgdir, cleanup_mode="stop")
    dsn = server.get_uri()
    import psycopg

    with psycopg.connect(dsn, autocommit=True) as conn:
        version = conn.execute("SELECT version()").fetchone()[0]
    print(f"restart probe server: {version}", flush=True)
    print(f"restart probe pgdata: {pgdir}", flush=True)

    state = _seed_records(dsn)
    state["mode"] = "roundtrip"
    state["server_version"] = version

    # Actual database-server process restart: postmaster receives a
    # fast shutdown, exits, then a fresh server process starts from the
    # same pgdata and runs recovery. This is the durability claim of
    # AUTH-02; a service-container restart was never required by it.
    server.cleanup()
    server = pgserver.get_server(pgdir, cleanup_mode="stop")
    restarted_version = server.get_uri()
    if restarted_version != dsn:
        raise SystemExit("restart probe: DSN changed across the restart")

    _verify_records(dsn, state)
    server.cleanup()
    shutil.rmtree(pgdir, ignore_errors=True)
    print(
        "restart probe verified: identity/external/account/membership/versions durable"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["seed", "verify", "roundtrip"]
    )
    parser.add_argument("--state", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "roundtrip":
        _roundtrip()
        return
    dsn = _require_dsn()
    if args.action == "seed":
        state = _seed_records(dsn)
        args.state.write_text(
            json.dumps(state),
            encoding="utf-8",
            newline="\n",
        )
        print("restart probe seeded")
        return
    state = json.loads(args.state.read_text(encoding="utf-8"))
    _verify_records(dsn, state)
    print(
        "restart probe verified: identity/external/account/membership/versions durable"
    )


if __name__ == "__main__":
    main()
