"""Bounded Modeling volume/PDF boundary. No session/science reads or publication."""
from __future__ import annotations
import io,re,zipfile,json
from apps.api.print_page_sets import PageSetResult,PageSetInvalid,_json,_sha,_same,validate_png

COLLECTION_VERSION='pgv.modeling_collection/1'
MAX_PAGES=100
PAGES_PER_VOLUME=20
MAX_BYTES=50*1024*1024

class CollectionInvalid(PageSetInvalid):
    pass


def _require(ok,reason):
    if not ok:raise CollectionInvalid('renderer_bad_output: modeling_collection '+reason)


def collection_enabled(snapshot):
    return (snapshot.get('display',{}).get('presentation_version')=='pgv.modeling_report/1'
            and snapshot.get('print',{}).get('collection_version')==COLLECTION_VERSION)


def validate_pdf(data,profile,count):
    """Strict bounded reader. Reject active/attached content and wrong physical pages."""
    from pypdf import PdfReader
    from pypdf.generic import DictionaryObject,ArrayObject,IndirectObject
    _require(data.startswith(b'%PDF-') and len(data)<=MAX_BYTES,'PDF signature/size')
    reader=PdfReader(io.BytesIO(data),strict=True)
    _require(not reader.is_encrypted and len(reader.pages)==count,'PDF encryption/page count')
    banned={'/OpenAction','/AA','/JavaScript','/JS','/Launch','/RichMedia','/EmbeddedFiles',
            '/EmbeddedFile','/Filespec','/XFA','/AcroForm','/URI','/SubmitForm','/GoToR'}
    visited=set();budget=100000
    def visit(value,depth=0):
        nonlocal budget
        budget-=1;_require(budget>=0 and depth<64,'PDF object bounds')
        if isinstance(value,IndirectObject):
            key=(value.idnum,value.generation)
            if key in visited:return
            visited.add(key);visit(value.get_object(),depth+1)
        elif isinstance(value,DictionaryObject):
            _require(not banned.intersection(str(k) for k in value.keys()),'PDF active content')
            _require(str(value.get('/Type','')) not in banned and str(value.get('/S','')) not in banned,'PDF active action')
            for v in value.values():visit(v,depth+1)
        elif isinstance(value,ArrayObject):
            for v in value:visit(v,depth+1)
    visit(reader.trailer)
    for page in reader.pages:
        _require(int(page.get('/Rotate',0))%360==0 and float(page.get('/UserUnit',1))==1,'PDF page transform')
        for box in (page.mediabox,page.cropbox):
            _require(abs(float(box.left))<.5 and abs(float(box.bottom))<.5 and
                abs(float(box.width)-profile['width_mm']*72/25.4)<.75 and
                abs(float(box.height)-profile['height_mm']*72/25.4)<.75,'PDF physical geometry')


def validate_collection(raw:bytes,payload:dict)->PageSetResult:
    from apps.api.print_schema import resolve_print_profile
    from apps.api.modeling_reports import validate_report
    try:
        snap=payload['snapshot'];opts=payload['options'];fmt=opts.get('output_format')
        _require(collection_enabled(snap) and opts.get('modeling_collection')==COLLECTION_VERSION
                 and opts.get('page_set') is True and fmt in ('png','pdf') and snap['print'].get('output_format','png')==fmt,'intent')
        expected=validate_report(snap)
        _require(payload['schema_version']=='pgv.render_payload/2' and
                 [s['kind'] for s in payload['sections']]==expected and
                 [s['section_id'] for s in payload['sections']]==[s['section_id'] for s in snap['display']['sections']],'composition')
        g=resolve_print_profile(snap['print']['profile_id']);_require(g is not None,'profile')
        _require(isinstance(raw,bytes) and len(raw)<=MAX_BYTES,'archive size')
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            entries=z.infolist();names=[e.filename for e in entries]
            _require(3<=len(names)<=MAX_PAGES+2 and len(names)==len(set(names)),'members')
            _require(all(not e.flag_bits&1 and e.compress_type in (0,8) and e.file_size<=MAX_BYTES for e in entries)
                     and sum(e.file_size for e in entries)<=MAX_BYTES,'expanded bytes/encoding')
            _require(all(re.fullmatch(r'volume-\d{3}(?:/page-\d{3}\.png|\.pdf)|metadata\.json|manifest\.json',n) for n in names),'paths')
            m=_json(z.read('manifest.json'));meta_bytes=z.read('metadata.json');meta=_json(meta_bytes)
            _require(m['schema_version']==COLLECTION_VERSION and m['request_id']==payload['request_id']
                     and m['output_format']==fmt and m['profile_id']==g['id'] and
                     type(m['width']) is int and m['width']==g['width_px'] and
                     type(m['height']) is int and m['height']==g['height_px'] and m['ppi']==300,'binding')
            count=m['page_count'];nvol=m['volume_count']
            _require(type(count) is int and 1<=count<=MAX_PAGES and type(nvol) is int and
                     nvol==(count+19)//20 and len(m['volumes'])==nvol and len(m['pages'])==count,'counts')
            _require(fmt=='pdf' or count>20,'PNG collection requires multiple volumes')
            _require(m['metadata']==dict(filename='metadata.json',size_bytes=len(meta_bytes),sha256=_sha(meta_bytes)),'metadata hash')
            _require(meta['schema_version']=='pgv.modeling_collection_metadata/1' and _same(meta['source_payload'],payload)
                     and _same(meta['collection'],{k:v for k,v in m.items() if k!='metadata'}),'metadata binding')
            expected_cells={json.dumps([section,row,col['id']],ensure_ascii=False,separators=(',',':'))
                for section,spec in enumerate(snap['display']['sections'])
                for row in range(len((spec.get('shared_table') or {}).get('rows',[])))
                for col in (spec.get('shared_table') or {}).get('columns',[])}
            cells=set();units=[];covered=[];refs=[snap['result']['result_ref']]
            for i,page in enumerate(m['pages']):
                _require(all(type(page[k]) is int for k in ('index','volume_index','volume_page','section_index')) and
                         page['index']==i+1 and page['volume_index']==i//20+1 and page['volume_page']==i%20+1,'page order')
                ids=page['unit_ids'];ss=page['section_indices']
                _require(isinstance(ids,list) and bool(ids) and all(isinstance(u,str) and re.fullmatch(r'(0|[1-9]\d*):(0|[1-9]\d*)',u) for u in ids),'units')
                logical=[int(u.split(':')[0]) for u in ids]
                _require(isinstance(ss,list) and all(type(k) is int and 0<=k<len(expected) for k in ss) and
                         ss==sorted(set(logical)) and logical==sorted(logical) and page['section_index']==ss[0],'section membership')
                _require(page['source_refs']==refs and page['role']=='V01','source identity')
                pc=page.get('cell_ids')
                _require(isinstance(pc,list) and all(isinstance(c,str) and c in expected_cells and json.loads(c)[0] in ss for c in pc),'source cell identity')
                cells.update(pc)
                covered.extend(ss);units.extend(ids)
            _require(cells==expected_cells,'source cell coverage')
            _require(covered==sorted(covered) and set(covered)==set(range(len(expected))),'section coverage')
            _require(type(m['unit_count']) is int and m['unit_count']==len(units)==len(set(units)),'unit coverage')
            for section in range(len(expected)):
                ids=[int(u.split(':')[1]) for u in units if u.startswith(str(section)+':')]
                _require(ids==list(range(len(ids))),'unit order/gaps')
            expected_names=[];single=None
            for i,vol in enumerate(m['volumes']):
                start=i*20+1;end=min(start+19,count);vc=end-start+1
                _require(all(type(vol[k]) is int for k in ('index','first_page','last_page','page_count')) and
                         (vol['index'],vol['first_page'],vol['last_page'],vol['page_count'])==(i+1,start,end,vc),'volume ranges')
                files=vol['files'];vn=i+1
                required=[f'volume-{vn:03}.pdf'] if fmt=='pdf' else [f'volume-{vn:03}/page-{j+1:03}.png' for j in range(vc)]
                _require([f['filename'] for f in files]==required,'volume files')
                for f in files:
                    name=f['filename'];expected_names.append(name);data=z.read(name)
                    _require(type(f['size_bytes']) is int and len(data)==f['size_bytes'] and _sha(data)==f['sha256'],'file hash')
                    if fmt=='pdf':validate_pdf(data,g,vc);single=data
                    else:validate_png(data,g['width_px'],g['height_px'])
            _require(names==expected_names+['metadata.json','manifest.json'],'archive order/exact files')
            return PageSetResult('pdf' if fmt=='pdf' and nvol==1 else 'zip',single if fmt=='pdf' and nvol==1 else raw,meta_bytes,m)
    except CollectionInvalid:raise
    except Exception as exc:raise CollectionInvalid('renderer_bad_output: invalid modeling_collection '+type(exc).__name__) from None
