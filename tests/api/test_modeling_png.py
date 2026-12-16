"""Frozen modeling selection -> real export HTTP -> worker payload. Unittest CI, no pytest dependency."""
import json, os
from pathlib import Path
from tests.api.test_svis09_export_binding_http import _IsolationBase,_seed_run,_seed_session_object,_owner_subject,RUN_ID,SESSION_ID
from apps.api.visual_producers import build_visual_result_payload

SCREEN_SVG='<svg xmlns="http://www.w3.org/2000/svg" width="926" height="210"><path d="M0 180 L926 20"/></svg>'
TRACE={'checkpoint':{'checkpoint_id':'model-cp','snapshot_id':'model-snap'},'traceability':{'nodes':[{'group':'eda','label':'ACF','evidence':'source-fact','status':'done'},{'group':'validation','label':'Missing','status':'pending'}]}}
CASES=[('modeling.traceability.cards',TRACE,{'node_filter':g},{}) for g in ('validation','preprocessing','eda')]
CASES += [('modeling.workflow.overview',{'ranking':[{'model_id':'m','metrics':{'rmse':2,'mase':None}}],'policy':{'primary_metric':'rmse'}},{'modeling_stage':stage},{'modeling_stage':stage}) for stage in ('candidate_generation','tuning','comparison','selection','model_card')]
BACKTEST={'backtests':{'m':{'model_id':'m','model_name':'Shown','metrics':{'mae':1,'rmse':2,'mase':None},'oof_predictions':[{'actual':2,'predicted':3,'label':'2025-01-01'}]}}}
CASES += [('modeling.backtest.oof',BACKTEST,{'model':'m'},{}),('modeling.backtest.comparison',BACKTEST,{'modeling_tab':'metrics'},{}),('modeling.diagnostics.residuals',{'model_id':'m','backtest_run_id':'saved-run','diagnostics':[{'test':'ljung_box','statistic':2,'p_value':None}]},{'model':'m'}, {})]

class ModelingPngHttp(_IsolationBase):
 def freeze(self,view,response,params):
  from apps.api.visual_artifacts import freeze_visual_result
  _seed_run();_seed_session_object()
  payload=build_visual_result_payload(view,response,result_ref='shown-modeling',computed_at=None,params=params)
  return freeze_visual_result(RUN_ID,_owner_subject(),payload=payload,session_id=SESSION_ID)
 def post(self,body):
  return self.client.post(f'/v1/documentation/runs/{RUN_ID}/visuals',json=body,cookies={'cisstat_session_id':SESSION_ID})
 def payload(self,artifact_id):
  from apps.api.artifact_store import get_artifact_object_store,get_artifact_registry
  artifact=get_artifact_registry().get_artifact(artifact_id)
  return json.loads(get_artifact_object_store().read_bytes(artifact.storage_key))
 def check_scene(self,view,response,selection,params):
  from apps.api.print_render_payload import build_print_render_payload_from_basis
  self.freeze(view,response,params)
  body={'view_id':view,'result_ref':'shown-modeling','selection':selection,'profile_id':'a4-portrait'}
  if view.endswith(('.oof','.comparison')):body['screen_svg']=SCREEN_SVG
  result=self.post(body);self.assertEqual(result.status_code,202,result.text)
  reply=result.json();snapshot=self.payload(reply['snapshot_artifact_id']);frozen=self.payload(reply['result_artifact_id'])
  self.assertEqual(snapshot['selection']['values'],selection)
  wire=build_print_render_payload_from_basis({'snapshot':snapshot,'visual_result':frozen},request_id='modeling-test')
  if view.endswith('.oof'):self.assertEqual(wire['sections'][0]['spec']['legend_ordering'],['Факт (чёрный)','Fixed-origin прогноз (синий)'])
  if view.endswith('.cards'):
   rows=wire['sections'][0]['shared_table']['rows'];self.assertTrue(all(r['group']==selection['node_filter'] for r in rows))
  if selection.get('modeling_stage') in ('comparison','selection'):self.assertIn('rmse',json.dumps(wire))
  destination=os.environ.get('MODELING_WIRE_DIR')
  if destination:
   out=Path(destination);out.mkdir(parents=True,exist_ok=True)
   (out/(view+'-'+str(next(iter(selection.values())))+'.json')).write_text(json.dumps(wire,ensure_ascii=False),encoding='utf8')
  again=self.post(body);self.assertEqual(again.status_code,202,again.text)
  self.assertEqual(reply['snapshot_artifact_id'],again.json()['snapshot_artifact_id'])
 def test_cross_stage_and_unknown_group_refused(self):
  self.freeze('modeling.workflow.overview',{'strategy':'single'},{'modeling_stage':'tuning'})
  from apps.api.artifact_store import get_artifact_registry
  before=len(get_artifact_registry().list_artifacts(RUN_ID))
  result=self.post({'view_id':'modeling.workflow.overview','result_ref':'shown-modeling','selection':{'modeling_stage':'model_card'}})
  self.assertEqual(result.status_code,409,result.text)
  self.assertEqual(before,len(get_artifact_registry().list_artifacts(RUN_ID)))
  result=self.post({'view_id':'modeling.traceability.cards','selection':{'node_filter':'invented'}})
  self.assertEqual(result.status_code,422,result.text)

def scene_test(case):
 def test(self):self.check_scene(*case)
 return test
for index,case in enumerate(CASES):setattr(ModelingPngHttp,f'test_scene_{index:02}',scene_test(case))

from tests.api.test_svis08_modeling_http import _ModelingHttpBase
class ActualModelingBinding(_IsolationBase,_ModelingHttpBase):
 def test_actual_context_state_and_model_card_have_exportable_shown_identity(self):
  self._reach_forecast()
  from apps.api.session_store import get_session_store
  run=get_session_store().get(self.client.cookies['cisstat_session_id']).run_id
  for path,method,view,selection in [
   ('context','get','modeling.traceability.cards',{'node_filter':'eda'}),
   ('state','get','modeling.backtest.oof',{'model':'naive'}),
   ('card','post','modeling.workflow.overview',{'modeling_stage':'model_card'})]:
   with self.subTest(path=path):
    source=getattr(self.client,method)('/v1/session/modeling/'+path,**({'json':{}} if method=='post' else {}))
    self.assertEqual(source.status_code,200,source.text)
    self.assertIn('X-Visual-Result-Ref',source.headers)
    body={'view_id':view,'profile_id':'a4-portrait','selection':selection,'result_ref':source.headers['X-Visual-Result-Ref'],'expected_context_id':source.headers['X-Visual-Context-Id'],'expected_data_revision':int(source.headers['X-Visual-Data-Revision'])}
    if path=='state':body['screen_svg']=SCREEN_SVG
    result=self.client.post(f'/v1/documentation/runs/{run}/visuals',json=body)
    self.assertEqual(result.status_code,202,result.text)
