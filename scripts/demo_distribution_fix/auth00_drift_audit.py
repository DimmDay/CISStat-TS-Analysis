#!/usr/bin/env python3
"""AUTH-00 drift audit: verify the drift is ONLY source_fingerprints of the
changed reviewed sources -- counts/entries/baseline/policies (routes) SAME."""
import json
import subprocess
import sys
from pathlib import Path

REPO = Path("/home/z/my-project/CISStat-TS-Analysis")
sys.path.insert(0, str(REPO))

from scripts.auth00.inventory import build, json_text, ROOT  # noqa: E402

actual = build(ROOT)
committed = json.loads((REPO / "docs/auth00/inventory.json").read_text(encoding="utf-8"))

print("counts  same:", actual["counts"] == committed["counts"])
print("entries same:", actual["entries"] == committed["entries"])
print("baseline same:", actual["baseline"] == committed["baseline"])
print("policies same:", actual["policies"] == committed["policies"])

fa, fc = actual["source_fingerprints"], committed["source_fingerprints"]
added = sorted(set(fa) - set(fc))
missing = sorted(set(fc) - set(fa))
changed = sorted(k for k in set(fa) & set(fc) if fa[k] != fc[k])
print("fingerprints added:", added)
print("fingerprints missing:", missing)
print("fingerprints changed:")
for k in changed:
    print("  -", k)

# The route-level verdict: identical entries == routes untouched.
routes_untouched = (
    actual["entries"] == committed["entries"]
    and actual["counts"] == committed["counts"]
    and not added and not missing
)
print("\nROUTES UNTOUCHED:", routes_untouched)
sys.exit(0 if routes_untouched else 1)
