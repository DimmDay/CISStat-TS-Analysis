"""Actual ASGI/source parity; all existing API/page semantics stay intact."""

import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.auth06.check_routes import main as actual


def main():
    actual()
    base = json.loads(
        subprocess.check_output(
            [
                "git",
                "show",
                "98e80182159a6816b79ae1f09248089ddc8e92ef:docs/auth00/inventory.json",
            ],
            cwd=ROOT,
            text=True,
            encoding="utf8",
        )
    )
    current = json.loads(
        (ROOT / "docs/auth00/inventory.json").read_text(encoding="utf8")
    )
    by = lambda doc: {
        e["id"]: e for e in doc["entries"] if e["kind"] in {"api", "page"}
    }
    a, b = by(base), by(current)
    added = {"api:POST:/v1/documentation/runs/{run_id}/passport-sources/recover"}
    assert set(b) - set(a) == added
    assert not set(a) - set(b)
    for id in a:
        for field in (
            "method",
            "path",
            "stage",
            "stage_namespace",
            "policy",
            "effects",
            "canonical_operation",
            "admission",
        ):
            assert a[id].get(field) == b[id].get(field), (id, field)
    print(
        json.dumps(
            {
                "status": "ok",
                "added": sorted(added),
                "removed": [],
                "existing_route_semantics_preserved": True,
                "response_change": "optional latest_job metadata per print revision; existing GET",
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
