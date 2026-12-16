"""ARP08: contract drift, immutable SQL and delivery paths fail closed."""

import copy
from pathlib import Path
import tempfile
import unittest


class ContractDeliveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_reviewed_route_entry_baseline_matches_delivered_inventory(self):
        import hashlib
        import json
        from scripts.arp08.verify import canonical

        root = Path(__file__).resolve().parents[2]
        baseline = json.loads((root / "docs/arp08/contract-baseline.json").read_text(encoding="utf8"))
        inventory = json.loads((root / "docs/auth00/inventory.json").read_text(encoding="utf8"))
        actual = hashlib.sha256(canonical(inventory["entries"]).encode("utf8")).hexdigest()
        self.assertEqual(
            baseline["inventory_entries_sha256"], actual,
            "Reviewed route entries drift: review the changed entries and deliver the matching ARP08 baseline",
        )

    def test_wire_includes_transitive_refs_and_rejects_mutation(self):
        from scripts.arp08.verify import wire_contract, require_equal

        doc = {
            "paths": {
                "/v1/admin/resources/lifecycle": {
                    "post": {"requestBody": {"$ref": "#/components/schemas/A"}}
                }
            },
            "components": {
                "schemas": {
                    "A": {"properties": {"policy": {"$ref": "#/components/schemas/B"}}},
                    "B": {"type": "integer"},
                    "Unrelated": {"type": "string"},
                }
            },
        }
        wire = wire_contract(doc)
        self.assertEqual(set(wire["schemas"]), {"A", "B"})
        changed = copy.deepcopy(wire)
        changed["schemas"]["B"]["type"] = "string"
        with self.assertRaises(ValueError):
            require_equal(wire, changed, "wire")
        require_equal(wire, copy.deepcopy(wire), "wire")

    def test_missing_ref_is_not_an_empty_contract(self):
        from scripts.arp08.verify import wire_contract

        with self.assertRaises(ValueError):
            wire_contract({"paths": {}})
        with self.assertRaises(ValueError):
            wire_contract(
                {
                    "paths": {
                        "/v1/admin/resources/x": {
                            "$ref": "#/components/schemas/missing"
                        }
                    },
                    "components": {"schemas": {}},
                }
            )

    def test_migration_bytes_names_and_windows_newlines(self):
        from scripts.arp08.verify import migration_hashes, require_equal

        folder = self.root / "apps/api/migrations"
        folder.mkdir(parents=True)
        p = folder / "0040.sql"
        p.write_bytes(b"SELECT 1;\n")
        expected = migration_hashes(self.root)
        p.write_bytes(b"SELECT 1;\r\n")
        self.assertEqual(migration_hashes(self.root), expected)
        p.write_bytes(b"SELECT 2;\n")
        with self.assertRaises(ValueError):
            require_equal(expected, migration_hashes(self.root), "SQL")
        p.write_bytes(b"SELECT 1;\n")
        extra = folder / "0041.sql"
        extra.write_text("SELECT 2;")
        with self.assertRaises(ValueError):
            require_equal(expected, migration_hashes(self.root), "SQL")
        extra.unlink()
        p.unlink()
        with self.assertRaises(ValueError):
            migration_hashes(self.root)

    def test_manifest_rejects_unsafe_missing_duplicates_and_symlinks(self):
        from scripts.arp08.verify import validate_manifest

        (self.root / "ok.txt").write_text("ok")
        validate_manifest(self.root, ["ok.txt"])
        for paths in (
            [],
            ["ok.txt", "ok.txt"],
            ["../ok.txt"],
            ["/ok.txt"],
            ["C:/ok.txt"],
            ["a\\b"],
            ["missing.txt"],
            ["./ok.txt"],
        ):
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                validate_manifest(self.root, paths)
        (self.root / "OK.txt").write_text("case alias")
        with self.assertRaises(ValueError):
            validate_manifest(self.root, ["OK.txt", "ok.txt"])
        try:
            (self.root / "link.txt").symlink_to(self.root / "ok.txt")
        except OSError:
            return  # Windows accounts may lack symlink privilege; other cases remain mandatory.
        with self.assertRaises(ValueError):
            validate_manifest(self.root, ["link.txt"])
