# tests/api/test_svis07_eda_http.py
"""SVIS-07 -- HTTP-аддитивность фактов источников на ответах остановок
EDA и задач «Причины» (upgrade_science_visual.md §6 SVIS-07).

Фиксируется:
1. ACF/PACF-конверт несёт факты движка: acf_method="fft",
   pacf_method="ywm", ci_basis="statsmodels_confint" (захардкоженные
   «95%» экрана заменяются уровнем из фактического alpha).
2. IH-конверт несёт факты метода (estimator/baseline_method/fdr_method)
   и знаменатели условной карты (conditional_row_counts;
   conditional_missing_bins -- NA-бины названы явно).
3. Сезонность несёт phase_ci_basis="normal_1_96_se"; структурные сдвиги
   -- p_adjust_method="holm" и cusum.level=0.05; отбор признаков --
   granger_fdr_method="fdr_bh" (при доступном Granger).
4. Конверты value-осей (сезонность/структурные сдвиги/стационарность/
   распределение) несут `units` из доверенного слоя SVIS-02 (XOR
   {value}|{reason}); без декларации -- честное unknown.
5. Роуты не затронуты: пути/методы/параметры/прежние статусы ошибок
   сохранены; новые поля аддитивны.
6. Producer-мост PGV-03: новые факты переносятся в frozen срезы
   (SVIS-09/10 получают self-describing источник); legacy-ответы без
   фактов -- честное отсутствие, не фабрикация.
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


class _EdaHttpBase(unittest.TestCase):
    """Общая фикстура: TestClient + memory session store (паттерн SVIS-05/06)."""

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
        set_column_meta(session, column=column, units=units, actor="svis07-test")
        store.save(session)

    @staticmethod
    def _df(rows: int = 64, with_factor_na: bool = False) -> pd.DataFrame:
        import numpy as np

        rng = np.random.default_rng(20261202)
        factor = np.round(rng.uniform(1.0, 50.0, rows), 3)
        if with_factor_na:
            factor[:3] = np.nan
        return pd.DataFrame(
            {
                "date": pd.date_range("2020-01-01", periods=rows, freq="D").astype(str),
                "price": list(np.round(rng.uniform(10.0, 200.0, rows), 3)),
                "factor": list(factor),
            }
        )


class CorrelationEnvelopeFacts(_EdaHttpBase):
    def test_engine_method_facts_present(self):
        self._upload_df(self._df())
        body = self.client.get(
            "/v1/session/dataset/eda-correlation",
            params={"column": "price", "max_lags": 10},
        ).json()
        self.assertEqual(body["acf_method"], "fft")
        self.assertEqual(body["pacf_method"], "ywm")
        self.assertEqual(body["ci_basis"], "statsmodels_confint")
        # Уровень ДИ восстанавливается из фактического alpha ответа.
        from apps.api.scientific_eda_meta import ci_level_percent

        self.assertEqual(ci_level_percent(body["alpha"]), "95")

    def test_units_xor_from_trusted_layer(self):
        self._upload_df(self._df())
        body = self.client.get(
            "/v1/session/dataset/eda-correlation",
            params={"column": "price"},
        ).json()
        # Коэффициенты корреляции dimensionless -- units-конверт здесь не
        # нужен; поле аддитивно и отсутствует у legacy-пути (нет фабрикации).
        self.assertNotIn("units", body)


class IhEnvelopeFacts(_EdaHttpBase):
    def test_estimator_facts_present(self):
        self._upload_df(self._df(with_factor_na=True), filename="ih.csv")
        body = self.client.get(
            "/v1/session/dataset/eda-ih",
            params={"column": "price", "permutations": 19},
        ).json()
        self.assertEqual(body["estimator"], "binned_mutual_information")
        self.assertEqual(body["baseline_method"], "permutation")
        self.assertEqual(body["fdr_method"], "benjamini_hochberg")

    def test_conditional_denominators_and_na_bins(self):
        self._upload_df(self._df(with_factor_na=True), filename="ih.csv")
        body = self.client.get(
            "/v1/session/dataset/eda-ih",
            params={"column": "price", "permutations": 19},
        ).json()
        matrix = body["conditional_matrix"]
        counts = body["conditional_row_counts"]
        self.assertEqual(len(counts), len(matrix))
        for count in counts:
            self.assertGreaterEqual(count, 0)
        # NA-бины названы явно: список содержит только фактические
        # NaN-метки из x_bins (без фабрикации).
        for label in body["conditional_missing_bins"]:
            self.assertIn(label, body["conditional_x_bins"])


class SeasonalityEnvelopeFacts(_EdaHttpBase):
    def test_phase_ci_basis_and_units_xor(self):
        self._upload_df(self._df())
        self._declare_units("price", "млн руб.")
        body = self.client.get(
            "/v1/session/dataset/eda-seasonality",
            params={"column": "price"},
        ).json()
        self.assertEqual(body["phase_ci_basis"], "normal_1_96_se")
        self.assertEqual(body["units"], {"value": "млн руб.", "reason": None})

    def test_units_honest_unknown_by_default(self):
        self._upload_df(self._df())
        body = self.client.get(
            "/v1/session/dataset/eda-seasonality",
            params={"column": "price"},
        ).json()
        self.assertEqual(body["units"], {"value": None, "reason": "unknown"})


class StructuralEnvelopeFacts(_EdaHttpBase):
    def test_holm_and_cusum_level_facts(self):
        self._upload_df(self._df())
        body = self.client.get(
            "/v1/session/dataset/eda-structural-breaks",
            params={"column": "price"},
        ).json()
        self.assertEqual(body["p_adjust_method"], "holm")
        self.assertEqual(body["cusum"]["level"], 0.05)

    def test_units_from_trusted_layer(self):
        self._upload_df(self._df())
        self._declare_units("price", "млн руб.")
        body = self.client.get(
            "/v1/session/dataset/eda-structural-breaks",
            params={"column": "price"},
        ).json()
        self.assertEqual(body["units"], {"value": "млн руб.", "reason": None})


class StationarityEnvelopeUnits(_EdaHttpBase):
    def test_units_xor_from_trusted_layer(self):
        self._upload_df(self._df())
        self._declare_units("price", "млн руб.")
        body = self.client.get(
            "/v1/session/dataset/eda-stationarity",
            params={"column": "price"},
        ).json()
        self.assertEqual(body["units"], {"value": "млн руб.", "reason": None})

    def test_units_honest_unknown_by_default(self):
        self._upload_df(self._df())
        body = self.client.get(
            "/v1/session/dataset/eda-stationarity",
            params={"column": "price"},
        ).json()
        self.assertEqual(body["units"], {"value": None, "reason": "unknown"})


class DistributionEnvelopeUnits(_EdaHttpBase):
    def test_units_xor_from_trusted_layer(self):
        self._upload_df(self._df())
        self._declare_units("price", "млн руб.")
        body = self.client.get(
            "/v1/session/dataset/eda-distribution",
            params={"column": "price"},
        ).json()
        self.assertEqual(body["units"], {"value": "млн руб.", "reason": None})


class FeatureSelectionFdrFact(_EdaHttpBase):
    def test_granger_fdr_method_fact(self):
        self._upload_df(self._df())
        body = self.client.get(
            "/v1/session/dataset/eda-feature-selection",
            params={"column": "price"},
        ).json()
        if body.get("granger_available"):
            self.assertEqual(body["granger_fdr_method"], "fdr_bh")
        else:
            self.assertIsNone(body["granger_fdr_method"])


class ProducerBridgeTransfersFacts(_EdaHttpBase):
    """Producer-мост PGV-03: факты переносятся в frozen срезы."""

    def test_acf_pacf_frozen_target_carries_facts(self):
        self._upload_df(self._df())
        body = self.client.get(
            "/v1/session/dataset/eda-correlation",
            params={"column": "price", "max_lags": 10},
        ).json()
        from apps.api.visual_producers import _acf_pacf_data

        payload = _acf_pacf_data(body)
        self.assertEqual(payload["acf_method"], "fft")
        self.assertEqual(payload["pacf_method"], "ywm")
        self.assertEqual(payload["ci_basis"], "statsmodels_confint")
        self.assertEqual(payload["ci_level_percent"], "95")
        self.assertEqual(
            payload["lag_unit_line"],
            "Лаг — один шаг сетки (D)",
        )
        self.assertEqual(payload["n_observations"], body["n_observations"])

    def test_ih_frozen_target_carries_facts(self):
        self._upload_df(self._df(with_factor_na=True), filename="ih.csv")
        body = self.client.get(
            "/v1/session/dataset/eda-ih",
            params={"column": "price", "permutations": 19},
        ).json()
        from apps.api.visual_producers import _ih_results_data

        payload = _ih_results_data(body)
        self.assertEqual(payload["estimator"], "binned_mutual_information")
        self.assertEqual(payload["baseline_method"], "permutation")
        self.assertEqual(payload["fdr_method"], "benjamini_hochberg")

    def test_structural_frozen_target_carries_units_and_facts(self):
        self._upload_df(self._df())
        self._declare_units("price", "млн руб.")
        body = self.client.get(
            "/v1/session/dataset/eda-structural-breaks",
            params={"column": "price"},
        ).json()
        from apps.api.visual_producers import ADAPTER_SPECS

        payload = ADAPTER_SPECS["eda.structural.breakpoints"].extract(body)
        self.assertEqual(payload["units"], {"value": "млн руб.", "reason": None})
        self.assertEqual(payload["p_adjust_method"], "holm")
        self.assertEqual(payload["cusum_level"], 0.05)

    def test_seasonality_frozen_target_carries_phase_fact(self):
        self._upload_df(self._df())
        body = self.client.get(
            "/v1/session/dataset/eda-seasonality",
            params={"column": "price"},
        ).json()
        from apps.api.visual_producers import ADAPTER_SPECS

        payload = ADAPTER_SPECS["eda.seasonality.spectrum"].extract(body)
        self.assertEqual(payload["phase_ci_basis"], "normal_1_96_se")
        self.assertEqual(payload["units"], {"value": None, "reason": "unknown"})

    def test_legacy_response_absence_is_honest(self):
        # Legacy-ответ БЕЗ новых полей: срез не фабрикует факты.
        from apps.api.visual_producers import _acf_pacf_data

        legacy = {"acf": [], "pacf": [], "max_lag": 0, "applicable": False}
        payload = _acf_pacf_data(legacy)
        self.assertNotIn("acf_method", payload)
        self.assertNotIn("ci_level_percent", payload)


class FoldImportanceFacts(unittest.TestCase):
    """Задача «Причины»: facts в method-payload доступны без сессии."""

    def test_method_payload_carries_facts(self):
        from types import SimpleNamespace

        from apps.api.routers import tasks_session

        session_stub = SimpleNamespace(
            modeling_artifacts={"backtests": {}}
        )
        card_block = {"model_id": "m1", "selection_kind": "single"}
        method = tasks_session._fold_importance_method(session_stub, card_block)
        self.assertEqual(method["status"], "not_computed")
        # not_computed не фабрикует facts (честный gap, §9.1).
        self.assertNotIn("importance_source", method)

    def test_available_method_carries_facts(self):
        from types import SimpleNamespace

        from apps.api.routers import tasks_session

        folds = [
            {
                "run_id": "r1",
                "fold": index + 1,
                "feature_importance": {
                    "fold": index + 1,
                    "plan_id": "p1",
                    "matrix_hash": "hash",
                    "importances": [
                        {"feature_name": "x", "importance": 0.6},
                        {"feature_name": "y", "importance": 0.4},
                    ],
                },
            }
            for index in range(3)
        ]
        session_stub = SimpleNamespace(
            modeling_artifacts={
                "backtests": {"m1": {"run_id": "r1", "folds": folds}}
            }
        )
        card_block = {"model_id": "m1", "selection_kind": "single"}
        method = tasks_session._fold_importance_method(session_stub, card_block)
        self.assertEqual(method["status"], "available")
        self.assertEqual(method["importance_source"], "model.feature_importances_")
        self.assertEqual(method["aggregation"], "mean_of_within_fold_shares")
        self.assertEqual(method["share_normalization"], "per_fold_sum_to_one")
        self.assertEqual(method["provenance"]["n_folds"], 3)


class RoutesUnaffected(_EdaHttpBase):
    """Роуты не затронуты: прежние ошибки сохранены."""

    def test_missing_dataset_404(self):
        resp = self.client.get(
            "/v1/session/dataset/eda-correlation", params={"column": "price"}
        )
        self.assertEqual(resp.status_code, 404)

    def test_unknown_column_404(self):
        self._upload_df(self._df())
        resp = self.client.get(
            "/v1/session/dataset/eda-correlation", params={"column": "absent"}
        )
        self.assertEqual(resp.status_code, 404)

    def test_non_numeric_column_422(self):
        self._upload_df(self._df())
        resp = self.client.get(
            "/v1/session/dataset/eda-correlation", params={"column": "date"}
        )
        self.assertEqual(resp.status_code, 422)

    def test_max_lags_validation_422(self):
        self._upload_df(self._df())
        resp = self.client.get(
            "/v1/session/dataset/eda-correlation",
            params={"column": "price", "max_lags": 0},
        )
        self.assertEqual(resp.status_code, 422)


if __name__ == "__main__":
    unittest.main()
