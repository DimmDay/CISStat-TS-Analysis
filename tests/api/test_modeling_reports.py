import io, json, zipfile
from tests.api import test_modeling_png as png
from apps.api.artifact_store import get_artifact_registry

class ModelingReportHttp(png._IsolationBase):
    freeze=png.ModelingPngHttp.freeze
    post=png.ModelingPngHttp.post
    payload=png.ModelingPngHttp.payload
    def test_data_download_needs_no_svg_or_renderer_and_creates_no_artifacts(self):
        from unittest.mock import patch
        self.freeze('modeling.workflow.overview',{'trials':[{'params':{'p':1},'metrics':{'rmse':0},'n_folds':1}], 'extra':[0,None]}, {'modeling_stage':'tuning'})
        before=len(get_artifact_registry().list_artifacts('RUN-SVIS09A1'))
        with patch('apps.api.document_jobs.DocumentDeliveryService.request_print_rendition',side_effect=AssertionError('no renderer job')):
            result=self.post({'view_id':'modeling.workflow.overview','result_ref':'shown-modeling','selection':{'modeling_stage':'tuning'},'format':'data'})
        self.assertEqual(result.status_code,200,result.text[:300])
        self.assertEqual(result.headers['content-type'],'application/zip')
        with zipfile.ZipFile(io.BytesIO(result.content)) as z:self.assertEqual(json.loads(z.read('source.json'))['response']['extra'],[0,None])
        self.assertEqual(before,len(get_artifact_registry().list_artifacts('RUN-SVIS09A1')))
    def test_data_stale_and_unbound_and_foreign_are_refused(self):
        self.freeze('modeling.diagnostics.residuals',{'model_id':'m','diagnostics':[]},{})
        body={'view_id':'modeling.diagnostics.residuals','result_ref':'shown-modeling','selection':{'model':'m'},'format':'data'}
        result=self.post({**body,'expected_data_revision':999});self.assertEqual(result.status_code,409)
        result=self.post({**body,'result_ref':None});self.assertEqual(result.status_code,409)
        result=self.client.post('/v1/documentation/runs/OTHER/visuals',json=body);self.assertEqual(result.status_code,404)
        result=self.post({**body,'selection':{'model':'other'}});self.assertEqual(result.status_code,409)
    def test_data_graph_does_not_require_svg(self):
        self.freeze('modeling.backtest.oof',{'backtests':{'m':{'oof_predictions':[{'actual':0,'predicted':None,'label':'2025-01-01'}]}}},{})
        result=self.post({'view_id':'modeling.backtest.oof','result_ref':'shown-modeling','selection':{'model':'m'},'format':'data'})
        self.assertEqual(result.status_code,200,result.text[:300])

    def test_data_every_scene_is_complete_and_print_selection_is_validated(self):
        for index,(view,response,selection,params) in enumerate(png.CASES):
            with self.subTest(view=view,selection=selection):
                png._seed_run();png._seed_session_object()
                from apps.api.visual_artifacts import freeze_visual_result
                frozen=png.build_visual_result_payload(view,response,result_ref=f'scene-{index}',computed_at=None,params=params)
                freeze_visual_result(png.RUN_ID,png._owner_subject(),payload=frozen,session_id=png.SESSION_ID)
                result=self.post({'view_id':view,'result_ref':f'scene-{index}','selection':selection,'format':'data'})
                self.assertEqual(result.status_code,200,result.text[:300])
                with zipfile.ZipFile(io.BytesIO(result.content)) as z:
                    self.assertEqual(json.loads(z.read('source.json'))['response'],response)
                    self.assertEqual(json.loads(z.read('metadata.json'))['selection'],selection)
                    self.assertIn('source-values.csv',z.namelist())
    def test_data_rechecks_current_run_context_and_never_lazy_freezes(self):
        self.freeze('modeling.diagnostics.residuals',{'model_id':'m','diagnostics':[]},{})
        from apps.api.research_runs import get_research_run_store
        store=get_research_run_store();run=store.get_run('RUN-SVIS09A1')
        from unittest.mock import patch
        from dataclasses import replace
        run=replace(run,data_revision=run.data_revision+1)
        with patch.object(store,'get_run',return_value=run):
            result=self.post({'view_id':'modeling.diagnostics.residuals','result_ref':'shown-modeling','selection':{'model':'m'},'format':'data'})
        self.assertEqual(result.status_code,409,result.text)
        with patch('apps.api.visual_exports._freeze_saved_fallback',side_effect=AssertionError('no lazy artifact write')):
            result=self.post({'view_id':'modeling.diagnostics.residuals','result_ref':'missing','selection':{'model':'m'},'format':'data'})
        self.assertEqual(result.status_code,409,result.text)

    def test_dense_reports_http_to_renderer(self):
        import os
        from pathlib import Path
        from apps.api.visual_artifacts import freeze_visual_result
        from apps.api.print_render_payload import build_print_render_payload_from_basis
        from apps.api.print_schema import validate_print_snapshot
        trials=[{'params':{'p':i%4,'q':i%3},'metrics':{'mae':i,'rmse':i+.1,'mase':None,'qlike':None},'n_folds':3} for i in range(80)]
        ranking=[{'rank':i+1,'model_id':f'm{i}','model_name':f'Модель {i}','metrics':{'mae':i,'rmse':i,'mase':None},'diagnostics':{'overall_status':'warning'},'baseline_comparison':{'baseline_model_id':'naive','model_loss':i,'baseline_loss':2,'loss_ratio':None},'fold_stability':{'coefficient_of_variation':.1}} for i in range(6)]
        cases=[
            ('tuning','modeling.workflow.overview',{'model_id':'m','metric':'rmse','best_params':{'p':0},'trials':trials,'folds':[{'fold':i,'train_start':0,'train_end':10,'test_start':11,'test_end':12} for i in range(3)],'promoted_backtest':{'oof_predictions':[{'actual':i} for i in range(1000)]}},{'modeling_stage':'tuning'},{'modeling_stage':'tuning'}),
            ('diagnostics','modeling.diagnostics.residuals',{'model_id':'m','backtest_run_id':'saved-backtest','alpha':.05,'diagnostics':[{'test':'ljung_box','applicable':False,'reason':'Длинное пояснение 😀 '*80,'statistic':0,'p_value':None,'status':'warning'}]},{'model':'m'},{}),
            ('comparison','modeling.workflow.overview',{'ranking':ranking,'error_correlation':{'model_ids':[f'm{i}' for i in range(6)],'values':[[1 if i==j else None for j in range(6)] for i in range(6)]}},{'modeling_stage':'comparison'},{'modeling_stage':'comparison'}),
            ('model_card','modeling.workflow.overview',{'card':{'model_info':{'model_id':'m'},'performance':{'backtest_metrics':{'rmse':0},'oof_predictions':[{'actual':i} for i in range(3000)]},'limitations':['Нет независимого holdout.']}},{'modeling_stage':'model_card'},{'modeling_stage':'model_card'}),
            ('panel','modeling.panel.metrics',{'model_id':'panel','panel':{'entity_metrics':{'A':{'mae':0,'rmse':0,'mase':None},'B':{'mae':2,'rmse':2,'mase':1}}}},{},{}),
        ]
        cases += [('trace-'+group,'modeling.traceability.cards',png.TRACE,{'node_filter':group},{}) for group in ('validation','preprocessing','eda')]
        cases += [
          ('candidates','modeling.workflow.overview',{'candidates':[{'model_id':'m','model_name':'M','available_actions':['backtest']}]},{'modeling_stage':'candidate_generation'},{'modeling_stage':'candidate_generation'}),
          ('selection','modeling.workflow.overview',{'ranking':ranking,'analysis':{'reason':'Сохранённое основание'},'selection':{'model_id':'m0'}},{'modeling_stage':'selection'},{'modeling_stage':'selection'}),
          ('backtest-comparison','modeling.backtest.comparison',png.BACKTEST,{'modeling_tab':'metrics'},{}),
          ('oof','modeling.backtest.oof',png.BACKTEST,{'model':'m'},{}),
        ]
        for name,view,response,selection,params in cases:
            with self.subTest(name=name):
                png._seed_run();png._seed_session_object()
                if name=='panel':
                    from apps.api.session_store import get_session_store
                    session=get_session_store().get_or_create(png.SESSION_ID)
                    session.modeling_artifacts['panel_columns']={'entity_column':'country'}
                frozen=png.build_visual_result_payload(view,response,result_ref=name,computed_at=None,params=params)
                freeze_visual_result(png.RUN_ID,png._owner_subject(),payload=frozen,session_id=png.SESSION_ID)
                body={'view_id':view,'result_ref':name,'selection':selection}
                if view.endswith(('.oof','.comparison')):body['screen_svg']=png.SCREEN_SVG
                result=self.post(body)
                self.assertEqual(result.status_code,202,result.text)
                body=result.json();snap=self.payload(body['snapshot_artifact_id']);source=self.payload(body['result_artifact_id'])
                self.assertEqual(validate_print_snapshot(snap),[])
                wire=build_print_render_payload_from_basis({'snapshot':snap,'visual_result':source},request_id='report-'+name)
                # Corpus generation must not fill the tenant's real queue limit.
                from apps.api.document_jobs import DocumentDeliveryService
                DocumentDeliveryService.create_default().cancel_job(body['job']['job_id'],png._owner_subject())
                destination=os.environ.get('MODELING_REPORT_WIRE_DIR')
                if destination:
                    out=Path(destination);out.mkdir(parents=True,exist_ok=True)
                    (out/(name+'.json')).write_text(json.dumps(wire,ensure_ascii=False),encoding='utf8')
                result=self.post({'view_id':view,'result_ref':name,'selection':selection,'format':'data'})
                self.assertEqual(result.status_code,200,result.text[:300])
