"""Research lifecycle: real state roundtrip, tombstones and stale-write fences."""
from copy import deepcopy
from dataclasses import replace
import unittest

import pandas as pd

from apps.api.research_runs import MemoryResearchRunStore, ResearchRun
from apps.api.session_store import AnalysisSession, DatasetInfo, MemorySessionStore
from apps.api.research_workspace import (
    WorkspaceConflict, encode_workspace, decode_workspace, run_guard,
    save_current, restore_workspace, delete_research,
)


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.runs = MemoryResearchRunStore()
        self.sessions = MemorySessionStore()
        self.session = AnalysisSession('original', owner_account_id='00000000-0000-0000-0000-000000000007',
                                       tenant_id='tenant', owner_subject='author')
        from uuid import uuid4
        self.session.run_id = 'RUN-legacy-' + uuid4().hex[:12]
        self.session.dataset = DatasetInfo(dataset_id='d', name='saved.csv', rows=2, columns=2, size_label='1 KB')
        self.session.dataframe = pd.DataFrame({
            'date': pd.to_datetime(['2026-01-01', '2026-01-02']),
            'value': [1.2345678901234567, 2.0],
        })
        self.session.data_revision = 7
        self.session.last_active_stage = 'modeling'
        self.session.target_column = 'value'
        self.session.preprocessing_transformations = {'log': {'column': 'value'}}
        self.session.modeling_artifacts = {'backtests': {'ARIMA': {'rmse': 0.125}}}
        self.sessions.save(self.session)
        self.run = ResearchRun(run_id=self.session.run_id, session_id='original',
            owner_account_id='00000000-0000-0000-0000-000000000007', tenant_id='tenant', owner_subject='author',
            ownership='bound', ownership_version=1,
            context_id=self.session.current_context_id(), data_revision=7)
        self.runs.upsert_run(self.run)

    def test_lossless_frame_and_all_serialized_work_survive(self):
        encoded = encode_workspace(self.session)
        restored = decode_workspace(encoded)
        pd.testing.assert_frame_equal(restored.dataframe, self.session.dataframe)
        self.assertEqual(restored.preprocessing_transformations, self.session.preprocessing_transformations)
        self.assertEqual(restored.modeling_artifacts, self.session.modeling_artifacts)
        self.assertEqual(restored.data_revision, 7)
        self.assertEqual(restored.last_active_stage, 'modeling')

    def test_save_survives_session_expiry_and_rotates_cookie_identity_only(self):
        save_current(self.runs, self.sessions, self.run.run_id, 'original')
        self.sessions.delete('original')
        result = restore_workspace(self.runs, self.sessions, self.run.run_id)
        self.assertNotEqual(result.session_id, 'original')
        self.assertEqual(result.run_id, self.run.run_id)
        self.assertEqual(result.owner_account_id, '00000000-0000-0000-0000-000000000007')
        pd.testing.assert_frame_equal(result.dataframe, self.session.dataframe)
        self.assertEqual(self.runs.get_run(self.run.run_id).session_id, result.session_id)

    def test_existing_research_can_continue_from_retained_session(self):
        result = restore_workspace(self.runs, self.sessions, self.run.run_id)
        self.assertEqual(result.modeling_artifacts, self.session.modeling_artifacts)
        self.assertIsNot(result, self.session)

    def test_missing_and_stale_state_do_not_silently_restore_raw(self):
        save_current(self.runs, self.sessions, self.run.run_id, 'original')
        self.sessions.delete('original')
        self.runs.upsert_run(replace(self.run, context_id='changed', data_revision=8))
        with self.assertRaises(WorkspaceConflict):
            restore_workspace(self.runs, self.sessions, self.run.run_id)
        self.assertEqual(self.runs.get_run(self.run.run_id).session_id, 'original')

    def test_wrong_session_cannot_save_and_completed_cannot_resume(self):
        with self.assertRaises(WorkspaceConflict):
            save_current(self.runs, self.sessions, self.run.run_id, 'other')
        self.runs.upsert_run(replace(self.run, status='completed'))
        with self.assertRaises(WorkspaceConflict):
            restore_workspace(self.runs, self.sessions, self.run.run_id)

    def test_delete_blocks_every_read_and_resurrection(self):
        save_current(self.runs, self.sessions, self.run.run_id, 'original')
        delete_research(self.runs, self.sessions, self.run.run_id, 'author')
        self.assertIsNone(self.runs.get_run(self.run.run_id))
        self.assertNotIn(self.run.run_id, [r.run_id for r in self.runs.list_runs()])
        self.assertEqual(self.runs.list_runs_scoped(account_id='00000000-0000-0000-0000-000000000007', tenant_id='tenant')[0], [])
        self.assertIsNone(self.sessions.get('original'))
        with self.assertRaises(WorkspaceConflict):
            self.runs.upsert_run(self.run)
        with self.assertRaises(WorkspaceConflict):
            restore_workspace(self.runs, self.sessions, self.run.run_id)

    def test_busy_research_rejects_save_resume_and_delete(self):
        self.session.modeling_artifacts['model_jobs'] = {'j': {'status': 'running'}}
        for operation in (
            lambda: save_current(self.runs, self.sessions, self.run.run_id, 'original'),
            lambda: restore_workspace(self.runs, self.sessions, self.run.run_id),
            lambda: delete_research(self.runs, self.sessions, self.run.run_id, 'author'),
        ):
            with self.assertRaises(WorkspaceConflict): operation()
        self.assertIsNotNone(self.runs.get_run(self.run.run_id))

    def test_failed_session_write_rolls_back_run_ledger_and_workspace(self):
        from unittest.mock import patch
        original = self.runs.get_run(self.run.run_id)
        with patch.object(self.sessions, 'save', side_effect=RuntimeError('session unavailable')):
            with self.assertRaises(RuntimeError):
                restore_workspace(self.runs,self.sessions,self.run.run_id)
        self.assertEqual(self.runs.get_run(self.run.run_id),original)
        self.assertEqual(self.runs.list_events(self.run.run_id),[])

    def test_restore_guard_runs_before_session_or_run_changes(self):
        def denied(session): raise ValueError('dataset limit')
        with self.assertRaises(ValueError):
            restore_workspace(self.runs, self.sessions, self.run.run_id, validate=denied)
        self.assertEqual(self.runs.get_run(self.run.run_id), self.run)
        self.assertEqual(list(self.sessions._sessions), ['original'])



class CompatibilityTests(unittest.TestCase):
    def test_workspace_compatibility_refuses_unaware_images_and_bad_probes(self):
        from unittest.mock import patch
        from scripts.arp04.runtime_compat import require_workspace_compatible
        with patch('scripts.arp04.runtime_compat.image_supported',return_value=False):
            with self.assertRaises(ValueError):
                require_workspace_compatible([], 'sha256:'+'1'*64, lambda cmd:'{"research_workspaces":1}')
        require_workspace_compatible([], 'unused', lambda cmd:'{"research_workspaces":0}')
        for raw in ('{}','{"research_workspaces":true}','{"research_workspaces":-1}'):
            with self.assertRaises(ValueError): require_workspace_compatible([], 'unused', lambda cmd:raw)

if __name__ == '__main__': unittest.main()
