"""Real multipart → producer → durable freeze → print, no prefilled refs."""
import copy
import json
from pathlib import Path
from unittest.mock import patch

from tests.api.test_svis09_export_binding_http import _IsolationBase

ROOT = Path(__file__).resolve().parents[2]
NAME = 'forecast_monitor_synthetic_n150.csv'
VIEW = 'upload.chart.series'


class SourceAcceptanceTests(_IsolationBase):
    def setUp(self):
        super().setUp()
        self.client.cookies.set('cisstat_session_id','svis11-1-source-session',domain='testserver.local')

    def upload(self, *, demo=True, content=None, version='1'):
        return self.client.post('/v1/internal/upload',
            data={'demo_id':'forecast_monitor_n150','demo_version':version} if demo else {},
            files={'file':(NAME, content if content is not None else (ROOT/'tests/fixtures/svis11_1'/NAME).read_bytes(), 'text/csv')})

    def session(self):
        from apps.api.session_store import get_session_store
        return get_session_store().get(self.client.cookies['cisstat_session_id'])

    def chart(self):
        r=self.client.get('/v1/session/dataset/timeseries',params={'column':'value','date_column':'date'})
        self.assertEqual(r.status_code,200,r.text)
        return r

    def artifact(self, ref):
        from apps.api.visual_artifacts import list_visual_results
        from apps.api.artifact_store import get_artifact_object_store
        a=next(a for a in list_visual_results(self.session().run_id,view_id=VIEW) if a.refs['result_ref']==ref)
        return a,json.loads(get_artifact_object_store().read_bytes(a.storage_key))

    def test_real_demo_eager_freeze_has_name_source_units_label_and_time(self):
        self.assertEqual(self.upload().status_code,200)
        r=self.chart();a,p=self.artifact(r.headers['X-Visual-Result-Ref'])
        self.assertEqual(a.refs.get('dataset_name'),NAME)
        self.assertEqual(a.refs.get('dataset_source_kind'),'demo')
        self.assertEqual(r.json()['units']['value'],'усл. ед.')
        self.assertEqual(r.json().get('display_name'),'Синтетический показатель')
        self.assertEqual(r.json().get('time_axis_policy'),'utc-calendar/1')
        self.assertIsNone(p['execution']['computed_at'])
        self.assertTrue(a.refs.get('presentation_generated_at'))
        export=self.client.post(f'/v1/documentation/runs/{self.session().run_id}/visuals',json={
            'view_id':VIEW,'result_ref':r.headers['X-Visual-Result-Ref'],'date_column':'date',
            'screen_svg':'<svg xmlns="http://www.w3.org/2000/svg" width="926" height="354"><path d="M0 10L50 20"/></svg>',
            'selection':{'selected_column':'value'}})
        self.assertEqual(export.status_code,202,export.text)
        from apps.api.artifact_store import get_artifact_object_store,get_artifact_registry
        snap_a=get_artifact_registry().get_artifact(export.json()['snapshot_artifact_id'])
        snap=json.loads(get_artifact_object_store().read_bytes(snap_a.storage_key))
        self.assertEqual(snap['science_metadata']['dataset']['name'],NAME)
        self.assertEqual(snap['science_metadata']['subject']['display_name'],'Синтетический показатель')
        self.assertEqual(snap['science_metadata']['timing']['prepared_at'],a.refs['presentation_generated_at'])
        section=snap['display']['sections'][0]
        self.assertEqual(section['legend_ordering'],['Синтетический показатель'])
        self.assertEqual(section['axes'][1]['name'],'Синтетический показатель')

    def test_manual_file_with_same_name_and_bytes_stays_file_and_unknown_units(self):
        self.assertEqual(self.upload(demo=False).status_code,200)
        r=self.chart();a,_=self.artifact(r.headers['X-Visual-Result-Ref'])
        self.assertEqual(a.refs.get('dataset_source_kind'),'file')
        self.assertIsNone(r.json()['units']['value'])

    def test_forged_demo_fails_before_creating_session(self):
        for content,version in [(b'date,value\n2020-01-01,999','1'),(None,'wrong')]:
            with self.subTest(version=version):
                r=self.upload(content=content,version=version)
                self.assertEqual(r.status_code,422,r.text)
                self.assertIsNone(self.session())

    def test_only_dataset_metadata_change_versions_same_numeric_response(self):
        self.upload();r=self.chart();ref=r.headers['X-Visual-Result-Ref']
        old_a,old_p=self.artifact(ref);old=copy.deepcopy(old_a.refs)
        from apps.api.session_store import get_session_store
        s=self.session();s.dataset.name='Другое название.csv';get_session_store().save(s)
        changed=self.chart()
        self.assertEqual(changed.json(),r.json())
        self.assertNotEqual(changed.headers['X-Visual-Result-Ref'],ref)
        self.assertEqual(self.artifact(ref)[0].refs,old)
        self.assertEqual(self.artifact(ref)[1],old_p)

    def test_repeat_is_idempotent_and_metadata_change_creates_new_result(self):
        self.upload();r=self.chart();ref=r.headers['X-Visual-Result-Ref']
        old_a,old_p=self.artifact(ref);old=copy.deepcopy(old_a.refs)
        again=self.chart();self.assertEqual(again.headers['X-Visual-Result-Ref'],ref)
        self.assertEqual(self.artifact(ref)[0].refs['presentation_generated_at'],old['presentation_generated_at'])
        from apps.api.scientific_dataset_meta import set_column_meta
        from apps.api.session_store import get_session_store
        s=self.session();set_column_meta(s,column='value',display_name='Показатель аналитика',actor='test');get_session_store().save(s)
        changed=self.chart();self.assertNotEqual(changed.headers['X-Visual-Result-Ref'],ref)
        self.assertEqual(self.artifact(ref)[0].refs,old)
        self.assertEqual(self.artifact(ref)[1],old_p)

    def test_lazy_uses_capture_not_mutated_session_and_matches_eager_refs(self):
        self.upload()
        from apps.api import visual_producers as vp
        with patch.object(vp,'freeze_visual_from_response',side_effect=RuntimeError('test unavailable')):
            r=self.chart()
        ref=r.headers['X-Visual-Result-Ref'];s=self.session()
        saved=vp.get_saved_visual_response(s.run_id,ref)
        from apps.api.identity import SubjectRef
        s.dataset.name='AFTER.csv';s.dataset.source_kind='file';s.column_metadata.clear()
        a=vp.freeze_saved_visual(s.run_id,SubjectRef.from_session(s.session_id),view_id=VIEW,result_ref=ref,session_id=s.session_id)
        self.assertEqual(a.refs['dataset_name'],NAME)
        self.assertEqual(a.refs['dataset_source_kind'],'demo')
        self.assertEqual(a.refs['presentation_generated_at'],saved.presentation_generated_at)

    def test_session_and_run_restore_keep_demo_declaration_after_manual_same_bytes(self):
        self.upload();s=self.session();run_id=s.run_id
        from apps.api.session_store import session_to_dict,session_from_dict
        restored=session_from_dict(session_to_dict(s))
        self.assertEqual(restored.dataset.demo_id,'forecast_monitor_n150')
        self.assertEqual(restored.column_metadata['value']['authority'],'demo_catalog')
        self.upload(demo=False)  # same hash must not overwrite this run's source
        r=self.client.post(f'/v1/progress/runs/{run_id}/restore')
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(self.session().dataset.source_kind,'demo')
        self.assertEqual(self.chart().json()['units']['value'],'усл. ед.')

    def test_restore_refuses_corrupt_run_source_instead_of_guessing_origin(self):
        self.upload();run_id=self.session().run_id
        from apps.api.research_runs import get_dataset_file_store
        path=get_dataset_file_store()._run_source_path(run_id)
        data=json.loads(path.read_text());data['fingerprint']='wrong'
        path.write_text(json.dumps(data))
        r=self.client.post(f'/v1/progress/runs/{run_id}/restore')
        self.assertEqual(r.status_code,409,r.text)
        self.assertIn('источнике',r.json()['detail'])
