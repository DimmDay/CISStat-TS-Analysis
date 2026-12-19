"""Complete Forecasting HTTP/download corpus and compiled print SSR, no browser."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',required=True,action='store_true');p.parse_args()
 with tempfile.TemporaryDirectory(prefix='forecast-wire-') as tmp:
  env={**os.environ,'FORECAST_WIRE_DIR':tmp}
  result=subprocess.run([sys.executable,'-m','unittest','tests.api.test_forecast_exports','tests.unit.test_forecast_print','-v'],cwd=ROOT,env=env)
  if result.returncode:return result.returncode
  return subprocess.run(['node',str(ROOT/'scripts/forecast_exports/verify_ssr.cjs'),tmp],cwd=ROOT).returncode
if __name__=='__main__':raise SystemExit(main())
