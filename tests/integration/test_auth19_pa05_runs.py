"""PA05 real scoped SQL, no-touch/probe privacy, raw restore keeps run/claims."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch, Mock
from starlette.requests import Request
from fastapi import HTTPException, Response
import pandas as pd
from apps.api.personal_account.readers import PersonalAccountReadService
from apps.api.research_runs import DatasetFileStore, ResearchRun
from apps.api.session_store import MemorySessionStore
from apps.api.routers import progress
from tests.integration.test_pa01_readers import Pa01Fixture, DemoRunsTests
from tests.integration.test_auth04_sessions import ORIGIN

class Pa05RunCleanup:
    def setUp(self):
        super().setUp()
        self._pa05_run_ids = []
        self.addCleanup(self._clear_pa05_runs)

    def _clear_pa05_runs(self):
        # Only rows created by this disposable-DB case; no truncate/global clear.
        import psycopg
        from tests.integration.test_pa01_readers import DSN
        if self._pa05_run_ids:
            with psycopg.connect(DSN, autocommit=True) as c:
                c.execute("DELETE FROM public.research_runs WHERE run_id=ANY(%s)", (self._pa05_run_ids,))

    def seed_run(self, **kwargs):
        run = super().seed_run(**kwargs)
        self._pa05_run_ids.append(run.run_id)
        return run

    def seed_demo_run(self, **kwargs):
        run = super().seed_demo_run(**kwargs)
        self._pa05_run_ids.append(run.run_id)
        return run

class Pa05ScopedTests(Pa05RunCleanup, Pa01Fixture):
    def test_scoped_bounded_probe_and_member_no_touch(self):
        for i in range(23):
            run=self.seed_run(minutes_ago=i)
            self.run_store.upsert_run(replace(run,dataset_fingerprint='a'*64))
        foreign=self.seed_run(account=self.other_account)
        self.run_store.upsert_run(replace(foreign,dataset_fingerprint='b'*64))
        probe=Mock(return_value='available')
        reader=PersonalAccountReadService(self.store,self.run_store,clock=lambda:self.now,source_probe=probe)
        tables=('auth_sessions','auth_wallet_lots','auth_resource_budgets','auth_reservations','auth_analysis_claims','auth_memberships')
        before=self.snapshot(*tables);objects=self.schema_objects()
        first=reader.runs(self.token,ORIGIN)
        self.assertEqual(len(first['rows']),20);self.assertEqual(probe.call_count,20)
        self.assertTrue(all(call.args==('a'*64,) for call in probe.call_args_list))
        second=reader.runs(self.member_token,ORIGIN,cursor=first['next_cursor'])
        self.assertEqual(len(second['rows']),3)
        self.assertFalse(set(r['run_id'] for r in first['rows'])&set(r['run_id'] for r in second['rows']))
        self.assertTrue(all(r['working_data']=='raw_available' for r in first['rows']))
        self.assertEqual(before,self.snapshot(*tables));self.assertEqual(objects,self.schema_objects())

    def test_probe_failure_is_unknown_not_empty_or_false_success(self):
        self.seed_run()
        reader=PersonalAccountReadService(self.store,self.run_store,clock=lambda:self.now,source_probe=Mock(side_effect=OSError('private server path')))
        row=reader.runs(self.token,ORIGIN)['rows'][0]
        self.assertEqual(row['working_data'],'unknown')
        self.assertEqual(next(a for a in row['availability'] if a['action']=='restore')['state'],'unknown')
        self.assertNotIn('private server path',str(row))

    def test_real_raw_restore_keeps_run_and_never_issues_analysis_claim(self):
        with TemporaryDirectory() as d:
            files=DatasetFileStore(d);fingerprint=files.save_upload(b'value\n1\n2\n',filename='saved.csv',rows=99999,columns=1,size_label='old metadata')
            original=self.seed_run(status='paused')
            original=replace(original,dataset_fingerprint=fingerprint,dataset_name='saved.csv')
            self.run_store.upsert_run(original)
            sessions=MemorySessionStore()
            request=Request({'type':'http','method':'POST','path':f'/v1/progress/runs/{original.run_id}/restore','headers':[]})
            request.state._auth11_admission=SimpleNamespace(caps=SimpleNamespace(max_dataset_rows=2))
            before=self.snapshot('auth_analysis_claims','auth_resource_budgets','auth_reservations')
            with patch.object(progress,'_require_store',return_value=self.run_store),patch.object(progress,'_authorized_run',return_value=original),patch.object(progress,'get_dataset_file_store',return_value=files),patch.object(progress,'get_session_store',return_value=sessions):
                result=progress.restore_run.__wrapped__(request,Response(),original.run_id)
            self.assertEqual(result.run_id,original.run_id);self.assertEqual(result.mode,'raw');self.assertEqual(result.dataset['rows'],2)
            saved=self.run_store.get_run(original.run_id)
            self.assertEqual(saved.status,'active');self.assertNotEqual(saved.session_id,original.session_id)
            restored=sessions.get(saved.session_id)
            self.assertEqual(restored.run_id,original.run_id);self.assertEqual(len(restored.dataframe),2)
            self.assertEqual(len(self.run_store.list_events(original.run_id)),1)
            self.assertEqual(before,self.snapshot(*before))

class Pa05DemoTests(Pa05RunCleanup, DemoRunsTests):
    def test_no_history_never_probes_sources_or_returns_other_session(self):
        own=self.seed_demo_run(session_id='pa05-current')
        self.seed_demo_run(session_id='pa05-other')
        probe=Mock(side_effect=AssertionError('forbidden file probe'))
        self.reader._source_probe=probe
        view=self.reader.runs(self.token,ORIGIN,current_session_id='pa05-current')
        self.assertEqual([r['run_id'] for r in view['rows']],[own.run_id])
        self.assertEqual(view['history_mode'],'current_session_only')
        self.assertEqual(view['rows'][0]['working_data'],'session_pointer')
        self.assertEqual(next(a for a in view['rows'][0]['availability'] if a['action']=='restore')['state'],'blocked')
        probe.assert_not_called()

class RawRestoreGuardTests(unittest.TestCase):
    def test_actual_frame_denied_before_any_working_state_change(self):
        request=Request({'type':'http','method':'POST','path':'/v1/progress/runs/RUN-00000001/restore','headers':[]})
        request.state._auth11_admission=SimpleNamespace(caps=SimpleNamespace(max_dataset_rows=2),context=SimpleNamespace(subject_id='s',auth_method='auth_session',tenant_id='t',request_id='test'),operation_id='progress.restore_run')
        run=ResearchRun(run_id='RUN-00000001',status='paused',dataset_fingerprint='a'*64,dataset_name='a.csv')
        store=Mock();store.list_events.return_value=[];files=Mock();files.load_run_source.return_value=None;files.load.return_value=SimpleNamespace(data=b'a\n1\n2\n3\n',meta={})
        with patch.object(progress,'_require_store',return_value=store),patch.object(progress,'_authorized_run',return_value=run),patch.object(progress,'get_dataset_file_store',return_value=files),patch.object(progress,'read_uploaded_file',return_value=(pd.DataFrame({'a':[1,2,3]}),'.csv')),patch.object(progress,'get_session_store') as sessions:
            response=Response()
            with self.assertRaises(HTTPException) as caught:progress.restore_run.__wrapped__(request,response,'RUN-00000001')
            self.assertEqual(caught.exception.status_code,402)
            self.assertEqual(caught.exception.detail['code'],'dataset_limit_exceeded')
            store.supersede_active_runs.assert_not_called();store.commit_event_batch.assert_not_called();sessions.assert_not_called()
            self.assertNotIn('set-cookie',response.headers)

def load_tests(loader,tests,pattern):
    suite=unittest.TestSuite()
    for cls in (Pa05ScopedTests,Pa05DemoTests,RawRestoreGuardTests):
        for name in cls.__dict__:
            if name.startswith('test_'):suite.addTest(cls(name))
    return suite
