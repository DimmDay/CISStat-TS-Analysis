"""PA05: source status is metadata-only; actual raw DataFrame guarded before writes."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch, Mock

from fastapi import HTTPException, Response
import pandas as pd
from starlette.requests import Request
from apps.api.personal_account import contracts as pc
from apps.api.research_runs import DatasetFileStore, ResearchRun
from apps.api.routers import progress
from tests.unit.test_auth19_pa01_contracts import RUN


class RunProjectionTests(unittest.TestCase):
    def test_source_availability_preserves_history_and_completed_barriers(self):
        for state, expected in [('available','allowed'),('missing','blocked'),('unknown','unknown')]:
            row=pc.runs_row(RUN,current_session_id=None,history_allowed=True,source_state=state)
            self.assertEqual(row['working_data'],{'available':'raw_available','missing':'source_missing','unknown':'unknown'}[state])
            self.assertEqual(next(x for x in row['availability'] if x['action']=='restore')['state'],expected)
            pc.RunRow.model_validate(row)
        for status,history in [('completed',True),('active',False)]:
            row=pc.runs_row({**RUN,'status':status},current_session_id=None,history_allowed=history,source_state='available')
            self.assertEqual(next(x for x in row['availability'] if x['action']=='restore')['state'],'blocked')

    def test_current_pointer_is_a_hint_and_no_secrets_in_wire(self):
        row=pc.runs_row(RUN,current_session_id=RUN['session_id'],history_allowed=False,source_state='missing')
        self.assertEqual(row['working_data'],'session_pointer')
        self.assertNotIn('session_id',json.dumps(row))
        self.assertNotIn('fingerprint',json.dumps(row))


class SourceProbeTests(unittest.TestCase):
    def test_no_dataset_bytes_are_read_and_missing_corrupt_are_distinct(self):
        with TemporaryDirectory() as d:
            store=DatasetFileStore(d)
            fingerprint=store.save_upload(b'a,b\n1,2\n',filename='a.csv',rows=1,columns=2,size_label='8 B')
            data=Path(d)/'uploads'/f'{fingerprint}.csv'
            with patch.object(Path,'read_bytes',side_effect=AssertionError('dataset read')):
                self.assertEqual(store.source_status(fingerprint),'available')
                data.unlink()
                self.assertEqual(store.source_status(fingerprint),'missing')
                (Path(d)/'uploads'/f'{fingerprint}.meta.json').write_text('{')
                self.assertEqual(store.source_status(fingerprint),'unknown')

    def test_invalid_fingerprint_does_not_escape_or_create_directories(self):
        with TemporaryDirectory() as d:
            store=DatasetFileStore(Path(d)/'absent')
            self.assertEqual(store.source_status('../../sensitive'),'unknown')
            self.assertEqual(store.source_status('a'*64),'missing')
            self.assertFalse((Path(d)/'absent').exists())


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

if __name__=='__main__':unittest.main()
