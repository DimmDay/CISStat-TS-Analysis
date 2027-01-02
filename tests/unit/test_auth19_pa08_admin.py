"""PA-08 exact navigation/contract pins, usable without Git or repository history."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
BASE = "ca0c4c790151f8715ec39af03272108f5d505083"
BASELINE = "docs/pa08/contracts-baseline.json"
# Reviewed once against BASE. Never derive the expected digest from current files.
# Re-reviewed 02.01.2027 (ACCESS-TARIFFS-PAGE): +1 reviewed standalone
# navigation page; legacy now includes page:standalone:/pricing.
BASELINE_SHA256 = "d3216e29658d46f44e2ed22347ab8987b823c11d27f633ea66e49d56c94371bb"
PAGES = {f"page:{shell}:/admin/research" for shell in ("standalone", "embedded")}
EXTENSION = "docs/pa11/contract-extension.json"
EXTENSION_SHA256 = "518ccceac3c6306f678be7662ec1b6d2a2d5c5d5118db0d7f9058f6a0e478f9a"


def reviewed_extension():
    raw=(ROOT/EXTENSION).read_bytes()
    if lf_digest(raw)!=EXTENSION_SHA256:
        raise AssertionError("PA-11 reviewed extension changed")
    return json.loads(raw)


PA12_EXTENSION = "docs/pa12/contract-extension.json"
PA12_SHA256 = "77739149c3ae59346f1e7adc280bacf54f18614dc3afea61285ac65f77413a5e"


def reviewed_pa12():
    raw=(ROOT/PA12_EXTENSION).read_bytes()
    if lf_digest(raw)!=PA12_SHA256: raise AssertionError("PA-12 reviewed extension changed")
    return json.loads(raw)


PA13_EXTENSION = "docs/pa13/contract-extension.json"
PA13_SHA256 = "29eb072c2e8eb557ebdf04dc3242a107d2ef64c0801ffdbe730aa303b52670ec"


def reviewed_pa13():
    raw=(ROOT/PA13_EXTENSION).read_bytes()
    if lf_digest(raw)!=PA13_SHA256: raise AssertionError("PA-13 reviewed extension changed")
    return json.loads(raw)


FIXED_CONTRACTS = {
    "apps/api/access_registry.v1.json",
    "docs/auth01/openapi.json",
    "packages/ui/lib/access-contract.generated.ts",
    "packages/ui/server/proxy-routes.generated.json",
}


def lf_digest(data):
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def canonical_digest(value):
    data = json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def reviewed_baseline():
    raw = (ROOT / BASELINE).read_bytes()
    if lf_digest(raw) != BASELINE_SHA256:
        raise AssertionError("PA-08 reviewed baseline changed; explicit review required")
    baseline = json.loads(raw)
    if baseline["schema"] != "pa08.reviewed-baseline/1" or baseline["base_commit"] != BASE:
        raise AssertionError("Unexpected PA-08 baseline provenance")
    return baseline


class AdminResearchRoutes(unittest.TestCase):
    def test_only_two_navigation_pages_are_added(self):
        baseline = reviewed_baseline()
        new = json.loads((ROOT / "docs/auth00/inventory.json").read_text(encoding="utf-8"))
        by_id = {entry["id"]: entry for entry in new["entries"]}
        self.assertEqual(len(by_id), len(new["entries"]), "Duplicate inventory IDs")
        self.assertTrue(PAGES <= set(by_id))
        pa13=reviewed_pa13()
        for key,entry in pa13['entries'].items(): self.assertEqual(by_id.get(key),entry)
        extension=reviewed_extension()
        for key,entry in extension['entries'].items(): self.assertEqual(by_id.get(key),entry)
        legacy = {key: entry for key, entry in by_id.items() if key not in PAGES and key not in extension['entries'] and key not in pa13['entries']}
        for key,delta in pa13['replaced_entries'].items():
            self.assertEqual(legacy.get(key),delta['after'])
            legacy[key]=delta['before']
        for key,delta in reviewed_pa12()['replaced_entries'].items():
            self.assertEqual(legacy.get(key),delta['after'])
            legacy[key]=delta['before']
        self.assertEqual(len(legacy), baseline["legacy_entries_count"])
        self.assertEqual(canonical_digest(legacy), baseline["legacy_entries_sha256"],
                         "Legacy inventory entries changed")
        for key in PAGES:
            self.assertEqual(by_id[key]["kind"], "page")
            self.assertEqual(by_id[key]["method"], "GET")
            self.assertEqual(by_id[key]["path"], "/admin/research")
            self.assertEqual(by_id[key]["effects"], ["navigation"])
            self.assertEqual(by_id[key]["policy"], "ui.admin")
        self.assertEqual(new["counts"]["api"], baseline["api_routes"]+3)

    def test_dto_proxy_registry_and_all_migrations_match_the_base(self):
        expected = {**reviewed_baseline()["files_lf_sha256"],**reviewed_extension()["files_lf_sha256"],**reviewed_pa13()["files_lf_sha256"]}
        migrations = {
            p.relative_to(ROOT).as_posix()
            for p in (ROOT / "apps/api/migrations").glob("*.sql")
        }
        self.assertEqual(set(expected), FIXED_CONTRACTS | migrations,
                         "Migration/contract file set changed")
        for rel, digest in expected.items():
            self.assertEqual(lf_digest((ROOT / rel).read_bytes()), digest,
                             "Reviewed contract changed: " + rel)

    def export(self, target):
        """Only the pinned sources, no .git; expected values stay in the fixture."""
        paths = {BASELINE, EXTENSION, PA12_EXTENSION, PA13_EXTENSION, "docs/auth00/inventory.json", *reviewed_baseline()["files_lf_sha256"], *reviewed_extension()["files_lf_sha256"], *reviewed_pa13()["files_lf_sha256"]}
        for rel in paths:
            dest = target / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, dest)

    def test_source_export_and_crlf_checkout_need_no_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.export(target)
            for path in target.rglob("*"):
                if path.is_file():
                    path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            self.assertFalse((target / ".git").exists())
            with patch.object(sys.modules[__name__], "ROOT", target), patch(
                "subprocess.run", side_effect=AssertionError("Git/process lookup forbidden")
            ):
                self.test_only_two_navigation_pages_are_added()
                self.test_dto_proxy_registry_and_all_migrations_match_the_base()

    def test_unknown_removed_reclassified_or_duplicate_route_is_rejected(self):
        source = json.loads((ROOT / "docs/auth00/inventory.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.export(target)
            for mutation in ("unknown", "removed", "reclassified", "duplicate", "missing_admin_page"):
                changed = copy.deepcopy(source)
                if mutation == "unknown":
                    changed["entries"].append({"id": "page:standalone:/unreviewed"})
                elif mutation == "removed":
                    changed["entries"].pop(0)
                elif mutation == "reclassified":
                    changed["entries"][0]["admission"] = "unreviewed admission"
                elif mutation == "duplicate":
                    changed["entries"].append(copy.deepcopy(changed["entries"][0]))
                else:
                    changed["entries"] = [e for e in changed["entries"] if e["id"] != "page:standalone:/admin/research"]
                (target / "docs/auth00/inventory.json").write_text(json.dumps(changed), encoding="utf-8")
                with self.subTest(mutation=mutation), patch.object(sys.modules[__name__], "ROOT", target):
                    with self.assertRaises(AssertionError):
                        self.test_only_two_navigation_pages_are_added()

    def test_each_pinned_file_and_migration_set_remain_guarded(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.export(target)
            for rel in reviewed_baseline()["files_lf_sha256"]:
                path = target / rel
                original = path.read_bytes()
                path.write_bytes(original + b"\nUNREVIEWED CHANGE\n")
                with self.subTest(path=rel), patch.object(sys.modules[__name__], "ROOT", target):
                    with self.assertRaises(AssertionError):
                        self.test_dto_proxy_registry_and_all_migrations_match_the_base()
                path.write_bytes(original)
            added = target / "apps/api/migrations/0042_unreviewed.sql"
            added.write_text("SELECT 1;", encoding="utf-8")
            with patch.object(sys.modules[__name__], "ROOT", target):
                with self.assertRaises(AssertionError):
                    self.test_dto_proxy_registry_and_all_migrations_match_the_base()
            added.unlink()
            next((target / "apps/api/migrations").glob("*.sql")).unlink()
            with patch.object(sys.modules[__name__], "ROOT", target):
                with self.assertRaises(AssertionError):
                    self.test_dto_proxy_registry_and_all_migrations_match_the_base()

    def test_edited_baseline_cannot_silence_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self.export(target)
            path = target / BASELINE
            baseline = json.loads(path.read_text(encoding="utf-8"))
            baseline["legacy_entries_sha256"] = "0" * 64
            path.write_text(json.dumps(baseline), encoding="utf-8")
            with patch.object(sys.modules[__name__], "ROOT", target):
                with self.assertRaisesRegex(AssertionError, "baseline changed"):
                    self.test_only_two_navigation_pages_are_added()
