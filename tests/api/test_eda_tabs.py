"""EDA tab binding: actual response -> freeze -> snapshot -> worker models."""
import csv,io,json,math,os
from pathlib import Path
from unittest.mock import patch
from tests.api.test_svis09_export_binding_http import _IsolationBase
ROOT=Path(__file__).resolve().parents[2]
CATALOG=json.loads((ROOT/'config/eda_print_scenes.json').read_text(encoding='utf8'))

class EdaTabTests(_IsolationBase):
    def setUp(self):
        super().setUp()
        quota=patch('apps.api.document_jobs.MAX_OPEN_JOBS_PER_TENANT',100)
        quota.start();self.addCleanup(quota.stop)
        self.client.cookies.set('cisstat_session_id','eda-tabs-source',domain='testserver.local')
        buf=io.StringIO();writer=csv.writer(buf);writer.writerow(['date','value','aux','curved','category'])
        for i in range(150):
            value=100+.3*i+12*math.sin(2*math.pi*i/12)+math.cos(i*1.7)
            writer.writerow([f'{2010+i//12}-{i%12+1:02}-01',value,value*.7+math.sin(i)*5,(i+2)**1.6,'A' if i%3 else 'B'])
        reply=self.client.post('/v1/internal/upload',files={'file':('eda-source.csv',buf.getvalue().encode(),'text/csv')})
        self.assertEqual(reply.status_code,200,reply.text)
        for endpoint,payload in [('target-column',{'column':'value'}),('date-column',{'column':'date','confirmed':True})]:
            reply=self.client.post('/v1/session/'+endpoint,json=payload);self.assertEqual(reply.status_code,200,reply.text)

    def source(self,name,**extra):
        params={} if name=='stats' else {'column':'value'}
        params.update(extra)
        response=self.client.get('/v1/session/dataset/'+name,params=params)
        self.assertEqual(response.status_code,200,response.text)
        self.assertIn('X-Visual-Result-Ref',response.headers,name)
        return response

    def run_id(self):
        from apps.api.session_store import get_session_store
        return get_session_store().get(self.client.cookies['cisstat_session_id']).run_id

    def payload(self,artifact_id):
        from apps.api.artifact_store import get_artifact_object_store,get_artifact_registry
        artifact=get_artifact_registry().get_artifact(artifact_id)
        return json.loads(get_artifact_object_store().read_bytes(artifact.storage_key))

    def export(self,scene,response,**selection):
        return self.client.post(f'/v1/documentation/runs/{self.run_id()}/visuals',json={
            'view_id':scene['view_id'],'profile_id':'a4-portrait',
            'result_ref':response.headers['X-Visual-Result-Ref'],
            'expected_context_id':response.headers['X-Visual-Context-Id'],
            'expected_data_revision':int(response.headers['X-Visual-Data-Revision']),
            'selection':{'eda_tab':scene['tab'],**selection}})

    def test_all_43_tabs_export_exact_frozen_body_and_worker_models_without_svg(self):
        from apps.api.print_render_payload import build_print_render_payload_from_basis
        sources={s:self.source(s) for s in dict.fromkeys(r['source'] for r in CATALOG['scenes'])}
        ids=[]
        with patch('apps.api.routers.session.build_eda_distribution',side_effect=AssertionError('science on export')):
            for scene in CATALOG['scenes']:
                with self.subTest(stop=scene['stop'],tab=scene['tab']):
                    result=self.export(scene,sources[scene['source']]);self.assertEqual(result.status_code,202,result.text)
                    snapshot=self.payload(result.json()['snapshot_artifact_id']);frozen=self.payload(result.json()['result_artifact_id'])
                    self.assertEqual(frozen['payload']['data']['eda_source']['response'],sources[scene['source']].json())
                    self.assertEqual(snapshot['display']['presentation_version'],CATALOG['version'])
                    self.assertIn(scene['label'],snapshot['display']['title'])
                    if scene['stop']=='model_matrix':self.assertEqual(snapshot['science_metadata']['coverage']['selected_rows'],sources[scene['source']].json()['profile']['n_observations'])
                    wire=build_print_render_payload_from_basis({'snapshot':snapshot,'visual_result':frozen},request_id='eda-tab-test')
                    self.assertEqual([s['kind'] for s in wire['sections']],scene['kinds'])
                    self.assertTrue(all(any(k in s for k in ('shared_chart','shared_table','shared_heatmap')) for s in wire['sections']))
                    self.assertTrue(all('screen_svg' not in s for s in snapshot['display']['sections']))
                    destination=os.environ.get('EDA_WIRE_DIR')
                    if destination:
                        directory=Path(destination);directory.mkdir(parents=True,exist_ok=True)
                        (directory/f"{scene['stop']}-{scene['tab']}.json").write_text(json.dumps({'scene':scene,'wire':wire,'response':sources[scene['source']].json()},ensure_ascii=False),encoding='utf8')
                    ids.append(result.json()['snapshot_artifact_id'])
        self.assertEqual(len(set(ids)),43)

    def test_idempotence_tab_isolation_and_matrix_method(self):
        scene=next(s for s in CATALOG['scenes'] if s['stop']=='feature_select' and s['tab']=='matrix')
        source=self.source(scene['source']);a=self.export(scene,source,method='pearson');b=self.export(scene,source,method='spearman');again=self.export(scene,source,method='pearson')
        for result in [a,b,again]:self.assertEqual(result.status_code,202,result.text)
        self.assertEqual(a.json()['snapshot_artifact_id'],again.json()['snapshot_artifact_id'])
        self.assertEqual(a.json()['job']['job_id'],again.json()['job']['job_id'])
        self.assertNotEqual(a.json()['snapshot_artifact_id'],b.json()['snapshot_artifact_id'])
        ma=self.payload(a.json()['snapshot_artifact_id'])['display']['sections'][0]['shared_heatmap']['matrix']
        mb=self.payload(b.json()['snapshot_artifact_id'])['display']['sections'][0]['shared_heatmap']['matrix']
        self.assertNotEqual(ma['values'],mb['values'])

    def test_unknown_tab_and_source_mismatch_refused_before_snapshot(self):
        scene=next(s for s in CATALOG['scenes'] if s['stop']=='descriptive' and s['tab']=='histogram')
        response=self.source('stats')
        wrong=self.export(scene,response);self.assertEqual(wrong.status_code,409,wrong.text)
        bad=self.export({**scene,'tab':'invented'},response);self.assertEqual(bad.status_code,422,bad.text)

    def test_plot_facts_are_not_lost_or_replaced_with_overview(self):
        for stop,tab in [('distribution','histogram'),('distribution','qq'),('correlation','pacf'),('structural','cusum')]:
            scene=next(s for s in CATALOG['scenes'] if s['stop']==stop and s['tab']==tab)
            response=self.source(scene['source']);result=self.export(scene,response);self.assertEqual(result.status_code,202,result.text)
            snapshot=self.payload(result.json()['snapshot_artifact_id']);model=snapshot['display']['sections'][0]['shared_chart']['data'];source=response.json()
            self.assertTrue(model['points'])
            keys={'histogram':['count','normal_expected_count'],'qq':['observed','reference'],'pacf':['value','confidence_upper','confidence_lower'],'cusum':['value','upper','lower']}[tab]
            field={'histogram':'histogram','qq':'qq','pacf':'pacf','cusum':'cusum_path'}[tab]
            for key in keys:self.assertEqual([p[key] for p in model['points']],[p[key] for p in source[field]])
            self.assertEqual(snapshot['science_metadata']['coverage']['input_rows'],150)

    def test_scientific_parameters_cannot_be_overridden_by_display_selection(self):
        scene=next(s for s in CATALOG['scenes'] if s['stop']=='distribution' and s['tab']=='histogram')
        source=self.source(scene['source']);result=self.export(scene,source,bins=99)
        self.assertEqual(result.status_code,422,result.text)

    def test_legacy_and_wrong_source_version_cannot_masquerade_as_new(self):
        from apps.api.eda_scenes import frozen_source
        scene=CATALOG['scenes'][0]
        for data in [{},{'eda_source':{'version':'pgv.eda_source/unknown','response':{},'params':{},'source_id':scene['source']}},{'eda_source':{'version':'pgv.eda_source/1','response':{},'source_id':scene['source']}}]:
            with self.assertRaises(ValueError):frozen_source(data,scene)

    def test_stale_context_is_not_replaced_with_the_current_identity(self):
        scene=next(s for s in CATALOG['scenes'] if s['stop']=='distribution' and s['tab']=='cdf')
        source=self.source(scene['source'])
        result=self.client.post(f'/v1/documentation/runs/{self.run_id()}/visuals',json={
            'view_id':scene['view_id'],'result_ref':source.headers['X-Visual-Result-Ref'],
            'expected_context_id':'ctx-not-shown','expected_data_revision':0,'selection':{'eda_tab':'cdf'}})
        self.assertEqual(result.status_code,409,result.text)
        self.assertEqual(result.json()['code'],'context_changed')

    def test_tab_composition_rejects_lost_companion_series(self):
        from apps.api.print_schema import validate_print_snapshot
        scene=next(s for s in CATALOG['scenes'] if s['stop']=='distribution' and s['tab']=='histogram')
        result=self.export(scene,self.source(scene['source']));self.assertEqual(result.status_code,202,result.text)
        snapshot=self.payload(result.json()['snapshot_artifact_id'])
        snapshot['display']['sections'][0]['shared_chart']['data']['series'].pop()
        self.assertIn('section_kind_mismatch',{v.code for v in validate_print_snapshot(snapshot)})

    def test_ih_categorical_target_does_not_get_a_fake_zero_pair_count(self):
        scene=next(s for s in CATALOG['scenes'] if s['stop']=='ih' and s['tab']=='ranking')
        source=self.source(scene['source'],column='category');result=self.export(scene,source)
        self.assertEqual(result.status_code,202,result.text)
        meta=self.payload(result.json()['snapshot_artifact_id'])['science_metadata']
        self.assertEqual(meta['subject']['name'],'category')
        self.assertEqual(meta['coverage']['valid_pairs'],150)
