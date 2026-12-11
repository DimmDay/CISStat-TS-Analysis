"""Package only reviewed task paths; verify exact members, CRC and source bytes."""

import argparse
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[2]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    paths = (ROOT / "scripts/arp05/files.txt").read_text(encoding="utf8").splitlines()
    if paths != sorted(set(paths)) or not paths:
        raise ValueError("Canonical nonempty manifest required")
    for path in paths:
        relative = Path(path)
        if (
            relative.is_absolute()
            or ".." in relative.parts
            or (ROOT / path).is_symlink()
            or not (ROOT / path).is_file()
        ):
            raise ValueError("Unsafe or missing task file")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in paths:
            z.write(ROOT / path, path)
    with zipfile.ZipFile(args.out) as z:
        assert z.namelist() == paths
        assert z.testzip() is None
        assert all(z.read(path) == (ROOT / path).read_bytes() for path in paths)
    print(
        json.dumps(
            dict(
                archive=str(args.out),
                files=len(paths),
                size=args.out.stat().st_size,
                sha256=hashlib.sha256(args.out.read_bytes()).hexdigest(),
                crc=True,
                exact_members=True,
                source_byte_parity=True,
            )
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
