import copy, csv, io, json, unittest, zipfile
from apps.api.modeling_print import apply_snapshot
from apps.api.visual_producers import build_visual_result_payload


def project(view, response, selection, params=None):
    data=build_visual_result_payload(view,response,result_ref='shown',computed_at=None,params=params)['payload']['data']
    snap={'display':{},'method':{},'science_metadata':{'subject':{},'coverage':{},'notes':[]}}
    return apply_snapshot(snap,data,view,selection)

class Reports(unittest.TestCase):
    def test_tuning_trials_not_recursive_promoted_predictions(self):
        r={'model_id':'m','metric':'rmse','best_params':{'p':1},'best_metrics':{'rmse':0},'n_trials':120,
           'trials':[{'params':{'p':i},'metrics':{'rmse':i,'mase':None},'n_folds':2} for i in range(120)],
           'folds':[{'fold':1,'train_start':0,'train_end':10,'test_start':11,'test_end':12}],
           'promoted_backtest':{'oof_predictions':[{'actual':i,'predicted':i} for i in range(2000)]}}
        before=copy.deepcopy(r);s=project('modeling.workflow.overview',r,{'modeling_stage':'tuning'},{'modeling_stage':'tuning'})
        tables={x['section_id']:x['shared_table'] for x in s['display']['sections']}
        self.assertIn('report-tuning-trials',tables)
        self.assertEqual(len(tables['report-tuning-trials']['rows']),120)
        self.assertEqual(tables['report-tuning-trials']['rows'][0]['rmse'],0)
        self.assertIsNone(tables['report-tuning-trials']['rows'][0]['mase'])
        self.assertNotIn('oof_predictions',json.dumps(tables));self.assertEqual(r,before)
    def test_diagnostics_keep_alpha_tests_and_long_reasons(self):
        s=project('modeling.diagnostics.residuals',{'model_id':'m','alpha':.01,'diagnostics':[{'test':'ljung_box','statistic':0,'p_value':None,'status':'warning','reason':'длинное '*1500}]},{'model':'m'})
        text=json.dumps(s,ensure_ascii=False);self.assertIn('0.01',text)
        self.assertIn('report-diagnostics-tests',text);self.assertIn('длинное '*1500,text)
    def test_comparison_ranking_does_not_embed_json_cells(self):
        r={'ranking':[{'model_id':'m','model_name':'M','metrics':{'rmse':0},'diagnostics':{'overall_status':'pass'},'baseline_comparison':{'status':'better'}}],
           'error_correlation':{'model_ids':['m','n'],'values':[[1,None],[None,1]]},'warnings':['Оговорка']}
        s=project('modeling.workflow.overview',r,{'modeling_stage':'comparison'},{'modeling_stage':'comparison'})
        ranking=s['display']['sections'][0]['shared_table']['rows'][0]
        self.assertEqual(ranking['diagnostics'],'pass');self.assertEqual(ranking['rmse'],0)
        self.assertIn('Оговорка',json.dumps(s,ensure_ascii=False))
    def test_bundle_is_lossless_and_hash_bound(self):
        from apps.api.modeling_reports import build_data_bundle
        r={'model_id':'m','trials':[{'params':{'label':'=1+1'},'metrics':{'rmse':None},'n_folds':1}],'best_params':{},'extra':[1,None,0,'x\n,y']}
        data=build_visual_result_payload('modeling.workflow.overview',r,result_ref='shown',computed_at=None,params={'modeling_stage':'tuning'})['payload']['data']
        blob=build_data_bundle('modeling.workflow.overview',data,{'modeling_stage':'tuning'}, {'result_ref':'shown','data_revision':7})
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            self.assertEqual(json.loads(z.read('source.json'))['response'],r)
            self.assertIn('tables/report-tuning-trials.csv',z.namelist())
            rows=list(csv.DictReader(io.StringIO(z.read('tables/report-tuning-trials.csv').decode('utf-8-sig'))))
            self.assertEqual(rows[0]['param:label'],"'=1+1")
            import hashlib
            for entry in json.loads(z.read('manifest.json'))['files']:
                self.assertEqual(hashlib.sha256(z.read(entry['filename'])).hexdigest(),entry['sha256'])
            self.assertEqual(json.loads(z.read('metadata.json'))['selection'],{'modeling_stage':'tuning'})

    def test_model_card_does_not_print_prediction_dump(self):
        response={'card':{'model_info':{'model_id':'m'},'performance':{'backtest_metrics':{'rmse':0},'oof_predictions':[{'actual':i} for i in range(2000)]}}}
        result=project('modeling.workflow.overview',response,{'modeling_stage':'model_card'},{'modeling_stage':'model_card'})
        rows=result['display']['sections'][0]['shared_table']['rows']
        self.assertLess(len(rows),10);self.assertTrue(any('2000' in str(r) for r in rows))
    def test_filtered_matrix_matches_shown_models_without_losing_order(self):
        r={'ranking':[{'model_id':'a','family_id':'x'},{'model_id':'b','family_id':'y'}],'error_correlation':{'model_ids':['b','a'],'values':[[1,.2],[.2,1]]}}
        s=project('modeling.workflow.overview',r,{'modeling_stage':'comparison','family_filter':'x'},{'modeling_stage':'comparison'})
        matrix=s['display']['sections'][1]['shared_table']
        self.assertEqual(matrix['rows'],[{'model':'a','c0':1}]);self.assertEqual(matrix['columns'][1]['label'],'a')

    def test_data_budget_refuses_whole_archive_and_preserves_source(self):
        from apps.api import modeling_reports as report
        from unittest.mock import patch
        r={'model_id':'m','diagnostics':[],'extra':'text'*500}
        data=build_visual_result_payload('modeling.diagnostics.residuals',r,result_ref='shown',computed_at=None,params={})['payload']['data']
        before=copy.deepcopy(data)
        with patch.object(report,'MAX_DATA_BYTES',100):
            with self.assertRaisesRegex(ValueError,'export_too_large'):
                report.build_data_bundle('modeling.diagnostics.residuals',data,{'model':'m'},{})
        self.assertEqual(data,before)

    def test_csv_header_formula_is_escaped_without_changing_source_json(self):
        from apps.api.modeling_reports import build_data_bundle
        source={'version':'pgv.modeling_print/1','params':{},'response':{'backtests':{'m':{'oof_predictions':[{'=1+1':'x'}]}}}}
        with zipfile.ZipFile(io.BytesIO(build_data_bundle('modeling.backtest.oof',{'modeling_source':source},{'model':'m'},{}))) as archive:
            rows=list(csv.reader(io.StringIO(archive.read('tables/report-oof-data.csv').decode('utf-8-sig'))))
            self.assertEqual(rows[0],["'=1+1"])
            self.assertEqual(json.loads(archive.read('source.json')),source)
