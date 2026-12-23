"""PA-01 user reading contracts: pure wire/semantics/privacy unit tests.

Covers spec_personal_account.md §12 (DTO overview/runs), §6.3 (precision and
value states), §6.3/§11.2 (reason catalog and availability), §11.1 (bounded
account-scoped paging). No database: native cases live in
tests/integration/test_pa01_readers.py.
"""
import base64
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi import HTTPException

from apps.api.personal_account import contracts as pc


RUN = {
    "run_id": "r-" + "a" * 8,
    "session_id": "s-1",
    "dataset_name": "synthetic.csv",
    "target_column": "value",
    "created_at": "2026-12-21T10:00:00+00:00",
    "last_active_at": "2026-12-21T11:00:00+00:00",
    "status": "active",
    "owner_subject": "psx-42",
    "owner_account_id": None,
    "tenant_id": None,
}


def _finite(value):
    return {"state": "finite", "value": value, "reason": None}


def _mv(state, value=None, reason=None):
    return {"state": state, "value": value, "reason": reason}


class PrecisionTests(unittest.TestCase):
    def test_decimal_strings_survive_beyond_js_safe_integer(self):
        big = 9_500_000_000_000_000  # > 2**53-1
        self.assertGreater(big, 2**53 - 1)
        text = pc.decimal_string(big)
        self.assertIsInstance(text, str)
        self.assertEqual(pc.parse_decimal_string(text), big)
        with self.assertRaises((ValueError, TypeError)):
            pc.decimal_string(1.5)
        with self.assertRaises((ValueError, TypeError)):
            pc.decimal_string(True)
        with self.assertRaises((ValueError, TypeError)):
            pc.parse_decimal_string("12.0")

    def test_micro_cu_display_never_rounds_positive_remainder_to_zero(self):
        self.assertEqual(pc.cu_display("1"), "0.000001")
        self.assertEqual(pc.cu_display("999999"), "0.999999")
        self.assertEqual(pc.cu_display("1000000"), "1")
        self.assertEqual(pc.cu_display("1500000"), "1.5")
        self.assertEqual(pc.cu_display("0"), "0")
        self.assertEqual(
            pc.cu_display(pc.decimal_string(2**53 + 7)),
            "9007199254.740999",
        )


class ValueStateAndReasonTests(unittest.TestCase):
    def test_metric_value_states_are_closed(self):
        self.assertEqual(
            pc.VALUE_STATES,
            ("finite", "unlimited", "not_applicable", "not_configured", "unavailable"),
        )
        for state in pc.VALUE_STATES:
            pc.metric_value(state, 5 if state == "finite" else None)
        with self.assertRaises(ValueError):
            pc.metric_value("infinite")
        # null without state never means «безлимит»
        with self.assertRaises(ValueError):
            pc.metric_value("unlimited", 3)
        with self.assertRaises(ValueError):
            pc.metric_value("finite")

    def test_reason_catalog_is_closed_and_core_codes_present(self):
        required = {
            "account_expired",
            "wallet_required",
            "wallet_locked",
            "budget_not_configured",
            "provisioning_missing",
            "source_unavailable",
            "limited_by_shared_resource",
            "api_not_included",
            "history_not_included",
            "run_completed",
            "session_pointer_unknown",
            "source_state_unknown",
            "current_dataset_unknown",
            "per_dataset_limit",
            "per_file_limit",
            "campaign_inactive",
            "demo_expired",
            "unknown",
        }
        self.assertTrue(required <= set(pc.REASON_CODES))
        with self.assertRaises(ValueError):
            pc.metric_value("unavailable", reason="raw_sql_error")
        self.assertNotIn("password", " ".join(pc.REASON_CODES.values()).lower())

    def test_source_labels_are_the_spec_allowlist(self):
        for label in (
            "Индивидуальный период доступа",
            "Личный пробный период",
            "Демо-кампания",
            "Ресурсы команды",
            "Включено по подписке",
            "Купленный пакет CU",
            "Промо",
            "Ограничение загрузки в веб-интерфейсе",
        ):
            self.assertIn(label, pc.SAFE_SOURCE_LABELS)
        self.assertIn("Тариф Стартовый", pc.plan_source_label("starter"))
        self.assertNotIn("Наружный произвольный текст", pc.SAFE_SOURCE_LABELS)

    def test_metric_row_shape_is_validated(self):
        row = pc.metric_row(
            "compute_budget_cu",
            unit="micro_cu",
            accounting="wallet_and_budget_scopes",
            issued=_mv("finite", "1000000"),
            used=_mv("finite", "250000"),
            available=_mv("finite", "750000"),
            source_labels=("Купленный пакет CU",),
        )
        self.assertEqual(row["metric"], "compute_budget_cu")
        with self.assertRaises(ValueError):
            pc.metric_row(
                "unknown_metric",
                unit="micro_cu",
                accounting="wallet_and_budget_scopes",
                issued=_mv("finite", "1"),
                used=_mv("unlimited"),
                available=_mv("unlimited"),
            )
        with self.assertRaises(ValueError):
            pc.metric_row(
                "compute_budget_cu",
                unit="micro_cu",
                accounting="wallet_and_budget_scopes",
                issued=_mv("finite", "1"),
                used=_mv("unlimited"),
                available=_mv("unlimited"),
                source_labels=("Свой текст",),
            )


class CuRowTests(unittest.TestCase):
    BASE_WALLET = {
        "issued": 2_000_000,
        "available": 1_000_000,
        "reserved": 300_000,
        "spent": 700_000,
        "next_expiry": "2026-12-31T00:00:00+00:00",
    }

    def test_effective_available_is_minimum_of_levels_and_precision_is_exact(self):
        row = pc.cu_row(
            wallet=self.BASE_WALLET,
            budget_levels=[
                {"kind": "own", "label": None, "limit_units": None, "reserved": 0, "spent": 0},
                {"kind": "shared", "label": "Ресурсы команды", "limit_units": 1_500_000,
                 "reserved": 100_000, "spent": 300_000},
            ],
            is_owner=True,
        )
        # wallet available 1_000_000 is the binding level (shared remainder
        # 1_100_000 is looser): effective is the minimum, never a sum.
        self.assertEqual(row["available"]["state"], "finite")
        self.assertEqual(row["available"]["value"], "1000000")
        self.assertIsNone(row["bottleneck"])
        self.assertEqual(row["issued"]["value"], "2000000")
        self.assertEqual(row["used"]["value"], "700000")
        self.assertEqual(row["reserved"]["value"], "300000")
        self.assertEqual(row["expires_at"], self.BASE_WALLET["next_expiry"])
        self.assertIn("Ресурсы команды", row["source_labels"])

    def test_parent_budget_is_ceiling_not_addition_and_labeled(self):
        row = pc.cu_row(
            wallet=self.BASE_WALLET,
            budget_levels=[
                {"kind": "own", "label": None, "limit_units": None, "reserved": 0, "spent": 0},
                {"kind": "shared", "label": "Ресурсы команды", "limit_units": 800_000,
                 "reserved": 0, "spent": 300_000},
            ],
            is_owner=True,
        )
        # own remainder 1_000_000 beats shared 500_000: available is 500_000, not 1_800_000
        self.assertEqual(row["available"]["value"], "500000")
        self.assertEqual(row["bottleneck"]["level"], "shared")
        self.assertEqual(row["bottleneck"]["reason"], "limited_by_shared_resource")
        self.assertIn("Ресурсы команды", row["source_labels"])

    def test_member_sees_effective_remainder_only_no_shared_numbers(self):
        row = pc.cu_row(
            wallet=self.BASE_WALLET,
            budget_levels=[
                {"kind": "own", "label": None, "limit_units": None, "reserved": 0, "spent": 0},
                {"kind": "shared", "label": "Ресурсы команды", "limit_units": 999_000,
                 "reserved": 111_000, "spent": 222_000},
            ],
            is_owner=False,
        )
        # shared remainder 999000-111000-222000 = 666000 binds
        self.assertEqual(row["available"]["value"], "666000")
        self.assertEqual(row["source_labels"], ())
        self.assertEqual(row["bottleneck"]["reason"], "limited_by_shared_resource")
        flat = json.dumps(row, ensure_ascii=False)
        for leaked in ("999000", "111000", "222000", "limit_units", "order", "lot"):
            self.assertNotIn(leaked, flat)

    def test_missing_wallet_and_budget_is_not_configured_not_zero(self):
        row = pc.cu_row(wallet=None, budget_levels=[], is_owner=True)
        self.assertEqual(row["available"]["state"], "not_configured")
        self.assertEqual(row["available"]["reason"], "provisioning_missing")
        self.assertEqual(row["issued"]["state"], "not_configured")
        self.assertNotEqual(row["available"]["value"], "0")

    def test_wallet_without_cu_budget_reports_configuration_gap(self):
        row = pc.cu_row(
            wallet=self.BASE_WALLET,
            budget_levels=[],
            is_owner=True,
        )
        self.assertEqual(row["available"]["state"], "finite")
        self.assertEqual(row["available"]["value"], "1000000")
        self.assertEqual(row["bottleneck"]["reason"], "budget_not_configured")


class CounterRowTests(unittest.TestCase):
    def test_analysis_counter_finite_unlimited_and_unmeasured(self):
        finite = pc.analyses_row(limit=10, spent=3, levels=[])
        self.assertEqual(finite["issued"]["value"], 10)
        self.assertEqual(finite["used"]["value"], 3)
        self.assertEqual(finite["available"]["value"], 7)
        unlimited = pc.analyses_row(limit=None, spent=3, levels=[])
        self.assertEqual(unlimited["issued"]["state"], "unlimited")
        self.assertEqual(unlimited["available"]["state"], "unlimited")

    def test_analysis_chain_minimum_is_effective(self):
        row = pc.analyses_row(
            limit=10, spent=3,
            levels=[{"kind": "shared", "limit_units": 4, "reserved": 0, "spent": 2}],
        )
        self.assertEqual(row["available"]["value"], 2)
        self.assertEqual(row["bottleneck"]["reason"], "limited_by_shared_resource")

    def test_api_row_disabled_is_not_included_not_zero_quota(self):
        row = pc.api_row(can_use_api=False, limit=0, spent=0, month="2026-12")
        self.assertEqual(row["available"]["state"], "not_applicable")
        self.assertEqual(row["available"]["reason"], "api_not_included")
        self.assertIsNone(row["available"]["value"])
        enabled = pc.api_row(can_use_api=True, limit=1000, spent=40, month="2026-12")
        self.assertEqual(enabled["issued"]["value"], 1000)
        self.assertEqual(enabled["used"]["value"], 40)
        self.assertEqual(enabled["available"]["value"], 960)
        self.assertEqual(enabled["period"], "month:2026-12")

    def test_concurrency_states(self):
        missing = pc.concurrency_row(limit_units=None, reserved=0, proven_unlimited=False)
        self.assertEqual(missing["issued"]["state"], "unavailable")
        self.assertEqual(missing["issued"]["reason"], "budget_not_configured")
        internal = pc.concurrency_row(limit_units=None, reserved=1, proven_unlimited=True)
        self.assertEqual(internal["issued"]["state"], "unlimited")
        finite = pc.concurrency_row(limit_units=3, reserved=2, proven_unlimited=False)
        self.assertEqual(finite["used"]["value"], 2)
        self.assertEqual(finite["available"]["value"], 1)

    def test_per_dataset_rows_never_subtract_current_rows_from_quota(self):
        row = pc.dataset_rows_row(limit=50000, current_rows=None)
        self.assertEqual(row["issued"]["value"], 50000)
        self.assertEqual(row["used"]["state"], "unavailable")
        self.assertEqual(row["used"]["reason"], "current_dataset_unknown")
        self.assertEqual(row["available"]["state"], "not_applicable")
        self.assertEqual(row["available"]["reason"], "per_dataset_limit")

    def test_file_bytes_channel_limit_is_four_mib_not_proxy_ceiling(self):
        web = pc.file_bytes_row(limit=pc.WEB_UPLOAD_CHANNEL_BYTES,
                                enforcement="client_channel",
                                source_label="Ограничение загрузки в веб-интерфейсе")
        self.assertEqual(web["issued"]["value"], "4194304")
        self.assertEqual(web["enforcement"], "client_channel")
        demo = pc.file_bytes_row(limit=1_000_000, enforcement="server",
                                 source_label="Демо-кампания")
        self.assertEqual(demo["issued"]["value"], "1000000")
        self.assertEqual(demo["enforcement"], "server")

    def test_demo_row_minimum_of_participant_and_campaign(self):
        row = pc.demo_requests_row(
            participant_limit=200, participant_used=150,
            campaign_limit=180, campaign_used=10,
        )
        self.assertEqual(row["issued"]["value"], 200)
        self.assertEqual(row["used"]["value"], 150)
        # participant rest 50, campaign rest 170: participant binds
        self.assertEqual(row["available"]["value"], 50)
        self.assertIsNone(row["bottleneck"])
        self.assertIn("Демо-кампания", row["source_labels"])
        binding = pc.demo_requests_row(
            participant_limit=200, participant_used=150,
            campaign_limit=180, campaign_used=160,
        )
        self.assertEqual(binding["available"]["value"], 20)
        self.assertEqual(binding["bottleneck"]["reason"], "limited_by_shared_resource")

    def test_seats_row_multi_only(self):
        row = pc.seats_row(seats=5, active_members=3)
        self.assertEqual(row["issued"]["value"], 5)
        self.assertEqual(row["used"]["value"], 3)
        self.assertEqual(row["available"]["value"], 2)


class RunsRowAndCursorTests(unittest.TestCase):
    RUN = RUN

    def _view(self, **kwargs):
        base = dict(current_session_id=None, history_allowed=True)
        base.update(kwargs)
        return pc.runs_row(self.RUN, **base)

    def test_row_has_only_safe_fields(self):
        row = self._view()
        for key in ("run_id", "dataset_name", "target_column", "created_at",
                    "last_active_at", "status", "author"):
            self.assertIn(key, row)
        self.assertEqual(row["author"], "psx-42")
        flat = json.dumps(row, ensure_ascii=False)
        for leaked in ("email", "password", "token", "fingerprint", "session_id", "payload"):
            self.assertNotIn(leaked, flat)

    def test_availability_completed_run_blocks_restore(self):
        row = pc.runs_row({**self.RUN, "status": "completed"},
                          current_session_id=None, history_allowed=True)
        by_action = {a["action"]: a for a in row["availability"]}
        self.assertEqual(by_action["restore"]["state"], "blocked")
        self.assertIn("run_completed", by_action["restore"]["reasons"])
        self.assertEqual(by_action["view"]["state"], "allowed")

    def test_availability_demo_without_history_blocks_cross_session_actions(self):
        row = self._view(history_allowed=False)
        by_action = {a["action"]: a for a in row["availability"]}
        self.assertEqual(by_action["restore"]["state"], "blocked")
        self.assertIn("history_not_included", by_action["restore"]["reasons"])
        self.assertEqual(by_action["view"]["state"], "blocked")

    def test_availability_current_session_pointer_is_derivable(self):
        row = self._view(current_session_id="s-1")
        by_action = {a["action"]: a for a in row["availability"]}
        self.assertEqual(by_action["open"]["state"], "allowed")
        self.assertEqual(by_action["resume"]["state"], "unknown")
        row2 = self._view(current_session_id="s-other")
        by_action2 = {a["action"]: a for a in row2["availability"]}
        self.assertEqual(by_action2["open"]["state"], "unknown")
        self.assertIn("session_pointer_unknown", by_action2["open"]["reasons"])

    def test_availability_paused_current_session_allows_resume(self):
        row = pc.runs_row({**self.RUN, "status": "paused"},
                          current_session_id="s-1", history_allowed=True)
        by_action = {a["action"]: a for a in row["availability"]}
        self.assertEqual(by_action["resume"]["state"], "allowed")

    def test_cursor_round_trip_and_binding(self):
        cursor = pc.encode_cursor(
            account_id="0f0e0d0c-0000-4000-8000-000000000001",
            tenant_id="0f0e0d0c-0000-4000-8000-000000000002",
            status=None,
            last_active_at="2026-12-21T11:00:00+00:00",
            run_id="r-a",
        )
        decoded = pc.decode_cursor(
            cursor,
            account_id="0f0e0d0c-0000-4000-8000-000000000001",
            tenant_id="0f0e0d0c-0000-4000-8000-000000000002",
            status=None,
        )
        self.assertEqual(decoded, {
            "last_active_at": "2026-12-21T11:00:00+00:00",
            "run_id": "r-a",
        })

    def _expect_mismatch(self, cursor, **binding):
        with self.assertRaises(HTTPException) as caught:
            pc.decode_cursor(cursor, **binding)
        self.assertEqual(caught.exception.status_code, 404)
        self.assertEqual(caught.exception.detail["code"], "invalid_request")

    def test_cursor_tampering_and_filter_mismatch_are_safe_denials(self):
        cursor = pc.encode_cursor(
            account_id="0f0e0d0c-0000-4000-8000-000000000001",
            tenant_id="0f0e0d0c-0000-4000-8000-000000000002",
            status=None,
            last_active_at="2026-12-21T11:00:00+00:00",
            run_id="r-a",
        )
        self._expect_mismatch(cursor,
                              account_id="ffff0000-0000-4000-8000-000000000009",
                              tenant_id="0f0e0d0c-0000-4000-8000-000000000002",
                              status=None)
        self._expect_mismatch(cursor,
                              account_id="0f0e0d0c-0000-4000-8000-000000000001",
                              tenant_id="0f0e0d0c-0000-4000-8000-000000000002",
                              status="completed")
        raw = json.loads(base64.urlsafe_b64decode(cursor + "=="))
        raw["account_id"] = "ffff0000-0000-4000-8000-000000000009"
        forged = base64.urlsafe_b64encode(json.dumps(raw).encode()).decode().rstrip("=")
        self._expect_mismatch(forged,
                              account_id="0f0e0d0c-0000-4000-8000-000000000001",
                              tenant_id="0f0e0d0c-0000-4000-8000-000000000002",
                              status=None)
        self._expect_mismatch("not-a-cursor",
                              account_id="0f0e0d0c-0000-4000-8000-000000000001",
                              tenant_id="0f0e0d0c-0000-4000-8000-000000000002",
                              status=None)

    def test_page_limits_are_bounded_20_default_50_max(self):
        self.assertEqual(pc.page_limit(None), 20)
        self.assertEqual(pc.page_limit("35"), 35)
        self.assertEqual(pc.page_limit(50), 50)
        with self.assertRaises(ValueError):
            pc.page_limit(51)
        with self.assertRaises(ValueError):
            pc.page_limit(0)


class WireModelsTests(unittest.TestCase):
    RUN = RUN

    def _sample_overview(self):
        return {
            "schema_version": pc.OVERVIEW_SCHEMA_VERSION,
            "observed_at": "2026-12-23T10:00:00+00:00",
            "server_now": "2026-12-23T10:00:00+00:00",
            "context": {
                "subject_id": "0f0e0d0c-0000-4000-8000-00000000000a",
                "account_id": "0f0e0d0c-0000-4000-8000-000000000001",
                "tenant_id": "0f0e0d0c-0000-4000-8000-000000000002",
                "account_type": "mono",
                "plan": "starter",
                "membership_role": "owner",
                "entitlement_version": 1,
            },
            "access_origin": {
                "origin": "standard",
                "starts_at": None,
                "ends_at": None,
                "source_label": "Тариф Стартовый",
            },
            "state": {"account_active": True, "can_operate": True, "reasons": []},
            "session": {
                "session_id": "0f0e0d0c-0000-4000-8000-0000000000f1",
                "issued_at": "2026-12-23T09:00:00+00:00",
                "auth_time": "2026-12-23T09:00:00+00:00",
                "last_seen_at": "2026-12-23T09:30:00+00:00",
                "idle_expires_at": "2026-12-23T11:30:00+00:00",
                "absolute_expires_at": "2026-12-23T21:00:00+00:00",
                "timing_kind": "personal",
            },
            "capabilities": {
                "can_run_baseline_models": True,
                "can_tune_models": False,
                "can_train_custom_models": False,
                "can_save_history": True,
                "can_use_api": True,
                "can_upload_own_data": True,
                "watermark_exports": False,
                "restricted_stage_ids": [],
                "max_dataset_rows": None,
                "max_api_calls_per_month": 1000,
                "max_analyses_total": None,
            },
            "resources": [
                pc.metric_row(
                    "compute_budget_cu",
                    unit="micro_cu",
                    accounting="wallet_and_budget_scopes",
                    issued=_mv("finite", "1000000"),
                    used=_mv("finite", "0"),
                    available=_mv("finite", "1000000"),
                )
            ],
            "diagnostics": {"errors": []},
        }

    def test_overview_model_rejects_unknown_fields_and_bad_versions(self):
        model = pc.PersonalAccountOverview.model_validate(self._sample_overview())
        self.assertEqual(model.schema_version, pc.OVERVIEW_SCHEMA_VERSION)
        broken = self._sample_overview()
        broken["surprise"] = True
        with self.assertRaises(Exception):
            pc.PersonalAccountOverview.model_validate(broken)
        broken2 = self._sample_overview()
        broken2["schema_version"] = "personal_account.overview/2"
        with self.assertRaises(Exception):
            pc.PersonalAccountOverview.model_validate(broken2)

    def test_overview_session_block_never_carries_credentials(self):
        model = pc.PersonalAccountOverview.model_validate(self._sample_overview())
        flat = model.model_dump_json()
        for leaked in ("token", "cookie", "family", "secret", "password"):
            self.assertNotIn(leaked, flat.lower())

    def test_runs_model_validates_history_mode_and_pages(self):
        sample = {
            "schema_version": pc.RUNS_SCHEMA_VERSION,
            "observed_at": "2026-12-23T10:00:00+00:00",
            "server_now": "2026-12-23T10:00:00+00:00",
            "account_id": "0f0e0d0c-0000-4000-8000-000000000001",
            "tenant_id": "0f0e0d0c-0000-4000-8000-000000000002",
            "history_mode": "saved_history",
            "filters": {"status": None},
            "notice": [],
            "rows": [pc.runs_row(self.RUN, current_session_id=None, history_allowed=True)],
            "next_cursor": None,
        }
        model = pc.PersonalAccountRuns.model_validate(sample)
        self.assertEqual(model.rows[0].run_id, self.RUN["run_id"])
        broken = {**sample, "history_mode": "everything"}
        with self.assertRaises(Exception):
            pc.PersonalAccountRuns.model_validate(broken)
        broken2 = {**sample, "next_cursor": "tail"}
        broken2["rows"] = []
        # cursor without rows is inconsistent: reader never emits it
        with self.assertRaises(Exception):
            pc.PersonalAccountRuns.model_validate(broken2)

    def test_history_mode_and_access_origins_are_closed_enums(self):
        self.assertEqual(pc.HISTORY_MODES, ("saved_history", "current_session_only"))
        self.assertEqual(
            pc.ACCESS_ORIGINS,
            ("personal_trial", "personal_access_period", "campaign_demo", "standard"),
        )


class RunnerContractsTests(unittest.TestCase):
    """The strict PA-01 native runner keeps PA-00's safety contracts."""

    def test_missing_dsn_fails_before_loading_native_tests(self):
        from unittest.mock import patch
        from scripts.pa01 import verify_postgres as runner
        with patch.dict("os.environ", {}, clear=True), patch.object(
            runner, "build_suite"
        ) as build:
            self.assertEqual(runner.main([]), 2)
            build.assert_not_called()

    def test_existing_evidence_is_never_reused_or_overwritten(self):
        import tempfile
        from unittest.mock import patch
        from scripts.pa01 import verify_postgres as runner
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "old.json"
            out.write_text('{"passed": true}')
            with patch.dict(
                "os.environ", {"CISSTAT_AUTH_TEST_DSN": "unused-unit-placeholder"}
            ), patch.object(runner, "build_suite") as build:
                self.assertEqual(runner.main(["--out", str(out)]), 2)
                self.assertEqual(out.read_text(), '{"passed": true}')
                build.assert_not_called()

    def test_collection_drift_is_never_a_pass(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from scripts.pa01 import verify_postgres as runner
        broken = SimpleNamespace(
            wasSuccessful=lambda: True,
            testsRun=3,
            skipped=[],
            failures=[],
            errors=[],
            unexpectedSuccesses=[],
        )
        with patch.dict(
            "os.environ", {"CISSTAT_AUTH_TEST_DSN": "unused-unit-placeholder"}
        ), patch.object(
            runner,
            "build_suite",
            return_value=unittest.TestSuite(
                [unittest.FunctionTestCase(lambda: None)]
            ),
        ), patch.object(
            unittest, "TextTestRunner"
        ) as fake:
            fake.return_value.run.return_value = broken
            # collection (1 case) differs from the declared three classes' union
            with patch.object(runner, "EXPECTED_CLASS_CASES", {"OverviewTests"}):
                self.assertEqual(runner.main([]), 1)


class NoHttpRoutesTests(unittest.TestCase):
    def test_personal_account_module_registers_no_http_surface(self):
        # PA-01 is service-layer only; routes are PA-02 (spec §14).
        pkg = ROOT / "apps/api/personal_account"
        sources = [p for p in pkg.rglob("*.py") if p.name != "__init__.py"]
        self.assertTrue(sources, "contracts/readers sources must exist")
        for path in sources:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("APIRouter", text)
            self.assertNotIn("@router", text)
            self.assertNotIn("add_api_route", text)


if __name__ == "__main__":
    unittest.main()
