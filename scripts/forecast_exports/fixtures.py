"""Real seven-view HTTP -> print payload corpus, isolated synthetic data only."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from tests.api import test_forecast_exports as cases
from apps.api.print_render_payload import build_print_render_payload_from_basis

def main(target):
 target.mkdir(parents=True,exist_ok=True)
 for view in cases.RESPONSES:
  for profile in cases.PROFILES:
   test=cases.ForecastExports();test.setUp()
   try:
    body=test.prepare(view,profile)
    if view == 'forecasting.forecast.chart':
     # ForecastChart's actual screen aspect (468px), not the old flat OOF stub.
     body['screen_svg']='<svg xmlns="http://www.w3.org/2000/svg" width="926" height="468" viewBox="0 0 926 468"><path d="M20 430 L900 20" stroke="#2563EB" fill="none"/></svg>'
    response=test.post(body)
    if response.status_code!=202:raise ValueError(response.text)
    reply=response.json();snapshot=test.payload(reply['snapshot_artifact_id']);result=test.payload(reply['result_artifact_id'])
    payload=build_print_render_payload_from_basis({'snapshot':snapshot,'visual_result':result},request_id='forecast-'+view+'-'+profile)
    (target/(view+'-'+profile+'.json')).write_text(json.dumps(payload,ensure_ascii=False),encoding='utf8')
   finally:test.tearDown()
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
