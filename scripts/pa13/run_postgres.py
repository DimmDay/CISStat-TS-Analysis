"""Create a fresh loopback-only PostgreSQL cluster; never accepts a supplied DSN."""
from pathlib import Path
import os
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))


def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full",action="store_true",help="Run every mandatory administrator native suite")
    parser.add_argument("--suite",choices=("operations","holds","schema"),default="holds")
    parser.add_argument('--case',help='Explicit one-case rerun; not a full native acceptance')
    args=parser.parse_args()
    if args.full and args.case:parser.error('--full and --case are mutually exclusive')
    from pgserver._commands import initdb, pg_ctl
    with tempfile.TemporaryDirectory(prefix='pa13-pg-', dir=ROOT.parent) as tmp:
        data = Path(tmp)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0)); port = sock.getsockname()[1]
        initdb(['--auth=trust','--encoding=utf8','-U','postgres'],pgdata=data)
        pg_ctl(['-w','-o',f"-h 127.0.0.1 -p {port} -k ''",'-l',str(data/'server.log'),'start'],pgdata=data)
        try:
            with patch.dict(os.environ, {'CISSTAT_AUTH_TEST_DSN': f'postgresql://postgres@127.0.0.1:{port}/postgres'}):
                if args.full:
                    from scripts.admin_resources.verify_postgres import main as verify
                    return verify()
                module={'operations':'tests.integration.test_admin_operations','holds':'tests.integration.test_admin_hold_decisions','schema':'tests.integration.test_arp01_schema_constraints'}[args.suite]
                minimum=8 if args.suite=='holds' else 7 if args.suite=='operations' else 2
                if args.case:
                    case_class={'holds':'AdminHoldTests','operations':'AdminOperationTests','schema':'LegacySchemaDecisionTests'}[args.suite]
                    module+='.'+case_class+'.'+args.case
                    minimum=1
                suite = unittest.defaultTestLoader.loadTestsFromName(module)
                result = unittest.TextTestRunner(verbosity=2).run(suite)
                return 0 if result.wasSuccessful() and result.testsRun >= minimum and not result.skipped else 1
        finally:
            pg_ctl(['-w','-m','fast','stop'],pgdata=data)

if __name__ == '__main__': raise SystemExit(main())
