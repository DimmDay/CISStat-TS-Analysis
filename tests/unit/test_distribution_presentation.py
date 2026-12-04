"""Frozen transfer refuses partial/malformed inputs without reading current science."""
import copy
import unittest
from apps.api.distribution_presentation import frozen_triptych_source

class FrozenDistributionTests(unittest.TestCase):
    def source(self):
        return {'column':'value','units':{'value':'кг','reason':None},'non_null_count':2,
                'scatter_original_count':2,'scatter':[{'x':0,'y':1},{'x':1,'y':2}],
                'histogram':[{'x0':1,'x1':3,'count':2}], 'kde':[{'x':1,'y':.2},{'x':2,'y':.4}]}
    def take(self,source):
        return frozen_triptych_source({'distribution':source},{'selected_column':'value'})
    def test_exact_copy_preserves_values_and_does_not_alias_frozen_input(self):
        source=self.source();old=copy.deepcopy(source);out=self.take(source)
        self.assertEqual(out,source);out['scatter'][0]['y']=99;self.assertEqual(source,old)
    def test_malformed_models_are_rejected(self):
        for field,value in [('scatter',[{'x':0,'y':float('nan')}]),('histogram',[{'x0':1,'x1':0,'count':2}]),('histogram',[{'x0':1,'x1':2,'count':99}]),('kde',[{'x':1,'y':-.2}]),('units',{'value':'кг','reason':'unknown'}),('scatter_original_count',True),('column','other')]:
            with self.subTest(field=field,value=value):
                source=self.source();source[field]=value
                with self.assertRaises(ValueError):self.take(source)
    def test_missing_legacy_full_source_is_not_fabricated(self):
        with self.assertRaises(ValueError):frozen_triptych_source({'series':[{'x':0,'y':1}]},{'selected_column':'value'})
    def test_empty_or_constant_kde_needs_explicit_reason(self):
        source=self.source();source['kde']=None
        with self.assertRaises(ValueError):self.take(source)
        source['kde_not_applicable_reason']='константа';self.assertIsNone(self.take(source)['kde'])
