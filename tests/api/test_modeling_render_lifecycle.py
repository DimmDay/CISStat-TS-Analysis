"""Real export/worker/publication/download, production TS assembler, controlled PNGs."""
import io,json,os,subprocess,unittest,zipfile
from pathlib import Path
from tests.api import test_modeling_png as base
from apps.api.document_jobs import DocumentDeliveryService
from apps.api.document_render_worker import DocumentRenderWorker
ROOT=Path(__file__).resolve().parents[2]

class ProducedArchive:
    def render_page(self,payload):
        return subprocess.check_output(['node',str(ROOT/'scripts/modeling_render/controlled.cjs')],input=json.dumps(payload).encode('utf8'),cwd=ROOT)

class ModelingLifecycle(base._IsolationBase):
    post=base.ModelingPngHttp.post
    def test_all_stops_reach_ready_download_and_replay(self):
        from apps.api.visual_artifacts import freeze_visual_result
        cases=list(base.CASES)+[('modeling.panel.metrics',{'model_id':'panel','panel':{'entity_metrics':{'A':{'mae':0,'rmse':0,'mase':None}}}},{},{})]
        for i,(view,response,selection,params) in enumerate(cases):
            with self.subTest(view=view,selection=selection):
                base._seed_run();base._seed_session_object()
                if view.endswith('panel.metrics'):
                    from apps.api.session_store import get_session_store
                    get_session_store().get_or_create(base.SESSION_ID).modeling_artifacts['panel_columns']={'entity_column':'country'}
                frozen=base.build_visual_result_payload(view,response,result_ref=f'lifecycle-{i}',computed_at=None,params=params)
                freeze_visual_result(base.RUN_ID,base._owner_subject(),payload=frozen,session_id=base.SESSION_ID)
                body={'view_id':view,'result_ref':f'lifecycle-{i}','selection':selection}
                if view.endswith(('.oof','.comparison')):body['screen_svg']=base.SCREEN_SVG
                reply=self.post(body);self.assertEqual(reply.status_code,202,reply.text)
                jobid=reply.json()['job']['job_id'];worker=DocumentRenderWorker(png_renderer=ProducedArchive());worker.run_once()
                service=DocumentDeliveryService.create_default();job=service.registry.get_job(jobid)
                self.assertEqual(job.state,'ready',(job.error_code,view,selection))
                item=service.registry.get_rendition(job.rendition_id)
                download=self.client.get(f'/v1/documentation/renditions/{item.rendition_id}/content',cookies={'cisstat_session_id':base.SESSION_ID})
                self.assertEqual(download.status_code,200,download.text[:200] if not download.content.startswith((b'PK',b'\x89PNG')) else '')
                self.assertTrue(download.content.startswith((b'PK',b'\x89PNG')))
                meta=service.registry.find_print_rendition(job.print_revision_id,'json',job.redaction_profile)
                self.assertIsNotNone(meta)
                metadata=json.loads(service.read_rendition_content(meta,base._owner_subject()))
                if metadata['source_payload']['snapshot']['display'].get('presentation_version')=='pgv.modeling_report/1':
                    self.assertEqual(metadata['schema_version'],'pgv.page_metadata/2')
                    indices={k for page in metadata['pages'] for k in page['section_indices']}
                    self.assertEqual(indices,set(range(len(metadata['source_payload']['sections']))))
                again=self.post(body);self.assertEqual(again.json()['job']['job_id'],jobid)

    def test_incomplete_report_is_failed_without_partial_publication(self):
        from apps.api.visual_artifacts import freeze_visual_result
        from unittest.mock import patch
        base._seed_run();base._seed_session_object()
        frozen=base.build_visual_result_payload('modeling.workflow.overview',{'model_id':'m','trials':[]},result_ref='invalid-flow',computed_at=None,params={'modeling_stage':'tuning'})
        freeze_visual_result(base.RUN_ID,base._owner_subject(),payload=frozen,session_id=base.SESSION_ID)
        result=self.post({'view_id':'modeling.workflow.overview','result_ref':'invalid-flow','selection':{'modeling_stage':'tuning'}})
        self.assertEqual(result.status_code,202,result.text)
        with patch.dict(os.environ,{'MODELING_RENDER_FAULT':'missing_section'}):DocumentRenderWorker(png_renderer=ProducedArchive()).run_once()
        service=DocumentDeliveryService.create_default();job=service.registry.get_job(result.json()['job']['job_id'])
        self.assertEqual(job.state,'failed');self.assertEqual(job.error_code,'renderer_bad_output')
        self.assertFalse(job.rendition_id)
        self.assertFalse(any(r.state=='ready' for r in service.registry._renditions.values()))
