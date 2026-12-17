"""Strict native >20-page PNG/PDF corpus; same API boundary as worker."""
import io,json,os,subprocess,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
# Direct script execution puts scripts/modeling_volumes on sys.path, not ROOT.
sys.path.insert(0,str(ROOT))
from apps.api.modeling_collections import validate_collection
from pypdf import PdfReader

def main():
    if not os.environ.get('CISSTAT_TEST_CHROMIUM_PATH'):raise SystemExit('Real approved Chromium required')
    with tempfile.TemporaryDirectory(prefix='modeling-volumes-') as tmp:
        env={**os.environ,'MODELING_COLLECTION_WIRE_DIR':tmp}
        command=[sys.executable,'-m','unittest','tests.api.test_modeling_collections.ModelingCollectionLifecycle.test_large_frozen_reports_have_bounded_collection_intent','-v']
        subprocess.run(command,cwd=ROOT,env=env,check=True)
        subprocess.run(['node','scripts/modeling_volumes/native.cjs',tmp],cwd=ROOT,env=env,check=True)
        for path in sorted(Path(tmp).glob('*.json')):
            p=json.loads(path.read_text(encoding='utf8'));raw=Path(str(path)+'.zip').read_bytes()
            result=validate_collection(raw,p)
            if p['options']['output_format']=='pdf':
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    text=''
                    for v in result.manifest['volumes']:
                        reader=PdfReader(io.BytesIO(z.read(v['files'][0]['filename'])))
                        text+=''.join(page.extract_text() for page in reader.pages)
                        for page in reader.pages:
                            fonts=(page['/Resources'].get('/Font') or {}).get_object()
                            assert fonts, 'Text PDF fonts required'
                            for f in fonts.values():
                                font=f.get_object();desc=font.get('/DescendantFonts')
                                targets=[x.get_object() for x in desc] if desc else [font]
                                for target in targets:
                                    descriptor=target.get('/FontDescriptor')
                                    assert descriptor and any(descriptor.get_object().get(k) for k in ('/FontFile','/FontFile2','/FontFile3')),'Embedded font required'
                    assert 'испытания' in text.lower() and '500' in text,'Searchable Cyrillic and last trial required'
            print(path.name+': production API validator PASS')
    return 0
if __name__=='__main__':raise SystemExit(main())
