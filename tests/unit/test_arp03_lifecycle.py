"""ARP-03 strict lifecycle contract; dates/privileges cannot be patched by browser."""

import json
import unittest
from uuid import uuid4
from apps.api.accounts.admin_lifecycle_contract import parse_lifecycle, LifecycleError


def command(**patch):
    value = dict(
        contract_version="arp.lifecycle/1",
        operation="suspend_account",
        account_id=str(uuid4()),
        subject_id=str(uuid4()),
        expected_account_version=1,
        expected_subject_version=1,
        expected_account_type="mono",
        acknowledge_multi_account_id=None,
        idempotency_key=uuid4().hex,
        reason="Explicit admin decision",
    )
    return value | patch


class LifecycleContractTests(unittest.TestCase):
    def test_strict_contract_forbids_general_operator_patch(self):
        self.assertEqual(
            parse_lifecycle(json.dumps(command())).operation, "suspend_account"
        )
        for field in (
            "actor_id",
            "plan",
            "plan_expires_at",
            "membership_status",
            "status",
            "seats",
            "tenant_id",
            "credit_micro_cu",
        ):
            with self.subTest(field=field), self.assertRaises(LifecycleError):
                parse_lifecycle(json.dumps(command(**{field: "private-marker"})))
        for patch in (
            {"expected_account_version": True},
            {"expected_subject_version": "1"},
            {"operation": "change"},
            {"reason": " "},
            {"expected_account_type": "multi"},
        ):
            with self.subTest(patch=patch), self.assertRaises(LifecycleError):
                parse_lifecycle(json.dumps(command(**patch)))

    def test_duplicate_keys_nonfinite_and_body_limits_are_rejected_safely(self):
        raw = json.dumps(command())
        for text in (
            raw[:-1] + ',"reason":"private-marker"}',
            raw.replace(
                '"expected_account_version": 1', '"expected_account_version": NaN'
            ),
            "x" * 17000,
        ):
            with self.assertRaises(LifecycleError) as caught:
                parse_lifecycle(text)
            self.assertEqual(str(caught.exception), "invalid_lifecycle_command")

    def test_pg_int8_version_bound_is_exact_despite_openapi_float_roundtrip(self):
        from fastapi import FastAPI
        from apps.api.routers.admin_resources import router
        from apps.api.access_registry import install_openapi_contract

        body = command(expected_account_version=9223372036854775807)
        self.assertEqual(
            parse_lifecycle(json.dumps(body)).expected_account_version,
            9223372036854775807,
        )
        with self.assertRaises(LifecycleError):
            parse_lifecycle(
                json.dumps(body | {"expected_account_version": 9223372036854775808})
            )
        app = FastAPI()
        app.include_router(router)
        install_openapi_contract(app)
        maximum = app.openapi()["components"]["schemas"]["LifecycleChange"][
            "properties"
        ]["expected_account_version"]["maximum"]
        self.assertIs(type(maximum), int)
        self.assertEqual(maximum, 9223372036854775807)

    def test_multi_ack_is_account_bound(self):
        body = command(expected_account_type="multi")
        body["acknowledge_multi_account_id"] = body["account_id"]
        self.assertEqual(
            str(parse_lifecycle(json.dumps(body)).account_id), body["account_id"]
        )
        body["acknowledge_multi_account_id"] = str(uuid4())
        with self.assertRaises(LifecycleError):
            parse_lifecycle(json.dumps(body))


class StrictLifecycleGateTests(unittest.TestCase):
    def test_absent_lifecycle_suite_cannot_pass_native_gate(self):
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
                populated(),
                unittest.TestSuite(),
                populated(),
                unittest.TestSuite([unittest.FunctionTestCase(lambda: None)]),
            ],
        ), patch("unittest.TextTestRunner.run") as run:
            self.assertEqual(main(), 1)
            run.assert_not_called()

    def test_programmatic_admin_and_owner_are_not_named_authority(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from fastapi import HTTPException
        from apps.api.routers.admin_resources import named_resource_admin

        for method, permissions in [
            ("api_key", {"platform.resources.manage"}),
            ("auth_session", set()),
        ]:
            with patch(
                "apps.api.routers.admin_resources.resolve_request_context",
                return_value=SimpleNamespace(
                    auth_method=method,
                    platform_permissions=permissions,
                    is_authenticated=True,
                ),
            ), self.assertRaises(HTTPException) as caught:
                named_resource_admin(object())
            self.assertEqual(caught.exception.status_code, 403)
