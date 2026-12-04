"""Nullable quotas are explicit Account policy; existing holds remain charged."""

import copy
import unittest
from contextlib import contextmanager
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import patch

from fastapi import HTTPException
from pydantic import ValidationError
from apps.api.billing.resource_contract import Allocation
from apps.api.billing.resource_unlimited import internal_root_scope
from apps.api.billing.policy import BudgetPolicy
from apps.api.billing.coordinator import ReservationCoordinator
from apps.api.billing.resource_admin import ResourceAdminService


class NullableConcurrency(unittest.TestCase):
    def test_explicit_null_contract_but_never_role_or_usage_assertions(self):
        body = dict(expected_version=1, api_period="2026-12", idempotency_key="one",
                    reason="Internal research", limits={}, concurrency=None)
        self.assertIsNone(Allocation(**body).concurrency)
        for extra in ({"role": "admin"}, {"reserved": 0}, {"plan": "internal"}):
            with self.assertRaises(ValidationError):
                Allocation(**body, **extra)
        for value in (True, 0, 33, "unlimited", "25", -1):
            with self.assertRaises(ValidationError):
                Allocation(**{**body, "concurrency": value})
        self.assertEqual(Allocation(**{**body, "concurrency": 25}).concurrency, 25)

    def test_only_internal_root_not_role_or_shared_chain(self):
        aid = uuid4()
        root = dict(kind="account", scope_id=aid, account_id=aid, parent_id=None)
        self.assertTrue(internal_root_scope("internal", aid, root))
        for plan in ("demo", "starter", "professional", "enterprise", "admin"):
            self.assertFalse(internal_root_scope(plan, aid, root))
        for change in ({"parent_id": uuid4()}, {"kind": "grant"},
                       {"scope_id": uuid4()}, {"account_id": uuid4()}):
            self.assertFalse(internal_root_scope("internal", aid, {**root, **change}))

    def test_new_hold_is_accounted_under_null_and_full_finite_is_rejected(self):
        c = SimpleNamespace(execute=lambda *args: calls.append(args))
        calls = []
        budget = dict(budget_id=uuid4(), reserved=2, spent=0, metric="concurrency", limit_units=2)
        with self.assertRaises(HTTPException) as caught:
            ReservationCoordinator._charge(c, uuid4(), 1, budget, hold=1)
        self.assertEqual(caught.exception.detail["code"], "concurrency_exceeded")
        self.assertFalse(calls)
        ReservationCoordinator._charge(c, uuid4(), 1, {**budget, "limit_units": None}, hold=1)
        self.assertEqual(calls[0][1][-3:], (-1, 1, 0))
        self.assertEqual(budget["reserved"], 2)

    def test_finite_restore_below_existing_holds_still_refused(self):
        c = SimpleNamespace(execute=lambda *args: SimpleNamespace(fetchone=lambda: dict(spent=0, reserved=2)))
        policy = SimpleNamespace(set_budget=lambda *args, **kwargs: self.fail("must reject before write"))
        with self.assertRaises(HTTPException) as caught:
            ResourceAdminService._set_budget(c, policy, uuid4(), "concurrency", "lifetime", 1, "restore")
        self.assertEqual(caught.exception.detail["code"], "resource_limit_below_usage")


class PolicyConnection:
    def __init__(self, plan="internal", parent=None):
        self.aid = uuid4()
        self.account = dict(account_id=self.aid, plan=plan)
        self.scope = dict(scope_id=self.aid, kind="account", account_id=self.aid, parent_id=parent)
        self.budget = dict(budget_id=uuid4(), limit_units=2, reserved=2, spent=0, version=1)
        self.before = copy.deepcopy(self.budget)

    def execute(self, sql, args=()):
        if sql.startswith("SELECT account_id,plan"):
            result = self.account
        elif sql.startswith("SELECT * FROM auth_budget_scopes"):
            result = self.scope
        elif sql.startswith("SELECT * FROM auth_resource_budgets"):
            result = self.budget
        elif sql.startswith("UPDATE auth_resource_budgets SET limit_units="):
            assert args[1] == self.budget["budget_id"]
            self.budget.update(limit_units=args[0], version=self.budget["version"] + 1)
            result = self.budget
        else:
            raise AssertionError("Unexpected policy query")
        return SimpleNamespace(fetchone=lambda: result)

    @contextmanager
    def transaction(self):
        yield SimpleNamespace(connection=self)


class TrustedNullablePolicy(unittest.TestCase):
    def test_null_never_rewrites_usage_and_finite_25_is_persisted(self):
        c = PolicyConnection()
        with patch("apps.api.billing.policy.check_schema"), \
             patch("apps.api.billing.unlimited_migrations.check_schema"), \
             patch("apps.api.billing.policy.audit") as audit:
            policy = BudgetPolicy(c)
            result = policy.set_budget(c.aid, "concurrency", limit_units=None, expected_version=1, reason="Internal research")
            self.assertIsNone(result["limit_units"])
            self.assertEqual((result["reserved"], result["spent"]), (2, 0))
            result = policy.set_budget(c.aid, "concurrency", limit_units=25, expected_version=2, reason="Explicit finite restore")
            self.assertEqual((result["limit_units"], result["reserved"]), (25, 2))
            self.assertEqual(audit.call_count, 2)

    def test_null_is_not_a_commercial_cu_or_ordinary_account_bypass(self):
        for c in (PolicyConnection(plan="starter"), PolicyConnection(parent=uuid4())):
            with patch("apps.api.billing.policy.check_schema"), \
                 patch("apps.api.billing.unlimited_migrations.check_schema"):
                with self.assertRaises(ValueError):
                    BudgetPolicy(c).set_budget(c.aid, "concurrency", limit_units=None, expected_version=1, reason="Denied")
            self.assertEqual(c.budget, c.before)
        with self.assertRaises(ValueError):
            BudgetPolicy(PolicyConnection()).set_budget(uuid4(), "cu", limit_units=None, reason="Denied")
