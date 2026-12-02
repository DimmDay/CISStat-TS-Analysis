#!/usr/bin/env python3
"""BRND-URL-1 packager: task-only ZIP по files.txt с побайтной сверкой.

Контракт поставки (прецедент SVIS-05/SVIS-06 pack_zip.py):
  - ровно files.txt (комментарии/пустые строки вне манифеста);
  - CRC каждого payload'а и побайтная сверка содержимого архива
    с исходниками (ZIP STORE: без CRLF-перекодировок);
  - манифест files.txt, delivery.json и этот packager входят в архив
    (files.txt самореферентен — урок AUTH-KABINET-DEMO);
  - итоговый SHA256 архива печатается в stdout (в чат и журнал).
"""
from __future__ import annotations

import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = Path(__file__).resolve().parent / "files.txt"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "download" / "brand_url_task_only.zip"


def manifest_paths() -> list[Path]:
    paths: list[Path] = []
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        paths.append(ROOT / line)
    return paths


def main() -> int:
    paths = manifest_paths()
    missing = [p for p in paths if not p.is_file()]
    if missing:
        for p in missing:
            print(f"MISSING: {p}", file=sys.stderr)
        return 2
    OUT.parent.mkdir(parents=True, exist_ok=True)
    crc_map: dict[str, int] = {}
    with zipfile.ZipFile(OUT, "w", compression=zipfile.ZIP_STORED) as zf:
        for p in paths:
            data = p.read_bytes()
            arcname = str(p.relative_to(ROOT))
            zf.writestr(arcname, data)
            crc_map[arcname] = zlib_crc(data)
    # Побайтная сверка содержимого архива
    with zipfile.ZipFile(OUT, "r") as zf:
        names = set(zf.namelist())
        expected = {str(p.relative_to(ROOT)) for p in paths}
        if names != expected:
            print(f"NAME MISMATCH: missing={expected - names} extra={names - expected}", file=sys.stderr)
            return 3
        for info in zf.infolist():
            data = zf.read(info.filename)
            if zlib_crc(data) != crc_map[info.filename] or len(data) != info.file_size:
                print(f"CRC/size MISMATCH: {info.filename}", file=sys.stderr)
                return 4
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    print(f"ZIP: {OUT}")
    print(f"FILES: {len(paths)} (exact files.txt set, CRC byte-exact)")
    print(f"SHA256: {digest}")
    return 0


def zlib_crc(data: bytes) -> int:
    import zlib

    return zlib.crc32(data) & 0xFFFFFFFF


if __name__ == "__main__":
    raise SystemExit(main())
