"""Exact ARP-04 delta from 241087c, including reviewed lifecycle semantics."""

import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.auth06.check_routes import main as actual

BASE = "241087c2111663d05cbcb093437afc2d45ab9262"
ADDED = "api:POST:/v1/admin/resources/access-preview"
CHANGED = "api:POST:/v1/admin/resources/lifecycle"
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
    assert set(b) - set(a) == {ADDED, "api:POST:/v1/admin/resources/access-context"}
    assert not set(a) - set(b)
    delta = {(k, f) for k in a for f in FIELDS if a[k].get(f) != b[k].get(f)}
    assert delta == {(CHANGED, "resource"), (CHANGED, "admission")}, sorted(delta)
    assert b[ADDED]["effects"] == ["read"]
    assert b[ADDED]["policy"] == "admin.account.lifecycle"
    return dict(added=sorted([ADDED, "api:POST:/v1/admin/resources/access-context"]), removed=[], reviewed_semantic_changes=sorted(delta))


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
    current = json.loads(
        (ROOT / "docs/auth00/inventory.json").read_text(encoding="utf-8")
    )
    print(json.dumps(validate(base, current)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
