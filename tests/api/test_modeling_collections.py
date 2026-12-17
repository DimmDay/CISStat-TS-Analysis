"""HTTP->production TS assembler->worker->download/replay. Controlled bytes."""
import base64,io,json,os,subprocess,unittest,zipfile
from pathlib import Path
from tests.api import test_modeling_png as base
from tests.unit.test_modeling_collections import package
from apps.api.document_jobs import DocumentDeliveryService
from apps.api.document_render_worker import DocumentRenderWorker
ROOT=Path(__file__).resolve().parents[2]

class ProducedCollection:
    def __init__(self,fault=False,count=21):self.fault=fault;self.count=count
    def render_page(self,payload):
        fmt=payload['options']['output_format'];raw=package(payload,fmt,self.count)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            m=json.loads(z.read('manifest.json'))
            plan=dict(unit_count=m['unit_count'],pages=[{**p,'surface_id':f"pgv-page-{p['index']}"} for p in m['pages']])
            files=[dict(name=n,data=base64.b64encode(z.read(n)).decode()) for n in z.namelist()[:-2]]
        result=subprocess.check_output(['node',str(ROOT/'scripts/modeling_volumes/assemble.cjs')],
            input=json.dumps(dict(payload=payload,plan=plan,files=files)).encode(),cwd=ROOT)
        if self.fault:
            b=io.BytesIO()
            with zipfile.ZipFile(io.BytesIO(result)) as z,zipfile.ZipFile(b,'w') as out:
                for name in z.namelist():
                    if name.startswith('volume-002'):continue
                    out.writestr(name,z.read(name))
            return b.getvalue()
        return result

class ModelingCollectionLifecycle(base._IsolationBase):
    post=base.ModelingPngHttp.post
    def prepare(self):
        from apps.api.visual_artifacts import freeze_visual_result
        base._seed_run();base._seed_session_object()
        frozen=base.build_visual_result_payload('modeling.workflow.overview',{'model_id':'m','trials':[]},
            result_ref='shown-volumes',computed_at=None,params={'modeling_stage':'tuning'})
        freeze_visual_result(base.RUN_ID,base._owner_subject(),payload=frozen,session_id=base.SESSION_ID)
        return dict(view_id='modeling.workflow.overview',result_ref='shown-volumes',selection={'modeling_stage':'tuning'})
    def test_png_and_pdf_are_distinct_immutable_exports_with_replay(self):
        body=self.prepare();ids=[];service=DocumentDeliveryService.create_default()
        for fmt in ('png','pdf'):
            reply=self.post({**body,'format':fmt});self.assertEqual(reply.status_code,202,reply.text)
            ids.append(reply.json()['snapshot_artifact_id']);jid=reply.json()['job']['job_id']
            DocumentRenderWorker(png_renderer=ProducedCollection()).run_once()
            job=service.registry.get_job(jid);self.assertEqual(job.state,'ready',job.error_code)
            r=service.registry.get_rendition(job.rendition_id);self.assertEqual(r.format,'zip')
            download=self.client.get(f'/v1/documentation/renditions/{r.rendition_id}/content',cookies={'cisstat_session_id':base.SESSION_ID})
            self.assertEqual(download.status_code,200);self.assertEqual(__import__('hashlib').sha256(download.content).hexdigest(),r.content_sha256)
            replay=self.post({**body,'format':fmt});self.assertEqual(replay.json()['job']['job_id'],jid)
            wrong=service.request_print_rendition
            from apps.api.document_jobs import UnsupportedFormatError
            with self.assertRaises(UnsupportedFormatError):
                wrong(job.print_revision_id,format='pdf' if fmt=='png' else 'png',subject=base._owner_subject(),session_id=base.SESSION_ID)
        self.assertNotEqual(*ids)
    def test_single_volume_pdf_download_has_pdf_media_and_same_bytes(self):
        reply=self.post({**self.prepare(),'format':'pdf'});self.assertEqual(reply.status_code,202,reply.text)
        DocumentRenderWorker(png_renderer=ProducedCollection(count=5)).run_once()
        service=DocumentDeliveryService.create_default();job=service.registry.get_job(reply.json()['job']['job_id'])
        self.assertEqual(job.state,'ready',job.error_code)
        rendition=service.registry.get_rendition(job.rendition_id);self.assertEqual(rendition.format,'pdf')
        response=self.client.get(f'/v1/documentation/renditions/{rendition.rendition_id}/content',cookies={'cisstat_session_id':base.SESSION_ID})
        self.assertEqual(response.status_code,200);self.assertEqual(response.headers['content-type'],'application/pdf')
        self.assertTrue(response.content.startswith(b'%PDF-'))
        self.assertEqual(__import__('hashlib').sha256(response.content).hexdigest(),rendition.content_sha256)
    def test_missing_last_volume_is_failed_without_partial_ready(self):
        reply=self.post({**self.prepare(),'format':'pdf'});self.assertEqual(reply.status_code,202,reply.text)
        DocumentRenderWorker(png_renderer=ProducedCollection(True)).run_once()
        service=DocumentDeliveryService.create_default();job=service.registry.get_job(reply.json()['job']['job_id'])
        self.assertEqual(job.state,'failed');self.assertEqual(job.error_code,'renderer_bad_output')
        self.assertFalse(job.rendition_id);self.assertFalse(any(r.state=='ready' for r in service.registry._renditions.values()))
    def test_pdf_rejected_for_oof_before_creating_print_artifacts(self):
        base._seed_run();base._seed_session_object()
        from apps.api.visual_artifacts import freeze_visual_result
        p=base.build_visual_result_payload('modeling.backtest.oof',base.BACKTEST,result_ref='oof',computed_at=None,params={})
        freeze_visual_result(base.RUN_ID,base._owner_subject(),payload=p,session_id=base.SESSION_ID)
        r=self.post(dict(view_id='modeling.backtest.oof',result_ref='oof',selection={'model':'m'},screen_svg=base.SCREEN_SVG,format='pdf'))
        self.assertEqual(r.status_code,400,r.text)
    def test_large_frozen_reports_have_bounded_collection_intent(self):
        from apps.api.visual_artifacts import freeze_visual_result
        from apps.api.print_render_payload import load_print_render_input
        from apps.api.document_render_worker import _build_print_payload
        base._seed_run();base._seed_session_object()
        response={'model_id':'large-model','metric':'rmse','n_trials':500,'best_params':{'p':0},
            'trials':[{'params':{'p':i%4,'q':i%3},'metrics':{'mae':i,'rmse':i+.1,'mase':None},'n_folds':3} for i in range(500)]}
        p=base.build_visual_result_payload('modeling.workflow.overview',response,result_ref='large-source',computed_at=None,params={'modeling_stage':'tuning'})
        freeze_visual_result(base.RUN_ID,base._owner_subject(),payload=p,session_id=base.SESSION_ID)
        for profile in ('a4-portrait','a4-landscape'):
            for fmt in ('png','pdf'):
                reply=self.post(dict(view_id='modeling.workflow.overview',result_ref='large-source',selection={'modeling_stage':'tuning'},profile_id=profile,format=fmt))
                self.assertEqual(reply.status_code,202,reply.text)
                service=DocumentDeliveryService.create_default();job=service.registry.get_job(reply.json()['job']['job_id'])
                wire=_build_print_payload(load_print_render_input(job.basis_artifact_id),job)
                self.assertEqual(wire['options']['output_format'],fmt)
                self.assertEqual(wire['options']['modeling_collection'],'pgv.modeling_collection/1')
                self.assertEqual(len(wire['snapshot']['display']['sections'][2]['shared_table']['rows']),500)
                if os.environ.get('MODELING_COLLECTION_WIRE_DIR'):
                    out=Path(os.environ['MODELING_COLLECTION_WIRE_DIR']);out.mkdir(parents=True,exist_ok=True)
                    (out/f'{profile}-{fmt}.json').write_text(json.dumps(wire,ensure_ascii=False),encoding='utf8')
