"""PA-07 gate repair: operator journal isolation and append-only worklog update."""
import json
from pathlib import Path
import tempfile
import unittest

from scripts.pa07.cifix.append_worklog import append_worklog, MARKER

ROOT = Path(__file__).resolve().parents[2]


class Pa07CiFixTests(unittest.TestCase):
    def test_operator_worklog_is_not_a_required_runtime_inventory_source(self):
        review = json.loads((ROOT/'docs/auth00/policy_review.json').read_text(encoding='utf-8'))
        self.assertNotIn('worklog/worklog17.md',review['reviewed_sources'])
        self.assertNotIn('worklog/worklog16.md',review['reviewed_sources'])
        inventory = json.loads((ROOT/'docs/auth00/inventory.json').read_text(encoding='utf-8'))
        self.assertNotIn('worklog/worklog17.md',inventory['source_fingerprints'])

    def test_append_preserves_existing_bytes_crlf_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            target, entry = Path(tmp)/'worklog16.md', Path(tmp)/'entry.md'
            original = b'\xef\xbb\xbfExisting user journal\r\n'
            target.write_bytes(original)
            entry.write_text(MARKER+'\nNew entry\n',encoding='utf-8')
            self.assertTrue(append_worklog(target,entry))
            first = target.read_bytes()
            self.assertTrue(first.startswith(original))
            self.assertIn(b'New entry\r\n',first)
            self.assertFalse(append_worklog(target,entry))
            self.assertEqual(target.read_bytes(),first)

    def test_missing_or_non_utf8_journal_is_not_created_or_rewritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            target, entry = Path(tmp)/'worklog16.md', Path(tmp)/'entry.md'
            entry.write_text(MARKER+'\nNew entry\n',encoding='utf-8')
            with self.assertRaises(FileNotFoundError): append_worklog(target,entry)
            self.assertFalse(target.exists())
            target.write_bytes(b'\xff\xfelegacy')
            with self.assertRaises(ValueError): append_worklog(target,entry)
            self.assertEqual(target.read_bytes(),b'\xff\xfelegacy')


if __name__ == '__main__': unittest.main()
