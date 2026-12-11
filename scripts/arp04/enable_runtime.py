"""Explicit host activation from verified current + rollback image evidence.

Run only after coherent contract-aware rollout and explicit 0040 migration.
Does not print config/env, DSN, credentials, science payload or factor secrets.
"""

import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.arp04.runtime_compat import CONTRACT, image_supported
from scripts.pgv13release.release import bundle_load, load_baseline, command


def enable(bundle, reason):
    if not reason.strip() or len(reason) > 256:
        raise ValueError("Bounded reason required")
    path, manifest = bundle_load(bundle)
    baseline = load_baseline(path)
    old = baseline["images"]["api"]
    if not image_supported(old):
        raise ValueError(
            "Prepare a captured contract-aware rollback API before enabling periods"
        )
    ids = command(
        [
            "docker",
            "ps",
            "-q",
            "--filter",
            "label=com.docker.compose.project=" + baseline["stack_project"],
            "--filter",
            "label=com.docker.compose.service=api",
        ]
    ).split()
    if len(ids) != 1:
        raise ValueError("Exactly one running production API required")
    current = command(["docker", "inspect", "--format", "{{.Image}}", ids[0]])
    if not image_supported(current):
        raise ValueError("Running API is not contract-aware")
    # No caller-supplied approved_for_admin flag or browser proof. Only this
    # trusted host tool passes verified immutable image IDs into the UoW.
    script = """import json,sys
from apps.api.accounts.personal_access_ops import enable_runtime
result=enable_runtime(json.loads(sys.argv[1]),reason=sys.argv[2])
print(json.dumps(result))
"""
    result = command(
        [
            "docker",
            "exec",
            ids[0],
            "python",
            "-c",
            script,
            json.dumps(sorted({old, current})),
            reason,
        ]
    )
    proof = json.loads(result)
    if proof.get("contract") != CONTRACT or not proof.get("enabled"):
        raise ValueError("Activation not confirmed")
    return proof


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bundle", required=True)
    p.add_argument("--reason", required=True)
    a = p.parse_args()
    try:
        print(json.dumps(enable(a.bundle, a.reason)))
        return 0
    except Exception as e:
        print(json.dumps({"enabled": False, "reason_type": type(e).__name__}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
