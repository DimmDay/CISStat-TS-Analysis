"""ARP-07: disposable PG, real ASGI routes and durable effects, no VM repairs.

Only PNG transport bytes are a protocol double. This is not a renderer/PGV
certificate. Authentication, migrations, admission, workers and downloads run
the production code. Fixtures never use a production identity or credential.
"""

import copy
import hashlib
import json
import os
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from uuid import uuid4

from tests.integration import test_admin_resources as previous
from tests.integration import test_arp04_resources as periods

D = previous.D
ORIGIN = previous.fixture.STANDALONE
PATH = "/v1/admin/resources"
PASS = previous.fixture.H.PASS

TABLES = (
    "auth_accounts",
    "auth_memberships",
    "auth_personal_trials",
    "auth_personal_profile_heads",
    "auth_personal_profile_revisions",
    "auth_account_access_heads",
    "auth_account_access_periods",
    "auth_account_access_events",
    "auth_personal_access_commands",
    "auth_budget_scopes",
    "auth_resource_budgets",
    "auth_account_resource_limits",
    "auth_wallets",
    "auth_wallet_lots",
    "auth_wallet_postings",
    "auth_usage_postings",
    "auth_analysis_claims",
    "auth_reservations",
    "auth_worker_jobs",
)


@contextmanager
def protocol_renderer():
    """Real loopback HTTP; deterministic valid V01 page set, not SSR pixels."""
    from scripts.pgv14.test_page_sets import package

    class Renderer(BaseHTTPRequestHandler):
        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            ref = payload["snapshot"]["result"]["result_ref"]

            def bind(manifest, members):
                manifest["pages"][0].update(
                    role="V01", page_role="V01", source_refs=[ref]
                )
                manifest["dependencies"] = [ref]
                metadata = json.loads(members["metadata.json"])
                metadata["pages"] = copy.deepcopy(manifest["pages"])
                members["metadata.json"] = json.dumps(metadata).encode()
                manifest["metadata"].update(
                    size_bytes=len(members["metadata.json"]),
                    sha256=hashlib.sha256(members["metadata.json"]).hexdigest(),
                )

            content = package(payload, n=1, mutate=bind)
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Renderer)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(5)


@unittest.skipUnless(
    os.environ.get("CISSTAT_AUTH_TEST_DSN"), "disposable PostgreSQL required"
)
class PersonalAccessRegressionTests(unittest.TestCase):
    setUp = previous.AdminResourceTests.setUp
    user = previous.AdminResourceTests.user
    initialize = periods.PersonalPeriodTests.initialize
    prepare = periods.PersonalPeriodTests.prepare
    raw_upload = previous.AdminResourceTests.raw_upload

    def snapshot(self, tables=TABLES):
        return {
            t: sorted(
                self.dep.rows(t),
                key=lambda r: json.dumps(r, sort_keys=True, default=str),
            )
            for t in tables
        }

    def post(self, c, command, suffix="lifecycle", **kwargs):
        return D.post(c, PATH + "/" + suffix, json=command, **kwargs)

    def ok(self, response, status=200):
        self.assertEqual(response.status_code, status, response.text)
        return response.json()

    def denied(self, response, code, status):
        self.assertEqual(response.status_code, status, response.text)
        self.assertEqual(response.json()["detail"]["code"], code, response.text)
        self.assertNotIn("__Host-cisstat_sid=", response.headers.get("set-cookie", ""))

    def issued(self, c, edit, issue):
        self.prepare(c, edit)
        return self.ok(self.post(c, issue))

    def queue_visual(self, user):
        self.ok(
            D.post(
                user,
                "/v1/session/date-column",
                json={"column": "date", "confirmed": True},
            )
        )
        shown = user.get("/v1/session/dataset")
        self.ok(shown)
        trace = self.ok(user.get("/v1/progress/trace"))
        return self.ok(
            D.post(
                user,
                f'/v1/documentation/runs/{trace["run_id"]}/visuals',
                json={
                    "view_id": "upload.overview.tech_table",
                    "expected_context_id": shown.headers["X-Visual-Context-Id"],
                },
            ),
            202,
        )["job"]

    def test_expired_trial_red_then_funded_access_research_png_and_reread(self):
        identity, account, _, edit, issue = self.initialize()
        immutable = self.snapshot(
            (
                "auth_personal_trials",
                "auth_budget_scopes",
                "auth_wallet_lots",
                "auth_usage_postings",
                "auth_analysis_claims",
            )
        )
        with self.dep.http() as admin, self.dep.http() as user:
            self.dep.admin_client(admin)
            for stage in ("expired", "prepared"):
                with self.subTest(stage=stage):
                    self.denied(
                        D.post(
                            user,
                            "/v1/auth/login",
                            json={"login": "target", "password": PASS},
                        ),
                        "account_expired",
                        403,
                    )
                    self.assertFalse(
                        [
                            s
                            for s in self.dep.rows("auth_sessions")
                            if s["account_id"] == account.account_id
                        ]
                    )
                if stage == "expired":
                    diag = self.ok(
                        D.post(
                            admin,
                            PATH + "/diagnostics",
                            json={"email": "target@example.test"},
                        )
                    )
                    self.assertFalse(diag["report"]["account_eligible"])
                    self.prepare(admin, edit)
            before_preview = self.snapshot()
            preview = self.ok(self.post(admin, issue, "access-preview"))
            self.assertEqual(preview["remaining_analyses"], 10)
            self.assertEqual(before_preview, self.snapshot())
            receipt = self.ok(self.post(admin, issue))
            committed = self.snapshot()
            self.assertEqual(self.ok(self.post(admin, issue)), receipt)
            self.assertEqual(committed, self.snapshot())
            D.login(user, "target")
            self.assertEqual(D.me(user)["capabilities"]["max_dataset_rows"], 50000)
            D.upload(user)
            # upload helper asserts HTTP200; durable run/claim is the oracle.
            trace = self.ok(user.get("/v1/progress/trace"))
            claims = [
                r
                for r in self.dep.rows("auth_analysis_claims")
                if r["run_id"] == trace["run_id"]
            ]
            self.assertEqual(len(claims), 1)
            self.assertEqual(claims[0]["account_id"], account.account_id)
            self.ok(user.get("/v1/session/dataset/validate"))
            stats = self.ok(user.get("/v1/session/dataset/stats"))
            self.assertTrue(stats)
            job = self.queue_visual(user)
            from apps.api.document_jobs import DocumentDeliveryService
            from apps.api.document_render_worker import DocumentRenderWorker
            from apps.api.png_renderer_client import PngRendererClient
            from apps.api.workers.authority import WorkerAuthority

            with protocol_renderer() as url:
                worker = DocumentRenderWorker(
                    service=DocumentDeliveryService.create_default(),
                    worker_authority=WorkerAuthority(
                        self.dep.store, self.dep.worker_key
                    ),
                    png_renderer=PngRendererClient(base_url=url, enabled=True),
                )
                self.assertEqual(worker.run_once()["ready"], 1, worker.status())
            durable = next(
                r
                for r in self.dep.rows("document_jobs")
                if r["job_id"] == job["job_id"]
            )
            self.assertEqual(durable["state"], "ready")
            rend = next(
                r for r in self.dep.rows("document_renditions") if r["format"] == "png"
            )
            download = user.get(
                f'/v1/documentation/renditions/{rend["rendition_id"]}/content'
            )
            self.assertEqual(download.status_code, 200, download.text)
            self.assertTrue(download.content.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertEqual(
                hashlib.sha256(download.content).hexdigest(), rend["content_sha256"]
            )
            self.assertEqual(
                user.get(
                    f'/v1/documentation/renditions/{rend["rendition_id"]}/content'
                ).content,
                download.content,
            )
            # A second period must retain earlier scientific records/documents.
            renewal = copy.deepcopy(issue)
            renewal.update(
                expected_account_version=receipt["entitlement_version"],
                expected_access_version=1,
                expected_current_period_id=receipt["period_id"],
                idempotency_key=uuid4().hex,
                credit={"micro_cu": 0},
            )
            renewal["funding"]["budgets"] = [
                {k: b[k] for k in ("metric", "period", "version")}
                for b in self.dep.rows("auth_resource_budgets")
                if str(b["scope_id"]) == issue["funding"]["scope_id"]
            ]
            self.ok(self.post(admin, renewal))
            D.login(user, "target")
            old_download = user.get(
                f'/v1/documentation/renditions/{rend["rendition_id"]}/content'
            )
            self.assertEqual(old_download.status_code, 200, old_download.text)
            self.assertEqual(old_download.content, download.content)
            self.assertIn(claims[0], self.dep.rows("auth_analysis_claims"))
        # Previously committed immutable rows are retained; new work appends history.
        after = self.snapshot(immutable)
        for table, rows in immutable.items():
            for row in rows:
                self.assertIn(row, after[table], table)
        counter = next(
            r
            for r in self.dep.rows("auth_resource_budgets")
            if r["scope_id"] == account.account_id and r["metric"] == "analysis"
        )
        self.assertEqual(counter["spent"], 11)
        self.assertEqual(counter["reserved"], 0)
        self.assertEqual(len(self.dep.rows("auth_account_access_periods")), 2)

    def test_named_authority_csrf_origin_mfa_and_api_key_before_issue_or_preview(self):
        _, _, _, edit, issue = self.initialize()
        with self.dep.http() as c:
            before = self.snapshot()
            self.denied(self.post(c, edit), "authentication_required", 401)
            self.dep.admin_client(c)
            self.prepare(c, edit)
            before = self.snapshot()
            for suffix in ("lifecycle", "access-preview"):
                self.denied(
                    self.post(c, issue, suffix, csrf=False), "csrf_invalid", 403
                )
                self.denied(
                    c.post(
                        PATH + "/" + suffix,
                        json=issue,
                        headers={
                            "Origin": "https://foreign.example",
                            "X-CSRF-Token": D.csrf(c),
                        },
                    ),
                    "csrf_invalid",
                    403,
                )
                from apps.api.accounts.admin_lifecycle import AdminLifecycleService

                with patch.object(
                    AdminLifecycleService,
                    "_now",
                    return_value=self.dep.now + timedelta(minutes=6),
                ):
                    self.denied(self.post(c, issue, suffix), "mfa_required", 403)
                self.assertEqual(before, self.snapshot())
            secret = self.ok(
                D.post(
                    c,
                    "/v1/api-keys",
                    json={
                        "label": "ARP07 synthetic admin",
                        "scopes": ["api.read"],
                        "expires_in_days": 1,
                    },
                ),
                201,
            )["secret"]
            c.cookies.clear()
            for suffix in ("lifecycle", "access-preview"):
                r = c.post(
                    PATH + "/" + suffix,
                    json=issue,
                    headers={"X-API-Key": secret, "Origin": ORIGIN},
                )
                self.assertEqual(r.status_code, 403, r.text)
            self.assertEqual(before, self.snapshot())

            self.user("arp07-owner")
            c.cookies.clear()
            D.login(c, "arp07-owner")
            before = self.snapshot()
            for suffix in ("lifecycle", "access-preview"):
                self.denied(self.post(c, issue, suffix), "admin_role_required", 403)
            self.assertEqual(before, self.snapshot())

    def test_lost_response_replay_payload_conflict_and_revoked_admin(self):
        _, _, _, edit, issue = self.initialize()
        with self.dep.http() as c:
            self.dep.admin_client(c)
            receipt = self.issued(c, edit, issue)
            before = self.snapshot()
            self.assertEqual(self.ok(self.post(c, issue)), receipt)
            self.denied(
                self.post(c, issue | {"reason": "Different command"}),
                "idempotency_conflict",
                409,
            )
            self.assertEqual(before, self.snapshot())
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "UPDATE auth_sessions SET revoked_at=clock_timestamp() WHERE revoked_at IS NULL"
                )
            self.denied(self.post(c, issue), "invalid_credential", 401)
            self.assertEqual(before, self.snapshot())

    def fault_rollback(self, table, function, condition="true"):
        _, account, _, edit, issue = self.initialize()
        with self.dep.http() as c:
            self.dep.admin_client(c)
            self.prepare(c, edit)
            tables = TABLES + ("auth_audit_outbox", "auth_api_keys")
            before = self.snapshot(tables)
            # Fixed test-owned identifiers; no external SQL strings.
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    f"CREATE FUNCTION {function}() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF {condition} THEN RAISE EXCEPTION 'ARP07-private-fault'; END IF; RETURN NEW; END $$; CREATE TRIGGER {function} BEFORE INSERT ON {table} FOR EACH ROW EXECUTE FUNCTION {function}()",
                    prepare=False,
                )
            response = self.post(c, issue)
            self.denied(response, "auth_authority_unavailable", 503)
            self.assertNotIn("ARP07-private-fault", response.text)
            self.assertEqual(before, self.snapshot(tables))
            with self.dep.store.transaction() as tx:
                tx.connection.execute(f"DROP TRIGGER {function} ON {table}")
            receipt = self.ok(self.post(c, issue))
            self.assertEqual(self.ok(self.post(c, issue)), receipt)
            self.assertEqual(len(self.dep.rows("auth_account_access_periods")), 1)

    def test_mandatory_audit_fault_rolls_back_all_period_effects(self):
        self.fault_rollback(
            "auth_audit_outbox",
            "arp07_audit_failure",
            "NEW.payload->'details'->>'operation'='issue_access'",
        )

    def test_last_receipt_write_fault_rolls_back_all_period_effects(self):
        self.fault_rollback(
            "auth_personal_access_commands",
            "arp07_receipt_failure",
            "NEW.operation='issue_access'",
        )

    def test_distinct_named_administrators_compete_on_period_cas(self):
        _, account, _, edit, issue = self.initialize()
        with self.dep.http() as one, self.dep.http() as two:
            self.dep.admin_client(one)
            identity, _ = self.dep.personal_user(
                "arp07-admin2", platform_role="admin", plan="starter"
            )
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "INSERT INTO auth_subject_security(subject_id,enrollment_allowed) VALUES(%s,true) ON CONFLICT(subject_id) DO UPDATE SET enrollment_allowed=true",
                    (identity.subject_id,),
                )
            challenge = self.ok(
                D.post(
                    two,
                    "/v1/auth/login",
                    json={"login": "arp07-admin2", "password": PASS},
                )
            )
            enrollment = self.ok(
                D.post(
                    two,
                    "/v1/auth/mfa/enroll",
                    json={"challenge_token": challenge["challenge_token"]},
                )
            )
            self.dep.admin_verify(
                two, enrollment["secret"], enrollment["challenge_token"]
            )
            self.prepare(one, edit)
            barrier = threading.Barrier(2)

            def race(client):
                barrier.wait(timeout=10)
                return self.post(client, issue | {"idempotency_key": uuid4().hex})

            with ThreadPoolExecutor(max_workers=2) as pool:
                fs = [pool.submit(race, c) for c in (one, two)]
                replies = [f.result(timeout=30) for f in fs]
            self.assertEqual(
                sorted(r.status_code for r in replies),
                [200, 409],
                [r.text for r in replies],
            )
            loser = next(r for r in replies if r.status_code == 409)
            self.assertEqual(
                loser.json()["detail"]["code"], "access_precondition_conflict"
            )
            self.assertEqual(len(self.dep.rows("auth_account_access_periods")), 1)
            self.assertEqual(
                len(
                    [
                        r
                        for r in self.dep.rows("auth_wallet_lots")
                        if r["origin_ref"].startswith("arp-access:")
                    ]
                ),
                1,
            )
            audit = [
                r["payload"]
                for r in self.dep.rows("auth_audit_outbox")
                if r["payload"].get("details", {}).get("operation") == "issue_access"
            ]
            self.assertEqual(len(audit), 1)
            self.assertNotEqual(audit[0].get("actor_subject"), "operator:local")

    def test_active_account_expired_legacy_grant_is_not_repaired_by_policy_edit(self):
        _, account, _, edit, _ = self.initialize()
        with self.dep.store.transaction() as tx:
            current = tx.accounts.get(account.account_id)
            current = tx.accounts.update(
                account.account_id,
                expected_version=current.entitlement_version,
                plan_expires_at=self.dep.now + timedelta(days=2),
            )
        edit["expected_account_version"] = current.entitlement_version
        with self.dep.http() as admin, self.dep.http() as user:
            self.dep.admin_client(admin)
            self.prepare(admin, edit)
            D.login(user, "target")
            before = self.snapshot()
            self.denied(self.raw_upload(user), "budget_scope_inactive", 403)
            self.assertEqual(before, self.snapshot())
            self.assertFalse(self.dep.rows("auth_account_access_heads"))

    def test_zero_new_credit_keeps_expired_and_purchased_lots_unchanged(self):
        _, account, _, edit, issue = self.initialize()
        self.dep.issue_purchased(account.account_id, 150000000)
        wallet, refundable = self.dep.issue_purchased(account.account_id, 10000000)
        wallet.refund_hold(refundable["lot_id"], reason="ARP07 pending refund fixture")
        wallet, disputed = self.dep.issue_purchased(account.account_id, 15000000)
        wallet.dispute_hold(disputed["lot_id"], reason="ARP07 pending dispute fixture")
        before = self.snapshot(
            (
                "auth_wallet_lots",
                "auth_wallet_postings",
                "auth_personal_trials",
                "auth_refund_orders",
                "auth_disputes",
            )
        )
        with self.dep.http() as admin:
            self.dep.admin_client(admin)
            self.issued(admin, edit, issue | {"credit": {"micro_cu": 0}})
        self.assertEqual(before, self.snapshot(before))
        lots = self.dep.rows("auth_wallet_lots")
        self.assertEqual(len(lots), 4)
        self.assertEqual(sum(r["refund_pending"] for r in lots), 25000000)

    def test_new_period_exact_end_refuses_session_login_and_upload_without_fallback(
        self,
    ):
        from apps.api.authentication.sessions import SessionService
        from apps.api.billing.coordinator import ReservationCoordinator
        from datetime import datetime

        _, account, _, edit, issue = self.initialize()
        end = datetime.fromisoformat(issue["ends_at"])
        with self.dep.http() as admin, self.dep.http() as user:
            self.dep.admin_client(admin)
            self.issued(admin, edit, issue)
            D.login(user, "target")
            # Server clock injection only; persisted period dates are immutable.
            with patch.object(
                SessionService, "_now", return_value=end - timedelta(microseconds=1)
            ):
                self.ok(user.get("/v1/auth/me", headers={"Origin": ORIGIN}))
            before = self.snapshot()
            with patch.object(SessionService, "_now", return_value=end), patch.object(
                ReservationCoordinator, "_now", return_value=end
            ):
                self.assertIn(
                    user.get("/v1/auth/me", headers={"Origin": ORIGIN}).status_code,
                    (401, 403),
                )
                self.assertIn(self.raw_upload(user).status_code, (401, 403))
                user.cookies.clear()
                self.denied(
                    D.post(
                        user,
                        "/v1/auth/login",
                        json={"login": "target", "password": PASS},
                    ),
                    "account_expired",
                    403,
                )
            self.assertEqual(before, self.snapshot())

    def test_source_pause_after_admission_blocks_worker_claim_without_publication(self):
        from apps.api.workers.authority import WorkerAuthority
        from apps.api.authentication.context import AuthHTTPException

        _, _, source, edit, issue = self.initialize()
        with self.dep.http() as admin, self.dep.http() as user:
            self.dep.admin_client(admin)
            self.issued(admin, edit, issue)
            D.login(user, "target")
            D.upload(user)
            accepted = self.queue_visual(user)
            job = next(
                r
                for r in self.dep.rows("auth_worker_jobs")
                if r["external_id"] == accepted["job_id"]
            )
            before = self.snapshot(
                (
                    "auth_reservations",
                    "auth_worker_jobs",
                    "auth_usage_postings",
                    "document_jobs",
                    "document_renditions",
                )
            )
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "UPDATE auth_admin_access_funding_sources SET status='paused',version=version+1 WHERE scope_id=%s",
                    (source["scope_id"],),
                )
            authority = WorkerAuthority(self.dep.store, self.dep.worker_key)
            with self.assertRaises(AuthHTTPException) as denied:
                authority.claim(job["worker_id"])
            self.assertEqual(denied.exception.detail["code"], "funding_not_approved")
            self.assertEqual(before, self.snapshot(before))

    def test_prepared_profile_cannot_unlock_wallet_or_suspended_account(self):
        _, account, _, edit, issue = self.initialize()
        with self.dep.store.transaction() as tx:
            a = tx.accounts.get(account.account_id)
            a = tx.accounts.update(
                a.account_id, expected_version=a.entitlement_version, status="suspended"
            )
        edit["expected_account_version"] = issue["expected_account_version"] = (
            a.entitlement_version
        )
        with self.dep.http() as admin:
            self.dep.admin_client(admin)
            self.prepare(admin, edit)
            before = self.snapshot()
            self.denied(self.post(admin, issue), "account_suspended", 409)
            self.assertEqual(before, self.snapshot())
        # Wallet lock is independent; a fresh fixture is used in the next test.

    def test_prepared_profile_cannot_unlock_financial_wallet(self):
        _, account, _, edit, issue = self.initialize()
        wallet = self.dep.wallet(account.account_id)
        row = next(
            r
            for r in self.dep.rows("auth_wallets")
            if r["account_id"] == account.account_id
        )
        wallet.set_status(
            row["wallet_id"],
            expected_version=row["version"],
            status="locked",
            reason="ARP07 fixture financial lock",
        )
        with self.dep.http() as admin:
            self.dep.admin_client(admin)
            self.prepare(admin, edit)
            before = self.snapshot()
            self.denied(self.post(admin, issue), "wallet_locked", 409)
            self.assertEqual(before, self.snapshot())

    def test_parent_capacity_pause_and_expiry_refuse_preview_and_issue_without_sibling_effects(
        self,
    ):
        from apps.api.billing.policy import BudgetPolicy

        _, account, source, edit, issue = self.initialize()
        _, sibling = self.user("arp07-sibling")
        policy = BudgetPolicy(self.dep.store)
        with self.dep.http() as admin:
            self.dep.admin_client(admin)
            self.prepare(admin, edit)
            analysis = next(
                b for b in issue["funding"]["budgets"] if b["metric"] == "analysis"
            )
            changed = policy.set_budget(
                source["scope_id"],
                "analysis",
                expected_version=analysis["version"],
                limit_units=1,
                reason="ARP07 finite exhausted source",
            )
            analysis["version"] = changed["version"]
            before = self.snapshot()
            for suffix in ("access-preview", "lifecycle"):
                self.denied(
                    self.post(admin, issue, suffix),
                    "funding_capacity_insufficient",
                    409,
                )
            self.assertEqual(before, self.snapshot())
            changed = policy.set_budget(
                source["scope_id"],
                "analysis",
                expected_version=changed["version"],
                limit_units=1000,
                reason="ARP07 fixture restore",
            )
            analysis["version"] = changed["version"]
            paused = policy.set_status(
                source["scope_id"],
                expected_version=source["version"],
                status="paused",
                reason="ARP07 fixture pause",
            )
            issue["funding"]["expected_version"] = paused["version"]
            before = self.snapshot()
            for suffix in ("access-preview", "lifecycle"):
                self.denied(self.post(admin, issue, suffix), "funding_inactive", 409)
            self.assertEqual(before, self.snapshot())
            active = policy.set_status(
                source["scope_id"],
                expected_version=paused["version"],
                status="active",
                reason="ARP07 fixture restore",
            )
            issue["funding"]["expected_version"] = active["version"]
            # A separate short source avoids changing any immutable legacy date.
            short = policy.create_scope(
                "sponsor",
                starts_at=self.dep.now - timedelta(days=1),
                ends_at=self.dep.now + timedelta(minutes=30),
                reason="ARP07 short source",
            )
            for b in self.dep.rows("auth_resource_budgets"):
                if b["scope_id"] == source["scope_id"]:
                    policy.set_budget(
                        short["scope_id"],
                        b["metric"],
                        period=b["period"],
                        limit_units=b["limit_units"],
                        reason="ARP07 short source capacity",
                    )
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "INSERT INTO auth_admin_access_funding_sources(scope_id,actor,reason) VALUES(%s,'fixture','ARP07 short source')",
                    (short["scope_id"],),
                )
            late = copy.deepcopy(issue)
            late["funding"] = dict(
                scope_id=str(short["scope_id"]),
                expected_version=short["version"],
                budgets=[
                    {k: b[k] for k in ("metric", "period", "version")}
                    for b in self.dep.rows("auth_resource_budgets")
                    if b["scope_id"] == short["scope_id"]
                ],
            )
            before = self.snapshot()
            for suffix in ("access-preview", "lifecycle"):
                self.denied(
                    self.post(admin, late, suffix), "funding_period_not_covered", 409
                )
            self.assertEqual(before, self.snapshot())
            self.assertFalse(
                [
                    r
                    for r in self.dep.rows("auth_account_access_heads")
                    if r["account_id"] == sibling.account_id
                ]
            )

    def test_multi_requires_bound_ack_and_does_not_change_other_account(self):
        identity, account, _, edit, issue = self.initialize()
        with self.dep.store.transaction() as tx:
            a = tx.accounts.get(account.account_id)
            a = tx.accounts.update(
                a.account_id,
                expected_version=a.entitlement_version,
                account_type="multi",
                seats=2,
            )
            sibling = tx.accounts.create(identity.subject_id, plan="starter")
        for body in (edit, issue):
            body.update(
                expected_account_version=a.entitlement_version,
                expected_account_type="multi",
            )
        with self.dep.http() as admin, self.dep.http() as user:
            self.dep.admin_client(admin)
            before = self.snapshot()
            for ack in (None, str(sibling.account_id)):
                self.assertEqual(
                    self.post(
                        admin, edit | {"acknowledge_multi_account_id": ack}
                    ).status_code,
                    422,
                )
                self.assertEqual(before, self.snapshot())
            edit["acknowledge_multi_account_id"] = issue[
                "acknowledge_multi_account_id"
            ] = str(a.account_id)
            self.issued(admin, edit, issue)
            choice = D.login(user, "target")
            self.assertEqual(choice["status"], "account_required")
            self.assertEqual(
                {r["account_id"] for r in choice["accounts"]},
                {str(a.account_id), str(sibling.account_id)},
            )
            D.login(user, "target", account_id=str(a.account_id))
            self.assertEqual(D.me(user)["account_id"], str(a.account_id))
            with self.dep.store.transaction(readonly=True) as tx:
                self.assertEqual(tx.accounts.get(sibling.account_id), sibling)
            self.assertEqual(len(self.dep.rows("auth_account_access_heads")), 1)

    def test_renewal_updates_session_and_existing_api_key_policy_without_reviving_old_sid(
        self,
    ):
        from apps.api.authentication.api_keys import APIKeyService

        identity, account, _, edit, issue = self.initialize()
        edit["policy"]["plan"] = "enterprise"
        with self.dep.store.transaction() as tx:
            sibling = tx.accounts.create(identity.subject_id, plan="starter")
        with self.dep.http() as admin, self.dep.http() as user, self.dep.http() as other:
            self.dep.admin_client(admin)
            receipt = self.issued(admin, edit, issue)
            D.login(user, "target", account_id=str(account.account_id))
            D.login(other, "target", account_id=str(sibling.account_id))
            saved_sid = list(user.cookies.jar)
            key = self.ok(
                D.post(
                    user,
                    "/v1/api-keys",
                    json={
                        "label": "ARP07 live policy",
                        "scopes": ["api.read", "api.write"],
                        "expires_in_days": 1,
                    },
                ),
                201,
            )["secret"]
            edit2 = copy.deepcopy(edit)
            edit2.update(
                expected_account_version=receipt["entitlement_version"],
                expected_profile_version=1,
                idempotency_key=uuid4().hex,
            )
            edit2["policy"]["limits"]["max_dataset_rows"] = 2
            self.prepare(admin, edit2)
            self.assertEqual(D.me(user)["capabilities"]["max_dataset_rows"], 50000)
            renewal = issue | dict(
                expected_account_version=receipt["entitlement_version"],
                expected_profile_version=2,
                expected_access_version=1,
                expected_current_period_id=receipt["period_id"],
                idempotency_key=uuid4().hex,
                credit={"micro_cu": 0},
            )
            self.ok(self.post(admin, renewal))
            for cookie in saved_sid:
                user.cookies.jar.set_cookie(cookie)
            self.assertEqual(
                user.get("/v1/auth/me", headers={"Origin": ORIGIN}).status_code, 401
            )
            self.assertEqual(D.me(other)["account_id"], str(sibling.account_id))
            D.login(user, "target", account_id=str(account.account_id))
            self.assertEqual(D.me(user)["capabilities"]["max_dataset_rows"], 2)
            self.assertEqual(self.raw_upload(user, 3).status_code, 402)
            # A pre-existing key is revalidated against live policy, not cached caps.
            credential = APIKeyService(self.dep.store).verify(key)
            self.assertEqual(credential.account_id, str(account.account_id))
            user.cookies.clear()
            data = "date,value\n2020-01-01,1\n2020-01-02,2\n2020-01-03,3\n"
            denied = user.post(
                "/v1/public/upload",
                files={"file": ("limit.csv", data, "text/csv")},
                headers={"X-API-Key": key, "Origin": ORIGIN},
            )
            self.assertEqual(denied.status_code, 402, denied.text)
            self.assertFalse(
                [
                    r
                    for r in self.dep.rows("auth_analysis_claims")
                    if not r["run_id"].startswith("historical-fixture-")
                ]
            )

    def test_source_pause_after_claim_blocks_publication_and_keeps_hold(self):
        import operator
        from unittest.mock import Mock
        from apps.api.workers.process import run_bounded
        from apps.api.workers.authority import WorkerAuthority
        from apps.api.authentication.context import AuthHTTPException

        _, _, source, edit, issue = self.initialize()
        with self.dep.http() as admin, self.dep.http() as user:
            self.dep.admin_client(admin)
            self.issued(admin, edit, issue)
            D.login(user, "target")
            D.upload(user)
            accepted = self.queue_visual(user)
            job = next(
                r
                for r in self.dep.rows("auth_worker_jobs")
                if r["external_id"] == accepted["job_id"]
            )
            worker = WorkerAuthority(self.dep.store, self.dep.worker_key)
            claim = worker.claim(job["worker_id"])
            _, stopped = run_bounded(operator.add, (1, 1), timeout=5)
            proof = worker.seal_stop(claim, stopped)
            with self.dep.store.transaction() as tx:
                tx.connection.execute(
                    "UPDATE auth_admin_access_funding_sources SET status='paused',version=version+1 WHERE scope_id=%s",
                    (source["scope_id"],),
                )
            before = self.snapshot(
                (
                    "auth_reservations",
                    "auth_worker_jobs",
                    "auth_usage_postings",
                    "document_jobs",
                    "document_renditions",
                )
            )
            publisher = Mock()
            with self.assertRaises(AuthHTTPException) as denied:
                worker.publish(
                    claim, proof, publisher=publisher, result_digest="0" * 64
                )
            self.assertEqual(denied.exception.detail["code"], "funding_not_approved")
            publisher.assert_not_called()
            self.assertEqual(before, self.snapshot(before))

    def test_revoked_membership_refuses_policy_and_issue_without_repair(self):
        identity, account, _, edit, issue = self.initialize()
        with self.dep.store.transaction() as tx:
            a = tx.accounts.get(account.account_id)
            a = tx.accounts.update(
                a.account_id,
                expected_version=a.entitlement_version,
                account_type="multi",
                seats=2,
            )
            coowner = tx.identities.create()
            tx.accounts.add_member(
                a.account_id,
                coowner.subject_id,
                expected_version=a.entitlement_version,
                account_role="owner",
            )
            a = tx.accounts.get(a.account_id)
        for cmd in (edit, issue):
            cmd.update(
                expected_account_version=a.entitlement_version,
                expected_account_type="multi",
                acknowledge_multi_account_id=str(a.account_id),
            )
        with self.dep.http() as admin:
            self.dep.admin_client(admin)
            self.prepare(admin, edit)
            with self.dep.store.transaction() as tx:
                tx.accounts.update_member(
                    a.account_id,
                    identity.subject_id,
                    expected_version=a.entitlement_version,
                    status="revoked",
                )
                a = tx.accounts.get(a.account_id)
            for cmd in (edit, issue):
                cmd["expected_account_version"] = a.entitlement_version
            before = self.snapshot()
            edit2 = edit | dict(expected_profile_version=1, idempotency_key=uuid4().hex)
            self.denied(self.post(admin, edit2), "membership_revoked", 403)
            self.denied(self.post(admin, issue), "membership_revoked", 403)
            self.assertEqual(before, self.snapshot())

    def test_inactive_identity_refuses_policy_and_issue_without_repair(self):
        identity, _, _, edit, issue = self.initialize()
        with self.dep.http() as admin:
            self.dep.admin_client(admin)
            self.prepare(admin, edit)
            with self.dep.store.transaction() as tx:
                u = tx.identities.set_status(
                    identity.subject_id,
                    "suspended",
                    expected_version=identity.subject_version,
                )
            for cmd in (edit, issue):
                cmd["expected_subject_version"] = u.subject_version
            before = self.snapshot()
            self.denied(
                self.post(
                    admin,
                    edit
                    | dict(expected_profile_version=1, idempotency_key=uuid4().hex),
                ),
                "access_identity_inactive",
                403,
            )
            self.denied(self.post(admin, issue), "access_identity_inactive", 403)
            self.assertEqual(before, self.snapshot())

    def test_eight_uncertain_workers_and_holds_block_renewal_without_release(self):
        from apps.api.billing.policy import BudgetPolicy
        from apps.api.workers.authority import WorkerAuthority

        _, account, source, edit, issue = self.initialize()
        edit["policy"]["concurrency"] = issue["envelope"]["concurrency"] = 8
        expected = next(
            b for b in issue["funding"]["budgets"] if b["metric"] == "concurrency"
        )
        changed = BudgetPolicy(self.dep.store).set_budget(
            source["scope_id"],
            "concurrency",
            expected_version=expected["version"],
            limit_units=8,
            reason="ARP07 fixture eight slots",
        )
        expected["version"] = changed["version"]
        with self.dep.http() as admin, self.dep.http() as user:
            self.dep.admin_client(admin)
            first = self.issued(admin, edit, issue)
            D.login(user, "target")
            worker = WorkerAuthority(self.dep.store, self.dep.worker_key)
            for _ in range(8):
                D.upload(user)
                accepted = self.queue_visual(user)
                row = next(
                    r
                    for r in self.dep.rows("auth_worker_jobs")
                    if r["external_id"] == accepted["job_id"]
                )
                claim = worker.claim(row["worker_id"])
                worker.uncertain(row["worker_id"], expected_fence=claim.fence)
            self.assertEqual(
                len(
                    [
                        r
                        for r in self.dep.rows("auth_worker_jobs")
                        if r["state"] == "uncertain"
                    ]
                ),
                8,
            )
            root = next(
                r
                for r in self.dep.rows("auth_resource_budgets")
                if r["scope_id"] == account.account_id and r["metric"] == "concurrency"
            )
            self.assertEqual(root["reserved"], 8)
            before = self.snapshot()
            renewal = issue | dict(
                expected_account_version=first["entitlement_version"],
                expected_access_version=1,
                expected_current_period_id=first["period_id"],
                idempotency_key=uuid4().hex,
            )
            self.denied(self.post(admin, renewal), "access_transition_busy", 409)
            self.assertEqual(before, self.snapshot())
