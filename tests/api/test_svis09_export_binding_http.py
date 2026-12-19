# tests/api/test_svis09_export_binding_http.py
"""SVIS-09 -- Freeze точного принятого источника и совместимость истории
(upgrade_science_visual.md §6 SVIS-09; DoD построчно).

Фиксируется на фактическом HTTP-контуре POST /v1/documentation/runs/
{run_id}/visuals:
1. Response-bound экспорт: клиент передаёт result_ref/selection --
   повтор идентичного запроса не создаёт дубль (тот же snapshot/revision);
   другой profile/selection/SVG -- другой immutable print input
   («A4 после figure», «изменение selection»), старые снапшоты не
   переписываются.
2. Привязка проверяется ДО создания артефакта: устаревший
   expected_data_revision -> 409 context_changed и НИ одного нового
   артефакта (гонка старого UI не связывается с «последним» чужого
   ответа); неизвестный ключ selection -> 422 invalid_selection.
3. Честная binding-метка в снапшоте: response_bound (клиент назвал
   result_ref) vs latest (legacy-клиент без identity); result_ref
   несуществующего ответа -- честный 409 source_unavailable, без
   привязки к «последнему».
4. Полнота frozen снапшота: warnings из frozen факта, counts/
   legend_ordering -- честный lift, provenance из durable-фактов,
   print_identity (pgv.print_identity/2) вшита; computed_at unknown
   не заменяется временем экспорта.
5. Совместимость истории: legacy v1-снапшот (старый producer-key)
   остаётся байт-в-байт тем же после новых v2-экспортов.

Раннер -- unittest (гейт svis-freeze; конвенция SVIS-06/07/08: HTTP-
сюиты гейтов собираются unittest'ом, БЕЗ зависимости от pytest --
прошлая pytest-версия молча не собиралась раннером и падала в CI на
import pytest). Изоляция КАЖДОГО теста -- полный durable-слой в
временном CISSTAT_DATA_DIR (прецедент pytest-паттерна PGV-10, в
unittest-стиле).
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

# ── Изоляция каждого теста (полный durable-слой; паттерн PGV-10 в
#    unittest-стиле -- конвенция SVIS-06/07/08) ─────────────────────────

_ISOLATED_ENV_KEYS = (
    "DATABASE_URL",
    "CISSTAT_RUNS_BACKEND",
    "CISSTAT_IDENTITY_MODE",
    "CISSTAT_API_KEYS",
    "CISSTAT_IDENTITY_SALT",
    "CISSTAT_ARTIFACTS_BACKEND",
    "CISSTAT_SNAPSHOTS_BACKEND",
    "CISSTAT_DOCUMENTS_BACKEND",
    "CISSTAT_DOCUMENT_RENDER_WORKER_ENABLED",
    "CISSTAT_PNG_RENDERER_URL",
    "CISSTAT_PNG_RENDERER_ENABLED",
)

RUN_ID = "RUN-SVIS09A1"
SESSION_ID = "svis09-seed-session"
VIEW_ID = "upload.overview.tech_table"
DATA_REVISION = 7


class _IsolationBase(unittest.TestCase):
    """TestClient + временный CISSTAT_DATA_DIR + сброс всех durable-
    store'ов вокруг КАЖДОГО теста (env сохраняется/восстанавливается)."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="svis09-")
        self._env_backup: dict[str, str | None] = {}
        os.environ["CISSTAT_DATA_DIR"] = os.path.join(self._tmp.name, "data")
        for name in _ISOLATED_ENV_KEYS:
            self._env_backup[name] = os.environ.pop(name, None)
        self._reset_stores()
        from fastapi.testclient import TestClient

        from apps.api.main import app

        self.client = TestClient(app)

    def tearDown(self) -> None:
        from apps.api import artifact_store, document_jobs, document_render_worker
        from apps.api import report_snapshot, visual_producers
        from apps.api.routers import documentation as documentation_router
        from apps.api.research_runs import (
            reset_dataset_file_store_for_testing,
            reset_research_run_store_for_testing,
        )
        from apps.api.security_audit import reset_audit_for_testing
        from apps.api.session_store import reset_session_store_for_testing
        from apps.api.telemetry import reset_telemetry_for_testing

        self.client.close()
        reset_research_run_store_for_testing()
        reset_dataset_file_store_for_testing()
        artifact_store.reset_artifact_registry_for_testing()
        artifact_store.reset_artifact_object_store_for_testing()
        report_snapshot.reset_snapshot_registry_for_testing()
        document_jobs.reset_document_registry_for_testing()
        document_render_worker.reset_document_render_worker_for_testing()
        documentation_router.reset_documentation_service_for_testing()
        reset_session_store_for_testing()
        reset_audit_for_testing()
        reset_telemetry_for_testing()
        visual_producers.reset_visual_response_cache_for_testing()
        for name, value in self._env_backup.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        self._tmp.cleanup()

    @staticmethod
    def _reset_stores() -> None:
        from apps.api import artifact_store, document_jobs, document_render_worker
        from apps.api import report_snapshot, visual_producers
        from apps.api.routers import documentation as documentation_router
        from apps.api.research_runs import (
            reset_dataset_file_store_for_testing,
            reset_research_run_store_for_testing,
        )
        from apps.api.security_audit import reset_audit_for_testing
        from apps.api.session_store import reset_session_store_for_testing
        from apps.api.telemetry import reset_telemetry_for_testing

        reset_research_run_store_for_testing()
        reset_dataset_file_store_for_testing()
        artifact_store.reset_artifact_registry_for_testing()
        artifact_store.reset_artifact_object_store_for_testing()
        report_snapshot.reset_snapshot_registry_for_testing()
        document_jobs.reset_document_registry_for_testing()
        document_render_worker.reset_document_render_worker_for_testing()
        documentation_router.reset_documentation_service_for_testing()
        reset_session_store_for_testing()
        reset_audit_for_testing()
        reset_telemetry_for_testing()
        visual_producers.reset_visual_response_cache_for_testing()


# ── Сид-хелперы (прецедент PGV-10) ────────────────────────────────────


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _seed_run(
    run_id: str = RUN_ID, data_revision: int | None = DATA_REVISION
) -> None:
    from dataclasses import replace as dc_replace

    from apps.api.identity import DEFAULT_TENANT_ID, SubjectRef
    from apps.api.research_runs import ResearchRun, get_research_run_store

    run = ResearchRun(
        run_id=run_id,
        session_id=SESSION_ID,
        dataset_fingerprint="svis09" * 6,
        dataset_name="svis09-freeze-seed",
        target_column="value",
        created_at=_now(),
        last_active_at=_now(),
        status="active",
        owner_subject=SubjectRef.from_session(SESSION_ID).subject_id,
        tenant_id=DEFAULT_TENANT_ID,
        ownership="bound",
    )
    if data_revision is not None:
        run = dc_replace(run, context_id="ctx-svis09-1", data_revision=data_revision)
    get_research_run_store().upsert_run(run)


def _seed_session_object() -> None:
    from apps.api.session_store import (
        AnalysisSession,
        DatasetInfo,
        get_session_store,
    )

    session = AnalysisSession(session_id=SESSION_ID)
    session.run_id = RUN_ID
    session.dataset = DatasetInfo(
        dataset_id="svis09-ds",
        name="svis09-seed",
        rows=96,
        columns=2,
        size_label="4 KB",
        dataset_fingerprint="svis09" * 6,
    )
    session.data_revision = DATA_REVISION
    session.set_date_column("date")
    try:
        get_session_store().save(session)
    except Exception:  # noqa: BLE001 -- повторный сид в одном тесте
        pass


def _owner_subject():
    from apps.api.identity import SubjectRef

    return SubjectRef.from_session(SESSION_ID)


def _result_payload(view_id: str, result_ref: str, **overrides) -> dict:
    from apps.api.artifact_store import artifact_content_sha256, canonical_json_bytes
    from apps.api.print_schema import PRINT_RESULT_SCHEMA_VERSION

    data = overrides.pop(
        "data",
        {
            "columns": ["name", "dtype", "non_null", "nulls"],
            "rows": [
                {"name": "Оборот", "dtype": "float64", "non_null": 94, "nulls": 2}
            ],
        },
    )
    payload = {
        "schema_version": PRINT_RESULT_SCHEMA_VERSION,
        "view_id": view_id,
        "payload": {
            "kind": "html_table",
            "series_cap": None,
            "digest": artifact_content_sha256(canonical_json_bytes(data)),
            "digest_reason": None,
            "data": data,
        },
        "parameters": {
            "origin": "producer_freeze",
            "method": "tech_info",
            "parameters": {"selected_column": "Оборот"},
        },
        "units": [{"value": None, "reason": "dimensionless"}],
        "sampling": {
            "applicable": True,
            "mode": "full",
            "point_cap": None,
            "reason": None,
        },
        "warnings": overrides.pop("warnings", ["Проверьте пропуски в Оборот"]),
        "execution": {
            "execution_ref": f"exec-svis09-{view_id}",
            "result_ref": result_ref,
            "computed_at": overrides.pop("computed_at", None),
            "computed_at_reason": overrides.pop(
                "computed_at_reason", "producer_not_reported"
            ),
        },
    }
    payload.update(overrides)
    return payload


class Svis09HttpBase(_IsolationBase):
    """Общие сид-хелперы на СВОИХ данных (корпус svis09)."""

    def _freeze_visual_result(
        self, view_id: str = VIEW_ID, result_ref: str = "vr-svis09-1"
    ):
        from apps.api.visual_artifacts import freeze_visual_result

        _seed_run()
        _seed_session_object()
        return freeze_visual_result(
            RUN_ID,
            _owner_subject(),
            payload=_result_payload(view_id, result_ref),
            session_id=SESSION_ID,
        )

    def _post_visuals(self, **extra) -> dict:
        body = {"view_id": VIEW_ID, **extra}
        response = self.client.post(
            f"/v1/documentation/runs/{RUN_ID}/visuals",
            json=body,
            cookies={"cisstat_session_id": SESSION_ID},
        )
        return {"status": response.status_code, "body": response.json()}

    def _snapshot_payloads(self) -> dict:
        from apps.api.artifact_store import (
            get_artifact_object_store,
            get_artifact_registry,
        )

        registry = get_artifact_registry()
        store = get_artifact_object_store()
        out = {}
        for artifact in registry.list_artifacts(RUN_ID):
            if artifact.kind == "visual_print_snapshot":
                out[artifact.artifact_id] = json.loads(
                    store.read_bytes(artifact.storage_key).decode("utf-8")
                )
        return out

    def _snapshot_count(self) -> int:
        return len(self._snapshot_payloads())


# ═══ 1. Response-bound повтор: идентичный запрос не создаёт дубль ════


class TestResponseBoundRepeat(Svis09HttpBase):
    def test_repeat_identical_request_reuses_snapshot(self):
        self._freeze_visual_result()
        first = self._post_visuals(
            result_ref="vr-svis09-1",
            selection={"selected_column": "Оборот"},
        )
        self.assertEqual(first["status"], 202, first)
        second = self._post_visuals(
            result_ref="vr-svis09-1",
            selection={"selected_column": "Оборот"},
        )
        self.assertEqual(second["status"], 202)
        self.assertEqual(
            second["body"]["snapshot_artifact_id"],
            first["body"]["snapshot_artifact_id"],
        )
        self.assertEqual(
            second["body"]["print_revision_id"],
            first["body"]["print_revision_id"],
        )
        self.assertEqual(self._snapshot_count(), 1)

    def test_profile_change_creates_new_snapshot(self):
        # DoD «A4 после figure»: тот же вход, другой профиль -- другой
        # print input; прежний снапшот не переписывается.
        self._freeze_visual_result()
        figure = self._post_visuals(
            result_ref="vr-svis09-1", profile_id="figure-landscape"
        )
        a4 = self._post_visuals(
            result_ref="vr-svis09-1", profile_id="a4-portrait"
        )
        self.assertEqual(figure["status"], 202)
        self.assertEqual(a4["status"], 202)
        self.assertNotEqual(
            a4["body"]["snapshot_artifact_id"],
            figure["body"]["snapshot_artifact_id"],
        )
        snapshots = self._snapshot_payloads()
        profiles = {snap["print"]["profile_id"] for snap in snapshots.values()}
        self.assertEqual(profiles, {"figure-landscape", "a4-portrait"})

    def test_selection_change_creates_new_snapshot(self):
        # DoD «изменение легенды/selection»: другой selection -- другой
        # immutable print input.
        self._freeze_visual_result()
        first = self._post_visuals(
            result_ref="vr-svis09-1", selection={"selected_column": "Оборот"}
        )
        second = self._post_visuals(
            result_ref="vr-svis09-1", selection={"selected_column": "Дата"}
        )
        self.assertEqual(first["status"], 202)
        self.assertEqual(second["status"], 202)
        self.assertNotEqual(
            second["body"]["snapshot_artifact_id"],
            first["body"]["snapshot_artifact_id"],
        )


# ═══ 2. Привязка ДО создания артефакта ═══════════════════════════════


class TestBindingBeforeArtifact(Svis09HttpBase):
    def test_stale_expected_revision_conflicts_without_artifact(self):
        # DoD «гонка старого UI»: устаревшая ревизия -- 409, НИ одного
        # нового артефакта (частично обновлённый экран не связывается с
        # «последним» результатом другого ответа).
        self._freeze_visual_result()
        before = self._snapshot_count()
        outcome = self._post_visuals(
            result_ref="vr-svis09-1",
            expected_data_revision=DATA_REVISION - 1,
        )
        self.assertEqual(outcome["status"], 409, outcome)
        self.assertEqual(outcome["body"]["code"], "context_changed")
        self.assertEqual(self._snapshot_count(), before)

    def test_unknown_selection_key_rejected_before_artifact(self):
        self._freeze_visual_result()
        before = self._snapshot_count()
        outcome = self._post_visuals(
            result_ref="vr-svis09-1",
            selection={"color_scheme": "dark"},
        )
        self.assertEqual(outcome["status"], 422, outcome)
        self.assertEqual(outcome["body"]["code"], "invalid_selection")
        self.assertEqual(self._snapshot_count(), before)

    def test_missing_result_ref_is_honest_409_not_latest(self):
        # result_ref несуществующего ответа: честный 409
        # source_unavailable, НЕ тихая привязка к «последнему».
        self._freeze_visual_result(result_ref="vr-svis09-1")
        outcome = self._post_visuals(result_ref="vr-svis09-other")
        self.assertEqual(outcome["status"], 409, outcome)
        self.assertEqual(outcome["body"]["code"], "source_unavailable")


# ═══ 3. Честная binding-метка и полнота снапшота ═════════════════════


class TestSnapshotHonesty(Svis09HttpBase):
    def test_response_bound_marker_and_identity_embedded(self):
        self._freeze_visual_result()
        outcome = self._post_visuals(
            result_ref="vr-svis09-1",
            selection={"selected_column": "Оборот"},
        )
        self.assertEqual(outcome["status"], 202)
        snapshot = self._snapshot_payloads()[
            outcome["body"]["snapshot_artifact_id"]
        ]
        self.assertEqual(snapshot["print"]["profile_id"],"a4-portrait")
        self.assertEqual(snapshot["print"]["layout_version"],"pgv.science_sheet/1")
        self.assertEqual(snapshot["science_metadata"]["version"],"pgv.science_metadata/1")
        self.assertEqual(snapshot["binding"]["kind"], "response_bound")
        self.assertEqual(snapshot["binding"]["result_ref"], "vr-svis09-1")
        # Версионированный print identity вшит в снапшот.
        identity = snapshot["result"]["print_identity"]
        self.assertEqual(identity["version"], "pgv.print_identity/2")
        self.assertTrue(identity["digest"])
        self.assertEqual(identity["builder_version"], "visual_exports/10")

    def test_legacy_latest_marker_honest(self):
        # Клиент БЕЗ result_ref (legacy) -- честная метка latest, не
        # притворная response_bound.
        self._freeze_visual_result()
        outcome = self._post_visuals()
        self.assertEqual(outcome["status"], 202)
        snapshot = self._snapshot_payloads()[
            outcome["body"]["snapshot_artifact_id"]
        ]
        self.assertEqual(snapshot["binding"]["kind"], "latest")

    def test_snapshot_completeness_frozen_facts(self):
        self._freeze_visual_result()
        outcome = self._post_visuals(result_ref="vr-svis09-1")
        self.assertEqual(outcome["status"], 202)
        snapshot = self._snapshot_payloads()[
            outcome["body"]["snapshot_artifact_id"]
        ]
        # warnings -- из frozen факта (не пустая фабрикация).
        self.assertEqual(snapshot["warnings"], ["Проверьте пропуски в Оборот"])
        # provenance -- из durable-фактов.
        self.assertEqual(
            snapshot["provenance"]["dataset_fingerprint"], "svis09" * 6
        )
        self.assertEqual(
            snapshot["provenance"]["producer_origin"], "producer_freeze"
        )
        # computed_at unknown не заменён временем экспорта.
        self.assertIsNone(snapshot["times"]["computed_at"])
        self.assertEqual(
            snapshot["times"]["computed_at_reason"], "producer_not_reported"
        )
        self.assertNotEqual(
            snapshot["times"]["render_requested_at"],
            snapshot["times"]["computed_at"],
        )

    def test_counts_legend_honest_lift(self):
        from apps.api.artifact_store import artifact_content_sha256, canonical_json_bytes
        from apps.api.visual_artifacts import freeze_visual_result

        _seed_run()
        _seed_session_object()
        payload = _result_payload(VIEW_ID, "vr-svis09-1")
        payload["payload"]["data"] = {
            **payload["payload"]["data"],
            "counts": {"input_rows": 96, "valid_rows": 94},
            "legend_ordering": ["Дата", "Оборот"],
        }
        payload["payload"]["digest"] = artifact_content_sha256(
            canonical_json_bytes(payload["payload"]["data"])
        )
        freeze_visual_result(
            RUN_ID, _owner_subject(), payload=payload, session_id=SESSION_ID
        )
        outcome = self._post_visuals(result_ref="vr-svis09-1")
        self.assertEqual(outcome["status"], 202)
        snapshot = self._snapshot_payloads()[
            outcome["body"]["snapshot_artifact_id"]
        ]
        self.assertEqual(snapshot["counts"], {"input_rows": 96, "valid_rows": 94})
        self.assertEqual(snapshot["legend_ordering"], ["Дата", "Оборот"])


# ═══ 4. Совместимость истории: старые bytes/refs не меняются ═════════


class TestHistoricalCompatibility(Svis09HttpBase):
    def test_legacy_v1_snapshot_untouched_after_new_export(self):
        # Исторический v1-снапшот: РЕАЛЬНАЯ сборка прежним составом
        # (без print_identity -- прежняя сигнатура builder'а) -> прежний
        # producer-key; подделка payload не допускается. После v2-
        # экспортов legacy остаётся байт-в-байт тем же (DoD «restore»,
        # «старые bytes/refs не меняются»).
        from apps.api.artifact_store import get_artifact_object_store
        from apps.api.artifact_promotion import PromotionService
        from apps.api.visual_artifacts import (
            freeze_visual_print_snapshot,
            print_snapshot_producer_key,
        )
        from apps.api.visual_exports import build_visual_print_snapshot

        artifact = self._freeze_visual_result()
        store = get_artifact_object_store()
        result_payload = json.loads(
            store.read_bytes(artifact.storage_key).decode("utf-8")
        )
        legacy_payload = build_visual_print_snapshot(
            RUN_ID,
            site_view_id=VIEW_ID,
            result_artifact=artifact,
            result_payload=result_payload,
            render_requested_at="2026-12-01T12:00:00+00:00",
            date_column="date",
        )
        legacy_key = print_snapshot_producer_key(legacy_payload)
        self.assertFalse(legacy_key.startswith("pgv.print_snapshot:v2:"))
        legacy = freeze_visual_print_snapshot(
            RUN_ID,
            _owner_subject(),
            payload=legacy_payload,
            session_id=SESSION_ID,
        )
        legacy_bytes_before = store.read_bytes(legacy.storage_key)
        outcome = self._post_visuals(result_ref="vr-svis09-1")
        self.assertEqual(outcome["status"], 202)
        # Legacy не переписан и по-прежнему находим по СТАРОМУ ключу.
        legacy_bytes_after = store.read_bytes(legacy.storage_key)
        self.assertEqual(legacy_bytes_before, legacy_bytes_after)
        promotion = PromotionService.create_default()
        self.assertIsNotNone(
            promotion.find_by_producer(RUN_ID, legacy_key)
        )


if __name__ == "__main__":
    unittest.main()
