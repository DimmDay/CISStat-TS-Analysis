"""Frozen-source tests: no session, database, network or scientific recomputation."""
import copy
import json
import unittest
from pathlib import Path

from apps.api.print_presenter import SHARED_PRINT_VERSION, prepare_shared_snapshot
from apps.api.print_render_payload import build_render_payload, section_content_from_visual_result


ROOT = Path(__file__).resolve().parents[2]


def snapshot(kind="recharts_svg"):
    value = json.loads((ROOT / "tests/fixtures/pgv_png_ssr/upload.chart.series.json").read_text(encoding="utf-8"))["snapshot"]
    value["display"]["sections"] = [{
        "section_id": "source:0", "renderer_kind": kind, "title": "Сохранённый источник",
        "axes": [{"name": "Дата источника", "units": {"value": None, "reason": "not_applicable"}, "scale": "time", "limits": None}],
        "legend_ordering": ["Факт", "Прогноз"], "units": [{"value": "кг", "reason": None}],
        "table_headings": {"row": ["Устаревший"], "column": ["заголовок"]},
        "heatmap_scale": {"domain": [-1, 1], "units": {"value": None, "reason": "dimensionless"}},
        "screen_svg": '<svg xmlns="http://www.w3.org/2000/svg" width="926" height="354"><path d="M0 10L50 20"/></svg>',
    }]
    return value


def wire(value, data):
    return build_render_payload(value, section_content_from_visual_result(value, {"payload": {"data": data}}), request_id="svis10-test")


class SharedPrintBridgeTests(unittest.TestCase):
    def test_explicit_version_and_notice_do_not_mutate_historical_input(self):
        old = snapshot(); before = copy.deepcopy(old)
        new = prepare_shared_snapshot(old, {})
        self.assertEqual(old, before)
        self.assertEqual(new["print"]["presenter_version"], SHARED_PRINT_VERSION)
        self.assertEqual(new["platform_notice"]["version"], "platform_notice/1")
        self.assertNotIn("platform_notice", old)

    def test_wire_carries_exact_section_axes_legend_and_units(self):
        new = prepare_shared_snapshot(snapshot(), {})
        result = wire(new, {})
        self.assertEqual(result["schema_version"], "pgv.render_payload/2")
        spec = result["sections"][0]["spec"]
        for key in ("axes", "legend_ordering", "units", "title"):
            self.assertEqual(spec[key], new["display"]["sections"][0][key])

    def test_legacy_wire_remains_v1_without_retroactive_notice(self):
        old = snapshot(); before = copy.deepcopy(old)
        result = wire(old, {})
        self.assertEqual(result["schema_version"], "pgv.render_payload/1")
        self.assertNotIn("spec", result["sections"][0])
        self.assertEqual(old, before)

    def test_real_column_ids_override_incompatible_static_headings(self):
        data = {"columns": ["date", "value", "factor", "country"], "rows": [["2020", 12, None, "A"]]}
        new = prepare_shared_snapshot(snapshot("html_table"), data)
        result = wire(new, data)["sections"][0]
        self.assertEqual([x["id"] for x in result["shared_table"]["columns"]], data["columns"])
        self.assertEqual(result["shared_table"]["rows"][0]["value"], 12)
        self.assertIsNone(result["shared_table"]["rows"][0]["factor"])

    def test_square_matrix_table_preserves_row_labels_and_all_columns(self):
        data = {"columns": ["a", "b"], "matrix": [[1, None], [-0.2, 1]]}
        new = prepare_shared_snapshot(snapshot("html_table"), data)
        table = wire(new, {})["sections"][0]["shared_table"]
        self.assertEqual([c["id"] for c in table["columns"]], ["__row_label", "a", "b"])
        self.assertEqual(table["rows"], [{"__row_label": "a", "a": 1, "b": None}, {"__row_label": "b", "a": -0.2, "b": 1}])

    def test_table_refuses_ragged_rows_instead_of_mislabeling_values(self):
        with self.assertRaises(ValueError):
            prepare_shared_snapshot(snapshot("html_table"), {"columns": ["a", "b"], "rows": [[1, 2, 3]]})

    def test_one_column_and_explicit_units_precision_are_preserved(self):
        column = {"id": "value", "label": "Масса", "type": "number", "units": {"value": "кг", "reason": None}, "precision": 3, "na_reason": "не измерено"}
        new = prepare_shared_snapshot(snapshot("html_table"), {"columns": ["value"], "column_specs": [column], "rows": [{"value": 0.0008}, {"value": None}]})
        section = wire(new, {})["sections"][0]
        self.assertEqual(section["shared_table"]["columns"][0], column)
        self.assertEqual(section["shared_table"]["rows"][0]["value"], 0.0008)

    def test_frozen_signed_scale_is_not_replaced_by_observed_extrema(self):
        scale = {"domain": [-1, 1], "center": 0, "palette": "diverging", "null_policy": "distinct", "units": {"value": None, "reason": "dimensionless"}}
        data = {"row_headings": ["A"], "column_headings": ["B", "C", "D"], "cells": [[-0.2, 0, None]], "heatmap_scale": scale}
        new = prepare_shared_snapshot(snapshot("html_heatmap"), data)
        result = wire(new, data)["sections"][0]["shared_heatmap"]
        self.assertEqual(result["descriptor"]["domain"], [-1, 1])
        self.assertEqual(result["descriptor"]["center"], 0)
        self.assertEqual(result["matrix"]["values"], data["cells"])

    def test_new_shared_chart_carries_exact_producer_points_gaps_and_units(self):
        response = {"column": "mass", "date_column": "date", "points": [{"x": "2020-01-01", "t": 1577836800000, "y": -3}], "gaps": [], "units": {"value": "кг", "reason": None}, "original_count": 1, "sampled": False, "sampling_method": None, "was_resorted": False}
        new = prepare_shared_snapshot(snapshot(), {"shared_chart": {"kind": "timeseries", "data": response}})
        self.assertEqual(wire(new, {})["sections"][0]["shared_chart"]["data"], response)

    def test_selected_spearman_comes_from_the_same_frozen_response(self):
        from apps.api.visual_producers import ADAPTER_SPECS
        data = ADAPTER_SPECS["eda.feature_select.matrix"].extract({"correlation_matrix": [{"row": "A", "column": "B", "pearson": -0.2, "spearman": 0.6}]})
        value = snapshot("html_heatmap"); value["view_id"] = "eda.feature_select.matrix"
        value["selection"] = {"values": {"method": "spearman"}}
        new = prepare_shared_snapshot(value, data)
        model = wire(new, {})["sections"][0]["shared_heatmap"]
        self.assertEqual(model["matrix"]["values"][0][1], 0.6)
        self.assertIn("Spearman", new["display"]["sections"][0]["caption"])

    def test_legacy_pearson_only_fact_cannot_fake_selected_spearman(self):
        value = snapshot("html_heatmap"); value["view_id"] = "eda.feature_select.matrix"
        value["selection"] = {"values": {"method": "spearman"}}
        with self.assertRaises(ValueError):
            prepare_shared_snapshot(value, {"row_headings": ["A"], "column_headings": ["A"], "cells": [[0.2]], "heatmap_scale": {"domain": [-1, 1]}})

    def test_vm_acceptance_distinguishes_legacy_and_complete_shared_wire(self):
        from scripts.pgv13accept.verify_vm import supported_frozen_wire
        self.assertTrue(supported_frozen_wire({"schema_version":"pgv.render_payload/1"}))
        self.assertFalse(supported_frozen_wire({"schema_version":"pgv.render_payload/2"}))
        value = wire(prepare_shared_snapshot(snapshot(), {}), {})
        self.assertTrue(supported_frozen_wire(value))
        value["snapshot"]["platform_notice"]["text"] = "подмена"
        self.assertFalse(supported_frozen_wire(value))

    def test_header_on_new_passport_is_separate_from_scientific_sections(self):
        from apps.api.passport_documents import build_passport_print_snapshot
        record = {"snapshot_ref": "rs-source", "content_status": "present", "passport": {"basic_stats": {"n": 2}}, "stage": "start"}
        new = build_passport_print_snapshot("run", [record], mode="single", profile_id="a4-portrait", render_requested_at="2026-12-02T09:00:00Z")
        self.assertEqual(new["print"]["presenter_version"], SHARED_PRINT_VERSION)
        self.assertEqual(len(new["display"]["sections"]), 1)


if __name__ == "__main__":
    unittest.main()
