"""Container boundary: the shared scene catalog must exist in each image stage."""
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[2]
class PreprocessingImageAssets(unittest.TestCase):
    def test_api_copies_and_validates_the_runtime_catalog(self):
        source=(ROOT/'apps/api/Dockerfile').read_text(encoding='utf8')
        self.assertIn('COPY config/preprocessing_print_scenes.json ./config/',source)
        self.assertIn('from apps.api.preprocessing_scenes import CATALOG',source)
    def test_web_copies_catalog_in_build_and_runtime(self):
        source=(ROOT/'apps/standalone/Dockerfile').read_text(encoding='utf8')
        self.assertIn('COPY config/preprocessing_print_scenes.json ./config/',source)
        self.assertIn('COPY --from=build /repo/config/preprocessing_print_scenes.json ./config/',source)
    def test_renderer_copies_config_before_compiling(self):
        source=(ROOT/'apps/print-renderer/build/Dockerfile').read_text(encoding='utf8')
        self.assertLess(source.index('COPY config/ config/'),source.index('RUN npm run build'))
