"""Real protected adapter/Execution/child/validators/publication; in-memory authority double.

PDF/PNG bytes are controlled fixtures, not a Chromium or PostgreSQL certificate.
Only the remote pure renderer and SQL authority are substituted.
"""
from contextlib import ExitStack
from dataclasses import replace
from datetime import UTC, datetime, timedelta
import hashlib
import io
import os
from pathlib import Path
import zipfile
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from apps.api.document_jobs import DocumentDeliveryService
from apps.api.document_render_worker import DocumentRenderWorker
from apps.api.png_renderer_client import RendererBadOutput
from apps.api.workers.authority import Claim
from apps.api.workers.bridge import render_descriptor
from apps.api.workers.execution import PUBLISHING
from tests.api import test_modeling_png as base
from tests.api import test_modeling_collections as collection


def render_fixture(payload, url, timeout, ipc_socket=None, enabled=True):
    """Importable pure child target: no registry, authority, DB or request objects."""
    mode, count = url.split(':')
    if mode == 'transport-error':
        raise RendererBadOutput('unverified remote transport output')
    if mode == 'plain':
        from tests.unit.test_modeling_page_sets import package
        return package(payload)
    from tests.unit.test_modeling_collections import package
    raw = package(payload, payload['options']['output_format'], int(count))
    if mode == 'broken':
        return b'not a renderer archive'
    if mode in ('missing', 'manifest-list'):
        out = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(raw)) as z, zipfile.ZipFile(out, 'w') as dst:
            for name in z.namelist():
                if mode != 'missing' or not name.startswith('volume-002'):
                    dst.writestr(name, b'[]' if mode == 'manifest-list' and name == 'manifest.json' else z.read(name))
        return out.getvalue()
    return raw


class ProjectionAuthority:
    """Test double for SQL projection, retaining proof/publication/cancel invariants."""
    def __init__(self, service, job, *, cancel=False):
        self.service, self.job = service, job
        self.state = 'queued'
        self.cancel = cancel
        self.publications = 0
        self.stop_codes = []
        self.uncertain_calls = 0
        now = datetime.now(UTC)
        self.claim_value = Claim(uuid4(), 1, 0, 'render', now + timedelta(seconds=60),
                                 now + timedelta(seconds=60), uuid4())

    def find(self, kind, jid):
        assert kind == 'render' and jid == self.job.job_id
        return dict(worker_id=self.claim_value.worker_id, phase=0, state=self.state,
                    descriptor=render_descriptor(self.job))

    def claim(self, worker_id, *, phase, lease_seconds):
        assert worker_id == self.claim_value.worker_id and phase == 0
        self.state = 'rendering'
        return self.claim_value

    def seal_stop(self, claim, proof, *, remote_unknown=False, **kwargs):
        assert claim == self.claim_value
        return dict(stopped=proof.stopped, pid=proof.pid, exit_code=proof.exit_code,
                    outcome=proof.outcome, remote_unknown=remote_unknown, **kwargs)

    def pulse(self, claim):
        assert claim == self.claim_value

    def project(self, claim, publisher):
        assert claim == self.claim_value
        publisher(None)

    def publish(self, claim, proof, *, publisher, result_digest, final, actual_cu):
        assert PUBLISHING.get() and final and actual_cu == 0
        assert proof['stopped'] and proof['exit_code'] == 0 and not proof['remote_unknown']
        assert len(result_digest) == 64
        if self.cancel:
            current = self.service.registry.get_job(self.job.job_id)
            self.service.registry.update_job(replace(current, state='cancelled'))
            raise HTTPException(409, {'code': 'worker_fenced'})
        publisher(None)
        self.publications += 1
        self.state = 'completed'

    def stopped(self, claim, proof, *, code):
        assert proof['stopped'] and not proof['remote_unknown']
        self.stop_codes.append(code)
        current = self.service.registry.get_job(self.job.job_id)
        if current.state != 'cancelled':
            self.service.registry.update_job(replace(current, state='failed', error_code=code))
            self.state = 'failed'

    def uncertain(self, worker_id, *, expected_fence):
        assert worker_id == self.claim_value.worker_id and expected_fence == 1
        self.uncertain_calls += 1
        self.state = 'uncertain'

    def reconcile(self):
        return dict(pending_expired=0, uncertain=0, confirmed_stopped=0)


class ModelingPdfBridge(base._IsolationBase):
    post = base.ModelingPngHttp.post
    prepare = collection.ModelingCollectionLifecycle.prepare

    def execute(self, fmt='pdf', count=5, mode='valid', cancel=False):
        self.body = {**self.prepare(), 'format': fmt}
        reply = self.post(self.body)
        self.assertEqual(reply.status_code, 202, reply.text)
        self.service = DocumentDeliveryService.create_default()
        self.job = self.service.registry.get_job(reply.json()['job']['job_id'])
        self.auth = ProjectionAuthority(self.service, self.job, cancel=cancel)
        from types import SimpleNamespace
        client = SimpleNamespace(base_url=f'{mode}:{count}', timeout_s=30, enabled=True, ipc_socket='')
        worker = DocumentRenderWorker(service=self.service, png_renderer=client,
                                      worker_authority=self.auth, render_timeout=30)
        self.stage_guard = []
        original_stage = self.service.objects.stage_bytes
        def guarded_stage(*args, **kwargs):
            self.stage_guard.append(PUBLISHING.get())
            return original_stage(*args, **kwargs)
        with ExitStack() as stack:
            stack.enter_context(patch.dict(os.environ, {'CISSTAT_WORKER_PROOF_DIR': str(Path(self._tmp.name) / 'proofs')}))
            stack.enter_context(patch('apps.api.workers.bridge.enabled', return_value=True))
            stack.enter_context(patch('apps.api.workers.render.print_bytes', render_fixture))
            stack.enter_context(patch.object(self.service.objects, 'stage_bytes', side_effect=guarded_stage))
            self.report = worker.run_once()
        return self.service.registry.get_job(self.job.job_id)

    def ready_download(self, *, fmt, count, actual, mode='valid'):
        job = self.execute(fmt, count, mode)
        self.assertEqual(job.state, 'ready', (job.error_code, self.report))
        self.assertEqual((self.report['ready'], self.report['failed']), (1, 0))
        self.assertEqual(self.auth.publications, 1)
        self.assertEqual(self.auth.stop_codes, [])
        self.assertTrue(self.stage_guard and all(self.stage_guard))
        rendition = self.service.registry.get_rendition(job.rendition_id)
        self.assertEqual(rendition.format, actual)
        download = self.client.get(f'/v1/documentation/renditions/{rendition.rendition_id}/content',
                                   cookies={'cisstat_session_id': base.SESSION_ID})
        self.assertEqual(download.status_code, 200)
        self.assertEqual(download.headers['content-type'], 'application/pdf' if actual == 'pdf' else 'application/zip')
        self.assertTrue(download.content.startswith(b'%PDF-' if actual == 'pdf' else b'PK'))
        self.assertEqual(hashlib.sha256(download.content).hexdigest(), rendition.content_sha256)
        metadata = self.service.registry.find_print_rendition(job.print_revision_id, 'json', job.redaction_profile)
        self.assertIsNotNone(metadata)
        replay = self.post(self.body)
        self.assertEqual(replay.json()['job']['job_id'], job.job_id)

    def test_single_pdf_ready_guarded_download_replay(self):
        self.ready_download(fmt='pdf', count=5, actual='pdf')

    def test_multivolume_pdf_ready_guarded_download_replay(self):
        self.ready_download(fmt='pdf', count=21, actual='zip')

    def test_multivolume_png_ready_guarded_download_replay(self):
        self.ready_download(fmt='png', count=21, actual='zip')

    def test_plain_png_page_set_keeps_existing_validator(self):
        self.ready_download(fmt='png', count=5, actual='zip', mode='plain')

    def test_corrupt_pdf_is_terminal_bad_output_without_staging(self):
        job = self.execute(mode='broken')
        self.assertEqual((job.state, job.error_code), ('failed', 'renderer_bad_output'))
        self.assertEqual(self.report['failed'], 1)
        self.assertEqual(self.auth.stop_codes, ['renderer_bad_output'])
        self.assertEqual(self.auth.publications, 0)
        self.assertEqual(self.stage_guard, [])
        self.assertFalse(job.rendition_id)

    def test_missing_png_volume_is_terminal_bad_output_without_staging(self):
        job = self.execute('png', 21, 'missing')
        self.assertEqual((job.state, job.error_code), ('failed', 'renderer_bad_output'))
        self.assertEqual(self.report['failed'], 1)
        self.assertEqual(self.stage_guard, [])
        self.assertEqual(self.auth.stop_codes, ['renderer_bad_output'])

    def test_non_object_manifest_is_bad_output_without_staging(self):
        job = self.execute('png', 21, 'manifest-list')
        self.assertEqual((job.state, job.error_code), ('failed', 'renderer_bad_output'))
        self.assertEqual(self.report['failed'], 1)
        self.assertEqual(self.auth.stop_codes, ['renderer_bad_output'])
        self.assertEqual(self.stage_guard, [])

    def test_unverified_remote_failure_keeps_uncertain_and_never_publishes(self):
        job = self.execute(mode='transport-error')
        self.assertEqual(self.auth.state, 'uncertain')
        self.assertEqual(self.auth.uncertain_calls, 1)
        self.assertEqual(self.auth.stop_codes, [])
        self.assertEqual(self.stage_guard, [])
        self.assertEqual(job.state, 'rendering')
        self.assertEqual(self.report['ready'], 0)

    def test_cancel_before_publication_preserves_cancelled_without_staging(self):
        job = self.execute(cancel=True)
        self.assertEqual(job.state, 'cancelled')
        self.assertFalse(job.rendition_id)
        self.assertEqual(self.auth.publications, 0)
        self.assertEqual(self.stage_guard, [])
