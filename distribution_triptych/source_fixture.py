"""Real multipart source → exact response → immutable print fixture."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from tests.api.test_distribution_triptych import DistributionTriptychTests
from apps.api.print_render_payload import build_render_payload,section_content_from_visual_result

def make(content=None, *, retail=False):
    case=DistributionTriptychTests('runTest');case.setUp()
    try:
        column = 'revenue' if retail else 'value'
        if retail:
            name='demo_retail_revenue.csv'
            r=case.client.post('/v1/internal/upload',data={'demo_id':'retail_revenue','demo_version':'1'},files={'file':(name,(ROOT/'tests/fixtures/svis11_1'/name).read_bytes(),'text/csv')})
        else:
            r=case.upload(demo=content is None,content=content)
        assert r.status_code==200,r.text
        response=case.client.get('/v1/session/dataset/distribution',params={'column':column})
        assert response.status_code==200,response.text
        initial = response
        # Acceptance regression: selecting structure changes calculation
        # context while these distribution arrays remain byte-for-byte equal.
        # A fresh response must export instead of aliasing the first artifact.
        for path, body in [('target-column', {'column': column}),
                           ('date-column', {'column': 'date', 'confirmed': True})]:
            selected = case.client.post('/v1/session/' + path, json=body)
            assert selected.status_code == 200, selected.text
        response=case.client.get('/v1/session/dataset/distribution',params={'column':column})
        assert response.status_code==200,response.text
        assert response.json() == initial.json()
        assert response.headers['X-Visual-Context-Id'] != initial.headers['X-Visual-Context-Id']
        assert response.headers['X-Visual-Result-Ref'] != initial.headers['X-Visual-Result-Ref']
        a,result=case.source()
        assert response.headers['X-Visual-Result-Ref']==a.refs['result_ref']
        exported=case.export(a.refs['result_ref'],
            expected_context_id=response.headers['X-Visual-Context-Id'],
            expected_data_revision=int(response.headers['X-Visual-Data-Revision']),
            selection={'selected_column':column,'composition':'distribution-triptych/1'})
        assert exported.status_code==202,exported.text
        snap=case.snapshot(exported)
        wire=build_render_payload(snap,section_content_from_visual_result(snap,result),request_id='distribution-triptych-source')
        assert wire['sections'][0]['shared_chart']['data']==response.json()
        return wire
    finally:case.tearDown()

if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    cases={'demo':None,'constant':b'date,value\n2020-01-01,3\n2020-01-02,3\n2020-01-03,3\n'}
    for name,content in cases.items():(out/(name+'.json')).write_text(json.dumps(make(content),ensure_ascii=False,allow_nan=False),encoding='utf-8')

    (out/'retail.json').write_text(json.dumps(make(retail=True),ensure_ascii=False,allow_nan=False),encoding='utf-8')
