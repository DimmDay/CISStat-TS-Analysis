"""ARP-04 period resolver and deploy compatibility contract."""

import unittest
from apps.api.accounts.personal_access import RUNTIME_CONTRACT, budget_applies


class PeriodBoundaryTests(unittest.TestCase):
    def test_counter_leg_never_reuses_legacy_cu(self):
        self.assertEqual(RUNTIME_CONTRACT, "arp.personal_access/1")
        self.assertFalse(budget_applies({"counter_only": True}, "cu"))
        for metric in ("analysis", "api", "concurrency"):
            self.assertTrue(budget_applies({"counter_only": True}, metric))
        self.assertTrue(budget_applies({"kind": "access_period"}, "cu"))

    def test_rollbacks_and_markers_are_fail_closed(self):
        import json
        from types import SimpleNamespace
        from unittest.mock import patch
        from scripts.arp04.runtime_compat import require_compatible, image_supported

        require_compatible(0, False)
        require_compatible(1, True)
        for count, supported in [(1, False), (-1, True), (True, True)]:
            with self.assertRaises(ValueError):
                require_compatible(count, supported)
        image = "sha256:" + "a" * 64
        for marker in [
            {"contracts": "arp.personal_access/1"},
            {},
            {"contracts": []},
            {"contracts": ["arp.personal_access/1"]},
        ]:
            with patch(
                "scripts.arp04.runtime_compat.subprocess.run",
                return_value=SimpleNamespace(returncode=0, stdout=json.dumps(marker)),
            ):
                self.assertEqual(
                    image_supported(image),
                    marker == {"contracts": ["arp.personal_access/1"]},
                )

    def test_readonly_probe_does_not_depend_on_running_api_or_dump_env(self):
        from scripts.arp04.runtime_compat import head_count
        from unittest.mock import Mock

        call = Mock(return_value='{"period_heads":2}')
        self.assertEqual(head_count(["docker", "compose", "-p", "stack"], call), 2)
        args = call.call_args.args[0]
        self.assertIn("run", args)
        self.assertIn("--no-deps", args)
        self.assertIn("--entrypoint", args)
        self.assertIn("readonly=True", args[-1])
        self.assertNotIn("inspect", args)
        self.assertNotIn("Env", args[-1])


class StrictPeriodGateTests(unittest.TestCase):
    def test_missing_period_suite_cannot_pass_native_gate(self):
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
                populated(),
                unittest.TestSuite(),
                unittest.TestSuite([unittest.FunctionTestCase(lambda: None)]),
            ],
        ), patch("unittest.TextTestRunner.run") as run:
            self.assertEqual(main(), 1)
            run.assert_not_called()


class DeploymentFenceTests(unittest.TestCase):
    def test_release_rollback_calls_head_probe_and_refuses_unaware_api(self):
        from types import SimpleNamespace
        from pathlib import Path
        from unittest.mock import patch
        from scripts.pgv13release import release as r

        images = {
            role: "sha256:" + ch * 64
            for role, ch in [("api", "a"), ("web", "b"), ("print-renderer", "c")]
        }
        baseline = dict(
            images=images,
            stack_project="stack",
            renderer_project="deployment",
            stack_files=["base.yml", "private.override.yml"],
        )
        from pathlib import PureWindowsPath

        class UnwrittenWindowsBundle(PureWindowsPath):
            # This offline preflight fixture has no operation journal.
            def exists(self):
                return False

        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as temp:
            for bundle in (Path(temp), UnwrittenWindowsBundle("C:/review/release")):
                with self.subTest(bundle=str(bundle)):
                    with patch.object(
                        r, "bundle_load", return_value=(bundle, dict(images=images))
                    ), patch.object(
                        r, "load_baseline", return_value=baseline
                    ), patch.object(
                        r, "current_state", return_value=(images, {}, {})
                    ), patch.object(
                        r, "validate_current"
                    ), patch(
                        "scripts.arp04.runtime_compat.head_count", return_value=1
                    ) as probe, patch(
                        "scripts.arp04.runtime_compat.image_supported",
                        return_value=False,
                    ):
                        with self.assertRaises(ValueError):
                            r.preflight(
                                SimpleNamespace(bundle=str(bundle)), rollback=True
                            )
                        self.assertIn("private.override.yml", probe.call_args.args[0])
                        self.assertIn(
                            str(bundle / "baseline-stack.json"), probe.call_args.args[0]
                        )

    def test_runtime_activation_refuses_old_baseline_before_production_exec(self):
        from pathlib import Path
        from unittest.mock import patch
        from scripts.arp04 import enable_runtime as e

        with patch.object(
            e, "bundle_load", return_value=(Path("/release"), {})
        ), patch.object(
            e, "load_baseline", return_value={"images": {"api": "sha256:" + "a" * 64}}
        ), patch.object(
            e, "image_supported", return_value=False
        ), patch.object(
            e, "command"
        ) as cmd:
            with self.assertRaises(ValueError):
                e.enable("/release", "explicit rollout")
            cmd.assert_not_called()


class OptionalSchemaTests(unittest.TestCase):
    def test_only_fully_absent_schema_selects_legacy(self):
        from types import SimpleNamespace
        from unittest.mock import Mock, patch
        from apps.api.accounts.personal_access import installed
        from apps.api.authentication.errors import AuthSchemaNotReady

        for present, version in [
            (None, None),
            ("heads", None),
            (None, {"checksum": "partial"}),
            ("heads", {"checksum": "old"}),
        ]:
            c = SimpleNamespace(
                execute=Mock(
                    side_effect=[
                        SimpleNamespace(fetchone=lambda: {"present": present}),
                        SimpleNamespace(fetchone=lambda: version),
                    ]
                )
            )
            with patch(
                "apps.api.accounts.personal_access_migrations.check_schema",
                side_effect=AuthSchemaNotReady,
            ) as check:
                if present is None and version is None:
                    self.assertFalse(installed(c))
                    check.assert_not_called()
                else:
                    with self.assertRaises(AuthSchemaNotReady):
                        installed(c)
                    check.assert_called_once_with(c)


class StoppedPublisherFenceTests(unittest.TestCase):
    def test_head_created_after_preflight_still_blocks_old_image_before_recreate(self):
        from types import SimpleNamespace
        from pathlib import Path
        from unittest.mock import patch
        from scripts.pgv13release import release as r

        images = {
            role: "sha256:" + ch * 64
            for role, ch in [("api", "a"), ("web", "b"), ("print-renderer", "c")]
        }
        old = dict(
            images=images,
            stack_project="stack",
            renderer_project="deployment",
            stack_files=["base.yml", "private.override.yml"],
        )
        with patch.object(
            r, "bundle_load", return_value=(Path("/release"), dict(images=images))
        ), patch.object(r, "load_baseline", return_value=old), patch.object(
            r, "write"
        ), patch.object(
            r, "command", return_value=""
        ) as cmd, patch(
            "scripts.arp04.runtime_compat.head_count", return_value=1
        ) as probe, patch(
            "scripts.arp04.runtime_compat.image_supported", return_value=False
        ):
            with self.assertRaises(ValueError):
                r.switch(SimpleNamespace(bundle="/release"), rollback=True)
            self.assertEqual(len(cmd.call_args_list), 1)
            self.assertEqual(cmd.call_args.args[0][-3:], ["stop", "web", "api"])
            probe.assert_called_once()


class CalendarWindowTests(unittest.TestCase):
    def test_allowed_366_day_window_can_require_fourteen_api_months(self):
        from datetime import UTC, datetime, timedelta
        from uuid import uuid4
        from apps.api.accounts.personal_access_contract import (
            api_months,
            FundingSnapshot,
            FundingBudget,
        )

        start = datetime(2026, 1, 31, 12, tzinfo=UTC)
        end = start + timedelta(days=366)
        months = api_months(start, end)
        self.assertEqual(len(months), 14)
        budgets = tuple(
            FundingBudget(
                metric=m, period=p, version=1, limit_units=1000, spent=0, reserved=0
            )
            for m, p in [
                ("analysis", "lifetime"),
                ("cu", "lifetime"),
                ("concurrency", "lifetime"),
            ]
            + [("api", p) for p in months]
        )
        snapshot = FundingSnapshot(
            scope_id=uuid4(),
            kind="sponsor",
            parent_id=None,
            version=1,
            approved_for_admin=True,
            status="active",
            starts_at=start,
            ends_at=end,
            budgets=budgets,
        )
        self.assertEqual(
            len(
                FundingSnapshot.model_validate_json(snapshot.model_dump_json()).budgets
            ),
            17,
        )


class WindowsLocaleRouteTests(unittest.TestCase):
    def test_route_delta_uses_utf8_under_both_windows_locales(self):
        import json
        from pathlib import Path
        from unittest.mock import patch
        from scripts.arp04 import check_routes as routes

        original = Path.read_text
        base = routes.ROOT / "docs/auth00/inventory.json"
        expected = json.loads(original(base, encoding="utf-8"))
        for code_page in ("cp1251", "cp1252"):

            def locale_read_text(path, encoding=None, errors=None, **kwargs):
                selected = code_page if encoding in (None, "locale") else encoding
                return original(path, encoding=selected, errors=errors, **kwargs)

            with self.subTest(locale=code_page), patch.object(
                Path, "read_text", locale_read_text
            ), patch.object(routes, "actual"), patch.object(
                routes.subprocess, "check_output", return_value="{}"
            ), patch.object(
                routes, "validate", return_value={"status": "test-only"}
            ) as validate:
                self.assertEqual(routes.main(), 0)
                self.assertEqual(validate.call_args.args[1], expected)
