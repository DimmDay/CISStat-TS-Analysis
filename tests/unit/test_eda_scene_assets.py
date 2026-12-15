"""The versioned EDA catalog is a required image asset in all consumers."""
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[2]
class EdaImageAssets(unittest.TestCase):
 def test_api_copies_and_checks_the_runtime_catalog(self):
  source=(ROOT/'apps/api/Dockerfile').read_text(encoding='utf8')
  self.assertIn('COPY config/eda_print_scenes.json ./config/',source)
  self.assertIn('from apps.api.eda_scenes import CATALOG',source)
 def test_web_copies_catalog_in_both_stages(self):
  source=(ROOT/'apps/standalone/Dockerfile').read_text(encoding='utf8')
  self.assertIn('COPY config/eda_print_scenes.json ./config/',source)
  self.assertIn('COPY --from=build /repo/config/eda_print_scenes.json ./config/',source)
 def test_renderer_includes_config_before_build(self):
  source=(ROOT/'apps/print-renderer/build/Dockerfile').read_text(encoding='utf8')
  self.assertLess(source.index('COPY config/ config/'),source.index('RUN npm run build'))
