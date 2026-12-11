"""ARP-01 executable contract. VM facts are a fixture, never authority or a writer."""

import copy
import importlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import unittest
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]


def contract():
    return importlib.import_module("apps.api.accounts.personal_access_contract")


def case():
    return json.loads((ROOT / "tests/fixtures/arp01/expired_trial.json").read_text())


class CommandContractTests(unittest.TestCase):
    def test_edit_policy_is_separate_from_issue_and_rejects_access_side_effect_claims(
        self,
    ):
        c = contract()
        body = case()["edit"]
        result = c.parse_command(json.dumps(body))
        self.assertEqual(result.operation, "edit_policy")
        for field in (
            "actor_id",
            "platform_role",
            "plan_expires_at",
            "status",
            "credit",
            "funding",
            "access_period",
        ):
            with self.subTest(field=field), self.assertRaises(c.ContractError):
                c.parse_command(json.dumps({**body, field: "untrusted"}))

    def test_missing_null_zero_and_unlimited_are_not_interchangeable(self):
        c = contract()
        body = case()["edit"]
        # All three numeric fields are required for replacement; null means tariff inheritance.
        inherit = copy.deepcopy(body)
        inherit["policy"]["limits"]["max_analyses_total"] = None
        self.assertIsNone(
            c.parse_command(json.dumps(inherit)).policy.limits.max_analyses_total
        )
        zero = copy.deepcopy(body)
        zero["policy"]["limits"]["max_analyses_total"] = 0
        self.assertEqual(
            c.parse_command(json.dumps(zero)).policy.limits.max_analyses_total, 0
        )
        for change in ("omit", "unlimited", True, "20"):
            bad = copy.deepcopy(body)
            if change == "omit":
                del bad["policy"]["limits"]["max_analyses_total"]
            else:
                bad["policy"]["limits"]["max_analyses_total"] = change
            with self.subTest(change=change), self.assertRaises(c.ContractError):
                c.parse_command(json.dumps(bad))
        for concurrency in (None, 0, 33, True, "2"):
            bad = copy.deepcopy(body)
            bad["policy"]["concurrency"] = concurrency
            with self.subTest(concurrency=concurrency), self.assertRaises(
                c.ContractError
            ):
                c.parse_command(json.dumps(bad))

    def test_no_service_plan_role_features_payment_or_backdating_in_personal_commands(
        self,
    ):
        c = contract()
        for plan in ("internal", "demo"):
            body = copy.deepcopy(case()["edit"])
            body["policy"]["plan"] = plan
            with self.assertRaises(c.ContractError):
                c.parse_command(json.dumps(body))
        for field in (
            "capabilities",
            "restricted_stage_ids",
            "platform_role",
            "account_type",
        ):
            body = copy.deepcopy(case()["edit"])
            body["policy"][field] = {}
            with self.assertRaises(c.ContractError):
                c.parse_command(json.dumps(body))
        for field in (
            "starts_at",
            "resume_suspended",
            "expand_parent_budgets",
            "release_holds",
            "paid",
            "source",
        ):
            body = {**case()["issue"], field: True}
            with self.assertRaises(c.ContractError):
                c.parse_command(json.dumps(body))

    def test_strict_safe_json_rejects_duplicates_nonfinite_and_bad_versions(self):
        c = contract()
        raw = json.dumps(case()["issue"])
        for value in (
            raw[:-1] + ',"operation":"edit_policy"}',
            '{"x": NaN}',
            '{"x": Infinity}',
            "[]",
            "{}",
        ):
            with self.subTest(raw=value), self.assertRaises(c.ContractError) as failed:
                c.parse_command(value)
            self.assertEqual(str(failed.exception), "invalid_access_contract")
        for field, value in (
            ("expected_account_version", 0),
            ("expected_subject_version", True),
            ("expected_profile_version", "1"),
            ("expected_access_version", -1),
        ):
            with self.assertRaises(c.ContractError):
                c.parse_command(json.dumps({**case()["issue"], field: value}))

    def test_utc_canonicalization_and_fingerprint_are_semantic_not_json_field_order(
        self,
    ):
        c = contract()
        body = case()["issue"]
        one = c.parse_command(json.dumps(body))
        other = copy.deepcopy(body)
        other["ends_at"] = "2026-12-24T15:25:49.529321+03:00"
        two = c.parse_command(json.dumps(other, sort_keys=True))
        self.assertEqual(c.command_digest(one), c.command_digest(two))
        other["credit"]["micro_cu"] = 1
        self.assertNotEqual(
            c.command_digest(one), c.command_digest(c.parse_command(json.dumps(other)))
        )
        for expiry in ("2026-12-24T12:00:00", 1798115149):
            with self.assertRaises(c.ContractError):
                c.parse_command(json.dumps({**body, "ends_at": expiry}))

    def test_multi_acknowledgment_is_bound_to_account_and_shared_source_is_explicit(
        self,
    ):
        c = contract()
        b = copy.deepcopy(case()["issue"])
        b["expected_account_type"] = "multi"
        with self.assertRaises(c.ContractError):
            c.parse_command(json.dumps(b))
        b["acknowledge_multi_account_id"] = str(uuid4())
        with self.assertRaises(c.ContractError):
            c.parse_command(json.dumps(b))
        b["acknowledge_multi_account_id"] = b["account_id"]
        self.assertEqual(c.parse_command(json.dumps(b)).expected_account_type, "multi")
        for ack in (False, None, "true", 1):
            with self.assertRaises(c.ContractError):
                c.parse_command(
                    json.dumps({**case()["issue"], "acknowledge_shared_funding": ack})
                )

    def test_monetary_limits_and_source_versions_are_explicit_and_integer(self):
        c = contract()
        for money in (-1, True, 0.5, "100000000", 1000000000001):
            b = copy.deepcopy(case()["issue"])
            b["credit"]["micro_cu"] = money
            with self.subTest(money=money), self.assertRaises(c.ContractError):
                c.parse_command(json.dumps(b))
        b = copy.deepcopy(case()["issue"])
        b["credit"]["source"] = "purchased"
        with self.assertRaises(c.ContractError):
            c.parse_command(json.dumps(b))
        b = copy.deepcopy(case()["issue"])
        b["funding"]["budgets"].append(b["funding"]["budgets"][0])
        with self.assertRaises(c.ContractError):
            c.parse_command(json.dumps(b))


class TransitionContractTests(unittest.TestCase):
    def plan(self, data=None):
        c = contract()
        data = data or case()
        return c.build_transition_plan(
            c.parse_command(json.dumps(data["issue"])),
            c.PreparedProfile.model_validate_json(json.dumps(data["profile"])),
            c.AccountSnapshot.model_validate_json(json.dumps(data["snapshot"])),
            c.FundingSnapshot.model_validate_json(json.dumps(data["funding_snapshot"])),
            now=datetime.fromisoformat(data["now"]),
        )

    def denial(self, data, code):
        with self.assertRaises(contract().ContractError) as failed:
            self.plan(data)
        self.assertEqual(failed.exception.code, code)

    def test_vm_case_total_twenty_means_ten_more_and_old_cu_never_revive(self):
        data = case()
        before = copy.deepcopy(data)
        result = self.plan(data)
        self.assertEqual(result.remaining_analyses, 10)
        self.assertEqual(result.current_month_api_available, 1000)
        self.assertEqual(result.wallet_available_after_credit_micro_cu, 100000000)
        self.assertEqual(result.starts_at, datetime.fromisoformat(data["now"]))
        self.assertEqual(
            result.ends_at, datetime.fromisoformat(data["issue"]["ends_at"])
        )
        self.assertEqual(result.runtime_effect, "none")
        self.assertEqual(result.legacy_history_action, "retain")
        self.assertEqual(result.credit_expires_at, result.ends_at)
        self.assertEqual(data, before)

    def test_no_credit_cannot_reuse_expired_trial_and_purchased_balance_is_only_existing_money(
        self,
    ):
        b = case()
        b["issue"]["credit"]["micro_cu"] = 0
        self.denial(b, "wallet_funding_insufficient")
        b["snapshot"]["wallet_available_micro_cu"] = 100000000
        result = self.plan(b)
        self.assertEqual(result.wallet_available_after_credit_micro_cu, 100000000)
        self.assertIsNone(result.credit_expires_at)
        self.assertEqual(result.issue_promotional_micro_cu, 0)

    def test_no_lifecycle_unblock_hidden_in_issue(self):
        for field, value, code in (
            ("account_status", "suspended", "account_suspended"),
            ("account_status", "closed", "account_closed"),
            ("subject_status", "suspended", "identity_suspended"),
            ("membership_status", "revoked", "membership_revoked"),
            ("membership_status", "missing", "membership_missing"),
            ("wallet_status", "locked", "wallet_locked"),
            ("counter_scope_state", "incompatible", "counter_scope_incompatible"),
            ("forum_managed", True, "forum_managed"),
            ("legacy_resource_restriction", "paused", "resource_explicitly_inactive"),
            ("current_period_status", "paused", "resource_explicitly_inactive"),
            ("plan", "internal", "personal_plan_required"),
        ):
            b = case()
            b["snapshot"][field] = value
            with self.subTest(field=field, value=value):
                self.denial(b, code)

    def test_all_cas_and_target_bindings_are_checked(self):
        for field in (
            "entitlement_version",
            "subject_version",
            "profile_version",
            "access_version",
        ):
            b = case()
            b["snapshot"][field] += 1
            with self.subTest(field=field):
                self.denial(b, "access_precondition_conflict")
        for where, field in (
            ("snapshot", "account_id"),
            ("snapshot", "subject_id"),
            ("profile", "account_id"),
            ("funding_snapshot", "scope_id"),
        ):
            b = case()
            b[where][field] = str(uuid4())
            with self.subTest(where=where, field=field):
                self.denial(b, "access_target_mismatch")
        b = case()
        b["funding_snapshot"]["version"] += 1
        self.denial(b, "funding_precondition_conflict")
        b = case()
        b["funding_snapshot"]["budgets"][0]["version"] += 1
        self.denial(b, "funding_precondition_conflict")

    def test_shared_source_is_approved_active_finite_sufficient_and_covers_whole_period(
        self,
    ):
        for field, value, code in (
            ("approved_for_admin", False, "funding_not_approved"),
            ("status", "paused", "funding_inactive"),
            ("ends_at", "2026-12-11T00:00:00+00:00", "funding_period_not_covered"),
            ("starts_at", "2026-12-11T00:00:00+00:00", "funding_period_not_covered"),
        ):
            b = case()
            b["funding_snapshot"][field] = value
            with self.subTest(field=field):
                self.denial(b, code)
        for metric in ("cu", "analysis", "api", "concurrency"):
            b = case()
            row = next(
                x for x in b["funding_snapshot"]["budgets"] if x["metric"] == metric
            )
            row["limit_units"] = 0
            with self.subTest(metric=metric):
                self.denial(b, "funding_capacity_insufficient")
        b = case()
        b["funding_snapshot"]["budgets"][0]["limit_units"] = None
        self.denial(b, "funding_capacity_not_finite")

    def test_usage_caps_and_quiescence_preserve_old_holds(self):
        b = case()
        b["profile"]["policy"]["limits"]["max_analyses_total"] = 9
        self.denial(b, "profile_limit_below_usage")
        for field in (
            "open_reservations",
            "open_workers",
            "concurrency_reserved",
            "wallet_reserved_micro_cu",
        ):
            b = case()
            b["snapshot"][field] = 1
            with self.subTest(field=field):
                self.denial(b, "access_transition_busy")
        b = case()
        b["snapshot"]["api_spent"] = 400
        self.assertEqual(self.plan(b).current_month_api_available, 600)
        b["snapshot"]["api_spent"] = 1001
        self.denial(b, "profile_limit_below_usage")

    def test_period_boundaries_month_rollover_and_no_implicit_sponsor_extension(self):
        b = case()
        b["issue"]["ends_at"] = b["now"]
        self.denial(b, "access_period_invalid")
        b = case()
        b["issue"]["ends_at"] = "2028-01-01T00:00:00+00:00"
        self.denial(b, "access_period_invalid")
        b = case()
        b["issue"]["ends_at"] = "2027-01-01T00:00:00+00:00"
        b["funding_snapshot"]["ends_at"] = "2027-01-02T00:00:00+00:00"
        # End is exclusive: January API funding is not needed for an end at Jan 1 00:00 UTC.
        self.assertEqual(self.plan(b).api_periods, ("2026-12",))
        b["issue"]["ends_at"] = "2027-01-01T00:00:00.000001+00:00"
        self.denial(b, "funding_budget_missing")
        b = case()
        b["snapshot"]["api_period"] = "2026-11"
        self.denial(b, "access_period_changed")

    def test_multi_affects_whole_account_and_cannot_bypass_ack_using_mono_claim(self):
        b = case()
        b["snapshot"]["account_type"] = "multi"
        self.denial(b, "access_precondition_conflict")
        b["issue"]["expected_account_type"] = "multi"
        b["issue"]["acknowledge_multi_account_id"] = b["issue"]["account_id"]
        self.assertEqual(self.plan(b).account_type, "multi")

    def test_contract_objects_are_revalidated_even_after_model_construct(self):
        c = contract()
        b = case()
        cmd = c.parse_command(json.dumps(b["issue"]))
        invalid = cmd.model_copy(update={"credit": {"micro_cu": True}})
        with self.assertRaises(c.ContractError):
            c.build_transition_plan(
                invalid,
                c.PreparedProfile.model_validate_json(json.dumps(b["profile"])),
                c.AccountSnapshot.model_validate_json(json.dumps(b["snapshot"])),
                c.FundingSnapshot.model_validate_json(
                    json.dumps(b["funding_snapshot"])
                ),
                now=datetime.fromisoformat(b["now"]),
            )


class SerializationBoundaryTests(unittest.TestCase):
    def test_invalid_construct_does_not_emit_serializer_payload_warning(self):
        import warnings

        c = contract()
        original = c.parse_command(json.dumps(case()["issue"]))
        corrupt = original.model_copy(update={"credit": {"micro_cu": "private-marker"}})
        with warnings.catch_warnings(record=True) as captured:
            with self.assertRaises(c.ContractError) as failed:
                c.command_digest(corrupt)
        self.assertEqual(str(failed.exception), "invalid_access_contract")
        self.assertEqual(captured, [])

    def test_funding_source_cannot_assert_grant_or_nonroot_as_sponsor(self):
        c = contract()
        data = case()["funding_snapshot"]
        for field, value in [("kind", "grant"), ("parent_id", str(uuid4()))]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                c.FundingSnapshot.model_validate_json(
                    json.dumps({**data, field: value})
                )


class StrictNativeCoverageTests(unittest.TestCase):
    def test_missing_arp01_suite_cannot_hide_behind_admin_resources_and_arp00(self):
        import os
        from unittest.mock import patch
        from scripts.admin_resources.verify_postgres import main as gate

        def populated():
            return unittest.TestSuite([unittest.FunctionTestCase(lambda: None)])

        with patch.dict(os.environ, {"CISSTAT_AUTH_TEST_DSN": "test-only"}), patch(
            "unittest.defaultTestLoader.discover",
            side_effect=[
                populated(),
                populated(),
                unittest.TestSuite(),
                populated(),
                populated(),
                populated(),
                unittest.TestSuite([unittest.FunctionTestCase(lambda: None)]),
            ],
        ), patch("unittest.TextTestRunner.run") as run:
            self.assertEqual(gate(), 1)
            run.assert_not_called()
