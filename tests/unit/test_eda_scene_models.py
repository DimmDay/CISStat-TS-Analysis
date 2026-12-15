"""Pure display invariants: p-value bounds, full dense matrix and honest NA labels."""
import unittest
from apps.api.eda_scenes import Models,DIM,_bin_label
class EdaSceneModels(unittest.TestCase):
 def test_probability_underflow_is_not_printed_as_exact_zero(self):
  m=Models({'stop':'distribution','tab':'tests','label':'Тесты'},{},{'eda_units':DIM})
  row=m.table([{'p_value':0,'q_value':1e-14,'statistic':0,'missing':None}])['shared_table']['rows'][0]
  self.assertEqual(row['p_value'],'<0,0001');self.assertEqual(row['q_value'],'<0,0001')
  self.assertEqual(row['statistic'],0);self.assertIsNone(row['missing'])
 def test_dense_matrix_keeps_all_cells_for_existing_readable_bands(self):
  m=Models({'stop':'feature_select','tab':'matrix','label':'Матрица'},{},{'eda_units':DIM})
  names=[f'X{i}' for i in range(10)];values=[[1 if i==j else -.2 for j in range(10)] for i in range(10)]
  model=m.heatmap(names,names,values,domain=(-1,1))['shared_heatmap']
  self.assertNotIn('render_as',model);self.assertEqual(model['matrix']['values'],values)
  self.assertEqual(model['descriptor']['color_policy'],'feature-correlation/1')
 def test_missing_bin_labels_are_explicit_and_zero_labels_survive(self):
  for v in [None,'','NaN','NaT','None','null']:self.assertEqual(_bin_label(v),'Пропуски (NA)')
  self.assertEqual(_bin_label('0'),'0')
 def test_selected_stats_column_never_keeps_another_columns_display_name(self):
  from apps.api.eda_scenes import apply_snapshot,CATALOG,SOURCE_VERSION
  from copy import deepcopy
  scene=next(s for s in CATALOG['scenes'] if s['stop']=='descriptive' and s['tab']=='table')
  source={'version':SOURCE_VERSION,'source_id':'stats','params':{'eda_column':'old','eda_column_units':{}},'response':{'columns':[{'name':'new','non_null_count':5,'stats':None}]}}
  snapshot={'display':{},'method':{},'science_metadata':{'subject':{'name':'old','display_name':'Старое имя'},'coverage':{},'notes':[]}}
  refs={'column_metadata':{'new':{'display_name':{'value':'Новое имя'}}}}
  result=apply_snapshot(deepcopy(snapshot),{'eda_source':source},scene,{'selected_column':'new'},refs)
  self.assertEqual(result['science_metadata']['subject']['display_name'],'Новое имя')
  result=apply_snapshot(deepcopy(snapshot),{'eda_source':source},scene,{'selected_column':'new'})
  self.assertIsNone(result['science_metadata']['subject']['display_name'])
