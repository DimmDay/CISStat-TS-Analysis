"""PA-01 no-touch user reading service (spec_personal_account.md §10.2, §12).

Order of operations per §12.3: authorization and live-session proof first,
with `verify(touch=False)` semantics (`_load(..., touch=False, lock=False)` —
PA-00 PERSON-02 basis; identity/credential/epoch/membership/account/demo-grant
and MFA checks all stay), then one READ ONLY REPEATABLE READ snapshot for the
whole projection. The reader never touches the session, never creates budget
counters, never takes coordinator writer paths, never performs DDL, and
returns honest per-section states instead of fallback values.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from apps.api.accounts.entitlements import account_capabilities, account_is_active
from apps.api.accounts.personal_access import binding as access_binding
from apps.api.accounts.team_migrations import check_schema as check_team_schema
from apps.api.authentication.context import auth_error
from apps.api.authentication.demo import CampaignPolicy, restrict_capabilities
from apps.api.authentication.sessions import SessionService, boundary, token_digest
from apps.api.authentication.storage import PostgresAccessStore
from apps.api.billing.contract import utc_month
from apps.api.billing.resource_unlimited import internal_root_scope
from apps.api.billing.wallet_migrations import check_schema as check_wallet_schema
from apps.api.research_runs import RUN_STATUSES

from . import contracts as pc


def _iso(value) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def _wallet_source_labels(lots) -> tuple[str, ...]:
    """§6.3 safe labels for sources with spendable CU; OWNER projection only."""
    mapping = {
        "included": "Включено по подписке",
        "promotional": "Промо",
        "purchased": "Купленный пакет CU",
    }
    labels = []
    for source, label in mapping.items():
        if any(row["source"] == source and int(row["available"]) > 0 for row in lots):
            labels.append(label)
    return tuple(labels)


class PersonalAccountReadService(SessionService):
    """Read-only user projection. Run store is injected; the auth store is the
    existing PostgresAccessStore (authority data and projection share one
    snapshot connection)."""

    def __init__(self, store=None, run_store=None, clock=None, source_probe=None):
        super().__init__(store or PostgresAccessStore.from_env(), clock)
        self._run_store = run_store
        self._source_probe = source_probe

    def _source_state(self, run, history_allowed):
        if not history_allowed or self._source_probe is None:
            return "unknown"
        try:
            state = self._source_probe(run.dataset_fingerprint)
            return state if state in {"available", "missing", "unknown"} else "unknown"
        except Exception:
            return "unknown"  # never expose filesystem/driver diagnostics

    # ── authorization: no touch, no row lock (PA-00 PERSON-02) ──

    def _no_touch_session(self, c, token, origin):
        digest = token_digest(token)
        row = self._load(c, digest, touch=False, lock=False)
        if origin is not None and row["origin"] != origin:
            auth_error(401, "invalid_credential")
        return row

    # ── shared read-only primitives (no provisioning, no counters) ──

    @staticmethod
    def _table_exists(c, name) -> bool:
        return bool(
            c.execute("SELECT to_regclass(%s) AS present", (name,)).fetchone()["present"]
        )

    def _scope_chain(self, c, account_id):
        """Read-only chain of budget scopes (coordinator semantics, no locks).
        Missing scopes are an honest empty chain, not a fabricated root."""
        from apps.api.accounts.personal_access import chain as access_chain

        scopes = access_chain(c, account_id)
        if scopes is not None:
            return list(scopes)
        leaf = c.execute(
            "SELECT scope_id FROM auth_budget_scopes WHERE account_id=%s AND kind='grant'",
            (account_id,),
        ).fetchone()
        sid = leaf["scope_id"] if leaf else account_id
        chain_rows = []
        for _ in range(4):
            row = c.execute(
                "SELECT * FROM auth_budget_scopes WHERE scope_id=%s", (sid,)
            ).fetchone()
            if row is None:
                return chain_rows
            chain_rows.append(row)
            if row["parent_id"] is None:
                return chain_rows
            sid = row["parent_id"]
        return chain_rows

    def _budget_rows(self, c, scope_ids, metric, period):
        if not scope_ids or not self._table_exists(c, "auth_resource_budgets"):
            return {}
        rows = c.execute(
            "SELECT scope_id,limit_units,reserved,spent FROM auth_resource_budgets "
            "WHERE scope_id=ANY(%s) AND metric=%s AND period=%s",
            (list(scope_ids), metric, period),
        ).fetchall()
        return {str(row["scope_id"]): row for row in rows}

    def _wallet_totals(self, c, account_id):
        """Wallet aggregate with the same math as wallet_view; read-only and
        never through WalletReadService (that path touches the session)."""
        if not self._table_exists(c, "auth_wallets"):
            return None
        check_wallet_schema(c)
        wallet = c.execute(
            "SELECT wallet_id,status,locked_reason FROM auth_wallets WHERE account_id=%s",
            (account_id,),
        ).fetchone()
        if wallet is None:
            return None
        lots = c.execute(
            "SELECT * FROM auth_wallet_lots WHERE wallet_id=%s ORDER BY lot_id",
            (wallet["wallet_id"],),
        ).fetchall()
        expiries = sorted(
            row["expires_at"].isoformat()
            for row in lots
            if row["expires_at"] is not None and int(row["available"]) > 0
        )
        return {
            "status": wallet["status"],
            "locked_reason": wallet["locked_reason"],
            "issued": sum(int(row["issued"]) for row in lots),
            "available": sum(int(row["available"]) for row in lots),
            "reserved": sum(int(row["reserved"]) for row in lots),
            "spent": sum(int(row["spent"]) for row in lots),
            "next_expiry": expiries[0] if expiries else None,
            "source_labels": _wallet_source_labels(lots),
        }

    def _budget_levels(self, c, chain_rows, account_id, metric, period, *, label_kind):
        """Levels for the minimum math: the Account's own scope plus every
        funding scope above it. Own numbers stay visible; shared level numbers
        are used for the effective minimum only and never serialized."""
        own_key = str(account_id)
        own_row = None
        levels = []
        for scope in chain_rows:
            sid = str(scope["scope_id"])
            kind = "own" if sid == own_key or scope.get("kind") == "account" else "shared"
            if kind == "own":
                own_row = scope
        rows = self._budget_rows(c, [str(s["scope_id"]) for s in chain_rows], metric, period)
        own_budget = rows.get(own_key)
        if own_row is not None and own_budget is not None:
            levels.append(
                {
                    "kind": "own",
                    "label": None,
                    "limit_units": own_budget["limit_units"],
                    "reserved": int(own_budget["reserved"]),
                    "spent": int(own_budget["spent"]),
                }
            )
        for scope in chain_rows:
            sid = str(scope["scope_id"])
            if sid == own_key or scope.get("kind") == "account":
                continue
            row = rows.get(sid)
            if row is None:
                continue
            levels.append(
                {
                    "kind": "shared",
                    "label": label_kind,
                    "limit_units": row["limit_units"],
                    "reserved": int(row["reserved"]),
                    "spent": int(row["spent"]),
                }
            )
        missing_shared = any(
            str(scope["scope_id"]) != own_key
            and scope.get("kind") != "account"
            and str(scope["scope_id"]) not in rows
            for scope in chain_rows
        )
        return levels, missing_shared

    def _access_projection(self, c, account, session_row, now, demo_policy):
        """Current-account provenance, never personal profile discovery.

        Policy and grant are read in this same no-touch snapshot. Retention is
        only a lower bound for cleanup; holds/uncertain work can delay deletion.
        """
        demo = {"personal_trial": None, "campaign": None}
        grant_id = session_row.get("demo_grant_id")
        if grant_id:
            grant = c.execute(
                "SELECT issued_at,expires_at FROM auth_demo_grants WHERE grant_id=%s AND account_id=%s",
                (grant_id, account.account_id),
            ).fetchone()
            if grant is None or demo_policy is None:
                auth_error(503, "auth_authority_unavailable")
            policy = demo_policy
            demo["campaign"] = {
                "issued_at": _iso(grant["issued_at"]),
                "expires_at": _iso(grant["expires_at"]),
                "campaign_starts_at": _iso(policy.starts_at),
                "campaign_ends_at": _iso(policy.ends_at),
                "retention_hours": policy.retention_hours,
                "cleanup_not_before": _iso(grant["expires_at"] + timedelta(hours=policy.retention_hours)),
            }
            return {
                "origin": "campaign_demo", "starts_at": _iso(policy.starts_at),
                "ends_at": _iso(grant["expires_at"]), "source_label": "Демо-кампания",
            }, demo
        active = access_binding(c, account.account_id)
        trial = None
        if self._table_exists(c, "auth_personal_trials"):
            trial = c.execute(
                "SELECT issued_at,expires_at FROM auth_personal_trials WHERE account_id=%s",
                (account.account_id,),
            ).fetchone()
        if trial is not None:
            demo["personal_trial"] = {
                "state": "superseded" if active is not None else "active" if now < trial["expires_at"] else "ended",
                "issued_at": _iso(trial["issued_at"]), "expires_at": _iso(trial["expires_at"]),
            }
        if active is not None:
            return {
                "origin": "personal_access_period", "starts_at": _iso(active["starts_at"]),
                "ends_at": _iso(active["ends_at"]), "source_label": "Индивидуальный период доступа",
            }, demo
        if trial is not None and now < trial["expires_at"]:
            return {
                "origin": "personal_trial", "starts_at": _iso(trial["issued_at"]),
                "ends_at": _iso(trial["expires_at"]), "source_label": "Личный пробный период",
            }, demo
        return {
            "origin": "standard", "starts_at": None, "ends_at": _iso(account.plan_expires_at),
            "source_label": pc.plan_source_label(account.plan),
        }, demo

    # ── GET overview projection: personal_account.overview/1 ──

    @boundary
    def overview(self, token, origin) -> dict:
        with self.store.read_snapshot() as tx:
            c = tx.connection
            session_row = self._no_touch_session(c, token, origin)
            now = self._now(c)
            account = tx.accounts.get(session_row["account_id"])
            if account is None:
                auth_error(404, "account_not_found")
            member = c.execute(
                "SELECT account_role FROM auth_memberships "
                "WHERE account_id=%s AND subject_id=%s AND status='active'",
                (account.account_id, session_row["subject_id"]),
            ).fetchone()
            if member is None:
                auth_error(403, "account_access_denied")
            caps, demo_grant_id = restrict_capabilities(
                c, account, account_capabilities(account, now=now, connection=c), now
            )
            del demo_grant_id
            check_team_schema(c)
            account_id = str(account.account_id)
            tenant_id = str(account.tenant_id)
            chain_rows = self._scope_chain(c, account_id)
            reasons: list[str] = []

            wallet = self._wallet_totals(c, account_id)
            cu_levels, cu_missing = self._budget_levels(
                c, chain_rows, account_id, "cu", "lifetime", label_kind="Ресурсы команды"
            )
            cu_row = pc.cu_row(
                wallet=wallet,
                budget_levels=cu_levels,
                is_owner=member["account_role"] == "owner",
                wallet_source_labels=wallet["source_labels"] if wallet else (),
            )
            if wallet is not None and wallet["status"] != "active":
                reasons.append("wallet_locked")
            if cu_missing and wallet is not None:
                # the coordinator would refuse a new CU admission at that level
                if cu_row["bottleneck"] is None:
                    cu_row["bottleneck"] = {"level": "shared", "reason": "budget_not_configured"}

            own_key = str(account_id)
            own_analysis = self._budget_rows(c, [own_key], "analysis", "lifetime").get(own_key)
            analysis_levels, analysis_missing = self._budget_levels(
                c, chain_rows, account_id, "analysis", "lifetime",
                label_kind="Ресурсы команды",
            )
            spent = int(own_analysis["spent"]) if own_analysis else 0
            if analysis_missing:
                analysis_row = pc.metric_row(
                    "researches",
                    unit="count",
                    accounting="lifetime_counter",
                    issued=(
                        pc.metric_value("unlimited")
                        if caps.max_analyses_total is None
                        else pc.metric_value("finite", int(caps.max_analyses_total))
                    ),
                    used=pc.metric_value("finite", spent),
                    available=pc.metric_value("unavailable", reason="budget_not_configured"),
                    period="lifetime",
                )
            else:
                analysis_row = pc.analyses_row(
                    limit=caps.max_analyses_total,
                    spent=spent,
                    levels=analysis_levels,
                )

            concurrency_row = self._concurrency_row(c, chain_rows, account_id)

            month = utc_month(now)
            api_row = self._api_row(c, own_key, month, caps)

            resources = [cu_row, analysis_row, concurrency_row, api_row]
            resources.append(pc.dataset_rows_row(limit=caps.max_dataset_rows, current_rows=None))
            demo_policy = self._demo_policy(c, session_row)
            if demo_policy is not None:
                grant_row = c.execute(
                    "SELECT grant_id,campaign_id FROM auth_demo_grants WHERE grant_id=%s",
                    (session_row["demo_grant_id"],),
                ).fetchone()
                resources.append(
                    pc.file_bytes_row(
                        limit=demo_policy.max_upload_bytes,
                        enforcement="server",
                        source_label="Демо-кампания",
                    )
                )
                resources.append(
                    self._demo_requests_row(
                        c, session_row, grant_row["grant_id"], grant_row["campaign_id"], demo_policy
                    )
                )
            else:
                resources.append(
                    pc.file_bytes_row(
                        limit=pc.WEB_UPLOAD_CHANNEL_BYTES,
                        enforcement="client_channel",
                        source_label="Ограничение загрузки в веб-интерфейсе",
                    )
                )
            if account.account_type == "multi":
                seats = int(account.seats)
                active_members = int(
                    c.execute(
                        "SELECT count(*) AS n FROM auth_memberships "
                        "WHERE account_id=%s AND status='active'",
                        (account.account_id,),
                    ).fetchone()["n"]
                )
                resources.append(pc.seats_row(seats=seats, active_members=active_members))

            account_active = account_is_active(account, now=now)
            if not account_active:
                reasons.append("account_expired")
            access_origin, demo = self._access_projection(c, account, session_row, now, demo_policy)
            wire = pc.PersonalAccountOverview.model_validate(
                {
                    "schema_version": pc.OVERVIEW_SCHEMA_VERSION,
                    "observed_at": _iso(now),
                    "server_now": _iso(now),
                    "context": {
                        "subject_id": str(session_row["subject_id"]),
                        "account_id": account_id,
                        "tenant_id": tenant_id,
                        "account_type": account.account_type,
                        "plan": account.plan,
                        "membership_role": member["account_role"],
                        "entitlement_version": int(account.entitlement_version),
                    },
                    "access_origin": access_origin,
                    "demo": demo,
                    "state": {
                        "account_active": account_active,
                        "can_operate": account_active,
                        "reasons": tuple(dict.fromkeys(reasons)),
                    },
                    "session": {
                        "session_id": str(session_row["session_id"]),
                        "issued_at": _iso(session_row["issued_at"]),
                        "auth_time": _iso(session_row["auth_time"]),
                        "last_seen_at": _iso(session_row["last_seen_at"]),
                        "idle_expires_at": _iso(session_row["idle_expires_at"]),
                        "absolute_expires_at": _iso(session_row["absolute_expires_at"]),
                        "timing_kind": "demo" if session_row.get("demo_grant_id") else "personal",
                    },
                    "capabilities": self._capabilities_block(caps),
                    "resources": resources,
                    "diagnostics": {"errors": []},
                }
            )
            return wire.model_dump(mode="json")

    @staticmethod
    def _capabilities_block(caps) -> dict:
        dump = caps.model_dump(mode="json")
        return {
            "can_run_baseline_models": bool(dump["can_run_baseline_models"]),
            "can_tune_models": bool(dump["can_tune_models"]),
            "can_train_custom_models": bool(dump["can_train_custom_models"]),
            "can_save_history": bool(dump["can_save_history"]),
            "can_use_api": bool(dump["can_use_api"]),
            "can_upload_own_data": bool(dump["can_upload_own_data"]),
            "watermark_exports": bool(dump["watermark_exports"]),
            "restricted_stage_ids": tuple(dump["restricted_stage_ids"]),
            "baseline_limits": dump.get("baseline_limits"),
            "max_dataset_rows": dump.get("max_dataset_rows"),
            "max_api_calls_per_month": dump.get("max_api_calls_per_month"),
            "max_analyses_total": dump.get("max_analyses_total"),
        }

    def _concurrency_row(self, c, chain_rows, account_id) -> dict:
        own_key = str(account_id)
        rows = self._budget_rows(c, [own_key], "concurrency", "lifetime")
        row = rows.get(own_key)
        if row is None:
            # no row: the coordinator would refuse admission; honest state
            return pc.concurrency_row(limit_units=None, reserved=0, proven_unlimited=False)
        limit_units = row["limit_units"]
        proven = False
        if limit_units is None:
            scope = next(
                (s for s in chain_rows if str(s["scope_id"]) == own_key),
                None,
            )
            proven = scope is not None and _internal_root(c, account_id, scope)
        return pc.concurrency_row(
            limit_units=limit_units,
            reserved=int(row["reserved"]),
            proven_unlimited=proven,
        )

    def _api_row(self, c, own_key, month, caps) -> dict:
        rows = self._budget_rows(c, [own_key], "api", month)
        row = rows.get(own_key)
        spent = int(row["spent"]) if row else 0
        return pc.api_row(
            can_use_api=bool(caps.can_use_api),
            limit=caps.max_api_calls_per_month,
            spent=spent,
            month=month,
        )

    def _demo_policy(self, c, session_row):
        grant_id = session_row.get("demo_grant_id")
        if not grant_id:
            return None
        campaign = c.execute(
            "SELECT d.policy FROM auth_demo_grants g JOIN auth_demo_campaigns d USING(campaign_id) WHERE g.grant_id=%s",
            (grant_id,),
        ).fetchone()
        return CampaignPolicy.model_validate(campaign["policy"])

    def _demo_requests_row(self, c, session_row, grant_id, campaign_id, policy) -> dict:
        counts = {}
        if self._table_exists(c, "auth_demo_http_usage"):
            counts = {
                str(row["scope_id"]): int(row["requests"])
                for row in c.execute(
                    "SELECT scope_id,requests FROM auth_demo_http_usage WHERE scope_id IN (%s,%s)",
                    (grant_id, campaign_id),
                ).fetchall()
            }
        return pc.demo_requests_row(
            participant_limit=int(policy.participant_requests),
            participant_used=counts.get(str(grant_id), 0),
            campaign_limit=int(policy.campaign_requests),
            campaign_used=counts.get(str(campaign_id), 0),
        )

    # ── GET runs projection: personal_account.runs/1 ──

    @boundary
    def runs(
        self,
        token,
        origin,
        *,
        status=None,
        cursor=None,
        limit=None,
        current_session_id=None,
    ) -> dict:
        if status is not None and status not in RUN_STATUSES:
            auth_error(404, "invalid_request")
        try:
            page = pc.page_limit(limit)
        except ValueError:
            auth_error(404, "invalid_request")
        if self._run_store is None:
            auth_error(503, "auth_authority_unavailable")
        with self.store.read_snapshot() as tx:
            c = tx.connection
            session_row = self._no_touch_session(c, token, origin)
            now = self._now(c)
            account = tx.accounts.get(session_row["account_id"])
            if account is None:
                auth_error(404, "account_not_found")
            member = c.execute(
                "SELECT 1 FROM auth_memberships WHERE account_id=%s AND subject_id=%s AND status='active'",
                (account.account_id, session_row["subject_id"]),
            ).fetchone()
            if member is None:
                auth_error(403, "account_access_denied")
            caps, _ = restrict_capabilities(
                c, account, account_capabilities(account, now=now, connection=c), now
            )
            history_allowed = bool(caps.can_save_history)
            account_id = str(account.account_id)
            tenant_id = str(account.tenant_id)
            history_mode = "saved_history" if history_allowed else "current_session_only"
            notice: tuple[str, ...] = ()
            if history_mode == "current_session_only" and current_session_id is None:
                rows, has_more = [], False
                notice = ("history_not_included", "session_pointer_unknown")
            else:
                position = None
                if cursor is not None:
                    decoded = pc.decode_cursor(
                        cursor, account_id=account_id, tenant_id=tenant_id, status=status
                    )
                    position = (decoded["last_active_at"], decoded["run_id"])
                session_filter = (
                    current_session_id if history_mode == "current_session_only" else None
                )
                found, has_more = self._run_store.list_runs_scoped(
                    account_id=account_id,
                    tenant_id=tenant_id,
                    status=status,
                    session_id=session_filter,
                    before=position,
                    limit=page,
                )
                rows = [
                    pc.runs_row(
                        run.to_dict(),
                        current_session_id=current_session_id,
                        history_allowed=history_allowed,
                        source_state=self._source_state(run, history_allowed),
                    )
                    for run in found
                ]
        if history_allowed:
            from apps.api.research_workspace import workspace_info
            for row in rows:
                saved_at = workspace_info(self._run_store, row['run_id']).get('saved_at')
                row['workspace_saved_at'] = saved_at.isoformat() if hasattr(saved_at, 'isoformat') else saved_at
        next_cursor = None
        if has_more and rows:
            next_cursor = pc.encode_cursor(
                account_id=account_id,
                tenant_id=tenant_id,
                status=status,
                last_active_at=rows[-1]["last_active_at"],
                run_id=rows[-1]["run_id"],
            )
        wire = pc.PersonalAccountRuns.model_validate(
            {
                "schema_version": pc.RUNS_SCHEMA_VERSION,
                "observed_at": _iso(now),
                "server_now": _iso(now),
                "account_id": account_id,
                "tenant_id": tenant_id,
                "history_mode": history_mode,
                "filters": {"status": status},
                "notice": notice,
                "rows": rows,
                "next_cursor": next_cursor,
            }
        )
        return wire.model_dump(mode="json")


def _internal_root(c, account_id, scope) -> bool:
    from apps.api.plans import PlanName

    # internal_root_scope checks plan/account/scope binding; the plan of the
    # scope's account is authoritative, not a client claim.
    row = c.execute(
        "SELECT plan FROM auth_accounts WHERE account_id=%s", (account_id,)
    ).fetchone()
    plan = row["plan"] if row else None
    return bool(plan) and internal_root_scope(plan, account_id, scope)
