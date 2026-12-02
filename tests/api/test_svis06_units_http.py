# tests/api/test_svis06_units_http.py
"""SVIS-06 -- HTTP-аддитивность единиц/фактов на ответах остановок
«Валидация» и «Предобработка» (upgrade_science_visual.md §6 SVIS-06).

Фиксируется:
1. Конверты остановок Предобработки (variance/smoothing/stationarity/
   spectral/scaling/feature_generation/decomposition) несут `units`
   из ДОВЕРЕННОГО слоя SVIS-02 (XOR {value}|{reason}); без декларации
   -- честное {"value": None, "reason": "unknown"}; единицы НЕ
   выводятся из значений колонки.
2. variance/scaling несут `transformed_units` из ФАКТИЧЕСКОГО метода
   профиля (не наследуют исходные единицы); spectral/smoothing несут
   `frequency_units`/`period_units` из фактического frequency-алиаса/
   порядка строк.
3. Ответы графиков остановки «Выбросы» (line/histogram/density/
   boxplot) несут `units` исходной величины (границы метода -- в
   единицах исходной величины, как и прежде).
4. Роуты не затронуты: пути/методы/параметры/прежние статусы ошибок
   сохранены; новые поля аддитивны (старые клиенты читают прежние).
5. Producer-мост: envelope с новыми полями проходит freeze-гейт
   (visual_exports), печатная сторона получает self-describing срез.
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


class _PreprocessingHttpBase(unittest.TestCase):
    """Общая фикстура: TestClient + memory session store (паттерн SVIS-05)."""

    def setUp(self) -> None:
        from fastapi.testclient import TestClient

        from apps.api.main import app
        from apps.api.session_store import reset_session_store_for_testing

        reset_session_store_for_testing()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        from apps.api.session_store import reset_session_store_for_testing

        reset_session_store_for_testing()

    def _upload_df(self, df: pd.DataFrame, filename: str = "data.csv") -> None:
        buf = io.BytesIO()
        df.to_csv(buf, index=False)
        buf.seek(0)
        resp = self.client.post(
            "/v1/internal/upload", files={"file": (filename, buf, "text/csv")}
        )
        assert resp.status_code == 200, resp.text

    def _declare_units(self, column: str, units: str) -> None:
        from apps.api.scientific_dataset_meta import set_column_meta
        from apps.api.session_store import SESSION_COOKIE_NAME, get_session_store

        session_id = self.client.cookies[SESSION_COOKIE_NAME]
        store = get_session_store()
        session = store.get_or_create(session_id)
        set_column_meta(session, column=column, units=units, actor="svis06-test")
        store.save(session)

    @staticmethod
    def _df(rows: int = 60) -> pd.DataFrame:
        import numpy as np

        rng = np.random.default_rng(20261202)
        return pd.DataFrame(
            {
                "date": pd.date_range("2020-01-01", periods=rows, freq="D").astype(str),
                "price": list(np.round(rng.uniform(10.0, 200.0, rows), 3)),
            }
        )


class VarianceEnvelopeUnits(_PreprocessingHttpBase):
    def test_units_honest_unknown_by_default(self):
        self._upload_df(self._df())
        body = self.client.get(
            "/v1/session/dataset/preprocessing/variance-profile",
            params={"column": "price"},
        ).json()
        self.assertEqual(body["units"], {"value": None, "reason": "unknown"})
        # transformed_units -- из фактического метода профиля
        selected = body["profile"].get("selected_method")
        if selected is None:
            self.assertIsNone(body["transformed_units"])
        else:
            self.assertEqual(
                body["transformed_units"],
                {"value": None, "reason": "not_applicable"},
            )

    def test_units_from_trusted_layer_and_transform_denial(self):
        self._upload_df(self._df())
        self._declare_units("price", "млн руб.")
        body = self.client.get(
            "/v1/session/dataset/preprocessing/variance-profile",
            params={"column": "price"},
        ).json()
        self.assertEqual(body["units"], {"value": "млн руб.", "reason": None})
        self.assertIsNotNone(body["profile"].get("selected_method"))
        self.assertEqual(
            body["transformed_units"],
            {"value": None, "reason": "not_applicable"},
        )


class SmoothingEnvelopeUnits(_PreprocessingHttpBase):
    def test_units_and_frequency_facts(self):
        self._upload_df(self._df())
        self._declare_units("price", "млн руб.")
        body = self.client.get(
            "/v1/session/dataset/preprocessing/smoothing-profile",
            params={"column": "price"},
        ).json()
        self.assertEqual(body["units"], {"value": "млн руб.", "reason": None})
        # Дневная сетка дат -> частота алиас "D"; сглаживание сохраняет
        # исходные единицы (отдельная transformed_units не вводится).
        profile = body["profile"]
        if profile.get("frequency") in ("D", None):
            expected_frequency = (
                {"value": "цикл/день", "reason": None}
                if profile.get("frequency") == "D"
                else {"value": "цикл/наблюдение", "reason": None}
                if profile.get("order_source") == "row_order"
                else {"value": None, "reason": "unknown"}
            )
            self.assertEqual(body["frequency_units"], expected_frequency)


class StationarityEnvelopeUnits(_PreprocessingHttpBase):
    def test_units_from_trusted_layer(self):
        self._upload_df(self._df())
        self._declare_units("price", "млн руб.")
        body = self.client.get(
            "/v1/session/dataset/preprocessing/stationarity-profile",
            params={"column": "price"},
        ).json()
        self.assertEqual(body["units"], {"value": "млн руб.", "reason": None})

    def test_units_honest_unknown_by_default(self):
        self._upload_df(self._df())
        body = self.client.get(
            "/v1/session/dataset/preprocessing/stationarity-profile",
            params={"column": "price"},
        ).json()
        self.assertEqual(body["units"], {"value": None, "reason": "unknown"})


class SpectralEnvelopeUnits(_PreprocessingHttpBase):
    def test_units_and_frequency_facts(self):
        self._upload_df(self._df())
        self._declare_units("price", "млн руб.")
        body = self.client.get(
            "/v1/session/dataset/preprocessing/spectral-profile",
            params={"column": "price"},
        ).json()
        self.assertEqual(body["units"], {"value": "млн руб.", "reason": None})
        profile = body["profile"]
        if profile.get("order_source") == "time_column" and profile.get("frequency") == "D":
            self.assertEqual(body["frequency_units"], {"value": "цикл/день", "reason": None})
            self.assertEqual(body["period_units"], {"value": "дней", "reason": None})
        else:
            self.assertEqual(body["frequency_units"]["reason"], "unknown")


class ScalingEnvelopeUnits(_PreprocessingHttpBase):
    def test_units_and_dimensionless_transform(self):
        self._upload_df(self._df())
        self._declare_units("price", "млн руб.")
        body = self.client.get(
            "/v1/session/dataset/preprocessing/scaling-profile",
            params={"column": "price"},
        ).json()
        self.assertEqual(body["units"], {"value": "млн руб.", "reason": None})
        recommended = body["profile"].get("recommended_method")
        self.assertIsNotNone(recommended)
        self.assertEqual(
            body["transformed_units"],
            {"value": None, "reason": "dimensionless"},
        )


class FeatureEngEnvelopeUnits(_PreprocessingHttpBase):
    def test_units_from_trusted_layer(self):
        self._upload_df(self._df())
        self._declare_units("price", "млн руб.")
        body = self.client.get(
            "/v1/session/dataset/preprocessing/feature-generation-profile",
            params={"column": "price"},
        ).json()
        self.assertEqual(body["units"], {"value": "млн руб.", "reason": None})


class DecompositionEnvelopeUnits(_PreprocessingHttpBase):
    def test_units_from_trusted_layer(self):
        rows = 40
        df = pd.DataFrame(
            {
                "date": pd.date_range("2020-01-01", periods=rows, freq="D").astype(str),
                "price": [float(i) + 3.0 * ((i % 7) == 3) for i in range(rows)],
            }
        )
        self._upload_df(df)
        self._declare_units("price", "млн руб.")
        body = self.client.get(
            "/v1/session/dataset/preprocessing/decomposition-profile",
            params={"column": "price"},
        ).json()
        self.assertEqual(body["units"], {"value": "млн руб.", "reason": None})


class OutlierChartUnits(_PreprocessingHttpBase):
    def test_line_histogram_density_boxplot_units(self):
        import numpy as np

        rows = 40
        values = list(np.round(np.linspace(10.0, 50.0, rows), 3))
        values[7] = 950.0  # выброс для границ метода
        df = pd.DataFrame({"date": pd.date_range("2020-01-01", periods=rows, freq="D").astype(str), "price": values})
        self._upload_df(df)
        self._declare_units("price", "млн руб.")
        line = self.client.get(
            "/v1/session/dataset/outlier-line", params={"column": "price"}
        ).json()
        self.assertEqual(line["units"], {"value": "млн руб.", "reason": None})
        self.assertIsNotNone(line.get("bounds"))
        histogram = self.client.get(
            "/v1/session/dataset/outlier-histogram", params={"column": "price"}
        ).json()
        self.assertEqual(histogram["units"], {"value": "млн руб.", "reason": None})
        density = self.client.get(
            "/v1/session/dataset/outlier-density", params={"column": "price"}
        ).json()
        self.assertEqual(density["units"], {"value": "млн руб.", "reason": None})
        boxplot = self.client.get(
            "/v1/session/dataset/outlier-boxplot", params={"column": "price"}
        ).json()
        self.assertEqual(boxplot["units"], {"value": "млн руб.", "reason": None})

    def test_line_units_honest_unknown_by_default(self):
        self._upload_df(self._df())
        line = self.client.get(
            "/v1/session/dataset/outlier-line", params={"column": "price"}
        ).json()
        self.assertEqual(line["units"], {"value": None, "reason": "unknown"})


class FreezeBridgeAcceptsEnvelopeUnits(_PreprocessingHttpBase):
    """Freeze-мост PGV-03 принимает конверт с новыми полями -- валидатор
    envelope не ломается, срез несёт units для SVIS-09/10."""

    def test_variance_freeze_includes_units(self):
        self._upload_df(self._df())
        self._declare_units("price", "млн руб.")
        body = self.client.get(
            "/v1/session/dataset/preprocessing/variance-profile",
            params={"column": "price"},
        )
        self.assertEqual(body.status_code, 200)
        # Внутренний срез моста: адаптер переносит units в frozen payload.
        from apps.api.visual_producers import _variance_series

        payload = _variance_series(body.json())
        self.assertEqual(payload["units"], {"value": "млн руб.", "reason": None})


class RoutesUnaffected(_PreprocessingHttpBase):
    """Роуты не затронуты: прежние ошибки 404/422 сохранены."""

    def test_missing_dataset_404(self):
        resp = self.client.get(
            "/v1/session/dataset/preprocessing/variance-profile",
            params={"column": "price"},
        )
        self.assertEqual(resp.status_code, 404)

    def test_unknown_column_422(self):
        self._upload_df(self._df())
        resp = self.client.get(
            "/v1/session/dataset/preprocessing/variance-profile",
            params={"column": "absent"},
        )
        self.assertEqual(resp.status_code, 422)

    def test_outlier_density_unknown_column_422(self):
        self._upload_df(self._df())
        resp = self.client.get(
            "/v1/session/dataset/outlier-density", params={"column": "absent"}
        )
        self.assertEqual(resp.status_code, 422)


if __name__ == "__main__":
    unittest.main()
