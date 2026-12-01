#!/usr/bin/env python3
# scripts/svis04/pack_zip.py
#
# SVIS-04 — сборка task-only ZIP для тимлида (AGENTS.md: ZIP в открытый
# контейнер, commit/push не выполняются).
#
# Уроки прежних поставок:
#  - files.txt формируется ИЗ содержимого собранного zip (KABINET-DEMO) —
#    манифест самореферентен (files.txt и delivery.json в списке);
#  - packager проверяет точное множество файлов и каждый payload байт
#    (побайтная сверка, культура PGV-12-FIX2);
#  - манифесты sha256 массово не ведутся (указание тимлида), но итоговый
#    SHA256 ZIP печатается для журнала.
#
# Запуск из корня репозитория: python3 scripts/svis04/pack_zip.py <out.zip>

from __future__ import annotations

import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASK = Path("scripts/svis04")


def build() -> None:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "cisstat-svis04.zip"
    files_txt = ROOT / TASK / "files.txt"
    delivery_json = ROOT / TASK / "delivery.json"

    declared = [
        line.strip()
        for line in files_txt.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    # манифест самореферентен: files.txt и delivery.json всегда в списке
    for must in (f"{TASK.as_posix()}/files.txt", f"{TASK.as_posix()}/delivery.json"):
        if must not in declared:
            raise SystemExit(f"files.txt не содержит обязательный {must}")

    missing = [p for p in declared if not (ROOT / p).is_file()]
    if missing:
        raise SystemExit("files.txt ссылается на отсутствующие файлы: " + ", ".join(missing))

    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel in declared:
            zf.write(ROOT / rel, arcname=rel)

    # побайтная сверка: читаем собранный zip и сравниваем каждый payload
    with zipfile.ZipFile(out_path) as zf:
        names = zf.namelist()
        if sorted(names) != sorted(declared):
            raise SystemExit("zip содержит не то множество файлов, что files.txt")
        for info in zf.infolist():
            if info.file_size == 0 and info.filename not in declared:
                raise SystemExit("пустой payload вне манифеста: " + info.filename)
            data = zf.read(info.filename)
            disk = (ROOT / info.filename).read_bytes()
            if data != disk:
                raise SystemExit("payload байт-не-равен дисковому файлу: " + info.filename)
        bad = zf.testzip()
        if bad is not None:
            raise SystemExit("CRC повреждён: " + bad)

    digest = hashlib.sha256(out_path.read_bytes()).hexdigest()
    print(f"OK {out_path}")
    print(f"files={len(declared)} sha256={digest}")


if __name__ == "__main__":
    build()
