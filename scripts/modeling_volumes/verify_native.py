"""Strict native >20-page PNG/PDF corpus; same API boundary as worker."""
import io,json,os,re,subprocess,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
# Direct script execution puts scripts/modeling_volumes on sys.path, not ROOT.
sys.path.insert(0,str(ROOT))
from apps.api.modeling_collections import validate_collection,validate_pdf
from apps.api.print_schema import resolve_print_profile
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
                        for offset,page in enumerate(reader.pages):
                            page_text=page.extract_text() or '';text+=page_text
                            # Page count alone cannot detect duplicated/reordered sheets.
                            for label,number,total in [('Том',v['index'],result.manifest['volume_count']),
                                (r'Стр\.',offset+1,v['page_count']),
                                ('Всего',v['first_page']+offset,result.manifest['page_count'])]:
                                assert re.search(label+rf'\s+{number}\s+из\s+{total}(?!\d)',page_text),f'{path.name}: wrong PDF folio {label} {number}/{total}'
                            fonts=(page['/Resources'].get('/Font') or {}).get_object()
                            assert fonts, 'Text PDF fonts required'
                            for f in fonts.values():
                                font=f.get_object();desc=font.get('/DescendantFonts')
                                targets=[x.get_object() for x in desc] if desc else [font]
                                for target in targets:
                                    descriptor=target.get('/FontDescriptor')
                                    assert descriptor and any(descriptor.get_object().get(k) for k in ('/FontFile','/FontFile2','/FontFile3')),'Embedded font required'
                    assert 'испытания' in text.lower() and '500' in text,'Searchable Cyrillic and last trial required'
                profile=resolve_print_profile(p['snapshot']['print']['profile_id'])
                validate_pdf(Path(str(path)+'.single.pdf').read_bytes(),profile,1)
                print(path.name+': single PDF sheet and every volume/page folio PASS')
            print(path.name+': production API validator PASS')
    return 0
if __name__=='__main__':raise SystemExit(main())
