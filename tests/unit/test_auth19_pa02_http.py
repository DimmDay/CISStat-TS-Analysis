"""PA-02 HTTP route contracts (unit, no database): surface, wiring, maps.

The routes must be an exact reviewed delta of PA-01 service contracts:
- exactly two GET routes in the /v1/personal-account namespace;
- response models are the PA-01 wire models (single source of DTO truth);
- no FastAPI-side parameter constraints: the PA-01 service owns validation
  and answers uniform 404 invalid_request (never a 422 split);
- service wiring follows the accounts/billing app.state pattern with the
  shared research-run store singleton;
- AUTH-00/AUTH-01 maps and the generated TS/proxy allowlist carry exactly
  these two bindings (programmatic API stays disabled, §12.1).
"""
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import unittest

ROOT = Path(__file__).resolve().parents[2]

OVERVIEW_ENTRY = "api:GET:/v1/personal-account/overview"
RUNS_ENTRY = "api:GET:/v1/personal-account/runs"


def load_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class RouterSurfaceTests(unittest.TestCase):
    def test_router_module_declares_exactly_two_get_routes(self):
        from apps.api.routers import personal_account as mod

        routes = {route.path: route for route in mod.router.routes}
        self.assertEqual(sorted(routes), ["/overview", "/runs"])
        for route in routes.values():
            self.assertEqual(route.methods, {"GET"})

    def test_response_models_are_the_pa01_wire_models(self):
        from apps.api.personal_account.contracts import (
            PersonalAccountOverview,
            PersonalAccountRuns,
        )
        from apps.api.routers import personal_account as mod

        models = {r.path: r.response_model for r in mod.router.routes}
        self.assertIs(models["/overview"], PersonalAccountOverview)
        self.assertIs(models["/runs"], PersonalAccountRuns)

    def test_routes_use_the_safe_auth_route_class(self):
        from apps.api.routers.authentication import SafeAuthRoute
        from apps.api.routers import personal_account as mod

        for route in mod.router.routes:
            self.assertIsInstance(route, SafeAuthRoute)

    def test_runs_query_params_have_no_fastapi_side_constraints(self):
        from apps.api.routers import personal_account as mod

        route = next(r for r in mod.router.routes if r.path == "/runs")
        params = {p.name: p for p in route.dependant.query_params}
        self.assertEqual(set(params), {"status", "cursor", "limit"})
        for name, param in params.items():
            info = param.field_info
            for bound in ("ge", "le", "gt", "lt", "min_length", "max_length"):
                self.assertIsNone(
                    getattr(info, bound, None),
                    f"{name}: FastAPI-side {bound} would split 422 from PA-01 404",
                )

    def test_main_includes_router_after_the_last_existing_include(self):
        text = (ROOT / "apps/api/main.py").read_text(encoding="utf-8")
        include = (
            'app.include_router(personal_account.router, '
            'prefix="/v1/personal-account", tags=["personal-account"])'
        )
        self.assertIn(include, text)
        api_keys = text.index('prefix="/v1/api-keys"')
        personal = text.index('prefix="/v1/personal-account"')
        self.assertGreater(
            personal, api_keys, "appending at the tail keeps existing evidence lines"
        )


class ServiceWiringTests(unittest.TestCase):
    def test_service_override_wins(self):
        from apps.api.routers import personal_account as mod

        override = object()
        request = SimpleNamespace(
            app=SimpleNamespace(state=SimpleNamespace(personal_account_read_service=override))
        )
        self.assertIs(mod.service(request), override)

    def test_service_default_uses_access_store_and_shared_run_store(self):
        from apps.api.personal_account.readers import PersonalAccountReadService
        from apps.api.routers import personal_account as mod

        store = object()
        state = SimpleNamespace(auth_access_store=store)
        with patch(
            "apps.api.research_runs.get_research_run_store"
        ) as run_store, patch(
            "apps.api.personal_account.readers.PostgresAccessStore.from_env"
        ):
            request = SimpleNamespace(app=SimpleNamespace(state=state))
            service = mod.service(request)
        self.assertIsInstance(service, PersonalAccountReadService)
        self.assertIs(service.store, store)
        self.assertIs(service._run_store, run_store.return_value)

    def test_runs_session_pointer_is_a_raw_cookie_without_provisioning(self):
        import ast

        source = (ROOT / "apps/api/routers/personal_account.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        used = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                used.add(node.attr)
            elif isinstance(node, ast.Name):
                used.add(node.id)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                for alias in node.names:
                    used.add(alias.asname or alias.name.split(".")[0])
        for forbidden in ("session_pointer", "get_or_create_session_id"):
            self.assertNotIn(
                forbidden, used, f"GET must never provision a science session: {forbidden}"
            )
        # The pointer is the raw cookie read only.
        reads_cookie = any(
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "get"
            and isinstance(node.func.value, ast.Attribute)
            and node.func.value.attr == "cookies"
            for node in ast.walk(tree)
        )
        self.assertTrue(reads_cookie, "runs must read the raw cisstat_session_id cookie")


class RegistryAndMapTests(unittest.TestCase):
    def test_registry_bindings_are_exactly_the_two_reads(self):
        from apps.api.access_registry import REGISTRY

        for entry in (OVERVIEW_ENTRY, RUNS_ENTRY):
            self.assertIn(entry, REGISTRY.bindings)
            binding = REGISTRY.bindings[entry]
            self.assertEqual(binding.operation_id, "account.personal.read")
            self.assertFalse(
                binding.programmatic_api,
                "user service READ is never a public programmatic API (§12.1)",
            )
        operation = REGISTRY.operations["account.personal.read"]
        self.assertEqual(
            (operation.stage_namespace, operation.stage, operation.authority),
            ("service", "platform", "external"),
        )

    def test_auth00_inventory_carries_exactly_the_delta(self):
        report = load_json("docs/auth00/inventory.json")
        personal = {
            e["id"]: e
            for e in report["entries"]
            if "personal-account" in e["id"]
        }
        self.assertEqual(set(personal), {OVERVIEW_ENTRY, RUNS_ENTRY})
        for entry in personal.values():
            self.assertEqual(entry["kind"], "api")
            self.assertEqual(entry["policy"], "account.personal.read")
            self.assertEqual(entry["effects"], ["read"])
        self.assertEqual(report["counts"]["api"], 301)
        self.assertEqual(len(report["entries"]), 700)  # PA-13: one reviewed API and one immutable decision storage boundary; ACCESS-TARIFFS-PAGE (02.01.2027): one reviewed standalone navigation page

    def test_policy_review_declares_the_new_policy(self):
        review = load_json("docs/auth00/policy_review.json")
        self.assertIn("account.personal.read", review["policies"])
        for key in (OVERVIEW_ENTRY, RUNS_ENTRY):
            self.assertIn(key, review["entries"])
            self.assertEqual(review["entries"][key]["policy"], "account.personal.read")

    def test_proxy_allowlist_contains_both_routes(self):
        allowlist = load_json("packages/ui/server/proxy-routes.generated.json")
        pairs = {(item["method"], item["path"]) for item in allowlist}
        self.assertIn(("GET", "/v1/personal-account/overview"), pairs)
        self.assertIn(("GET", "/v1/personal-account/runs"), pairs)
        self.assertEqual(len(allowlist), 301)

    def test_generated_ts_and_openapi_carry_dtos_and_operation(self):
        generated = (ROOT / "packages/ui/lib/access-contract.generated.ts").read_text(
            encoding="utf-8"
        )
        for fragment in (
            "PersonalAccountOverviewDTO",
            "PersonalAccountRunsDTO",
            "account.personal.read",
            OVERVIEW_ENTRY,
            RUNS_ENTRY,
        ):
            self.assertIn(fragment, generated)
        document = load_json("docs/auth01/openapi.json")
        schemas = document["components"]["schemas"]
        for name in ("PersonalAccountOverview", "PersonalAccountRuns"):
            self.assertIn(name, schemas)

    def test_contract_openapi_exposes_the_pa01_dtos(self):
        from apps.api.access_registry import contract_openapi

        schemas = contract_openapi()["components"]["schemas"]
        for name in (
            "PersonalAccountOverview",
            "PersonalAccountRuns",
            "MetricRow",
            "MetricValue",
            "RunRow",
            "AvailabilityEntry",
        ):
            self.assertIn(name, schemas)


class HttpDenialUnitTests(unittest.TestCase):
    """Denials that must resolve before any store access (no DSN needed)."""

    def build_client(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        from apps.api.routers import personal_account
        from tests.integration.test_auth04_sessions import ORIGIN

        app = FastAPI()
        app.include_router(personal_account.router, prefix="/v1/personal-account")
        return TestClient(app, base_url=ORIGIN), ORIGIN

    def test_api_key_is_rejected_by_entry_before_any_lookup(self):
        client, origin = self.build_client()
        for headers in (
            {"x-api-key": "sk-unit-key"},
            {"authorization": "Bearer sk-unit-key"},
        ):
            response = client.get(
                "/v1/personal-account/overview", headers={"Origin": origin, **headers}
            )
            self.assertEqual(response.status_code, 401, response.text)
            detail = response.json()["detail"]
            self.assertEqual(detail["code"], "invalid_credential")
            self.assertIn("request_id", detail)
            self.assertEqual(
                response.headers["cache-control"], "private, no-store"
            )

    def test_runs_api_key_is_rejected_the_same_way(self):
        client, origin = self.build_client()
        response = client.get(
            "/v1/personal-account/runs?limit=2",
            headers={"Origin": origin, "x-api-key": "sk-unit-key"},
        )
        self.assertEqual(response.status_code, 401, response.text)
        self.assertEqual(response.json()["detail"]["code"], "invalid_credential")
        self.assertEqual(response.headers["pragma"], "no-cache")
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")

    def test_entry_denial_resolves_before_any_store_construction(self):
        """Entry denial precedes service/store construction on both GET reads.

        The default service() builds PostgresAccessStore.from_env(); on hosts
        without DATABASE_URL that raises AuthStoreUnavailable and a store-first
        handler order would answer 503 auth_authority_unavailable instead of
        the reviewed entry denial 401 invalid_credential (VM gate lesson:
        sandbox DATABASE_URL masked the order, gates went red on the VM).
        """
        from apps.api.personal_account import readers

        client, origin = self.build_client()
        with patch.object(
            readers.PostgresAccessStore,
            "from_env",
            side_effect=AssertionError("store constructed before entry denial"),
        ):
            for path in ("/v1/personal-account/overview", "/v1/personal-account/runs"):
                with self.subTest(path=path):
                    response = client.get(
                        path, headers={"Origin": origin, "x-api-key": "sk-unit-key"}
                    )
                    self.assertEqual(response.status_code, 401, response.text)
                    self.assertEqual(
                        response.json()["detail"]["code"], "invalid_credential"
                    )
                    self.assertEqual(
                        response.headers["cache-control"], "private, no-store"
                    )


class RunnerContractsTests(unittest.TestCase):
    def test_missing_dsn_fails_before_loading_native_tests(self):
        from scripts.pa02 import verify_postgres as runner

        with patch.dict("os.environ", {}, clear=True), patch.object(
            runner, "build_suite"
        ) as build:
            self.assertEqual(runner.main([]), 2)
            build.assert_not_called()

    def test_existing_evidence_is_never_reused_or_overwritten(self):
        import tempfile

        from scripts.pa02 import verify_postgres as runner

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "old.json"
            out.write_text('{"passed": true}', encoding="utf-8")
            with patch.dict(
                "os.environ", {"CISSTAT_AUTH_TEST_DSN": "unused-test-value"}
            ), patch.object(runner, "build_suite") as build:
                self.assertEqual(runner.main(["--out", str(out)]), 2)
                self.assertEqual(out.read_text(), '{"passed": true}')
                build.assert_not_called()

    def test_collection_drift_is_never_a_pass(self):
        from scripts.pa02 import verify_postgres as runner

        self.assertEqual(
            runner.EXPECTED_CLASS_CASES,
            {"Pa02HttpTests", "Pa02DemoHttpTests"},
            "the strict runner pins the declared native case classes",
        )
        with patch.dict(
            "os.environ", {"CISSTAT_AUTH_TEST_DSN": "unused-unit-placeholder"}
        ), patch.object(
            runner, "build_suite", return_value=unittest.TestSuite()
        ):
            self.assertEqual(runner.main([]), 1)


if __name__ == "__main__":
    unittest.main()
