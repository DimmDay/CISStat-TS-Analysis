"""Pixel-derived OCR regions; no expected text is given to the recognizer."""
import argparse
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw
from scripts.pgv13accept import client as C, oracles as O, verify_vm as V


class PixelOCRTests(unittest.TestCase):
    def image(self, folder):
        image = Image.new('RGB', (2480, 3508), 'white')
        draw = ImageDraw.Draw(image)
        draw.rectangle((40, 100, 250, 145), fill='black')
        draw.rectangle((40, 3400, 250, 3445), fill='black')
        path = Path(folder) / 'source.png'
        image.save(path, dpi=(300, 300))
        return path

    def test_regions_include_footer_and_project_words_to_original_pixels(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.image(folder)
            before = path.read_bytes()
            commands = []

            def capture(cmd):
                commands.append(cmd)
                with Image.open(cmd[1]) as crop:
                    self.assertLessEqual(crop.width * crop.height, O.OCR_MAX_PIXELS)
                return ('left\ttop\twidth\theight\tconf\ttext\n'
                        '24\t24\t30\t30\t95\tБЕРЁЗА\n')

            with patch.object(O, 'capture', side_effect=capture):
                result = O.recognize_png(path)
            self.assertEqual(len(result['regions']), 2)
            self.assertEqual([r['scale'] for r in result['regions']],[1,1])
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(result['source_sha256'], O.sha(before))
            words = list(csv.DictReader(io.StringIO(result['tsv']), delimiter='\t'))
            self.assertEqual([(int(w['left']), int(w['top'])) for w in words], [(56,116),(56,3416)])
            self.assertTrue(O.check_ocr(result['tsv'], ['БЕРЁЗА'], [], (2480,3508), {'БЕРЁЗА':2})['passed'])
            with self.assertRaisesRegex(ValueError, 'occurrence'):
                O.check_ocr(result['tsv'], ['БЕРЁЗА'], [], (2480,3508), {'БЕРЁЗА':3})
            self.assertEqual([cmd[cmd.index('-l')+1] for cmd in commands],['rus+eng','eng']*2)
            self.assertTrue(all(cmd[cmd.index('--psm')+1] == '11' for cmd in commands))
            self.assertEqual(result['pipeline'], 'pgv13.pixel_bands_bilingual/2')

    def test_single_digit_short_bands_use_block_segmentation_by_pixel_height_only(self):
        with tempfile.TemporaryDirectory() as folder:
            for height,expected in ((31,'6'),(32,'6'),(33,'11')):
                path=Path(folder)/'source.png'
                image=Image.new('RGB',(300,200),'white')
                ImageDraw.Draw(image).rectangle((40,50,80,50+height-1),fill='black')
                image.save(path)
                commands=[]
                def capture(cmd):
                    commands.append(cmd)
                    return 'left\ttop\twidth\theight\tconf\ttext\n8\t8\t10\t10\t95\t7\n'
                with self.subTest(height=height),patch.object(O,'capture',side_effect=capture):
                    result=O.recognize_png(path)
                    self.assertEqual(len(commands),2)
                    self.assertTrue(all(cmd[cmd.index('--psm')+1]==expected for cmd in commands))
                    self.assertEqual(result['regions'][0]['psm'],int(expected))
                    self.assertEqual(result['regions'][0]['scale'],3 if height<=32 else 1)
                    self.assertEqual(result['regions'][0]['ink_height_px'],height)

    def test_sparse_mode_is_fixed_without_expected_text_or_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            commands = []
            def capture(cmd):
                commands.append(cmd)
                return ('left\ttop\twidth\theight\tconf\ttext\n'
                        '24\t24\t30\t30\t95\t3/7\n')
            with patch.object(O, 'capture', side_effect=capture):
                result = O.recognize_png(self.image(folder))
            self.assertEqual(len(commands), 4)  # two bands, two languages, no retries
            self.assertTrue(all(cmd[cmd.index('--psm')+1] == '11' for cmd in commands))
            self.assertTrue(all('whitelist' not in ' '.join(cmd) for cmd in commands))
            with self.assertRaisesRegex(ValueError, 'numeric'):
                O.check_document_ocr(result['tsv'], result['latin_tsv'], [], ['37'], (2480,3508))

    def test_wrong_russian_letter_is_not_normalized_into_the_expected_word(self):
        text = 'left\ttop\twidth\theight\tconf\ttext\n1\t1\t100\t30\t95\tПаспорт своиств ряда\n'
        with self.assertRaisesRegex(ValueError, 'missing'):
            O.check_document_ocr(text, text, ['Паспорт свойств ряда'], [], (2480,3508))

    def test_small_font_wrong_word_and_low_confidence_still_fail(self):
        with tempfile.TemporaryDirectory() as folder:
            for text, conf in [('Keteropnensniie',95), ('категориальные',0)]:
                with self.subTest(text=text, conf=conf), patch.object(O, 'capture', return_value=
                    f'left\ttop\twidth\theight\tconf\ttext\n24\t24\t30\t30\t{conf}\t{text}\n'):
                    result = O.recognize_png(self.image(folder))
                    with self.assertRaises(ValueError):
                        O.check_ocr(result['tsv'], ['категориальные'], [], (2480,3508))

    def test_bad_crop_coordinates_are_rejected_before_projection(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(O, 'capture', return_value=
            'left\ttop\twidth\theight\tconf\ttext\n99999\t0\t30\t30\t95\tОпределения\n'):
            with self.assertRaisesRegex(ValueError, 'bounds'):
                O.recognize_png(self.image(folder))

    def test_upscale_adapts_to_pixel_budget_without_dropping_a_region(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(O,'OCR_MAX_PIXELS',20_000), \
            patch.object(O,'capture',return_value='left\ttop\twidth\theight\tconf\ttext\n8\t8\t10\t10\t95\tТекст\n'):
            result=O.recognize_png(self.image(folder))
            self.assertEqual(len(result['regions']),2)
            self.assertTrue(all(region['scale']==1 for region in result['regions']))

    def test_source_contract_preserves_unknown_group_key(self):
        self.assertIn('seasonal_periods', C.GROUPS)
        self.assertNotIn('Сезонные периоды', C.GROUPS)
        self.assertEqual(set(C.passport(0)), {'basic_stats','freq','stationarity','determinism',
            'autocorrelation','trend','seasonality','seasonal_periods','fft','wavelet','certificate_tail'})

    def test_phrases_are_not_assembled_across_languages(self):
        def words(text):
            return 'left\ttop\twidth\theight\tconf\ttext\n1\t1\t30\t30\t95\t'+text+'\n'
        with self.assertRaisesRegex(ValueError, 'missing'):
            O.check_document_ocr(words('Качественные'),words('категориальные'),
                                  ['Качественные категориальные'],[],(2480,3508))
        with self.assertRaisesRegex(ValueError, 'FFT'):
            O.check_document_ocr(words('FFT'),words('ЕЕТ'),['FFT'],[],(2480,3508))

    def test_finalize_reports_ocr_failure_without_calling_it_postgres_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'report.json'
            path.write_text(json.dumps({'automated_passed':False, 'detail':'PNG pixel/OCR checks failed for: p02-missing'}))
            with self.assertRaisesRegex(ValueError, 'pixel/OCR'):
                V.finalize(argparse.Namespace(report=path, review=Path(folder)/'absent.json'))


if __name__ == '__main__':
    unittest.main()
