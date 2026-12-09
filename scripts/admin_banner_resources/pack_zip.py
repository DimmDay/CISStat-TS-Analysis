#!/usr/bin/env python3
"""Pack task ZIP with exact file set, CRC and byte-identity verification.

Pattern of previous deliveries (pack_zip.py): the ZIP contains exactly the
files listed in scripts/admin_banner_resources/files.txt; each payload byte
is verified against the working tree (CRLF normalization is not applied;
files are copied byte-for-byte). data/artifacts/objects are excluded by
construction (not in manifest).
"""

from __future__ import annotations

import hashlib
import json
import sys
import zipfile
import zlib
from pathlib import Path

ROOT = Path("/home/z/my-project/CISStat-TS-Analysis")
MANIFEST = ROOT / "scripts/admin_banner_resources/files.txt"
OUT = Path("/home/z/my-project/download/cisstat-admin-banner-resources-3a60a74.zip")


def main() -> int:
    lines = [
        ln.strip()
        for ln in MANIFEST.read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.startswith("#")
    ]
    missing = [p for p in lines if not (ROOT / p).is_file()]
    if missing:
        print("MISSING:", missing)
        return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists():
        OUT.unlink()
    report = {"zip": str(OUT), "files": {}, "sha256": None, "count": len(lines)}
    with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in lines:
            src = ROOT / rel
            data = src.read_bytes()
            zf.writestr(rel, data, compress_type=zipfile.ZIP_DEFLATED)
            report["files"][rel] = {
                "bytes": len(data),
                "crc32": format(zlib.crc32(data) & 0xFFFFFFFF, "08x"),
            }
    # verify: reopen, compare every byte
    with zipfile.ZipFile(OUT, "r") as zf:
        names = zf.namelist()
        assert sorted(names) == sorted(lines), "ZIP member set mismatch"
        for rel in lines:
            payload = zf.read(rel)
            src = (ROOT / rel).read_bytes()
            if payload != src:
                print("BYTE MISMATCH:", rel)
                return 1
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    report["sha256"] = "(printed to chat only; not embedded — self-reference)"
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("ZIP_SHA256=" + digest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
