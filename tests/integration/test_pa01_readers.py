"""PA-01 native PostgreSQL: no-touch user reading contracts on real authority
data, real wallet/budget rows and real research_runs storage.

Authorization is the existing synthetic AUTH fixture chain (PA-00 precedent);
claims/SQL are never stubbed. Own/foreign Account boundaries, micro-CU
precision, session no-touch, bounded keyset paging and absence of side effects
are all observed, not assumed. DSN is disposable; missing DSN is not a PASS.
"""
import os
import unittest
from datetime import timedelta
from uuid import uuid4

from fastapi import HTTPException

from apps.api.authentication.sessions import token_digest
from apps.api.personal_account import contracts as pc
from apps.api.personal_account.readers import PersonalAccountReadService
from apps.api.research_runs import RUN_STATUSES, PostgresResearchRunStore, ResearchRun
from tests.integration import test_auth15_demo as demo_fixture
from tests.integration import test_auth24_wallet as wallet_previous
from tests.integration.test_auth04_sessions import ORIGIN

DSN = os.environ.get("CISSTAT_AUTH_TEST_DSN")
HUGE_MICRO_CU = 9_500_000_000_000_000  # > 2**53-1


def denial(work):
    try:
        work()
    except HTTPException as exc:
        return exc.status_code, exc.detail.get("code") if isinstance(exc.detail, dict) else None
    return None, None


def row_map(rows, key):
    return {str(row[key]): row for row in rows}


@unittest.skipUnless(DSN, "Mandatory PA-01 runner requires disposable PostgreSQL")
class Pa01Fixture(wallet_previous.WalletReadFixture):
    """Paid MULTI starter account, wallet, team; runs store on the same DSN."""

    def setUp(self):
        super().setUp()
        self.run_store = PostgresResearchRunStore(DSN)
        self.reader = PersonalAccountReadService(
            self.store, run_store=self.run_store, clock=lambda: self.now
        )
        # Storage warm-up happens here, outside the observed no-DDL window.
        self.run_store.get_run("pa01-warm-up")
        self.member_token = self.make_member()
        # The cycle's included lot exists only when issued (AUTH-24 precedent).
        self.issue_included()

    def seed_run(
        self,
        *,
        account=None,
        status="active",
        minutes_ago=0,
        session_id="pa01-analysis-1",
        suffix="",
        legacy=False,
    ):
        acc = account if account is not None else self.account
        moment = self.now - timedelta(minutes=minutes_ago)
        # Unique per test instance: the runs store lives in the shared public
        # schema of the disposable cluster across fixture instances.
        run_id = f"pa01-{uuid4().hex[:10]}-{minutes_ago:05d}-{suffix or 'base'}"
        run = ResearchRun(
            run_id=run_id,
            session_id=session_id,
            dataset_name=f"synthetic-{suffix or 'base'}.csv",
            target_column="value",
            created_at=moment.isoformat(),
            last_active_at=moment.isoformat(),
            status=status,
            owner_subject=str(self.owner.subject_id),
            tenant_id=str(acc.tenant_id),
            ownership=None if legacy else "bound",
            owner_account_id=None if legacy else str(acc.account_id),
            ownership_version=0 if legacy else 1,
        )
        self.run_store.upsert_run(run)
        return run

    def snapshot(self, *tables):
        with self.store.transaction(readonly=True) as tx:
            return {
                name: tx.connection.execute(f"SELECT * FROM {name}").fetchall()
                for name in tables
            }

    def schema_objects(self):
        with self.store.transaction(readonly=True) as tx:
            return tx.connection.execute(
                "SELECT count(*) AS n FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
                "WHERE n.nspname IN (%s,'public') AND c.relkind IN ('r','v','i','S')",
                (self.store.schema,),
            ).fetchone()["n"]

    @staticmethod
    def cu_row(view):
        return next(r for r in view["resources"] if r["metric"] == "compute_budget_cu")

    @staticmethod
    def metric(view, name):
        return next(r for r in view["resources"] if r["metric"] == name)


class OverviewTests(Pa01Fixture):
    def session_row_for(self, token):
        digest = token_digest(token)
        return next(
            r for r in self.rows("auth_sessions") if r["token_hash"] == digest
        )

    def other_pass(self):
        from tests.integration.test_auth04_sessions import PASS

        return PASS

    def runs_rows(self):
        # The runs store lives in the shared public schema, not the auth schema.
        import psycopg

        with psycopg.connect(DSN, autocommit=True) as c:
            return c.execute("SELECT * FROM public.research_runs").fetchall()

    def test_overview_wire_no_touch_and_real_numbers(self):
        before = self.snapshot("auth_sessions", "auth_wallet_lots", "auth_resource_budgets")
        session_row = self.session_row_for(self.token)
        view = self.reader.overview(self.token, ORIGIN)
        after = self.snapshot("auth_sessions", "auth_wallet_lots", "auth_resource_budgets")
        self.assertEqual(before, after)

        self.assertEqual(view["schema_version"], pc.OVERVIEW_SCHEMA_VERSION)
        self.assertEqual(view["context"]["account_id"], str(self.account.account_id))
        self.assertEqual(view["context"]["account_type"], "multi")
        self.assertEqual(view["context"]["plan"], "starter")
        self.assertEqual(view["context"]["membership_role"], "owner")
        self.assertEqual(view["context"]["tenant_id"], str(self.account.tenant_id))
        self.assertEqual(view["session"]["session_id"], str(session_row["session_id"]))
        self.assertEqual(
            view["session"]["idle_expires_at"], session_row["idle_expires_at"].isoformat()
        )
        self.assertEqual(view["session"]["timing_kind"], "personal")

        cu = self.cu_row(view)
        self.assertEqual(cu["issued"]["state"], "finite")
        self.assertEqual(
            int(pc.parse_decimal_string(cu["issued"]["value"])),
            sum(int(lot["issued"]) for lot in before["auth_wallet_lots"]),
        )
        self.assertEqual(
            int(pc.parse_decimal_string(cu["available"]["value"])),
            sum(int(lot["available"]) for lot in before["auth_wallet_lots"]),
        )
        self.assertIn("Включено по подписке", cu["source_labels"])

        analyses = self.metric(view, "researches")
        self.assertEqual(analyses["issued"]["state"], "unlimited")
        self.assertEqual(analyses["used"]["value"], 0)
        self.assertEqual(analyses["available"]["state"], "unlimited")

        api = self.metric(view, "api_calls_month")
        self.assertEqual(api["issued"]["value"], 1000)  # starter plan quota
        self.assertEqual(api["available"]["value"], 1000)
        self.assertTrue(api["period"].startswith("month:"))

        concurrency = self.metric(view, "concurrent_computations")
        self.assertEqual(concurrency["issued"]["value"], 4)  # AUTH21 budget
        self.assertEqual(concurrency["available"]["value"], 4)

        rows_limit = self.metric(view, "dataset_rows")
        self.assertEqual(rows_limit["issued"]["value"], 50000)
        self.assertEqual(rows_limit["used"]["reason"], "current_dataset_unknown")
        self.assertEqual(rows_limit["available"]["reason"], "per_dataset_limit")

        file_bytes = self.metric(view, "dataset_file_bytes")
        self.assertEqual(file_bytes["issued"]["value"], "4194304")
        self.assertEqual(file_bytes["enforcement"], "client_channel")

        seats = self.metric(view, "team_seats")
        self.assertEqual(seats["issued"]["value"], 2)
        self.assertEqual(seats["used"]["value"], 2)  # owner + accepted member

        self.assertEqual(view["state"]["account_active"], True)
        self.assertEqual(view["diagnostics"], {"errors": []})

    def test_overview_precision_beyond_js_safe_integer(self):
        # Widen the own CU ceiling first so the wallet, not the fixture's
        # 2**40 budget, is the binding level; then the full lot sum must be
        # carried exactly as a decimal string.
        cu_row = next(
            r
            for r in self.rows("auth_resource_budgets")
            if r["metric"] == "cu"
            and r["period"] == "lifetime"
            and str(r["scope_id"]) == str(self.account.account_id)
        )
        self.policy.set_budget(
            self.account.account_id,
            "cu",
            limit_units=2**60,
            expected_version=int(cu_row["version"]),
            reason="PA-01 precision ceiling",
        )
        self.wallet.issue_promotional(
            self.account.account_id,
            HUGE_MICRO_CU,
            origin_ref="pa01-precision",
            expires_at=None,
            reason="PA-01 precision lot",
        )
        view = self.reader.overview(self.token, ORIGIN)
        cu = self.cu_row(view)
        total = sum(int(lot["available"]) for lot in self.rows("auth_wallet_lots"))
        self.assertGreater(total, 2**53 - 1)
        self.assertEqual(int(pc.parse_decimal_string(cu["available"]["value"])), total)
        self.assertIsInstance(cu["available"]["value"], str)

    def test_overview_member_projection_hides_owner_and_shared_detail(self):
        owner_view = self.reader.overview(self.token, ORIGIN)
        member_view = self.reader.overview(self.member_token, ORIGIN)
        owner_cu = self.cu_row(owner_view)
        member_cu = self.cu_row(member_view)
        self.assertIn("Включено по подписке", owner_cu["source_labels"])
        self.assertEqual(member_cu["source_labels"], [])
        self.assertEqual(
            member_cu["available"]["value"], owner_cu["available"]["value"]
        )
        member_json = __import__("json").dumps(member_view, ensure_ascii=False)
        for leaked in ("lot_id", "origin_order", "origin_ref", "locked_reason",
                       "limit_units", "sponsor", "wallet_id"):
            self.assertNotIn(leaked, member_json)

    def test_overview_denies_expired_account_with_reason(self):
        self.set_plan_expiry(days=-1)
        status, code = denial(lambda: self.reader.overview(self.token, ORIGIN))
        self.assertEqual((status, code), (403, "account_expired"))

    def test_overview_denies_foreign_origin_and_keeps_session(self):
        before = self.snapshot("auth_sessions")
        status, code = denial(
            lambda: self.reader.overview(self.token, "https://evil.example")
        )
        self.assertEqual((status, code), (401, "invalid_credential"))
        self.assertEqual(before, self.snapshot("auth_sessions"))

    def test_overview_is_no_touch_exactly_to_idle_deadline(self):
        token = self.login().token
        row = self.session_row_for(token)
        deadline = row["idle_expires_at"]
        self.now = deadline
        status, code = denial(lambda: self.reader.overview(token, ORIGIN))
        self.assertEqual((status, code), (401, "invalid_credential"))
        untouched = next(
            r for r in self.rows("auth_sessions") if r["token_hash"] == row["token_hash"]
        )
        self.assertEqual(untouched["last_seen_at"], row["last_seen_at"])
        self.assertEqual(untouched["idle_expires_at"], row["idle_expires_at"])

    def test_overview_reads_foreign_account_for_its_own_owner(self):
        # bob's own MONO starter account; the team select revoked his earlier
        # session, so a fresh login of the same password identity is used.
        fresh = self.service.login(
            "bob17", self.other_pass(), self.other_account.account_id, origin=ORIGIN
        )
        view = self.reader.overview(fresh.token, ORIGIN)
        self.assertEqual(view["context"]["account_id"], str(self.other_account.account_id))
        self.assertEqual(view["context"]["membership_role"], "owner")
        self.assertEqual(view["context"]["account_type"], "mono")

    def test_repeated_reads_leave_no_side_effects_or_ddl(self):
        self.seed_run(minutes_ago=1)
        self.seed_run(minutes_ago=2, status="completed")
        self.reader.overview(self.token, ORIGIN)
        self.reader.runs(self.token, ORIGIN)
        before = self.snapshot(
            "auth_sessions",
            "auth_wallet_lots",
            "auth_resource_budgets",
            "auth_reservations",
            "auth_analysis_claims",
            "auth_memberships",
        )
        objects_before = self.schema_objects()
        for _ in range(2):
            self.reader.overview(self.token, ORIGIN)
            self.reader.runs(self.token, ORIGIN, status="active")
        self.assertEqual(before, self.snapshot(*before))
        self.assertEqual(objects_before, self.schema_objects())
        self.assertEqual(len(self.runs_rows()), 2)


class RunsTests(Pa01Fixture):
    def setUp(self):
        super().setUp()
        self.foreign = self.other_account  # bob's own MONO account
        self.runs = [
            self.seed_run(minutes_ago=1, suffix="old-active"),
            self.seed_run(minutes_ago=2, suffix="old-paused", status="paused"),
            self.seed_run(minutes_ago=3, suffix="old-done", status="completed"),
            self.seed_run(minutes_ago=4, suffix="older", status="abandoned"),
        ]
        self.foreign_run = self.seed_run(
            account=self.foreign, minutes_ago=1, suffix="foreign"
        )
        self.legacy_run = self.seed_run(minutes_ago=0, suffix="legacy", legacy=True)

    def fill(self, count):
        for index in range(count):
            self.seed_run(minutes_ago=10 + index, suffix=f"fill-{index}")

    def runs_rows(self):
        # The runs store lives in the shared public schema, not the auth schema.
        import psycopg
        from psycopg.rows import dict_row

        with psycopg.connect(DSN, autocommit=True, row_factory=dict_row) as c:
            return c.execute("SELECT * FROM public.research_runs").fetchall()

    def test_runs_lists_own_account_history_only(self):
        view = self.reader.runs(self.token, ORIGIN)
        self.assertEqual(view["schema_version"], pc.RUNS_SCHEMA_VERSION)
        self.assertEqual(view["history_mode"], "saved_history")
        ids = [row["run_id"] for row in view["rows"]]
        self.assertIn(self.runs[0].run_id, ids)
        self.assertNotIn(self.foreign_run.run_id, ids)
        self.assertNotIn(self.legacy_run.run_id, ids)
        self.assertIsNone(view["next_cursor"])
        row = view["rows"][0]
        self.assertEqual(row["dataset_name"], self.runs[0].dataset_name)
        self.assertEqual(row["author"], str(self.owner.subject_id))
        actions = {a["action"]: a for a in row["availability"]}
        self.assertEqual(actions["open"]["state"], "unknown")
        self.assertIn("session_pointer_unknown", actions["open"]["reasons"])
        self.assertEqual(actions["restore"]["state"], "unknown")
        self.assertIn("source_state_unknown", actions["restore"]["reasons"])
        completed = next(
            r
            for r in view["rows"]
            if r["run_id"] == self.runs[2].run_id
        )
        by_action = {a["action"]: a for a in completed["availability"]}
        self.assertEqual(by_action["restore"]["state"], "blocked")
        self.assertIn("run_completed", by_action["restore"]["reasons"])

    def test_runs_member_reads_shared_account_history(self):
        view = self.reader.runs(self.member_token, ORIGIN)
        ids = [row["run_id"] for row in view["rows"]]
        self.assertIn(self.runs[0].run_id, ids)
        self.assertNotIn(self.foreign_run.run_id, ids)

    def test_runs_keyset_pagination_20_then_rest(self):
        self.fill(25)
        total_own = len(
            [
                r
                for r in self.runs_rows()
                if r["owner_account_id"] is not None
                and str(r["owner_account_id"]) == str(self.account.account_id)
            ]
        )
        page1 = self.reader.runs(self.token, ORIGIN, limit=20)
        self.assertEqual(len(page1["rows"]), 20)
        self.assertIsNotNone(page1["next_cursor"])
        page2 = self.reader.runs(self.token, ORIGIN, limit=20, cursor=page1["next_cursor"])
        ids1 = [r["run_id"] for r in page1["rows"]]
        ids2 = [r["run_id"] for r in page2["rows"]]
        self.assertEqual(len(ids2), total_own - 20)
        self.assertFalse(set(ids1) & set(ids2))
        order = [r["last_active_at"] for r in page1["rows"]]
        self.assertEqual(order, sorted(order, reverse=True))
        self.assertIsNone(page2["next_cursor"])
        one_page = self.reader.runs(self.token, ORIGIN, limit=50)
        self.assertEqual(len(one_page["rows"]), total_own)
        self.assertEqual(set(one["run_id"] for one in one_page["rows"]), set(ids1) | set(ids2))
        self.assertIsNone(one_page["next_cursor"])
        status, code = denial(lambda: self.reader.runs(self.token, ORIGIN, limit=51))
        self.assertEqual((status, code), (404, "invalid_request"))

    def test_runs_cursor_is_bound_to_account_tenant_and_filter(self):
        page1 = self.reader.runs(self.token, ORIGIN, limit=2)
        cursor = page1["next_cursor"]
        status, code = denial(
            lambda: self.reader.runs(self.token, ORIGIN, limit=2, cursor=cursor, status="active")
        )
        self.assertEqual((status, code), (404, "invalid_request"))
        foreign_cursor = pc.encode_cursor(
            account_id=str(self.foreign.account_id),
            tenant_id=str(self.foreign.tenant_id),
            status=None,
            last_active_at="2026-12-01T00:00:00+00:00",
            run_id=self.foreign_run.run_id,
        )
        status, code = denial(
            lambda: self.reader.runs(self.token, ORIGIN, limit=2, cursor=foreign_cursor)
        )
        self.assertEqual((status, code), (404, "invalid_request"))
        status, code = denial(lambda: self.reader.runs(self.token, ORIGIN, cursor="junk"))
        self.assertEqual((status, code), (404, "invalid_request"))
        self.assertEqual(
            {run["status"] for run in self.runs_rows()} <= set(RUN_STATUSES),
            True,
        )

    def test_runs_status_filter_is_server_side(self):
        view = self.reader.runs(self.token, ORIGIN, status="completed")
        self.assertEqual(view["filters"], {"status": "completed"})
        self.assertEqual(
            [r["run_id"] for r in view["rows"]], [self.runs[2].run_id]
        )
        self.assertTrue(
            all(
                str(run["run_id"]) == self.runs[2].run_id
                for run in self.runs_rows()
                if run["status"] == "completed"
                and str(run["owner_account_id"]) == str(self.account.account_id)
            )
        )

    def test_runs_no_touch_and_stable_order(self):
        before = self.snapshot("auth_sessions")
        first = self.reader.runs(self.token, ORIGIN, limit=50)
        second = self.reader.runs(self.token, ORIGIN, limit=50)
        self.assertEqual(before, self.snapshot("auth_sessions"))
        self.assertEqual(
            [r["run_id"] for r in first["rows"]], [r["run_id"] for r in second["rows"]]
        )


@unittest.skipUnless(DSN, "Mandatory PA-01 runner requires disposable PostgreSQL")
class DemoRunsTests(demo_fixture.CampaignSQLTests):
    """Demo session: current-session-only history, no cross-session bypass."""

    def setUp(self):
        super().setUp()
        self.reader = PersonalAccountReadService(
            self.store, run_store=PostgresResearchRunStore(DSN), clock=lambda: self.now
        )
        self.run_store = self.reader._run_store
        self.run_store.get_run("pa01-demo-warm-up")
        issued, _ = self.enter()
        self.token = issued.token
        grant = self.rows("auth_demo_grants")[0]
        self.demo_account_id = str(grant["account_id"])
        account = next(
            r for r in self.rows("auth_accounts") if str(r["account_id"]) == self.demo_account_id
        )
        self.demo_tenant_id = str(account["tenant_id"])

    def seed_demo_run(self, session_id="pa01-demo-browser", status="active"):
        run = ResearchRun(
            run_id=f"pa01-demo-{uuid4().hex[:8]}",
            session_id=session_id,
            dataset_name="demo-run.csv",
            target_column="value",
            created_at=self.now.isoformat(),
            last_active_at=self.now.isoformat(),
            status=status,
            owner_subject="demo-participant-pseudonym",
            tenant_id=self.demo_tenant_id,
            ownership="bound",
            owner_account_id=self.demo_account_id,
            ownership_version=1,
        )
        self.run_store.upsert_run(run)
        return run

    def test_demo_without_pointer_honests_current_session_only(self):
        self.seed_demo_run()
        view = self.reader.runs(self.token, ORIGIN)
        self.assertEqual(view["history_mode"], "current_session_only")
        self.assertEqual(view["rows"], [])
        self.assertIn("history_not_included", view["notice"])
        self.assertIsNone(view["next_cursor"])

    def test_demo_current_session_rows_block_cross_session_restore(self):
        run = self.seed_demo_run(session_id="pa01-demo-browser")
        view = self.reader.runs(self.token, ORIGIN, current_session_id="pa01-demo-browser")
        self.assertEqual(len(view["rows"]), 1)
        row = view["rows"][0]
        self.assertEqual(row["run_id"], run.run_id)
        actions = {a["action"]: a for a in row["availability"]}
        self.assertEqual(actions["open"]["state"], "allowed")
        self.assertEqual(actions["restore"]["state"], "blocked")
        self.assertIn("history_not_included", actions["restore"]["reasons"])
        self.assertEqual(actions["view"]["state"], "allowed")


if __name__ == "__main__":
    unittest.main()
