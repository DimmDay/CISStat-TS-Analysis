"""Package the SVIS preprocessing PNG overlay without deploying it."""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.arp08.verify import validate_manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    paths = (ROOT / "scripts/svis-preprocessing-png/files.txt").read_text(encoding="utf8").splitlines()
    validate_manifest(ROOT, paths)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name in paths:
            archive.write(ROOT / name, name)
    with zipfile.ZipFile(args.out) as archive:
        if archive.namelist() != paths or archive.testzip() is not None:
            raise ValueError("ZIP member/CRC mismatch")
        if any(archive.read(name) != (ROOT / name).read_bytes() for name in paths):
            raise ValueError("ZIP/source byte mismatch")
    print(json.dumps({
        "archive": str(args.out), "files": len(paths),
        "bytes": args.out.stat().st_size,
        "sha256": hashlib.sha256(args.out.read_bytes()).hexdigest(),
        "crc": True, "source_byte_parity": True,
    }))


if __name__ == "__main__":
    main()
