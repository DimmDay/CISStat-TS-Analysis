"""Frozen caption/default policy; no session science on export."""
import copy
import inspect
import unittest
from apps.api.science_sheet import SCIENCE_LAYOUT_VERSION, build_science_metadata
from tests.unit.test_svis10_print_bridge import snapshot

class ScienceSheetTests(unittest.TestCase):
    def test_new_defaults_are_portrait(self):
        from apps.api.print_schema import load_print_schema
        from apps.api.visual_exports import request_visual_export, build_visual_print_snapshot
        from apps.api.passport_documents import request_passport_document
        self.assertEqual(load_print_schema()['default_profile_id'], 'a4-portrait')
        from apps.api.document_jobs import DocumentDeliveryService
        for f in [request_visual_export, build_visual_print_snapshot, request_passport_document, DocumentDeliveryService.ensure_print_document_revision]:
            self.assertEqual(inspect.signature(f).parameters['profile_id'].default, 'a4-portrait')

    def test_caption_uses_exact_frozen_source_and_honest_unknowns(self):
        old = snapshot(); original = copy.deepcopy(old)
        facts = build_science_metadata(old, {}, {'dataset_name':'Цены.csv','dataset_source_kind':'file'})
        self.assertEqual(facts['dataset']['name'],'Цены.csv')
        self.assertEqual(facts['dataset']['source_kind'],'file')
        self.assertIsNone(facts['coverage']['input_rows'])
        self.assertEqual(old,original)

    def test_displayed_range_does_not_fabricate_observed_range(self):
        data={'shared_chart':{'kind':'timeseries','data':{'column':'Масса','date_column':'dt','units':{'value':'кг','reason':None},'points':[{'t':20,'y':1},{'t':10,'y':2}],'original_count':50,'sampled':True}}}
        facts=build_science_metadata(snapshot(),data,{})
        self.assertEqual(facts['subject']['name'],'Масса')
        self.assertEqual(facts['coverage']['displayed_start'],10)
        self.assertIsNone(facts['coverage']['observed_start'])
        self.assertEqual(facts['coverage']['displayed_points'],2)

    def test_frozen_caption_changes_print_identity(self):
        from apps.api.visual_exports import build_print_identity
        kwargs={'view_id':'upload.chart.series','result_ref':'vr-one','result_digest':'same','screen_svg_sha256':None,'profile_id':'a4-portrait','selection':{},'renderer_env_digest':'env'}
        a=build_print_identity(**kwargs,caption_facts={'dataset_name':'A'})
        b=build_print_identity(**kwargs,caption_facts={'dataset_name':'B'})
        self.assertNotEqual(a,b)
        self.assertIn(SCIENCE_LAYOUT_VERSION,a['layout_version'])

    def test_passport_metadata_is_captured_not_read_from_future_dataset(self):
        from apps.api.session_store import AnalysisSession, DatasetInfo
        import pandas as pd
        s=AnalysisSession(session_id='s')
        s.dataset=DatasetInfo(dataset_id='d',name='Исходный.csv',rows=2,columns=2,size_label='small',source_kind='file')
        s.target_column='value'
        p=s.append_passport_snapshot('start',{'basic_stats':{'n':2}},'f')
        s.dataset.name='Другое.csv'
        self.assertEqual(p.science_facts['dataset']['name'],'Исходный.csv')

    def test_scientific_chart_coverage_from_shown_series(self):
        """Декомпозиция (kind=scientific): показанный диапазон/число
        точек -- из series_data; observed НЕ фабрикуется из показанного."""
        presentation={'series':[
            {'id':'trend','label':'Тренд','role':'component','units':{'value':'шт.','reason':None}},
            {'id':'seasonal','label':'Сезонность','role':'component','units':{'value':'шт.','reason':None}},
        ],'axes':[
            {'orientation':'x','scale':'time','label':'Время (UTC)','units':{'value':None,'reason':'not_applicable'}},
            {'orientation':'y','scale':'linear','label':'Значение','units':{'value':'шт.','reason':None}},
        ]}
        data={'shared_chart':{'kind':'scientific','presentation':presentation,'series_data':{
            'trend':[{'t':100,'y':1.0},{'t':300,'y':2.0},{'t':200,'y':1.5}],
            'seasonal':[{'t':100,'y':0.5},{'t':300,'y':-0.5},{'t':200,'y':0.0}],
        }},
        'input_count':40,'valid_count':40,'selected_count':40}
        from apps.api.print_presenter import prepare_shared_snapshot
        prepared=prepare_shared_snapshot(snapshot(),data)
        facts=build_science_metadata(prepared,data,{})
        self.assertEqual(facts['coverage']['displayed_start'],100)
        self.assertEqual(facts['coverage']['displayed_end'],300)
        self.assertEqual(facts['coverage']['displayed_points'],3)
        self.assertIsNone(facts['coverage']['observed_start'])
        self.assertIsNone(facts['coverage']['observed_end'])
        self.assertEqual(facts['coverage']['input_rows'],40)
        self.assertEqual(facts['coverage']['valid_pairs'],40)
        self.assertEqual(facts['coverage']['selected_rows'],40)
        # единицы серий presentation попадают в subject; лист дедуплицирует
        # по форматированному тексту (scienceSheet.tsx)
        formatted={u['value'] for u in facts['subject']['units'] if u.get('value')}
        self.assertEqual(formatted,{'шт.'})

    def test_validation_table_counts_shown_rows(self):
        """Таблица «Типов данных»: displayed_rows -- число строк
        показанной таблицы (шапка листа), notes остаются секционными."""
        data={'rows':[{'name':'value'},{'name':'date'},{'name':'note'}],
              'notes':['Статус проверки: пройдена.']}
        facts=build_science_metadata(snapshot(),data,{})
        self.assertEqual(facts['coverage']['displayed_rows'],3)
        # секционные notes не попадают в science_metadata.notes --
        # там только честные факты ряда (исключения/сортировка/разрывы)
        self.assertEqual(facts['notes'],[])

if __name__=='__main__':unittest.main()

class ScienceSheetBoundsTests(unittest.TestCase):
    def test_bounds_and_selected_count_precede_display_sampling(self):
        import pandas as pd
        from apps.api.chart_data import build_timeseries_points
        result=build_timeseries_points(pd.Series(pd.date_range('2000-01-01',periods=100)),pd.Series(range(100)),max_points=10,full_threshold=20)
        self.assertEqual(result['selected_count'],100)
        self.assertEqual(result['observed_start'],946684800000)
        self.assertEqual(result['observed_end'],955238400000)
        self.assertLess(len(result['points']),100)

    def test_old_passport_restore_does_not_invent_caption_facts(self):
        from apps.api.session_store import _passport_snapshot_from_dict
        restored=_passport_snapshot_from_dict({'stage':'start','passport':{'n':2},'fingerprint':'f'})
        self.assertIsNone(restored.science_facts)

    def test_science_layout_rejects_unknown_marker_missing_facts_and_bad_counts(self):
        from apps.api.science_sheet import science_sheet_error
        new=snapshot();new['print'].update(layout_version=SCIENCE_LAYOUT_VERSION,presenter_version='pgv.print_presenter/2')
        self.assertIsNotNone(science_sheet_error(new))
        new['science_metadata']=build_science_metadata(new,{},{});self.assertIsNone(science_sheet_error(new))
        new['science_metadata']['coverage']['input_rows']=True;self.assertIsNotNone(science_sheet_error(new))
        new['print']['layout_version']='future';self.assertIsNotNone(science_sheet_error(new))
