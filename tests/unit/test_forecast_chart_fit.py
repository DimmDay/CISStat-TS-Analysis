import unittest
from apps.api.print_presenter import prepare_shared_snapshot
from apps.api.visual_exports import build_print_identity

class ForecastChartFit(unittest.TestCase):
 def test_new_snapshot_uses_frozen_chart_facts_without_changing_source(self):
  from copy import deepcopy
  data={"history":{"labels":["a"],"values":[0]},"points":[{"date":"b","value":0,"ci_lower":None,"ci_upper":None}],"horizon":1,"ci_method":"none"}
  snapshot={"view_id":"forecasting.forecast.chart","print":{},"display":{"sections":[{"renderer_kind":"recharts_svg"}]}}
  before=deepcopy((snapshot,data))
  result=prepare_shared_snapshot(snapshot,data)
  self.assertEqual(result["display"]["sections"][0]["shared_chart"],{"kind":"forecast/1","data":data})
  self.assertEqual((snapshot,data),before)
 def test_identity_revision_is_scoped_to_forecast_chart(self):
  def identity(view):return build_print_identity(view_id=view,result_ref="r",result_digest="d",screen_svg_sha256="s",profile_id="a4-landscape",selection={},renderer_env_digest="e")
  self.assertNotEqual(identity("forecasting.forecast.chart")["builder_version"],"visual_exports/10")
  self.assertEqual(identity("modeling.backtest.oof")["builder_version"],"visual_exports/10")
