"""Frozen sensitivity printing; no browser, session or scientific recomputation."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from apps.api.print_presenter import prepare_shared_snapshot
from apps.api.visual_producers import build_visual_result_payload

class ForecastPrint(unittest.TestCase):
 def test_complete_table_and_honest_truncation_without_source_mutation(self):
  source=json.loads(Path('tests/fixtures/forecast_exports/responses.json').read_text(encoding='utf8'))['forecasting.forecast.sensitivity']
  source['sensitivity']['combos'][0]['params']['scenario']='Длинный_параметр'*80
  result=build_visual_result_payload('forecasting.forecast.sensitivity',source,result_ref='shown',computed_at=None,params={})
  data=result['payload']['data'];before=deepcopy(data)
  snapshot={'view_id':'forecasting.forecast.sensitivity','print':{},'display':{'sections':[{'section_id':'main','renderer_kind':'html_cards','axes':[],'units':deepcopy(result['units'])}]}}
  out=prepare_shared_snapshot(snapshot,data)
  self.assertEqual(out['display']['presentation_version'],'pgv.forecast_report/1')
  section=out['display']['sections'][0]
  self.assertEqual(section['renderer_kind'],'html_table')
  self.assertEqual([c['id'] for c in section['shared_table']['columns']],['combo','params','terminal','steps'])
  self.assertEqual(section['shared_table']['rows'],data['rows'])
  self.assertEqual(section['shared_table']['columns'][2]['units'],{'value':None,'reason':'unknown'})
  self.assertIn('усечён', ' '.join(section['notes']))
  self.assertIn('Длинный_параметр'*80,section['shared_table']['rows'][0]['params'])
  self.assertEqual(data,before)
  self.assertEqual(snapshot['display']['sections'][0]['renderer_kind'],'html_cards')

 def test_new_print_catalog_is_in_deployed_api_web_and_renderer_builds(self):
  api=Path('apps/api/Dockerfile').read_text(encoding='utf8')
  web=Path('apps/standalone/Dockerfile').read_text(encoding='utf8')
  renderer=Path('apps/print-renderer/build/Dockerfile').read_text(encoding='utf8')
  self.assertIn('COPY config/forecast_print_scenes.json ./config/',api)
  self.assertIn('COPY config/forecast_print_scenes.json ./config/',web)
  self.assertIn('COPY --from=build /repo/config/forecast_print_scenes.json ./config/',web)
  self.assertIn('COPY config/ config/',renderer)
