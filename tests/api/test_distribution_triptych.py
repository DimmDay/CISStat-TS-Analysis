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

    def bound_export(self, response):
        return self.export(
            response.headers['X-Visual-Result-Ref'],
            expected_context_id=response.headers['X-Visual-Context-Id'],
            expected_data_revision=int(response.headers['X-Visual-Data-Revision']),
        )

    def select_structure(self):
        for path, body in [
            ('target-column', {'column': 'value'}),
            ('date-column', {'column': 'date', 'confirmed': True}),
        ]:
            response = self.client.post('/v1/session/' + path, json=body)
            self.assertEqual(response.status_code, 200, response.text)

    def test_refreshed_identical_distribution_after_structure_change_exports(self):
        from apps.api.artifact_store import get_artifact_object_store, get_artifact_registry
        self.upload()
        shown = self.distribution()
        old_artifact, _ = self.source()
        store = get_artifact_object_store()
        old_bytes = store.read_bytes(old_artifact.storage_key)
        self.select_structure()
        fresh = self.distribution()
        self.assertEqual(fresh.json(), shown.json(), 'the numbers did not change')
        self.assertNotEqual(fresh.headers['X-Visual-Context-Id'], shown.headers['X-Visual-Context-Id'])
        self.assertNotEqual(fresh.headers['X-Visual-Result-Ref'], shown.headers['X-Visual-Result-Ref'])
        out = self.bound_export(fresh)
        self.assertEqual(out.status_code, 202, out.text)
        again = self.distribution()
        self.assertEqual(again.headers['X-Visual-Result-Ref'], fresh.headers['X-Visual-Result-Ref'])
        repeat = self.bound_export(again)
        self.assertEqual(repeat.status_code, 202, repeat.text)
        self.assertEqual(repeat.json()['snapshot_artifact_id'], out.json()['snapshot_artifact_id'])
        self.assertEqual(repeat.json()['job']['job_id'], out.json()['job']['job_id'])
        self.assertEqual(store.read_bytes(old_artifact.storage_key), old_bytes)
        # A genuinely stale screen must still fail before creating any artifact.
        registry = get_artifact_registry()
        before = len(registry.list_artifacts(self.session().run_id))
        stale = self.bound_export(shown)
        self.assertEqual(stale.status_code, 409, stale.text)
        self.assertEqual(stale.json()['code'], 'context_changed')
        self.assertEqual(len(registry.list_artifacts(self.session().run_id)), before)

    def test_lazy_refresh_keeps_both_response_contexts_and_checks_cas(self):
        from apps.api import visual_producers as producers
        self.upload()
        shown = self.distribution()
        old_ref = shown.headers['X-Visual-Result-Ref']
        self.select_structure()
        with patch.object(producers, 'freeze_visual_from_response', side_effect=RuntimeError('eager unavailable')):
            fresh = self.distribution()
        new_ref = fresh.headers['X-Visual-Result-Ref']
        run_id = self.session().run_id
        self.assertNotEqual(new_ref, old_ref)
        self.assertEqual(producers.get_saved_visual_response(run_id, old_ref).context_id, shown.headers['X-Visual-Context-Id'])
        self.assertEqual(producers.get_saved_visual_response(run_id, new_ref).context_id, fresh.headers['X-Visual-Context-Id'])
        with patch('apps.api.chart_data.build_histogram', side_effect=AssertionError('no science on export')):
            out = self.bound_export(fresh)
        self.assertEqual(out.status_code, 202, out.text)

    def test_upgrade_preserves_v2_artifact_and_gives_current_response_new_ref(self):
        from apps.api import visual_producers as producers
        from apps.api.artifact_store import get_artifact_object_store
        from apps.api.identity import SubjectRef
        self.upload()
        with patch.object(producers, 'freeze_visual_from_response', side_effect=RuntimeError('eager unavailable')):
            shown = self.distribution()
        session = self.session()
        saved = producers.get_saved_visual_response(session.run_id, shown.headers['X-Visual-Result-Ref'])
        legacy_facts = copy.deepcopy(saved.source_facts)
        legacy_facts.pop('context', None)
        legacy_facts['version'] = 'svis.source/2'
        legacy = producers.freeze_visual_from_response(
            session.run_id, SubjectRef.from_session(session.session_id),
            view_id=VIEW, response=saved.response, params=saved.params,
            session_id=session.session_id, source_facts=legacy_facts,
            expected_context_id=saved.context_id, expected_data_revision=saved.data_revision,
        )
        store = get_artifact_object_store()
        old_bytes = store.read_bytes(legacy.storage_key)
        fresh = self.distribution()
        self.assertNotEqual(fresh.headers['X-Visual-Result-Ref'], legacy.refs['result_ref'])
        out = self.bound_export(fresh)
        self.assertEqual(out.status_code, 202, out.text)
        self.assertEqual(store.read_bytes(legacy.storage_key), old_bytes)

# Inherited source acceptance tests are intentionally not duplicated in this gate.
for _name in list(source_acceptance.SourceAcceptanceTests.__dict__):
    if _name.startswith('test_'):setattr(DistributionTriptychTests,_name,None)
