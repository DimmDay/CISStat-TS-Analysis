"""Optional disposable loopback PG runner; CI uses its PostgreSQL16/18 service.

Requires the development-only pgserver package. Always creates a fresh cluster;
never accepts/reads a production DSN. No credentials or application env dumps.
"""

import argparse
import os
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def negative_control():
    """The same acceptance test must fail when new access is not activated."""
    from tests.integration.test_arp07_regressions import PersonalAccessRegressionTests

    original = PersonalAccessRegressionTests.initialize

    def unactivated(case):
        return original(case, runtime_enabled=False)

    name = "test_expired_trial_red_then_funded_access_research_png_and_reread"
    with patch.object(PersonalAccessRegressionTests, "initialize", unactivated):
        result = unittest.TextTestRunner(verbosity=2).run(
            unittest.TestSuite([PersonalAccessRegressionTests(name)])
        )
    expected = (
        result.testsRun == 1
        and len(result.failures) == 1
        and not result.errors
        and not result.skipped
        and "access_resources_not_ready" in result.failures[0][1]
    )
    print(
        "Missing-access negative control: "
        + ("EXPECTED RED" if expected else "INVALID EVIDENCE")
    )
    return 0 if expected else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--gate", choices=("admin", "auth19", "negative-control"), default="admin"
    )
    args = parser.parse_args()
    # Optional import: neither default local_gates nor CI require pgserver.
    from pgserver._commands import initdb, pg_ctl

    with tempfile.TemporaryDirectory(prefix="arp07-pg-", dir=ROOT.parent) as data:
        data = Path(data)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        initdb(["--auth=trust", "--encoding=utf8", "-U", "postgres"], pgdata=data)
        pg_ctl(
            [
                "-w",
                "-o",
                f"-h 127.0.0.1 -p {port} -k ''",
                "-l",
                str(data / "server.log"),
                "start",
            ],
            pgdata=data,
        )
        try:
            with patch.dict(
                os.environ,
                {
                    "CISSTAT_AUTH_TEST_DSN": f"postgresql://postgres@127.0.0.1:{port}/postgres"
                },
            ):
                print(
                    "Fresh disposable PostgreSQL; TCP loopback; no production DB.",
                    flush=True,
                )
                if args.gate == "negative-control":
                    return negative_control()
                if args.gate == "admin":
                    from scripts.admin_resources.verify_postgres import main as verify
                else:
                    from scripts.auth19.verify_postgres import main as verify
                return verify()
        finally:
            pg_ctl(["-w", "-m", "fast", "stop"], pgdata=data)


if __name__ == "__main__":
    raise SystemExit(main())
