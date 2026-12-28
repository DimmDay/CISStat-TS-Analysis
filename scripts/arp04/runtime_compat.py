"""Host-only, secret-free image compatibility and read-only DB head probe.

Compose consumes its existing private env without exposing it. One-shot API
runs no server, migrations or ports and works after publishers were stopped.
"""

import json
import re
from pathlib import Path
import subprocess

CONTRACT = "arp.personal_access/1"
MARKER = "/usr/local/share/cisstat/access-contracts.json"


def image_supported(image, contract=CONTRACT):
    if not isinstance(image, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
        return False
    p = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--pull=never",
            "--network=none",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges:true",
            "--entrypoint",
            "cat",
            image,
            MARKER,
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if p.returncode:
        return False
    try:
        data = json.loads(p.stdout)
        return (
            isinstance(data, dict)
            and isinstance(data.get("contracts"), list)
            and contract in data["contracts"]
        )
    except (ValueError, TypeError, KeyError):
        return False


def require_compatible(count, supported):
    if type(count) is not int or count < 0:
        raise ValueError("Invalid period head count")
    if count and not supported:
        raise ValueError("Active personal periods forbid contract-unaware API images")


PROBE = """import json
from apps.api.authentication.storage import PostgresAccessStore
with PostgresAccessStore.from_env().transaction(readonly=True) as tx:
 c=tx.connection
 present=c.execute("SELECT to_regclass('auth_account_access_heads') AS present").fetchone()['present']
 version=c.execute("SELECT 1 FROM auth_schema_versions WHERE version='0040_admin_personal_access'").fetchone()
 other=c.execute("SELECT COALESCE(to_regclass('auth_account_access_periods'),to_regclass('auth_personal_profile_revisions')) AS present").fetchone()['present']
 if bool(present)!=bool(version) or bool(other)!=bool(version):raise RuntimeError('partial personal access schema')
 n=c.execute('SELECT count(*) AS n FROM auth_account_access_heads').fetchone()['n'] if present else 0
 print(json.dumps({'period_heads':n}))
"""


def head_count(compose, command):
    raw = command(
        compose
        + [
            "run",
            "--rm",
            "--no-deps",
            "--pull",
            "never",
            "-T",
            "--entrypoint",
            "python",
            "api",
            "-c",
            PROBE,
        ]
    )
    try:
        n = json.loads(raw)["period_heads"]
    except (ValueError, TypeError, KeyError):
        raise ValueError("Personal period compatibility probe failed") from None
    if type(n) is not int or n < 0:
        raise ValueError("Invalid period compatibility probe")
    return n


WORKSPACE_PROBE = """import json
from apps.api.authentication.storage import PostgresAccessStore
with PostgresAccessStore.from_env().transaction(readonly=True) as tx:
 c=tx.connection
 present=c.execute("SELECT to_regclass('research_run_workspaces') AS present").fetchone()['present']
 n=c.execute('SELECT count(*) AS n FROM research_run_workspaces').fetchone()['n'] if present else 0
 print(json.dumps({'research_workspaces':n}))
"""


def require_workspace_compatible(compose, image, command):
    raw = command(compose + ['run','--rm','--no-deps','--pull','never','-T','--entrypoint','python','api','-c',WORKSPACE_PROBE])
    try:
        count = json.loads(raw)['research_workspaces']
    except (ValueError,TypeError,KeyError):
        raise ValueError('Research workspace compatibility probe failed') from None
    if type(count) is not int or count < 0:
        raise ValueError('Invalid research workspace compatibility probe')
    if count and not image_supported(image, contract='research.workspace/1'):
        raise ValueError('Saved/deleted research forbids workspace-unaware API images')
