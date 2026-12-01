# tests/api/test_svis03_timeseries_api.py
"""SVIS-03 -- HTTP-контракт GET /v1/session/dataset/timeseries с честной
временной геометрией (аддитивные поля TimeSeriesResponse).

Фиксируется:
  1. Роуты не затронуты: путь/метод/параметры прежние; прежние статусы
     ошибок (404/422) и прежние поля ответа байт-семантически сохранены.
  2. Ответ несёт лестницу counts, time_kind, render_mode, gaps и точки
     с t (epoch-ms UTC) -- аддитивно к прежней форме.
  3. PGV-03 freeze-мост не нарушен: notify_visual_result на
     upload.chart.series проходит с расширенным payload (points c t),
     адаптер _timeseries_data переносит points как раньше.
"""

from __future__ import annotations

import io
import sys
import unittest
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


class _TimeseriesHttpBase(unittest.TestCase):
    """Общая фикстура: TestClient + memory session store."""

    def setUp(self) -> None:
        from fastapi.testclient import TestClient

        from apps.api.main import app
        from apps.api.session_store import reset_session_store_for_testing

        reset_session_store_for_testing()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        from apps.api.session_store import reset_session_store_for_testing

        reset_session_store_for_testing()

    def _upload_df(self, df: pd.DataFrame) -> None:
        buf = io.BytesIO()
        df.to_csv(buf, index=False)
        buf.seek(0)
        resp = self.client.post(
            "/v1/internal/upload", files={"file": ("data.csv", buf, "text/csv")}
        )
        assert resp.status_code == 200, resp.text

    def _get(self, column: str = "price", date_column: str = "date") -> dict:
        resp = self.client.get(
            "/v1/session/dataset/timeseries",
            params={"column": column, "date_column": date_column},
        )
        assert resp.status_code == 200, resp.text
        return resp.json()


class AdditiveFieldsContract(_TimeseriesHttpBase):
    def test_additive_fields_present(self):
        self._upload_df(
            pd.DataFrame(
                {
                    "date": pd.date_range("2020-01-01", periods=20, freq="D").astype(str),
                    "price": range(20),
                }
            )
        )
        body = self._get()
        # прежние поля сохранены
        self.assertEqual(len(body["points"]), 20)
        self.assertFalse(body["sampled"])
        self.assertFalse(body["was_resorted"])
        # аддитивные SVIS-03 поля
        self.assertEqual(body["input_count"], 20)
        self.assertEqual(body["valid_count"], 20)
        self.assertEqual(body["displayed_count"], 20)
        self.assertEqual(body["excluded_bad_date"], 0)
        self.assertEqual(body["excluded_missing_value"], 0)
        self.assertEqual(body["excluded_non_finite_value"], 0)
        self.assertEqual(body["time_kind"], "date_only")
        self.assertEqual(body["render_mode"], "line")
        self.assertEqual(body["duplicate_date_count"], 0)
        self.assertEqual(body["gaps"], [])
        self.assertIsNone(body["lttb_kept_count"])
        self.assertEqual(body["forced_extra_count"], 0)

    def test_points_carry_numeric_time(self):
        self._upload_df(
            pd.DataFrame(
                {
                    "date": ["2020-01-01", "2020-01-02", "2020-01-03"],
                    "price": [1.0, 2.0, 3.0],
                }
            )
        )
        body = self._get()
        point = body["points"][0]
        self.assertEqual(point["x"], "2020-01-01T00:00:00")
        self.assertIsInstance(point["t"], int)
        # 2020-01-01T00:00:00 UTC == 1577836800000
        self.assertEqual(point["t"], 1577836800000)

    def test_duplicates_render_scatter_via_http(self):
        self._upload_df(
            pd.DataFrame(
                {
                    "date": ["2020-01-01", "2020-01-01", "2020-01-02", "2020-01-02"],
                    "price": [1.0, 100.0, 2.0, 200.0],
                }
            )
        )
        body = self._get()
        self.assertEqual(body["render_mode"], "scatter")
        self.assertEqual(body["duplicate_date_count"], 2)
        self.assertEqual(body["duplicate_row_count"], 4)
        self.assertEqual(len(body["points"]), 4)
        # среднее не вычислялось
        self.assertEqual(sorted(p["y"] for p in body["points"]), [1.0, 2.0, 100.0, 200.0])

    def test_gaps_reported_via_http(self):
        dates = pd.date_range("2020-01-01", periods=30, freq="D").delete(15).astype(str)
        self._upload_df(pd.DataFrame({"date": dates, "price": range(29)}))
        body = self._get()
        self.assertEqual(len(body["gaps"]), 1)
        self.assertEqual(body["gaps"][0]["prev_x"], "2020-01-15T00:00:00")
        self.assertEqual(body["gaps"][0]["next_x"], "2020-01-17T00:00:00")
        self.assertIn("1.5", body["gap_rule"])

    def test_route_semantics_unchanged_error_statuses(self):
        self._upload_df(
            pd.DataFrame(
                {
                    "date": pd.date_range("2020-01-01", periods=5).astype(str),
                    "price": range(5),
                    "label": ["a", "b", "c", "d", "e"],
                }
            )
        )
        cases = [
            ({"column": "missing", "date_column": "date"}, 404),
            ({"column": "price", "date_column": "missing"}, 404),
            ({"column": "label", "date_column": "date"}, 422),
        ]
        for params, expected in cases:
            resp = self.client.get("/v1/session/dataset/timeseries", params=params)
            self.assertEqual(resp.status_code, expected, params)

    def test_year_only_time_kind_via_http(self):
        self._upload_df(
            pd.DataFrame(
                {"Year": list(range(1994, 2024)), "price": [float(i) for i in range(30)]}
            )
        )
        body = self._get(column="price", date_column="Year")
        self.assertEqual(body["time_kind"], "year_only")
        self.assertNotEqual(body["points"][0]["t"] // 10**9, 0)  # не 1970


class FreezeBridgeParity(_TimeseriesHttpBase):
    def test_timeseries_data_adapter_consumes_new_payload(self):
        from apps.api.visual_producers import _timeseries_data

        response = {
            "column": "price",
            "date_column": "date",
            "points": [
                {"x": "2020-01-01T00:00:00", "t": 1577836800000, "y": 1.0},
                {"x": "2020-01-02T00:00:00", "t": 1577923200000, "y": 2.0},
            ],
            "sampled": False,
            "sampling_method": None,
            "original_count": 2,
            "was_resorted": False,
            "input_count": 2,
            "valid_count": 2,
            "excluded_bad_date": 0,
            "excluded_missing_value": 0,
            "excluded_non_finite_value": 0,
            "time_kind": "date_only",
            "duplicate_date_count": 0,
            "duplicate_row_count": 0,
            "render_mode": "line",
            "gaps": [],
            "gap_rule": None,
            "median_interval_days": 1.0,
            "displayed_count": 2,
            "lttb_kept_count": None,
            "forced_extra_count": 0,
        }
        data = _timeseries_data(response)
        # адаптер переносит points целиком (включая новые поля t) -- frozen
        # payload остаётся подлинными наблюдениями без потери геометрии
        self.assertEqual(data["series"], response["points"])
        self.assertEqual(data["was_resorted"], False)
        self.assertEqual(data["column"], "price")

    def test_route_with_promotion_freeze_succeeds(self):
        # PGV-03: notify_visual_result -- best-effort мост на upload.chart.series;
        # расширенный payload не должен ломать маршрут (200 + прежние поля)
        self._upload_df(
            pd.DataFrame(
                {
                    "date": pd.date_range("2020-01-01", periods=10, freq="D").astype(str),
                    "price": range(10),
                }
            )
        )
        body = self._get()
        self.assertEqual(body["points"][0]["x"], "2020-01-01T00:00:00")
        self.assertIn("t", body["points"][0])


if __name__ == "__main__":
    unittest.main()
