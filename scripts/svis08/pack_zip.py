#!/usr/bin/env python3
"""SVIS-08 packager: task-only ZIP с побайтной сверкой (паттерн SVIS-05/06/07).

Читает scripts/svis08/files.txt, упаковывает ровно это множество в
download/cisstat-svis08-modeling-sources.zip, проверяет CRC каждого файла и
каждый payload byte (per-file round-trip), печатает итоговый SHA256.
files.txt самореферентен (включает files.txt и delivery.json).
"""
from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path
from datetime import datetime, timezone

REPO = Path(__file__).resolve().parents[2]
MANIFEST = Path(__file__).resolve().parent / "files.txt"
OUT = REPO / "download" / "cisstat-svis08-modeling-sources.zip"


def main() -> int:
    entries = [
        line.strip()
        for line in MANIFEST.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]
    missing = [e for e in entries if not (REPO / e).is_file()]
    if missing:
        print("MISSING FILES:", missing)
        return 2
    duplicates = {e for e in entries if entries.count(e) > 1}
    if duplicates:
        print("DUPLICATE MANIFEST ENTRIES:", sorted(duplicates))
        return 2

    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists():
        OUT.unlink()

    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zf:
        for entry in entries:
            payload = (REPO / entry).read_bytes()
            info = zipfile.ZipInfo(entry, date_time=(2026, 12, 2, 12, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, payload)

    # Побайтная сверка: каждый payload перечитан из ZIP и равен исходнику.
    with zipfile.ZipFile(OUT, "r") as zf:
        names = set(zf.namelist())
        if names != set(entries):
            print("ZIP CONTENT MISMATCH:", names ^ set(entries))
            return 2
        for entry in entries:
            info = zf.getinfo(entry)
            if info.CRC != zipfile.zlib.crc32((REPO / entry).read_bytes()) & 0xFFFFFFFF:
                print("CRC MISMATCH:", entry)
                return 2
            if zf.read(entry) != (REPO / entry).read_bytes():
                print("PAYLOAD MISMATCH:", entry)
                return 2

    sha256 = hashlib.sha256(OUT.read_bytes()).hexdigest()
    report = {
        "task": "SVIS-08 — Источники моделирования и прогнозирования",
        "zip": str(OUT.relative_to(REPO)),
        "sha256": sha256,
        "files": len(entries),
        "bytes": OUT.stat().st_size,
        "validated_at_utc": datetime.now(timezone.utc).isoformat(),
        "crc_check": "ok",
        "roundtrip_check": "ok",
    }
    report_path = Path(__file__).resolve().parent / "pack_zip_report.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
