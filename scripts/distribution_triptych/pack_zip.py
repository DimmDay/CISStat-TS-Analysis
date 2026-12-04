"""Package exactly the reviewed task manifest, with byte-for-byte verification."""
from pathlib import Path
import hashlib
import json
import zipfile
ROOT=Path(__file__).resolve().parents[2]
DIR=ROOT/'scripts/distribution_triptych'
def main():
    paths=(DIR/'files.txt').read_text(encoding='utf-8').splitlines()
    if len(paths)!=len(set(paths)) or any(not p or Path(p).is_absolute() or '..' in Path(p).parts for p in paths):raise ValueError('invalid manifest')
    if any(not (ROOT/p).is_file() for p in paths):raise ValueError('missing task payload')
    report={'base':'34a041d2d7af45aab2d22df68e48295fe63e489b','scope':'PGV-DISTRIBUTION-3','file_count':len(paths),'files':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths if p!='scripts/distribution_triptych/delivery.json'},'self_hash_excluded':'scripts/distribution_triptych/delivery.json'}
    (DIR/'delivery.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    out=ROOT.parent/'download/cisstat-distribution-triptych.zip';out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for p in paths:z.write(ROOT/p,p)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        assert z.namelist()==paths
        for p in paths:assert z.read(p)==(ROOT/p).read_bytes(),p
    print(json.dumps({'file':str(out),'files':len(paths),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'bytes':out.stat().st_size,'crc_and_bytes':'PASS'}))
if __name__=='__main__':main()
