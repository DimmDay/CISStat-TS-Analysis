"""Real HTTP frozen report corpus -> compiled SSR, optionally strict native Chromium."""
import argparse, os, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
    p=argparse.ArgumentParser();mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check',action='store_true');mode.add_argument('--native',action='store_true');args=p.parse_args()
    if args.native and not os.environ.get('CISSTAT_TEST_CHROMIUM_PATH'):p.error('Real approved Chromium required')
    with tempfile.TemporaryDirectory(prefix='modeling-reports-') as tmp:
        env={**os.environ,'MODELING_REPORT_WIRE_DIR':tmp}
        r=subprocess.run([sys.executable,'-m','unittest','tests.api.test_modeling_reports','-v'],cwd=ROOT,env=env)
        if r.returncode:return r.returncode
        rendered=subprocess.run(['node',str(ROOT/'scripts/modeling_reports/verify.cjs'),tmp,*(['--native'] if args.native else [])],cwd=ROOT,env=env).returncode
        if rendered:return rendered
        if args.native:return subprocess.run([sys.executable,str(ROOT/'scripts/modeling_render/validate_archives.py'),tmp],cwd=ROOT).returncode
        return 0
if __name__=='__main__':raise SystemExit(main())
