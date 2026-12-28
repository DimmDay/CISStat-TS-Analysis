"""PA-08 exact navigation delta: existing API/DTO/SQL authority is unchanged."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[2]
BASE="ca0c4c790151f8715ec39af03272108f5d505083"
PAGES={f"page:{shell}:/admin/research" for shell in ("standalone","embedded")}

class AdminResearchRoutes(unittest.TestCase):
    def test_only_two_navigation_pages_are_added(self):
        old=json.loads(subprocess.check_output(["git","show",BASE+":docs/auth00/inventory.json"],cwd=ROOT))
        new=json.loads((ROOT/"docs/auth00/inventory.json").read_text(encoding="utf-8"))
        a={e["id"]:e for e in old["entries"]}
        b={e["id"]:e for e in new["entries"]}
        self.assertEqual(set(b)-set(a),PAGES)
        self.assertFalse(set(a)-set(b))
        for key in a:
            self.assertEqual(a[key],b[key],key)
        for key in PAGES:
            self.assertEqual(b[key]["effects"],["navigation"])
            self.assertEqual(b[key]["policy"],"ui.admin")
        self.assertEqual(new["counts"]["api"],298)

    def test_dto_proxy_registry_and_all_migrations_match_the_base(self):
        paths=["apps/api/access_registry.v1.json","docs/auth01/openapi.json",
            "packages/ui/lib/access-contract.generated.ts","packages/ui/server/proxy-routes.generated.json"]
        paths += [p.relative_to(ROOT).as_posix() for p in (ROOT/"apps/api/migrations").glob("*.sql")]
        for rel in paths:
            with self.subTest(path=rel):
                self.assertEqual((ROOT/rel).read_bytes().replace(b"\r\n",b"\n"),
                    subprocess.check_output(["git","show",BASE+":"+rel],cwd=ROOT).replace(b"\r\n",b"\n"))
