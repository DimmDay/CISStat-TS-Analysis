"""Disposable real HTTP source → immutable result → immutable print input."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from tests.api.test_svis11_1_source_acceptance import SourceAcceptanceTests,VIEW


def make():
    case=SourceAcceptanceTests('runTest');case.setUp()
    try:
        response=case.upload();assert response.status_code==200,response.text
        chart=case.chart();ref=chart.headers['X-Visual-Result-Ref']
        artifact,result=case.artifact(ref)
        response=case.client.post(f'/v1/documentation/runs/{case.session().run_id}/visuals',json={
            'view_id':VIEW,'result_ref':ref,'date_column':'date','selection':{'selected_column':'value'},
            # Required source binding. Shared print renders the actual frozen
            # points, not this transport SVG (checked in the native probe).
            'screen_svg':'<svg xmlns="http://www.w3.org/2000/svg" width="926" height="354"><path d="M0 10L50 20"/></svg>'})
        assert response.status_code==202,response.text
        from apps.api.artifact_store import get_artifact_object_store,get_artifact_registry
        a=get_artifact_registry().get_artifact(response.json()['snapshot_artifact_id'])
        snap=json.loads(get_artifact_object_store().read_bytes(a.storage_key))
        from apps.api.print_render_payload import build_render_payload,section_content_from_visual_result
        return build_render_payload(snap,section_content_from_visual_result(snap,result),request_id='svis11-1-real-source')
    finally:case.tearDown()

if __name__=='__main__':
    target=Path(sys.argv[1]);target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(make(),ensure_ascii=False,allow_nan=False),encoding='utf-8')
    print('HTTP source print fixture saved')
