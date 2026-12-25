"""Fresh loopback clusters per official authority suite. No supplied production DSN."""
import argparse,json,os,socket,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
SUITES=('auth19','auth12','auth21','auth24','auth16')
def main():
 p=argparse.ArgumentParser();p.add_argument('--only',choices=SUITES);a=p.parse_args()
 from pgserver._commands import initdb,pg_ctl
 out=ROOT/'scripts/pa06/protocols';out.mkdir(exist_ok=True,parents=True);reports=[]
 for name in ((a.only,) if a.only else SUITES):
  with tempfile.TemporaryDirectory(prefix='pa06-'+name+'-',dir=ROOT.parent) as tmp:
   data=Path(tmp)
   with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
   initdb(['--auth=trust','--encoding=utf8','-U','postgres'],pgdata=data)
   pg_ctl(['-w','-o',f"-h 127.0.0.1 -p {port} -k ''",'-l',str(data/'server.log'),'start'],pgdata=data)
   try:
    env={**os.environ,'CISSTAT_AUTH_TEST_DSN':f'postgresql://postgres@127.0.0.1:{port}/postgres','PYTHONUTF8':'1'}
    with (out/('native-'+name+'.txt')).open('w',encoding='utf8') as log:
     result=subprocess.run([sys.executable,f'scripts/{name}/verify_postgres.py'],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
    reports.append({'suite':name,'exit_code':result.returncode,'evidence':f'scripts/pa06/protocols/native-{name}.txt'})
    (out/'native.json').write_text(json.dumps({'schema_version':'pa06.native/1','passed':all(r['exit_code']==0 for r in reports),'complete':not a.only and len(reports)==len(SUITES),'suites':reports},indent=2)+'\n',encoding='utf-8')
    if result.returncode:return result.returncode
   finally:pg_ctl(['-w','-m','fast','stop'],pgdata=data)
 return 0
if __name__=='__main__':raise SystemExit(main())
