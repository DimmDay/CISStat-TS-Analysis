"""Seven Forecasting views: real freeze/HTTP/payload/worker/download.

Renderer fixture creates blank PNGs through the production TS assembler;
this verifies protocol/publication, not visual layout (separate native oracle).
"""
from copy import deepcopy
import json, os
from pathlib import Path
from tests.api import test_modeling_png as base
from tests.api import test_modeling_render_lifecycle as lifecycle
from apps.api.document_jobs import DocumentDeliveryService
from apps.api.document_render_worker import DocumentRenderWorker
from apps.api.visual_producers import build_visual_result_payload
from apps.api.print_render_payload import build_print_render_payload_from_basis

RESPONSES=json.loads(Path('tests/fixtures/forecast_exports/responses.json').read_text(encoding='utf8'))
PROFILES=('figure-landscape','a4-portrait','a4-landscape')

class ForecastExports(base._IsolationBase):
 post=base.ModelingPngHttp.post
 payload=base.ModelingPngHttp.payload
 def prepare(self,view,profile):
  from apps.api.visual_artifacts import freeze_visual_result
  from apps.api.session_store import get_session_store
  base._seed_run();base._seed_session_object()
  get_session_store().get_or_create(base.SESSION_ID).modeling_artifacts['panel_columns']={'entity_column':'entity'}
  response=deepcopy(RESPONSES[view])
  if view.endswith('sensitivity'):
   combos=response['sensitivity']['combos']
   response['sensitivity']['combos']=[deepcopy(combos[i%len(combos)]) for i in range(8)]
   for i,combo in enumerate(response['sensitivity']['combos']):
    combo['params'].update(scenario='Длинный_сценарий_'+str(i)+'_'+('НепрерывноеСлово'*20))
  frozen=build_visual_result_payload(view,response,result_ref='shown-forecast',computed_at=None,params={})
  freeze_visual_result(base.RUN_ID,base._owner_subject(),payload=frozen,session_id=base.SESSION_ID)
  body={'view_id':view,'result_ref':'shown-forecast','profile_id':profile}
  if view.endswith(('.chart','.panel_chart')):body['screen_svg']=base.SCREEN_SVG
  return body
 def check_export(self,view,profile,renderer=None,actual_format="png"):
  body=self.prepare(view,profile)
  reply=self.post(body);self.assertEqual(reply.status_code,202,reply.text)
  result=reply.json();self.assertEqual(result['print_kind'],'V01');self.assertEqual(result['profile_id'],profile)
  self.assertEqual(result['job']['format'],'png')
  snap=self.payload(result['snapshot_artifact_id']);data=self.payload(result['result_artifact_id'])
  self.assertEqual(snap['result']['result_ref'],'shown-forecast')
  wire=build_print_render_payload_from_basis({'snapshot':snap,'visual_result':data},request_id='forecast-'+view+'-'+profile)
  if view.endswith('sensitivity'):
   self.assertEqual(wire['sections'][0]['kind'],'html_table')
   self.assertEqual(len(wire['sections'][0]['shared_table']['rows']),8)
   self.assertIn('усечён',' '.join(wire['sections'][0]['spec']['notes']))
  destination=os.environ.get('FORECAST_WIRE_DIR')
  if destination:
   out=Path(destination);out.mkdir(parents=True,exist_ok=True)
   (out/(view+'-'+profile+'.json')).write_text(json.dumps(wire,ensure_ascii=False),encoding='utf8')
  DocumentRenderWorker(png_renderer=renderer or lifecycle.ProducedArchive()).run_once()
  service=DocumentDeliveryService.create_default();job=service.registry.get_job(result['job']['job_id'])
  self.assertEqual(job.state,'ready',(job.error_code,view,profile))
  rendition=service.registry.get_rendition(job.rendition_id)
  downloaded=self.client.get(f'/v1/documentation/renditions/{rendition.rendition_id}/content',cookies={'cisstat_session_id':base.SESSION_ID})
  self.assertEqual(downloaded.status_code,200)
  self.assertEqual(downloaded.headers['content-type'],'image/png' if actual_format=='png' else 'application/zip')
  self.assertIn('.'+actual_format,downloaded.headers.get('content-disposition',''))
  self.assertTrue(downloaded.content.startswith(b'\x89PNG\r\n\x1a\n' if actual_format=='png' else b'PK'))
  self.assertIsNotNone(service.registry.find_print_rendition(job.print_revision_id,'json',job.redaction_profile))
  again=self.post(body);self.assertEqual(again.json()['job']['job_id'],job.job_id)

def make_case(view,profile):
 def test(self):self.check_export(view,profile)
 return test
for view in RESPONSES:
 for profile in PROFILES:
  setattr(ForecastExports,'test_'+view.replace('.','_')+'_'+profile.replace('-','_'),make_case(view,profile))

from tests.api import test_svis08_modeling_http as actual
class ForecastHistoryBinding(base._IsolationBase,actual._ModelingHttpBase):
 def test_selected_saved_forecast_and_sensitivity_share_the_detail_response(self):
  from apps.api.session_store import get_session_store
  run=self._reach_forecast()
  session=get_session_store().get(self.client.cookies['cisstat_session_id'])
  session.modeling_artifacts['forecasts'][run['forecast_id']]['sensitivity']=deepcopy(RESPONSES['forecasting.forecast.sensitivity']['sensitivity'])
  detail=self.client.get('/v1/session/modeling/forecast/'+run['forecast_id'])
  self.assertEqual(detail.status_code,200,detail.text)
  for view in ('forecasting.forecast.chart','forecasting.accuracy.metrics','forecasting.forecast.sensitivity'):
   with self.subTest(view=view):
    body={'view_id':view,'result_ref':detail.headers['X-Visual-Result-Ref'],'expected_context_id':detail.headers['X-Visual-Context-Id'],'expected_data_revision':int(detail.headers['X-Visual-Data-Revision'])}
    if view.endswith('.chart'):body['screen_svg']=base.SCREEN_SVG
    result=self.client.post(f'/v1/documentation/runs/{session.run_id}/visuals',json=body)
    self.assertEqual(result.status_code,202,result.text)

class TwoPages(lifecycle.ProducedArchive):
 def render_page(self,payload):
  import io,zipfile,hashlib
  raw=super().render_page(payload)
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   m=json.loads(z.read('manifest.json'));meta=json.loads(z.read('metadata.json'));png=z.read('page-001.png')
  for obj in (m,meta):
   first=obj['pages'][0];obj['pages']=[{**first,'index':i+1,'filename':f'page-{i+1:03}.png','unit_ids':[f'0:{i}']} for i in range(2)];obj['page_count']=2
  m['unit_count']=2
  metadata=json.dumps(meta,ensure_ascii=False).encode();m['metadata']={'filename':'metadata.json','size_bytes':len(metadata),'sha256':hashlib.sha256(metadata).hexdigest()}
  out=io.BytesIO()
  with zipfile.ZipFile(out,'w') as z:
   for i in range(2):z.writestr(f'page-{i+1:03}.png',png)
   z.writestr('metadata.json',metadata);z.writestr('manifest.json',json.dumps(m))
  return out.getvalue()

def render_forecast_fixture(payload,url,timeout,ipc_socket=None,enabled=True):
 """Importable pure controlled child; no credentials/stores/scientific work."""
 return lifecycle.ProducedArchive().render_page(payload)

class ForecastPublication(base._IsolationBase):
 post=ForecastExports.post
 payload=ForecastExports.payload
 prepare=ForecastExports.prepare
 check_export=ForecastExports.check_export

def _two_page_zip(self):
 self.check_export('forecasting.forecast.sensitivity','a4-portrait',TwoPages(),'zip')
ForecastPublication.test_two_page_zip=_two_page_zip

def _protected_worker_publication(self):
 from contextlib import ExitStack
 from types import SimpleNamespace
 from unittest.mock import patch
 from tests.api import test_modeling_pdf_bridge as bridge
 body=self.prepare('forecasting.forecast.sensitivity','a4-portrait');reply=self.post(body)
 self.assertEqual(reply.status_code,202,reply.text)
 service=DocumentDeliveryService.create_default();job=service.registry.get_job(reply.json()['job']['job_id'])
 authority=bridge.ProjectionAuthority(service,job)
 client=SimpleNamespace(base_url='controlled',timeout_s=30,enabled=True,ipc_socket='')
 worker=DocumentRenderWorker(service=service,png_renderer=client,worker_authority=authority,render_timeout=30)
 with ExitStack() as stack:
  stack.enter_context(patch.dict(os.environ,{'CISSTAT_WORKER_PROOF_DIR':str(Path(self._tmp.name)/'proofs')}))
  stack.enter_context(patch('apps.api.workers.bridge.enabled',return_value=True))
  stack.enter_context(patch('apps.api.workers.render.print_bytes',render_forecast_fixture))
  report=worker.run_once()
 current=service.registry.get_job(job.job_id)
 self.assertEqual(current.state,'ready',(current.error_code,report))
 self.assertEqual(authority.publications,1)
 self.assertEqual(authority.stop_codes,[])
ForecastPublication.test_protected_worker_publication=_protected_worker_publication
