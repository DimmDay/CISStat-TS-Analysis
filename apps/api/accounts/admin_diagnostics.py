"""ARP-02 named ADMIN/MFA read-only projection; no lifecycle/resource mutations."""

from apps.api.accounts.diagnostics_contract import DiagnosticsResponse
from apps.api.accounts.entitlements import resource_limits
from apps.api.authentication.context import auth_error
from apps.api.authentication.lockdown import engaged
from apps.api.authentication.sessions import boundary
from apps.api.authentication.storage import PostgresAccessStore
from apps.api.billing.resource_admin import ResourceAdminService, _check_schema
from apps.api.plans import PLAN_DEFINITIONS, INTERNAL_CAPABILITIES, PlanName


def issue(code, level, resource_id=None, at=None, **extra):
    return dict(code=code, level=level, resource_id=resource_id, at=at, **extra)


def scope_projection(rows, now):
    result = []
    reasons = []
    for s in rows:
        state = s["status"]
        if s["status"] != "active":
            reasons.append(issue("scope_" + s["status"], s["kind"], s["scope_id"]))
        if now < s["starts_at"]:
            if state == "active":
                state = "not_started"
            reasons.append(
                issue("scope_not_started", s["kind"], s["scope_id"], s["starts_at"])
            )
        if s["ends_at"] is not None and now >= s["ends_at"]:
            if state == "active":
                state = "expired"
            reasons.append(
                issue("scope_expired", s["kind"], s["scope_id"], s["ends_at"])
            )
        result.append(
            {
                k: s[k]
                for k in (
                    "scope_id",
                    "parent_id",
                    "kind",
                    "status",
                    "starts_at",
                    "ends_at",
                )
            }
            | {"state": state, "counter_only": s.get("counter_only", False)}
        )
    return result, reasons


class AdminDiagnosticsService(ResourceAdminService):
    @staticmethod
    def _chain_read(c, aid):
        from .personal_access import chain

        current = chain(c, aid)
        if current is not None:
            return current, "complete"
        return AdminDiagnosticsService._legacy_chain_read(c, aid)

    @staticmethod
    def _legacy_chain_read(c, aid):
        leaf = c.execute(
            "SELECT scope_id FROM auth_budget_scopes WHERE account_id=%s AND kind='grant'",
            (aid,),
        ).fetchone()
        sid = leaf["scope_id"] if leaf else aid
        rows = []
        seen = set()
        for _ in range(4):
            if sid in seen:
                return list(reversed(rows)), "inconsistent"
            seen.add(sid)
            row = c.execute(
                "SELECT scope_id,parent_id,account_id,kind,status,starts_at,ends_at FROM auth_budget_scopes WHERE scope_id=%s",
                (sid,),
            ).fetchone()
            if row is None:
                return list(reversed(rows)), (
                    "inconsistent" if rows else "not_provisioned"
                )
            rows.append(row)
            if row["parent_id"] is None:
                state = (
                    "complete"
                    if any(
                        r["kind"] == "account" and r["account_id"] == aid for r in rows
                    )
                    else "inconsistent"
                )
                return list(reversed(rows)), state
            sid = row["parent_id"]
        return list(reversed(rows)), "inconsistent"

    def _diagnosis(self, c, a, identity, membership):
        now = c.execute("SELECT transaction_timestamp() AS now").fetchone()["now"]
        facts = c.execute(
            "SELECT current_setting('transaction_read_only') AS ro,current_setting('transaction_isolation') AS isolation"
        ).fetchone()
        ar = []
        if a["status"] != "active":
            ar.append(issue("account_" + a["status"], "account", a["account_id"]))
        if a["plan_expires_at"] is not None and now >= a["plan_expires_at"]:
            ar.append(
                issue(
                    "account_expired", "account", a["account_id"], a["plan_expires_at"]
                )
            )
        identity_issues = []
        if identity["status"] != "active":
            identity_issues.append(
                issue("identity_suspended", "identity", identity["subject_id"])
            )
        if identity["kind"] != "person":
            identity_issues.append(
                issue("identity_not_person", "identity", identity["subject_id"])
            )
        if membership != "active":
            identity_issues.append(
                issue("membership_revoked", "membership", identity["subject_id"])
            )
        scopes, state = self._chain_read(c, a["account_id"])
        projection, sr = scope_projection(scopes, now)
        trial = c.execute(
            "SELECT issued_at,expires_at FROM auth_personal_trials WHERE account_id=%s",
            (a["account_id"],),
        ).fetchone()
        from .personal_access import binding, public_binding, budget_applies, installed

        active = binding(c, a["account_id"])
        legacy_scopes = self._legacy_chain_read(c, a["account_id"])[0] if active else []
        if trial and not active and not any(s["kind"] == "grant" for s in scopes):
            state = "inconsistent"
        if state == "inconsistent":
            sr.append(issue("scope_chain_inconsistent", "resources", a["account_id"]))
        if active:
            if active["approval"]["status"] != "active":
                sr.append(
                    issue("funding_not_approved", "sponsor", active["funding_scope_id"])
                )
        target = bool(
            c.execute(
                "SELECT 1 FROM auth_memberships m JOIN auth_identities i USING(subject_id) WHERE m.account_id=%s AND m.status='active' AND i.kind='person' AND i.status='active' LIMIT 1",
                (a["account_id"],),
            ).fetchone()
        )
        forum = bool(
            c.execute(
                "SELECT 1 FROM auth_demo_grants WHERE account_id=%s", (a["account_id"],)
            ).fetchone()
        )
        allocation_reasons = ar + sr
        if active:
            allocation_reasons.append(
                issue("personal_profile_managed", "resources", a["account_id"])
            )
        if not target:
            allocation_reasons.append(
                issue("resource_account_not_found", "resources", a["account_id"])
            )
        if forum:
            allocation_reasons.append(
                issue("resource_forum_managed", "resources", a["account_id"])
            )
        w = c.execute(
            "SELECT status FROM auth_wallets WHERE account_id=%s", (a["account_id"],)
        ).fetchone()
        totals = c.execute(
            """SELECT COALESCE(sum(CASE WHEN expires_at IS NULL OR expires_at>%s THEN available ELSE 0 END),0) AS available,
            COALESCE(sum(CASE WHEN expires_at<=%s THEN available ELSE 0 END),0) AS expired_available,
            COALESCE(sum(reserved),0) AS reserved FROM auth_wallet_lots WHERE account_id=%s""",
            (now, now, a["account_id"]),
        ).fetchone()
        wallet = dict(
            enabled=a["plan"] not in ("internal", "demo"),
            status=w["status"] if w else "not_configured",
            available_micro_cu=str(totals["available"]),
            reserved_micro_cu=str(totals["reserved"]),
            expired_available_micro_cu=str(totals["expired_available"]),
        )
        observations = []
        if identity["email_verified"] is False:
            observations.append(
                issue("email_unverified", "identity", identity["subject_id"])
            )
        if wallet["enabled"]:
            if wallet["status"] != "active":
                observations.append(
                    issue(
                        "wallet_locked" if w else "wallet_not_configured",
                        "wallet",
                        a["account_id"],
                    )
                )
            if totals["available"] == 0:
                observations.append(
                    issue(
                        "cu_insufficient_for_positive_quote", "wallet", a["account_id"]
                    )
                )
        for s in scopes:
            for b in c.execute(
                "SELECT metric,period FROM auth_resource_budgets WHERE scope_id=%s AND (period='lifetime' OR period=%s) AND limit_units IS NOT NULL AND spent+reserved>=limit_units ORDER BY metric,period",
                (s["scope_id"], now.strftime("%Y-%m")),
            ).fetchall():
                if not budget_applies(s, b["metric"]):
                    continue
                observations.append(
                    issue(
                        "budget_exhausted",
                        s["kind"],
                        s["scope_id"],
                        metric=b["metric"],
                        period=b["period"],
                    )
                )
        limits = resource_limits(c, a["account_id"])
        base = (
            INTERNAL_CAPABILITIES
            if a["plan"] == "internal"
            else PLAN_DEFINITIONS[PlanName(a["plan"])]
        )
        return dict(
            observed_at=now,
            account_eligible=not (ar + identity_issues),
            allocation_eligible=not allocation_reasons,
            has_resource_view=target and not forum,
            admission_evaluated=False,
            snapshot_read_only=facts["ro"] == "on",
            snapshot_isolation=facts["isolation"],
            entry_lockdown=engaged(),
            account_issues=ar + identity_issues,
            resource_issues=allocation_reasons,
            observations=observations,
            scopes=projection,
            legacy_scopes=scope_projection(legacy_scopes, now)[0],
            access_period=public_binding(active),
            prepared_profile_version=(
                (
                    c.execute(
                        "SELECT version FROM auth_personal_profile_heads WHERE account_id=%s",
                        (a["account_id"],),
                    ).fetchone()
                    or {}
                ).get("version", 0)
                if installed(c)
                else 0
            ),
            scope_state=state,
            trial=trial,
            wallet=wallet,
            configured_limits=limits.model_dump(),
            policy_limits={
                k: (
                    getattr(limits, k)
                    if getattr(limits, k) is not None
                    else getattr(base, k)
                )
                for k in type(limits).model_fields
            },
        )

    @boundary
    def diagnose(self, token, origin, body):
        store = self.store if self.store is not None else PostgresAccessStore.from_env()
        with store.read_snapshot() as tx:
            c = tx.connection
            _check_schema(c)
            actor = self._admin(c, token, origin, lock=False)
            if body.self:
                subject = actor["subject_id"]
                label = "Мой текущий аккаунт"
                identity = c.execute(
                    "SELECT subject_id,subject_version,kind,status,NULL::boolean AS email_verified FROM auth_identities WHERE subject_id=%s",
                    (subject,),
                ).fetchone()
            else:
                matches = c.execute(
                    """SELECT i.subject_id,i.subject_version,i.kind,i.status,bool_or(e.email_verified) AS email_verified
                    FROM auth_identities i JOIN auth_external_identities e USING(subject_id) WHERE lower(e.email)=%s
                    GROUP BY i.subject_id ORDER BY i.subject_id LIMIT 2""",
                    (body.email,),
                ).fetchall()
                if not matches:
                    auth_error(404, "resource_account_not_found")
                if len(matches) > 1:
                    auth_error(409, "resource_email_ambiguous")
                identity = matches[0]
                subject = identity["subject_id"]
                label = body.email
            rows = c.execute(
                """SELECT a.account_id,a.account_type,a.plan,a.status,a.entitlement_version,a.plan_expires_at,m.status AS membership_status
                FROM auth_accounts a JOIN auth_memberships m USING(account_id) WHERE m.subject_id=%s ORDER BY a.account_id LIMIT 101""",
                (subject,),
            ).fetchall()
            selected = body.account_id
            if body.self and selected is None:
                selected = actor["account_id"]
            elif selected is None and len(rows) == 1:
                selected = rows[0]["account_id"]
            chosen = next((r for r in rows if r["account_id"] == selected), None)
            if selected is not None and chosen is None:
                # Explicit UUID can select a target outside the first bounded page, but never outside membership.
                chosen = c.execute(
                    """SELECT a.account_id,a.account_type,a.plan,a.status,a.entitlement_version,a.plan_expires_at,m.status AS membership_status
                    FROM auth_accounts a JOIN auth_memberships m USING(account_id) WHERE m.subject_id=%s AND a.account_id=%s""",
                    (subject, selected),
                ).fetchone()
                if not chosen:
                    auth_error(404, "resource_account_not_found")
            report = (
                self._diagnosis(c, chosen, identity, chosen["membership_status"])
                if chosen
                else None
            )
            return DiagnosticsResponse(
                label=label,
                identity=identity,
                accounts=rows[:100],
                selected_account_id=selected,
                report=report,
                truncated=len(rows) > 100,
            )
