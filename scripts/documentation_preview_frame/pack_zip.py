"""Package only this task; canonical manifest, CRC and exact source bytes."""
import argparse,hashlib,json,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.arp08.verify import validate_manifest

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    paths=(ROOT/'scripts/documentation_preview_frame/files.txt').read_text(encoding='utf8').splitlines()
    validate_manifest(ROOT,paths)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(args.out,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name in paths:z.write(ROOT/name,name)
    with zipfile.ZipFile(args.out) as z:
        assert z.namelist()==paths and z.testzip() is None
        assert all(z.read(n)==(ROOT/n).read_bytes() for n in paths)
    print(json.dumps(dict(files=len(paths),bytes=args.out.stat().st_size,sha256=hashlib.sha256(args.out.read_bytes()).hexdigest(),crc=True,source_byte_parity=True)))
if __name__=='__main__':main()
