"""SVIS-10 local native gate. Missing browser/build/input is failure, never skip."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path)
    args = p.parse_args()
    if not os.environ.get('CISSTAT_TEST_CHROMIUM_PATH'):
        p.error('CISSTAT_TEST_CHROMIUM_PATH is required (real Chromium)')
    def run(out):
        out.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable,str(ROOT/'scripts/svis10/fixtures.py'),str(out/'fixtures')],cwd=ROOT,check=True)
        subprocess.run(['node',str(ROOT/'scripts/svis10/chromium.cjs'),str(out/'fixtures')],cwd=ROOT,check=True)
    if args.out: run(args.out.resolve())
    else:
        with tempfile.TemporaryDirectory(prefix='svis10-') as tmp: run(Path(tmp))
    return 0

if __name__ == '__main__': raise SystemExit(main())
