"""ADMIN-RESOURCES-3 follow-up: reproduce the no-op unlimited allocate seen
at UI acceptance (panel loads via lookup/show, apply returns the generic
panel message on VM). Diagnostic only: prints statuses, codes, budgets and a
full traceback for any 5xx via a direct in-process service call."""

import json
import os
import traceback
import unittest
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from tests.integration import test_personal_demo_http as fixture
from tests.integration import test_pgv_png_fix as png
from apps.api.billing.unlimited_migrations import apply_migration
from apps.api.billing.resource_admin import ResourceAdminService
from apps.api.billing.resource_contract import Allocation
from apps.api.authentication.csrf import AUTH_COOKIE

D = fixture.Deployment
BASE = "/v1/admin/resources"


@unittest.skipUnless(
    os.environ.get("CISSTAT_AUTH_TEST_DSN"), "disposable PostgreSQL required"
)
class TestNoopUnlimitedAllocateRepro(unittest.TestCase):
    def setUp(self):
        png.reset_document_stores()
        self.fixture = fixture.PersonalDemoHTTPTests(
            "test_verified_email_starts_research_without_operator_provisioning"
        )
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.addCleanup(png.reset_document_stores)
        self.dep = self.fixture.dep
        with self.dep.store.transaction() as tx:
            apply_migration(tx.connection)

    def payload(self, v, expand):
        return dict(
            expected_version=v["account"]["entitlement_version"],
            idempotency_key=uuid4().hex,
            api_period=v["api_period"],
            limits=dict(
                max_dataset_rows=None,
                max_api_calls_per_month=None,
                max_analyses_total=None,
            ),
            concurrency=None,
            credit_micro_cu=0,
            credit_expires_at=None,
            reason="Admin ресурсы",
            expand_parent_budgets=expand,
        )

    def test_noop_unlimited_allocate(self):
        with self.dep.http() as c:
            self.dep.admin_client(c)
            r = D.post(c, BASE + "/lookup", json={"self": True})
            print("LOOKUP:", r.status_code, r.text[:600], flush=True)
            self.assertEqual(r.status_code, 200, r.text)
            v0 = r.json()["accounts"][0]
            aid = v0["account_id"]
            print(
                "LOOKUP: plan=%s status=%s entitlement_version=%s"
                % (v0["plan"], v0["status"], v0["entitlement_version"]),
                flush=True,
            )
            s = c.get(
                BASE + "/accounts/" + aid, headers={"Origin": fixture.STANDALONE}
            )
            print("SHOW:", s.status_code, flush=True)
            self.assertEqual(s.status_code, 200, s.text)
            v = s.json()
            print(
                "VIEW: can_unlimit=%s can_allocate=%s concurrency=%s limits=%s"
                % (
                    v["can_unlimit"],
                    v["can_allocate"],
                    v["concurrency"],
                    v["limits"],
                ),
                flush=True,
            )
            print("BUDGETS:", json.dumps(v["budgets"], ensure_ascii=False), flush=True)
            print("SCOPES:", json.dumps(v["scopes"], ensure_ascii=False), flush=True)
            token = c.cookies.get(AUTH_COOKIE)
            for expand in (True, False):
                rr = D.post(
                    c,
                    BASE + "/accounts/" + aid + "/allocations",
                    json=self.payload(v, expand),
                )
                print(
                    "HTTP ALLOCATE expand=%s -> %s %s"
                    % (expand, rr.status_code, rr.text[:400]),
                    flush=True,
                )
                if rr.status_code < 500:
                    continue
                try:
                    svc = ResourceAdminService(self.dep.store)
                    out = svc.allocate(
                        token,
                        fixture.STANDALONE,
                        aid,
                        Allocation(**self.payload(v, expand)),
                    )
                    print("DIRECT OK:", out, flush=True)
                except Exception:
                    print(
                        "DIRECT TRACEBACK expand=%s:" % expand, flush=True
                    )
                    traceback.print_exc()
            # Provisioned state (scope row + NULL-limit budget rows exist after
            # the first apply): repeat the exact UI flow from a fresh view.
            s2 = c.get(
                BASE + "/accounts/" + aid, headers={"Origin": fixture.STANDALONE}
            )
            print("SHOW 2:", s2.status_code, flush=True)
            v2 = s2.json()
            print(
                "VIEW 2: can_unlimit=%s concurrency=%s managed=%s budgets=%s scopes=%s"
                % (
                    v2["can_unlimit"],
                    v2["concurrency"],
                    v2["managed"],
                    json.dumps(v2["budgets"], ensure_ascii=False),
                    json.dumps(v2["scopes"], ensure_ascii=False),
                ),
                flush=True,
            )
            for expand in (True, False):
                rr2 = D.post(
                    c,
                    BASE + "/accounts/" + aid + "/allocations",
                    json=self.payload(v2, expand),
                )
                print(
                    "HTTP ALLOCATE 2 expand=%s -> %s %s"
                    % (expand, rr2.status_code, rr2.text[:400]),
                    flush=True,
                )


    def user(self, login="target", verified=True):
        identity, account = self.dep.personal_user(login, plan="starter")
        with self.dep.store.transaction() as tx:
            tx.identities.link_external(
                identity.subject_id,
                "resources-test",
                login,
                email=login + "@example.test",
                email_verified=verified,
            )
        return identity, account

    def _show(self, c, aid):
        s = c.get(
            BASE + "/accounts/" + aid, headers={"Origin": fixture.STANDALONE}
        )
        self.assertEqual(s.status_code, 200, s.text)
        return s.json()

    @staticmethod
    def _code(r):
        try:
            return r.json()["detail"]["code"]
        except Exception:
            return "<no-code:%s>" % r.status_code

    def test_stale_mfa_show_ok_allocate_403(self):
        """VM signature: lookup/show 200, allocate 403, re-login fixes it.

        The only _admin check that runs for mutations alone is the 5-minute
        MFA recency window; show keeps passing (mutation=False) exactly as in
        the VM access logs."""
        with self.dep.http() as c:
            _u, admin = self.dep.admin_client(c)
            aid = D.post(c, BASE + "/lookup", json={"self": True}).json()[
                "accounts"
            ][0]["account_id"]
            v = self._show(c, aid)
            rr = D.post(
                c,
                BASE + "/accounts/" + aid + "/allocations",
                json=self.payload(v, True),
            )
            print("A0 fresh allocate ->", rr.status_code, self._code(rr), flush=True)
            self.assertEqual(rr.status_code, 200, rr.text)
            import apps.api.main as main

            main.app.state.auth_resource_admin_service = ResourceAdminService(
                self.dep.store,
                clock=lambda: datetime.now(timezone.utc) + timedelta(minutes=6),
            )
            try:
                v2 = self._show(c, aid)
                rr2 = D.post(
                    c,
                    BASE + "/accounts/" + aid + "/allocations",
                    json=self.payload(v2, True),
                )
                print(
                    "A1 show 200 / allocate stale ->",
                    rr2.status_code,
                    self._code(rr2),
                    flush=True,
                )
                self.assertEqual(rr2.status_code, 403, rr2.text)
                self.assertEqual(self._code(rr2), "mfa_required")
            finally:
                del main.app.state.auth_resource_admin_service
            self.dep.admin_relogin(c, admin["login"], admin["seed"])
            v3 = self._show(c, aid)
            rr3 = D.post(
                c,
                BASE + "/accounts/" + aid + "/allocations",
                json=self.payload(v3, True),
            )
            print(
                "A2 allocate after re-login ->",
                rr3.status_code,
                self._code(rr3),
                flush=True,
            )
            self.assertEqual(rr3.status_code, 200, rr3.text)

    def test_unlimited_guard_and_locked_null_concurrency_view(self):
        """B: the server rejects concurrency null without can_unlimit and a
        finite value passes. C: 0039 forbids a NULL-limit concurrency row
        outside an internal root scope, so the deployed formFor default
        (unlimitedConcurrency on a null view concurrency) can never lock a
        non-unlimited account on a valid database."""
        self.user("res-target")
        with self.dep.http() as c:
            self.dep.admin_client(c)
            r = D.post(
                c, BASE + "/lookup", json={"email": "res-target@example.test"}
            )
            self.assertEqual(r.status_code, 200, r.text)
            aid = r.json()["accounts"][0]["account_id"]
            v = self._show(c, aid)
            print(
                "B0 view concurrency=%s can_unlimit=%s"
                % (v["concurrency"], v["can_unlimit"]),
                flush=True,
            )
            body = self.payload(v, False)
            rr = D.post(
                c, BASE + "/accounts/" + aid + "/allocations", json=body
            )
            print("B1 null concurrency ->", rr.status_code, self._code(rr), flush=True)
            self.assertEqual(rr.status_code, 403, rr.text)
            self.assertEqual(self._code(rr), "resource_unlimited_unavailable")
            rr2 = D.post(
                c,
                BASE + "/accounts/" + aid + "/allocations",
                json={**body, "concurrency": 1},
            )
            print("B2 finite concurrency ->", rr2.status_code, self._code(rr2), flush=True)
            self.assertEqual(rr2.status_code, 200, rr2.text)
            # C: the deployed formFor default (unlimitedConcurrency whenever
            # the view reports concurrency null) cannot lock a non-unlimited
            # account: 0039 forbids a NULL-limit concurrency row outside an
            # internal root scope, so the locked-UI state is unreachable on a
            # valid database. The INSERT must be rejected by the schema.
            def _insert_null_concurrency():
                with self.dep.store.transaction() as tx:
                    tx.connection.execute(
                        "INSERT INTO auth_resource_budgets(budget_id,scope_id,metric,period,limit_units)"
                        " VALUES (%s,%s,'concurrency','lifetime',NULL)",
                        (uuid4(), aid),
                    )

            with self.assertRaises(Exception):
                _insert_null_concurrency()
            v3 = self._show(c, aid)
            print(
                "C0 null concurrency row rejected by schema; view concurrency=%s"
                % v3["concurrency"],
                flush=True,
            )
            self.assertEqual(v3["concurrency"], 1)


if __name__ == "__main__":
    unittest.main()
