"""Accept real native archives with the same Python gate as the production worker."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from apps.api.print_page_sets import validate_page_set
root=Path(sys.argv[1]);archives=sorted(root.glob('*.zip'))
if len(archives)!=24:raise ValueError('All 12 Modeling representations in both A4 profiles required')
for archive in archives:
    payload=json.loads(archive.with_suffix('.payload.json').read_text())
    result=validate_page_set(archive.read_bytes(),payload)
    print(json.dumps({'archive':archive.name,'accepted':True,'pages':result.manifest['page_count'],'version':result.manifest['page_set_version']}))
