"""Build the reviewed email subject fix overlay; no git stage/commit/push or deployment.

PA-02/PA-10 pattern (scripts/arp08 pack): exact member list from
scripts/email_subject_fix/files.txt, CRC and per-file byte parity against the
working tree, plus the task manifest (EMAILSUBJECT-MANIFEST.json) with
normalized sha256 per member.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.arp08.verify import validate_manifest

NORMALIZE_SUFFIXES = {
    ".py", ".ts", ".tsx", ".js", ".mjs", ".cjs", ".md", ".json", ".yml",
    ".yaml", ".sql", ".txt",
}


def normalized_digest(path: Path) -> str:
    data = path.read_bytes()
    if path.suffix in NORMALIZE_SUFFIXES:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    paths = (ROOT / "scripts/email_subject_fix/files.txt").read_text(encoding="utf8").split()
    validate_manifest(ROOT, paths)
    members = sorted(set(paths + ["EMAILSUBJECT-MANIFEST.json"]))
    manifest = {
        "schema_version": "emailsubject.delivery_manifest/1",
        "base": "07f2fa7c8563e8e5b6474f6ab676fb687ea635db",
        "files": [
            {"path": rel, "bytes": (ROOT / rel).stat().st_size,
             "sha256_normalized": normalized_digest(ROOT / rel)}
            for rel in paths
        ],
    }
    manifest_text = json.dumps(manifest, ensure_ascii=False, indent=1) + "\n"
    (ROOT / "EMAILSUBJECT-MANIFEST.json").write_text(manifest_text, encoding="utf-8", newline="\n")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for rel in members:
            archive.write(ROOT / rel, rel)
    with zipfile.ZipFile(args.out) as archive:
        if archive.namelist() != members or archive.testzip() is not None:
            raise ValueError("ZIP member/CRC mismatch")
        if any(archive.read(name) != (ROOT / name).read_bytes() for name in members):
            raise ValueError("ZIP/source byte mismatch")
    print(json.dumps(dict(
        archive=str(args.out), files=len(members), bytes=args.out.stat().st_size,
        manifest="EMAILSUBJECT-MANIFEST.json",
    )))


if __name__ == "__main__":
    main()
