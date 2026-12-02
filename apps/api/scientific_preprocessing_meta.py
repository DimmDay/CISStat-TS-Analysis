# apps/api/scientific_preprocessing_meta.py
"""SVIS-06 -- честные метаданные остановок «Валидация» и
«Предобработка» для экрана и будущей печати (план
upgrade_science_visual.md §6 SVIS-06; DoD «шкала на экране подписана»,
«before/after не меняет выборку незаметно», «оси, спектральные
единицы/частоты, окна и исключения по фактическому результату»).

Правила слоя (паритет SVIS-02/05):

- единицы осей строятся ИЗ ФАКТОВ producer'а (метод преобразования,
  pandas frequency-алиас профиля, порядок строк, параметры
  диагностики), НЕ из значений колонки;
- исходные единицы признака приходят ТОЛЬКО из доверенного слоя
  scientific_dataset_meta.column_units (SVIS-02) -- здесь они не
  угадываются;
- декларации единиц -- XOR {value}|{reason} с закрытым набором причин
  SP_UNIT_REASON_TOKENS контракта pgv.scientific_presentation/1
  (SVIS-01); нарушение набора -- честная ошибка, не подмена;
- неизвестный метод/алиас -- fail-closed ValueError либо честное
  {"value": None, "reason": "unknown"} (не выдуманная единица);
- модуль чистый stdlib (без numpy/pandas), детерминированный,
  без состояния и времени -- presenter/печатная сторона получает
  одинаковые строки из одинаковых фактов.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

__all__ = [
    "SVIS06_META_VERSION",
    "SVIS06_PGV_TASK",
    "SP_UNIT_REASON_TOKENS",
    "validate_units_decl",
    "transformed_units_decl",
    "scaled_units_decl",
    "variance_scale_note",
    "scaling_scale_note",
    "frequency_units_decl",
    "period_units_decl",
    "frequency_axis_facts",
    "paired_sample_line",
    "rolling_window_line",
]

SVIS06_META_VERSION = "pgv.scientific_preprocessing_meta/1"
SVIS06_PGV_TASK = "SVIS-06"

# Закрытый набор причин SVIS-01 (импорт константы канона -- единственный
# источник истины набора; локальных расширений нет).
from apps.api.scientific_presentation import SP_UNIT_REASON_TOKENS  # noqa: E402


# ── Валидация декларации (паритет _Validator.units контракта) ─────────


def validate_units_decl(declaration: Optional[Dict[str, Any]]) -> list[str]:
    """XOR {value}|{reason} + reason в закрытом наборе SVIS-01.

    Возвращает список проблем (пустой -- декларация корректна);
    None-декларация -- отсутствие факта, проблем не добавляет."""
    if declaration is None:
        return []
    if not isinstance(declaration, dict):
        return ["декларация единиц должна быть объектом"]
    unknown = set(declaration) - {"value", "reason"}
    if unknown:
        return [f"неизвестные поля декларации: {sorted(unknown)}"]
    has_value = isinstance(declaration.get("value"), str) and declaration["value"] != ""
    has_reason = isinstance(declaration.get("reason"), str) and declaration["reason"] != ""
    if has_value == has_reason:
        return ["ровно одно из значение/причина единиц (XOR SVIS-01)"]
    if has_value:
        return []
    reason = declaration.get("reason")
    if reason not in SP_UNIT_REASON_TOKENS:
        return [f"причина единиц вне закрытого набора SVIS-01: {reason!r}"]
    return []


# ── Стабилизация дисперсии: ось «после преобразования» ────────────────

VARIANCE_METHODS = ("box_cox", "yeo_johnson", "log", "log1p", "sqrt")

VARIANCE_METHOD_LABELS: Dict[str, str] = {
    "box_cox": "Box–Cox",
    "yeo_johnson": "Yeo–Johnson",
    "log": "log",
    "log1p": "log1p",
    "sqrt": "квадратный корень",
}

_UNITS_DENIAL = "исходные единицы к преобразованной шкале неприменимы"


def transformed_units_decl(method: Optional[str]) -> Optional[Dict[str, Any]]:
    """Единицы оси «после преобразования» стабилизации дисперсии.

    Степенные/логарифмические преобразования НЕ наследуют исходные
    единицы (правило SVIS-02 «история не наследует безусловно свойства
    текущего датасета») -- честная причина not_applicable. Без
    преобразования -- None (ось остаётся в исходных единицах, отдельная
    декларация не фабрикуется). Неизвестный метод -- fail-closed."""
    if method is None:
        return None
    if method not in VARIANCE_METHODS:
        raise ValueError(f"неподдерживаемый метод стабилизации: {method}")
    return {"value": None, "reason": "not_applicable"}


def variance_scale_note(method: Optional[str], lambda_value: Optional[float]) -> Optional[str]:
    """Детерминированная подпись различия шкал до/после."""
    if method is None:
        return None
    if method not in VARIANCE_METHODS:
        raise ValueError(f"неподдерживаемый метод стабилизации: {method}")
    label = VARIANCE_METHOD_LABELS[method]
    if method in ("box_cox", "yeo_johnson") and lambda_value is not None:
        formatted = f"{lambda_value:.2f}".replace(".", ",")
        return f"Шкала после: {label} (λ={formatted}) — {_UNITS_DENIAL}"
    return f"Шкала после: {label} — {_UNITS_DENIAL}"


# ── Масштабирование: нормированные значения безразмерны ───────────────

SCALING_METHODS = ("standard", "zscore", "minmax", "robust", "maxabs", "quantile")

SCALING_METHOD_LABELS: Dict[str, str] = {
    "standard": "z-score",
    "zscore": "z-score",
    "minmax": "MinMax",
    "robust": "Robust",
    "maxabs": "MaxAbs",
    "quantile": "Quantile",
}

SCALING_METHOD_BASIS: Dict[str, str] = {
    "standard": "нормированы на среднее и σ",
    "zscore": "нормированы на среднее и σ",
    "minmax": "нормированы на диапазон",
    "robust": "нормированы на медиану и IQR",
    "maxabs": "нормированы на максимум модуля",
    "quantile": "равномерное преобразование",
}


def scaled_units_decl(method: str) -> Dict[str, Any]:
    """Единицы оси «после масштабирования»: безразмерные значения --
    факт метода нормировки, не выдумка. Неизвестный метод -- fail-closed."""
    if method not in SCALING_METHODS:
        raise ValueError(f"неподдерживаемый метод масштабирования: {method}")
    return {"value": None, "reason": "dimensionless"}


def scaling_scale_note(method: str) -> str:
    """Детерминированная подпись безразмерной шкалы после нормировки."""
    if method not in SCALING_METHODS:
        raise ValueError(f"неподдерживаемый метод масштабирования: {method}")
    return (
        f"Шкала после: {SCALING_METHOD_LABELS[method]} — "
        f"значения безразмерны ({SCALING_METHOD_BASIS[method]})"
    )


# ── Спектральные оси: частота/период из фактического результата ───────

# Единица шага дискретизации. Ключи -- точные токены pandas-алиаса ДО
# якоря "-" (например "W-SUN" -> "W", "QE-DEC" -> "QE", "YS-JAN" -> "YS").
# Регистр значим: "min" -- минута, "M"/"MS" -- месяц (pandas 2.x).
_FREQ_STEP_TOKENS: Dict[str, str] = {
    "MS": "месяц",
    "QS": "квартал",
    "YS": "год",
    "AS": "год",
    "QE": "квартал",
    "min": "минута",
    "D": "день",
    "d": "день",
    "H": "час",
    "h": "час",
    "T": "минута",
    "M": "месяц",
    "Q": "квартал",
    "Y": "год",
    "y": "год",
    "A": "год",
    "W": "неделя",
    "w": "неделя",
    "S": "секунда",
    "s": "секунда",
}

# Родительный падеж множественного числа шага для подписи периода.
_FREQ_PERIOD_GENITIVE: Dict[str, str] = {
    "день": "дней",
    "час": "часов",
    "минута": "минут",
    "секунда": "секунд",
    "неделя": "недель",
    "месяц": "месяцев",
    "квартал": "кварталов",
    "год": "лет",
}

_ROW_ORDER_FREQUENCY_UNITS: Dict[str, Any] = {"value": "цикл/наблюдение", "reason": None}
_ROW_ORDER_PERIOD_UNITS: Dict[str, Any] = {"value": "наблюдений", "reason": None}
_UNKNOWN_UNITS: Dict[str, Any] = {"value": None, "reason": "unknown"}

_ORDER_SOURCES = ("time_column", "row_order")


def _freq_step_unit(frequency: Optional[str]) -> Optional[str]:
    """Шаг дискретизации из pandas-алиаса; None -- не распознан."""
    if not frequency:
        return None
    token = frequency.split("-", 1)[0]
    return _FREQ_STEP_TOKENS.get(token)


def frequency_units_decl(frequency: Optional[str], order_source: str) -> Dict[str, Any]:
    """Единицы оси частоты спектра -- из фактического результата.

    FFT по индексу выборки даёт частоты в циклах на шаг дискретизации:
    шаг известен из фактов профиля (порядок строк / распознанный
    frequency-алиас), НЕ из значений колонки. Нераспознанный алиас и
    отсутствие частоты -- честное unknown."""
    if order_source not in _ORDER_SOURCES:
        raise ValueError(f"неизвестный источник порядка ряда: {order_source}")
    if order_source == "row_order":
        return dict(_ROW_ORDER_FREQUENCY_UNITS)
    step = _freq_step_unit(frequency)
    if step is None:
        return dict(_UNKNOWN_UNITS)
    return {"value": f"цикл/{step}", "reason": None}


def period_units_decl(frequency: Optional[str], order_source: str) -> Dict[str, Any]:
    """Единицы периода (величина, обратная частоте) -- тот же факт
    шага, родительный падеж для подписи «Период ≈ N <единиц>»."""
    if order_source not in _ORDER_SOURCES:
        raise ValueError(f"неизвестный источник порядка ряда: {order_source}")
    if order_source == "row_order":
        return dict(_ROW_ORDER_PERIOD_UNITS)
    step = _freq_step_unit(frequency)
    if step is None:
        return dict(_UNKNOWN_UNITS)
    return {"value": _FREQ_PERIOD_GENITIVE[step], "reason": None}


def frequency_axis_facts(frequency: Optional[str], order_source: str) -> Dict[str, Dict[str, Any]]:
    """Оба факта спектральных осей одним вызовом (для конверта ответа)."""
    return {
        "frequency_units": frequency_units_decl(frequency, order_source),
        "period_units": period_units_decl(frequency, order_source),
    }


# ── Факты выборки и окна диагностики ─────────────────────────────────


def paired_sample_line(n_observations: int, missing_count: int) -> Optional[str]:
    """Факт парной выборки до/после (стабилизация дисперсии,
    стационарность): преобразование применяется к ТЕМ ЖЕ наблюдениям;
    пропущенные значения ряда называются явно, не маскируются под 0."""
    if n_observations <= 0:
        return None
    base = f"До/после — одна и та же выборка: {n_observations} наблюдений"
    if missing_count > 0:
        return f"{base} (пропущенных значений ряда: {missing_count})"
    return base


def rolling_window_line(window: Optional[int]) -> Optional[str]:
    """Окно скользящей σ -- фактический параметр расчёта
    diagnostics_before.rolling_window; без факта строка не строится."""
    if window is None:
        return None
    return f"Скользящее окно σ: {window} наблюдения (параметр диагностики corr(mean, σ))"
