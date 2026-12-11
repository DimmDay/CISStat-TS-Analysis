"""Atomic named profile/period writer; authority is checked by ARP-03 adapter."""

import json
from uuid import uuid4
from .personal_access_contract import (
    ContractError,
    PreparedProfile,
    PersonalPolicy,
    AccountSnapshot,
    FundingSnapshot,
    FundingBudget,
    build_transition_plan,
    api_months,
    command_digest,
)
from .personal_access import installed, binding
from . import lifecycle
from .models import Account
from apps.api.authentication.context import auth_error
from apps.api.billing.resource_admin import digest
from apps.api.billing.coordinator import ReservationCoordinator, audit


def require_schema(c):
    if not installed(c):
        auth_error(409, "access_resources_not_ready")


def target(c, a, identity, member, cmd):
    if (
        a.account_id != cmd.account_id
        or identity["subject_id"] != cmd.subject_id
        or a.entitlement_version != cmd.expected_account_version
        or identity["subject_version"] != cmd.expected_subject_version
        or a.account_type != cmd.expected_account_type
    ):
        auth_error(409, "access_precondition_conflict")
    if a.status == "closed":
        auth_error(403, "account_closed")
    if a.plan not in ("starter", "professional", "enterprise"):
        auth_error(403, "personal_plan_required")
    if identity["status"] != "active" or identity["kind"] != "person":
        auth_error(403, "access_identity_inactive")
    if member["status"] != "active":
        auth_error(403, "membership_revoked")


def prepared(c, aid):
    return c.execute(
        "SELECT h.version,r.policy FROM auth_personal_profile_heads h JOIN auth_personal_profile_revisions r USING(account_id,version) WHERE h.account_id=%s",
        (aid,),
    ).fetchone()


def save_command(c, actor, cmd, cid, payload, response, now):
    c.execute(
        "INSERT INTO auth_personal_access_commands(command_id,account_id,actor_id,operation,key_digest,payload_digest,response,created_at) VALUES(%s,%s,%s,%s,%s,%s,%s::jsonb,%s)",
        (
            cid,
            cmd.account_id,
            actor["subject_id"],
            cmd.operation,
            digest(cmd.idempotency_key),
            payload,
            json.dumps(response),
            now,
        ),
    )


def period_audit(c, actor, a, cid, cmd, details):
    from apps.api.security_audit import build_audit_record

    record = build_audit_record(
        "auth_account_changed",
        "allowed",
        actor_subject=str(actor["subject_id"]),
        actor_via="auth_session",
        tenant_id=str(a.tenant_id),
        resource_kind="personal_access",
        resource_id=str(a.account_id),
        resource_version=str(a.entitlement_version),
        policy_basis="ARP-04 named ADMIN fresh MFA",
        details=dict(
            command_id=str(cid), operation=cmd.operation, reason=cmd.reason, **details
        ),
    )
    c.execute(
        "INSERT INTO auth_audit_outbox(audit_id,payload) VALUES(%s,%s::jsonb)",
        (record["audit_id"], json.dumps(record)),
    )


def snapshot(c, a, identity, member, cmd, profile, now):
    from .admin_diagnostics import AdminDiagnosticsService

    # Account lock prevents new admission; terminal writers only reduce these.
    if (
        c.execute(
            "SELECT 1 FROM auth_reservations WHERE account_id=%s AND state IN ('pending','running') LIMIT 1",
            (a.account_id,),
        ).fetchone()
        or c.execute(
            "SELECT 1 FROM auth_worker_jobs WHERE account_id=%s AND state IN ('queued','running','uncertain') LIMIT 1",
            (a.account_id,),
        ).fetchone()
    ):
        auth_error(409, "access_transition_busy")
    current = binding(c, a.account_id)
    legacy, state = AdminDiagnosticsService._legacy_chain_read(c, a.account_id)
    scopes = current["scopes"] if current else legacy
    all_scopes = {s["scope_id"]: s for s in scopes}
    source = c.execute(
        "SELECT * FROM auth_budget_scopes WHERE scope_id=%s", (cmd.funding.scope_id,)
    ).fetchone()
    if not source:
        auth_error(409, "funding_not_approved")
    all_scopes[source["scope_id"]] = source
    rank = {"sponsor": 0, "campaign": 1, "account": 2, "grant": 3, "access_period": 3}
    for s in sorted(
        all_scopes.values(), key=lambda s: (rank[s["kind"]], str(s["scope_id"]))
    ):
        c.execute(
            "SELECT 1 FROM auth_budget_scopes WHERE scope_id=%s FOR UPDATE",
            (s["scope_id"],),
        )
    # Re-read after waits. All operational funding approval writers also lock source first.
    source = c.execute(
        "SELECT * FROM auth_budget_scopes WHERE scope_id=%s", (source["scope_id"],)
    ).fetchone()
    approval = c.execute(
        "SELECT * FROM auth_admin_access_funding_sources WHERE scope_id=%s FOR UPDATE",
        (source["scope_id"],),
    ).fetchone()
    if not current:
        scopes, state = AdminDiagnosticsService._legacy_chain_read(c, a.account_id)
    else:
        current = binding(c, a.account_id)
        scopes = current["scopes"]
    now = ReservationCoordinator._now(c)
    root = next((s for s in scopes if s["kind"] == "account"), None)
    compatible = (
        root is None
        and state == "not_provisioned"
        or root is not None
        and root["scope_id"] == a.account_id
        and root["account_id"] == a.account_id
        and root["ends_at"] is None
        and state != "inconsistent"
    )
    if not current and any(s["kind"] == "grant" for s in scopes) and not root:
        compatible = False
    counters = c.execute(
        "SELECT metric,period,spent,reserved FROM auth_resource_budgets WHERE scope_id=%s AND (period='lifetime' OR period=%s) ORDER BY metric,period FOR UPDATE",
        (a.account_id, now.strftime("%Y-%m")),
    ).fetchall()
    counter = {(b["metric"], b["period"]): b for b in counters}
    analysis = counter.get(("analysis", "lifetime"), {})
    api = counter.get(("api", now.strftime("%Y-%m")), {})
    claims = c.execute(
        "SELECT count(*) AS n FROM auth_analysis_claims WHERE account_id=%s",
        (a.account_id,),
    ).fetchone()["n"]
    legacy_spent = c.execute(
        "SELECT COALESCE(max(b.spent),0) AS n FROM auth_resource_budgets b JOIN auth_budget_scopes s USING(scope_id) WHERE s.account_id=%s AND s.kind='grant' AND b.metric='analysis' AND b.period='lifetime'",
        (a.account_id,),
    ).fetchone()["n"]
    if max(claims, legacy_spent) > analysis.get("spent", 0):
        compatible = False
    wallet = c.execute(
        "SELECT * FROM auth_wallets WHERE account_id=%s FOR UPDATE", (a.account_id,)
    ).fetchone()
    totals = c.execute(
        "SELECT COALESCE(sum(CASE WHEN expires_at IS NULL OR expires_at>%s THEN available ELSE 0 END),0) AS available,COALESCE(sum(reserved),0) AS reserved FROM auth_wallet_lots WHERE account_id=%s",
        (now, a.account_id),
    ).fetchone()
    reserved = c.execute(
        "SELECT COALESCE(sum(b.reserved),0) AS n FROM auth_resource_budgets b JOIN auth_budget_scopes s USING(scope_id) WHERE s.account_id=%s",
        (a.account_id,),
    ).fetchone()["n"]
    reservations = c.execute(
        "SELECT count(*) AS n FROM auth_reservations WHERE account_id=%s AND state IN ('pending','running')",
        (a.account_id,),
    ).fetchone()["n"]
    workers = c.execute(
        "SELECT count(*) AS n FROM auth_worker_jobs WHERE account_id=%s AND state IN ('queued','running','uncertain')",
        (a.account_id,),
    ).fetchone()["n"]
    restriction = "none"
    if state == "inconsistent":
        restriction = "inconsistent"
    for s in scopes:
        if s["status"] != "active":
            restriction = s["status"]
        elif now < s["starts_at"] and restriction == "none":
            restriction = "not_started"
    a_snap = AccountSnapshot(
        account_id=a.account_id,
        subject_id=identity["subject_id"],
        subject_version=identity["subject_version"],
        account_type=a.account_type,
        account_status=a.status,
        subject_status=identity["status"],
        subject_kind=identity["kind"],
        membership_status=member["status"],
        plan=a.plan,
        plan_expires_at=a.plan_expires_at,
        entitlement_version=a.entitlement_version,
        profile_version=profile["version"],
        access_version=current["access_version"] if current else 0,
        current_period_id=current["period_id"] if current else None,
        current_period_status=(
            (
                "active"
                if current["scopes"][-1]["status"] == "active"
                else current["scopes"][-1]["status"]
            )
            if current
            else "none"
        ),
        legacy_resource_restriction=restriction,
        counter_scope_state=(
            ("compatible" if compatible else "incompatible")
            if root
            else ("absent" if compatible else "incompatible")
        ),
        forum_managed=False,
        analysis_spent=analysis.get("spent", 0),
        analysis_reserved=analysis.get("reserved", 0),
        api_spent=api.get("spent", 0),
        api_reserved=api.get("reserved", 0),
        api_period=now.strftime("%Y-%m"),
        concurrency_reserved=int(reserved),
        wallet_status=wallet["status"] if wallet else "not_configured",
        wallet_available_micro_cu=int(totals["available"]),
        wallet_reserved_micro_cu=int(totals["reserved"]),
        open_reservations=reservations,
        open_workers=workers,
    )
    if source["kind"] != "sponsor" or source["parent_id"] is not None:
        auth_error(409, "funding_not_approved")
    rows = c.execute(
        "SELECT metric,period,version,limit_units,spent,reserved FROM auth_resource_budgets WHERE scope_id=%s ORDER BY metric,period FOR UPDATE",
        (source["scope_id"],),
    ).fetchall()
    required = {
        ("cu", "lifetime"),
        ("analysis", "lifetime"),
        ("concurrency", "lifetime"),
    } | {("api", m) for m in api_months(now, cmd.ends_at)}
    final_now = ReservationCoordinator._now(c)
    if final_now.strftime("%Y-%m") != now.strftime("%Y-%m"):
        auth_error(409, "access_period_changed")
    spendable = c.execute(
        "SELECT COALESCE(sum(available),0) AS n FROM auth_wallet_lots WHERE account_id=%s AND (expires_at IS NULL OR expires_at>%s)",
        (a.account_id, final_now),
    ).fetchone()["n"]
    a_snap = a_snap.model_copy(update={"wallet_available_micro_cu": int(spendable)})
    now = final_now
    if required - {(r["metric"], r["period"]) for r in rows}:
        auth_error(409, "funding_budget_missing")
    f_snap = FundingSnapshot(
        scope_id=source["scope_id"],
        kind="sponsor",
        parent_id=None,
        version=source["version"],
        approved_for_admin=bool(approval and approval["status"] == "active"),
        status=source["status"],
        starts_at=source["starts_at"],
        ends_at=source["ends_at"],
        budgets=tuple(
            FundingBudget(**r) for r in rows if (r["metric"], r["period"]) in required
        ),
    )
    return a_snap, f_snap, now, wallet


def execute_locked(tx, actor, row, identity, member, cmd, *, preview=False):
    c = tx.connection
    require_schema(c)
    a = Account(**row)
    payload = command_digest(cmd)
    old = c.execute(
        "SELECT payload_digest,response FROM auth_personal_access_commands WHERE account_id=%s AND actor_id=%s AND operation=%s AND key_digest=%s",
        (a.account_id, actor["subject_id"], cmd.operation, digest(cmd.idempotency_key)),
    ).fetchone()
    if old and not preview:
        if old["payload_digest"] != payload:
            auth_error(409, "idempotency_conflict")
        return old["response"]
    target(c, a, identity, member, cmd)
    profile = prepared(c, a.account_id)
    version = profile["version"] if profile else 0
    if version != cmd.expected_profile_version:
        auth_error(409, "access_precondition_conflict")
    now = ReservationCoordinator._now(c)
    cid = uuid4()
    if cmd.operation == "edit_policy":
        new_version = version + 1
        c.execute(
            "INSERT INTO auth_personal_profile_revisions(account_id,version,policy,actor_id,command_id,created_at) VALUES(%s,%s,%s::jsonb,%s,%s,%s)",
            (
                a.account_id,
                new_version,
                cmd.policy.model_dump_json(),
                actor["subject_id"],
                cid,
                now,
            ),
        )
        if version:
            c.execute(
                "UPDATE auth_personal_profile_heads SET version=%s WHERE account_id=%s",
                (new_version, a.account_id),
            )
        else:
            c.execute(
                "INSERT INTO auth_personal_profile_heads(account_id,version) VALUES(%s,%s)",
                (a.account_id, new_version),
            )
        response = dict(
            command_id=str(cid),
            account_id=str(a.account_id),
            operation="edit_policy",
            entitlement_version=a.entitlement_version,
            profile_version=new_version,
            access_version=0,
            period_id=None,
            resource_period_issued=False,
            credited_micro_cu="0",
        )
        period_audit(
            c,
            actor,
            a,
            cid,
            cmd,
            dict(profile_version=new_version, runtime_effect="none"),
        )
    else:
        if not c.execute(
            "SELECT 1 FROM auth_personal_access_runtime WHERE slot AND contract=%s",
            ("arp.personal_access/1",),
        ).fetchone():
            auth_error(409, "access_resources_not_ready")
        a_snap, f_snap, now, wallet = snapshot(
            c, a, identity, member, cmd, profile, now
        )
        try:
            plan = build_transition_plan(
                cmd,
                PreparedProfile(
                    account_id=a.account_id,
                    version=version,
                    policy=PersonalPolicy.model_validate_json(
                        json.dumps(profile["policy"])
                    ),
                ),
                a_snap,
                f_snap,
                now=now,
            )
        except ContractError as e:
            auth_error(409, e.code)
        if preview:
            return plan
        ReservationCoordinator._root(c, a, now)
        scope_id, period_id = uuid4(), uuid4()
        c.execute(
            "INSERT INTO auth_budget_scopes(scope_id,kind,parent_id,account_id,starts_at,ends_at) VALUES(%s,'access_period',%s,%s,%s,%s)",
            (scope_id, cmd.funding.scope_id, a.account_id, now, cmd.ends_at),
        )
        budgets = [
            ("analysis", "lifetime", cmd.envelope.analyses),
            ("cu", "lifetime", cmd.envelope.cu_micro),
            ("concurrency", "lifetime", cmd.envelope.concurrency),
        ] + [("api", m, cmd.envelope.api_calls_per_month) for m in plan.api_periods]
        for metric, period, units in budgets:
            c.execute(
                "INSERT INTO auth_resource_budgets(budget_id,scope_id,metric,period,limit_units) VALUES(%s,%s,%s,%s,%s)",
                (uuid4(), scope_id, metric, period, units),
            )
        lot = None
        if cmd.credit.micro_cu:
            from apps.api.billing.wallet import _insert_lot

            if wallet is None:
                wallet = c.execute(
                    "INSERT INTO auth_wallets(wallet_id,account_id,created_at) VALUES(%s,%s,%s) RETURNING *",
                    (uuid4(), a.account_id, now),
                ).fetchone()
            lot = _insert_lot(
                c,
                wallet,
                source="promotional",
                units=cmd.credit.micro_cu,
                origin_ref="arp-access:" + str(cid),
                expires_at=cmd.ends_at,
            )
            audit(
                c,
                "auth_wallet_changed",
                wallet["wallet_id"],
                actor=str(actor["subject_id"]),
                tenant=a.tenant_id,
                details=dict(
                    command="arp_period_credit",
                    command_id=str(cid),
                    source="promotional",
                    units=cmd.credit.micro_cu,
                    lot_id=str(lot),
                    reason=cmd.reason,
                ),
            )
        c.execute(
            "INSERT INTO auth_account_access_periods(period_id,account_id,profile_version,scope_id,funding_scope_id,starts_at,ends_at,envelope,funding_snapshot,previous_period_id,command_id,credit_lot_id,credit_micro_cu) VALUES(%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s::jsonb,%s,%s,%s,%s)",
            (
                period_id,
                a.account_id,
                version,
                scope_id,
                cmd.funding.scope_id,
                now,
                cmd.ends_at,
                cmd.envelope.model_dump_json(),
                f_snap.model_dump_json(),
                cmd.expected_current_period_id,
                cid,
                lot,
                cmd.credit.micro_cu,
            ),
        )
        av = cmd.expected_access_version + 1
        c.execute(
            "INSERT INTO auth_account_access_events(account_id,version,period_id,previous_period_id,command_id,actor_id,created_at) VALUES(%s,%s,%s,%s,%s,%s,%s)",
            (
                a.account_id,
                av,
                period_id,
                cmd.expected_current_period_id,
                cid,
                actor["subject_id"],
                now,
            ),
        )
        if cmd.expected_access_version:
            c.execute(
                "UPDATE auth_account_access_heads SET version=%s,period_id=%s WHERE account_id=%s",
                (av, period_id, a.account_id),
            )
        else:
            c.execute(
                "INSERT INTO auth_account_access_heads(account_id,version,period_id) VALUES(%s,%s,%s)",
                (a.account_id, av, period_id),
            )
        c.execute(
            "INSERT INTO auth_account_resource_limits(account_id,limits,changed_by,updated_at) VALUES(%s,%s::jsonb,%s,%s) ON CONFLICT(account_id) DO UPDATE SET limits=EXCLUDED.limits,changed_by=EXCLUDED.changed_by,updated_at=EXCLUDED.updated_at",
            (
                a.account_id,
                json.dumps(profile["policy"]["limits"]),
                actor["subject_id"],
                now,
            ),
        )
        # Domain writer: force a version fence even when a renewed mirror has
        # the same plan/deadline. Never revive or extend the old SID.
        after = lifecycle.AccountLifecycle.apply_locked(
            tx,
            a,
            lifecycle.AccountChange(
                plan=profile["policy"]["plan"], plan_expires_at=cmd.ends_at
            ),
            now=now,
            force_version=True,
            audit=lambda before, after: lifecycle.enqueue_audit(
                c,
                "auth_account_changed",
                before,
                after,
                reason=cmd.reason,
                actor_subject=str(actor["subject_id"]),
                actor_via="auth_session",
                policy_basis="ARP-04 funded period",
                command_id=cid,
            ),
        )
        lifecycle.AccountLifecycle._invalidate(c, a.account_id, now)
        from .entitlements import account_capabilities

        caps = account_capabilities(after, now=now, connection=c)
        ReservationCoordinator._account_counters(c, after, caps, now)
        root_budget = c.execute(
            "SELECT * FROM auth_resource_budgets WHERE scope_id=%s AND metric='concurrency' AND period='lifetime'",
            (a.account_id,),
        ).fetchone()
        concurrency = profile["policy"]["concurrency"]
        if root_budget:
            c.execute(
                "UPDATE auth_resource_budgets SET limit_units=%s,version=version+1 WHERE budget_id=%s",
                (concurrency, root_budget["budget_id"]),
            )
        else:
            c.execute(
                "INSERT INTO auth_resource_budgets(budget_id,scope_id,metric,period,limit_units) VALUES(%s,%s,'concurrency','lifetime',%s)",
                (uuid4(), a.account_id, concurrency),
            )
        response = dict(
            command_id=str(cid),
            account_id=str(a.account_id),
            operation="issue_access",
            entitlement_version=after.entitlement_version,
            profile_version=version,
            access_version=av,
            period_id=str(period_id),
            ends_at=cmd.ends_at.isoformat(),
            resource_period_issued=True,
            credited_micro_cu=str(cmd.credit.micro_cu),
        )
        period_audit(
            c,
            actor,
            after,
            cid,
            cmd,
            dict(
                period_id=str(period_id),
                funding_scope_id=str(cmd.funding.scope_id),
                profile_version=version,
                access_version=av,
                credited_micro_cu=str(cmd.credit.micro_cu),
            ),
        )
    save_command(c, actor, cmd, cid, payload, response, now)
    return response
