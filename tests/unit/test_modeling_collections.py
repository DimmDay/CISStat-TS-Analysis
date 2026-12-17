"""Synthetic boundary tests; no Chromium/layout claim, no pytest imports."""
import copy,hashlib,io,json,unittest,zipfile
from tests.unit.test_modeling_page_sets import payload,png
from apps.api.modeling_collections import validate_collection,CollectionInvalid


def collection_payload(fmt='png'):
    p=payload();p['snapshot']['print']['collection_version']='pgv.modeling_collection/1';p['snapshot']['print']['output_format']=fmt
    p['options'].update(modeling_collection='pgv.modeling_collection/1',output_format=fmt)
    return p


def package(p,fmt='png',count=21,mutate=None):
    from apps.api.print_schema import resolve_print_profile
    g=resolve_print_profile(p['snapshot']['print']['profile_id']);w,h=g['width_px'],g['height_px']
    pages=[];volumes=[];files=[];ordinals={};image=png(w,h)
    for i in range(count):
        section=min(i,len(p['sections'])-1);ordinal=ordinals.get(section,0);ordinals[section]=ordinal+1
        pages.append(dict(index=i+1,volume_index=i//20+1,volume_page=i%20+1,section_index=section,
            section_indices=[section],unit_ids=[f'{section}:{ordinal}'],source_refs=[p['snapshot']['result']['result_ref']],role='V01'))
    # Independent semantic cell coverage, including the final frozen row.
    for section,spec in enumerate(p['snapshot']['display']['sections']):
        table=spec.get('shared_table') or {}
        ids=[json.dumps([section,row,col['id']],separators=(',',':'),ensure_ascii=False)
             for row in range(len(table.get('rows',[]))) for col in table.get('columns',[])]
        target=next(page for page in pages if section in page['section_indices'])
        target['cell_ids']=ids
    for page in pages:page.setdefault('cell_ids',[])
    for start in range(0,count,20):
        idx=start//20+1;end=min(start+20,count);members=[]
        if fmt=='pdf':
            from reportlab.pdfgen.canvas import Canvas
            b=io.BytesIO();c=Canvas(b,pagesize=(g['width_mm']*72/25.4,g['height_mm']*72/25.4),invariant=True)
            for i in range(start,end):c.drawString(20,40,f'Frozen page {i+1}');c.showPage()
            c.save();parts=[(f'volume-{idx:03}.pdf',b.getvalue())]
        else:parts=[(f'volume-{idx:03}/page-{i-start+1:03}.png',image) for i in range(start,end)]
        for name,data in parts:
            members.append(dict(filename=name,size_bytes=len(data),sha256=hashlib.sha256(data).hexdigest()));files.append((name,data))
        volumes.append(dict(index=idx,first_page=start+1,last_page=end,page_count=end-start,files=members))
    m=dict(schema_version='pgv.modeling_collection/1',request_id=p['request_id'],output_format=fmt,
        profile_id=g['id'],width=w,height=h,ppi=300,page_count=count,volume_count=len(volumes),unit_count=count,pages=pages,volumes=volumes)
    if mutate:mutate(m,files)
    meta=json.dumps(dict(schema_version='pgv.modeling_collection_metadata/1',source_payload=p,collection=m)).encode()
    m={**m,'metadata':dict(filename='metadata.json',size_bytes=len(meta),sha256=hashlib.sha256(meta).hexdigest())}
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
        for name,data in files:z.writestr(name,data)
        z.writestr('metadata.json',meta);z.writestr('manifest.json',json.dumps(m))
    return b.getvalue()


class ModelingCollections(unittest.TestCase):
    def test_pdf_page_count_stays_exact_in_both_orientations(self):
        from apps.api.modeling_collections import validate_pdf
        from apps.api.print_schema import resolve_print_profile
        from reportlab.pdfgen.canvas import Canvas
        for profile in ('a4-portrait','a4-landscape'):
            g=resolve_print_profile(profile);b=io.BytesIO()
            c=Canvas(b,pagesize=(g['width_mm']*72/25.4,g['height_mm']*72/25.4),invariant=True)
            c.drawString(20,40,'The only physical sheet');c.showPage();c.save()
            validate_pdf(b.getvalue(),g,1)
            for count in (0,2,20):
                with self.subTest(profile=profile,count=count),self.assertRaisesRegex(CollectionInvalid,'PDF encryption/page count'):
                    validate_pdf(b.getvalue(),g,count)

    def test_cross_volume_coverage_and_pdf_download(self):
        for fmt,count in [('png',21),('pdf',5),('pdf',21)]:
            with self.subTest(fmt=fmt,count=count):
                p=collection_payload(fmt);r=validate_collection(package(p,fmt,count),p)
                self.assertEqual(r.format,'pdf' if fmt=='pdf' and count<=20 else 'zip')
                self.assertEqual(r.manifest['page_count'],count)
                self.assertTrue(r.content.startswith(b'%PDF-' if r.format=='pdf' else b'PK'))
    def test_tampering_is_rejected(self):
        mutations=[lambda m,f:m['volumes'].pop(),lambda m,f:m['volumes'][1].update(first_page=20),
          lambda m,f:m['pages'][20].update(unit_ids=['4:0']),lambda m,f:m['pages'][20].update(source_refs=['foreign']),
          lambda m,f:m.update(output_format='pdf'),lambda m,f:m.update(page_count=22),
          lambda m,f:m['volumes'][0]['files'][0].update(filename='../bad.png'),
          lambda m,f:m['volumes'][0]['files'][0].update(sha256='0'*64),
          lambda m,f:f.pop(),lambda m,f:f.reverse(),lambda m,f:m.update(volume_count=True)]
        for mutation in mutations:
            with self.subTest(mutation=mutation),self.assertRaises(CollectionInvalid):
                p=collection_payload();validate_collection(package(p,mutate=mutation),p)
    def test_requires_exact_intent_and_new_modeling_report(self):
        p=collection_payload();raw=package(p)
        for change in [lambda p:p['snapshot']['print'].pop('collection_version'),
                       lambda p:p['options'].update(output_format='pdf'),
                       lambda p:p['snapshot']['display'].pop('presentation_version')]:
            q=copy.deepcopy(p);change(q)
            with self.assertRaises(CollectionInvalid):validate_collection(raw,q)
    def test_total_cap_and_legacy_boundary(self):
        p=collection_payload()
        with self.assertRaises(CollectionInvalid):validate_collection(package(p,count=101),p)
        from apps.api.print_page_sets import validate_page_set,PageSetInvalid
        with self.assertRaises(PageSetInvalid):validate_page_set(package(p),p)
    def test_active_pdf_is_rejected(self):
        def active(m,files):
            from pypdf import PdfReader,PdfWriter
            from pypdf.generic import DictionaryObject,NameObject,TextStringObject
            r=PdfReader(io.BytesIO(files[0][1]));w=PdfWriter()
            for page in r.pages:w.add_page(page)
            # Public PDF objects work across pypdf4..7. The removed add_js
            # convenience method must not prevent this negative control.
            w.pages[0][NameObject('/AA')]=DictionaryObject({NameObject('/O'):DictionaryObject({
                NameObject('/S'):NameObject('/JavaScript'),NameObject('/JS'):TextStringObject('app.alert(1)')})})
            b=io.BytesIO();w.write(b);data=b.getvalue()
            action=PdfReader(io.BytesIO(data)).pages[0]['/AA']['/O']
            self.assertEqual(action['/S'],'/JavaScript')
            self.assertEqual(action['/JS'],'app.alert(1)')
            files[0]=(files[0][0],data)
            m['volumes'][0]['files'][0].update(size_bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
        p=collection_payload('pdf')
        with self.assertRaisesRegex(CollectionInvalid,'PDF active content'):validate_collection(package(p,'pdf',5,active),p)

    def test_missing_last_source_cell_is_rejected_even_with_contiguous_units(self):
        def missing(m,files):
            target=next(p for p in m['pages'] if p['cell_ids']);target['cell_ids'].pop()
        p=collection_payload()
        with self.assertRaises(CollectionInvalid):validate_collection(package(p,mutate=missing),p)
