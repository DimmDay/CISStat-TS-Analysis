"""Actual OpenAPI/proxy/registry parity plus exact additive route/page delta."""

import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.auth06.check_routes import main as actual_parity


def main():
    actual_parity()
    base = json.loads(
        subprocess.check_output(
            [
                "git",
                "show",
                "af3c3d9371cf8dfed533d7d1cabd73c3abefa6c4:docs/auth00/inventory.json",
            ],
            cwd=ROOT,
            text=True,
        )
    )
    current = json.loads(
        (ROOT / "docs/auth00/inventory.json").read_text(encoding="utf-8")
    )
    by = lambda doc: {
        e["id"]: e for e in doc["entries"] if e["kind"] in ("api", "page")
    }
    old, new = by(base), by(current)
    expected = {
        "api:POST:/v1/admin/resources/lookup",
        "api:POST:/v1/admin/resources/diagnostics",
        "api:POST:/v1/admin/resources/lifecycle",
        "api:POST:/v1/admin/resources/access-preview",
        "api:POST:/v1/admin/resources/access-context",
        "api:GET:/v1/admin/resources/accounts/{account_id}",
        "api:POST:/v1/admin/resources/accounts/{account_id}/allocations",
        "page:standalone:/admin/resources",
        "page:embedded:/admin/resources",
        # PGV-SVIS passport source recovery: reviewed additive route, no old semantics changed.
        "api:POST:/v1/documentation/runs/{run_id}/passport-sources/recover",
        "api:POST:/v1/admin/resources/accounts/{account_id}/operations/{worker_id}/hold-decision",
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
    # ACCESS-TARIFFS-PAGE (02.01.2027): reviewed standalone public navigation
    # page «Доступ и тарифы» (badge on the landing page). Static page,
    # no API additions; entry policy ui.page, effects [navigation].
    "page:standalone:/pricing",
    }
    assert set(new) - set(old) == expected
    assert not set(old) - set(new)
    semantic = (
        "policy",
        "stage",
        "stage_namespace",
        "resource",
        "effects",
        "canonical_operation",
        "admission",
        "method",
        "path",
    )
    assert all(all(old[k].get(f) == new[k].get(f) for f in semantic) for k in old)
    print(
        json.dumps(
            dict(
                status="ok",
                added=sorted(expected),
                existing_route_semantics_preserved=True,
            )
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
