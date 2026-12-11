"""Named ADMIN orchestration, not a mount of the trusted operator CLI.

ARP-03 status commands and ARP-04 funded periods share named authority.
Period activation requires explicit schema/runtime readiness. Never update
only Account.plan_expires_at as a workaround.
"""

import json
from uuid import uuid4
from . import lifecycle
from .models import Account
from .admin_lifecycle_contract import parse_lifecycle, LifecycleReceipt
from apps.api.authentication.context import auth_error
from apps.api.authentication.errors import VersionConflict
from apps.api.authentication.sessions import boundary
from apps.api.billing.resource_admin import ResourceAdminService, _check_schema, digest


class AdminLifecycleService(ResourceAdminService):
    @boundary
    def execute(self, token, origin, body):
        try:
            command = parse_lifecycle(body.model_dump_json(warnings="none"))
        except (ValueError, TypeError):
            auth_error(422, "invalid_lifecycle_command")
        try:
            with self._tx() as tx:
                return self._execute(tx, token, origin, command)
        except VersionConflict:
            auth_error(409, "access_precondition_conflict")

    def _execute(self, tx, token, origin, cmd, *, preview=False):
        c = tx.connection
        _check_schema(c)
        # Authenticate before acquiring any target locks. Then recheck fresh
        # authority under locks, including a possibly revoked session/MFA.
        hint = self._admin(c, token, origin, lock=False)
        if self._identity(c, hint["subject_id"], lock=False)["kind"] != "person":
            auth_error(403, "admin_role_required")
        accounts = {}
        for aid in sorted({cmd.account_id, hint["account_id"]}, key=str):
            row = c.execute(
                "SELECT * FROM auth_accounts WHERE account_id=%s FOR UPDATE", (aid,)
            ).fetchone()
            if row:
                accounts[aid] = row
        target = accounts.get(cmd.account_id)
        if target is None:
            auth_error(404, "resource_account_not_found")
        for sid in sorted({cmd.subject_id, hint["subject_id"]}, key=str):
            self._identity(c, sid)
        actor = self._admin(c, token, origin, mutation=True)
        if self._identity(c, actor["subject_id"])["kind"] != "person":
            auth_error(403, "admin_role_required")
        # _load validates the actor's current Account/membership; hold the
        # membership lock through commit so a concurrent revoke cannot win late.
        actor_member = c.execute(
            "SELECT status FROM auth_memberships WHERE account_id=%s AND subject_id=%s FOR UPDATE",
            (actor["account_id"], actor["subject_id"]),
        ).fetchone()
        if not actor_member or actor_member["status"] != "active":
            auth_error(403, "admin_role_required")
        member = c.execute(
            "SELECT status FROM auth_memberships WHERE account_id=%s AND subject_id=%s FOR UPDATE",
            (cmd.account_id, cmd.subject_id),
        ).fetchone()
        identity = self._identity(c, cmd.subject_id)
        if not member or not identity:
            auth_error(404, "resource_account_not_found")
        if c.execute(
            "SELECT 1 FROM auth_demo_grants WHERE account_id=%s", (cmd.account_id,)
        ).fetchone():
            auth_error(403, "resource_forum_managed")
        if cmd.operation in ("issue_access", "edit_policy"):
            from .personal_access_admin import execute_locked

            return execute_locked(
                tx, actor, target, identity, member, cmd, preview=preview
            )
        if preview:
            auth_error(422, "invalid_lifecycle_command")
        # Explicit operation namespace; no collisions with numeric allocation or
        # another lifecycle operation using the same raw key. Raw keys not stored.
        key = digest(["arp.lifecycle.command/1", cmd.operation, cmd.idempotency_key])
        payload = digest(cmd.model_dump(mode="json"))
        old = c.execute(
            "SELECT payload_digest,response FROM auth_resource_commands WHERE account_id=%s AND actor_id=%s AND key_digest=%s",
            (cmd.account_id, actor["subject_id"], key),
        ).fetchone()
        if old:
            if old["payload_digest"] != payload:
                auth_error(409, "idempotency_conflict")
            return old["response"]
        a = Account(**target)
        if (
            a.entitlement_version != cmd.expected_account_version
            or identity["subject_version"] != cmd.expected_subject_version
            or a.account_type != cmd.expected_account_type
        ):
            auth_error(409, "access_precondition_conflict")
        if a.status == "closed":
            auth_error(403, "account_closed")
        if a.plan not in ("starter", "professional", "enterprise"):
            auth_error(403, "personal_plan_required")
        if identity["kind"] != "person" or identity["status"] != "active":
            auth_error(403, "access_identity_inactive")
        if member["status"] != "active":
            auth_error(403, "membership_revoked")
        if cmd.operation != "suspend_account":
            wallet = c.execute(
                "SELECT status FROM auth_wallets WHERE account_id=%s FOR UPDATE",
                (a.account_id,),
            ).fetchone()
            if wallet and wallet["status"] != "active":
                auth_error(403, "wallet_locked")
        if a.account_id == actor["account_id"]:
            auth_error(409, "lifecycle_self_target")
        status = "suspended" if cmd.operation == "suspend_account" else "active"
        if a.status == status:
            auth_error(409, "lifecycle_state_conflict")
        command_id = uuid4()
        now = self._now(c)
        after = lifecycle.AccountLifecycle.apply_locked(
            tx,
            a,
            lifecycle.AccountChange(status=status),
            now=now,
            audit=lambda before, after: lifecycle.enqueue_audit(
                c,
                "auth_account_changed",
                before,
                after,
                reason=cmd.reason,
                actor_subject=str(actor["subject_id"]),
                actor_via="auth_session",
                policy_basis="ARP-03 named ADMIN fresh MFA lifecycle",
                command_id=command_id,
            ),
        )
        receipt = LifecycleReceipt(
            command_id=command_id,
            account_id=a.account_id,
            operation=cmd.operation,
            entitlement_version=after.entitlement_version,
            status=after.status,
            plan_expires_at=after.plan_expires_at,
        ).model_dump(mode="json")
        c.execute(
            "INSERT INTO auth_resource_commands(command_id,account_id,actor_id,key_digest,payload_digest,response,created_at) VALUES (%s,%s,%s,%s,%s,%s::jsonb,%s)",
            (
                command_id,
                a.account_id,
                actor["subject_id"],
                key,
                payload,
                json.dumps(receipt),
                now,
            ),
        )
        return receipt

    @boundary
    def preview(self, token, origin, body):
        command = parse_lifecycle(body.model_dump_json(warnings="none"))
        if command.operation != "issue_access":
            auth_error(422, "invalid_lifecycle_command")
        try:
            with self._tx() as tx:
                return self._execute(tx, token, origin, command, preview=True)
        except VersionConflict:
            auth_error(409, "access_precondition_conflict")
