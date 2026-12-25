import copy,json,unittest
from pathlib import Path
from scripts.pa06.verify import validate_matrix, require_final
ROOT=Path(__file__).resolve().parents[2]
class EvidenceTests(unittest.TestCase):
 def setUp(self):self.matrix=json.loads((ROOT/'scripts/pa06/acceptance.json').read_text())
 def test_all_acceptance_ids_are_required(self):
  validate_matrix(self.matrix,ROOT)
  bad=copy.deepcopy(self.matrix);bad['cases'].pop(31)
  with self.assertRaises(ValueError):validate_matrix(bad,ROOT)
 def test_unknown_or_unsafe_proof_cannot_claim_coverage(self):
  bad=copy.deepcopy(self.matrix);bad['cases'][0]['jest_files']=['../../other.test.tsx']
  with self.assertRaises(ValueError):validate_matrix(bad,ROOT)
  bad=copy.deepcopy(self.matrix);bad['cases'][1]['native'][0]['method']='test_invented_acceptance'
  with self.assertRaises(ValueError):validate_matrix(bad,ROOT)
 def test_running_skipped_or_partial_evidence_is_not_a_pass(self):
  good={'passed':True,'complete':True};require_final(good)
  for bad in [{},{'passed':True},{'passed':False,'complete':True},{'passed':True,'complete':False}]:
   with self.assertRaises(ValueError):require_final(bad)
