"""Local disposable TCP-only PostgreSQL proof; no VM DB or printed DSN.

Requires the optional local pgserver package; CI uses its explicit service DSN.
Unix sockets are disabled only for this throwaway local test server.
"""

import os
from pathlib import Path
import socket
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from pgserver._commands import initdb, pg_ctl
import pytest

with tempfile.TemporaryDirectory(prefix="arp03-pg-", dir=ROOT.parent) as temp:
    data = Path(temp)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    initdb(["--auth=trust", "--encoding=utf8", "-U", "postgres"], pgdata=data)
    pg_ctl(
        [
            "-w",
            "-o",
            f"-h 127.0.0.1 -p {port} -c unix_socket_directories=''",
            "-l",
            str(data / "server.log"),
            "start",
        ],
        pgdata=data,
    )
    try:
        os.environ["CISSTAT_AUTH_TEST_DSN"] = (
            f"postgresql://postgres@127.0.0.1:{port}/postgres"
        )
        code = pytest.main(
            sys.argv[1:] or ["tests/integration/test_arp03_lifecycle.py", "-q"]
        )
    finally:
        pg_ctl(["-w", "-m", "fast", "stop"], pgdata=data)
    raise SystemExit(code)
