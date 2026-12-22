"""Optional fresh loopback PostgreSQL for PA-00; never accepts a supplied DSN."""
import argparse
import os
from pathlib import Path
import socket
import sys
import tempfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--suite',choices=('pa00','auth19'),default='pa00')
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    if args.suite!='pa00' and args.out:
        p.error('--out applies only to the PA00 evidence runner')
    from pgserver._commands import initdb,pg_ctl
    with tempfile.TemporaryDirectory(prefix='pa00-pg-',dir=ROOT.parent) as tmp:
        data=Path(tmp)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        initdb(['--auth=trust','--encoding=utf8','-U','postgres'],pgdata=data)
        pg_ctl(['-w','-o',f"-h 127.0.0.1 -p {port} -k ''",'-l',str(data/'server.log'),'start'],pgdata=data)
        try:
            with patch.dict(os.environ,{'CISSTAT_AUTH_TEST_DSN':f'postgresql://postgres@127.0.0.1:{port}/postgres'}):
                print('Fresh disposable PostgreSQL; TCP loopback; no production DB.',flush=True)
                if args.suite=='auth19':
                    from scripts.auth19.verify_postgres import main as verify
                    return verify()
                from scripts.pa00.verify_postgres import main as verify
                return verify(['--out',str(args.out)] if args.out else [])
        finally:
            pg_ctl(['-w','-m','fast','stop'],pgdata=data)


if __name__=='__main__':
    raise SystemExit(main())
