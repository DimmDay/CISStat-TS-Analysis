"""Python boundary regression; synthetic PNG bytes, no Chromium claim."""
import copy, hashlib, io, json, struct, subprocess, sys, unittest, zipfile, zlib
from pathlib import Path
from apps.api.print_page_sets import validate_page_set, PageSetInvalid
from apps.api.modeling_reports import apply_report
from apps.api.visual_producers import build_visual_result_payload


def png(width, height):
    """Standard-library fixture: this unittest gate does not install pytest."""
    def chunk(name, data):
        return struct.pack('>I', len(data)) + name + data + struct.pack('>I', zlib.crc32(name + data) & 0xffffffff)
    raw = zlib.compress((b'\0' + b'\xff\xff\xff\xff' * width) * height)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0))
            + chunk(b'pHYs', struct.pack('>IIB', 11811, 11811, 1)) + chunk(b'IDAT', raw) + chunk(b'IEND', b''))


def payload():
    p=json.loads(Path('tests/fixtures/modeling_png/oof.json').read_text())
    s=p['snapshot'];s['view_id']='modeling.workflow.overview';s['selection']['values']={'modeling_stage':'tuning'}
    response={'model_id':'m','trials':[{'params':{'p':1},'metrics':{'rmse':0}}]}
    data=build_visual_result_payload(s['view_id'],response,result_ref='shown',computed_at=None,params={'modeling_stage':'tuning'})['payload']['data']
    apply_report(s,data,s['view_id'],s['selection']['values'])
    p['sections']=[{'kind':x['renderer_kind'],'section_id':x['section_id']} for x in s['display']['sections']]
    return p


def package(p,version=2,mutate=None):
    from apps.api.print_schema import resolve_print_profile
    profile=resolve_print_profile(p['snapshot']['print']['profile_id']);w,h=profile['width_px'],profile['height_px']
    image=png(w,h);sha=lambda b:hashlib.sha256(b).hexdigest();ref=p['snapshot']['result']['result_ref']
    descriptors=[{'section_index':0,'unit_ids':['0:0','1:0','2:0'],'section_indices':[0,1,2]},
                 {'section_index':2,'unit_ids':['2:1','3:0','4:0'],'section_indices':[2,3,4]}]
    if version==1:descriptors=[{'section_index':0,'unit_ids':['0:0','0:1','0:2']},{'section_index':0,'unit_ids':['0:3','0:4','0:5']}]
    pages=[dict(d,index=i+1,filename=f'page-{i+1:03}.png',source_refs=[ref],role='V01',page_role='V01',width_px=w,height_px=h,size_bytes=len(image),sha256=sha(image),png_sha256=sha(image)) for i,d in enumerate(descriptors)]
    meta={'schema_version':f'pgv.page_metadata/{version}','source_payload':p,'renderer_version':'print-renderer/1','font_profile':'print-fonts-dejavu/1','page_count':2,'pages':copy.deepcopy(pages)}
    m={'schema_version':'pgv.print_manifest/1','page_set_version':f'pgv.page_set/{version}','set_id':p['request_id'],'render_version':'print-renderer/1','metadata_filename':'metadata.json','data_included':False,'profile_id':profile['id'],'width':w,'height':h,'ppi':300,'unit_count':6,'page_count':2,'pages':pages,'dependencies':[ref],'intended_size_mm':{'width':profile['width_mm'],'height':profile['height_mm']}}
    if mutate:mutate(m,meta)
    metadata=json.dumps(meta,ensure_ascii=False).encode();m['metadata']={'filename':'metadata.json','size_bytes':len(metadata),'sha256':sha(metadata)}
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z:
        for page in pages:z.writestr(page['filename'],image)
        z.writestr('metadata.json',metadata);z.writestr('manifest.json',json.dumps(m))
    return out.getvalue()


class ModelingPageSets(unittest.TestCase):
    def test_boundary_does_not_require_pytest(self):
        # Fresh interpreter: an installed developer pytest must not hide a CI dependency.
        code = '''
import importlib.abc, sys
class WithoutPytest(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in ('pytest', '_pytest'):
            raise ModuleNotFoundError("No module named 'pytest' (CI regression guard)", name=fullname)
sys.meta_path.insert(0, WithoutPytest())
from tests.unit import test_modeling_page_sets as boundary
p = boundary.payload()
result = boundary.validate_page_set(boundary.package(p), p)
assert result.manifest['page_set_version'] == 'pgv.page_set/2'
assert not any(n.split('.')[0] in ('pytest', '_pytest') for n in sys.modules)
print('Standalone unittest boundary without pytest: PASS')
'''
        result = subprocess.run([sys.executable, '-c', code], cwd=Path(__file__).resolve().parents[2],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('without pytest: PASS', result.stdout)

    def test_multi_section_flow_is_accepted_with_exact_logical_coverage(self):
        p=payload();r=validate_page_set(package(p),p)
        self.assertEqual(r.format,'zip');self.assertEqual(r.manifest['page_count'],2)
    def test_current_v1_folded_output_reproduces_report_rejection(self):
        p=payload()
        with self.assertRaisesRegex(PageSetInvalid,'section coverage'):validate_page_set(package(p,1),p)
    def test_coverage_cannot_be_forged_or_downgraded(self):
        mutations=[lambda m,j:m['pages'][0].update(section_indices=[0,1]),
          lambda m,j:m['pages'][1].update(section_indices=[2,3,9]),
          lambda m,j:m['pages'][1].update(unit_ids=['2:1','3:0','3:0']),
          lambda m,j:m['pages'][1].update(unit_ids=['2:2','3:0','4:0']),
          lambda m,j:j['pages'][0].update(section_indices=[0]),
          lambda m,j:m.update(page_set_version='pgv.page_set/99')]
        for mutation in mutations:
            with self.subTest(mutation=mutation),self.assertRaises(PageSetInvalid):validate_page_set(package(payload(),mutate=mutation),payload())
    def test_new_protocol_is_not_allowed_for_unrelated_layout(self):
        p=payload();p['snapshot']['display'].pop('presentation_version')
        with self.assertRaises(PageSetInvalid):validate_page_set(package(p),p)
