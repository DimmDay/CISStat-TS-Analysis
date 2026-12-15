"""Active preprocessing tab: actual HTTP response -> frozen source -> print."""
import copy
import json
from pathlib import Path
from unittest.mock import patch

from tests.api.test_svis09_export_binding_http import _IsolationBase

ROOT = Path(__file__).resolve().parents[2]
CATALOG = json.loads((ROOT/'config/preprocessing_print_scenes.json').read_text(encoding='utf8'))


class PreprocessingTabTests(_IsolationBase):
    def setUp(self):
        super().setUp()
        self.client.cookies.set('cisstat_session_id','preprocessing-tabs-source',domain='testserver.local')
        self.quota_patch=patch('apps.api.document_jobs.MAX_OPEN_JOBS_PER_TENANT',100)
        self.quota_patch.start();self.addCleanup(self.quota_patch.stop)
        content = (ROOT/'tests/fixtures/svis11_1/forecast_monitor_synthetic_n150.csv').read_bytes()
        # Complete target + independent feature make all seven scientific profiles applicable.
        import csv, io, math
        rows=list(csv.DictReader(io.StringIO(content.decode())))
        output=io.StringIO();writer=csv.DictWriter(output,fieldnames=['date','value','aux'])
        writer.writeheader()
        for i,row in enumerate(rows):
            value=float(row['value']) if row['value'] else 150+5*math.sin(i)
            writer.writerow({'date':row['date'],'value':value,'aux':20+math.sin(i/5)+i/20})
        content=output.getvalue().encode()
        response = self.client.post('/v1/internal/upload',files={'file':('source.csv',content,'text/csv')})
        self.assertEqual(response.status_code,200,response.text)
        response=self.client.post('/v1/session/target-column',json={'column':'value'})
        self.assertEqual(response.status_code,200,response.text)
        response = self.client.post('/v1/session/date-column',json={'column':'date','confirmed':True})
        self.assertEqual(response.status_code,200,response.text)

    def source(self, name):
        prefix = '/v1/session/dataset/'
        if name in {'regularity-profile','regularity-intervals','regularity-timeline','decomposition-profile','variance-profile','smoothing-profile','stationarity-profile','spectral-profile','feature-generation-profile','scaling-profile'}:
            prefix += 'preprocessing/'
        params = {}
        if name not in {'missing-profile','missing-matrix','missing-correlation','outlier-profile','regularity-profile','regularity-intervals','regularity-timeline'}:
            params['column']='value'
        if name=='missing-distribution':params={'value_column':'value','indicator_column':'date'}
        r=self.client.get(prefix+name,params=params)
        self.assertEqual(r.status_code,200,r.text)
        self.assertIn('X-Visual-Result-Ref',r.headers, 'displayed source has no frozen identity: '+name)
        return r

    def session(self):
        from apps.api.session_store import get_session_store
        return get_session_store().get(self.client.cookies['cisstat_session_id'])

    def payload(self, artifact_id):
        from apps.api.artifact_store import get_artifact_object_store,get_artifact_registry
        a=get_artifact_registry().get_artifact(artifact_id)
        return json.loads(get_artifact_object_store().read_bytes(a.storage_key))

    def export(self, scene, response):
        return self.client.post(f'/v1/documentation/runs/{self.session().run_id}/visuals',json={
            'view_id':scene['view_id'],'profile_id':'a4-portrait',
            'result_ref':response.headers['X-Visual-Result-Ref'],
            'expected_context_id':response.headers['X-Visual-Context-Id'],
            'expected_data_revision':int(response.headers['X-Visual-Data-Revision']),
            'selection':{'preprocessing_tab':scene['tab']}})

    def test_all_46_tabs_use_the_exact_response_and_worker_models_without_svg(self):
        from apps.api.print_render_payload import build_print_render_payload_from_basis
        sources={s:self.source(s) for s in dict.fromkeys(r['source'] for r in CATALOG['scenes'])}
        snapshots=[]
        with patch('apps.api.routers.session.build_smoothing_profile',side_effect=AssertionError('science during export')):
            for scene in CATALOG['scenes']:
                with self.subTest(stop=scene['stop'],tab=scene['tab']):
                    result=self.export(scene,sources[scene['source']])
                    self.assertEqual(result.status_code,202,result.text)
                    snapshot=self.payload(result.json()['snapshot_artifact_id'])
                    frozen=self.payload(result.json()['result_artifact_id'])
                    self.assertEqual(frozen['payload']['data']['preprocessing_source']['response'],sources[scene['source']].json())
                    self.assertIn(scene['label'],snapshot['display']['title'])
                    self.assertEqual(snapshot['display']['presentation_version'],CATALOG['version'])
                    wire=build_print_render_payload_from_basis({'snapshot':snapshot,'visual_result':frozen},request_id='preprocessing-tab-test')
                    self.assertTrue(all(any(k in section for k in ('shared_chart','shared_table','shared_heatmap')) for section in wire['sections']))
                    self.assertTrue(all('screen_svg' not in section for section in snapshot['display']['sections']))
                    import os
                    destination=os.environ.get('PREPROCESSING_WIRE_DIR')
                    if destination:
                        directory=Path(destination);directory.mkdir(parents=True,exist_ok=True)
                        (directory/f"{scene['stop']}-{scene['tab']}.json").write_text(json.dumps({'scene':scene,'wire':wire,'response':sources[scene['source']].json()},ensure_ascii=False),encoding='utf8')
                    snapshots.append(result.json()['snapshot_artifact_id'])
        self.assertEqual(len(set(snapshots)),46)

    def test_different_tabs_are_independent_but_repeat_is_idempotent(self):
        scenes=[r for r in CATALOG['scenes'] if r['stop']=='smoothing']
        response=self.source('smoothing-profile')
        a=self.export(scenes[0],response);b=self.export(scenes[-1],response);again=self.export(scenes[0],response)
        self.assertEqual(a.status_code,202,a.text);self.assertEqual(b.status_code,202,b.text)
        self.assertNotEqual(a.json()['snapshot_artifact_id'],b.json()['snapshot_artifact_id'])
        self.assertEqual(a.json()['snapshot_artifact_id'],again.json()['snapshot_artifact_id'])
        self.assertEqual(a.json()['job']['job_id'],again.json()['job']['job_id'])

    def test_unknown_tab_and_source_mismatch_cannot_create_print_artifacts(self):
        scene=next(r for r in CATALOG['scenes'] if r['stop']=='missing' and r['tab']=='boxplot')
        response=self.source('missing-profile')
        result=self.export(scene,response)
        self.assertEqual(result.status_code,409,result.text)
        self.assertEqual(result.json()['code'],'source_unavailable')
        bad={**scene,'tab':'invented'};result=self.export(bad,response)
        self.assertEqual(result.status_code,422,result.text)

    def test_residual_and_fft_are_compositions_of_all_displayed_panels(self):
        for stop,tab,source in [('smoothing','residual','smoothing-profile'),('spectral','global','spectral-profile')]:
            scene=next(r for r in CATALOG['scenes'] if r['stop']==stop and r['tab']==tab)
            result=self.export(scene,self.source(source));self.assertEqual(result.status_code,202,result.text)
            snapshot=self.payload(result.json()['snapshot_artifact_id'])
            self.assertEqual(len(snapshot['display']['sections']),2)

    def test_scientific_panel_values_axes_and_metadata_match_the_shown_facts(self):
        cases=[('smoothing','residual','smoothing-profile'),('stationarity','rolling','stationarity-profile'),('spectral','global','spectral-profile')]
        for stop,tab,source in cases:
            scene=next(r for r in CATALOG['scenes'] if r['stop']==stop and r['tab']==tab)
            response=self.source(source);reply=self.export(scene,response);self.assertEqual(reply.status_code,202,reply.text)
            snapshot=self.payload(reply.json()['snapshot_artifact_id']);models=[s['shared_chart']['data'] for s in snapshot['display']['sections']]
            profile=response.json()['profile']
            if stop=='smoothing':
                self.assertEqual([r['residual'] for r in models[0]['points']],[r['residual'] for r in profile['points']])
                self.assertEqual([(r['x'],r['value']) for r in models[1]['points']],[(r['lag'],r['value']) for r in profile['residual_acf']])
            elif stop=='stationarity':
                for i,key in enumerate(['rolling_mean_z_before','rolling_std_ratio_before']):
                    self.assertEqual([r[key] for r in models[i]['points']],[r[key] for r in profile['points']])
                    self.assertTrue(any(r[key] is not None for r in models[i]['points']))
            else:
                self.assertEqual([r['x'] for r in models[0]['points']],[r['frequency'] for r in profile['fft']])
                self.assertEqual([r['power'] for r in models[1]['points']],[r['power'] for r in profile['periodogram']])
            coverage=snapshot['science_metadata']['coverage']
            self.assertEqual(coverage['input_rows'],150)
            self.assertEqual(coverage['valid_pairs'],150)
            self.assertIsNotNone(coverage['observed_start'])
            self.assertEqual(snapshot['science_metadata']['subject']['date_column'],'date')
