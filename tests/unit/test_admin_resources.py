import unittest
from pydantic import ValidationError
from apps.api.accounts.resource_limits import ResourceLimits
from apps.api.billing.resource_contract import Allocation, Lookup


class ResourceContracts(unittest.TestCase):
    def body(self, **extra):
        return dict(
            expected_version=1,
            idempotency_key="one",
            api_period="2026-11",
            reason="Operator allocation",
            limits={},
            concurrency=2,
            **extra
        )

    def test_strict_numeric_limits_and_no_client_authority(self):
        for value in [True, 1.5, -1, 33]:
            with self.assertRaises(ValidationError):
                Allocation.model_validate({**self.body(), "concurrency": value})
        for key in ["actor_id", "plan", "reserved", "purchased"]:
            with self.assertRaises(ValidationError):
                Allocation.model_validate(self.body(**{key: "admin"}))
        for value in [True, -1, 1.1, 1000000000001]:
            with self.assertRaises(ValidationError):
                Allocation.model_validate(self.body(credit_micro_cu=value))
        for limits in [
            {"can_train_custom_models": True},
            {"max_dataset_rows": 0},
            {"max_analyses_total": True},
        ]:
            with self.assertRaises(ValidationError):
                ResourceLimits.model_validate(limits)

    def test_self_or_normalized_email_exclusive(self):
        self.assertEqual(
            Lookup.model_validate({"email": " USER@EXAMPLE.TEST "}).email,
            "user@example.test",
        )
        Lookup.model_validate({"self": True})
        for value in [{}, {"self": True, "email": "x@y.test"}, {"email": "bad"}]:
            with self.assertRaises(ValidationError):
                Lookup.model_validate(value)

    def test_credit_expiry_requires_credit(self):
        with self.assertRaises(ValidationError):
            Allocation.model_validate(
                self.body(credit_expires_at="2030-01-01T00:00:00Z")
            )
