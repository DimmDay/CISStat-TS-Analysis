# tests/unit/test_svis03_temporal_geometry.py
"""SVIS-03 -- правильная временная геометрия, пропуски и панель
(upgrade_science_visual.md §6 SVIS-03, пробы A/B §4).

Точки изменения: chart_data (числовая временная ось, честные counts,
разрывы, дубли/панель), response DTO, session routes, экранные
time-series компоненты. Критерий (DoD): пробы A/B превращены в
RED->GREEN; тесты дублей, null/NaT/non-finite, panel, сортировки,
единиц времени, точек на границах окна. Старые научные kernels не
переписываются (изменяется только presentation-слой chart_data).

Правила, фиксируемые сюитой:
  1. Лестница наблюдений честная: input_count -> valid_count ->
     displayed_count; причины исключений (bad_date / missing_value /
     non_finite) сходятся в сумму: input == valid + исключённые.
     Исключённые строки НЕ теряются молча (проба A).
  2. Числовая временная ось: каждая точка несёт t = epoch-миллисекунды
     UTC при прежнем x (ISO-строка); date-only/годовые данные не
     сдвигаются из-за таймзоны (наивные даты интерпретируются как UTC,
     tz-aware конвертируются в UTC честно).
  3. Разрывы не превращаются в непрерывный сигнал: границы gaps
     определяются ЯВНЫМ правилом (интервал > 1.5 x медианный интервал),
     сообщаются отдельно от точек данных (points не содержат служебных
     null-маркеров -- frozen-слой получает только подлинные наблюдения).
  4. Дубли одной даты (панельные данные): render_mode="scatter",
     сырые точки БЕЗ агрегации/усреднения/соединения сущностей;
     утверждение о разрывах при дублях не выдаётся (частота не
     подтверждена без entity-семантики).
  5. LTTB при сэмплинге сохраняет границы gap (последняя точка до
     разрыва и первая после), глобальные экстремумы, IQR-выбросы,
     первую/последнюю точки ряда; lttb_kept_count/forced_extra_count
     сообщаются фактически.
  6. Сортировка стабильная (mergesort) -- детерминированный порядок
     строк с одинаковой датой; was_resorted сохраняет прежнюю семантику.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from apps.api.chart_data import (  # noqa: E402
    FULL_POINTS_THRESHOLD,
    GAP_RATIO_THRESHOLD,
    MIN_INTERVALS_FOR_GAP,
    build_timeseries_points,
)


def _epoch_ms(year: int, month: int, day: int) -> int:
    """Epoch-миллисекунды UTC полуночи указанной даты -- эталон для
    числовой оси (та же формула, что Date.UTC в браузере)."""
    return int((pd.Timestamp(f"{year:04d}-{month:02d}-{day:02d}T00:00:00").value) // 10**6)


class ProbeAExclusionsAndGap(unittest.TestCase):
    """Проба A (§4): даты '2020-01-01, 2020-01-02, 2020-02-01, bad' и
    значения '1, null, 3, 4'. Раньше: две точки, original_count=2,
    БЕЗ сведений об исключённых строках и БЕЗ gap-маркера."""

    def setUp(self) -> None:
        self.dates = pd.Series(["2020-01-01", "2020-01-02", "2020-02-01", "bad"])
        self.values = pd.Series([1.0, None, 3.0, 4.0])
        self.r = build_timeseries_points(self.dates, self.values)

    def test_input_count_counts_all_source_rows(self):
        self.assertEqual(self.r["input_count"], 4)

    def test_valid_count_and_exclusions_ledger_adds_up(self):
        self.assertEqual(self.r["valid_count"], 2)
        self.assertEqual(self.r["excluded_bad_date"], 1)
        self.assertEqual(self.r["excluded_missing_value"], 1)
        self.assertEqual(
            self.r["input_count"],
            self.r["valid_count"]
            + self.r["excluded_bad_date"]
            + self.r["excluded_missing_value"]
            + self.r["excluded_non_finite_value"],
        )

    def test_original_count_backcompat_is_valid_count(self):
        self.assertEqual(self.r["original_count"], self.r["valid_count"])
        self.assertEqual(self.r["original_count"], 2)

    def test_points_contain_only_real_observations(self):
        # points -- ТОЛЬКО подлинные наблюдения, без служебных null-маркеров
        self.assertEqual(len(self.r["points"]), 2)
        self.assertTrue(all(p["y"] is not None for p in self.r["points"]))

    def test_gap_detected_by_explicit_rule(self):
        # Тот же ряд БЕЗ null-значения (3 валидные пары, 2 интервала):
        # 2020-01-02 -> 2020-02-01 -- интервал 30 дней против медианного 1 дня
        r = build_timeseries_points(
            pd.Series(["2020-01-01", "2020-01-02", "2020-02-01", "bad"]),
            pd.Series([1.0, 2.0, 3.0, 4.0]),
        )
        gaps = r["gaps"]
        self.assertEqual(len(gaps), 1)
        gap = gaps[0]
        self.assertEqual(gap["prev_x"], "2020-01-02T00:00:00")
        self.assertEqual(gap["next_x"], "2020-02-01T00:00:00")
        self.assertAlmostEqual(gap["interval_days"], 30.0, places=6)
        self.assertGreater(gap["ratio"], GAP_RATIO_THRESHOLD)

    def test_gap_with_null_row_dropped_no_false_claim(self):
        # Проба A как есть: null-значение выбрасывает строку 01-02,
        # остаётся ОДИН интервал (01-01 -> 02-01) -- правило не определено,
        # честное отсутствие утверждения о разрывах (не выдумка по 2 точкам)
        self.assertEqual(self.r["gaps"], [])
        self.assertIsNone(self.r["gap_rule"])
        self.assertIsNone(self.r["median_interval_days"])

    def test_gap_rule_reported_explicitly(self):
        r = build_timeseries_points(
            pd.Series(["2020-01-01", "2020-01-02", "2020-02-01", "bad"]),
            pd.Series([1.0, 2.0, 3.0, 4.0]),
        )
        self.assertIsNotNone(r["gap_rule"])
        self.assertIn("1.5", r["gap_rule"])
        self.assertAlmostEqual(r["median_interval_days"], 15.5, places=6)


class ProbeBDuplicatesPanel(unittest.TestCase):
    """Проба B (§4): дубли дат '01.01, 01.01, 01.02, 01.02' со значениями
    '1, 100, 2, 200'. Раньше: четыре точки одной линии без какого-либо
    различения повторного наблюдения и разных сущностей."""

    def setUp(self) -> None:
        self.dates = pd.Series(
            pd.to_datetime(["2020-01-01", "2020-01-01", "2020-01-02", "2020-01-02"])
        )
        self.values = pd.Series([1.0, 100.0, 2.0, 200.0])
        self.r = build_timeseries_points(self.dates, self.values)

    def test_duplicate_counts_honest(self):
        self.assertEqual(self.r["duplicate_date_count"], 2)
        self.assertEqual(self.r["duplicate_row_count"], 4)

    def test_render_mode_scatter(self):
        self.assertEqual(self.r["render_mode"], "scatter")

    def test_no_aggregation_no_averaging(self):
        # все четыре сырых значения присутствуют как есть; среднее НЕ вычислено
        ys = sorted(p["y"] for p in self.r["points"])
        self.assertEqual(ys, [1.0, 2.0, 100.0, 200.0])
        self.assertEqual(len(self.r["points"]), 4)

    def test_no_gap_claims_without_confirmed_frequency(self):
        # панельные данные: частота не подтверждена -> разрывы НЕ объявляются
        self.assertEqual(self.r["gaps"], [])
        self.assertIsNone(self.r["median_interval_days"])
        self.assertIsNone(self.r["gap_rule"])

    def test_line_mode_when_dates_unique(self):
        r = build_timeseries_points(
            pd.Series(pd.date_range("2020-01-01", periods=6, freq="D")),
            pd.Series([1.0, 2.0, 3.0, 4.0, 5.0, 6.0]),
        )
        self.assertEqual(r["duplicate_date_count"], 0)
        self.assertEqual(r["duplicate_row_count"], 0)
        self.assertEqual(r["render_mode"], "line")


class NumericTimeAxis(unittest.TestCase):
    """Числовая временная ось: t = epoch-миллисекунды UTC при прежнем x."""

    def test_t_is_utc_epoch_ms_for_date_only_strings(self):
        r = build_timeseries_points(
            pd.Series(["2020-01-01", "2020-01-02"]),
            pd.Series([1.0, 2.0]),
        )
        self.assertEqual(r["points"][0]["t"], _epoch_ms(2020, 1, 1))
        self.assertEqual(r["points"][1]["t"], _epoch_ms(2020, 1, 2))
        # x остаётся прежним ISO-форматом (обратная совместимость)
        self.assertEqual(r["points"][0]["x"], "2020-01-01T00:00:00")

    def test_year_only_not_collapsed_to_1970(self):
        years = pd.Series(list(range(1994, 2024)))
        r = build_timeseries_points(years, pd.Series(np.arange(30, dtype=float)))
        self.assertEqual(r["points"][0]["t"], _epoch_ms(1994, 1, 1))
        self.assertEqual(r["points"][-1]["t"], _epoch_ms(2023, 1, 1))

    def test_tz_aware_dates_converted_to_utc_epoch(self):
        dates = pd.Series(pd.to_datetime(
            ["2020-01-01 03:00:00", "2020-01-02 03:00:00"]
        )).dt.tz_localize("Europe/Moscow")
        r = build_timeseries_points(dates, pd.Series([1.0, 2.0]))
        # 03:00 MSK == 00:00 UTC
        self.assertEqual(r["points"][0]["t"], _epoch_ms(2020, 1, 1))
        self.assertEqual(r["points"][1]["t"], _epoch_ms(2020, 1, 2))

    def test_t_is_monotonic_after_sort(self):
        dates = pd.Series(pd.to_datetime(["2020-01-03", "2020-01-01", "2020-01-02"]))
        r = build_timeseries_points(dates, pd.Series([3.0, 1.0, 2.0]))
        ts = [p["t"] for p in r["points"]]
        self.assertEqual(ts, sorted(ts))


class TimeKind(unittest.TestCase):
    """Честная маркировка единиц времени (без фабрикации)."""

    def test_year_only(self):
        r = build_timeseries_points(
            pd.Series([1994, 1995, 1996]), pd.Series([1.0, 2.0, 3.0])
        )
        self.assertEqual(r["time_kind"], "year_only")

    def test_date_only(self):
        r = build_timeseries_points(
            pd.Series(["2020-01-01", "2020-03-15", "2020-07-01"]),
            pd.Series([1.0, 2.0, 3.0]),
        )
        self.assertEqual(r["time_kind"], "date_only")

    def test_datetime_with_time(self):
        r = build_timeseries_points(
            pd.Series(pd.to_datetime(["2020-01-01 08:30", "2020-01-01 09:30"])),
            pd.Series([1.0, 2.0]),
        )
        self.assertEqual(r["time_kind"], "datetime")

    def test_native_datetime_dtype(self):
        r = build_timeseries_points(
            pd.Series(pd.date_range("2020-01-01", periods=4, freq="6h")),
            pd.Series([1.0, 2.0, 3.0, 4.0]),
        )
        self.assertEqual(r["time_kind"], "datetime")

    def test_tz_aware(self):
        dates = pd.Series(pd.to_datetime(["2020-01-01", "2020-01-02"])).dt.tz_localize("UTC")
        r = build_timeseries_points(dates, pd.Series([1.0, 2.0]))
        self.assertEqual(r["time_kind"], "tz_aware")

    def test_unknown_when_no_valid_dates(self):
        r = build_timeseries_points(pd.Series(["x", "y"]), pd.Series([1.0, 2.0]))
        self.assertEqual(r["time_kind"], "unknown")


class ExclusionsNonFinite(unittest.TestCase):
    """null/NaT/non-finite -- раздельные честные причины."""

    def test_non_finite_values_excluded_with_reason(self):
        r = build_timeseries_points(
            pd.Series(pd.date_range("2020-01-01", periods=4, freq="D")),
            pd.Series([1.0, np.inf, -np.inf, 3.0]),
        )
        self.assertEqual(r["valid_count"], 2)
        self.assertEqual(r["excluded_non_finite_value"], 2)
        ys = [p["y"] for p in r["points"]]
        self.assertEqual(ys, [1.0, 3.0])

    def test_all_excluded_returns_empty_honest(self):
        r = build_timeseries_points(pd.Series(["x", None]), pd.Series([1.0, 2.0]))
        self.assertEqual(r["points"], [])
        self.assertEqual(r["input_count"], 2)
        self.assertEqual(r["valid_count"], 0)
        self.assertEqual(r["excluded_bad_date"], 2)

    def test_nat_and_none_values(self):
        r = build_timeseries_points(
            pd.Series(pd.to_datetime([None, "2020-01-02", "2020-01-03"])),
            pd.Series([None, None, 3.0]),
        )
        self.assertEqual(r["excluded_bad_date"], 1)
        self.assertEqual(r["excluded_missing_value"], 1)
        self.assertEqual(r["valid_count"], 1)


class GapsDetection(unittest.TestCase):
    """Разрывы: явное правило, честные границы, отсутствие ложных срабатываний."""

    def test_regular_daily_no_false_gaps(self):
        r = build_timeseries_points(
            pd.Series(pd.date_range("2020-01-01", periods=60, freq="D")),
            pd.Series(np.arange(60, dtype=float)),
        )
        self.assertEqual(r["gaps"], [])
        self.assertEqual(r["median_interval_days"], 1.0)

    def test_single_missing_day_is_gap(self):
        dates = pd.Series(pd.date_range("2020-01-01", periods=30, freq="D").delete(15))
        r = build_timeseries_points(dates, pd.Series(np.arange(29, dtype=float)))
        self.assertEqual(len(r["gaps"]), 1)
        self.assertEqual(r["gaps"][0]["prev_x"], "2020-01-15T00:00:00")
        self.assertEqual(r["gaps"][0]["next_x"], "2020-01-17T00:00:00")
        self.assertAlmostEqual(r["gaps"][0]["interval_days"], 2.0, places=6)

    def test_missing_year_in_year_only_data(self):
        years = [y for y in range(2000, 2011) if y != 2005]
        r = build_timeseries_points(
            pd.Series(years), pd.Series(np.arange(len(years), dtype=float))
        )
        self.assertEqual(len(r["gaps"]), 1)
        self.assertEqual(r["gaps"][0]["prev_x"], "2004-01-01T00:00:00")
        self.assertEqual(r["gaps"][0]["next_x"], "2006-01-01T00:00:00")
        # 2004 високосный (366) + 2005 (365) = 731 день
        self.assertAlmostEqual(r["gaps"][0]["interval_days"], 731.0, places=0)

    def test_too_few_intervals_no_gap_claims(self):
        # один интервал: правило не определено -- честное отсутствие утверждения
        r = build_timeseries_points(
            pd.Series(pd.date_range("2020-01-01", periods=2, freq="D")),
            pd.Series([1.0, 2.0]),
        )
        self.assertEqual(r["gaps"], [])
        self.assertIsNone(r["median_interval_days"])

    def test_gap_structure_carries_epoch_fields(self):
        dates = pd.Series(pd.date_range("2020-01-01", periods=30, freq="D").delete(15))
        r = build_timeseries_points(dates, pd.Series(np.arange(29, dtype=float)))
        gap = r["gaps"][0]
        self.assertEqual(gap["prev_t"], _epoch_ms(2020, 1, 15))
        self.assertEqual(gap["next_t"], _epoch_ms(2020, 1, 17))


class LTTBGapBoundaries(unittest.TestCase):
    """LTTB не скрывает границы gap; точек на границах окна касаемся
    первой/последней точками ряда; counts сэмплинга честные."""

    def _series_with_gap(self):
        # 4000 ежедневных позиций с пропуском 500 дней посередине:
        # индексы 2000..2499 удалены; границы -- позиции 1999 и 2500
        n = FULL_POINTS_THRESHOLD + 1000
        full_idx = pd.date_range("2020-01-01", periods=n, freq="D")
        prev_boundary = full_idx[1999]
        next_boundary = full_idx[2500]
        idx = pd.Series(full_idx.delete(range(2000, 2500)))
        return idx, pd.Series(np.arange(len(idx), dtype=float)), prev_boundary, next_boundary

    def test_gap_boundaries_preserved_when_sampled(self):
        dates, values, prev_b, next_b = self._series_with_gap()
        r = build_timeseries_points(dates, values)
        self.assertTrue(r["sampled"])
        xs = {p["x"] for p in r["points"]}
        self.assertIn(prev_b.isoformat(), xs)  # последняя точка перед разрывом
        self.assertIn(next_b.isoformat(), xs)  # первая точка после разрыва
        # границы действительно являются границами обнаруженного gap
        self.assertEqual(r["gaps"][0]["prev_x"], prev_b.isoformat())
        self.assertEqual(r["gaps"][0]["next_x"], next_b.isoformat())

    def test_first_and_last_points_always_kept(self):
        dates, values, _prev_b, _next_b = self._series_with_gap()
        r = build_timeseries_points(dates, values)
        xs = [p["x"] for p in r["points"]]
        self.assertEqual(xs[0], "2020-01-01T00:00:00")
        self.assertEqual(xs[-1], dates.iloc[-1].isoformat())  # последняя точка ряда

    def test_sampling_counts_reported_factually(self):
        dates, values, _prev_b, _next_b = self._series_with_gap()
        r = build_timeseries_points(dates, values)
        self.assertIsNotNone(r["lttb_kept_count"])
        self.assertGreaterEqual(r["lttb_kept_count"], 2)
        self.assertEqual(r["displayed_count"], len(r["points"]))
        # честная арифметика: displayed == LTTB-выбор + добавленные точки
        self.assertEqual(
            r["displayed_count"], r["lttb_kept_count"] + r["forced_extra_count"]
        )
        self.assertGreaterEqual(r["forced_extra_count"], 1)

    def test_unsampled_counts_are_honest(self):
        r = build_timeseries_points(
            pd.Series(pd.date_range("2020-01-01", periods=50, freq="D")),
            pd.Series(np.arange(50, dtype=float)),
        )
        self.assertFalse(r["sampled"])
        self.assertIsNone(r["lttb_kept_count"])
        self.assertEqual(r["displayed_count"], len(r["points"]))
        self.assertEqual(r["displayed_count"], r["valid_count"])


class SortingStability(unittest.TestCase):
    """Сортировка стабильная -- детерминированный порядок дублей."""

    def test_stable_order_for_same_date_rows(self):
        dates = pd.Series(pd.to_datetime(["2020-01-02", "2020-01-01", "2020-01-02"]))
        values = pd.Series([10.0, 5.0, 20.0])
        r = build_timeseries_points(dates, values)
        self.assertTrue(r["was_resorted"])
        # после стабильной сортировки строки одной даты сохраняют исходный порядок
        self.assertEqual([p["y"] for p in r["points"]], [5.0, 10.0, 20.0])

    def test_resorted_flag_semantics_unchanged(self):
        r = build_timeseries_points(
            pd.Series(pd.date_range("2020-01-01", periods=5, freq="D")),
            pd.Series(np.arange(5, dtype=float)),
        )
        self.assertFalse(r["was_resorted"])


class PayloadShape(unittest.TestCase):
    """Форма payload: сериализуемость и типы (frozen-слой и HTTP)."""

    def test_points_types(self):
        r = build_timeseries_points(
            pd.Series(["2020-01-01", "2020-01-02"]), pd.Series([1, 2])
        )
        for p in r["points"]:
            self.assertIsInstance(p["x"], str)
            self.assertIsInstance(p["t"], int)
            self.assertIsInstance(p["y"], float)

    def test_gap_payload_types(self):
        dates = pd.Series(pd.date_range("2020-01-01", periods=30, freq="D").delete(15))
        r = build_timeseries_points(dates, pd.Series(np.arange(29, dtype=float)))
        gap = r["gaps"][0]
        self.assertIsInstance(gap["prev_t"], int)
        self.assertIsInstance(gap["next_t"], int)
        self.assertIsInstance(gap["interval_days"], float)
        self.assertIsInstance(gap["ratio"], float)

    def test_constants_documented_and_finite(self):
        self.assertGreater(GAP_RATIO_THRESHOLD, 1.0)
        self.assertGreaterEqual(MIN_INTERVALS_FOR_GAP, 2)


if __name__ == "__main__":
    unittest.main()
