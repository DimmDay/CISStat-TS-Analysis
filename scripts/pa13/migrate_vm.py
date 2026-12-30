"""Explicit check/apply of 0042/0043 in a newly built pinned API image; no secret output."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle',required=True,type=Path)
    mode=p.add_mutually_exclusive_group(required=True);mode.add_argument('--check',action='store_true');mode.add_argument('--apply',action='store_true')
    p.add_argument('--quiesced',action='store_true');a=p.parse_args()
    try:
        from scripts.pgv13release.release import bundle_load,load_baseline,compose,command,verify_images
        from scripts.pa12.operation_schema import probe
        b,m=bundle_load(a.bundle);old=load_baseline(b);verify_images(m)
        sc=compose(old['stack_project'],old['stack_files']+[str(b/'stack.json')])
        if a.apply:
            if not a.quiesced:raise ValueError('quiesced required')
            if command(sc+['ps','--status','running','-q','api','web']).strip():raise ValueError('publishers still running')
        result=probe(sc,command,apply=a.apply)
        print(json.dumps(result));return 0 if result['ready'] else 2
    except Exception:
        print(json.dumps({'contract':'admin.operation-removal/1','ready':False,'code':'operator_check_failed','message':'Проверка/миграция не завершена. Сервисы не переключались; проверьте bundle, состояние publishers и причину неготовности схемы.'}));return 2


if __name__=='__main__':raise SystemExit(main())
