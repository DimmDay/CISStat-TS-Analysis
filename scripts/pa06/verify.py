"""PA06 evidence verifier: missing/partial acceptance proof is a failure."""
import argparse,ast,hashlib,json,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def require_final(report):
 if report.get('passed') is not True or report.get('complete') is not True:raise ValueError('Incomplete acceptance evidence')
def validate_matrix(matrix,root):
 rows=matrix.get('cases',[])
 if matrix.get('schema_version')!='pa06.acceptance/1' or [r.get('id') for r in rows]!=[f'AC-{i:02}' for i in range(1,34)]:raise ValueError('All 33 acceptance cases required')
 known=set()
 for p in (root/'tests/integration').glob('test_*.py'):
  known.update(n.name for n in ast.walk(ast.parse(p.read_text(encoding='utf-8-sig'))) if isinstance(n,ast.FunctionDef))
 for row in rows:
  if not (row.get('jest_files') or row.get('native') or row.get('browser_suites') or row.get('extra')):raise ValueError('Unproven case')
  for name in row.get('jest_files',[]):
   path=Path(name)
   if path.is_absolute() or '..' in path.parts or not (root/path).is_file() or '.test.' not in name:raise ValueError('Unsafe or missing Jest source')
  for proof in row.get('native',[]):
   if proof['suite'] not in {'auth19','auth12','auth21','auth24','auth16'} or proof['method'] not in known:raise ValueError('Unknown native proof')
 return rows

def main():
 p=argparse.ArgumentParser();p.add_argument('--source-only',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args()
 rows=validate_matrix(json.loads((ROOT/'scripts/pa06/acceptance.json').read_text(encoding="utf-8")),ROOT)
 if a.source_only:print(json.dumps({'acceptance_cases':len(rows),'source_bindings':'PASS'}));return 0
 if not a.check:p.error('Choose --source-only or --check')
 out=ROOT/'scripts/pa06/protocols';browser=json.loads((out/'browser.json').read_text(encoding="utf-8"));native=json.loads((out/'native.json').read_text(encoding="utf-8"));require_final(native)
 if browser.get('passed') is not True or browser.get('whole_document_layout') is not True or browser.get('cases')!=138:raise ValueError('Browser acceptance incomplete')
 gates=(out/'local-gates.txt').read_text(encoding='utf-8');matched=re.findall(r'^--- ([^:]+): (PASS|FAIL)',gates,re.M)
 if not matched or any(status!='PASS' for _,status in matched) or 'ИТОГ: выбранные гейты зелёные' not in gates:raise ValueError('Full local gates not green')
 jest=json.loads((ROOT/'jest-results.json').read_text(encoding="utf-8"))
 if not jest.get('success') or jest.get('numFailedTests') or jest.get('numFailedTestSuites'):raise ValueError('Jest failed')
 results={str(r['name']).replace('\\','/'):r for r in jest['testResults']}
 for row in rows:
  for name in row['jest_files']:
   proof=next((v for k,v in results.items() if k.endswith('/'+name)),None)
   if proof is None or proof['status']!='passed' or not proof['assertionResults']:raise ValueError('Unexecuted Jest proof '+name)
  for proof in row['native']:
   text=(out/('native-'+proof['suite']+'.txt')).read_text(encoding='utf-8')
   if not re.search(r'^'+re.escape(proof['method'])+r' \(',text,re.M):raise ValueError('Unexecuted native proof '+proof['method'])
 text=(out/'native-internal.txt').read_text(encoding="utf-8")
 if not re.search(r'Ran 1 test',text) or '\nOK\n' not in text:raise ValueError('Internal MONO evidence missing')
 builds=next((json.loads(line)['local_evidence'] for line in gates.splitlines() if line.startswith('{') and '"local_evidence"' in line),None)
 if builds is None:raise ValueError('Full PGV1314 build evidence missing')
 build=json.loads((Path(builds)/'summary.json').read_text(encoding="utf-8"))
 if build.get('passed') is not True or any(build['checks'].get(k,{}).get('exit')!=0 for k in ('web_builds','renderer_build','typecheck')):raise ValueError('Builds failed')
 counts={r['suite']:sum(int(n) for n in re.findall(r'^Ran (\d+) tests? in', (ROOT/r['evidence']).read_text(encoding="utf-8"),re.M)) for r in native['suites']}
 inv=json.loads((ROOT/'docs/auth00/inventory.json').read_text(encoding="utf-8"));old=json.loads(subprocess.check_output(['git','show','HEAD:docs/auth00/inventory.json'],cwd=ROOT))
 if inv['entries']!=old['entries']:raise ValueError('Unexpected route entries delta')
 report={'schema_version':'pa06.acceptance-result/1','base':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'passed':True,'complete':True,'acceptance_cases':len(rows),'jest_passed':jest['numPassedTests'],'jest_skipped':jest['numPendingTests'],'browser_cases':138,'native_counts':counts,'native_internal':1,'gates_passed':[name for name,_ in matched],'build_evidence':builds,'route_entries':len(inv['entries']),'route_delta':[],'scope':'Local controlled evidence; browser first-party responses synthetic; no production/VM/IdP certification.'}
 (ROOT/'scripts/pa06/verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,ensure_ascii=False));return 0
if __name__=='__main__':raise SystemExit(main())
