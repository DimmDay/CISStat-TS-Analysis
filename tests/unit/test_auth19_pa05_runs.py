"""PA05 lightweight contracts/source probes; raw handler guard lives in native tests."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from apps.api.personal_account import contracts as pc
from apps.api.research_runs import DatasetFileStore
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


if __name__=='__main__':unittest.main()
