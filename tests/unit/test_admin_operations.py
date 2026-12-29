"""Stale session hints are ignored only for explicitly removed job identifiers."""
from types import SimpleNamespace
import unittest
from apps.api.research_workspace import _idle,WorkspaceConflict

class OperationHints(unittest.TestCase):
    def session(self,jobs):return SimpleNamespace(modeling_artifacts={'model_jobs':jobs})
    def test_removed_hint_does_not_block_but_another_active_hint_still_does(self):
        session=self.session({'removed':{'status':'running'}})
        _idle(session,{'removed'})
        with self.assertRaises(WorkspaceConflict):_idle(session)
        session.modeling_artifacts['model_jobs']['other']={'status':'running'}
        with self.assertRaises(WorkspaceConflict):_idle(session,{'removed'})
    def test_job_identifier_is_not_inferred_from_untrusted_payload(self):
        session=self.session({'other':{'status':'uncertain','external_id':'removed'}})
        with self.assertRaises(WorkspaceConflict):_idle(session,{'removed'})
