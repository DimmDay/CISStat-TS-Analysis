"""Independent API acceptance of actual Chromium PNG archives, including tamper."""
import io,json,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from apps.api.print_page_sets import validate_page_set,PageSetInvalid
out=Path(sys.argv[1]);report=[]
for path in sorted(out.glob('*.zip')):
    payload=json.loads((out/'fixtures'/(path.stem+'.json')).read_text())
    result=validate_page_set(path.read_bytes(),payload)
    altered=json.loads(json.dumps(payload));altered['snapshot']['times']['render_requested_at']='2099-01-01T00:00:00Z'
    try:validate_page_set(path.read_bytes(),altered)
    except PageSetInvalid:pass
    else:raise AssertionError('foreign frozen revision accepted')
    src=zipfile.ZipFile(path);target=io.BytesIO()
    with zipfile.ZipFile(target,'w') as archive:
        for name in src.namelist():
            value=src.read(name)
            if name=='manifest.json':
                manifest=json.loads(value);manifest['pages'][0]['source_refs']=['foreign-source'];value=json.dumps(manifest).encode()
            archive.writestr(name,value)
    try:validate_page_set(target.getvalue(),payload)
    except PageSetInvalid:pass
    else:raise AssertionError('foreign source ref accepted')
    report.append({'name':path.stem,'format':result.format,'pages':result.manifest['page_count'],'accepted':True,'foreign_revision_rejected':True,'tamper_rejected':True})
assert len(report)==12,len(report)
(out/'api-archives.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
