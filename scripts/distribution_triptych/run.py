"""Strict native distribution triptych acceptance (no skip fallback)."""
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
        subprocess.run([sys.executable,str(ROOT/'scripts/distribution_triptych/source_fixture.py'),str(out)],cwd=ROOT,check=True)
        subprocess.run(['node',str(ROOT/'scripts/distribution_triptych/native.cjs'),str(out)],cwd=ROOT,check=True)
    if args.out:run(args.out.resolve())
    else:
        with tempfile.TemporaryDirectory(prefix='distribution-triptych-') as tmp:run(Path(tmp))
    return 0
if __name__=='__main__':raise SystemExit(main())
