"""Incident-scoped operator wrapper for the original 98e8018 renderer refusal.

check is read-only. repair atomically settles one verified stopped attempt and
projects failed/413. No environment, proof/signature, payload or raw log output.
Run BEFORE replacing the original 98e8018 API/renderer containers.
"""

import argparse, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.pgv_png_overflow.recovery import (
    API_IMAGE,
    RENDERER_IMAGE,
    RecoveryError,
    require,
    terminal_evidence,
)


def docker(args, data=None):
    r = subprocess.run(
        ["docker", *args],
        input=data,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=30,
    )
    require(r.returncode == 0, "docker_operation_failed")
    require(len(r.stdout) < 8 * 1024 * 1024, "diagnostic_output_limit")
    return r.stdout


def inspect(name, expected):
    # Only identity/lifetime metadata: never Config.Env, command or full inspect.
    fmt = '{"id":{{json .Id}},"image":{{json .Image}},"created":{{json .Created}},"running":{{json .State.Running}}}'
    value = json.loads(docker(["inspect", "--format", fmt, name]))
    require(
        value["image"] == expected and value["running"] is True,
        "active_image_or_state_mismatch",
    )
    return value


def invoke(api, job, evidence=None, repair=False):
    source = (ROOT / "scripts/pgv_png_overflow/recovery.py").read_text(encoding="utf8")
    call = (
        "\ntry:\n print(json.dumps(recover("
        + repr(job)
        + ", evidence="
        + repr(evidence)
        + ", repair="
        + repr(repair)
        + ')))\nexcept RecoveryError as error:\n print(json.dumps({"ready":False,"reason":str(error)}))\nexcept Exception as error:\n print(json.dumps({"ready":False,"reason":"recovery_unavailable","error_type":type(error).__name__}))\n'
    )
    return json.loads(docker(["exec", "-i", api, "python", "-"], source + call))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["check", "repair"])
    p.add_argument("--job", required=True)
    p.add_argument("--api", default="cisstat-stack-api-1")
    p.add_argument("--renderer", default="deployment-print-renderer-1")
    args = p.parse_args()
    try:
        api = inspect(args.api, API_IMAGE)
        renderer = inspect(args.renderer, RENDERER_IMAGE)
        from scripts.pgv13uds.verify_vm import META, validate_renderer_meta

        renderer_meta = json.loads(
            docker(["inspect", "--format", META, renderer["id"]])
        )
        volume = validate_renderer_meta(renderer_meta)
        api_meta = json.loads(docker(["inspect", "--format", META, api["id"]]))
        mounts = [
            m
            for m in api_meta["Mounts"]
            if m.get("Destination") == "/run/cisstat-renderer"
        ]
        require(
            len(mounts) == 1
            and mounts[0].get("Name") == volume
            and mounts[0].get("RW") is False,
            "api_renderer_ipc_mismatch",
        )
        first = invoke(args.api, args.job)
        if first.get("already_terminal"):
            print(json.dumps(first))
            return 0
        require(
            first.get("local_proof_verified") is True,
            first.get("reason", "local_proof_unavailable"),
        )
        from datetime import datetime

        require(
            datetime.fromisoformat(renderer["created"].replace("Z", "+00:00"))
            <= datetime.fromisoformat(first["created_at"]),
            "renderer_created_after_job",
        )
        logs = docker(
            ["logs", "--timestamps", "--since", first["created_at"], renderer["id"]]
        )
        evidence = terminal_evidence(
            logs, "pgv:" + args.job, renderer["id"], renderer["image"]
        )
        require(
            inspect(args.api, API_IMAGE) == api
            and inspect(args.renderer, RENDERER_IMAGE) == renderer,
            "container_changed",
        )
        result = invoke(args.api, args.job, evidence, repair=args.action == "repair")
        print(json.dumps(result))
        return 0 if result.get("ready") else 2
    except RecoveryError as error:
        print(json.dumps(dict(ready=False, reason=str(error))))
        return 2
    except Exception as error:
        print(
            json.dumps(
                dict(
                    ready=False,
                    reason="diagnostic_unavailable",
                    error_type=type(error).__name__,
                )
            )
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
