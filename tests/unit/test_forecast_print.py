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


 def test_renderer_compiler_copies_each_shared_chart_component(self):
  # The host sees the full checkout; a renderer Docker compiler sees only COPY
  # inputs. Check imports in that narrower source filesystem.
  import re, tempfile
  presenter=Path('packages/ui/print/sharedPrintPresenter.tsx')
  imports=re.findall(r'from\s+[\'"]([.][.]/components/[^\'"]+)[\'"]',presenter.read_text(encoding='utf8'))
  self.assertTrue(imports,'shared chart import inventory must not be empty')
  with tempfile.TemporaryDirectory(prefix='renderer-copy-') as tmp:
   staged=materialize_renderer_compiler(Path(tmp))
   for module in imports:
    candidates=[(presenter.parent/module).with_suffix(ext) for ext in ('.tsx','.ts')]
    target=next((p for p in candidates if p.is_file()),None)
    self.assertIsNotNone(target,module)
    self.assertTrue((staged/target).is_file(),f'compiler COPY does not provide {target} imported by {presenter}')


def materialize_renderer_compiler(destination):
 """Replay this Dockerfile's compiler COPY source inputs, without Docker/npm.

 Used by the asset regression and the recorded tsc reproduction. Dependency
 installation, runtime-stage packaging and image hardening are separate gates.
 """
 import shlex, shutil
 root=Path(__file__).resolve().parents[2]
 for line in (root/'apps/print-renderer/build/Dockerfile').read_text(encoding='utf8').splitlines():
  if line.startswith('FROM ') and ' AS compiler' not in line:break
  if not line.startswith('COPY '):continue
  words=shlex.split(line);sources=words[1:-1];target=words[-1]
  if any(s.startswith('--') for s in sources):raise ValueError('unsupported compiler COPY flags')
  for source in sources:
   src=root/source;dest=destination/target
   if src.is_dir():shutil.copytree(src,dest,dirs_exist_ok=True)
   else:
    if len(sources)>1 or target.endswith('/'):dest=dest/src.name
    dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
 return destination
