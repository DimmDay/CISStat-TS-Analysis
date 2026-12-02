# tests/api/test_svis08_modeling_http.py
"""SVIS-08 -- HTTP-аддитивность фактов источников моделирования и
прогнозирования (upgrade_science_visual.md §6 SVIS-08).

Фиксируется:
1. Ответ POST /v1/session/modeling/forecast несёт аддитивные факты:
   `cutoff_label` -- последняя фактическая метка истории (срез/origin);
   `expected_accuracy_source` -- винтаж метрик «ожидаемой точности»
   (Model Card performance/backtest: run, горизонт, folds, метод,
   дата карты) -- §5.4 «по результатам бэктеста» становится проверяемым.
2. Прежние поля ответа не меняются (аддитивность, legacy-совместимость).
3. Producer-мост PGV-03: новые факты переносятся в frozen срезы видов
   forecasting.forecast.chart / forecasting.accuracy.metrics /
   modeling.backtest.comparison / modeling.backtest.oof (SVIS-09/10
   получают self-describing источник); legacy-ответы без фактов --
   честное отсутствие, не фабрикация.
4. Роуты не затронуты: полный путь до прогноза проходит по прежним
   путям с прежними статусами; новые поля не меняют контракты ошибок.
"""

from __future__ import annotations

import io
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


class _ModelingHttpBase(unittest.TestCase):
    """Общая фикстура: TestClient + memory session store (паттерн SVIS-07)."""

    def setUp(self) -> None:
        from fastapi.testclient import TestClient

        from apps.api.main import app
        from apps.api.session_store import reset_session_store_for_testing

        reset_session_store_for_testing()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        from apps.api.session_store import reset_session_store_for_testing

        reset_session_store_for_testing()

    @staticmethod
    def _df(rows: int = 96) -> pd.DataFrame:
        t = np.arange(rows, dtype=float)
        return pd.DataFrame(
            {
                "date": pd.date_range("2018-01-01", periods=rows, freq="MS").astype(str),
                "value": 100 + 0.4 * t + 7 * np.sin(2 * np.pi * t / 12),
                "driver": 30 + 0.2 * t,
            }
        )

    def _upload_df(self, df: pd.DataFrame, filename: str = "data.csv") -> None:
        buf = io.BytesIO()
        df.to_csv(buf, index=False)
        buf.seek(0)
        resp = self.client.post(
            "/v1/internal/upload", files={"file": (filename, buf, "text/csv")}
        )
        assert resp.status_code == 200, resp.text

    def _reach_forecast(self, horizon: int = 2, n_splits: int = 2) -> dict:
        """Полный пользовательский путь до прогноза (прецедент
        test_forecasting_session._reach_model_card; прежние пути/статусы
        -- фиксация «роуты не затронуты»)."""
        self._upload_df(self._df())
        assert self.client.post(
            "/v1/session/target-column", json={"column": "value"}
        ).status_code == 200
        assert self.client.post(
            "/v1/session/date-column", json={"column": "date"}
        ).status_code == 200
        assert self.client.post("/v1/session/dataset/passport/start").status_code == 200
        assert self.client.post(
            "/v1/session/dataset/passport/modeling_entry"
        ).status_code == 200
        context = self.client.get(
            f"/v1/session/modeling/context?horizon={horizon}&n_splits={n_splits}"
        )
        assert context.status_code == 200, context.text
        for model_id in ("naive", "ets"):
            backtest = self.client.post(
                "/v1/session/modeling/backtest", json={"model_id": model_id}
            )
            assert backtest.status_code == 200, backtest.text
            diagnostics = self.client.post(
                "/v1/session/modeling/diagnostics", json={"model_id": model_id}
            )
            assert diagnostics.status_code == 200, diagnostics.text
        comparison = self.client.post("/v1/session/modeling/compare", json={})
        assert comparison.status_code == 200, comparison.text
        selected_id = comparison.json()["ranking"][0]["model_id"]
        evaluation = self.client.post(
            "/v1/session/modeling/selection/evaluate", json={"min_oof_points": 4}
        ).json()
        selected = self.client.post(
            "/v1/session/modeling/select",
            json={
                "model_id": selected_id,
                "selection_analysis_id": evaluation["selection_analysis_id"],
                "selection_signature": evaluation["selection_signature"],
                "acknowledge_baseline_risk": True,
                "acknowledge_selection_bias": True,
            },
        )
        assert selected.status_code == 200, selected.text
        card = self.client.post("/v1/session/modeling/card", json={})
        assert card.status_code == 200, card.text
        card_id = card.json()["card_id"]
        forecast = self.client.post(
            "/v1/session/modeling/forecast",
            json={"model_card_id": card_id, "horizon": horizon},
        )
        assert forecast.status_code == 200, forecast.text
        return forecast.json()


class ForecastResponseFacts(_ModelingHttpBase):
    """Аддитивные факты выпуска прогноза."""

    def test_cutoff_label_is_last_history_label(self):
        body = self._reach_forecast(horizon=2)
        history_labels = (body.get("history") or {}).get("labels") or []
        self.assertTrue(history_labels)
        self.assertEqual(body["cutoff_label"], history_labels[-1])

    def test_expected_accuracy_source_carries_vintage(self):
        body = self._reach_forecast(horizon=2)
        source = body.get("expected_accuracy_source")
        self.assertIsInstance(source, dict)
        self.assertEqual(source.get("source"), "model_card_performance_backtest")
        self.assertTrue(source.get("backtest_run_id"))
        self.assertEqual(source.get("backtest_horizon"), body["horizon"])
        self.assertTrue(source.get("card_created_at"))
        self.assertIn("n_folds", source)
        self.assertIn("validation_method", source)

    def test_previous_fields_unchanged_additive(self):
        body = self._reach_forecast(horizon=2)
        for key in (
            "forecast_id", "model_card_id", "model_id", "model_name",
            "generated_at", "horizon", "alpha", "alpha_effective",
            "alpha_source", "ci_method", "points", "history",
            "expected_accuracy", "prediction_interval_coverage",
            "warnings", "trace_events", "lineage", "sensitivity",
        ):
            self.assertIn(key, body)


class ProducerBridgeTransfersFacts(_ModelingHttpBase):
    """Producer-мост PGV-03: факты переносятся в frozen срезы."""

    def test_forecast_chart_frozen_target_carries_facts(self):
        body = self._reach_forecast(horizon=2)
        from apps.api.visual_producers import _forecast_chart

        payload = _forecast_chart(body)
        self.assertEqual(payload["cutoff_label"], body["cutoff_label"])
        self.assertEqual(payload["model_name"], body["model_name"])
        self.assertEqual(payload["ci_method"], body["ci_method"])
        bounds = payload.get("interval_bounds")
        self.assertEqual(bounds["n_points"], len(body["points"]))
        self.assertGreaterEqual(bounds["n_with_bounds"], 1)

    def test_accuracy_frozen_target_carries_source(self):
        body = self._reach_forecast(horizon=2)
        from apps.api.visual_producers import _forecast_accuracy

        payload = _forecast_accuracy(body)
        self.assertEqual(
            payload["expected_accuracy_source"], body["expected_accuracy_source"]
        )
        self.assertEqual(payload["horizon"], body["horizon"])
        self.assertEqual(payload["cutoff_label"], body["cutoff_label"])

    def test_backtest_comparison_frozen_target_carries_conditions(self):
        self._reach_forecast(horizon=2)
        from apps.api.session_store import SESSION_COOKIE_NAME, get_session_store

        session_id = self.client.cookies[SESSION_COOKIE_NAME]
        session = get_session_store().get_or_create(session_id)
        backtests = session.modeling_artifacts.get("backtests") or {}
        from apps.api.visual_producers import _backtest_comparison_data

        payload = _backtest_comparison_data(backtests)
        self.assertTrue(payload["models"])
        for model in payload["models"]:
            self.assertIn("objective", model)
            self.assertIn("horizon", model)
            self.assertIn("n_folds", model)
            self.assertIn("strategy", model)
            self.assertIn("cohort_id", model)

    def test_backtest_oof_frozen_target_carries_boundaries(self):
        self._reach_forecast(horizon=2)
        from apps.api.session_store import SESSION_COOKIE_NAME, get_session_store

        session_id = self.client.cookies[SESSION_COOKIE_NAME]
        session = get_session_store().get_or_create(session_id)
        backtests = session.modeling_artifacts.get("backtests") or {}
        from apps.api.visual_producers import _backtest_oof_data

        payload = _backtest_oof_data(backtests)
        self.assertTrue(payload["models"])
        for model in payload["models"]:
            self.assertIn("n_folds", model)
            self.assertIn("horizon", model)

    def test_legacy_response_absence_is_honest(self):
        # Legacy-ответ БЕЗ новых полей: срез не фабрикует факты.
        from apps.api.visual_producers import _forecast_accuracy, _forecast_chart

        legacy = {"points": [], "history": {}}
        chart = _forecast_chart(legacy)
        self.assertNotIn("cutoff_label", chart)
        self.assertNotIn("model_name", chart)
        self.assertNotIn("interval_bounds", chart)
        accuracy = _forecast_accuracy(legacy)
        self.assertNotIn("expected_accuracy_source", accuracy)
        self.assertNotIn("cutoff_label", accuracy)


if __name__ == "__main__":
    unittest.main()
