"""Missing deployment transport must not create an AUTH-13 render reservation."""

import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from apps.api.authentication.context import AuthHTTPException
from apps.api.document_jobs import DocumentJobRecord, PostgresDocumentRegistry
from apps.api.workers.bridge import register_render


class PrintTransportAdmission(unittest.TestCase):
    def exercise(self, env, *, print_job=True, foreign=False):
        job = DocumentJobRecord(
            job_id="djob-transport-test", run_id="RUN-TRANSPORT",
            snapshot_id="", format="png", redaction_profile="default",
            revision_id="prev-test", state="queued",
            print_revision_id="prev-test" if print_job else None,
            basis_artifact_id="artifact-test",
        )
        registry = Mock(spec=PostgresDocumentRegistry)
        auth = Mock()
        context = SimpleNamespace(account_id="account-one", plan_expires_at=None)
        subject = SimpleNamespace(account_id="account-two" if foreign else "account-one")
        bindings = {"api:POST:/test": SimpleNamespace(operation_id=(
            "documentation.request_print_rendition" if print_job
            else "documentation.request_rendition"))}
        with patch.dict(os.environ, {"CISSTAT_PNG_RENDERER_IPC": "", "CISSTAT_PNG_RENDERER_URL": "", **env}), \
             patch("apps.api.workers.bridge.enabled", return_value=True), \
             patch("apps.api.workers.bridge.ctx", return_value=context), \
             patch("apps.api.workers.bridge.authority", return_value=auth), \
             patch("apps.api.access_registry.REGISTRY", SimpleNamespace(bindings=bindings)):
            try:
                register_render(registry, job, subject)
                error = None
            except AuthHTTPException as exc:
                error = exc
        return error, auth, registry

    def test_missing_or_blank_transport_refuses_before_admission(self):
        for env in ({}, {"CISSTAT_PNG_RENDERER_IPC": "  ", "CISSTAT_PNG_RENDERER_URL": "\t"}):
            with self.subTest(env=env):
                error, auth, registry = self.exercise(env)
                self.assertIsNotNone(error)
                self.assertEqual(error.status_code, 503)
                self.assertEqual(error.detail["code"], "renderer_transport_unconfigured")
                auth.admit.assert_not_called()
                registry.register_job.assert_not_called()

    def test_explicit_uds_and_legacy_tcp_still_use_normal_admission(self):
        for env in ({"CISSTAT_PNG_RENDERER_IPC": "/run/cisstat-renderer/render.sock"},
                    {"CISSTAT_PNG_RENDERER_URL": "http://127.0.0.1:8907"}):
            with self.subTest(env=env):
                error, auth, _ = self.exercise(env)
                self.assertIsNone(error)
                auth.admit.assert_called_once()

    def test_foreign_account_is_denied_before_transport_disclosure(self):
        error, auth, _ = self.exercise({}, foreign=True)
        self.assertEqual(error.status_code, 404)
        auth.admit.assert_not_called()

    def test_python_document_render_does_not_require_container_transport(self):
        error, auth, _ = self.exercise({}, print_job=False)
        self.assertIsNone(error)
        auth.admit.assert_called_once()


if __name__ == "__main__":
    unittest.main()
