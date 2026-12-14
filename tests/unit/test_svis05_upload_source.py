# tests/unit/test_svis05_upload_source.py
"""SVIS-05 -- Эталонный источник: «Загрузка» и демо Навигатора
(upgrade_science_visual.md §6 SVIS-05, этап B «Источник пилота»).

Фиксируется:
  1. Линейный ряд несёт конкретный признак/единицу: ответ
     GET /dataset/timeseries содержит units из ДОВЕРЕННОГО слоя
     описаний колонок (SVIS-02, scientific_dataset_meta.column_units):
     XOR {value}|{reason}; без декларации -- честное
     {"value": None, "reason": "unknown"} (единицы НЕ выводятся из
     значений колонки).
  2. KDE: метод/bandwidth из ФАКТИЧЕСКОГО расчёта (scipy gaussian_kde,
     Scott-фактор) и ЧЕСТНАЯ неприменимость с различёнными причинами
     (мало наблюдений / константный столбец / ошибка расчёта / пусто).
  3. Dataset/source: UploadResponse несёт source_kind/source_description
     (SVIS-02 DatasetInfo) и при upload (file), и при restore
     (GET /session/dataset), и для демо-датасета (demo) -- экран может
     показать честное происхождение без догадок.
  4. Scatter: X -- позиция в очищенном ряде: печатные оси
     upload.distribution.scatter (visual_exports.CHART_AXES) не называют
     ось X второй осью «Значение».
  5. Декомпозиция: график компонент несёт метод/частоту/период ИЗ
     РЕЗУЛЬТАТА (period_used/frequency_label в DecompositionSeriesResponse),
     тот же гейт, что у бейджей.
  6. Роуты не затронуты: пути/методы/параметры/прежние статусы ошибок
     сохранены; новые поля аддитивны (старые клиенты читают прежние).

Демо Навигатора (маркировка, запрет demo-export) покрыты экранной
стороной (Jest) и существующими гейтами SC_V025/PGV-03 (реестр сцен
config/scientific_scenes.json, VisualExportOutOfScope).
"""

from __future__ import annotations

import io
import json
import sys
import unittest
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


# ══════════════════════════════════════════════════════════════════════
# 1. KDE: метод/bandwidth из фактического расчёта, честная неприменимость
# ══════════════════════════════════════════════════════════════════════

class KdeMetaProbe(unittest.TestCase):
    """build_kde_meta -- факт расчёта (метод/полоса) и различённые
    честные причины отказа; build_kde сохраняет прежнюю сигнатуру."""

    def setUp(self) -> None:
        import numpy as np

        from apps.api.chart_data import build_kde, build_kde_meta

        self.np = np
        self.build_kde = build_kde
        self.build_kde_meta = build_kde_meta

    def test_meta_reports_actual_method_and_bandwidth(self):
        values = pd.Series(self.np.sin(self.np.linspace(0, 10, 40)) + 0.1)
        meta = self.build_kde_meta(values)
        self.assertTrue(meta["applicable"])
        self.assertIsNone(meta["not_applicable_reason"])
        self.assertEqual(meta["method"], "gaussian_kde")
        self.assertEqual(meta["bandwidth_rule"], "scott")
        # bandwidth -- ФАКТИЧЕСКИЙ Scott-фактор gaussian_kde (положительный float)
        self.assertIsInstance(meta["bandwidth"], float)
        self.assertGreater(meta["bandwidth"], 0.0)
        # тот же фактор, что у реального расчёта scipy
        import scipy.stats as scipy_stats

        kde = scipy_stats.gaussian_kde(values.to_numpy(dtype=float))
        self.assertAlmostEqual(meta["bandwidth"], float(kde.factor), places=12)

    def test_meta_points_match_actual_curve(self):
        values = pd.Series([1.0, 2.0, 2.5, 3.0, 7.0, 8.0, 8.5, 9.0])
        meta = self.build_kde_meta(values)
        legacy = self.build_kde(values)
        self.assertIsNotNone(legacy)
        self.assertEqual(meta["points"], legacy)

    def test_constant_column_honest_reason(self):
        meta = self.build_kde_meta(pd.Series([5.0, 5.0, 5.0, 5.0]))
        self.assertFalse(meta["applicable"])
        self.assertIsNone(meta["points"])
        self.assertIsNone(meta["method"])
        self.assertIn("констант", meta["not_applicable_reason"])

    def test_few_observations_honest_reason(self):
        meta = self.build_kde_meta(pd.Series([1.0]))
        self.assertFalse(meta["applicable"])
        self.assertIsNone(meta["points"])
        self.assertIn("наблюдени", meta["not_applicable_reason"])

    def test_empty_series_honest_reason(self):
        meta = self.build_kde_meta(pd.Series([], dtype=float))
        self.assertFalse(meta["applicable"])
        self.assertIsNone(meta["points"])

    def test_legacy_build_kde_signature_unchanged(self):
        # обёртка прежней сигнатуры: None при неприменимости, точки иначе
        self.assertIsNone(self.build_kde(pd.Series([5.0, 5.0])))
        self.assertIsNotNone(self.build_kde(pd.Series([1.0, 2.0, 3.0])))


# ══════════════════════════════════════════════════════════════════════
# 2-5. HTTP-контракт: units/source_kind/kde-meta/период (роуты прежние)
# ══════════════════════════════════════════════════════════════════════

class _UploadHttpBase(unittest.TestCase):
    """Общая фикстура: TestClient + memory session store (паттерн SVIS-03)."""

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
        """Декларация единиц аналитиком через доверенный слой SVIS-02
        (прямой доступ к сессии теста -- UI-поверхность ручного описания
        остаётся отдельной поставкой; слой уже persistence и CAS)."""
        from apps.api.scientific_dataset_meta import set_column_meta
        from apps.api.session_store import SESSION_COOKIE_NAME, get_session_store

        session_id = self.client.cookies[SESSION_COOKIE_NAME]
        store = get_session_store()
        session = store.get_or_create(session_id)
        set_column_meta(session, column=column, units=units, actor="svis05-test")
        store.save(session)


class UnitsInChartResponses(_UploadHttpBase):
    def _df(self, rows: int = 20) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "date": pd.date_range("2020-01-01", periods=rows, freq="D").astype(str),
                "price": [float(i) * 1.5 for i in range(rows)],
            }
        )

    def test_timeseries_units_honest_unknown_by_default(self):
        self._upload_df(self._df())
        body = self.client.get(
            "/v1/session/dataset/timeseries",
            params={"column": "price", "date_column": "date"},
        ).json()
        self.assertEqual(body["units"], {"value": None, "reason": "unknown"})

    def test_timeseries_units_from_trusted_layer(self):
        self._upload_df(self._df())
        self._declare_units("price", "млн руб.")
        body = self.client.get(
            "/v1/session/dataset/timeseries",
            params={"column": "price", "date_column": "date"},
        ).json()
        self.assertEqual(body["units"], {"value": "млн руб.", "reason": None})

    def test_distribution_units_and_kde_meta(self):
        self._upload_df(self._df())
        self._declare_units("price", "млн руб.")
        body = self.client.get(
            "/v1/session/dataset/distribution", params={"column": "price"}
        ).json()
        self.assertEqual(body["units"], {"value": "млн руб.", "reason": None})
        self.assertEqual(body["kde_method"], "gaussian_kde")
        self.assertEqual(body["kde_bandwidth_rule"], "scott")
        self.assertIsInstance(body["kde_bandwidth"], float)
        self.assertGreater(body["kde_bandwidth"], 0.0)
        self.assertIsNone(body["kde_not_applicable_reason"])
        self.assertIsNotNone(body["kde"])

    def test_distribution_constant_column_honest_kde_reason(self):
        df = pd.DataFrame(
            {
                "date": pd.date_range("2020-01-01", periods=10, freq="D").astype(str),
                "flat": [5.0] * 10,
            }
        )
        self._upload_df(df)
        body = self.client.get(
            "/v1/session/dataset/distribution", params={"column": "flat"}
        ).json()
        self.assertIsNone(body["kde"])
        self.assertIn("констант", body["kde_not_applicable_reason"])
        self.assertIsNone(body["kde_method"])

    def test_distribution_empty_column_honest_kde_reason(self):
        df = pd.DataFrame(
            {
                "date": pd.date_range("2020-01-01", periods=3, freq="D").astype(str),
                "hollow": [None, None, None],
            }
        )
        self._upload_df(df)
        body = self.client.get(
            "/v1/session/dataset/distribution", params={"column": "hollow"}
        ).json()
        self.assertEqual(body["non_null_count"], 0)
        self.assertIn("нет непустых значений", body["kde_not_applicable_reason"])

    def test_decomposition_units_and_series_period(self):
        rows = 40
        df = pd.DataFrame(
            {
                "date": pd.date_range("2020-01-01", periods=rows, freq="D").astype(str),
                "price": [float(i) + 3.0 * ((i % 7) == 3) for i in range(rows)],
            }
        )
        self._upload_df(df)
        self._declare_units("price", "шт.")
        badges = self.client.get(
            "/v1/session/dataset/decomposition",
            params={"column": "price", "date_column": "date"},
        ).json()
        self.assertTrue(badges["applicable"])
        self.assertEqual(badges["units"], {"value": "шт.", "reason": None})
        series = self.client.get(
            "/v1/session/dataset/decomposition-series",
            params={"column": "price", "date_column": "date"},
        ).json()
        self.assertTrue(series["applicable"])
        self.assertEqual(series["method"], "STL")
        # метод/частота/период ИЗ РЕЗУЛЬТАТА -- тот же гейт, что у бейджей
        self.assertEqual(series["period_used"], badges["period_used"])
        self.assertEqual(series["frequency_label"], badges["frequency_label"])
        self.assertEqual(series["units"], {"value": "шт.", "reason": None})

    def test_routes_unchanged_error_semantics(self):
        # прежние статусы ошибок: 404 без датасета/колонки, 422 нечисловая
        self._upload_df(self._df())
        missing = self.client.get(
            "/v1/session/dataset/timeseries",
            params={"column": "nope", "date_column": "date"},
        )
        self.assertEqual(missing.status_code, 404)
        bad = self.client.get(
            "/v1/session/dataset/distribution", params={"column": "date"}
        )
        self.assertEqual(bad.status_code, 422)


class DecompositionPrintSharedChart(_UploadHttpBase):
    """Дефект печати декомпозиции (UI-приёмка 14.12.2026): график
    компонент печатался legacy экранным SVG (~926 px) посреди листа.
    Frozen срез обязан нести shared_chart kind=scientific (SVIS-10
    общий presenter) -- печать идёт по ScientificChart на всю ширину
    листа; legacy ключи среза сохранены; неканоничные точки -- честный
    откат к legacy-ветке (shared_chart не строится, не фабрикуется)."""

    def _decompose(self) -> dict:
        rows = 40
        df = pd.DataFrame(
            {
                "date": pd.date_range("2020-01-01", periods=rows, freq="D").astype(str),
                "price": [float(i) + 3.0 * ((i % 7) == 3) for i in range(rows)],
            }
        )
        self._upload_df(df)
        self._declare_units("price", "шт.")
        return self.client.get(
            "/v1/session/dataset/decomposition-series",
            params={"column": "price", "date_column": "date"},
        ).json()

    def _frozen_data(self) -> dict:
        from apps.api.artifact_store import get_artifact_object_store
        from apps.api.session_store import SESSION_COOKIE_NAME, get_session_store
        from apps.api.visual_artifacts import list_visual_results

        session_id = self.client.cookies[SESSION_COOKIE_NAME]
        store = get_session_store()
        run_id = store.get_or_create(session_id).run_id
        artifacts = [
            a
            for a in list_visual_results(run_id)
            if a.refs.get("view_id") == "upload.chart.decomposition_series"
        ]
        self.assertEqual(len(artifacts), 1, "срез декомпозиции не заморожен")
        raw = get_artifact_object_store().read_bytes(artifacts[0].storage_key)
        return json.loads(raw.decode("utf-8"))["payload"]["data"]

    def test_frozen_slice_carries_scientific_shared_chart(self):
        shown = self._decompose()
        self.assertTrue(shown["applicable"])
        data = self._frozen_data()
        # прежние ключи среза сохранены (совместимость чтения истории)
        self.assertEqual(data["method"], "STL")
        self.assertEqual(len(data["series"]), len(shown["points"]))
        chart = data.get("shared_chart")
        self.assertIsInstance(chart, dict, "shared scientific chart отсутствует")
        self.assertEqual(chart["kind"], "scientific")
        presentation = chart["presentation"]
        self.assertEqual(
            [s["id"] for s in presentation["series"]],
            ["trend", "seasonal", "cyclical", "resid"],
        )
        self.assertEqual(
            [s["label"] for s in presentation["series"]],
            ["Тренд", "Сезонность", "Цикличность", "Остаток"],
        )
        for series in presentation["series"]:
            self.assertEqual(series["role"], "component")
            self.assertEqual(series["units"], {"value": "шт.", "reason": None})
        # явные hex из светлой карты (паритет экрана), детерминизм печати
        self.assertEqual(presentation["series"][0]["color"], "#2563EB")
        self.assertEqual(presentation["series"][1]["color"], "#16A34A")
        self.assertEqual(presentation["series"][2]["color"], "#D97706")
        self.assertEqual(presentation["series"][3]["color"], "#9CA3AF")
        by_orientation = {a["orientation"]: a for a in presentation["axes"]}
        self.assertEqual(by_orientation["x"]["scale"], "time")
        self.assertEqual(by_orientation["y"]["scale"], "linear")
        series_data = chart["series_data"]
        self.assertEqual(
            sorted(series_data), ["cyclical", "resid", "seasonal", "trend"]
        )
        frozen_trend = series_data["trend"]
        shown_trend = shown["points"]
        self.assertEqual(len(frozen_trend), len(shown_trend))
        for point, frozen in zip(shown_trend, frozen_trend):
            moment = pd.Timestamp(point["x"])
            if moment.tzinfo is None:
                moment = moment.tz_localize("utc")
            self.assertEqual(frozen["t"], int(moment.timestamp() * 1000))
            self.assertEqual(frozen["y"], point["trend"])

    def test_adapter_without_shared_chart_on_noncanonical_points(self):
        from apps.api.visual_producers import ADAPTER_SPECS

        extract = ADAPTER_SPECS["upload.chart.decomposition_series"].extract
        base = {
            "applicable": True,
            "reason": None,
            "method": "STL",
            "sampled": False,
            "sampling_method": None,
            "original_count": 2,
            "period_used": 7,
            "frequency_label": "день",
            "units": {"value": "шт.", "reason": None},
        }
        bad_float = dict(base, points=[{"x": "2020-01-01T00:00:00", "trend": 1.0,
                                        "seasonal": 0.0, "cyclical": 0.0,
                                        "resid": float("inf")}])
        self.assertNotIn("shared_chart", extract(bad_float))
        bad_date = dict(base, points=[{"x": "не дата", "trend": 1.0,
                                       "seasonal": 0.0, "cyclical": 0.0,
                                       "resid": 0.0}])
        self.assertNotIn("shared_chart", extract(bad_date))


class SourceKindInUploadResponse(_UploadHttpBase):
    def test_file_upload_reports_source_kind(self):
        self._upload_df(
            pd.DataFrame(
                {
                    "date": pd.date_range("2020-01-01", periods=5, freq="D").astype(str),
                    "price": [1.0, 2.0, 3.0, 4.0, 5.0],
                }
            ),
            filename="my_data.csv",
        )
        body = self.client.get("/v1/session/dataset").json()
        self.assertEqual(body["source_kind"], "file")
        self.assertTrue(body["source_description"])
        # описание безопасное: имя файла не выдаётся за первоисточник,
        # DSN/SQL/локальные пути не протекают
        desc = body["source_description"]
        for forbidden in ("://", "SELECT", "postgres", "C:\\", "/home/"):
            self.assertNotIn(forbidden, desc)

    def test_demo_dataset_reports_demo_kind_on_restore(self):
        resp = self.client.post("/v1/session/demo")
        self.assertEqual(resp.status_code, 200, resp.text)
        body = self.client.get("/v1/session/dataset").json()
        self.assertEqual(body["source_kind"], "demo")
        self.assertEqual(body["name"], "demo_sales.csv (демо-датасет)")

    def test_legacy_session_without_kind_is_honest_empty(self):
        # старые документы (SVIS-02 backcompat): DatasetInfo.source_kind=""
        # -- restore возвращает честную пустоту, не выдуманный "file"
        from apps.api.session_store import SESSION_COOKIE_NAME, DatasetInfo, get_session_store

        self.client.get("/v1/session/current")  # гарантирует cookie сессии
        session_id = self.client.cookies[SESSION_COOKIE_NAME]
        store = get_session_store()
        session = store.get_or_create(session_id)

        df = pd.DataFrame({"a": [1.0, 2.0]})
        session.set_dataset(
            DatasetInfo(
                dataset_id="legacy-1",
                name="legacy.csv",
                rows=2,
                columns=1,
                size_label="1 KB",
                dataset_fingerprint="",
            ),
            df,
        )
        store.save(session)
        body = self.client.get("/v1/session/dataset").json()
        self.assertEqual(body["source_kind"], "")
        self.assertEqual(body["source_description"], "")


class ScatterAxisPosition(_UploadHttpBase):
    def test_scatter_print_axis_x_is_position_not_value(self):
        from apps.api.visual_exports import CHART_AXES

        axes = CHART_AXES["upload.distribution.scatter"]
        self.assertEqual(axes[0]["name"], "Позиция в очищенном ряде")
        self.assertTrue(axes[0]["units"]["value"] or axes[0]["units"]["reason"])
        self.assertEqual(axes[1]["name"], "Значение")

    def test_other_upload_axes_unchanged(self):
        from apps.api.visual_exports import CHART_AXES

        self.assertEqual(CHART_AXES["upload.chart.series"][0]["name"], "Время ряда")
        self.assertEqual(CHART_AXES["upload.distribution.histogram"][1]["name"], "Число наблюдений")
        self.assertEqual(CHART_AXES["upload.distribution.kde"][1]["name"], "Плотность")


if __name__ == "__main__":
    unittest.main()
