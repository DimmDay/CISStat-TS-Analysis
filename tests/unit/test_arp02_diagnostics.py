"""ARP-02 lifetime and authority/DTO boundaries, including unchanged writer locks."""

import unittest
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from unittest.mock import Mock
from pydantic import ValidationError
from apps.api.accounts.admin_diagnostics import scope_projection
from apps.api.accounts.diagnostics_contract import DiagnosticLookup, DiagnosticIssue
from apps.api.authentication.demo import DemoService
from apps.api.authentication.sessions import SessionService


class DiagnosticContracts(unittest.TestCase):
    def test_exact_expiry_and_offset_equivalence(self):
        now = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)
        row = dict(
            scope_id=uuid4(),
            parent_id=None,
            account_id=uuid4(),
            kind="grant",
            status="active",
            starts_at=now - timedelta(days=1),
            ends_at=now,
        )
        scopes, issues = scope_projection([row], now)
        self.assertEqual(scopes[0]["state"], "expired")
        self.assertEqual(issues[0]["code"], "scope_expired")
        self.assertEqual(
            scope_projection(
                [row],
                (now - timedelta(microseconds=1)).astimezone(
                    timezone(timedelta(hours=3))
                ),
            )[1],
            [],
        )
        row["status"] = "paused"
        self.assertEqual(scope_projection([row], now)[0][0]["state"], "paused")
        self.assertEqual(
            [x["code"] for x in scope_projection([row], now)[1]],
            ["scope_paused", "scope_expired"],
        )
        row.update(status="active", starts_at=now + timedelta(days=1), ends_at=None)
        self.assertEqual(
            scope_projection([row], now)[1][0]["code"], "scope_not_started"
        )

    def test_lookup_cannot_claim_actor_lifecycle_or_permission(self):
        self.assertTrue(DiagnosticLookup(self=True).self)
        self.assertEqual(
            DiagnosticLookup(email="TEST@example.test").email, "test@example.test"
        )
        for extra in ("actor_id", "status", "can_allocate", "subject_id", "limits"):
            with self.subTest(extra=extra), self.assertRaises(ValidationError):
                DiagnosticLookup.model_validate({"self": True, extra: True})
        for invalid in ({}, {"self": True, "email": "a@example.test"}):
            with self.assertRaises(ValidationError):
                DiagnosticLookup.model_validate(invalid)

    def test_response_rejects_raw_reason_strings_and_payload(self):
        for patch in (
            {"code": "raw-private-marker"},
            {"payload": "science"},
            {"locked_reason": "private"},
        ):
            with self.assertRaises(ValidationError):
                DiagnosticIssue.model_validate(
                    dict(
                        code="account_expired",
                        level="account",
                        resource_id=None,
                        at=None,
                    )
                    | patch
                )

    def test_no_lock_mode_cannot_touch_sessions_or_authorize_mutation(self):
        service = SessionService(store=Mock())
        with self.assertRaises(ValueError):
            service._load(Mock(), "digest", touch=True, lock=False)
        service = DemoService(store=Mock())
        with self.assertRaises(ValueError):
            service._admin(Mock(), "credential", "origin", mutation=True, lock=False)

    def test_existing_identity_reads_keep_lock_by_default(self):
        c = Mock()
        SessionService(store=Mock())._identity(c, uuid4())
        self.assertIn("FOR UPDATE", c.execute.call_args.args[0])
        SessionService(store=Mock())._identity(c, uuid4(), lock=False)
        self.assertNotIn("FOR UPDATE", c.execute.call_args.args[0])


class StrictDiagnosticGate(unittest.TestCase):
    def test_missing_arp02_native_suite_is_not_masked_by_three_existing_suites(self):
        import os
        from unittest.mock import patch
        from scripts.admin_resources.verify_postgres import main

        def populated():
            return unittest.TestSuite([unittest.FunctionTestCase(lambda: None)])

        with patch.dict(os.environ, {"CISSTAT_AUTH_TEST_DSN": "test-only"}), patch(
            "unittest.defaultTestLoader.discover",
            side_effect=[
                populated(),
                populated(),
                populated(),
                unittest.TestSuite(),
                populated(),
                populated(),
                unittest.TestSuite([unittest.FunctionTestCase(lambda: None)]),
            ],
        ), patch("unittest.TextTestRunner.run") as run:
            self.assertEqual(main(), 1)
            run.assert_not_called()
