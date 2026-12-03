# apps/api/chart_data.py
"""
Подготовка данных для графиков распределения (точечный график / гистограмма /
KDE) -- пункт 3 контракта вкладки «Загрузка» (см. TsAnalysisUpload.tsx).

Живёт в apps/api, а не в app/core/*, сознательно: это presentation-логика
конкретно для Recharts на фронтенде (сэмплинг под лимит точек в браузере,
формат {x,y}), а не аналитическая формула вроде calculate_ts_passport --
не нарушает "app/core не переписывается" из docs/MIGRATION_ARCHITECTURE.md.

Согласовано с тимлидом (2026-08-14):
  - scatter: полный набор точек до FULL_POINTS_THRESHOLD, выше --
    LTTB-сэмплинг (Largest-Triangle-Three-Buckets, а не "каждый N-й" --
    последний искажает форму ряда и может полностью потерять пики).
  - обязательно сохраняются глобальные min/max и IQR-выбросы поверх LTTB,
    чтобы сэмплинг не прятал экстремумы (тот же риск, что и с "каждым N-м").
  - zoom: эндпоинт принимает start/end (позиция в очищенном от NaN ряде) --
    более узкий диапазон, поэтому отдаётся с более высоким разрешением.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats as scipy_stats

from app.data.detectors import smart_to_datetime

# ── Константы адаптивного сэмплинга (согласовано с тимлидом) ──
FULL_POINTS_THRESHOLD = 3000  # до этого числа точек -- рисуем все, без сэмплинга
TARGET_SAMPLED_POINTS = 1500  # целевое число точек после LTTB
MAX_ZOOM_POINTS = 5000  # защитный потолок даже при явном zoom-запросе диапазона

# ── SVIS-03: временная геометрия (upgrade_science_visual.md §6) ──
# Разрывы (gaps): ЯВНОЕ правило, сообщаемое клиенту в gap_rule --
# интервал между соседними датами считается разрывом, если он больше
# GAP_RATIO_THRESHOLD x медианного интервала. Границы gap -- это факт
# отсутствия данных между двумя подлинными наблюдениями, а не выдумка;
# правило единообразно применяется и полностью раскрыто в ответе.
GAP_RATIO_THRESHOLD = 1.5
# Медиана считается минимум по этому числу интервалов: при одном
# интервале правило не определено -- честное отсутствие утверждения
# о разрывах (gap_rule=None, median_interval_days=None).
MIN_INTERVALS_FOR_GAP = 2

# ── Вторичные потолки detail_level=expanded (Task 97.3, Этап 3) ──
# spec_max_graf_fix.md §6.2/§7.4: раскрытие графика даёт более плотную
# отрисовку БЕЗ изменения методологии расчёта -- различается только объём
# отдаваемых для отображения точек. Потолки -- явные тестируемые константы
# (по аналогии с бюджетом PELT-сетки Task 76 MAX_PELT_GRID_POINTS),
# чтобы не провоцировать регресс времени ответа/памяти на render.com.
EXPANDED_FULL_POINTS_THRESHOLD = 6000  # expanded: полный ряд до этого порога
EXPANDED_TARGET_SAMPLED_POINTS = 3000  # expanded: целевое число точек после LTTB

DEFAULT_HISTOGRAM_BINS = 30
KDE_CURVE_POINTS = 200
IQR_OUTLIER_MULTIPLIER = 1.5  # тот же множитель, что и в get_dataset_stats/validation/outliers.py


def _lttb_indices(x: np.ndarray, y: np.ndarray, target: int) -> np.ndarray:
    """Largest-Triangle-Three-Buckets: возвращает ИНДЕКСЫ точек, которые
    нужно оставить, downsample'я (x, y) до `target` точек.

    Алгоритм (Sveinn Steinarsson, 2013) сохраняет визуальную форму ряда
    лучше, чем равномерное прореживание "каждый N-й" -- каждая точка
    выбирается так, чтобы максимизировать площадь треугольника с соседними
    уже выбранными точками, то есть предпочитаются точки, дающие наибольшее
    визуальное отклонение (пики, изломы), а не просто равноотстоящие.

    Первая и последняя точка сохраняются всегда.
    """
    n = len(x)
    if target >= n or target <= 2:
        return np.arange(n)

    # Точки разбиваются на `target - 2` бакета (первая/последняя вне бакетов)
    bucket_size = (n - 2) / (target - 2)
    indices = np.empty(target, dtype=np.int64)
    indices[0] = 0
    indices[-1] = n - 1

    a = 0  # индекс точки, выбранной в предыдущем шаге
    for i in range(target - 2):
        bucket_start = int(np.floor(i * bucket_size)) + 1
        bucket_end = int(np.floor((i + 1) * bucket_size)) + 1
        bucket_end = min(bucket_end, n - 1)
        if bucket_start >= bucket_end:
            bucket_end = bucket_start + 1

        # Среднее следующего бакета -- нужно для площади треугольника
        next_start = bucket_end
        next_end = int(np.floor((i + 2) * bucket_size)) + 1
        next_end = min(next_end, n)
        next_start = min(next_start, n - 1)
        if next_start >= next_end:
            avg_x, avg_y = x[n - 1], y[n - 1]
        else:
            avg_x = x[next_start:next_end].mean()
            avg_y = y[next_start:next_end].mean()

        px, py = x[a], y[a]
        bucket_x = x[bucket_start:bucket_end]
        bucket_y = y[bucket_start:bucket_end]
        # Площадь треугольника (px,py) - (bucket точка) - (avg_x,avg_y),
        # векторизовано по всем точкам бакета сразу.
        areas = np.abs(
            (px - avg_x) * (bucket_y - py) - (px - bucket_x) * (avg_y - py)
        ) * 0.5
        best_local = int(np.argmax(areas))
        chosen = bucket_start + best_local
        indices[i + 1] = chosen
        a = chosen

    return np.unique(indices)  # np.unique попутно сортирует


def _iqr_outlier_positions(y: np.ndarray) -> np.ndarray:
    """Позиции (не значения) точек-выбросов по правилу IQR -- тот же
    множитель 1.5, что и в get_dataset_stats (q1/q3) и
    validation/outliers.py::detect_outliers(method="iqr"). Не вызывает
    detect_outliers напрямую: та функция рассчитана на полноценный
    Validation-отчёт (config из YAML, sklearn IsolationForest, индексы
    исходного df) -- для лёгкого "не потерять пик при сэмплинге на
    Загрузке" достаточно самой формулы IQR-границ."""
    if len(y) < 4:
        return np.array([], dtype=np.int64)
    q1, q3 = np.percentile(y, [25, 75])
    iqr = q3 - q1
    if iqr == 0:
        return np.array([], dtype=np.int64)
    lower = q1 - IQR_OUTLIER_MULTIPLIER * iqr
    upper = q3 + IQR_OUTLIER_MULTIPLIER * iqr
    return np.where((y < lower) | (y > upper))[0]


def _is_tz_aware(series: pd.Series) -> bool:
    """dtypes с таймзоной (pandas 2.x: DatetimeTZDtype)."""
    try:
        return isinstance(series.dtype, pd.DatetimeTZDtype)
    except (AttributeError, TypeError):
        return False


def _detect_time_kind(raw_dates: pd.Series, parsed: pd.Series) -> str:
    """Честная маркировка единиц времени -- по фактическому паттерну
    валидных дат, без фабрикации:
      - "tz_aware"  -- исходная колонка несёт таймзону (ось рендерится в UTC);
      - "datetime"  -- исходный datetime-dtype либо есть ненулевое время суток;
      - "year_only" -- все валидные даты -- полночь 1 января и годы различны
        (например, конвертированная колонка целых годов 1994..2023);
      - "date_only" -- все валидные даты -- полночь, но есть не-1 января
        (строчные даты без времени);
      - "unknown"   -- ни одной валидной даты.
    Любой из видов рендерится на числовой оси UTC -- date-only/годовые
    метки не сдвигаются из-за таймзоны браузера/машины (SVIS-03)."""
    if parsed.notna().sum() == 0:
        return "unknown"
    if _is_tz_aware(raw_dates):
        return "tz_aware"
    if pd.api.types.is_datetime64_any_dtype(raw_dates):
        return "datetime"
    valid = parsed.dropna()
    midnight = (valid.dt.hour.eq(0) & valid.dt.minute.eq(0) & valid.dt.second.eq(0)).all()
    if not midnight:
        return "datetime"
    jan1 = (valid.dt.month.eq(1) & valid.dt.day.eq(1)).all()
    if jan1 and valid.dt.year.nunique() > 1:
        return "year_only"
    return "date_only"


def _epoch_ms_utc(ts: pd.Series) -> pd.Series:
    """Epoch-миллисекунды UTC для числовой оси. Наивные даты
    интерпретируются как UTC (их .value и так отсчитывается от epoch --
    никакого локального сдвига); tz-aware конвертируются в UTC явно.
    Числовой t -- та же единица, что Date.UTC()/Date.getTime() в
    браузере, поэтому экранный рендер детерминирован независимо от
    таймзоны машины."""
    if _is_tz_aware(ts):
        ts = ts.dt.tz_convert("UTC").dt.tz_localize(None)
    return (ts.astype("int64") // 10**6).astype("int64")


def _detect_gaps(dates_ns: np.ndarray) -> tuple[list[dict], float | None]:
    """Разрывы по ЯВНОМУ правилу: interval > 1.5 x медианный интервал.
    Возвращает (gaps, median_interval_days). При < MIN_INTERVALS_FOR_GAP
    интервалов правило не определено -- честное отсутствие утверждения
    (пустой список, None), НЕ нулевой медианы и НЕ fabricated gaps."""
    intervals = np.diff(dates_ns)
    if len(intervals) < MIN_INTERVALS_FOR_GAP:
        return [], None
    median_ns = float(np.median(intervals))
    if median_ns <= 0:
        return [], None
    threshold_ns = median_ns * GAP_RATIO_THRESHOLD
    day_ns = 86_400_000_000_000.0
    gaps: list[dict] = []
    for i in range(len(intervals)):
        if intervals[i] > threshold_ns:
            gaps.append({
                "prev_x": None,  # заполняется вызывающей стороной (ISO)
                "next_x": None,
                "prev_t": int(dates_ns[i] // 10**6),
                "next_t": int(dates_ns[i + 1] // 10**6),
                "interval_days": float(intervals[i] / day_ns),
                "ratio": float(intervals[i] / median_ns),
            })
    return gaps, median_ns / day_ns


def build_timeseries_points(
    dates: pd.Series,
    values: pd.Series,
    max_points: int = TARGET_SAMPLED_POINTS,
    full_threshold: int = FULL_POINTS_THRESHOLD,
) -> dict:
    """Точки для линейного графика исследуемого признака (x = реальная
    дата, не позиция) -- остановка «График» вкладки «Загрузка», между
    «Превью датасета» и «Распределение» (согласовано с тимлидом
    2026-08-14). В отличие от build_scatter_series (x=позиция в
    очищенном ряде -- для точечного графика распределения), здесь x --
    подлинная временная ось, обязательная для честного line chart.

    SVIS-03 (upgrade_science_visual.md §6) -- правильная временная
    геометрия, пропуски и панель; прежние ключи ответа сохранены
    (обратная совместимость фронта/frozen-слоя), добавлены:

      - числовая временная ось: каждая точка несёт t = epoch-миллисекунды
        UTC при прежнем x (ISO-строка). Экранный рендер обязан строить
        XAxis type="number" по t -- тогда реальные интервалы времени
        сохраняются (категориальная ось Recharts рисовала неравные
        интервалы равными), а date-only/годовые метки не сдвигаются
        из-за таймзоны браузера;
      - лестница наблюдений: input_count (исходные строки) ->
        valid_count (валидные пары) -> displayed_count (точки на экране);
        причины исключений раздельны и в сумме дают input_count:
        excluded_bad_date (дата не парсится), excluded_missing_value
        (значение null/NaN), excluded_non_finite_value (+/-inf);
        nothing dropped silently (проба A §4);
      - разрывы: gaps по ЯВНОМУ правилу «интервал > 1.5 x медианный
        интервал» (gap_rule/median_interval_days сообщаются фактически);
        points содержат ТОЛЬКО подлинные наблюдения -- служебные
        null-маркеры не добавляются, чтобы frozen-слой (visual_result)
        получал чистые данные; фронт строит визуальный разрыв по gaps;
      - дубли дат (панельные данные): duplicate_date_count /
        duplicate_row_count и render_mode: "line" при уникальных датах,
        "scatter" при дублях -- точки рисуются без соединения, БЕЗ
        неявной средней и без соединения разных сущностей (проба B §4);
        при дублях утверждение о разрывах НЕ выдаётся (частота не
        подтверждена без entity-семантики);
      - сэмплинг: LTTB дополнительно сохраняет границы gap (последняя
        точка до разрыва и первая после -- разрыв не «зарастает»),
        lttb_kept_count / forced_extra_count сообщаются фактически.

    dates/values -- ОДИНАКОВОЙ длины, выровненные по позиции. Сортировка
    СТАБИЛЬНАЯ (mergesort): порядок строк с одинаковой датой сохраняется
    детерминированно; was_resorted=True, если исходный порядок строк был
    не хронологическим (честно сообщить фронту/аналитику, а не молча
    переставить).

    smart_to_datetime (не голый pd.to_datetime) -- РЕГРЕСС-БАГ (найден
    пользователем 2026-08-14): голый pd.to_datetime(1994) без format
    трактует число как наносекунды с эпохи Unix -- для "годовых" колонок
    (int64, напр. Year: 1994..2023) ВСЕ точки схлопывались в 01.01.1970
    на линейном графике. smart_to_datetime определяет реальный формат
    (year_only/unix_s/...) и конвертирует правильно."""
    input_count = int(len(dates))
    # Паритет со старым поведением: DatetimeIndex/ndarray допустимы
    if not isinstance(dates, pd.Series):
        dates = pd.Series(dates)
    if not isinstance(values, pd.Series):
        values = pd.Series(values)
    parsed_dates = smart_to_datetime(dates)
    numeric_values = pd.to_numeric(values, errors="coerce")

    bad_date_mask = parsed_dates.isna().to_numpy()
    missing_value_mask = (~bad_date_mask) & numeric_values.isna().to_numpy()
    finite_values = numeric_values.to_numpy(dtype=float, na_value=np.nan) \
        if hasattr(numeric_values, "to_numpy") else np.asarray(numeric_values, dtype=float)
    non_finite_mask = np.zeros(input_count, dtype=bool)
    non_finite_mask[~bad_date_mask & ~missing_value_mask] = ~np.isfinite(
        finite_values[~bad_date_mask & ~missing_value_mask]
    )
    valid_mask = ~(bad_date_mask | missing_value_mask | non_finite_mask)

    excluded_bad_date = int(bad_date_mask.sum())
    excluded_missing_value = int(missing_value_mask.sum())
    excluded_non_finite_value = int(non_finite_mask.sum())
    valid_count = int(valid_mask.sum())

    honest_empty = {
        "points": [], "sampled": False, "sampling_method": None,
        "original_count": valid_count, "observed_start": None, "observed_end": None, "selected_count": valid_count, "was_resorted": False,
        "input_count": input_count, "valid_count": valid_count,
        "excluded_bad_date": excluded_bad_date,
        "excluded_missing_value": excluded_missing_value,
        "excluded_non_finite_value": excluded_non_finite_value,
        "time_kind": _detect_time_kind(dates, parsed_dates),
        "duplicate_date_count": 0, "duplicate_row_count": 0,
        "render_mode": "line",
        "gaps": [], "gap_rule": None, "median_interval_days": None,
        "displayed_count": 0,
        "lttb_kept_count": None, "forced_extra_count": 0,
    }
    if valid_count == 0:
        return honest_empty

    df = pd.DataFrame({
        "date": parsed_dates[valid_mask].reset_index(drop=True),
        "value": numeric_values[valid_mask].reset_index(drop=True),
    })
    # СТАБИЛЬНАЯ сортировка: порядок строк с одинаковой датой сохраняется
    was_resorted = not df["date"].is_monotonic_increasing
    df = df.sort_values("date", kind="mergesort").reset_index(drop=True)

    t_ms = _epoch_ms_utc(df["date"])
    time_kind = _detect_time_kind(dates, parsed_dates)

    # ── Дубли дат (панельные данные): честные счётчики и режим ──
    date_counts = df["date"].value_counts()
    duplicate_date_count = int((date_counts > 1).sum())
    duplicate_row_count = int(date_counts[date_counts > 1].sum())
    render_mode = "scatter" if duplicate_date_count > 0 else "line"

    # ── Разрывы: только при уникальных датах (частота подтверждаема) ──
    gaps: list[dict] = []
    median_interval_days: float | None = None
    gap_rule: str | None = None
    dates_ns = None
    date_index: dict[int, int] = {}
    if render_mode == "line":
        dates_ns = df["date"].to_numpy(dtype="datetime64[ns]").astype("int64")
        date_index = {int(ts // 10**6): i for i, ts in enumerate(dates_ns)}
        gaps, median_interval_days = _detect_gaps(dates_ns)
        # ISO-строки границ разрыва -- по подлинным соседним датам
        for gap in gaps:
            gap["prev_x"] = df["date"].iloc[date_index[gap["prev_t"]]].isoformat()
            gap["next_x"] = df["date"].iloc[date_index[gap["next_t"]]].isoformat()
        if gaps or median_interval_days is not None:
            gap_rule = (
                f"интервал > {GAP_RATIO_THRESHOLD} x медианный интервал "
                f"(медиана {median_interval_days:.3g} дн.)"
            )

    def _point(i: int) -> dict:
        return {
            "x": df["date"].iloc[i].isoformat(),
            "t": int(t_ms.iloc[i]),
            "y": float(df["value"].iloc[i]),
        }

    n = valid_count
    if n <= full_threshold:
        points = [_point(i) for i in range(n)]
        return {
            "points": points, "sampled": False, "sampling_method": None,
            "original_count": n, "observed_start": int(t_ms.iloc[0]), "observed_end": int(t_ms.iloc[-1]), "selected_count": n, "was_resorted": was_resorted,
            "input_count": input_count, "valid_count": n,
            "excluded_bad_date": excluded_bad_date,
            "excluded_missing_value": excluded_missing_value,
            "excluded_non_finite_value": excluded_non_finite_value,
            "time_kind": time_kind,
            "duplicate_date_count": duplicate_date_count,
            "duplicate_row_count": duplicate_row_count,
            "render_mode": render_mode,
            "gaps": gaps, "gap_rule": gap_rule,
            "median_interval_days": median_interval_days,
            "displayed_count": len(points),
            "lttb_kept_count": None, "forced_extra_count": 0,
        }

    # Тот же LTTB + сохранение экстремумов/выбросов, что и в
    # build_scatter_series, только x -- наносекундные timestamp (число,
    # нужное _lttb_indices), не позиция. SVIS-03: границы gap добавлены
    # к forced extras -- сэмплинг не должен «зарастать» разрыв (последняя
    # точка до разрыва и первая после остаются на экране).
    x_numeric = df["date"].to_numpy(dtype="datetime64[ns]").astype("int64").astype(float)
    y = df["value"].to_numpy(dtype=float)

    kept = _lttb_indices(x_numeric, y, max_points)
    forced = {int(np.argmin(y)), int(np.argmax(y))}
    forced.update(int(i) for i in _iqr_outlier_positions(y))
    if gaps:
        for gap in gaps:
            for key in ("prev_t", "next_t"):
                idx = date_index.get(gap[key])
                if idx is not None:
                    forced.add(idx)
    all_indices = np.union1d(kept, np.array(sorted(forced), dtype=np.int64))

    points = [_point(i) for i in all_indices]
    return {
        "points": points, "sampled": True, "sampling_method": "lttb",
        "original_count": n, "observed_start": int(t_ms.iloc[0]), "observed_end": int(t_ms.iloc[-1]), "selected_count": n, "was_resorted": was_resorted,
        "input_count": input_count, "valid_count": n,
        "excluded_bad_date": excluded_bad_date,
        "excluded_missing_value": excluded_missing_value,
        "excluded_non_finite_value": excluded_non_finite_value,
        "time_kind": time_kind,
        "duplicate_date_count": duplicate_date_count,
        "duplicate_row_count": duplicate_row_count,
        "render_mode": render_mode,
        "gaps": gaps, "gap_rule": gap_rule,
        "median_interval_days": median_interval_days,
        "displayed_count": len(points),
        "lttb_kept_count": int(len(kept)),
        "forced_extra_count": int(len(all_indices) - len(kept)),
    }


def build_scatter_series(
    series: pd.Series,
    max_points: int = TARGET_SAMPLED_POINTS,
    full_threshold: int = FULL_POINTS_THRESHOLD,
) -> dict:
    """Точки для точечного графика (x = позиция в очищенном от NaN ряде,
    y = значение). Ниже full_threshold отдаёт все точки без сэмплинга.
    Выше -- LTTB до max_points, с гарантированным сохранением глобальных
    min/max и IQR-выбросов (см. докстринг модуля)."""
    values = series.to_numpy(dtype=float)
    n = len(values)
    x = np.arange(n, dtype=np.int64)

    if n <= full_threshold:
        return {
            "points": [{"x": int(xi), "y": float(yi)} for xi, yi in zip(x, values)],
            "sampled": False,
            "sampling_method": None,
            "original_count": n,
        }

    kept = _lttb_indices(x.astype(float), values, max_points)

    # Гарантируем сохранение экстремумов и выбросов, даже если LTTB их
    # "усреднил" внутри бакета -- иначе сэмплинг может визуально спрятать
    # ровно те точки, которые аналитику важнее всего увидеть.
    extra = {int(np.argmin(values)), int(np.argmax(values))}
    extra.update(int(i) for i in _iqr_outlier_positions(values))
    all_indices = np.union1d(kept, np.array(sorted(extra), dtype=np.int64))

    points = [{"x": int(x[i]), "y": float(values[i])} for i in all_indices]
    return {
        "points": points,
        "sampled": True,
        "sampling_method": "lttb",
        "original_count": n,
    }


def build_histogram(series: pd.Series, nbins: int = DEFAULT_HISTOGRAM_BINS) -> list[dict]:
    """Bins гистограммы (np.histogram) -- считается по ПОЛНОМУ столбцу,
    не по сэмплированным для scatter точкам (иначе форма распределения
    искажалась бы сэмплингом, а не отражала реальные данные)."""
    values = series.to_numpy(dtype=float)
    if len(values) == 0:
        return []
    counts, edges = np.histogram(values, bins=nbins)
    return [
        {"x0": float(edges[i]), "x1": float(edges[i + 1]), "count": int(counts[i])}
        for i in range(len(counts))
    ]


def build_kde_meta(series: pd.Series, n_points: int = KDE_CURVE_POINTS) -> dict:
    """KDE-кривая + ФАКТЫ РАСЧЁТА (SVIS-05, upgrade_science_visual.md §6
    SVIS-05: «KDE: ... метод/bandwidth из фактического расчёта и честная
    неприменимость»).

    Возвращает dict:
      points: [{x, y}] | None -- та же кривая, что build_kde (None --
        KDE не определена);
      method: str | None -- фактический оценщик ("gaussian_kde" scipy);
      bandwidth: float | None -- ФАКТИЧЕСКИЙ коэффициент полосы
        (Scott-фактор gaussian_kde.factor реального расчёта); полоса НЕ
        выдумывается: absent при неприменимости;
      bandwidth_rule: str | None -- правило полосы scipy по умолчанию
        ("scott");
      not_applicable_reason: str | None -- различённая честная причина
        отказа (мало наблюдений / константный столбец / ошибка расчёта);
        None при успехе. Экран показывает её без наведения мыши, не
        додумывая причину по отсутствию кривой.

    Единицы плотности (1/ед. X) -- экранная сторона (SVIS-05): этот слой
    не invent'ит единицы, он отдаёт факт расчёта."""
    values = series.to_numpy(dtype=float)
    if len(values) < 2:
        return _kde_unavailable("Недостаточно наблюдений для KDE (<2 значения)")
    if float(np.std(values)) == 0.0:
        # константный столбец -- gaussian_kde падает на вырожденной
        # матрице ковариации; экран получает явную причину, не тишину
        return _kde_unavailable("KDE не определена: константный столбец (нулевая дисперсия)")
    try:
        kde = scipy_stats.gaussian_kde(values)
    except Exception as exc:  # noqa: BLE001 -- редкие numerical edge cases scipy
        return _kde_unavailable(f"KDE не определена: ошибка расчёта плотности ({exc.__class__.__name__})")
    lo, hi = float(values.min()), float(values.max())
    xs = np.linspace(lo, hi, n_points)
    ys = kde(xs)
    return {
        "points": [{"x": float(xi), "y": float(yi)} for xi, yi in zip(xs, ys)],
        "applicable": True,
        "method": "gaussian_kde",
        "bandwidth": float(kde.factor),
        "bandwidth_rule": "scott",
        "not_applicable_reason": None,
    }


def _kde_unavailable(reason: str) -> dict:
    """Честная неприменимость KDE: без кривой, без выдуманного метода/полосы."""
    return {
        "points": None,
        "applicable": False,
        "method": None,
        "bandwidth": None,
        "bandwidth_rule": None,
        "not_applicable_reason": reason,
    }


def build_kde(series: pd.Series, n_points: int = KDE_CURVE_POINTS) -> list[dict] | None:
    """Точки KDE-кривой (scipy.stats.gaussian_kde) по ПОЛНОМУ столбцу.
    None, если KDE не определена: <2 значений или нулевая дисперсия
    (константный столбец -- gaussian_kde падает на вырожденной матрице
    ковариации).

    SVIS-05: обёртка прежней сигнатуры над build_kde_meta (метод/bandwidth/
    причина -- там); прежние потребители не ломаются."""
    return build_kde_meta(series, n_points=n_points)["points"]
