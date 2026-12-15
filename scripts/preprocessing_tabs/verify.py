#!/usr/bin/env python3
"""Actual HTTP -> frozen snapshot -> compiled renderer, all catalogued tabs."""
from pathlib import Path
import argparse,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true',required=True);args=parser.parse_args()
    from tests.api.test_preprocessing_tabs import PreprocessingTabTests,CATALOG
    from apps.api.print_render_payload import build_print_render_payload_from_basis
    case=PreprocessingTabTests();case.setUp();inputs=[]
    try:
        sources={s:case.source(s) for s in dict.fromkeys(r['source'] for r in CATALOG['scenes'])}
        for scene in CATALOG['scenes']:
            reply=case.export(scene,sources[scene['source']]);case.assertEqual(reply.status_code,202,reply.text)
            ids=reply.json();snapshot=case.payload(ids['snapshot_artifact_id']);result=case.payload(ids['result_artifact_id'])
            wire=build_print_render_payload_from_basis({'snapshot':snapshot,'visual_result':result},request_id='preprocessing-tab-certification')
            inputs.append({'name':f"{scene['stop']}/{scene['tab']}",'wire':wire})
    finally:
        case.tearDown();case.doCleanups()
    proc=subprocess.run(['node',str(ROOT/'scripts/preprocessing_tabs/verify_ssr.cjs')],input=json.dumps(inputs,ensure_ascii=False),text=True,cwd=ROOT)
    return proc.returncode
if __name__=='__main__':raise SystemExit(main())
