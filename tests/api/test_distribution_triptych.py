"""PGV-DISTRIBUTION-3: actual HTTP source/freeze; no synthetic SVG."""
import copy
import json
from unittest.mock import patch
from tests.api import test_svis11_1_source_acceptance as source_acceptance

VIEW = 'upload.distribution.scatter'
COMPOSITION = 'distribution-triptych/1'

class DistributionTriptychTests(source_acceptance.SourceAcceptanceTests):
    # Reuse only the isolated harness and helpers, not its unrelated tests.
    __unittest_skip__ = False
    def distribution(self):
        r=self.client.get('/v1/session/dataset/distribution',params={'column':'value'})
        self.assertEqual(r.status_code,200,r.text)
        return r
    def source(self):
        from apps.api.visual_artifacts import list_visual_results
        from apps.api.artifact_store import get_artifact_object_store
        a=list_visual_results(self.session().run_id,view_id=VIEW)[-1]
        return a,json.loads(get_artifact_object_store().read_bytes(a.storage_key))
    def export(self,ref,**kw):
        body={'view_id':VIEW,'result_ref':ref,'date_column':'date','selection':{'selected_column':'value','composition':COMPOSITION},**kw}
        return self.client.post(f'/v1/documentation/runs/{self.session().run_id}/visuals',json=body)
    def snapshot(self,response):
        from apps.api.artifact_store import get_artifact_registry,get_artifact_object_store
        a=get_artifact_registry().get_artifact(response.json()['snapshot_artifact_id'])
        return json.loads(get_artifact_object_store().read_bytes(a.storage_key))
    def test_triptych_real_source_one_snapshot_all_arrays_units_and_idempotence(self):
        self.assertEqual(self.upload().status_code,200)
        r=self.distribution();a,p=self.source();before=copy.deepcopy(p)
        with patch('apps.api.chart_data.build_histogram',side_effect=AssertionError('no science on export')),patch('apps.api.chart_data.build_kde_meta',side_effect=AssertionError('no science on export')):
            out=self.export(a.refs['result_ref']);self.assertEqual(out.status_code,202,out.text)
            again=self.export(a.refs['result_ref']);self.assertEqual(again.status_code,202,again.text)
        self.assertEqual(out.json()['snapshot_artifact_id'],again.json()['snapshot_artifact_id'])
        self.assertEqual(out.json()['job']['job_id'],again.json()['job']['job_id'])
        snap=self.snapshot(out);section=snap['display']['sections'][0]
        self.assertEqual(section['shared_chart']['kind'],COMPOSITION)
        for key in ['column','scatter','histogram','kde','units','kde_bandwidth','kde_method']:
            self.assertEqual(section['shared_chart']['data'][key],r.json()[key])
        self.assertNotIn('screen_svg',section)
        self.assertEqual(snap['science_metadata']['subject']['units'],[r.json()['units']])
        self.assertEqual(snap['science_metadata']['coverage']['displayed_points'],len(r.json()['scatter']))
        self.assertEqual(snap['display']['title'],'Распределение признака «Синтетический показатель»')
        self.assertEqual(self.source()[1],before)
    def test_triptych_requires_exact_source_and_rejects_wrong_selection(self):
        self.upload();self.distribution();a,_=self.source()
        for body in [{'result_ref':None},{'result_ref':'vr-missing'},{'selection':{'composition':'bogus'}},{'selection':{'composition':COMPOSITION,'selected_column':'other'}}]:
            with self.subTest(body=body):
                out=self.export(a.refs['result_ref'],**body) if 'result_ref' not in body else self.export(body['result_ref'],**{k:v for k,v in body.items() if k!='result_ref'})
                self.assertIn(out.status_code,(409,422),out.text)
    def test_upgrade_issues_new_source_ref_and_keeps_old_single_artifact_immutable(self):
        from apps.api import visual_producers as producers
        from apps.api.artifact_store import canonical_json_bytes,artifact_content_sha256,get_artifact_object_store
        from apps.api.identity import SubjectRef
        from apps.api.visual_artifacts import freeze_visual_result
        self.upload();r=self.distribution();a,p=self.source()
        saved=producers.get_saved_visual_response(self.session().run_id,a.refs['result_ref'])
        old_params={k:v for k,v in saved.params.items() if k!='source_presentation_version'}
        old_ref=producers.visual_result_ref(old_params,saved.response,source_facts=saved.source_facts)
        self.assertNotEqual(a.refs['result_ref'],old_ref,'new adapter must not alias an existing single-view artifact')
        old=copy.deepcopy(p);old['execution']['result_ref']=old_ref
        del old['payload']['data']['distribution']
        old['payload']['digest']=artifact_content_sha256(canonical_json_bytes(old['payload']['data']))
        legacy=freeze_visual_result(self.session().run_id,SubjectRef.from_session(self.session().session_id),payload=old,session_id=self.session().session_id,expected_context_id=a.context_id,expected_data_revision=a.data_revision,extra_refs=a.refs)
        before=get_artifact_object_store().read_bytes(legacy.storage_key)
        again=self.distribution();self.assertEqual(again.headers['X-Visual-Result-Ref'],a.refs['result_ref'])
        out=self.export(a.refs['result_ref']);self.assertEqual(out.status_code,202,out.text)
        self.assertEqual(get_artifact_object_store().read_bytes(legacy.storage_key),before)

    def test_single_legacy_still_requires_svg(self):
        self.upload();self.distribution();a,_=self.source()
        out=self.export(a.refs['result_ref'],selection={'selected_column':'value'})
        self.assertEqual(out.status_code,422,out.text)

# Inherited source acceptance tests are intentionally not duplicated in this gate.
for _name in list(source_acceptance.SourceAcceptanceTests.__dict__):
    if _name.startswith('test_'):setattr(DistributionTriptychTests,_name,None)
