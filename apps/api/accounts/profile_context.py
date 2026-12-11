"""ARP-05 named read-only form projection. Never approval, provisioning or admission."""

import json
from .profile_context_contract import ProfileContextResponse
from .personal_access_contract import PersonalPolicy
from .personal_access_admin import prepared, require_schema
from .personal_access import binding, public_binding
from .entitlements import resource_limits
from apps.api.authentication.context import auth_error
from apps.api.authentication.sessions import boundary
from apps.api.authentication.storage import PostgresAccessStore
from apps.api.billing.resource_admin import ResourceAdminService, _check_schema


class ProfileContextService(ResourceAdminService):
    @boundary
    def read(self, token, origin, body):
        store = self.store if self.store is not None else PostgresAccessStore.from_env()
        with store.read_snapshot() as tx:
            c = tx.connection
            _check_schema(c)
            actor = self._admin(c, token, origin, lock=False)
            if self._identity(c, actor["subject_id"], lock=False)["kind"] != "person":
                auth_error(403, "admin_role_required")
            require_schema(c)
            return self.project(c, body)

    def project(self, c, body):
        # Validate subject/Account binding before any policy/source projection.
        a = c.execute(
            """SELECT a.account_id,a.account_type,a.plan,a.status,a.entitlement_version,
            a.plan_expires_at,m.status AS membership_status FROM auth_accounts a
            JOIN auth_memberships m USING(account_id) WHERE a.account_id=%s AND m.subject_id=%s""",
            (body.account_id, body.subject_id),
        ).fetchone()
        if a is None:
            auth_error(404, "resource_account_not_found")
        if a["plan"] not in ("starter", "professional", "enterprise"):
            auth_error(403, "personal_plan_required")
        if c.execute(
            "SELECT 1 FROM auth_demo_grants WHERE account_id=%s", (body.account_id,)
        ).fetchone():
            auth_error(403, "resource_forum_managed")
        identity = c.execute(
            "SELECT subject_id,subject_version,kind,status,NULL::boolean AS email_verified FROM auth_identities WHERE subject_id=%s",
            (body.subject_id,),
        ).fetchone()
        current = binding(c, body.account_id)
        profile = prepared(c, body.account_id)
        active_policy = current["policy"] if current else None
        prepared_policy = (
            PersonalPolicy.model_validate_json(json.dumps(profile["policy"]))
            if profile
            else None
        )
        concurrency = c.execute(
            "SELECT limit_units FROM auth_resource_budgets WHERE scope_id=%s AND metric='concurrency' AND period='lifetime'",
            (body.account_id,),
        ).fetchone()
        initial = (
            prepared_policy
            or active_policy
            or PersonalPolicy.model_validate_json(
                json.dumps(
                    dict(
                        plan=a["plan"],
                        limits=resource_limits(c, body.account_id).model_dump(),
                        concurrency=(
                            concurrency["limit_units"]
                            if concurrency and concurrency["limit_units"] is not None
                            else 1
                        ),
                    )
                )
            )
        )
        # Only explicitly active approvals; no raw reason/actor/audit or other-account facts.
        query = """SELECT s.scope_id,s.version,s.starts_at,s.ends_at FROM auth_budget_scopes s
            JOIN auth_admin_access_funding_sources f USING(scope_id)
            WHERE s.kind='sponsor' AND s.parent_id IS NULL AND s.status='active' AND f.status='active'"""
        sources = c.execute(query + " ORDER BY s.scope_id LIMIT 101").fetchall()
        source = None
        if body.funding_scope_id is not None:
            selected = c.execute(
                query + " AND s.scope_id=%s", (body.funding_scope_id,)
            ).fetchone()
            if selected is None:
                auth_error(404, "funding_not_approved")
            budgets = c.execute(
                "SELECT metric,period,version,limit_units,spent,reserved FROM auth_resource_budgets WHERE scope_id=%s ORDER BY metric,period LIMIT 129",
                (body.funding_scope_id,),
            ).fetchall()
            if len(budgets) > 128:
                auth_error(409, "funding_context_too_large")
            source = dict(
                selected,
                budgets=[
                    dict(
                        metric=b["metric"],
                        period=b["period"],
                        version=b["version"],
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
                    for b in budgets
                ],
            )
        return ProfileContextResponse(
            observed_at=c.execute("SELECT transaction_timestamp() AS now").fetchone()[
                "now"
            ],
            account=a,
            identity=identity,
            prepared_profile_version=profile["version"] if profile else 0,
            prepared_policy=prepared_policy,
            initial_policy=initial,
            active_policy=active_policy,
            access_period=public_binding(current),
            runtime_enabled=bool(
                c.execute(
                    "SELECT 1 FROM auth_personal_access_runtime WHERE slot AND contract=%s",
                    ("arp.personal_access/1",),
                ).fetchone()
            ),
            sources=sources[:100],
            sources_truncated=len(sources) > 100,
            source=source,
        )
