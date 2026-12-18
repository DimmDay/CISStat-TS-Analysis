"""Probe v2 extraction: attribute bands to sheets, find per-page paint cutoff."""
import io,sys,re
from pypdf import PdfReader
data=open(sys.argv[1],'rb').read()
reader=PdfReader(io.BytesIO(data))
print(f'{sys.argv[1]}: pages={len(reader.pages)} mediabox={reader.pages[0].mediabox}')
for i,page in enumerate(reader.pages):
    t=(page.extract_text() or '').replace('\n',' ')
    # S<sheet>-Y<printpx>
    found=re.findall(r'S(\d+)-Y(\d+)',t)
    per={}
    for s,y in found: per.setdefault(s,[]).append(int(y))
    summary={s:(min(ys),max(ys),len(ys)) for s,ys in per.items()}
    print(f'page{i+1}: {summary} len={len(t)}')
