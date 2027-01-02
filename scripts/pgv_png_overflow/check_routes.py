"""Actual ASGI/source parity; all existing API/page semantics stay intact."""

import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.auth06.check_routes import main as actual

# Each additive route is explicitly reviewed; unrelated future routes still fail.
EXPECTED_ADDITIONS = frozenset(
    {
        "api:POST:/v1/documentation/runs/{run_id}/passport-sources/recover",
        "api:POST:/v1/admin/resources/diagnostics",
        "api:POST:/v1/admin/resources/lifecycle",
        "api:POST:/v1/admin/resources/access-preview",
        "api:POST:/v1/admin/resources/access-context",
        # PA-02 (spec_personal_account.md §12/§14, hotfix 23.12.2026): reviewed
        # additive user service READ routes; existing route semantics unchanged.
        "api:GET:/v1/personal-account/overview",
        "api:GET:/v1/personal-account/runs",
        "api:POST:/v1/progress/runs/{run_id}/workspace",
        "api:POST:/v1/progress/runs/{run_id}/workspace/restore",
        "api:DELETE:/v1/progress/runs/{run_id}",
        # PA-08: reviewed navigation only, no API additions.
        "page:standalone:/admin/research",
        "page:embedded:/admin/research",
    # PA-11: reviewed account-bound administrative computation removal.
    "api:GET:/v1/admin/resources/accounts/{account_id}/operations/{worker_id}",
    "api:DELETE:/v1/admin/resources/accounts/{account_id}/operations/{worker_id}",
    # PA-13: reviewed, explicit administrative hold decision.
    "api:POST:/v1/admin/resources/accounts/{account_id}/operations/{worker_id}/hold-decision",
    # ACCESS-TARIFFS-PAGE (02.01.2027): reviewed standalone public navigation
    # page «Доступ и тарифы» (badge on the landing page). Static page,
    # no API additions; entry policy ui.page, effects [navigation].
    "page:standalone:/pricing",
    }
)
SEMANTIC_FIELDS = (
    "method",
    "path",
    "stage",
    "stage_namespace",
    "policy",
    "effects",
    "canonical_operation",
    "admission",
)


def validate_changes(base, current):
    by = lambda doc: {
        e["id"]: e for e in doc["entries"] if e["kind"] in {"api", "page"}
    }
    a, b = by(base), by(current)
    added = set(b) - set(a)
    assert added == EXPECTED_ADDITIONS, {
        "unexpected_added": sorted(added - EXPECTED_ADDITIONS),
        "missing_added": sorted(EXPECTED_ADDITIONS - added),
    }
    assert not set(a) - set(b), {"removed": sorted(set(a) - set(b))}
    for entry_id in a:
        for field in SEMANTIC_FIELDS:
            assert a[entry_id].get(field) == b[entry_id].get(field), (entry_id, field)
    return sorted(added)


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
    added = validate_changes(base, current)
    print(
        json.dumps(
            {
                "status": "ok",
                "added": added,
                "removed": [],
                "existing_route_semantics_preserved": True,
                "response_change": "optional latest_job metadata per print revision; existing GET",
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
