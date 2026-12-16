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


class DemoCatalogUnitsTests(_IsolationBase):
    """Семантически верные единицы измерения осей демо-датасетов
    (точечная правка 2026-12-16, отчёт тимлида).

    Демо -- синтетические витринные наборы; для каждого из четырёх
    серверный reviewed каталог (apps/api/data/demo_catalog.json,
    зеркало packages/ui/lib/demoDatasets.ts) обязан декларировать
    единицы оси X (календарная колонка: день/месяц/торговый день, UTC)
    и оси Y (значения). Единицы -- доверенный слой SVIS-02
    (authority=demo_catalog): они всплывают на ответе ряда остановки
    «График» (units/display_name) и в captured per-column metadata
    freeze-источников. Единицы НЕ выводятся из значений -- только
    декларация."""

    DECLARED = {
        'forecast_monitor_n150': ('forecast_monitor_synthetic_n150.csv', {
            'date': ('Дата', 'месяц (UTC)'),
            'value': ('Синтетический показатель', 'усл. ед.'),
        }),
        'retail_revenue': ('demo_retail_revenue.csv', {
            'date': ('Дата', 'день (UTC)'),
            'revenue': ('Дневная выручка', 'руб.'),
        }),
        'energy_consumption': ('demo_energy_consumption.csv', {
            'month': ('Дата', 'месяц (UTC)'),
            'consumption_mwh': ('Потребление электроэнергии', 'МВт·ч'),
        }),
        'finance_ohlcv': ('demo_finance_ohlcv.csv', {
            'date': ('Дата', 'торговый день (UTC)'),
            'open': ('Цена открытия', 'усл. ден. ед.'),
            'high': ('Максимум дня', 'усл. ден. ед.'),
            'low': ('Минимум дня', 'усл. ден. ед.'),
            'close': ('Цена закрытия', 'усл. ден. ед.'),
            'volume': ('Объём торгов', 'шт.'),
        }),
    }

    def setUp(self):
        super().setUp()
        self.client.cookies.set('cisstat_session_id', 'demo-units-session', domain='testserver.local')

    def test_all_four_demos_declare_axes_units_and_surface_on_timeseries(self):
        import json
        from apps.api.session_store import get_session_store
        catalog = json.loads((ROOT / 'apps/api/data/demo_catalog.json').read_text(encoding='utf-8'))
        for demo_id, (filename, columns) in self.DECLARED.items():
            with self.subTest(demo=demo_id):
                entry = next(r for r in catalog['datasets'] if r['id'] == demo_id)
                expected = {c: {'display_name': d, 'units': u} for c, (d, u) in columns.items()}
                self.assertEqual(entry['columns'], expected)
                r = self.client.post('/v1/internal/upload',
                    data={'demo_id': demo_id, 'demo_version': '1'},
                    files={'file': (filename, (ROOT / 'tests/fixtures/svis11_1' / filename).read_bytes(), 'text/csv')})
                self.assertEqual(r.status_code, 200, r.text)
                session = get_session_store().get(self.client.cookies['cisstat_session_id'])
                # Ось X: календарная колонка описана каталогом (единица
                # шага дискретизации времени), display_name тоже.
                date_col = 'month' if demo_id == 'energy_consumption' else 'date'
                self.assertEqual(session.column_metadata[date_col]['units'], columns[date_col][1])
                self.assertEqual(session.column_metadata[date_col]['display_name'], columns[date_col][0])
                self.assertEqual(session.column_metadata[date_col]['authority'], 'demo_catalog')
                # Ось Y: единица и display_name исследуемого признака
                # всплывают на ответе ряда остановки «График» (XOR-форма).
                target = next(c for c in columns if c != date_col)
                tr = self.client.get('/v1/session/dataset/timeseries',
                    params={'column': target, 'date_column': date_col})
                self.assertEqual(tr.status_code, 200, tr.text)
                body = tr.json()
                self.assertEqual(body['units'], {'value': columns[target][1], 'reason': None})
                self.assertEqual(body.get('display_name'), columns[target][0])

    def test_demo_units_reach_captured_source_facts_columns(self):
        """Captured per-column metadata (EDA/freeze source_facts) несёт
        декларации осей: колонка даты и значения -- с units/display_name
        из каталога, authority=demo_catalog."""
        import json
        from apps.api.session_store import get_session_store
        from apps.api.scientific_dataset_meta import column_meta_block
        filename, columns = self.DECLARED['finance_ohlcv']
        r = self.client.post('/v1/internal/upload',
            data={'demo_id': 'finance_ohlcv', 'demo_version': '1'},
            files={'file': (filename, (ROOT / 'tests/fixtures/svis11_1' / filename).read_bytes(), 'text/csv')})
        self.assertEqual(r.status_code, 200, r.text)
        session = get_session_store().get(self.client.cookies['cisstat_session_id'])
        block = column_meta_block(session)
        self.assertEqual(set(block), set(columns))
        self.assertEqual(block['open']['units'], {'value': 'усл. ден. ед.'})
        self.assertEqual(block['date']['units'], {'value': 'торговый день (UTC)'})
        self.assertEqual(block['volume']['display_name'], {'value': 'Объём торгов'})


class ValidationPrintAcceptanceTests(_IsolationBase):
    """Real upload/validation/export, including the unconfirmed Structure path."""

    VIEWS = (
        'validation.data_types.matrix', 'validation.ranges.overview',
        'validation.consistency.overview', 'validation.uniqueness.overview',
        'validation.inclusion.overview', 'validation.referential.overview',
        'validation.text_quality.overview', 'validation.regularity.overview',
        'validation.sufficiency.overview',
    )

    def setUp(self):
        super().setUp()
        self.client.cookies.set('cisstat_session_id', 'validation-png-source', domain='testserver.local')

    def upload(self, content=None):
        response = self.client.post('/v1/internal/upload', files={
            'file': ('validation.csv', content if content is not None else
                     (ROOT/'tests/fixtures/svis11_1'/NAME).read_bytes(), 'text/csv')})
        self.assertEqual(response.status_code, 200, response.text)

    def session(self):
        from apps.api.session_store import get_session_store
        return get_session_store().get(self.client.cookies['cisstat_session_id'])

    def validate(self):
        response = self.client.get('/v1/session/dataset/validate')
        self.assertEqual(response.status_code, 200, response.text)
        return response

    def export(self, view, response=None):
        body = {'view_id': view, 'profile_id': 'a4-portrait'}
        if response is not None:
            body.update(result_ref=response.headers['X-Visual-Result-Ref'],
                        expected_context_id=response.headers['X-Visual-Context-Id'],
                        expected_data_revision=int(response.headers['X-Visual-Data-Revision']))
        return self.client.post(f'/v1/documentation/runs/{self.session().run_id}/visuals', json=body)

    def payload(self, artifact_id):
        from apps.api.artifact_store import get_artifact_object_store, get_artifact_registry
        artifact = get_artifact_registry().get_artifact(artifact_id)
        return json.loads(get_artifact_object_store().read_bytes(artifact.storage_key))

    def test_all_nine_tables_export_after_real_validation_without_confirming_structure(self):
        self.upload()
        response = self.validate()
        self.assertIsNone(self.session().date_column)
        from apps.api.print_render_payload import build_print_render_payload_from_basis
        # Export transfers facts; it must never run validation or date detection.
        with patch('apps.api.routers.session.validate_dataframe', side_effect=AssertionError('science during export')), \
             patch('app.data.detectors.score_all_columns_as_date', side_effect=AssertionError('date detection during export')):
            for view in self.VIEWS:
                with self.subTest(view=view):
                    result = self.export(view)  # Exact legacy request sent by the current UI.
                    self.assertEqual(result.status_code, 202, result.text)
                    snapshot = self.payload(result.json()['snapshot_artifact_id'])
                    self.assertEqual(snapshot['refs']['date_column'], 'date')
                    self.assertEqual(snapshot['science_metadata']['subject']['date_column'], 'date')
                    table = snapshot['display']['sections'][0]['shared_table']
                    if view == self.VIEWS[0]:
                        self.assertEqual([row['name'] for row in table['rows']],
                                         [row['name'] for row in response.json()['type_profile']])
                    else:
                        check_id = view.split('.')[1]
                        self.assertEqual(table['rows'], response.json()['checks'][check_id]['items'])
                    basis = {'snapshot': snapshot, 'visual_result': self.payload(result.json()['result_artifact_id'])}
                    # The worker's real payload builder must accept the frozen content.
                    wire = build_print_render_payload_from_basis(basis, request_id='validation-png-source')
                    self.assertEqual(wire['schema_version'], 'pgv.render_payload/2')
                    self.assertEqual(wire['sections'][0]['shared_table'], table)
        self.assertIsNone(self.session().date_column)  # No implicit confirmation/POST.

    def test_lazy_response_bound_export_keeps_the_same_captured_date(self):
        self.upload()
        with patch('apps.api.visual_producers.freeze_visual_from_response', side_effect=RuntimeError('eager unavailable')):
            response = self.validate()
        result = self.export(self.VIEWS[0], response)
        self.assertEqual(result.status_code, 202, result.text)
        snapshot = self.payload(result.json()['snapshot_artifact_id'])
        self.assertEqual(snapshot['refs']['date_column'], 'date')
        self.assertEqual(snapshot['binding']['kind'], 'response_bound')

    def test_export_uses_frozen_date_without_reading_mutable_session_date(self):
        self.upload()
        response = self.validate()
        with patch('apps.api.visual_exports._session_date_column', side_effect=AssertionError('mutable date read')):
            result = self.export(self.VIEWS[0], response)
        self.assertEqual(result.status_code, 202, result.text)
        self.assertEqual(self.payload(result.json()['snapshot_artifact_id'])['refs']['date_column'], 'date')

    def test_date_only_change_versions_result_without_rewriting_history(self):
        self.upload(b'date,other_date,value\n2024-01-01,2024-01-01,1\n2024-01-02,2024-01-02,2\n2024-01-03,2024-01-03,3\n')
        from apps.api.session_store import get_session_store
        from apps.api.visual_artifacts import list_visual_results
        from apps.api.artifact_store import get_artifact_object_store
        session = self.session()
        session.validation_rule_overrides = {'regularity': {'date_column': 'date'}}
        get_session_store().save(session)
        before = self.validate()
        old = list_visual_results(session.run_id, view_id=self.VIEWS[0])[-1]
        old_bytes = get_artifact_object_store().read_bytes(old.storage_key)
        old_refs = copy.deepcopy(old.refs)
        session = self.session()
        session.validation_rule_overrides = {'regularity': {'date_column': 'other_date'}}
        get_session_store().save(session)
        after = self.validate()
        self.assertEqual(before.json(), after.json())
        self.assertNotEqual(before.headers['X-Visual-Result-Ref'], after.headers['X-Visual-Result-Ref'])
        self.assertEqual(get_artifact_object_store().read_bytes(old.storage_key), old_bytes)
        self.assertEqual(old.refs, old_refs)
        result = self.export(self.VIEWS[0], after)
        self.assertEqual(result.status_code, 202, result.text)
        self.assertEqual(self.payload(result.json()['snapshot_artifact_id'])['refs']['date_column'], 'other_date')

    def test_absent_or_invalid_date_is_not_fabricated(self):
        from apps.api.session_store import get_session_store
        for content, overrides in [
            (b'value\n1\n2\n3\n', {}),
            (None, {'regularity': {'date_column': 'missing'}}),
        ]:
            with self.subTest(overrides=overrides):
                self.upload(content)
                session = self.session()
                session.validation_rule_overrides = overrides
                get_session_store().save(session)
                response = self.validate()
                result = self.export(self.VIEWS[0], response)
                self.assertEqual(result.status_code, 409, result.text)
                self.assertEqual(result.json()['code'], 'source_unavailable')
                self.assertIn('date_column', result.json()['message'])

    def test_stale_context_is_rejected_without_creating_print_artifacts(self):
        self.upload()
        response = self.validate()
        from apps.api.artifact_store import get_artifact_registry
        registry = get_artifact_registry()
        # A real date selection changes calculation context without changing CSV bytes.
        selected = self.client.post('/v1/session/date-column', json={'column': 'date', 'confirmed': True})
        self.assertEqual(selected.status_code, 200, selected.text)
        old = registry.list_artifacts(self.session().run_id)
        result = self.export(self.VIEWS[0], response)
        self.assertEqual(result.status_code, 409, result.text)
        self.assertEqual(result.json()['code'], 'context_changed')
        self.assertEqual(registry.list_artifacts(self.session().run_id), old)
