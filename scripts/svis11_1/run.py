"""Native SVIS-11.1 proof; prerequisites are mandatory, never skipped."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[2]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path);args=p.parse_args()
    if not os.environ.get('CISSTAT_TEST_CHROMIUM_PATH'):p.error('CISSTAT_TEST_CHROMIUM_PATH required')
    def run(out):
        out.mkdir(parents=True,exist_ok=True)
        subprocess.run([sys.executable,str(ROOT/'scripts/svis11_1/source_fixture.py'),str(out/'source.json')],cwd=ROOT,check=True)
        subprocess.run(['node',str(ROOT/'scripts/svis11_1/native.cjs'),str(out)],cwd=ROOT,check=True)
    if args.out:run(args.out.resolve())
    else:
        with tempfile.TemporaryDirectory(prefix='svis11-1-') as tmp:run(Path(tmp))
    return 0
if __name__=='__main__':raise SystemExit(main())
