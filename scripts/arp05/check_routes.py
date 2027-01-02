"""ARP-05 exact additive HTTP delta; no old route semantics may drift."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.auth06.check_routes import main as actual

BASE = "62f0569b909ec93c79733cd9f0c273aca1b74b14"
ADDED = "api:POST:/v1/admin/resources/access-context"
# PA-02 hotfix (route review 23.12.2026): reviewed additive user service READ
# routes share the global route inventory; ARP-05 profile semantics unchanged.
PA02_READ = (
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
    # page «Доступ и тарифы»; static page, no API additions, ARP-05 profile
    # semantics unchanged.
    "page:standalone:/pricing",
)
FIELDS = (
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


def validate(base, current):
    by = lambda d: {e["id"]: e for e in d["entries"] if e["kind"] in ("api", "page")}
    a, b = by(base), by(current)
    reviewed_added = {ADDED, *PA02_READ}
    assert set(b) - set(a) == reviewed_added
    assert not set(a) - set(b)
    assert all(a[k].get(f) == b[k].get(f) for k in a for f in FIELDS)
    assert b[ADDED]["effects"] == ["read"]
    assert b[ADDED]["policy"] == "admin.resources.diagnostics"
    return dict(added=sorted(reviewed_added), removed=[], existing_route_semantics_preserved=True)


def main():
    actual()
    base = json.loads(
        subprocess.check_output(
            ["git", "show", BASE + ":docs/auth00/inventory.json"],
            cwd=ROOT,
            text=True,
            encoding="utf8",
        )
    )
    print(
        json.dumps(
            validate(
                base,
                json.loads(
                    (ROOT / "docs/auth00/inventory.json").read_text(encoding="utf8")
                ),
            )
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
