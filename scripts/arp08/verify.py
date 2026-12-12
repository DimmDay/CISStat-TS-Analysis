"""Read-only ARP-08 contract/SQL/delivery verifier. No DB, Docker or credentials."""

import argparse
import hashlib
import json
from pathlib import Path, PureWindowsPath
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def canonical(value):
    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    )


def require_equal(expected, actual, label):
    if canonical(expected) != canonical(actual):
        raise ValueError(label + " drift; review required")


def wire_contract(document):
    paths = {
        k: v
        for k, v in document.get("paths", {}).items()
        if k.startswith("/v1/admin/resources/")
    }
    if not paths:
        raise ValueError("Missing administrator HTTP contract")
    available = document.get("components", {}).get("schemas", {})
    schemas = {}

    def visit(value):
        if isinstance(value, dict):
            if "$ref" in value:
                ref = value["$ref"]
                prefix = "#/components/schemas/"
                if (
                    not isinstance(ref, str)
                    or not ref.startswith(prefix)
                    or ref[len(prefix) :] not in available
                ):
                    raise ValueError("Unresolved HTTP schema reference")
                name = ref[len(prefix) :]
                if name not in schemas:
                    schemas[name] = available[name]
                    visit(available[name])
            for nested in value.values():
                visit(nested)
        elif isinstance(value, list):
            for nested in value:
                visit(nested)

    visit(paths)
    return dict(paths=paths, schemas=schemas)


def migration_hashes(root):
    files = sorted((Path(root) / "apps/api/migrations").glob("*.sql"))
    if not files:
        raise ValueError("Missing migration chain")
    return {
        f.name: hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for f in files
    }


def validate_manifest(root, paths):
    root = Path(root).resolve()
    if (
        not paths
        or paths != sorted(set(paths))
        or len({p.casefold() for p in paths}) != len(paths)
    ):
        raise ValueError("Canonical nonempty manifest required")
    for name in paths:
        p = Path(name)
        if (
            not name
            or "\\" in name
            or p.is_absolute()
            or PureWindowsPath(name).drive
            or ".." in p.parts
            or name != p.as_posix()
        ):
            raise ValueError("Unsafe delivery path")
        target = root / p
        if (
            any(part.is_symlink() for part in (target, *target.parents))
            or not target.is_file()
            or not target.resolve().is_relative_to(root)
        ):
            raise ValueError("Missing or unsafe delivery file")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", required=True)
    args = parser.parse_args(argv)
    from apps.api.main import app
    from scripts.auth06.check_routes import main as routes
    from scripts.auth01.generate import check as dtos
    from scripts.arp01.check_contract import main as schemas

    baseline = json.loads(
        (ROOT / "docs/arp08/contract-baseline.json").read_text(encoding="utf8")
    )
    inventory = json.loads(
        (ROOT / "docs/auth00/inventory.json").read_text(encoding="utf8")
    )
    # Actual OpenAPI + independent discovery + proxy/registry, not merely files.
    routes()
    dtos(ROOT)
    if schemas(["--check"]):
        raise ValueError("ARP01 schema/example drift")
    require_equal(baseline["wire"], wire_contract(app.openapi()), "HTTP wire")
    require_equal(baseline["migrations"], migration_hashes(ROOT), "SQL migration")
    signature = hashlib.sha256(
        canonical(inventory["entries"]).encode("utf8")
    ).hexdigest()
    require_equal(
        baseline["inventory_entries_sha256"], signature, "Reviewed route entries"
    )
    print(
        json.dumps(
            dict(
                passed=True,
                base=baseline["base"],
                http_routes=len(baseline["wire"]["paths"]),
                schemas=len(baseline["wire"]["schemas"]),
                sql_files=len(baseline["migrations"]),
                route_entries=len(inventory["entries"]),
                vm_accepted=False,
            )
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
