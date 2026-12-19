# tests/unit/test_svis09_print_identity.py
"""SVIS-09 -- версионированный print identity и полнота frozen снапшота
(upgrade_science_visual.md §6 SVIS-09).

Фиксируется:
1. Identity v2 (pgv.print_identity/2) -- канонический payload из фактов:
   view_id, result_ref, content digest, ПОЛНЫЙ sha256 экранного SVG,
   profile_id, resolved display selection, presentation/builder/layout
   versions, digest закреплённой renderer-среды. Детерминирован:
   одинаковые факты -- одинаковый digest; любой значимый диф -- другой
   digest (DoD: «A4 после figure», «изменение легенды/selection»,
   «hidden series», «одинаковые числа при разных колонках/units»).
2. producer_key v2 -- производное от identity digest; legacy payload
   БЕЗ print_identity даёт прежний v1-ключ байт-в-байт (DoD «старые
   bytes/refs не меняются», «historical v1 без current-session
   fallback»).
3. Полнота снапшота: warnings из frozen факта, legend_ordering/counts
   -- честный lift из frozen data (отсутствие -- null/{}), provenance
   из durable-фактов, binding-метка response_bound|latest, computed_at
   unknown не заменяется временем экспорта.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from apps.api.visual_exports import (  # noqa: E402
    PRINT_IDENTITY_BUILDER_VERSION,
    PRINT_IDENTITY_VERSION,
    build_print_identity,
    print_identity_digest,
)


def _identity(**overrides):
    base = dict(
        view_id="upload.distribution.histogram",
        result_ref="vr-hist-0001",
        result_digest="abc123",
        screen_svg_sha256="f" * 64,
        profile_id="figure-landscape",
        selection={"selected_column": "value", "bins": 12},
        renderer_env_digest="d" * 64,
    )
    base.update(overrides)
    return build_print_identity(**base)


class PrintIdentityContract(unittest.TestCase):
    """Версионированный print identity -- разделён с identity результата."""

    def test_versions_pinned(self):
        self.assertEqual(PRINT_IDENTITY_VERSION, "pgv.print_identity/2")
        self.assertEqual(PRINT_IDENTITY_BUILDER_VERSION, "visual_exports/10")

    def test_identity_payload_fields(self):
        identity = _identity()
        self.assertEqual(identity["identity_version"], "pgv.print_identity/2")
        self.assertEqual(identity["view_id"], "upload.distribution.histogram")
        self.assertEqual(identity["result_ref"], "vr-hist-0001")
        self.assertEqual(identity["result_digest"], "abc123")
        # ПОЛНЫЙ sha256 SVG (не усечённый 16-символьный префикс -- DoD
        # «full SVG/content digest»).
        self.assertEqual(identity["screen_svg_sha256"], "f" * 64)
        self.assertEqual(identity["profile_id"], "figure-landscape")
        self.assertEqual(
            identity["selection"], {"bins": 12, "selected_column": "value"}
        )
        self.assertEqual(identity["renderer_env_digest"], "d" * 64)
        # Presentation/builder/layout versions входят в identity.
        self.assertEqual(identity["presentation_version"], "pgv.visual_print_snapshot/1")
        self.assertEqual(identity["builder_version"], "visual_exports/10")
        self.assertIn("layout_version", identity)

    def test_output_format_changes_identity(self):
        self.assertEqual(_identity()['output_format'],'png')
        self.assertNotEqual(print_identity_digest(_identity(output_format='png')),
                            print_identity_digest(_identity(output_format='pdf')))

    def test_deterministic_digest(self):
        self.assertEqual(
            print_identity_digest(_identity()),
            print_identity_digest(_identity()),
        )

    def test_profile_change_changes_identity(self):
        # DoD «A4 после figure»: тот же SVG, другой профиль -- другой
        # print input.
        self.assertNotEqual(
            print_identity_digest(_identity(profile_id="figure-landscape")),
            print_identity_digest(_identity(profile_id="a4-portrait")),
        )

    def test_selection_change_changes_identity(self):
        # DoD «изменение легенды/selection».
        self.assertNotEqual(
            print_identity_digest(_identity(selection={"bins": 12})),
            print_identity_digest(_identity(selection={"bins": 24})),
        )

    def test_hidden_series_changes_identity(self):
        # DoD «hidden series»: иной SVG -- иной полный digest -- иной
        # print input.
        self.assertNotEqual(
            print_identity_digest(_identity(screen_svg_sha256="a" * 64)),
            print_identity_digest(_identity(screen_svg_sha256="b" * 64)),
        )

    def test_result_content_change_changes_identity(self):
        # DoD «одинаковые числа при разных колонках/units»: другой
        # контент -- другой digest -- другой input, не тихий реюз.
        self.assertNotEqual(
            print_identity_digest(_identity(result_digest="c1")),
            print_identity_digest(_identity(result_digest="c2")),
        )

    def test_renderer_env_change_changes_identity(self):
        self.assertNotEqual(
            print_identity_digest(_identity(renderer_env_digest="1" * 64)),
            print_identity_digest(_identity(renderer_env_digest="2" * 64)),
        )


class LegacyProducerKeyCompat(unittest.TestCase):
    """Legacy payload без print_identity -- прежний ключ байт-в-байт."""

    def test_legacy_key_format_unchanged(self):
        from apps.api.visual_artifacts import print_snapshot_producer_key

        legacy = {
            "view_id": "upload.overview.tech_table",
            "result": {"result_digest": "digest-1", "screen_svg_sha256": None},
        }
        self.assertEqual(
            print_snapshot_producer_key(legacy),
            "pgv.print_snapshot:upload.overview.tech_table:digest-1",
        )

    def test_legacy_svg_key_format_unchanged(self):
        from apps.api.visual_artifacts import print_snapshot_producer_key

        legacy = {
            "view_id": "upload.chart.series",
            "result": {
                "result_digest": "digest-2",
                "screen_svg_sha256": "abcdef1234567890ffffffffffffffffffffffffffffffffffffffffffffffff",
            },
        }
        self.assertEqual(
            print_snapshot_producer_key(legacy),
            "pgv.print_snapshot:upload.chart.series:digest-2:abcdef1234567890",
        )

    def test_v2_key_derives_from_identity_digest(self):
        from apps.api.visual_artifacts import print_snapshot_producer_key

        identity = _identity()
        payload = {
            "view_id": identity["view_id"],
            "result": {
                "result_digest": identity["result_digest"],
                "screen_svg_sha256": identity["screen_svg_sha256"],
                "print_identity": {
                    "version": PRINT_IDENTITY_VERSION,
                    "digest": print_identity_digest(identity),
                    "builder_version": PRINT_IDENTITY_BUILDER_VERSION,
                },
            },
        }
        key = print_snapshot_producer_key(payload)
        self.assertTrue(key.startswith("pgv.print_snapshot:v2:"))
        self.assertIn(print_identity_digest(identity), key)

    def test_v2_key_stable_on_repeat(self):
        # DoD «повтор идентичного запроса не создаёт дубль»: тот же
        # identity -- тот же ключ.
        from apps.api.visual_artifacts import print_snapshot_producer_key

        identity = _identity()
        payload = {
            "view_id": identity["view_id"],
            "result": {
                "result_digest": identity["result_digest"],
                "print_identity": {
                    "version": PRINT_IDENTITY_VERSION,
                    "digest": print_identity_digest(identity),
                },
            },
        }
        self.assertEqual(
            print_snapshot_producer_key(payload),
            print_snapshot_producer_key(dict(payload)),
        )


class SnapshotCompleteness(unittest.TestCase):
    """Frozen снапшот несёт полный состав (§6 SVIS-09, строка 3)."""

    def setUp(self):
        # Durable run для refs снапшота (честный отказ без него).
        import uuid
        from dataclasses import replace as dc_replace

        from apps.api.identity import DEFAULT_TENANT_ID, SubjectRef
        from apps.api.research_runs import (
            ResearchRun,
            get_research_run_store,
        )

        self.run_id = f"run-svis09-{uuid.uuid4().hex[:8]}"
        self.session_id = f"s-svis09-{uuid.uuid4().hex[:8]}"
        run = ResearchRun(
            run_id=self.run_id,
            session_id=self.session_id,
            dataset_fingerprint="fp-09" * 6,
            dataset_name="svis09-unit",
            target_column="value",
            created_at="2026-12-02T09:00:00+00:00",
            last_active_at="2026-12-02T09:00:00+00:00",
            status="active",
            owner_subject=SubjectRef.from_session(self.session_id).subject_id,
            tenant_id=DEFAULT_TENANT_ID,
            ownership="bound",
        )
        run = dc_replace(run, context_id="ctx-1", data_revision=7)
        get_research_run_store().upsert_run(run)

    def tearDown(self):
        from apps.api.research_runs import reset_research_run_store_for_testing

        reset_research_run_store_for_testing()

    @staticmethod
    def _result_payload(**overrides) -> dict:
        payload = {
            "payload": {"digest": "dig-1", "digest_reason": None, "data": {}},
            "execution": {
                "execution_ref": "producer:pgv-03/upload_tech",
                "result_ref": "vr-1",
                "computed_at": None,
                "computed_at_reason": "producer_not_reported",
            },
            "parameters": {"origin": "producer_freeze", "method": "tech_info"},
            "units": [],
            "sampling": {"mode": "full"},
            "warnings": ["Совет: проверьте пропуски"],
        }
        payload.update(overrides)
        return payload

    def _build(self, result_payload=None, **kwargs):
        from apps.api.visual_exports import build_visual_print_snapshot

        artifact = type(
            "Artifact",
            (),
            {
                "artifact_id": "art-1",
                "context_id": "ctx-1",
                "data_revision": 7,
                "created_at": "2026-12-02T10:00:00+00:00",
                "refs": {"dataset_fingerprint": "fp-09" * 6},
            },
        )()
        defaults = dict(
            run_id=self.run_id,
            site_view_id="upload.overview.tech_table",
            result_artifact=artifact,
            result_payload=result_payload
            if result_payload is not None
            else self._result_payload(),
            profile_id="figure-landscape",
            screen_svg=None,
            date_column="date",
            render_requested_at="2026-12-02T12:00:00+00:00",
        )
        defaults.update(kwargs)
        return build_visual_print_snapshot(**defaults)

    def test_warnings_carried_from_frozen_fact(self):
        snapshot = self._build()
        self.assertEqual(snapshot["warnings"], ["Совет: проверьте пропуски"])

    def test_warnings_absent_honest_empty(self):
        snapshot = self._build(result_payload=self._result_payload(warnings=[]))
        self.assertEqual(snapshot["warnings"], [])

    def test_computed_at_unknown_not_replaced_by_export_time(self):
        # computed_at unknown -- честная причина; render_requested_at --
        # отдельный факт, не подмена computed_at.
        snapshot = self._build()
        self.assertIsNone(snapshot["times"]["computed_at"])
        self.assertEqual(
            snapshot["times"]["computed_at_reason"], "producer_not_reported"
        )
        self.assertEqual(
            snapshot["times"]["render_requested_at"], "2026-12-02T12:00:00+00:00"
        )

    def test_provenance_from_durable_facts(self):
        snapshot = self._build()
        provenance = snapshot["provenance"]
        self.assertEqual(provenance["dataset_fingerprint"], "fp-09" * 6)
        self.assertEqual(provenance["producer_origin"], "producer_freeze")
        self.assertEqual(
            provenance["execution_ref"], "producer:pgv-03/upload_tech"
        )

    def test_binding_marker_response_bound(self):
        snapshot = self._build(
            binding={"kind": "response_bound", "result_ref": "vr-1"}
        )
        self.assertEqual(snapshot["binding"]["kind"], "response_bound")
        self.assertEqual(snapshot["binding"]["result_ref"], "vr-1")

    def test_binding_marker_latest_honest(self):
        snapshot = self._build(binding={"kind": "latest", "result_ref": "vr-1"})
        self.assertEqual(snapshot["binding"]["kind"], "latest")

    def test_print_identity_embedded(self):
        snapshot = self._build(
            print_identity={
                "version": PRINT_IDENTITY_VERSION,
                "digest": "id-09" * 8,
                "builder_version": PRINT_IDENTITY_BUILDER_VERSION,
            }
        )
        self.assertEqual(
            snapshot["result"]["print_identity"]["version"], "pgv.print_identity/2"
        )
        self.assertEqual(
            snapshot["result"]["print_identity"]["digest"], "id-09" * 8
        )

    def test_selection_values_merged_honestly(self):
        snapshot = self._build(selection_values={"selected_column": "value"})
        self.assertEqual(
            snapshot["selection"]["values"].get("selected_column"), "value"
        )

    def test_counts_legend_honest_lift(self):
        payload = self._result_payload()
        payload["payload"]["data"] = {
            "counts": {"input_rows": 96, "valid_rows": 94},
            "legend_ordering": ["Факт", "Прогноз"],
        }
        snapshot = self._build(result_payload=payload)
        self.assertEqual(
            snapshot["counts"], {"input_rows": 96, "valid_rows": 94}
        )
        self.assertEqual(snapshot["legend_ordering"], ["Факт", "Прогноз"])

    def test_counts_legend_absent_honest_null(self):
        snapshot = self._build()
        self.assertEqual(snapshot["counts"], {})
        self.assertIsNone(snapshot["legend_ordering"])


class SelectionAllowlist(unittest.TestCase):
    """Resolved display selection -- разрешённые ключи реестра вида."""

    def test_allowlist_from_registry(self):
        from apps.api.visual_exports import display_selection_allowlist

        allowlist = display_selection_allowlist("upload.distribution.histogram")
        self.assertIn("selected_column", allowlist)
        self.assertIn("bins", allowlist)
        self.assertIn("sampling", allowlist)

    def test_unknown_view_honest_empty(self):
        from apps.api.visual_exports import display_selection_allowlist

        self.assertEqual(display_selection_allowlist("unknown.view"), set())

    def test_validate_selection_rejects_unknown_key(self):
        from apps.api.visual_exports import validate_display_selection

        with self.assertRaisesRegex(Exception, "unknown_selection"):
            validate_display_selection(
                "upload.distribution.histogram",
                {"color_scheme": "dark"},
            )

    def test_validate_selection_accepts_registry_keys(self):
        from apps.api.visual_exports import validate_display_selection

        self.assertEqual(
            validate_display_selection(
                "upload.distribution.histogram",
                {"selected_column": "value", "bins": 12},
            ),
            {"selected_column": "value", "bins": 12},
        )

    def test_validate_selection_none_passes(self):
        from apps.api.visual_exports import validate_display_selection

        self.assertEqual(
            validate_display_selection("upload.distribution.histogram", None),
            {},
        )


if __name__ == "__main__":
    unittest.main()
