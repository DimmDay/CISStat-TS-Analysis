#!/usr/bin/env bash
# Disposable PostgreSQL via pgserver + CISSTAT_AUTH_TEST_DSN for native suites.
# pgserver must live INSIDE the pytest process: a helper process would stop
# the server at exit (cleanup_mode=stop) and every connection would fail.
# Usage: bash scripts/admin_resources_fix/run_native.sh [pytest args...]
set -euo pipefail
cd /home/z/my-project/CISStat-TS-Analysis
exec python3 - "$@" <<'PY'
import os, sys, tempfile
import pgserver

srv = pgserver.get_server(tempfile.mkdtemp(prefix="authcert-pgserver-"))
os.environ["CISSTAT_AUTH_TEST_DSN"] = srv.get_uri()
print("Disposable PG:", os.environ["CISSTAT_AUTH_TEST_DSN"], flush=True)

import pytest
args = sys.argv[1:] if len(sys.argv) > 1 else ["tests/integration/test_admin_resources.py", "-q"]
raise SystemExit(pytest.main(args))
PY
