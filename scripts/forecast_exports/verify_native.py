"""Forecasting native oracle: real browser required; missing is a hard failure."""
import argparse, json, os, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from apps.api.print_page_sets import validate_page_set

def run(target):
 if not os.environ.get('CISSTAT_TEST_CHROMIUM_PATH'):raise ValueError('CISSTAT_TEST_CHROMIUM_PATH is required; native checks were NOT run')
 if target.exists() and any(target.iterdir()):raise ValueError('Use a new empty native evidence directory')
 target.mkdir(parents=True,exist_ok=True)
 subprocess.run([sys.executable,str(ROOT/'scripts/forecast_exports/fixtures.py'),str(target)],cwd=ROOT,check=True)
 subprocess.run(['node',str(ROOT/'scripts/forecast_exports/chromium.cjs'),str(target)],cwd=ROOT,check=True)
 report=json.loads((target/'native-report.json').read_text(encoding='utf8'))
 assert report['passed'] and len(report['cases'])==21
 indexed={case['name']:case for case in report['cases']};count=0;refusals=0
 for wire in target.glob('forecasting.*.json'):
  p=json.loads(wire.read_text(encoding='utf8'));case=indexed[wire.name]
  if case.get('expected_refusal'):
   assert p['snapshot']['print']['profile_id']=='figure-landscape' and case['expected_refusal'] in ('render_content_overflow','export_too_large')
   assert not wire.with_suffix('.zip').exists();refusals+=1
  else:
   result=validate_page_set(wire.with_suffix('.zip').read_bytes(),p)
   assert result.format in ('png','zip');count+=1
 assert count+refusals==21
 print(json.dumps({'passed':True,'native_cases':count,'compact_profile_refusals':refusals,'boundary':'validated PNG/ZIP, complete metadata/manifest; A4 refusals forbidden'}))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path);args=p.parse_args()
 if args.out:run(args.out.resolve())
 else:
  with tempfile.TemporaryDirectory(prefix='forecast-native-') as tmp:run(Path(tmp))
if __name__=='__main__':main()
