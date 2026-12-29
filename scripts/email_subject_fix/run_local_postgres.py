"""Email subject fix: local loopback PostgreSQL runner (PA-01/02 pattern).

Creates a fresh disposable cluster, runs the affected native AUTH-19
email/OIDC module (or the full auth19 native gate), always stops the
cluster. Never accepts a supplied DSN; no production data involved.
"""
import argparse
import os
from pathlib import Path
import socket
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=('subject', 'auth19'), default='subject')
    args = parser.parse_args()
    from pgserver._commands import initdb, pg_ctl
    with tempfile.TemporaryDirectory(prefix='emailsubject-pg-', dir=ROOT.parent) as tmp:
        data = Path(tmp)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        initdb(['--auth=trust', '--encoding=utf8', '-U', 'postgres'], pgdata=data)
        pg_ctl(
            ['-w', '-o', f"-h 127.0.0.1 -p {port} -k ''", '-l', str(data / 'server.log'), 'start'],
            pgdata=data,
        )
        try:
            with patch.dict(
                os.environ,
                {'CISSTAT_AUTH_TEST_DSN': f'postgresql://postgres@127.0.0.1:{port}/postgres'},
            ):
                print('Fresh disposable PostgreSQL; TCP loopback; no production DB.', flush=True)
                if args.suite == 'auth19':
                    from scripts.auth19.verify_postgres import main as verify
                    return verify()
                import unittest

                suite = unittest.defaultTestLoader.loadTestsFromName(
                    'tests.integration.test_auth19_email_oidc'
                )
                if suite.countTestCases() == 0:
                    print('Required native entry suite is empty; no PASS evidence.',
                          file=sys.stderr)
                    return 1
                result = unittest.TextTestRunner(verbosity=2).run(suite)
                return 0 if result.wasSuccessful() and not result.skipped else 1
        finally:
            pg_ctl(['-w', '-m', 'fast', 'stop'], pgdata=data)


if __name__ == '__main__':
    raise SystemExit(main())
