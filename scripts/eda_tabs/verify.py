#!/usr/bin/env python3
"""Actual EDA HTTP responses -> frozen worker payload -> compiled SSR corpus."""
from pathlib import Path
import argparse,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true',required=True);p.parse_args()
 from tests.api.test_eda_tabs import EdaTabTests,CATALOG
 from apps.api.print_render_payload import build_print_render_payload_from_basis
 case=EdaTabTests();case.setUp();inputs=[]
 try:
  sources={s:case.source(s) for s in dict.fromkeys(r['source'] for r in CATALOG['scenes'])}
  for scene in CATALOG['scenes']:
   reply=case.export(scene,sources[scene['source']]);case.assertEqual(reply.status_code,202,reply.text)
   ids=reply.json();snapshot=case.payload(ids['snapshot_artifact_id']);result=case.payload(ids['result_artifact_id'])
   wire=build_print_render_payload_from_basis({'snapshot':snapshot,'visual_result':result},request_id='eda-tab-certification')
   inputs.append({'name':f"{scene['stop']}/{scene['tab']}",'wire':wire})
 finally:case.tearDown();case.doCleanups()
 return subprocess.run(['node',str(ROOT/'scripts/eda_tabs/verify_ssr.cjs')],input=json.dumps(inputs,ensure_ascii=False),text=True,encoding='utf8',cwd=ROOT).returncode
if __name__=='__main__':raise SystemExit(main())
