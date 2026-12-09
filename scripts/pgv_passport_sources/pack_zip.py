"""Task-only delivery; exact manifest, CRC and byte verification, no Git writes."""
from pathlib import Path
import hashlib
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = Path(__file__).with_name("files.txt")


def main():
    paths = [line.strip() for line in MANIFEST.read_text(encoding="utf-8").splitlines()
             if line.strip() and not line.startswith("#")]
    if len(paths) != len(set(paths)):
        raise ValueError("Duplicate manifest entries")
    for name in paths:
        path = ROOT / name
        if path.resolve().is_relative_to(ROOT) is False or not path.is_file() or path.is_symlink():
            raise ValueError("Invalid delivery member: " + name)
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "download/cisstat-pgv-svis-passport-sources-79c9e95.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name in paths:
            z.write(ROOT / name, name)
    with zipfile.ZipFile(out) as z:
        assert set(z.namelist()) == set(paths) and len(z.namelist()) == len(paths)
        assert z.testzip() is None
        for name in paths:
            assert z.read(name) == (ROOT / name).read_bytes(), name
    print(f"ZIP: {out}\nFILES: {len(paths)}\nBYTES: {out.stat().st_size}\nSHA256: {hashlib.sha256(out.read_bytes()).hexdigest()}\nExact names/CRC/bytes: PASS")


if __name__ == "__main__":
    main()
