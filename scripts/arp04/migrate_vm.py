"""Explicit additive0040 using the candidate API image after publishers stop.

Uses captured ordered Compose inputs and the new image overlay. No env/config
output, ports, dependencies, activation, credit or historical data rewrite.
"""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.arp04.runtime_compat import image_supported
from scripts.pgv13release.release import (
    bundle_load,
    load_baseline,
    compose,
    command,
    require,
)


def migrate(bundle, publishers_stopped):
    require(publishers_stopped, "Explicit stopped-publishers assertion required")
    b, m = bundle_load(bundle)
    old = load_baseline(b)
    require(
        command(["git", "rev-parse", "HEAD"]) == m["revision"],
        "Exact release source required",
    )
    require(
        not command(["git", "status", "--porcelain", "--untracked-files=normal"]),
        "Clean committed release source required",
    )
    require(
        image_supported(m["images"]["api"]), "Contract-aware candidate API required"
    )
    for service in ("api", "web"):
        live = command(
            [
                "docker",
                "ps",
                "-q",
                "--filter",
                "label=com.docker.compose.project=" + old["stack_project"],
                "--filter",
                "label=com.docker.compose.service=" + service,
            ]
        )
        require(not live, "Publishers are still running")
    sc = compose(old["stack_project"], old["stack_files"] + [str(b / "stack.json")])
    raw = command(
        sc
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
            "-m",
            "apps.api.accounts.personal_access_migrations",
            "--apply",
        ]
    )
    result = json.loads(raw)
    require(
        result.get("schema") == "0040_admin_personal_access"
        and result.get("ready") is True,
        "Explicit migration not ready",
    )
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bundle", required=True)
    p.add_argument("--publishers-stopped", action="store_true")
    a = p.parse_args()
    try:
        print(json.dumps(migrate(a.bundle, a.publishers_stopped)))
        return 0
    except Exception as e:
        print(json.dumps(dict(ready=False, reason_type=type(e).__name__)))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
