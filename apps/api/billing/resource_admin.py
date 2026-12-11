"""Named ADMIN allocation, preserving every usage posting and worker hold."""

import hashlib
import json
from uuid import UUID, uuid4
from apps.api.accounts.entitlements import (
    account_capabilities,
    account_is_active,
    resource_limits,
)
from apps.api.accounts.models import Account
from apps.api.authentication.context import auth_error
from apps.api.authentication.demo import DemoService
from apps.api.authentication.errors import AuthSchemaNotReady
from apps.api.authentication.sessions import boundary
from apps.api.billing.coordinator import ReservationCoordinator, utc_month
from apps.api.billing.policy import BudgetPolicy
from apps.api.billing.unlimited_migrations import check_schema
from apps.api.billing.resource_unlimited import internal_root_scope
from apps.api.workers.connection import bind_connection


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode()
    ).hexdigest()


def _check_schema(c):
    """Report unapplied resource migrations as their own actionable code.

    The generic boundary wrapper turns any exception into
    auth_authority_unavailable, which the panel shows with a re-login hint
    that cannot help an operations-level schema gap (production incident
    after ADMIN-RESOURCES-2: images at 7649beca, database without 0038/0039).
    """
    try:
        check_schema(c)
    except AuthSchemaNotReady:
        auth_error(503, "resource_schema_not_ready")


class ResourceAdminService(DemoService):
    """Reuse the existing named ADMIN/MFA boundary, never campaign mutations."""

    def _target(self, c, aid, *, lock=False):
        aid = UUID(str(aid))
        row = c.execute(
            "SELECT * FROM auth_accounts WHERE account_id=%s"
            + (" FOR UPDATE" if lock else ""),
            (aid,),
        ).fetchone()
        if (
            not row
            or not c.execute(
                "SELECT 1 FROM auth_memberships m JOIN auth_identities i USING(subject_id) WHERE m.account_id=%s AND m.status='active' AND i.kind='person' AND i.status='active' LIMIT 1",
                (aid,),
            ).fetchone()
        ):
            auth_error(404, "resource_account_not_found")
        if c.execute(
            "SELECT 1 FROM auth_demo_grants WHERE account_id=%s", (aid,)
        ).fetchone():
            auth_error(403, "resource_forum_managed")
        return row

    @staticmethod
    def _public(row):
        keys = [
            "account_id",
            "account_type",
            "plan",
            "status",
            "entitlement_version",
            "plan_expires_at",
        ]
        return {
            k: (
                str(row[k])
                if isinstance(row[k], UUID)
                else row[k].isoformat() if hasattr(row[k], "isoformat") else row[k]
            )
            for k in keys
        }

    @boundary
    def lookup(self, token, origin, body):
        with self._tx() as tx:
            c = tx.connection
            _check_schema(c)
            actor = self._admin(c, token, origin)
            if body.self:
                rows = [self._target(c, actor["account_id"])]
                label = "Мой текущий аккаунт"
            else:
                identities = c.execute(
                    "SELECT DISTINCT i.subject_id FROM auth_external_identities e JOIN auth_identities i USING(subject_id) WHERE lower(e.email)=%s AND e.email_verified AND i.kind='person' AND i.status='active' LIMIT 2",
                    (body.email,),
                ).fetchall()
                if not identities:
                    auth_error(404, "resource_account_not_found")
                if len(identities) != 1:
                    auth_error(409, "resource_email_ambiguous")
                rows = c.execute(
                    "SELECT a.* FROM auth_accounts a JOIN auth_memberships m USING(account_id) WHERE m.subject_id=%s AND m.status='active' AND NOT EXISTS(SELECT 1 FROM auth_demo_grants g WHERE g.account_id=a.account_id) ORDER BY a.account_id LIMIT 100",
                    (identities[0]["subject_id"],),
                ).fetchall()
                label = body.email
            return {"label": label, "accounts": [self._public(row) for row in rows]}

    @staticmethod
    def _scopes(c, aid):
        from apps.api.accounts.personal_access import chain

        current = chain(c, aid)
        if current is not None:
            return current
        leaf = c.execute(
            "SELECT scope_id FROM auth_budget_scopes WHERE account_id=%s AND kind='grant'",
            (aid,),
        ).fetchone()
        sid = leaf["scope_id"] if leaf else aid
        rows = []
        for _ in range(4):
            row = c.execute(
                "SELECT * FROM auth_budget_scopes WHERE scope_id=%s", (sid,)
            ).fetchone()
            if not row:
                break
            rows.append(row)
            if row["parent_id"] is None:
                break
            sid = row["parent_id"]
        return list(reversed(rows))

    @staticmethod
    def _budgets(c, scopes, period):
        rows = []
        for scope in scopes:
            for b in c.execute(
                "SELECT * FROM auth_resource_budgets WHERE scope_id=%s AND (period='lifetime' OR period>=%s) ORDER BY metric,period",
                (scope["scope_id"], period),
            ).fetchall():
                from apps.api.accounts.personal_access import budget_applies

                if not budget_applies(scope, b["metric"]):
                    continue
                rows.append(
                    dict(
                        scope_id=str(scope["scope_id"]),
                        scope_kind=scope["kind"],
                        own=scope["account_id"] is not None,
                        metric=b["metric"],
                        period=b["period"],
                        limit_units=(
                            None if b["limit_units"] is None else str(b["limit_units"])
                        ),
                        spent=str(b["spent"]),
                        reserved=str(b["reserved"]),
                        available=(
                            None
                            if b["limit_units"] is None
                            else str(
                                max(0, b["limit_units"] - b["spent"] - b["reserved"])
                            )
                        ),
                    )
                )
        return rows

    def _view(self, c, row):
        a = Account(**row)
        now = self._now(c)
        period = utc_month(now)
        limits = resource_limits(c, a.account_id)
        caps = (
            account_capabilities(a, now=now, connection=c)
            if account_is_active(a, now=now)
            else None
        )
        scopes = self._scopes(c, a.account_id)
        budgets = self._budgets(c, scopes, period)
        own_slots = [
            None if b["limit_units"] is None else int(b["limit_units"])
            for b in budgets
            if b["own"] and b["metric"] == "concurrency"
        ]
        finite_slots = [n for n in own_slots if n is not None]
        wallet = c.execute(
            "SELECT status FROM auth_wallets WHERE account_id=%s", (a.account_id,)
        ).fetchone()
        totals = c.execute(
            "SELECT COALESCE(sum(CASE WHEN expires_at IS NULL OR expires_at>%s THEN available ELSE 0 END),0) AS available,COALESCE(sum(reserved),0) AS reserved FROM auth_wallet_lots WHERE account_id=%s",
            (now, a.account_id),
        ).fetchone()
        jobs = c.execute(
            "SELECT worker_id,external_id,kind,state,error_code FROM auth_worker_jobs WHERE account_id=%s AND state IN ('queued','running','uncertain') ORDER BY created_at,worker_id LIMIT 50",
            (a.account_id,),
        ).fetchall()
        return dict(
            account=self._public(row),
            api_period=period,
            limits=limits.model_dump(),
            effective_limits={
                k: getattr(caps, k) if caps else None for k in type(limits).model_fields
            },
            managed=bool(
                c.execute(
                    "SELECT 1 FROM auth_account_resource_limits WHERE account_id=%s",
                    (a.account_id,),
                ).fetchone()
            ),
            can_allocate=not any(s["kind"] == "access_period" for s in scopes)
            and account_is_active(a, now=now)
            and all(
                s["status"] == "active"
                and s["starts_at"] <= now
                and (s["ends_at"] is None or now < s["ends_at"])
                for s in scopes
            ),
            concurrency=min(finite_slots) if finite_slots else None if own_slots else 1,
            can_unlimit=(
                a.plan == "internal"
                and (
                    not scopes
                    or (
                        len(scopes) == 1
                        and internal_root_scope(a.plan, a.account_id, scopes[0])
                    )
                )
            ),
            budgets=budgets,
            scopes=[
                dict(
                    scope_id=str(s["scope_id"]),
                    kind=s["kind"],
                    status=s["status"],
                    ends_at=s["ends_at"].isoformat() if s["ends_at"] else None,
                )
                for s in scopes
            ],
            wallet=dict(
                enabled=a.plan not in ("internal", "demo"),
                status=wallet["status"] if wallet else "not_configured",
                available_micro_cu=str(totals["available"]),
                reserved_micro_cu=str(totals["reserved"]),
            ),
            jobs=[
                {k: str(v) if isinstance(v, UUID) else v for k, v in job.items()}
                for job in jobs
            ],
        )

    @boundary
    def show(self, token, origin, aid):
        with self._tx() as tx:
            c = tx.connection
            _check_schema(c)
            self._admin(c, token, origin)
            return self._view(c, self._target(c, aid))

    @staticmethod
    def _set_budget(c, policy, sid, metric, period, limit, reason):
        old = c.execute(
            "SELECT * FROM auth_resource_budgets WHERE scope_id=%s AND metric=%s AND period=%s FOR UPDATE",
            (sid, metric, period),
        ).fetchone()
        if old and limit is not None and limit < old["spent"] + old["reserved"]:
            auth_error(409, "resource_limit_below_usage")
        try:
            policy.set_budget(
                sid,
                metric,
                period=period,
                limit_units=limit,
                expected_version=old["version"] if old else 0,
                reason=reason,
            )
        except ValueError:
            auth_error(422, "resource_invalid_allocation")

    @staticmethod
    def _credit(c, a, body, command, now, actor):
        if not body.credit_micro_cu:
            return
        if a.plan in ("internal", "demo"):
            auth_error(403, "resource_internal_credit_unavailable")
        from apps.api.billing.wallet import (
            validate_issue,
            _validate_expires,
            _insert_lot,
            audit,
        )

        try:
            validate_issue(
                "promotional",
                body.credit_micro_cu,
                origin_ref="admin-resources:" + str(command),
            )
            expiry = (
                _validate_expires("promotional", body.credit_expires_at, now)
                if body.credit_expires_at
                else None
            )
        except ValueError:
            auth_error(422, "resource_invalid_allocation")
        wallet = c.execute(
            "SELECT * FROM auth_wallets WHERE account_id=%s FOR UPDATE", (a.account_id,)
        ).fetchone()
        if wallet and wallet["status"] != "active":
            auth_error(403, "resource_wallet_locked")
        if not wallet:
            wallet = c.execute(
                "INSERT INTO auth_wallets(wallet_id,account_id,created_at) VALUES (%s,%s,%s) RETURNING *",
                (uuid4(), a.account_id, now),
            ).fetchone()
        try:
            lot = _insert_lot(
                c,
                wallet,
                source="promotional",
                units=body.credit_micro_cu,
                origin_ref="admin-resources:" + str(command),
                expires_at=expiry,
            )
        except ValueError:
            auth_error(422, "resource_invalid_allocation")
        audit(
            c,
            "auth_wallet_changed",
            wallet["wallet_id"],
            actor=str(actor["subject_id"]),
            details=dict(
                command="lot_issued",
                source="promotional",
                units=body.credit_micro_cu,
                lot_id=str(lot),
                origin_ref="admin-resources:" + str(command),
                reason=body.reason,
            ),
        )

    @staticmethod
    def _audit(c, a, actor, command, body, before, after):
        from apps.api.security_audit import build_audit_record

        rec = build_audit_record(
            "auth_budget_changed",
            "allowed",
            actor_subject=str(actor["subject_id"]),
            actor_via="auth_session",
            tenant_id=str(a.tenant_id),
            resource_kind="account_resources",
            resource_id=str(a.account_id),
            policy_basis="ADMIN-RESOURCES named ADMIN/MFA",
            details=dict(
                command="admin_resource_allocation",
                command_id=str(command),
                reason=body.reason,
                limits_before=before["limits"],
                limits_after=after["limits"],
                budgets_before=before["budgets"],
                budgets_after=after["budgets"],
                credit_micro_cu=body.credit_micro_cu,
                expand_parent_budgets=body.expand_parent_budgets,
            ),
        )
        c.execute(
            "INSERT INTO auth_audit_outbox(audit_id,payload) VALUES (%s,%s::jsonb)",
            (rec["audit_id"], json.dumps(rec)),
        )

    @boundary
    def allocate(self, token, origin, aid, body):
        with self._tx() as tx:
            c = tx.connection
            _check_schema(c)
            actor = self._admin(c, token, origin, mutation=True)
            row = self._target(c, aid, lock=True)
            a = Account(**row)
            from apps.api.accounts.personal_access import binding

            if binding(c, a.account_id) is not None:
                auth_error(409, "personal_profile_managed")
            now = self._now(c)
            key = digest(body.idempotency_key)
            payload = digest(body.model_dump(mode="json"))
            old = c.execute(
                "SELECT * FROM auth_resource_commands WHERE account_id=%s AND actor_id=%s AND key_digest=%s",
                (a.account_id, actor["subject_id"], key),
            ).fetchone()
            if old:
                if old["payload_digest"] != payload:
                    auth_error(409, "idempotency_conflict")
                return old["response"]
            if not account_is_active(a, now=now):
                auth_error(403, "resource_account_inactive")
            if a.entitlement_version != body.expected_version:
                auth_error(409, "resource_policy_conflict")
            if utc_month(now) != body.api_period:
                auth_error(409, "resource_period_changed")
            before = self._view(c, row)
            if body.concurrency is None and not before["can_unlimit"]:
                auth_error(403, "resource_unlimited_unavailable")
            c.execute(
                "INSERT INTO auth_account_resource_limits(account_id,limits,changed_by,updated_at) VALUES (%s,%s::jsonb,%s,%s) ON CONFLICT(account_id) DO UPDATE SET limits=EXCLUDED.limits,changed_by=EXCLUDED.changed_by,updated_at=EXCLUDED.updated_at",
                (
                    a.account_id,
                    json.dumps(body.limits.model_dump(exclude_none=True)),
                    actor["subject_id"],
                    now,
                ),
            )
            row = c.execute(
                "UPDATE auth_accounts SET entitlement_version=entitlement_version+1,updated_at=%s WHERE account_id=%s RETURNING *",
                (now, a.account_id),
            ).fetchone()
            a = Account(**row)
            caps = account_capabilities(a, now=now, connection=c)
            command = uuid4()
            policy = BudgetPolicy(
                self.store, actor=str(actor["subject_id"]), tenant=a.tenant_id
            )
            # The production router supplies no store: _tx resolves ENV
            # locally, while BudgetPolicy retains its resolved authority.
            # Bind that authority so nested writes share this transaction.
            with bind_connection(c, policy.store):
                ReservationCoordinator._root(c, a, now)
                chain = ReservationCoordinator._chain(c, a.account_id)
                ReservationCoordinator._scope_lifetime(chain, now)
                for metric, limit in [
                    ("api", caps.max_api_calls_per_month),
                    ("analysis", caps.max_analyses_total),
                ]:
                    old = c.execute(
                        "SELECT * FROM auth_resource_budgets WHERE scope_id=%s AND metric=%s AND period=%s FOR UPDATE",
                        (
                            a.account_id,
                            metric,
                            body.api_period if metric == "api" else "lifetime",
                        ),
                    ).fetchone()
                    if (
                        old
                        and limit is not None
                        and limit < old["spent"] + old["reserved"]
                    ):
                        auth_error(409, "resource_limit_below_usage")
                ReservationCoordinator._account_counters(c, a, caps, now)
                for scope in chain:
                    if scope["account_id"] != a.account_id:
                        continue
                    sid = scope["scope_id"]
                    self._set_budget(
                        c,
                        policy,
                        sid,
                        "concurrency",
                        "lifetime",
                        body.concurrency,
                        body.reason,
                    )
                    # INTERNAL work has no commercial CU charge. Preserve any
                    # historical CU budget without inventing a zero-CU ceiling.
                    if a.plan != "internal":
                        cu = c.execute(
                            "SELECT limit_units FROM auth_resource_budgets WHERE scope_id=%s AND metric='cu' AND period='lifetime' FOR UPDATE",
                            (sid,),
                        ).fetchone()
                        self._set_budget(
                            c,
                            policy,
                            sid,
                            "cu",
                            "lifetime",
                            (cu["limit_units"] if cu else 0) + body.credit_micro_cu,
                            body.reason,
                        )
                    if scope["kind"] == "grant":
                        for metric, limit in [
                            ("api", body.limits.max_api_calls_per_month),
                            ("analysis", body.limits.max_analyses_total),
                        ]:
                            if limit is None:
                                continue
                            periods = {"lifetime"}
                            if metric == "api":
                                periods = {body.api_period} | {
                                    r["period"]
                                    for r in c.execute(
                                        "SELECT period FROM auth_resource_budgets WHERE scope_id=%s AND metric='api' AND period>=%s",
                                        (sid, body.api_period),
                                    ).fetchall()
                                }
                            for period in sorted(periods):
                                self._set_budget(
                                    c, policy, sid, metric, period, limit, body.reason
                                )
                budgets = self._budgets(c, chain, body.api_period)
                keys = {(b["metric"], b["period"]) for b in budgets if b["own"]}
                for parent in chain:
                    if parent["account_id"] == a.account_id:
                        continue
                    for metric, period in sorted(keys):
                        own = [
                            b
                            for b in budgets
                            if b["own"]
                            and b["metric"] == metric
                            and b["period"] == period
                            and b["available"] is not None
                        ]
                        if not own:
                            continue
                        required = min(int(b["available"]) for b in own)
                        # Account future-month counters are created lazily; its cap still binds.
                        if metric == "api" and caps.max_api_calls_per_month is not None:
                            required = min(required, caps.max_api_calls_per_month)
                        target = next(
                            (
                                b
                                for b in budgets
                                if b["scope_id"] == str(parent["scope_id"])
                                and b["metric"] == metric
                                and b["period"] == period
                            ),
                            None,
                        )
                        if target is None:
                            if required:
                                auth_error(503, "budget_not_configured")
                            continue
                        if target["available"] is None:
                            continue
                        delta = max(0, required - int(target["available"]))
                        if delta:
                            if not body.expand_parent_budgets:
                                auth_error(409, "resource_parent_budget_limited")
                            self._set_budget(
                                c,
                                policy,
                                parent["scope_id"],
                                metric,
                                period,
                                int(target["limit_units"]) + delta,
                                body.reason,
                            )
                self._credit(c, a, body, command, now, actor)
            after = self._view(c, row)
            self._audit(c, a, actor, command, body, before, after)
            response = dict(
                command_id=str(command),
                account_id=str(a.account_id),
                entitlement_version=a.entitlement_version,
                credited_micro_cu=str(body.credit_micro_cu),
            )
            c.execute(
                "INSERT INTO auth_resource_commands VALUES (%s,%s,%s,%s,%s,%s::jsonb,%s)",
                (
                    command,
                    a.account_id,
                    actor["subject_id"],
                    key,
                    payload,
                    json.dumps(response),
                    now,
                ),
            )
            return response
