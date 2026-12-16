"""Display selection must describe the shown modeling result, never workflow status."""
import unittest
from apps.api.modeling_print import apply_snapshot, validate_selection
from apps.api.visual_producers import build_visual_result_payload

class ModelingPrintTests(unittest.TestCase):
 def data(self,view,response,params=None):
  return build_visual_result_payload(view,response,result_ref='shown-result',computed_at=None,params=params)['payload']['data']
 def snapshot(self):
  return {'display':{},'method':{},'science_metadata':{'subject':{},'coverage':{},'notes':[]}}
 def test_trace_group_is_filtered_and_evidence_preserved(self):
  d=self.data('modeling.traceability.cards',{'traceability':{'nodes':[{'group':'eda','label':'ACF','evidence':'saved','status':'done'},{'group':'validation','label':'Missing','status':'warning'}]}})
  s=apply_snapshot(self.snapshot(),d,'modeling.traceability.cards',{'node_filter':'eda'})
  rows=s['display']['sections'][0]['shared_table']['rows']
  self.assertEqual(len(rows),1);self.assertEqual(rows[0]['label'],'ACF');self.assertEqual(rows[0]['evidence'],'saved')
 def test_stage_result_not_pipeline_status_and_null_not_zero(self):
  d=self.data('modeling.workflow.overview',{'ranking':[{'model_id':'m','metrics':{'rmse':2,'mase':None}}]}, {'modeling_stage':'comparison'})
  s=apply_snapshot(self.snapshot(),d,'modeling.workflow.overview',{'modeling_stage':'comparison'})
  text=str(s['display']['sections']);self.assertIn('rmse',text);self.assertIn('2',text);self.assertNotIn("'stage':",text)
 def test_invalid_group_stage_and_wrong_result_are_rejected(self):
  for view,sel in [('modeling.traceability.cards',{'node_filter':'invented'}),('modeling.workflow.overview',{'modeling_stage':'invented'})]:
   with self.assertRaises(ValueError):validate_selection(view,sel)
  d=self.data('modeling.workflow.overview',{'strategy':'single'},{'modeling_stage':'tuning'})
  with self.assertRaises(ValueError):apply_snapshot(self.snapshot(),d,'modeling.workflow.overview',{'modeling_stage':'model_card'})
 def test_selected_oof_model_controls_metadata(self):
  d=self.data('modeling.backtest.oof',{'backtests':{'a':{'model_name':'First','folds':[]},'b':{'model_name':'Shown','oof_predictions':[{'label':'2025-01-01','actual':2,'predicted':3}]}}})
  s=apply_snapshot(self.snapshot(),d,'modeling.backtest.oof',{'model':'b'})
  self.assertIn('Shown',s['display']['title']);self.assertEqual(s['science_metadata']['coverage']['displayed_points'],1)
  with self.assertRaises(ValueError):apply_snapshot(self.snapshot(),d,'modeling.backtest.oof',{'model':'missing'})

 def test_legacy_source_is_not_silently_substituted(self):
  with self.assertRaises(ValueError):apply_snapshot(self.snapshot(),{},'modeling.workflow.overview',{'modeling_stage':'comparison'})

 def test_baseline_risk_filter_matches_ui_and_keeps_only_shown_rows(self):
  validate_selection('modeling.workflow.overview',{'modeling_stage':'comparison','baseline_filter':'risk'})
  d=self.data('modeling.workflow.overview',{'ranking':[{'model_name':'allowed','baseline_eligible':True},{'model_name':'risk','baseline_eligible':False}]},{'modeling_stage':'comparison'})
  s=apply_snapshot(self.snapshot(),d,'modeling.workflow.overview',{'modeling_stage':'comparison','baseline_filter':'risk'})
  rows=s['display']['sections'][0]['shared_table']['rows']
  self.assertEqual([r['model_name'] for r in rows],['risk'])
