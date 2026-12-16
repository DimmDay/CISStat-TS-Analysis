# apps/api/visual_producers.py
"""
Task PGV-03 (spec_passport_graphics_visual.md §6/§13, строка PGV-03):
producer-адаптеры -- фиксация print-input (VisualResult/1) в момент
фиксации РЕАЛЬНОГО ответа научной остановки.

ПОСТАНОВКА (§13): «Producer adapters; точки изменения --
upload/validation/preprocessing/EDA/modeling/forecast/tasks; критерий --
freeze сохранённого реального response, CAS версии, export не
пересчитывает science».

КЛЮЧЕВЫЕ РЕШЕНИЯ (§6 -- «Producer adapter фиксирует print input при
фиксации результата либо первом explicit export ещё доступного
проверенного результата»):

1. ОДИН СЛОЙ АДАПТЕРОВ (сквозная практика «одна точка интеграции»).
   Реестр PGV-00 -- источник истины: view с source_adapter pgv-03/*
   либо имеет адаптер этой поставки (wired: 48 view во всех семи
   остановках), либо входит в честный недобор UNWIRED_PGV03_VIEWS
   (добирается PGV-10/11/12 -- gap виден, не замалчивается, §3.6).
   navigator/static_demo -- НЕ результат исследования (§1/§2);
   passport.panel/comparison -- PGV-04/PGV-13; legacy_png -- PGV-12:
   адаптеров нет, resolve честно отказывает.

2. RESULT_REF -- ДЕТЕРМИНИРОВАННЫЙ ТОКЕН РЕЗУЛЬТАТА (§6 «Response
   содержит result_ref/context/version token»): vr-<sha256> от
   (params, response). Те же данные и params -- тот же ref
   (идемпотентность §11); zoom/окно/новая ревизия данных -- другой ref
   (AC08: sampling/aggregation/zoom различаются явно, скрытого detail
   upgrade нет).

3. КЭШ СОХРАНЁННЫХ ОТВЕТОВ (субстрат lazy transfer). «Для lazy GET
   результат переносится из фактического response в durable слой
   идемпотентно» (§6): фиксированный ответ сохраняется (LRU,
   process-local) с контекстом момента (run/session/context/revision/
   computed_at); снимок изолируется ГЛУБОКОЙ копией (PGV-03-FIX,
   F-P3C3) -- пост-мутация источника не меняет сохранённое; первый
   explicit export (PGV-13) морозит СОХРАНЁННЫЙ ответ по ref --
   renderer не вызывает GET для повторной науки (§6), экспорт не
   запускает научный расчёт (§3.1, AC06).

4. PAYLOAD ПО ЗЕРКАЛУ PGV-01. VisualResult/1 собирается из фактического
   ответа: payload.data -- срез ответа (серия/таблица/матрица/карточки),
   digest == sha256(data) (не выдумывается), units -- value XOR явная
   null-причина (legacy_unknown для сырых рядов; dimensionless для
   counts/статистик), sampling -- из РЕАЛЬНЫХ полей ответа
   (scatter_sampled/sampling_method/original_count, params.zoom),
   parameters.origin -- trusted (producer_freeze / producer_first_export),
   execution.computed_at -- от обработчика (None -> честная причина
   producer_not_reported, время вызова не подставляется).

5. FREEZE И CAS (PGV-AC07). freeze_visual_from_response -- producer_
   freeze: фиксация текущего durable-состояния (сессия и запуск
   согласованы в момент ответа); явные expected_* проверяются против
   run (расхождение -> PrintContextConflict -> 409 context_changed,
   НИЧЕГО не зарегистрировано). freeze_saved_visual -- producer_first_
   export: CAS ВСЕГДА сверяет контекст сохранённого ответа с текущим
   состоянием запуска (смена данных между показом и export -> 409;
   клиент выбирает обновление или уже сохранённую версию). «ВСЕГДА»
   ENFORCED (PGV-03-FIX, F-P3C1): сверка возможна только при ПОЛНОМ
   снимке контекста момента; деградировавший снимок не даёт
   доказательства неизменности durable-состояния -- fail-closed, НЕ
   тихий пропуск сверки (класс F-P2C2, прецедент PGV-02-FIX): пустой
   снимок (оба измерения неизвестны) -- VisualSourceUnavailable,
   частичный -- PrintContextConflict (409); НИЧЕГО не регистрируется.

6. ЧЕСТНЫЕ ГРАНИЦЫ. unknown view -- UnknownVisualView; вне скоупа
   (demo/passport/comparison/legacy/unwired) -- VisualViewOutOfScope с
   указанием добирающей задачи; вытесненный из кэша ref --
   VisualSourceUnavailable (§11 source_unavailable), пересчёта науки
   НЕТ; неканонический payload -- честный отказ гейта PGV-02 (ничего
   не регистрируется).

ИНВАРИАНТ: модуль ТОЛЬКО переносит уже вычисленный результат в durable
слой; никакой науки здесь нет (§3.1). Best-effort-обёртка для
обработчиков -- notify_visual_result в promotion_integration (сбой --
durable-receipt, научная операция и HTTP-ответ не ломаются, прецедент
C03/notify_validation_result).
"""

from __future__ import annotations

import copy
import hashlib
import json
import logging
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any, Callable, Mapping, Optional

logger = logging.getLogger(__name__)

# source_adapter сайтов реестра PGV-00, относящихся к этой задаче
PRODUCER_SOURCE_ADAPTER_PREFIX = "pgv-03/"

TRUSTED_ORIGIN_FREEZE = "producer_freeze"
TRUSTED_ORIGIN_FIRST_EXPORT = "producer_first_export"

# ── Ошибки (роутеры PGV-13 маппят: 422/409) ──────────────────────────


class VisualProducerError(RuntimeError):
    """Базовая ошибка слоя producer-адаптеров (честная, без дисклоужения)."""


class UnknownVisualView(VisualProducerError):
    """view_id вне реестра PGV-00 -- неизвестный сайт (§5: unknown site
    блокирует CERT; честный отказ, не молчаливый успех)."""


class VisualViewOutOfScope(VisualProducerError):
    """view вне скоупа PGV-03: navigator/static_demo (не результат
    исследования, §1/§2), passport.panel/comparison (PGV-04/PGV-13),
    legacy_png (PGV-12) либо pgv-03 view без адаптера этой поставки
    (честный недобор -- добирается PGV-10/11/12)."""


class VisualSourceUnavailable(VisualProducerError):
    """Сохранённый ответ для result_ref недоступен (вытеснен LRU/нет в
    этом процессе) -- §11 source_unavailable; пересчёт науки запрещён."""


# ── Резолв сайтов реестра PGV-00 ─────────────────────────────────────


@lru_cache(maxsize=1)
def _registry_sites_by_view() -> dict[str, dict[str, Any]]:
    from apps.api.print_schema import load_visual_registry

    return {
        str(site.get("view_id")): site
        for site in load_visual_registry()["sites"]
        if site.get("view_id")
    }


@lru_cache(maxsize=1)
def producer_view_ids() -> tuple[str, ...]:
    """Все view реестра PGV-00 с source_adapter pgv-03/* И research-
    applicability (68 сайтов -- upload/validation/preprocessing/EDA/
    modeling/forecasting/tasks). navigator/static_demo -- отдельная
    честная категория (static_demo_view_ids): «статическое демо
    маркируется и не становится результатом исследования» (spec §1)."""
    return tuple(
        sorted(
            view_id
            for view_id, site in _registry_sites_by_view().items()
            if str(site.get("source_adapter", "")).startswith(
                PRODUCER_SOURCE_ADAPTER_PREFIX
            )
            and site.get("applicability") != "static_demo"
        )
    )


@lru_cache(maxsize=1)
def static_demo_view_ids() -> tuple[str, ...]:
    """pgv-03/navigator_demo сайты: статические демо-превью Навигатора.
    Не результаты исследования (spec §1/§2) -- freeze запрещён честным
    отказом скоупа; экспорт таких сайтов -- отдельное решение PGV-00
    (пометка demo), вне durable-контура результатов."""
    return tuple(
        sorted(
            view_id
            for view_id, site in _registry_sites_by_view().items()
            if str(site.get("source_adapter", "")).startswith(
                PRODUCER_SOURCE_ADAPTER_PREFIX
            )
            and site.get("applicability") == "static_demo"
        )
    )


def _site_for(view_id: str) -> Optional[dict[str, Any]]:
    site = _registry_sites_by_view().get(view_id)
    if site is None:
        return None
    if not str(site.get("source_adapter", "")).startswith(
        PRODUCER_SOURCE_ADAPTER_PREFIX
    ) or site.get("applicability") == "static_demo":
        # Сайт реестра вне research-скоупа PGV-03: demo (navigator --
        # «не становится результатом исследования», §1), passport
        # (PGV-04), comparison (PGV-13), legacy_png (PGV-12).
        adapter = str(site.get("source_adapter", "") or "unknown")
        if site.get("applicability") == "static_demo":
            task = "static demo -- не результат исследования (spec §1)"
        elif adapter.startswith("pgv-04/"):
            task = "PGV-04"
        elif adapter.startswith("pgv-13/"):
            task = "PGV-13"
        elif adapter.startswith("pgv-12/"):
            task = "PGV-12"
        else:
            task = "PGV-00"
        raise VisualViewOutOfScope(
            f"view {view_id!r} вне скоупа PGV-03 (source_adapter={adapter!r}; "
            f"добирающая задача: {task})"
        )
    return site


def resolve_producer_view(view_id: str) -> dict[str, Any]:
    """Сайт реестра для pgv-03 view; UnknownVisualView / честный
    VisualViewOutOfScope (demo/passport/comparison/legacy/unwired)."""
    site = _site_for(view_id)
    if site is None:
        raise UnknownVisualView(
            f"view {view_id!r} вне реестра PGV-00 (unknown site -- §5)"
        )
    if view_id in UNWIRED_PGV03_VIEWS:
        raise VisualViewOutOfScope(
            f"view {view_id!r} заявлен в реестре, но адаптер не входит в "
            f"поставку PGV-03 (честный недобор -- добирается PGV-10/11/12)"
        )
    return site


# ── Честный недобор (закрыт PGV-10/11/12): реестр PGV-00 полон ────────
# PGV-10: 12 view «Предобработки» добраны; PGV-11: EDA/tasks; PGV-12:
# modeling/forecasting (workflow/traceability/panel.metrics/diagnostics
# + comparison/sensitivity/accuracy/d12). Паспорта pgv-04/13 и demo --
# отдельные категории скоупа (не недобор), resolve отказывает честно.

UNWIRED_PGV03_VIEWS: frozenset[str] = frozenset()
# PGV-10: 12 недобранных view «Предобработки» добраны адаптерами ниже
# (честный недобор PGV-03 сужен; EDA/tasks -- PGV-11, modeling/forecast
# -- PGV-12, паспорта -- PGV-04/13).


def unwired_view_ids() -> tuple[str, ...]:
    return tuple(sorted(UNWIRED_PGV03_VIEWS))


# ── Печатные формы PGV-11 (Export EDA/IH/tasks) ──────────────────────
# Канонические формы моста ({columns, rows}, {row_headings,
# column_headings, cells}) достраиваются АДДИТИВНО из ТЕХ ЖЕ frozen
# данных: экранная форма среза сохраняется байт-в-байт (паритет
# добора PGV-10), таблицы печати -- человекочитаемые метки из
# TABLE_HEADINGS снапшота (§6 «producer несёт print input»; никакой
# науки -- только срез уже вычисленного).


def _print_table(
    columns: list[str],
    rows: list[dict[str, Any]],
    *,
    target: dict[str, Any],
) -> dict[str, Any]:
    """Аддитивно добавить в срез каноническую форму {columns, rows}."""
    target["columns"] = list(columns)
    target["rows"] = rows
    target["row_count"] = len(rows)
    return target


def _ih_metrics_rows(results: list) -> list[dict[str, Any]]:
    rows = []
    for item in results:
        if not isinstance(item, dict):
            continue
        rows.append(
            {
                "feature": item.get("feature"),
                "kind": item.get("kind"),
                "n_observations": item.get("n_observations"),
                "mi": item.get("mi"),
                "h_x": item.get("h_x"),
                "r": item.get("r"),
                "r_adjusted": item.get("r_adjusted"),
                "p_value": item.get("p_value"),
                "q_value": item.get("q_value"),
            }
        )
    return rows


def _ih_conditional_print(
    response: Mapping[str, Any],
    matrix: list,
    x_bins: list,
    y_bins: list,
    feature: Any,
) -> dict[str, Any]:
    """Полная печатная форма IH-матрицы (AC02): bins строк/колонок,
    проценты, знаменатель долей строки (сумма строки -- арифметика
    frozen ячеек), честная пометка об абсолютном n строки и цветовой
    шкале. Печатается html_table-секцией (SVG-only сериализация не
    подходит -- spec §2); заголовки колонок замораживаются В СНАПШОТЕ
    из тех же bins (динамические bins -- не статическая декларация)."""
    y_labels = [str(b) for b in y_bins]
    rows: list[dict[str, Any]] = []
    ih_rows: list[dict[str, Any]] = []
    for row in matrix:
        if not isinstance(row, dict):
            continue
        values = [
            float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None
            for v in (row.get("values") or [])
        ]
        known = [v for v in values if v is not None]
        row_sum = sum(known) if known else None
        print_row: dict[str, Any] = {"x_bin": str(row.get("x_bin") or "")}
        for index in range(len(y_labels)):
            print_row[f"y{index}"] = values[index] if index < len(values) else None
        print_row["row_sum"] = row_sum
        rows.append(print_row)
        ih_rows.append(
            {
                "x_bin": str(row.get("x_bin") or ""),
                "values": values,
                "row_sum": row_sum,
            }
        )
    ih_input = {
        "feature_label": str(feature or "фактор"),
        "target_label": str(response.get("column") or "цель"),
        "x_bins": [str(b) for b in x_bins],
        "y_bins": y_labels,
        "rows": ih_rows,
        "n_observations": response.get("n_observations"),
        # Абсолютный знаменатель строки не сохраняется в frozen
        # результате -- честная причина вместо выдуманного числа (§6).
        "row_totals": None,
        "denominator_note": (
            "абсолютный n строки не сохранён в frozen результате; "
            "знаменатель долей строки -- сумма долей (печатается как "
            "«Сумма строки, %»)"
        ),
        "scale_note": (
            "цветовая шкала экрана -- доля интервала цели в интервале "
            "фактора, 0–100 %; в печати каждая ячейка несёт полное число"
        ),
    }
    return {
        "ih_input": ih_input,
        "columns": ["x_bin"] + [f"y{i}" for i in range(len(y_labels))] + ["row_sum"],
        "rows": rows,
        "row_count": len(rows),
        "caption": (
            "Доля интервала цели внутри интервала фактора, % "
            "(dimensionless); каждая строка суммируется к 100 %; "
            f"{ih_input['denominator_note']}. {ih_input['scale_note']}."
        ),
    }


def _correlation_pairs_matrix(
    pairs: list,
    *,
    method_key: str = "pearson",
) -> Optional[dict[str, Any]]:
    """Пары {row, column, <method_key>} -> каноническая форма
    html_heatmap {row_headings, column_headings, cells, cell_texts}
    (одна color scale, row headers -- spec §7). Значения пары без
    известной ячейки -- None (честный пропуск, не ноль)."""
    if not isinstance(pairs, list) or not pairs:
        return None
    names: list[str] = []
    for pair in pairs:
        if not isinstance(pair, dict):
            continue
        for key in ("row", "column"):
            name = str(pair.get(key) or "")
            if name and name not in names:
                names.append(name)
    if not names:
        return None
    index_of = {name: i for i, name in enumerate(names)}
    cells: list[list[Optional[float]]] = [
        [None for _ in names] for _ in names
    ]
    texts: list[list[Optional[str]]] = [
        [None for _ in names] for _ in names
    ]
    for pair in pairs:
        if not isinstance(pair, dict):
            continue
        row = index_of.get(str(pair.get("row") or ""))
        column = index_of.get(str(pair.get("column") or ""))
        if row is None or column is None:
            continue
        value = pair.get(method_key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            cells[row][column] = float(value)
            texts[row][column] = repr(float(value))
    return {
        "row_headings": names,
        "column_headings": names,
        "cells": cells,
        "cell_texts": texts,
    }


def _folds_rows(folds: list) -> list[dict[str, Any]]:
    rows = []
    for fold in folds:
        if not isinstance(fold, dict):
            continue
        train = (
            f"{fold.get('train_start_label') or fold.get('train_start')}"
            " — "
            f"{fold.get('train_end_label') or fold.get('train_end')}"
        )
        test = (
            f"{fold.get('test_start_label') or fold.get('test_start')}"
            " — "
            f"{fold.get('test_end_label') or fold.get('test_end')}"
        )
        rows.append(
            {
                "fold": fold.get("fold"),
                "train": train,
                "train_size": fold.get("train_size"),
                "gap_size": fold.get("gap_size"),
                "test": test,
                "test_size": fold.get("test_size"),
            }
        )
    return rows


def _acf_pacf_data(r: Mapping[str, Any]) -> dict[str, Any]:
    """Срез ACF/PACF: экранная форма (списки точек) + печатная таблица
    {columns, rows} по лагам (пропущенная сторона лага -- None, не
    ноль; честные значения обоих списков без выравнивания выдумкой).

    SVIS-07: факты метода/уровня ДИ/лагов и знаменатели переносятся
    в frozen срез (self-describing источник для SVIS-09/10);
    legacy-ответы без фактов -- честное отсутствие (не фабрикация)."""
    acf = r.get("acf") or []
    pacf = r.get("pacf") or []
    rows: list[dict[str, Any]] = []
    for index in range(max(len(acf), len(pacf))):
        acf_point = acf[index] if index < len(acf) and isinstance(acf[index], dict) else None
        pacf_point = pacf[index] if index < len(pacf) and isinstance(pacf[index], dict) else None
        rows.append(
            {
                "lag": (
                    acf_point.get("lag")
                    if acf_point is not None
                    else (pacf_point.get("lag") if pacf_point is not None else index)
                ),
                "acf": acf_point.get("value") if acf_point is not None else None,
                "pacf": pacf_point.get("value") if pacf_point is not None else None,
            }
        )
    from apps.api.scientific_eda_meta import (  # SVIS-07
        ci_level_percent,
        lag_unit_line,
    )

    target: dict[str, Any] = {
        "acf": acf,
        "pacf": pacf,
        "max_lag": r.get("max_lag"),
        "order_source": r.get("order_source"),
        "applicable": r.get("applicable"),
        "reason": r.get("reason"),
    }
    # SVIS-07: метод/ДИ/лаг/знаменатели -- только при наличии фактов.
    if r.get("acf_method") is not None:
        target["acf_method"] = r.get("acf_method")
    if r.get("pacf_method") is not None:
        target["pacf_method"] = r.get("pacf_method")
    if r.get("ci_basis") is not None:
        target["ci_basis"] = r.get("ci_basis")
    level = ci_level_percent(r.get("alpha"))
    if level is not None:
        target["ci_level_percent"] = level
    if r.get("alpha") is not None:
        target["alpha"] = r.get("alpha")
    # Лаг и его единица -- только при фактическом порядке (legacy без
    # order_source не получает выдуманную строку).
    if r.get("order_source") is not None:
        target["lag_unit_line"] = lag_unit_line(
            r.get("order_source"), r.get("frequency")
        )
    if r.get("n_observations") is not None:
        target["n_observations"] = r.get("n_observations")
    if r.get("missing_count") is not None:
        target["missing_count"] = r.get("missing_count")
    return _print_table(
        ["lag", "acf", "pacf"],
        rows,
        target=target,
    )


# ── Units-политики (value XOR явная причина; spec §6) ────────────────


def _units_value(value: str) -> list[dict[str, Any]]:
    return [{"value": value, "reason": None}]


def _units_unknown(_response: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
    # Единицы сырого ряда не извлекаются из ответа -- честная null-причина
    # (spec §6: «Не выдумывать единицы и timestamps»).
    return [{"value": None, "reason": "legacy_unknown"}]


UNITS_DIMENSIONLESS = ("dimensionless",)
UNITS_PERCENT = ("percent",)

# ── Sampling-политики (из РЕАЛЬНЫХ полей ответа; AC05/AC08) ──────────

_ZOOM_KEYS = ("start", "end")


def _is_zoom(params: Optional[Mapping[str, Any]]) -> bool:
    if not params:
        return False
    return any(params.get(key) is not None for key in _ZOOM_KEYS)


def _series_sampling(
    response: Mapping[str, Any],
    *,
    sampled_key: str,
    count_of: Callable[[Mapping[str, Any]], int],
    params: Optional[Mapping[str, Any]],
) -> dict[str, Any]:
    """sampling сериальных видов: zoom -> windowed; LTTB/даунсэмпл ->
    downsampled + point_cap (реальные поля ответа); иначе full."""
    if _is_zoom(params):
        return {
            "applicable": True,
            "mode": "windowed",
            "point_cap": count_of(response),
            "reason": None,
        }
    if response.get(sampled_key) is True:
        return {
            "applicable": True,
            "mode": "downsampled",
            "point_cap": count_of(response),
            "reason": None,
        }
    return {"applicable": True, "mode": "full", "point_cap": None, "reason": None}


def _full_sampling(
    response: Mapping[str, Any],
    *,
    zoom_cap_of: Optional[Callable[[Mapping[str, Any]], int]] = None,
    params: Optional[Mapping[str, Any]] = None,
) -> dict[str, Any]:
    """Полный результат (таблицы/карточки/матрицы): все строки включены.
    Для windowed-вычислений (гистограмма по zoom-диапазону) -- честный
    windowed с фактическим потолком точек окна."""
    if zoom_cap_of is not None and _is_zoom(params):
        return {
            "applicable": True,
            "mode": "windowed",
            "point_cap": zoom_cap_of(response),
            "reason": None,
        }
    return {"applicable": True, "mode": "full", "point_cap": None, "reason": None}


# ── Экстракторы срезов ответа (payload.data -- честный срез) ─────────


# Дефект печати декомпозиции (UI-приёмка 14.12.2026): срез без
# shared_chart печатался legacy экранным SVG (~926 px) посреди листа.
# Общий печатный presenter (SVIS-10, pgv.print_presenter/2) рендерит
# kind=scientific на всю ширину листа и 37.5% высоты (plot-frame §5.3);
# растяжение SVG запрещено планом (§5.2). Форма wire -- каноническая
# contract-shaped: {kind, presentation, series_data} на верхнем уровне
# (валидатор rendererCore fail-before-SSR читает source.presentation).
# Палитра -- светлые hex из карты chartVars (паритет экрана:
# --chart-blue/--status-success/--status-warning/--chart-neutral),
# детерминизм печати без var().
_DECOMPOSITION_COMPONENTS: tuple[tuple[str, str, str], ...] = (
    ("trend", "Тренд", "#2563EB"),
    ("seasonal", "Сезонность", "#16A34A"),
    ("cyclical", "Цикличность", "#D97706"),
    ("resid", "Остаток", "#9CA3AF"),
)


def _iso_to_epoch_ms(value: Any) -> Optional[int]:
    """ISO-дата точки -> epoch-ms UTC (та же единица, что t
    build_timeseries_points: наивные даты -- UTC, aware -- в UTC явно;
    Date.getTime() в браузере). Неканоничное значение -- None: точка не
    попадает в shared_chart, при любом браке модель не строится
    (честный откат к legacy-ветке, не фабрикация)."""
    if not isinstance(value, str) or not value:
        return None
    from datetime import datetime, timezone

    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return int(moment.timestamp() * 1000)


def _decomposition_series_data(response: Mapping[str, Any]) -> dict[str, Any]:
    """Срез графика декомпозиции + shared scientific chart из ПОКАЗАННЫХ
    точек. Units -- доверенные units ответа (SVIS-05, XOR), fallback
    {reason: unknown}. series_data -- {t, y} по всем компонентам;
    non-finite/непарсируемое значение -- отказ от построения модели
    целиком (не точка-в-точку: частичная модель молча теряла бы ряд)."""
    points = response.get("points") or []
    data: dict[str, Any] = {
        "series": points,
        "method": response.get("method"),
        "sampled": response.get("sampled"),
        "sampling_method": response.get("sampling_method"),
        "original_count": response.get("original_count"),
    }
    original = response.get("original_count")
    # Лестница полноты шапки листа (science metadata): STL выполнен на
    # выровненном очищенном ряде original_count -- вход/валидные/выбранные
    # равны ему; показанные точки считаются из series_data. Выдуманных
    # чисел нет: absent -- честное отсутствие.
    if isinstance(original, int) and not isinstance(original, bool):
        data["input_count"] = original
        data["valid_count"] = original
        data["selected_count"] = original
    if not isinstance(points, list) or not points:
        return data
    units = response.get("units")
    if not isinstance(units, dict):
        units = {"value": None, "reason": "unknown"}
    series_data: dict[str, list[dict[str, Any]]] = {}
    for component, _label, _color in _DECOMPOSITION_COMPONENTS:
        column: list[dict[str, Any]] = []
        for point in points:
            if not isinstance(point, Mapping):
                return data
            t = _iso_to_epoch_ms(point.get("x"))
            y = point.get(component)
            if t is None or not isinstance(y, (int, float)) or isinstance(y, bool) or y != y or y in (float("inf"), float("-inf")):
                return data
            column.append({"t": t, "y": float(y)})
        series_data[component] = column
    presentation = {
        "series": [
            {"id": component, "label": label, "role": "component",
             "color": color, "units": copy.deepcopy(units)}
            for component, label, color in _DECOMPOSITION_COMPONENTS
        ],
        "axes": [
            {"orientation": "x", "scale": "time", "label": "Время (UTC)",
             "units": {"value": None, "reason": "not_applicable"}},
            {"orientation": "y", "scale": "linear", "label": "Значение",
             "units": copy.deepcopy(units)},
        ],
    }
    data["shared_chart"] = {
        "kind": "scientific",
        "presentation": presentation,
        "series_data": series_data,
    }
    return data


def _validation_check_data(
    response: Mapping[str, Any], check_id: str
) -> dict[str, Any]:
    checks = response.get("checks")
    check = checks.get(check_id) if isinstance(checks, dict) else None
    if not isinstance(check, dict):
        check = {}
    data: dict[str, Any] = {
        "check_id": check_id,
        "status": check.get("status"),
        "count": check.get("count"),
        "scope": check.get("scope"),
        "rule_source": check.get("rule_source"),
        "mode": check.get("mode"),
        "error": check.get("error"),
        "items": check.get("items") or [],
    }
    # Дефект печати «Валидации» (UI-приёмка 14.12.2026): срез без
    # канонической табличной формы ронял render job
    # (missing_section_content -> «Не удалось создать PNG», все 9
    # html_table-видов вкладки). Печатная таблица = ПОКАЗАННЫЙ экран:
    # матрица типов -- из type_profile (ValidationTypeMatrix), обзоры --
    # из items; сводка проверки -- notes секции. Прежние ключи среза
    # сохранены (чтение истории не меняется).
    if check_id == "data_types":
        profile = response.get("type_profile")
        if isinstance(profile, list) and profile:
            data.update(_type_profile_table(profile))
        else:
            data.update(_check_items_table(data["items"]))
    else:
        data.update(_check_items_table(data["items"]))
    data["notes"] = _validation_check_notes(check)
    return data


_STATUS_LABELS = {
    "done": "пройдена",
    "warning": "есть нарушения",
    "pending": "не выполнена",
}
_SCOPE_LABELS = {"dataset": "весь датасет", "column": "выбранная колонка"}
_RULE_SOURCE_LABELS = {
    "default": "системный вывод",
    "session": "правила сессии",
    "not_applicable": None,
}
_MODE_LABELS = {"auto": "авто", "enabled": "включена", "disabled": "отключена"}
_VALIDATION_STATUS_LABELS = {
    "matched": "Соответствует",
    "mismatch": "Несоответствие",
    "profile": "Профиль",
}
_NA_REASON = "значение отсутствует в сохранённом результате"


def _table_spec(column_id: str, label: str, *, numeric: bool = False) -> dict[str, Any]:
    return {
        "id": column_id,
        "label": label,
        "type": "number" if numeric else "unknown",
        "units": {"value": "dimensionless", "reason": None} if numeric
        else {"value": None, "reason": "unknown"},
        "precision": None,
        "na_reason": _NA_REASON,
    }


def _type_profile_table(profile: list[Any]) -> dict[str, Any]:
    """Показанная матрица типов экрана (ValidationTypeMatrix): колонка /
    dtype / ожидаемый тип / статус / нарушения. Статус локализуется той
    же картой, что и экран (детерминированно из frozen ответа)."""
    rows: list[dict[str, Any]] = []
    for item in profile:
        if not isinstance(item, Mapping):
            return {}
        status = item.get("validation_status")
        rows.append({
            "name": item.get("name"),
            "dtype": item.get("dtype"),
            "expected_type": item.get("expected_type"),
            "validation_status": _VALIDATION_STATUS_LABELS.get(status),
            "violations": item.get("violations"),
        })
    columns = ["name", "dtype", "expected_type", "validation_status", "violations"]
    specs = [
        _table_spec("name", "Колонка"),
        _table_spec("dtype", "dtype"),
        _table_spec("expected_type", "Ожидаемый тип"),
        _table_spec("validation_status", "Статус"),
        _table_spec("violations", "Нарушения", numeric=True),
    ]
    return {"columns": columns, "column_specs": specs, "rows": rows,
            "row_count": len(rows)}


def _check_items_table(items: list[Any]) -> dict[str, Any]:
    """Обзоры проверок: items [{label, count}] как показано на экране
    (ValidationCheckChart), те же знаменатели."""
    rows: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, Mapping):
            return {}
        rows.append({"label": item.get("label"), "count": item.get("count")})
    return {
        "columns": ["label", "count"],
        "column_specs": [
            _table_spec("label", "Показатель"),
            _table_spec("count", "Число нарушений", numeric=True),
        ],
        "rows": rows,
        "row_count": len(rows),
    }


def _validation_check_notes(check: Mapping[str, Any]) -> list[str]:
    """Сводка проверки -- печатается списком под таблицей (rendererCore
    spec.notes) из фактического состояния check; пустые факты не
    фабрикуются (count None -- без строки «Нарушений»)."""
    status = check.get("status")
    status_reason = check.get("status_reason")
    if status == "skipped":
        status_label = (
            "отключена аналитиком" if status_reason == "disabled"
            else "пропущена (не требуется в режиме «Авто»)"
        )
    else:
        status_label = _STATUS_LABELS.get(status) if isinstance(status, str) else None
    notes: list[str] = []
    if status_label:
        line = f"Статус проверки: {status_label}."
        count = check.get("count")
        if isinstance(count, int) and not isinstance(count, bool):
            line += f" Нарушений: {count}."
        notes.append(line)
    parts = []
    scope = check.get("scope")
    if isinstance(scope, str) and _SCOPE_LABELS.get(scope):
        parts.append(f"область: {_SCOPE_LABELS[scope]}")
    rule_source = check.get("rule_source")
    if isinstance(rule_source, str) and _RULE_SOURCE_LABELS.get(rule_source):
        parts.append(f"правило: {_RULE_SOURCE_LABELS[rule_source]}")
    elif isinstance(rule_source, str) and rule_source:
        parts.append(f"правило: {rule_source}")
    mode = check.get("mode")
    if isinstance(mode, str) and _MODE_LABELS.get(mode):
        parts.append(f"режим: {_MODE_LABELS[mode]}")
    if parts:
        notes.append("Область проверки: " + "; ".join(parts) + ".")
    error = check.get("error")
    if isinstance(error, str) and error:
        notes.append(f"Ошибка проверки: {error}.")
    return notes


def _stats_table_data(response: Mapping[str, Any]) -> dict[str, Any]:
    rows = []
    for column in response.get("columns") or []:
        stats = column.get("stats") or {}
        rows.append(
            {
                "name": column.get("name"),
                "non_null_count": column.get("non_null_count"),
                "mean": stats.get("mean"),
                "median": stats.get("median"),
                "std": stats.get("std"),
                "q1": stats.get("q1"),
                "q3": stats.get("q3"),
                "iqr": stats.get("iqr"),
                "skewness": stats.get("skewness"),
                "kurtosis": stats.get("kurtosis"),
            }
        )
    return {
        "columns": [
            "name", "non_null_count", "mean", "median", "std",
            "q1", "q3", "iqr", "skewness", "kurtosis",
        ],
        "rows": rows,
        "row_count": len(rows),
    }


def _columns_info_table(response: Mapping[str, Any]) -> dict[str, Any]:
    rows = [
        {
            "name": column.get("name"),
            "dtype": column.get("dtype"),
            "type_icon": column.get("type_icon"),
            "non_null": column.get("non_null"),
            "nulls": column.get("nulls"),
            "unique": column.get("unique"),
        }
        for column in response.get("columns_info") or []
    ]
    return {
        "columns": ["name", "dtype", "type_icon", "non_null", "nulls", "unique"],
        "rows": rows,
        "row_count": len(rows),
    }


def _preview_table(response: Mapping[str, Any]) -> dict[str, Any]:
    preview = response.get("preview") or {}
    data = {
        "tables": [
            {"id": "head", "rows": preview.get("head") or []},
            {"id": "tail", "rows": preview.get("tail") or []},
        ]
    }
    head, tail = preview.get("head") or [], preview.get("tail") or []
    if head and all(isinstance(c, str) for c in head[0]):
        data["columns"] = list(head[0])
        total = response.get("rows")
        indexed = {i: row for i, row in enumerate(head[1:])}
        if isinstance(total, int) and not isinstance(total, bool):
            for i, row in enumerate(tail):
                indexed[total - len(tail) + i] = row
            data["rows"] = [indexed[i] for i in sorted(indexed)]
            data["caption"] = f"Превью: показано {len(indexed)} из {total} строк; пропущено {max(0, total-len(indexed))} строк середины"
        else:
            data["rows"] = list(head[1:]) + list(tail)
            data["caption"] = "Превью: первые и последние строки; общий объём неизвестен"
    return data


def _quality_cards(response: Mapping[str, Any]) -> dict[str, Any]:
    quality = response.get("quality") or {}
    return {
        "cards": [
            {"label": key, "value": quality.get(key)}
            for key in (
                "cols_with_missing", "cols_with_outliers",
                "rows_total", "duplicates",
            )
        ]
    }


def _structure_table(response: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "columns": ["field", "selected", "detail"],
        "rows": [
            {"field": "date_col", "selected": response.get("date_col"), "detail": None},
            {"field": "entity_col", "selected": response.get("entity_col"), "detail": None},
            {"field": "frequency", "selected": response.get("frequency"), "detail": None},
        ],
        "row_count": 3,
    }


def _decomposition_cards(response: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "cards": [
            {"label": "trend_pct", "value": response.get("trend_pct")},
            {"label": "seasonal_pct", "value": response.get("seasonal_pct")},
            {"label": "cyclical_pct", "value": response.get("cyclical_pct")},
            {"label": "resid_pct", "value": response.get("resid_pct")},
        ],
        "applicable": response.get("applicable"),
        "reason": response.get("reason"),
    }


# Метки локализации печатных таблиц — те же строки, что рисует экран
# (packages/ui/components/PreprocessingMissingOverview.tsx
# STRATEGY_LABEL / PreprocessingOutliersOverview.tsx METHOD_LABEL;
# детерминированный перенос frozen enum, без науки на export).
_MISSING_STRATEGY_LABELS = {
    "none": "—",
    "drop_rows": "Удалить строки",
    "median_mode": "Заполнить медианой/модой",
    "mean_mode": "Заполнить средним/модой",
    "constant": "Заполнить нулём/Unknown",
    "interpolate": "Линейная интерполяция",
    "flag": "Добавить флаг пропуска",
}
_OUTLIER_METHOD_LABELS = {
    "iqr": "IQR (межквартильный размах)",
    "zscore": "Z-score",
    "mad": "Modified Z-score (MAD)",
    "percentile": "Процентильный",
}
_FOUND_LABEL = "Найдены проблемы"
_PASSED_LABEL = "Пройдено"


def _share_label(count: Any, pct: Any) -> str:
    """Ячейка «N (P%)» как pctLabel экрана; неизвестная доля — без
    выдуманного процента («N (—)»)."""
    if isinstance(pct, (int, float)) and not isinstance(pct, bool):
        return f"{count} ({pct:.1f}%)"
    return f"{count} (—)"


def _pct_or_dash(pct: Any) -> str:
    if isinstance(pct, (int, float)) and not isinstance(pct, bool):
        return f"{pct:.1f}%"
    return "—"


def _status_label(count: Any) -> str:
    return _FOUND_LABEL if isinstance(count, int) and count > 0 else _PASSED_LABEL


def _missing_profile_print_table(profiles: list) -> dict[str, Any]:
    """Дефект печати «Предобработки» (UI-приёмка 15.12.2026): срез обзора
    «Пропуски» без канонической табличной формы ронял render job
    (missing_section_content -> «Не удалось создать PNG»). Печатная
    таблица = ПОКАЗАННЫЙ экран PreprocessingMissingOverview: Колонка /
    Тип / Пропусков / Статус / Рекомендация; метки — карты экрана;
    сводка остановки — notes секции."""
    rows: list[dict[str, Any]] = []
    for item in profiles:
        if not isinstance(item, Mapping):
            return {}
        rows.append({
            "column": item.get("column"),
            "dtype": item.get("dtype"),
            "missing_count": _share_label(item.get("missing_count"), item.get("missing_pct")),
            "status": _status_label(item.get("missing_count")),
            "recommendation": _MISSING_STRATEGY_LABELS.get(item.get("recommended_strategy")),
        })
    columns = ["column", "dtype", "missing_count", "status", "recommendation"]
    specs = [
        _table_spec("column", "Колонка"),
        _table_spec("dtype", "Тип"),
        _table_spec("missing_count", "Пропусков"),
        _table_spec("status", "Статус"),
        _table_spec("recommendation", "Рекомендация"),
    ]
    return {"columns": columns, "column_specs": specs, "rows": rows,
            "row_count": len(rows)}


def _missing_profile_notes(response: Mapping[str, Any]) -> list[str]:
    """Показанные сводки остановки; неизвестная доля — без процента."""
    notes = [
        f"Колонок: {response.get('total_columns')} · Строк: {response.get('total_rows')}",
        f"Пропусков: {response.get('total_missing')} ({_pct_or_dash(response.get('missing_rate_pct'))})",
    ]
    rows_with_missing = response.get("rows_with_missing")
    if isinstance(rows_with_missing, int):
        notes.append(
            f"Строк с пропуском: {rows_with_missing} "
            f"({_pct_or_dash(response.get('rows_with_missing_pct'))})"
        )
    return notes


def _missing_profile_table(response: Mapping[str, Any]) -> dict[str, Any]:
    profiles = response.get("columns") or []
    data: dict[str, Any] = {
        "summary": {
            "total_rows": response.get("total_rows"),
            "total_columns": response.get("total_columns"),
            "total_missing": response.get("total_missing"),
            "missing_rate_pct": response.get("missing_rate_pct"),
            "rows_with_missing": response.get("rows_with_missing"),
            "rows_with_missing_pct": response.get("rows_with_missing_pct"),
            "empty_rows": response.get("empty_rows"),
        },
        # прежний ключ 'columns' переименован (конфликт с канонической
        # формой печати); runtime-потребителей прежнего ключа нет
        "column_profiles": profiles,
        "row_histogram": response.get("row_histogram") or [],
    }
    if profiles:
        data.update(_missing_profile_print_table(profiles))
    data["notes"] = _missing_profile_notes(response)
    return data


def _outlier_profile_print_table(profiles: list) -> dict[str, Any]:
    """Печатная таблица остановки «Выбросы» = ПОКАЗАННЫЙ экран
    PreprocessingOutliersOverview: Колонка / Выбросов / Границы метода /
    Статус / Рекомендованный метод; границы — два знака, как на экране,
    отсутствие bounds — честное «—»."""
    rows: list[dict[str, Any]] = []
    for item in profiles:
        if not isinstance(item, Mapping):
            return {}
        bounds = item.get("bounds")
        if isinstance(bounds, Mapping):
            lower, upper = bounds.get("lower"), bounds.get("upper")
            bounds_label = (
                f"{lower:.2f} … {upper:.2f}"
                if isinstance(lower, (int, float)) and isinstance(upper, (int, float))
                and not isinstance(lower, bool) and not isinstance(upper, bool)
                else "—"
            )
        else:
            bounds_label = "—"
        rows.append({
            "column": item.get("column"),
            "outlier_count": _share_label(item.get("outlier_count"), item.get("outlier_pct")),
            "bounds": bounds_label,
            "status": _status_label(item.get("outlier_count")),
            "recommended_method": _OUTLIER_METHOD_LABELS.get(item.get("recommended_method")),
        })
    columns = ["column", "outlier_count", "bounds", "status", "recommended_method"]
    specs = [
        _table_spec("column", "Колонка"),
        _table_spec("outlier_count", "Выбросов"),
        _table_spec("bounds", "Границы метода"),
        _table_spec("status", "Статус"),
        _table_spec("recommended_method", "Рекомендованный метод"),
    ]
    return {"columns": columns, "column_specs": specs, "rows": rows,
            "row_count": len(rows)}


def _outlier_profile_notes(response: Mapping[str, Any]) -> list[str]:
    method = _OUTLIER_METHOD_LABELS.get(response.get("method"))
    notes = []
    if method:
        notes.append(f"Метод: {method}")
    notes.append(f"Числовых колонок: {response.get('total_numeric_columns')}")
    notes.append(
        f"Всего выбросов: {response.get('total_outliers')} "
        f"({_pct_or_dash(response.get('outlier_rate_pct'))})"
    )
    affected = response.get("affected_columns")
    if isinstance(affected, list):
        notes.append(f"Затронуто колонок: {len(affected)}")
    return notes


def _outlier_profile_table(response: Mapping[str, Any]) -> dict[str, Any]:
    profiles = response.get("columns") or []
    data: dict[str, Any] = {
        "summary": {
            "total_rows": response.get("total_rows"),
            "total_numeric_columns": response.get("total_numeric_columns"),
            "total_outliers": response.get("total_outliers"),
            "outlier_rate_pct": response.get("outlier_rate_pct"),
            "affected_columns": response.get("affected_columns"),
        },
        # прежний ключ 'columns' переименован (конфликт с канонической
        # формой печати); runtime-потребителей прежнего ключа нет
        "column_profiles": profiles,
    }
    if profiles:
        data.update(_outlier_profile_print_table(profiles))
    data["notes"] = _outlier_profile_notes(response)
    return data


def _smoothing_profile(response: Mapping[str, Any]) -> dict[str, Any]:
    profile = response.get("profile") or {}
    return {
        "applicable": profile.get("applicable"),
        "reason": profile.get("reason"),
        "selected_method": profile.get("selected_method"),
        "selected_parameters": profile.get("selected_parameters"),
        "needs_smoothing": profile.get("needs_smoothing"),
        "diagnostics_before": profile.get("diagnostics_before"),
        "diagnostics_after": profile.get("diagnostics_after"),
        "points": profile.get("points") or [],
        # SVIS-06: сглаживание сохраняет единицы; спектр -- факты шага
        "units": _envelope_units(response, "units"),
        "frequency_units": _envelope_units(response, "frequency_units"),
        "period_units": _envelope_units(response, "period_units"),
    }


# ── Экстракторы добора PGV-10 (обёрнутые ответы {mode,status,profile}) ─


def _profile_of(response: Mapping[str, Any]) -> Mapping[str, Any]:
    """Обёртка остановок Предобработки {mode, status, profile}: срез
    берётся из фактического profile; плоский ответ (без обёртки) --
    как есть (честные формы обоих видов)."""
    profile = response.get("profile")
    return profile if isinstance(profile, dict) else response


def _envelope_units(response: Mapping[str, Any], key: str) -> Optional[Mapping[str, Any]]:
    """SVIS-06: unit-факт конверта остановки Предобработки (units /
    transformed_units / frequency_units / period_units) для frozen среза.
    Legacy-ответы без поля -- честное отсутствие (None), не фабрикация."""
    value = response.get(key)
    return value if isinstance(value, dict) else None


def _preprocessing_regularity_table(response: Mapping[str, Any]) -> dict[str, Any]:
    """Остановка «Регулярность»: профиль временной оси -> таблица
    поле/значение (зеркало RegularityProfileOut, apps/api/schemas.py)."""
    profile = _profile_of(response)
    rows = [
        {"field": "date_column", "selected": profile.get("date_column")},
        {"field": "entity_column", "selected": profile.get("entity_column")},
        {
            "field": "frequency",
            "selected": profile.get("detected_frequency")
            or profile.get("target_frequency"),
        },
        {"field": "is_sorted", "selected": profile.get("is_sorted")},
        {"field": "sort_violations", "selected": profile.get("sort_violations")},
        {"field": "invalid_date_count", "selected": profile.get("invalid_date_count")},
        {"field": "duplicate_count", "selected": profile.get("duplicate_count")},
        {"field": "gap_count", "selected": profile.get("gap_count")},
        {
            "field": "missing_period_count",
            "selected": profile.get("missing_period_count"),
        },
        {"field": "total_violations", "selected": profile.get("total_violations")},
    ]
    return {
        "applicable": profile.get("applicable"),
        "reason": profile.get("applicability_message"),
        "columns": ["field", "selected"],
        "rows": rows,
        "row_count": len(rows),
    }


def _regularity_gap_map(response: Mapping[str, Any]) -> dict[str, Any]:
    """Таймлайн событий (validation/regularity.py::regularity_timeline):
    события разрывов/дублей/сортировки -- chart-форма (events) И табличная
    (columns/rows) для второй секции mixed-сайта."""
    events = response.get("events") or []
    rows = [
        {
            "date": event.get("date"),
            "kind": event.get("kind"),
            "group": event.get("group"),
        }
        for event in events
        if isinstance(event, dict)
    ]
    return {
        "events": events,
        "truncated": response.get("truncated"),
        "date_column": response.get("date_column"),
        "entity_column": response.get("entity_column"),
        "min_date": response.get("min_date"),
        "max_date": response.get("max_date"),
        "columns": ["date", "kind", "group"],
        "rows": rows,
        "row_count": len(rows),
    }


def _preprocessing_decomposition_series(response: Mapping[str, Any]) -> dict[str, Any]:
    """Остановка «Декомпозиция ряда» (build_preprocessing_decomposition):
    STL-компоненты вдоль временной оси."""
    profile = _profile_of(response)
    return {
        "series": profile.get("points") or [],
        "method": profile.get("method"),
        "period": profile.get("period"),
        "n_points": profile.get("n_points"),
        "applicable": profile.get("applicable"),
        "reason": profile.get("reason"),
        "units": _envelope_units(response, "units"),  # SVIS-06
    }


def _variance_series(response: Mapping[str, Any]) -> dict[str, Any]:
    profile = _profile_of(response)
    return {
        "series": profile.get("points") or [],
        "selected_method": profile.get("selected_method"),
        "lambda_value": profile.get("lambda_value"),
        "applicable": profile.get("applicable"),
        "reason": profile.get("reason"),
        # SVIS-06: единицы до/после -- self-describing frozen срез
        "units": _envelope_units(response, "units"),
        "transformed_units": _envelope_units(response, "transformed_units"),
    }


def _variance_rolling(response: Mapping[str, Any]) -> dict[str, Any]:
    profile = _profile_of(response)
    return {
        "series": profile.get("points") or [],
        "selected_method": profile.get("selected_method"),
        "applicable": profile.get("applicable"),
        "reason": profile.get("reason"),
        "units": _envelope_units(response, "units"),  # SVIS-06
        "transformed_units": _envelope_units(response, "transformed_units"),
    }


def _variance_methods(response: Mapping[str, Any]) -> dict[str, Any]:
    profile = _profile_of(response)
    return {
        "candidates": profile.get("candidates") or [],
        "selected_method": profile.get("selected_method"),
        "applicable": profile.get("applicable"),
        "reason": profile.get("reason"),
    }


def _variance_distribution(response: Mapping[str, Any]) -> dict[str, Any]:
    profile = _profile_of(response)
    return {
        "bins": profile.get("histogram") or [],
        "selected_method": profile.get("selected_method"),
        "applicable": profile.get("applicable"),
        "reason": profile.get("reason"),
        "units": _envelope_units(response, "units"),  # SVIS-06
        "transformed_units": _envelope_units(response, "transformed_units"),
    }


def _variance_diagnostics(response: Mapping[str, Any]) -> dict[str, Any]:
    profile = _profile_of(response)
    before = profile.get("diagnostics_before") or {}
    after = profile.get("diagnostics_after") or {}
    return {
        "cards": [
            {"label": "corr(mean, σ)", "value": after.get("mean_std_correlation")},
            {"label": "Brown–Forsythe p", "value": after.get("levene_pvalue")},
            {
                "label": "block_variance_ratio",
                "value": after.get("block_variance_ratio"),
            },
            {"label": "ARCH-LM p", "value": after.get("arch_lm_pvalue")},
        ],
        "diagnostics_before": before,
        "diagnostics_after": after,
        "applicable": profile.get("applicable"),
        "reason": profile.get("reason"),
    }


def _stationarity_overview(response: Mapping[str, Any]) -> dict[str, Any]:
    """Остановка «Стационарность»: ряд до/после (chart) И сравнение
    тестов (таблица) из ОДНОГО фактического ответа (mixed-сайт)."""
    profile = _profile_of(response)
    tests = profile.get("tests") or []
    rows = [
        {
            "test": test.get("test") or test.get("label"),
            "p_before": test.get("before_p_value"),
            "p_after": test.get("after_p_value"),
        }
        for test in tests
        if isinstance(test, dict)
    ]
    return {
        "series": profile.get("points") or [],
        "tests": tests,
        "selected_method": profile.get("selected_method"),
        "applicable": profile.get("applicable"),
        "reason": profile.get("reason"),
        "units": _envelope_units(response, "units"),  # SVIS-06
        "columns": ["test", "p_before", "p_after"],
        "rows": rows,
        "row_count": len(rows),
    }


def _spectral_periodogram(response: Mapping[str, Any]) -> dict[str, Any]:
    """Остановка «Спектральный анализ»: Welch-PSD (chart) И частотные
    диапазоны (таблица) из ОДНОГО ответа."""
    profile = _profile_of(response)
    bands = profile.get("bands") or []
    rows = [
        {
            "band": band.get("label"),
            "power_share": band.get("power_share"),
        }
        for band in bands
        if isinstance(band, dict)
    ]
    return {
        "series": profile.get("welch") or [],
        "bands": bands,
        "candidates": profile.get("candidates") or [],
        "applicable": profile.get("applicable"),
        "reason": profile.get("reason"),
        "units": _envelope_units(response, "units"),  # SVIS-06
        "frequency_units": _envelope_units(response, "frequency_units"),
        "period_units": _envelope_units(response, "period_units"),
        "columns": ["band", "power_share"],
        "rows": rows,
        "row_count": len(rows),
    }


def _feature_eng_overview(response: Mapping[str, Any]) -> dict[str, Any]:
    """Остановка «Генерация признаков»: превью (chart) И каталог
    признаков (таблица) из ОДНОГО ответа."""
    profile = _profile_of(response)
    catalog = profile.get("catalog") or []
    rows = [
        {
            "name": item.get("name"),
            "family": item.get("family"),
            "coverage": item.get("coverage"),
        }
        for item in catalog
        if isinstance(item, dict)
    ]
    return {
        "series": profile.get("preview_points") or [],
        "catalog": catalog,
        "lag_correlations": profile.get("lag_correlations") or [],
        "applicable": profile.get("applicable"),
        "reason": profile.get("reason"),
        "units": _envelope_units(response, "units"),  # SVIS-06
        "columns": ["name", "family", "coverage"],
        "rows": rows,
        "row_count": len(rows),
    }


def _scaling_overview(response: Mapping[str, Any]) -> dict[str, Any]:
    """Остановка «Масштабирование»: превью (chart) И сравнение
    масштабов (таблица) из ОДНОГО ответа."""
    profile = _profile_of(response)
    ranges = profile.get("range_points") or []
    rows = [
        {
            "column": item.get("column"),
            "log_scale_before": item.get("log_scale_before"),
            "log_scale_after": item.get("log_scale_after"),
        }
        for item in ranges
        if isinstance(item, dict)
    ]
    return {
        "series": profile.get("preview_points") or [],
        "recommended_method": profile.get("recommended_method"),
        "range_points": ranges,
        "applicable": profile.get("applicable"),
        "reason": profile.get("reason"),
        "units": _envelope_units(response, "units"),  # SVIS-06
        "transformed_units": _envelope_units(response, "transformed_units"),
        "columns": ["column", "log_scale_before", "log_scale_after"],
        "rows": rows,
        "row_count": len(rows),
    }


def _missing_coverage_heatmap(response: Mapping[str, Any]) -> dict[str, Any]:
    """Теплокарта покрытия (PGV-03: {columns, bins,...}) -- PGV-10
    аддитивно разворачивает фактические bins (MissingMatrixBinOut:
    missing_share по колонкам) в каноническую форму html_heatmap
    {row_headings, column_headings, cells}: печатная секция строится из
    ТЕХ ЖЕ замороженных данных, без пересчёта (§6)."""
    columns = [str(c) for c in response.get("columns") or []]
    bins = response.get("bins") or []
    row_headings: list[str] = []
    cells: list[list[Any]] = []
    for bin_record in bins:
        if not isinstance(bin_record, dict):
            continue
        row_headings.append(
            f"Строки {bin_record.get('row_start')}–{bin_record.get('row_end')}"
        )
        share = bin_record.get("missing_share") or {}
        cells.append([share.get(column) for column in columns])
    return {
        "columns": columns,
        "bins": bins,
        "rows_per_bin": response.get("rows_per_bin"),
        "total_rows": response.get("total_rows"),
        "heatmap_scale": {"domain": [0, 1], "center": None, "palette": "sequential", "null_policy": "distinct", "units": {"value": "доля", "reason": None}, "color_policy": "missing-share/1"},
        "row_headings": row_headings,
        "column_headings": columns,
        "cells": cells,
    }


def _outlier_series_profile_mixed(response: Mapping[str, Any]) -> dict[str, Any]:
    """Ряд с границами метода (PGV-03 chart-форма) + PGV-10 аддитивно:
    границы колонок -- табличная форма второй секции mixed-сайта
    (ОДИН фактический ответ, без пересчёта, §6)."""
    bounds = response.get("bounds") or {}
    rows = []
    if isinstance(bounds, dict):
        for column, bound in bounds.items():
            bound_rec = bound if isinstance(bound, dict) else {}
            rows.append(
                {
                    "column": column,
                    "lower": bound_rec.get("lower"),
                    "upper": bound_rec.get("upper"),
                }
            )
    return {
        "series": response.get("points") or [],
        "bounds": bounds,
        "units": _envelope_units(response, "units"),  # SVIS-06
        "columns": ["column", "lower", "upper"],
        "rows": rows,
        "row_count": len(rows),
    }


def _detail_level_sampling(
    response: Mapping[str, Any], params: Optional[Mapping[str, Any]]
) -> dict[str, Any]:
    """detail_level=compact -- потолок ТОЧЕК ОТОБРАЖЕНИЯ при полном
    расчёте (Task 97.3): честный truncated с фактическим cap (AC08:
    скрытого detail upgrade нет); иначе full."""
    profile = _profile_of(response)
    points = profile.get("points") or []
    total = profile.get("n_points") or profile.get("n_observations")
    if (
        (params or {}).get("detail_level") == "compact"
        and isinstance(total, int)
        and len(points) < total
    ):
        return {
            "applicable": True,
            "mode": "truncated",
            "point_cap": len(points),
            "reason": None,
        }
    return {"applicable": True, "mode": "full", "point_cap": None, "reason": None}


def _forecast_chart(response: Mapping[str, Any]) -> dict[str, Any]:
    # PGV-12: forecast_artifact_ref -- из forecast_id фактического
    # выпуска (refs без фабрикации; origin/alpha -- trusted параметры).
    # SVIS-08: аддитивные факты источника (срез/модель/сводка границ из
    # ФАКТИЧЕСКИХ точек); legacy-ответ без полей -- честное отсутствие.
    payload: dict[str, Any] = {
        "forecast_artifact_ref": response.get("forecast_id") or None,
        "points": response.get("points") or [],
        "history": response.get("history") or {},
        "horizon": response.get("horizon"),
        "alpha": response.get("alpha"),
        "alpha_effective": response.get("alpha_effective"),
        "ci_method": response.get("ci_method"),
    }
    if response.get("cutoff_label"):
        payload["cutoff_label"] = response.get("cutoff_label")
    if response.get("model_name"):
        payload["model_name"] = response.get("model_name")
    points = payload["points"]
    if points:
        from apps.api.scientific_modeling_meta import interval_bounds_summary

        payload["interval_bounds"] = interval_bounds_summary(points)
    return payload


def _panel_forecast_chart(response: Mapping[str, Any]) -> dict[str, Any]:
    # PGV-12: panel_model_id -- ref панельной модели (AC14, refs без
    # фабрикации; entity scope -- dimensions снапшота из entities).
    # SVIS-08: состав снапшота и метод -- аддитивные факты (выбор
    # сущностей остаётся display selection экрана, не срезом).
    payload: dict[str, Any] = {
        "panel_model_id": response.get("model_id") or None,
        "panel": response.get("panel") or {},
        "entities": response.get("entities") or [],
        "horizon": response.get("horizon"),
    }
    entities = payload["entities"]
    if entities:
        payload["entity_count"] = len(
            [entry for entry in entities if isinstance(entry, dict)]
        )
    if response.get("method"):
        payload["method"] = response.get("method")
    return payload


def _panel_forecast_table(response: Mapping[str, Any]) -> dict[str, Any]:
    # PGV-12: каноническая печатная форма {columns, rows} -- по-сущностные
    # строки прогноза (entity/date/point) с ЧЕСТНЫМИ границами интервала
    # (None, если адаптер не отдал lower/upper -- §13 «interval metadata
    # верны», нули не фабрикуются).
    rows: list[dict[str, Any]] = []
    for entry in response.get("entities") or []:
        if isinstance(entry, dict):
            dates = entry.get("dates") or []
            points = entry.get("point") or []
            lowers = entry.get("lower") or []
            uppers = entry.get("upper") or []
            for index, date in enumerate(dates):
                rows.append(
                    {
                        "entity": entry.get("entity"),
                        "date": date,
                        "forecast": (
                            points[index] if index < len(points) else None
                        ),
                        "lower": (
                            lowers[index] if index < len(lowers) else None
                        ),
                        "upper": (
                            uppers[index] if index < len(uppers) else None
                        ),
                    }
                )
        elif entry:
            rows.append(
                {"entity": str(entry), "date": None, "forecast": None,
                 "lower": None, "upper": None}
            )
    return {
        "panel_model_id": response.get("model_id") or None,
        "entities": response.get("entities") or [],
        "variables": response.get("variables") or [],
        "panel": response.get("panel") or {},
        "horizon": response.get("horizon"),
        # SVIS-08: состав снапшота/метод -- аддитивные факты (legacy без
        # полей -- честное отсутствие).
        "entity_count": len(
            [entry for entry in (response.get("entities") or []) if isinstance(entry, dict)]
        ),
        **({"method": response.get("method")} if response.get("method") else {}),
        **_print_table(
            ["entity", "date", "forecast", "lower", "upper"],
            rows,
            target={},
        ),
    }


def _backtest_comparison_data(
    backtests: Mapping[str, Any],
) -> dict[str, Any]:
    """Срез session.modeling_artifacts['backtests'] для вида сравнения:
    метрики и per-fold метрики каждой модели (реальные записи).
    SVIS-08: условия сопоставимости (objective/horizon/n_folds/strategy/
    cohort_id) -- аддитивные факты записи; legacy без полей -- честное
    отсутствие (строки условий строит scientific_modeling_meta)."""
    models = []
    for model_id, entry in (backtests or {}).items():
        entry = entry if isinstance(entry, dict) else {}
        model: dict[str, Any] = {
            "model_id": model_id,
            "model_name": entry.get("model_name"),
            "status": entry.get("status"),
            "strategy": entry.get("strategy"),
            "metrics": entry.get("metrics") or {},
            "fold_metrics": [
                {
                    "fold": fold.get("fold"),
                    "status": fold.get("status"),
                    "metrics": fold.get("metrics") or {},
                }
                for fold in (
                    entry.get("folds") or []
                    if isinstance(entry.get("folds"), list)
                    else []
                )
                if isinstance(fold, dict)
            ],
        }
        for key in ("objective", "horizon", "n_folds", "cohort_id"):
            if entry.get(key) is not None:
                model[key] = entry.get(key)
        models.append(model)
    return {"models": models, "model_count": len(models)}


def _backtest_oof_data(backtests: Mapping[str, Any]) -> dict[str, Any]:
    """OOF-ряды бэктестов (predictions fold'ов) -- реальные записи.
    SVIS-08: n_folds/horizon -- аддитивные факты источника (границы
    folds/screen-геометрия строится на экране из fold_predictions)."""
    models = []
    for model_id, entry in (backtests or {}).items():
        entry = entry if isinstance(entry, dict) else {}
        oof = entry.get("oof") if isinstance(entry.get("oof"), list) else []
        predictions = [
            point
            for fold in (
                entry.get("folds") or []
                if isinstance(entry.get("folds"), list)
                else []
            )
            if isinstance(fold, dict)
            for point in (fold.get("predictions") or [])
            if isinstance(point, dict)
        ]
        model: dict[str, Any] = {
            "model_id": model_id,
            "model_name": entry.get("model_name"),
            "oof": oof,
            "fold_predictions": predictions,
        }
        for key in ("n_folds", "horizon", "objective", "strategy"):
            if entry.get(key) is not None:
                model[key] = entry.get(key)
        models.append(model)
    return {"models": models, "model_count": len(models)}


def _tasks_causes_data(response: Mapping[str, Any]) -> dict[str, Any]:
    """Срез ответа /tasks/causes: fold-важность (реальный метод ответа).
    not_computed НЕ фабрикуется: данные вида -- только available-метод
    (адаптер вызывает freeze только при available, см. wiring)."""
    return {"method": response.get("method") or {}, "card": response.get("card") or {}}


# ── Экстракторы PGV-12 (Export modeling/forecast/panel) ──────────────
# Срезы фактических ответов остановок моделирования/прогнозирования:
# печатные формы ({columns, rows}/{cards}) достраиваются АДДИТИВНО из
# ТЕХ ЖЕ frozen данных (паритет добора PGV-10/11); панельные виды несут
# явный список entity_ids (AC14: entities не смешиваются).


def _workflow_stage_rows(pipeline: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for stage, status in (pipeline or {}).items():
        if isinstance(status, str):
            rows.append({"stage": str(stage), "status": status})
    return rows


def _model_stage_flags(artifacts: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    backtests = artifacts.get("backtests") or {}
    baselines = artifacts.get("baselines") or {}
    tunings = artifacts.get("tuning") or {}
    diagnostics = artifacts.get("diagnostics") or {}
    cards = artifacts.get("model_cards") or {}
    selection = artifacts.get("selection") or {}
    selected_model_id = (
        selection.get("selected_model_id") if isinstance(selection, dict) else None
    )
    model_ids: set[str] = set()
    for source in (baselines, backtests, tunings, diagnostics):
        if isinstance(source, dict):
            model_ids.update(str(key) for key in source)
    if isinstance(cards, dict):
        for entry in cards.values():
            card = entry.get("card") if isinstance(entry, dict) else None
            if isinstance(card, dict) and card.get("model_id"):
                model_ids.add(str(card["model_id"]))
    return {
        model_id: {
            "baseline": model_id in baselines,
            "backtest": model_id in backtests,
            "tuning": model_id in tunings,
            "diagnostics": model_id in diagnostics,
            "selection": bool(selected_model_id) and model_id == str(selected_model_id),
            "card": any(
                isinstance(entry, dict)
                and isinstance(entry.get("card"), dict)
                and str((entry.get("card") or {}).get("model_id") or "") == model_id
                for entry in (cards.values() if isinstance(cards, dict) else [])
            ),
        }
        for model_id in sorted(model_ids)
    }


def _modeling_workflow_overview(response: Mapping[str, Any]) -> dict[str, Any]:
    """Срез GET /v1/session/modeling/state: научные таблицы workflow --
    статусы стадий (pipeline) и per-model фактура (artifacts); не
    controls/spinner (spec §5)."""
    pipeline = response.get("pipeline") or {}
    artifacts = response.get("artifacts") or {}
    models = _model_stage_flags(artifacts)
    return _print_table(
        ["stage", "status"],
        _workflow_stage_rows(pipeline),
        target={
            "models": models,
            "model_count": len(models),
            "stale": bool(response.get("stale")),
        },
    )


def _modeling_traceability(response: Mapping[str, Any]) -> dict[str, Any]:
    """Срез GET /v1/session/modeling/context: карточки трассируемости
    (trace-node) + checkpoint refs момента подтверждения EDA handoff."""
    trace = response.get("traceability") or {}
    checkpoint = response.get("checkpoint") or {}
    nodes = [
        node for node in (trace.get("nodes") or []) if isinstance(node, dict)
    ]
    rows = [
        {
            "node": node.get("label"),
            "status": node.get("status"),
            "blocking": bool(node.get("blocking")),
        }
        for node in nodes
    ]
    return _print_table(
        ["node", "status", "blocking"],
        rows,
        target={
            "nodes": nodes,
            "summary": trace.get("summary") or {},
            "checkpoint_id": checkpoint.get("checkpoint_id") or None,
            "snapshot_id": checkpoint.get("snapshot_id") or None,
            "ready": bool(response.get("ready")),
            # PGV-12: печатная форма html_cards (мост печати -- {cards})
            # -- по-узловые статусы трассируемости (значение -- честный
            # статус, не «pass»).
            "cards": [
                {"label": str(node.get("label") or node.get("id") or "узел"),
                 "value": str(node.get("status") or "unknown")}
                for node in nodes
            ],
        },
    )


def _metric_fields(metrics: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "mae": metrics.get("mae"),
        "rmse": metrics.get("rmse"),
        "mase": metrics.get("mase"),
    }


def _modeling_panel_metrics(response: Mapping[str, Any]) -> dict[str, Any]:
    """Срез POST /v1/session/modeling/panel/backtest: per-entity метрики
    (panel.entity_metrics) + pooled; AC14 -- entity_ids перечислены
    ЯВНО (панельные виды не смешиваются с single-series)."""
    panel = response.get("panel") or {}
    entity_metrics = panel.get("entity_metrics") or {}
    entity_ids = [
        str(entity) for entity in (panel.get("entity_columns_order") or [])
    ] or sorted(str(key) for key in entity_metrics)
    rows = [
        {"entity": entity, **_metric_fields(entity_metrics.get(entity) or {})}
        for entity in entity_ids
    ]
    return _print_table(
        ["entity", "mae", "rmse", "mase"],
        rows,
        target={
            "panel_model_id": response.get("model_id") or None,
            "model_name": response.get("model_name"),
            "status": response.get("status"),
            "entity_ids": entity_ids,
            "pooled": _metric_fields(
                panel.get("pooled_metrics") or response.get("metrics") or {}
            ),
            "folds": [
                {"fold": fold.get("fold"), "status": fold.get("status")}
                for fold in (response.get("folds") or [])
                if isinstance(fold, dict)
            ],
            "n_folds": response.get("n_folds"),
            "horizon": response.get("horizon"),
        },
    )


def _modeling_diagnostics(response: Mapping[str, Any]) -> dict[str, Any]:
    """Срез POST /v1/session/modeling/diagnostics: отчёт тестов остатков
    + lineage (OOF-источник/параметры/backtest_run_id -- refs без
    фабрикации)."""
    tests = [
        item
        for item in (response.get("diagnostics") or [])
        if isinstance(item, dict)
    ]
    rows = [
        {
            "test": item.get("test"),
            "applicable": item.get("applicable"),
            "statistic": item.get("statistic"),
            "p_value": item.get("p_value"),
            "status": item.get("status"),
            "reason": item.get("reason"),
        }
        for item in tests
    ]
    return _print_table(
        ["test", "applicable", "statistic", "p_value", "status", "reason"],
        rows,
        target={
            "model_id": response.get("model_id") or None,
            "target_column": response.get("target_column") or None,
            "backtest_run_id": response.get("backtest_run_id") or None,
            "residuals_source": response.get("residuals_source"),
            "params_source": response.get("params_source"),
            "params": response.get("params") or {},
            "alpha": response.get("alpha"),
            "residuals_count": response.get("residuals_count"),
            "cohort_id": response.get("cohort_id") or None,
        },
    )


def _forecast_comparison(response: Mapping[str, Any]) -> dict[str, Any]:
    """Срез POST /v1/session/forecasting/forecast/compare: наложение уже
    построенных прогнозов (чипы model_name·horizon; FORECAST-1 §5.6 --
    без нового ранжирования)."""
    runs = [
        run for run in (response.get("forecasts") or []) if isinstance(run, dict)
    ]
    rows = [
        {
            "forecast_id": run.get("forecast_id"),
            "model_name": run.get("model_name"),
            "horizon": run.get("horizon"),
            "ci_method": run.get("ci_method"),
            "alpha_effective": run.get("alpha_effective"),
        }
        for run in runs
    ]
    refs = sorted(
        {
            str(run.get("forecast_id"))
            for run in runs
            if run.get("forecast_id")
        }
    )
    cards = [
        {
            "label": (
                f"{run.get('model_name')} · H={run.get('horizon')}"
            ),
            "value": str(run.get("forecast_id") or ""),
        }
        for run in runs
    ]
    return _print_table(
        ["forecast_id", "model_name", "horizon", "ci_method", "alpha_effective"],
        rows,
        target={
            "cards": cards,
            "forecast_artifact_refs": refs,
            "count": len(runs),
        },
    )


def _sensitivity_rows(sensitivity: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows = []
    combos = [
        combo
        for combo in (sensitivity.get("combos") or [])
        if isinstance(combo, dict)
    ]
    for index, combo in enumerate(combos, start=1):
        points = [
            point
            for point in (combo.get("points") or [])
            if isinstance(point, dict)
        ]
        terminal = points[-1].get("value") if points else None
        rows.append(
            {
                "combo": index,
                "params": json.dumps(
                    combo.get("params") or {}, sort_keys=True, ensure_ascii=False
                ),
                "terminal": terminal,
                "steps": len(points),
            }
        )
    return rows


def _forecast_sensitivity(response: Mapping[str, Any]) -> dict[str, Any]:
    """Срез POST /v1/session/forecasting/forecast/{id}/sensitivity: веер
    чувствительности по границам param_space (§5.7); усечение до
    8 комбинаций переносится как есть (truncated)."""
    sensitivity = response.get("sensitivity") or {}
    rows = _sensitivity_rows(sensitivity)
    combos = [
        combo
        for combo in (sensitivity.get("combos") or [])
        if isinstance(combo, dict)
    ]
    cards = [
        {
            "label": f"#{row['combo']}: {row['params']}",
            "value": row["terminal"],
        }
        for row in rows
    ]
    return _print_table(
        ["combo", "params", "terminal", "steps"],
        rows,
        target={
            "cards": cards,
            "varied_axes": [
                str(axis) for axis in (sensitivity.get("varied_axes") or [])
            ],
            "truncated": bool(sensitivity.get("truncated")),
            "forecast_artifact_ref": response.get("forecast_id") or None,
            "model_name": response.get("model_name"),
            "horizon": response.get("horizon"),
            "combo_count": len(combos),
        },
    )


def _forecast_accuracy(response: Mapping[str, Any]) -> dict[str, Any]:
    """Срез ответа прогноза: ожидаемая точность ПО РЕЗУЛЬТАТАМ БЭКТЕСТА
    (spec_forecasting2 §5.4); отсутствие метрики -- None, не ноль (§3.6).
    SVIS-08: винтаж метрик (expected_accuracy_source/horizon/cutoff) --
    аддитивные факты; legacy без полей -- честное отсутствие."""
    accuracy = response.get("expected_accuracy") or {}
    labels = [
        ("mae", "MAE"),
        ("rmse", "RMSE"),
        ("mape", "MAPE, %"),
        ("mase", "MASE"),
        ("mse", "MSE"),
    ]
    rows = [
        {"metric": key, "label": label, "value": accuracy.get(key)}
        for key, label in labels
    ]
    target: dict[str, Any] = {
        "cards": [
            {"label": label, "value": accuracy.get(key)}
            for key, label in labels
        ],
        "coverage": response.get("prediction_interval_coverage"),
        "forecast_artifact_ref": response.get("forecast_id") or None,
        "model_name": response.get("model_name"),
        "method_note": "по результатам бэктеста -- не точность этого прогноза",
    }
    if response.get("expected_accuracy_source"):
        target["expected_accuracy_source"] = response.get("expected_accuracy_source")
    if response.get("horizon") is not None:
        target["horizon"] = response.get("horizon")
    if response.get("cutoff_label"):
        target["cutoff_label"] = response.get("cutoff_label")
    return _print_table(
        ["metric", "value"],
        rows,
        target=target,
    )


def _monitoring_d12(response: Mapping[str, Any]) -> dict[str, Any]:
    """Срез записи сверки D12 (POST/GET monitoring/comparisons): frozen
    пары actual-vs-forecast + агрегаты с честными null (DOCLOG-8 §6)."""
    record = response.get("comparison") or {}
    result = record.get("result") or {}
    alignment = result.get("alignment") or {}
    pairs = [
        pair for pair in (result.get("pairs") or []) if isinstance(pair, dict)
    ]
    rows = [
        {
            "period_label": pair.get("period_label"),
            "forecast": pair.get("forecast"),
            "actual": pair.get("actual"),
            "error": pair.get("error"),
            "ape": pair.get("ape"),
            "interval_hit": pair.get("interval_hit"),
        }
        for pair in pairs
    ]
    return _print_table(
        ["period_label", "forecast", "actual", "error", "ape", "interval_hit"],
        rows,
        target={
            "comparison_id": record.get("comparison_id") or None,
            "forecast_vintage_ref": record.get("forecast_artifact_id") or None,
            "actual_vintage_ref": record.get("actual_batch_id") or None,
            "target_name": record.get("target_name"),
            "entity_id": record.get("entity_id"),
            "units_check": record.get("units_check"),
            "status": record.get("status"),
            "matured_count": record.get("matured_count"),
            "excluded_count": record.get("excluded_count"),
            "out_of_horizon_count": record.get("out_of_horizon_count"),
            "excluded_labels": alignment.get("excluded_labels") or [],
            "out_of_horizon_labels": alignment.get("out_of_horizon_labels") or [],
            "aggregates": result.get("aggregates") or {},
            "threshold_result": result.get("threshold_result"),
            "forecast_origin": result.get("forecast_origin") or {},
        },
    )


def _ih_source_facts(response: Mapping[str, Any]) -> dict[str, Any]:
    """SVIS-07: факты метода IH (estimator/baseline/FDR) и знаменатели
    условной карты. Legacy-ответы без фактов -- честное отсутствие
    (ключи не добавляются), не фабрикация."""
    facts: dict[str, Any] = {}
    for key in ("estimator", "baseline_method", "fdr_method"):
        if response.get(key) is not None:
            facts[key] = response.get(key)
    if response.get("permutations") is not None:
        facts["permutations"] = response.get("permutations")
    if response.get("target_bins") is not None:
        facts["target_bins"] = response.get("target_bins")
    row_counts = response.get("conditional_row_counts")
    if isinstance(row_counts, list) and row_counts:
        facts["conditional_row_counts"] = row_counts
    missing_bins = response.get("conditional_missing_bins")
    if isinstance(missing_bins, list) and missing_bins:
        facts["conditional_missing_bins"] = missing_bins
    return facts


def _ih_results_data(response: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "results": response.get("results") or [],
        "synergies": response.get("synergies") or [],
        "recommendations": response.get("recommendations") or [],
        **_ih_source_facts(response),  # SVIS-07
    }


def _timeseries_data(response: Mapping[str, Any]) -> dict[str, Any]:
    data = {
        "series": response.get("points") or [],
        "was_resorted": response.get("was_resorted"),
        "column": response.get("column"),
        "date_column": response.get("date_column"),
    }
    if isinstance(response.get("units"), dict) and isinstance(response.get("gaps"), list):
        from copy import deepcopy
        data["shared_chart"] = {"kind": "timeseries", "data": deepcopy(dict(response))}
    return data


def _range_count(response: Mapping[str, Any]) -> int:
    return int(response.get("non_null_count") or 0)


def _series_count(response: Mapping[str, Any]) -> int:
    return len(response.get("scatter") or [])


def _points_count(response: Mapping[str, Any]) -> int:
    return len(response.get("points") or [])


def _series_count_for_eda_rolling(response: Mapping[str, Any]) -> int:
    return len(response.get("rolling") or [])


def _breaks_series_count(response: Mapping[str, Any]) -> int:
    return len(response.get("series") or [])


def _smoothing_points_count(response: Mapping[str, Any]) -> int:
    profile = response.get("profile") or {}
    return len(profile.get("points") or [])


def _forecast_points_count(response: Mapping[str, Any]) -> int:
    return len(response.get("points") or [])


def _feature_scores_count(response: Mapping[str, Any]) -> int:
    return len(response.get("features") or [])


def _folds_count(response: Mapping[str, Any]) -> int:
    return len(response.get("folds") or [])


def _windowed_histogram_sampling(
    response: Mapping[str, Any], params: Optional[Mapping[str, Any]]
) -> dict[str, Any]:
    """Гистограмма/KDE: расчёт по ПОЛНОМУ столбцу (chart_data.py) --
    честный full; на zoom-диапазоне -- windowed с фактическим числом
    точек окна (скрытого detail upgrade нет, AC08)."""
    if _is_zoom(params):
        return {
            "applicable": True,
            "mode": "windowed",
            "point_cap": _range_count(response),
            "reason": None,
        }
    return {"applicable": True, "mode": "full", "point_cap": None, "reason": None}


def _units_table(response: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Таблицы строк/столбцов датасета: значения -- сырые данные ряда
    (units неизвестны из ответа -- legacy_unknown), счётчики --
    dimensionless. Две честные декларации вместо одной выдуманной."""
    return [
        {"value": None, "reason": "legacy_unknown"},
        {"value": "dimensionless", "reason": None},
    ]


# Алиас для таблиц upload (сырые значения + счётчики).
_UNITS_DIMENSIONLESS_TABLE = _units_table


# ── Спецификации адаптеров (48 wired view) ────────────────────────────


@dataclass(frozen=True)
class VisualAdapterSpec:
    """Декларация адаптера: срез ответа -> payload.data + units +
    sampling. Все функции чистые (никакой науки, только срез)."""

    view_id: str
    module_id: str
    renderer_kind: str  # payload.kind (mixed -> первичный kind)
    method: str
    extract: Callable[[Mapping[str, Any]], Any]
    units: Callable[[Mapping[str, Any]], list[dict[str, Any]]]
    sampling: Callable[
        [Mapping[str, Any], Optional[Mapping[str, Any]]], dict[str, Any]
    ]
    selection_keys: tuple[str, ...] = ()


def _spec(
    view_id: str,
    renderer_kind: str,
    method: str,
    extract: Callable[[Mapping[str, Any]], Any],
    units: list[dict[str, Any]] | Callable[[Mapping[str, Any]], list[dict[str, Any]]],
    sampling: Callable[
        [Mapping[str, Any], Optional[Mapping[str, Any]]], dict[str, Any]
    ]
    | dict[str, Any],
    selection_keys: tuple[str, ...] = (),
) -> VisualAdapterSpec:
    module_id = view_id.split(".", 1)[0]
    units_fn: Callable[[Mapping[str, Any]], list[dict[str, Any]]]
    if callable(units):
        units_fn = units
    else:
        units_fn = lambda _response: list(units)  # noqa: E731
    sampling_fn: Callable[
        [Mapping[str, Any], Optional[Mapping[str, Any]]], dict[str, Any]
    ]
    if callable(sampling):
        sampling_fn = sampling
    else:
        sampling_fn = lambda _response, _params: dict(sampling)  # noqa: E731
    return VisualAdapterSpec(
        view_id=view_id,
        module_id=module_id,
        renderer_kind=renderer_kind,
        method=method,
        extract=extract,
        units=units_fn,
        sampling=sampling_fn,
        selection_keys=selection_keys,
    )


_FULL = {
    "applicable": True, "mode": "full", "point_cap": None, "reason": None,
}
_DIMENSIONLESS = [{"value": "dimensionless", "reason": None}]
_PERCENT = [{"value": "percent", "reason": None}]

DISTRIBUTION_SELECTION = ("selected_column", "sampling", "bins")

ADAPTER_SPECS: dict[str, VisualAdapterSpec] = {
    # ── Upload (10) ──────────────────────────────────────────────────
    "upload.overview.preview": _spec(
        "upload.overview.preview", "html_table", "dataset_preview",
        _preview_table, _UNITS_DIMENSIONLESS_TABLE, dict(_FULL),
        selection_keys=("preview_rows", "selected_column"),
    ),
    "upload.overview.tech_table": _spec(
        "upload.overview.tech_table", "html_table", "dataset_columns_info",
        _columns_info_table, _UNITS_DIMENSIONLESS_TABLE, dict(_FULL),
        selection_keys=("selected_column",),
    ),
    "upload.quality.teaser": _spec(
        "upload.quality.teaser", "html_cards", "quality_teaser",
        _quality_cards, _DIMENSIONLESS, dict(_FULL),
        selection_keys=("selected_column",),
    ),
    "upload.chart.series": _spec(
        "upload.chart.series", "recharts_svg", "timeseries_points",
        _timeseries_data, _units_unknown, lambda r, p: _series_sampling(
            r, sampled_key="sampled", count_of=_points_count, params=p
        ),
        selection_keys=("selected_column", "window", "zoom"),
    ),
    "upload.chart.decomposition_shares": _spec(
        "upload.chart.decomposition_shares", "html_cards",
        "decomposition_shares", _decomposition_cards, _PERCENT, dict(_FULL),
        selection_keys=("selected_column",),
    ),
    "upload.chart.decomposition_series": _spec(
        "upload.chart.decomposition_series", "recharts_svg",
        "decomposition_series",
        _decomposition_series_data,
        _units_unknown, lambda r, p: _series_sampling(
            r, sampled_key="sampled", count_of=_points_count, params=p
        ),
        selection_keys=("selected_column",),
    ),
    "upload.distribution.scatter": _spec(
        "upload.distribution.scatter", "recharts_svg", "distribution_scatter",
        lambda r: {"series": r.get("scatter") or [], "distribution": copy.deepcopy(dict(r))},
        _units_unknown, lambda r, p: _series_sampling(
            r, sampled_key="scatter_sampled", count_of=_series_count, params=p
        ),
        selection_keys=("selected_column", "sampling"),
    ),
    "upload.distribution.histogram": _spec(
        "upload.distribution.histogram", "recharts_svg",
        "distribution_histogram",
        lambda r: {"bins": r.get("histogram") or []},
        _DIMENSIONLESS, _windowed_histogram_sampling,
        selection_keys=("selected_column", "sampling", "bins"),
    ),
    "upload.distribution.kde": _spec(
        "upload.distribution.kde", "recharts_svg", "distribution_kde",
        lambda r: {"curve": r.get("kde") or []},
        _units_unknown, _windowed_histogram_sampling,
        selection_keys=("selected_column", "sampling"),
    ),
    "upload.structure.schema": _spec(
        "upload.structure.schema", "html_table", "structure_detection",
        _structure_table, _UNITS_DIMENSIONLESS_TABLE, dict(_FULL),
        selection_keys=("detection_confidence",),
    ),
    # ── Validation (10) ──────────────────────────────────────────────
    "validation.data_types.matrix": _spec(
        "validation.data_types.matrix", "html_table", "validation_data_types",
        lambda r: _validation_check_data(r, "data_types"),
        _DIMENSIONLESS, dict(_FULL),
    ),
    "validation.formats.chart": _spec(
        "validation.formats.chart", "recharts_svg", "validation_formats",
        lambda r: {
            "series": [
                {"x": item.get("label"), "y": item.get("count")}
                for item in _validation_check_data(r, "formats").get("items")
            ],
            "summary": {
                key: _validation_check_data(r, "formats").get(key)
                for key in ("status", "count", "scope")
            },
        },
        _DIMENSIONLESS, dict(_FULL),
    ),
    "validation.ranges.overview": _spec(
        "validation.ranges.overview", "html_table", "validation_ranges",
        lambda r: _validation_check_data(r, "ranges"),
        _DIMENSIONLESS, dict(_FULL),
    ),
    "validation.consistency.overview": _spec(
        "validation.consistency.overview", "html_table",
        "validation_consistency",
        lambda r: _validation_check_data(r, "consistency"),
        _DIMENSIONLESS, dict(_FULL),
    ),
    "validation.uniqueness.overview": _spec(
        "validation.uniqueness.overview", "html_table",
        "validation_uniqueness",
        lambda r: _validation_check_data(r, "uniqueness"),
        _DIMENSIONLESS, dict(_FULL),
    ),
    "validation.inclusion.overview": _spec(
        "validation.inclusion.overview", "html_table",
        "validation_inclusion",
        lambda r: _validation_check_data(r, "inclusion"),
        _DIMENSIONLESS, dict(_FULL),
    ),
    "validation.referential.overview": _spec(
        "validation.referential.overview", "html_table",
        "validation_referential",
        lambda r: _validation_check_data(r, "referential"),
        _DIMENSIONLESS, dict(_FULL),
    ),
    "validation.text_quality.overview": _spec(
        "validation.text_quality.overview", "html_table",
        "validation_text_quality",
        lambda r: _validation_check_data(r, "text_quality"),
        _DIMENSIONLESS, dict(_FULL),
    ),
    "validation.regularity.overview": _spec(
        "validation.regularity.overview", "html_table",
        "validation_regularity",
        lambda r: _validation_check_data(r, "regularity"),
        _DIMENSIONLESS, dict(_FULL),
    ),
    "validation.sufficiency.overview": _spec(
        "validation.sufficiency.overview", "html_table",
        "validation_sufficiency",
        lambda r: _validation_check_data(r, "sufficiency"),
        _DIMENSIONLESS, dict(_FULL),
    ),
    # ── Preprocessing (6) ────────────────────────────────────────────
    "preprocessing.missing.overview": _spec(
        "preprocessing.missing.overview", "html_table", "missing_profile",
        _missing_profile_table, _PERCENT, dict(_FULL),
        selection_keys=("selected_column", "denominators"),
    ),
    "preprocessing.missing.coverage_matrix": _spec(
        "preprocessing.missing.coverage_matrix", "html_heatmap",
        "missing_coverage_matrix",
        _missing_coverage_heatmap, _PERCENT, dict(_FULL),
        selection_keys=("bins", "row_window"),
    ),
    "preprocessing.missing.correlation": _spec(
        "preprocessing.missing.correlation", "html_table",
        "missing_correlation",
        lambda r: {
            "columns": r.get("columns") or [],
            "matrix": r.get("matrix") or [],
        },
        _DIMENSIONLESS, dict(_FULL),
        selection_keys=("selected_column", "indicator_column"),
    ),
    "preprocessing.outliers.overview": _spec(
        "preprocessing.outliers.overview", "html_table", "outlier_profile",
        _outlier_profile_table, _DIMENSIONLESS, dict(_FULL),
        selection_keys=("method", "strategy", "denominators"),
    ),
    "preprocessing.outliers.series_profile": _spec(
        "preprocessing.outliers.series_profile", "recharts_svg",
        "outlier_series_profile",
        _outlier_series_profile_mixed,
        _units_unknown, lambda r, p: _series_sampling(
            r, sampled_key="sampled", count_of=_points_count, params=p
        ),
        selection_keys=("method", "strategy", "selected_column"),
    ),
    "preprocessing.smoothing.overview": _spec(
        "preprocessing.smoothing.overview", "recharts_svg",
        "smoothing_profile", _smoothing_profile, _units_unknown,
        lambda r, p: _full_sampling(
            r, zoom_cap_of=_smoothing_points_count, params=p
        ),
        selection_keys=("method", "window", "selected_column"),
    ),
    # ── Preprocessing добор PGV-10 (12 view; недобор PGV-03 сужен) ────
    "preprocessing.regularity.overview": _spec(
        "preprocessing.regularity.overview", "html_table",
        "preprocessing_regularity_profile",
        _preprocessing_regularity_table, _DIMENSIONLESS, dict(_FULL),
        selection_keys=("selected_column",),
    ),
    "preprocessing.regularity.gap_map": _spec(
        "preprocessing.regularity.gap_map", "recharts_svg",
        "preprocessing_regularity_timeline",
        _regularity_gap_map, _DIMENSIONLESS, dict(_FULL),
        selection_keys=("group",),
    ),
    "preprocessing.decomposition.overview": _spec(
        "preprocessing.decomposition.overview", "recharts_svg",
        "preprocessing_decomposition",
        _preprocessing_decomposition_series, _units_unknown,
        _detail_level_sampling,
        selection_keys=("selected_column", "period", "robust", "detail_level"),
    ),
    "preprocessing.variance_stab.series": _spec(
        "preprocessing.variance_stab.series", "recharts_svg",
        "variance_series",
        _variance_series, _units_unknown, dict(_FULL),
        selection_keys=("selected_column", "selected_method", "lambda_value"),
    ),
    "preprocessing.variance_stab.rolling": _spec(
        "preprocessing.variance_stab.rolling", "recharts_svg",
        "variance_rolling",
        _variance_rolling, _units_unknown, dict(_FULL),
        selection_keys=("selected_column", "selected_method"),
    ),
    "preprocessing.variance_stab.methods": _spec(
        "preprocessing.variance_stab.methods", "recharts_svg",
        "variance_methods",
        _variance_methods, _DIMENSIONLESS, dict(_FULL),
        selection_keys=("selected_column",),
    ),
    "preprocessing.variance_stab.distribution": _spec(
        "preprocessing.variance_stab.distribution", "recharts_svg",
        "variance_distribution",
        _variance_distribution, _units_unknown, dict(_FULL),
        selection_keys=("selected_column", "selected_method", "bins"),
    ),
    "preprocessing.variance_stab.diagnostics": _spec(
        "preprocessing.variance_stab.diagnostics", "html_cards",
        "variance_diagnostics",
        _variance_diagnostics, _DIMENSIONLESS, dict(_FULL),
        selection_keys=("selected_column",),
    ),
    "preprocessing.stationarity.overview": _spec(
        "preprocessing.stationarity.overview", "recharts_svg",
        "stationarity_profile",
        _stationarity_overview, _units_table, dict(_FULL),
        selection_keys=("selected_column", "alpha"),
    ),
    "preprocessing.spectral.periodogram": _spec(
        "preprocessing.spectral.periodogram", "recharts_svg",
        "spectral_periodogram",
        _spectral_periodogram, _units_table, dict(_FULL),
        selection_keys=("selected_column", "detail_level"),
    ),
    "preprocessing.feature_eng.overview": _spec(
        "preprocessing.feature_eng.overview", "recharts_svg",
        "feature_engineering_overview",
        _feature_eng_overview, _units_table, dict(_FULL),
        selection_keys=("selected_column",),
    ),
    "preprocessing.scaling.overview": _spec(
        "preprocessing.scaling.overview", "recharts_svg",
        "scaling_overview",
        _scaling_overview, _units_table, dict(_FULL),
        selection_keys=("selected_column",),
    ),
    # ── EDA (16) ─────────────────────────────────────────────────────
    "eda.descriptive.stats": _spec(
        "eda.descriptive.stats", "html_table", "descriptive_stats",
        _stats_table_data, _UNITS_DIMENSIONLESS_TABLE, dict(_FULL),
        selection_keys=("selected_column", "comparison_stage"),
    ),
    "eda.descriptive.distribution.scatter": _spec(
        "eda.descriptive.distribution.scatter", "recharts_svg",
        "eda_distribution_scatter",
        lambda r: {"series": r.get("scatter") or []},
        _units_unknown, lambda r, p: _series_sampling(
            r, sampled_key="scatter_sampled", count_of=_series_count, params=p
        ),
        selection_keys=("selected_column", "sampling"),
    ),
    "eda.descriptive.distribution.histogram": _spec(
        "eda.descriptive.distribution.histogram", "recharts_svg",
        "eda_distribution_histogram",
        lambda r: {"bins": r.get("histogram") or []},
        _DIMENSIONLESS, _windowed_histogram_sampling,
        selection_keys=("selected_column", "bins", "sampling"),
    ),
    "eda.descriptive.distribution.kde": _spec(
        "eda.descriptive.distribution.kde", "recharts_svg",
        "eda_distribution_kde",
        lambda r: {"curve": r.get("kde") or []},
        _units_unknown, _windowed_histogram_sampling,
        selection_keys=("selected_column", "sampling"),
    ),
    "eda.correlation.acf_pacf": _spec(
        "eda.correlation.acf_pacf", "recharts_svg", "acf_pacf",
        _acf_pacf_data,
        # ось лагов -- время в единицах ряда (units неизвестны);
        # коэффициенты корреляции -- dimensionless. Две честные
        # декларации вместо одной выдуманной.
        _units_table, dict(_FULL),
        selection_keys=("lags", "selected_column"),
    ),
    "eda.ih.metrics_table": _spec(
        "eda.ih.metrics_table", "html_table", "ih_metrics",
        lambda r: _print_table(
            ["feature", "kind", "n_observations", "mi", "h_x", "r",
             "r_adjusted", "p_value", "q_value"],
            _ih_metrics_rows(r.get("results") or []),
            target={
                "results": r.get("results") or [],
                "target_entropy": r.get("target_entropy"),
                "applicable": r.get("applicable"),
                "reason": r.get("reason"),
                **_ih_source_facts(r),  # SVIS-07
            },
        ),
        _DIMENSIONLESS, dict(_FULL),
        selection_keys=("factor_column", "bins"),
    ),
    "eda.ih.conditional_map": _spec(
        "eda.ih.conditional_map", "html_table", "ih_conditional_map",
        lambda r: {
            **_ih_conditional_print(
                r,
                r.get("conditional_matrix") or [],
                r.get("conditional_x_bins") or [],
                r.get("conditional_y_bins") or [],
                r.get("conditional_feature"),
            ),
            # экранная форма сохранена (аддитивность PGV-11)
            "matrix": r.get("conditional_matrix") or [],
            "x_bins": r.get("conditional_x_bins"),
            "y_bins": r.get("conditional_y_bins"),
            "conditional_feature": r.get("conditional_feature"),
            "applicable": r.get("applicable"),
            **_ih_source_facts(r),  # SVIS-07: знаменатели строк/NA-бины
        },
        _DIMENSIONLESS, dict(_FULL),
        selection_keys=("factor_column", "bins"),
    ),
    "eda.ih.results": _spec(
        "eda.ih.results", "html_table", "ih_results",
        lambda r: _print_table(
            ["feature", "kind", "n_observations", "mi", "h_x", "r",
             "r_adjusted", "p_value", "q_value"],
            _ih_metrics_rows(r.get("results") or []),
            target=_ih_results_data(r),
        ),
        _DIMENSIONLESS, dict(_FULL),
        selection_keys=("factor_column",),
    ),
    "eda.seasonality.spectrum": _spec(
        "eda.seasonality.spectrum", "recharts_svg", "seasonality_spectrum",
        lambda r: _print_table(
            ["rank", "period", "power_share"],
            [
                {
                    "rank": item.get("rank"),
                    "period": item.get("period"),
                    "power_share": item.get("power_share"),
                }
                for item in (r.get("candidates") or [])
                if isinstance(item, dict)
            ],
            target={
                "fft": r.get("fft") or [],
                "periodogram": r.get("periodogram") or [],
                "candidates": r.get("candidates") or [],
                "dominant_period": r.get("dominant_period"),
                "dominant_strength": r.get("dominant_strength"),
                "spectral_entropy": r.get("spectral_entropy"),
                "applicable": r.get("applicable"),
                "reason": r.get("reason"),
                # SVIS-07: базис фазовых границ + value-единицы
                # фазового профиля (доверенный слой SVIS-02).
                "phase_ci_basis": r.get("phase_ci_basis"),
                "units": _envelope_units(r, "units"),
            },
        ),
        _DIMENSIONLESS, dict(_FULL),
        selection_keys=("window", "selected_column"),
    ),
    "eda.stationarity.tests": _spec(
        "eda.stationarity.tests", "html_table", "stationarity_tests",
        lambda r: _print_table(
            ["test", "statistic", "p_value", "reject_null"],
            [
                {
                    "test": item.get("label") or item.get("id"),
                    "statistic": item.get("statistic"),
                    "p_value": item.get("p_value"),
                    "reject_null": item.get("reject_null"),
                }
                for item in (r.get("tests") or [])
                if isinstance(item, dict)
            ],
            target={
                "tests": r.get("tests") or [],
                "consensus": r.get("consensus"),
                "recommendation": r.get("recommendation"),
                "applicable": r.get("applicable"),
                "reason": r.get("reason"),
                # SVIS-07: порог α и value-единицы рядов/σ
                # (доверенный слой SVIS-02).
                "alpha": r.get("alpha"),
                "units": _envelope_units(r, "units"),
            },
        ),
        _DIMENSIONLESS, dict(_FULL),
        selection_keys=("test", "selected_column"),
    ),
    "eda.distribution.tests": _spec(
        "eda.distribution.tests", "html_table", "distribution_tests",
        lambda r: _print_table(
            ["test", "statistic", "p_value", "reject_normality"],
            [
                {
                    "test": item.get("label") or item.get("id"),
                    "statistic": item.get("statistic"),
                    "p_value": item.get("p_value"),
                    "reject_normality": item.get("reject_normality"),
                }
                for item in (r.get("tests") or [])
                if isinstance(item, dict)
            ],
            target={
                "tests": r.get("tests") or [],
                "summary": {
                    key: r.get(key)
                    for key in ("mean", "median", "std", "skewness", "excess_kurtosis")
                },
                "applicable": r.get("applicable"),
                "reason": r.get("reason"),
                # SVIS-07: факт подстройки бинов и value-единицы оси X
                # (доверенный слой SVIS-02).
                "bins": r.get("bins"),
                "requested_bins": r.get("requested_bins"),
                "units": _envelope_units(r, "units"),
            },
        ),
        _DIMENSIONLESS, dict(_FULL),
        selection_keys=("selected_column", "bins"),
    ),
    "eda.structural.breakpoints": _spec(
        "eda.structural.breakpoints", "recharts_svg", "structural_breaks",
        lambda r: _print_table(
            ["segment", "period", "n_observations", "mean", "std", "slope"],
            [
                {
                    "segment": item.get("id"),
                    "period": (
                        f"{item.get('start_label') or item.get('start_index')}"
                        " — "
                        f"{item.get('end_label') or item.get('end_index')}"
                    ),
                    "n_observations": item.get("n_observations"),
                    "mean": item.get("mean"),
                    "std": item.get("std"),
                    "slope": item.get("slope"),
                }
                for item in (r.get("segments") or [])
                if isinstance(item, dict)
            ],
            target={
                "series": r.get("series") or [],
                "cusum": r.get("cusum") or [],
                "segments": r.get("segments") or [],
                "break_count": r.get("break_count"),
                "applicable": r.get("applicable"),
                "reason": r.get("reason"),
                # SVIS-07: метод/поправка Холма/уровень CUSUM и value-
                # единицы оси ряда (доверенный слой SVIS-02).
                "model": r.get("model"),
                "penalty_multiplier": r.get("penalty_multiplier"),
                "alpha": r.get("alpha"),
                "p_adjust_method": r.get("p_adjust_method"),
                "cusum_level": (r.get("cusum") or {}).get("level")
                    if isinstance(r.get("cusum"), dict) else None,
                "units": _envelope_units(r, "units"),
            },
        ),
        _units_unknown, lambda r, p: _series_sampling(
            r, sampled_key="series_sampled", count_of=_breaks_series_count, params=p
        ),
        selection_keys=("method", "selected_column"),
    ),
    "eda.feature_select.scores": _spec(
        "eda.feature_select.scores", "recharts_svg", "feature_scores",
        lambda r: {
            "features": r.get("features") or [],
            "applicable": r.get("applicable"),
            "reason": r.get("reason"),
            # SVIS-07: пороги/α/факт поправки Granger -- self-describing
            # срез (пороги не перепечатываются выдумкой в печати).
            "alpha": r.get("alpha"),
            "correlation_threshold": r.get("correlation_threshold"),
            "vif_threshold": r.get("vif_threshold"),
            "granger_fdr_method": r.get("granger_fdr_method"),
        },
        _DIMENSIONLESS, dict(_FULL),
        selection_keys=("method", "selected_column"),
    ),
    "eda.feature_select.matrix": _spec(
        "eda.feature_select.matrix", "html_heatmap", "feature_matrix",
        lambda r: {
            # PGV-11: пары {row, column, pearson} развёрнуты в каноничную
            # форму html_heatmap {row_headings, column_headings, cells}
            # (одна color scale, row headers -- spec §7); домен шкалы
            # -- из фактических ячеек frozen данных (стабильная scale).
            **(_correlation_pairs_matrix(r.get("correlation_matrix") or [])
               or {"row_headings": [], "column_headings": [], "cells": [],
                   "cell_texts": []}),
            "matrix_methods": {method: _correlation_pairs_matrix(r.get("correlation_matrix") or [], method_key=method) for method in ("pearson", "spearman")},
            "applicable": r.get("applicable"),
            "reason": r.get("reason"),
            "heatmap_scale": {"domain": [-1, 1], "center": 0, "palette": "diverging", "null_policy": "distinct", "units": {"value": None, "reason": "dimensionless"}, "color_policy": "feature-correlation/1"},
        },
        _DIMENSIONLESS, dict(_FULL),
        selection_keys=("method", "selected_column"),
    ),
    "eda.validation_strategy.windows": _spec(
        "eda.validation_strategy.windows", "recharts_svg",
        "validation_strategy_windows",
        lambda r: _print_table(
            ["fold", "train", "train_size", "gap_size", "test", "test_size"],
            _folds_rows(r.get("folds") or []),
            target={
                "folds": r.get("folds") or [],
                "strategy": r.get("strategy"),
                "horizon": r.get("horizon"),
                "gap": r.get("gap"),
                "applicable": r.get("applicable"),
                "reason": r.get("reason"),
                # SVIS-07: знаменатели окна (источник/покрытие).
                "n_observations": r.get("n_observations"),
                "unused_observations": r.get("unused_observations"),
                "test_coverage": r.get("test_coverage"),
                "frequency": r.get("frequency"),
            },
        ),
        _DIMENSIONLESS, dict(_FULL),
        selection_keys=("strategy", "horizon", "gap"),
    ),
    "eda.model_matrix.applicability": _spec(
        "eda.model_matrix.applicability", "html_table", "model_matrix",
        lambda r: _print_table(
            ["model", "family", "compatibility", "platform_status",
             "min_observations"],
            [
                {
                    "model": item.get("model_name") or item.get("model_id"),
                    "family": item.get("family_name") or item.get("family_id"),
                    "compatibility": item.get("compatibility"),
                    "platform_status": item.get("platform_status"),
                    "min_observations": item.get("min_observations"),
                }
                for item in (r.get("models") or [])
                if isinstance(item, dict)
            ],
            target={
                "families": r.get("families") or [],
                "models": r.get("models") or [],
                "summary": r.get("summary") or {},
                "applicable": r.get("applicable"),
                "reason": r.get("reason"),
            },
        ),
        _DIMENSIONLESS, dict(_FULL),
        selection_keys=("family_filter",),
    ),
    # ── Modeling (2) ─────────────────────────────────────────────────
    "modeling.backtest.comparison": _spec(
        "modeling.backtest.comparison", "recharts_svg", "backtest_comparison",
        lambda r: _backtest_comparison_data(r.get("backtests") or (r.get("artifacts") or {}).get("backtests") or {}),
        _DIMENSIONLESS, dict(_FULL),
        selection_keys=("metric", "models", "folds"),
    ),
    "modeling.backtest.oof": _spec(
        "modeling.backtest.oof", "recharts_svg", "backtest_oof",
        lambda r: _backtest_oof_data(r.get("backtests") or (r.get("artifacts") or {}).get("backtests") or {}),
        _units_unknown, dict(_FULL),
        selection_keys=("fold", "window"),
    ),
    # ── Forecasting (3) ──────────────────────────────────────────────
    "forecasting.forecast.chart": _spec(
        "forecasting.forecast.chart", "recharts_svg", "forecast_chart",
        _forecast_chart, _units_unknown, lambda r, p: _full_sampling(
            r, zoom_cap_of=_forecast_points_count, params=p
        ),
        selection_keys=("origin", "horizon", "alpha", "intervals", "history_window"),
    ),
    "forecasting.forecast.panel_chart": _spec(
        "forecasting.forecast.panel_chart", "recharts_svg",
        "panel_forecast_chart", _panel_forecast_chart, _units_unknown,
        dict(_FULL),
        selection_keys=("entity", "origin", "horizon"),
    ),
    "forecasting.forecast.panel_table": _spec(
        "forecasting.forecast.panel_table", "html_table",
        "panel_forecast_table", _panel_forecast_table, _DIMENSIONLESS,
        dict(_FULL),
        selection_keys=("entity",),
    ),
    # ── PGV-12: Modeling (4 добора + 2 открытых скоупа) ──────────────
    "modeling.workflow.overview": _spec(
        "modeling.workflow.overview", "html_table", "modeling_workflow_state",
        _modeling_workflow_overview, _DIMENSIONLESS, dict(_FULL),
        selection_keys=("family_filter", "cohort"),
    ),
    "modeling.traceability.cards": _spec(
        "modeling.traceability.cards", "html_cards", "modeling_traceability",
        _modeling_traceability, _DIMENSIONLESS, dict(_FULL),
        selection_keys=("node_filter",),
    ),
    "modeling.panel.metrics": _spec(
        "modeling.panel.metrics", "html_table", "modeling_panel_metrics",
        _modeling_panel_metrics, _DIMENSIONLESS, dict(_FULL),
        selection_keys=("entity",),
    ),
    "modeling.diagnostics.residuals": _spec(
        "modeling.diagnostics.residuals", "html_table",
        "modeling_residual_diagnostics", _modeling_diagnostics,
        _DIMENSIONLESS, dict(_FULL),
        selection_keys=("model",),
    ),
    # ── PGV-12: Forecasting (4 добора) ───────────────────────────────
    "forecasting.forecast.comparison": _spec(
        "forecasting.forecast.comparison", "html_cards",
        "forecast_comparison_overlay", _forecast_comparison, _DIMENSIONLESS,
        dict(_FULL),
        selection_keys=("model_name", "horizon"),
    ),
    "forecasting.forecast.sensitivity": _spec(
        "forecasting.forecast.sensitivity", "html_cards",
        "forecast_sensitivity_fan", _forecast_sensitivity, _DIMENSIONLESS,
        dict(_FULL),
        selection_keys=("varied_axes", "param_space"),
    ),
    "forecasting.accuracy.metrics": _spec(
        "forecasting.accuracy.metrics", "html_cards",
        "forecast_accuracy_backtest", _forecast_accuracy, _DIMENSIONLESS,
        dict(_FULL),
        selection_keys=("metric_set",),
    ),
    "forecasting.monitoring.d12": _spec(
        "forecasting.monitoring.d12", "html_table",
        "forecast_monitoring_d12", _monitoring_d12, _DIMENSIONLESS,
        dict(_FULL),
        selection_keys=("comparison_id",),
    ),
    # ── Tasks (1) ────────────────────────────────────────────────────
    "tasks.causes.fold_importance": _spec(
        "tasks.causes.fold_importance", "recharts_svg", "xai_fold_importance",
        lambda r: {
            **_print_table(
                ["feature_name", "mean_share", "n_folds"],
                [
                    {
                        "feature_name": item.get("feature_name"),
                        "mean_share": item.get("mean_share"),
                        "n_folds": item.get("n_folds"),
                    }
                    for item in ((r.get("method") or {}).get("factors") or [])
                    if isinstance(item, dict)
                ],
                target={},
            ),
            # PGV-11: обязательный ref реестра PGV-00 -- из frozen card
            # (без фабрикации: нет card_id -- честный отказ refs).
            "modeling_artifact_ref": (
                ((r.get("card") or {}).get("card_id")) or None
            ),
            "method": r.get("method") or {},
            "card": r.get("card") or {},
        },
        _DIMENSIONLESS, dict(_FULL),
        selection_keys=("method",),
    ),
}


def wired_view_ids() -> tuple[str, ...]:
    """View с адаптерами этой поставки (48; во всех семи остановках)."""
    return tuple(sorted(ADAPTER_SPECS))


def adapter_specs() -> dict[str, VisualAdapterSpec]:
    """Словарь спецификаций (копия -- защита от мутаций извне)."""
    return dict(ADAPTER_SPECS)


def adapter_spec(view_id: str) -> VisualAdapterSpec:
    spec = ADAPTER_SPECS.get(view_id)
    if spec is None:
        # resolve даёт честную ошибку скоупа (unknown/demo/unwired)
        resolve_producer_view(view_id)
        raise UnknownVisualView(f"адаптер не зарегистрирован: {view_id!r}")
    return spec


# ── result_ref: детерминированный токен результата (§6) ──────────────


def visual_result_ref(
    params: Optional[Mapping[str, Any]],
    response: Mapping[str, Any],
    *, source_facts: Optional[Mapping[str, Any]] = None,
) -> str:
    """Legacy ref hashes (params,response) exactly as before. SVIS-11.1
    source_facts adds a versioned identity/column-description/context snapshot,
    never wall-clock. Same source facts/values/selection reuse a ref; metadata
    or calculation-context changes create another immutable result instead of
    aliasing old history.
    """
    from apps.api.artifact_store import canonical_json_bytes

    identity = {"params": dict(params or {}), "response": response}
    if source_facts is not None:
        identity['source_facts'] = dict(source_facts)
    body = canonical_json_bytes(identity)
    return "vr-" + hashlib.sha256(body).hexdigest()[:32]


# ── Кэш сохранённых ответов (субстрат lazy transfer, §6) ─────────────


@dataclass(frozen=True)
class SavedVisualResponse:
    """Фактический ответ научной остановки, сохранённый в момент выдачи
    (контекст момента: run/session/context/revision/computed_at),
    изолированный глубокой копией от источника (PGV-03-FIX, F-P3C3).
    computed_at -- время фиксации: от производителя; None -- честно «не
    сообщено», подстановка wall-clock запрещена (PGV-03-FIX, F-P3C2);
    для прямых вызовов кэша без времени -- момент сохранения.

    SVIS-11.1: source_facts captures identity + column declarations together;
    presentation_generated_at is the producer's first preparation of this ref,
    distinct from execution.computed_at and export/capture clocks.
    PGV context fix: svis.source/3 also hashes the captured calculation context
    so a refreshed response cannot alias an immutable result from an old one.

    SVIS-02: dataset_identity -- канонический снимок идентичности
    датасета (dataset_id/name/source_kind/fingerprint/revision/digest)
    в момент ответа (dataset_identity_block). DoD «совпадение dataset
    identity через source->freeze»: снимок сравнивается с состоянием
    сессии при freeze и переносится в refs durable-артефакта; legacy-
    записи кэша без поля -- честное None (refs не фабрикуются)."""

    run_id: str
    session_id: str
    result_ref: str
    response: dict[str, Any]
    params: dict[str, Any]
    context_id: Optional[str]
    data_revision: Optional[int]
    computed_at: Optional[str]
    view_ids: tuple[str, ...] = ()
    dataset_identity: Optional[dict[str, Any]] = None
    source_facts: Optional[dict[str, Any]] = None
    presentation_generated_at: Optional[str] = None


VISUAL_RESPONSE_CACHE_MAX_ENTRIES = 256
_VISUAL_RESPONSE_CACHE: "OrderedDict[str, SavedVisualResponse]" = OrderedDict()

# Сентинел дефолта computed_at: «время не передано -- кэш-запись хранит
# момент сохранения». ЯВНЫЙ None означает противоположное -- «производитель
# время НЕ сообщил» -- и хранится как None без подстановки wall-clock
# (PGV-03-FIX, F-P3C2: wiring-канал обязан передавать время как есть).
_SAVE_MOMENT: Any = object()


def reset_visual_response_cache_for_testing() -> None:
    _VISUAL_RESPONSE_CACHE.clear()


def save_visual_response(
    session: Any,
    *,
    response: Mapping[str, Any],
    params: Optional[Mapping[str, Any]] = None,
    view_ids: tuple[str, ...] = (),
    computed_at: Any = _SAVE_MOMENT,
    presentation_generated_at: Optional[str] = None,
) -> Optional[str]:
    """Сохранить фактический ответ (LRU, process-local) и вернуть его
    result_ref. Честные пропуски: нет датасета/run -- трассы ещё нет,
    документировать нечего (§6 lazy transfer требует run для freeze);
    неканоничное содержимое/неизолируемый снимок -- тоже честный пропуск.
    Не бросает на состоянии сессии -- return None.

    Время фиксации (PGV-03-FIX, F-P3C2): аргумент не передан (default
    _SAVE_MOMENT -- прямые вызовы кэша) -- запись хранит момент
    сохранения; computed_at=None -- производитель время НЕ сообщил --
    запись хранит None БЕЗ подстановки wall-clock (контракт
    build_visual_result_payload: None -> честная причина
    producer_not_reported, время вызова не подставляется); строка --
    время производителя. Wiring-канал notify_visual_result передаёт
    аргумент как есть -- кэш-запись и payload несут одно время."""
    run_id = str(getattr(session, "run_id", "") or "")
    if not run_id:
        return None
    if getattr(session, "dataset", None) is None:
        return None
    try:
        # F-P3C3 (PGV-03-FIX): глубокая копия снимка -- «фактический
        # ответ, сохранённый в момент выдачи» защищён от пост-мутаций
        # источника: вложенные структуры не разделяются с вызывателем.
        response_snapshot = copy.deepcopy(dict(response))
        params_snapshot = copy.deepcopy(dict(params or {}))
        dataset_identity = _captured_dataset_identity(session)
        context_id = _session_context_id(session)
        data_revision = _session_data_revision(session)
        # A real dataset identity enables v3. Legacy/test producers without
        # identity keep their exact previous result_ref convention.
        source_facts = None
        if dataset_identity and dataset_identity.get('dataset_id'):
            from apps.api.scientific_dataset_meta import column_meta_block
            # Target/date can change context without changing distribution
            # values or dataset metadata. A ref shared with the old context
            # would reuse its immutable artifact and make even a fresh export
            # fail CAS. Version new refs; never rewrite historical artifacts.
            source_facts = {
                'version': 'svis.source/3',
                'dataset': dataset_identity,
                'columns': column_meta_block(session),
                'context': {'context_id': context_id, 'data_revision': data_revision},
            }
        ref = visual_result_ref(params_snapshot, response_snapshot, source_facts=source_facts)
    except Exception:
        # Неканоничный ответ/неизолируемый снимок -- честный пропуск кэша
        # (freeze ответит отказом гейта; повторная попытка не нужна).
        return None
    if computed_at is _SAVE_MOMENT:
        # Прямой вызов кэша без времени: момент сохранения -- лучшее
        # известное время фиксации (докстринг SavedVisualResponse).
        entry_computed_at: Any = _now_iso()
    else:
        # None -- производитель время не сообщил (честно, без
        # подстановки); строка -- время производителя (as-is).
        entry_computed_at = computed_at
    previous = get_saved_visual_response(run_id, ref)
    entry = SavedVisualResponse(
        run_id=run_id,
        session_id=str(getattr(session, "session_id", "") or ""),
        result_ref=ref,
        response=response_snapshot,
        params=params_snapshot,
        context_id=context_id,
        data_revision=data_revision,
        computed_at=entry_computed_at,
        view_ids=tuple(view_ids),
        dataset_identity=dataset_identity,
        source_facts=copy.deepcopy(source_facts),
        # First preparation of this identical source, never export wall-clock.
        presentation_generated_at=(previous.presentation_generated_at if previous else presentation_generated_at),
    )
    _VISUAL_RESPONSE_CACHE.pop(ref, None)
    _VISUAL_RESPONSE_CACHE[ref] = entry
    while len(_VISUAL_RESPONSE_CACHE) > VISUAL_RESPONSE_CACHE_MAX_ENTRIES:
        _VISUAL_RESPONSE_CACHE.popitem(last=False)
    return ref


def get_saved_visual_response(
    run_id: str, result_ref: str
) -> Optional[SavedVisualResponse]:
    """Сохранённый ответ по ref (LRU-hit двигает запись в конец)."""
    entry = _VISUAL_RESPONSE_CACHE.get(result_ref)
    if entry is None or entry.run_id != run_id:
        return None
    _VISUAL_RESPONSE_CACHE.move_to_end(result_ref)
    return entry


def _session_context_id(session: Any) -> Optional[str]:
    try:
        return session.current_context_id()
    except Exception:  # pragma: no cover -- честная деградация
        return None


def _now_iso() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat()


def _session_data_revision(session: Any) -> Optional[int]:
    revision = getattr(session, "data_revision", None)
    if isinstance(revision, bool) or not isinstance(revision, int):
        return None
    return revision


def _captured_dataset_identity(session: Any) -> Optional[dict[str, Any]]:
    """SVIS-02: снимок идентичности датасета в момент ответа
    (best-effort: любой сбой слоя -- честное None, кэш не ломается;
    подстановка заглушек запрещена)."""
    try:
        from apps.api.scientific_dataset_meta import dataset_identity_block

        return dataset_identity_block(session)
    except Exception:  # pragma: no cover -- честная деградация
        return None


def _dataset_identity_refs(identity: Optional[dict[str, Any]]) -> dict[str, str]:
    """SVIS-02: refs-ключи durable-артефакта из снимка идентичности.
    Только известные значения: причина вместо fingerprint/kind -- ключ
    НЕ создаётся (никаких заглушек в durable-метаданных)."""
    if not isinstance(identity, dict):
        return {}
    refs: dict[str, str] = {}
    for key, target in [('name','dataset_name'),('dataset_id','dataset_id'),('demo_id','demo_id'),('demo_version','demo_version')]:
        if isinstance(identity.get(key), str) and identity[key]:
            refs[target] = identity[key]
    fingerprint = identity.get("dataset_fingerprint")
    if isinstance(fingerprint, dict) and isinstance(fingerprint.get("value"), str) and fingerprint.get("value"):
        refs["dataset_fingerprint"] = fingerprint["value"]
    kind = identity.get("source_kind")
    if isinstance(kind, dict) and isinstance(kind.get("value"), str) and kind.get("value"):
        refs["dataset_source_kind"] = kind["value"]
    return refs


def saved_visual_refs(saved: SavedVisualResponse) -> dict[str, Any]:
    refs: dict[str, Any] = _dataset_identity_refs(saved.dataset_identity)
    if saved.source_facts:
        refs['visual_source_version'] = saved.source_facts['version']
        refs['column_metadata'] = copy.deepcopy(saved.source_facts['columns'])
    if saved.presentation_generated_at:
        refs['presentation_generated_at'] = saved.presentation_generated_at
    return refs


# ── Сборка payload VisualResult/1 (зеркало правил PGV-01) ────────────

PRINT_RESULT_SCHEMA_VERSION_LOCAL = "pgv.visual_result/1"


def build_visual_result_payload(
    view_id: str,
    response: Mapping[str, Any],
    *,
    result_ref: str,
    computed_at: Optional[str],
    params: Optional[Mapping[str, Any]] = None,
    origin: str = TRUSTED_ORIGIN_FREEZE,
    warnings: Optional[list[Any]] = None,
) -> dict[str, Any]:
    """VisualResult/1 из фактического ответа (spec §6): нормализованный
    срез результата + digest + честные units/sampling + trusted
    parameters + execution (result_ref/computed_at). Никакой науки."""
    if origin not in (TRUSTED_ORIGIN_FREEZE, TRUSTED_ORIGIN_FIRST_EXPORT):
        raise VisualProducerError(
            f"origin {origin!r} не является trusted (PGV-01: "
            "producer_freeze/producer_first_export)"
        )
    site = resolve_producer_view(view_id)
    spec = adapter_spec(view_id)
    data = spec.extract(response)
    if (params or {}).get("preprocessing_source_version") == "pgv.preprocessing_source/1":
        from copy import deepcopy
        data["preprocessing_source"] = {
            "version": "pgv.preprocessing_source/1",
            "source_id": params["preprocessing_source_id"],
            "response": deepcopy(dict(response)), "params": deepcopy(dict(params)),
        }
        if params.get("date_column"):
            data["date_column"] = params["date_column"]
    if view_id.startswith("eda.") and (params or {}).get("eda_source_version") == "pgv.eda_source/1":
        from copy import deepcopy
        data['eda_source'] = {'version': 'pgv.eda_source/1', 'source_id': params['eda_source_id'],
                              'response': deepcopy(dict(response)), 'params': deepcopy(dict(params))}
        if params.get('eda_date_column'):
            data['date_column'] = params['eda_date_column']
    if view_id.startswith("modeling."):
        from apps.api.modeling_print import VERSION
        data['modeling_source'] = {'version': VERSION, 'response': copy.deepcopy(dict(response)), 'params': copy.deepcopy(dict(params or {}))}
    # Validation tables need the time reference even before Structure has
    # been confirmed. The producer captured it in params at calculation time;
    # eager and lazy transfers use the same params/ref, without session reads.
    if view_id.startswith("validation."):
        captured_date = (params or {}).get("date_column")
        if isinstance(captured_date, str) and captured_date.strip():
            data["date_column"] = captured_date
    from apps.api.artifact_store import (
        SerializationError,
        artifact_content_sha256,
        canonical_json_bytes,
    )

    try:
        digest = artifact_content_sha256(canonical_json_bytes(data))
    except SerializationError as exc:
        # Неканоничный срез (NaN/Infinity): честный отказ -- «gap, не
        # готовая картинка» (§8); время вызова не подставляется.
        raise VisualProducerError(
            f"Срез результата {view_id} неканоничен (честный отказ): {exc}"
        ) from exc
    trusted_params = {
        key: (params or {}).get(key)
        for key in spec.selection_keys
        if (params or {}).get(key) is not None
    }
    sampling = spec.sampling(response, params)
    return {
        "schema_version": PRINT_RESULT_SCHEMA_VERSION_LOCAL,
        "view_id": view_id,
        "payload": {
            "kind": spec.renderer_kind,
            "series_cap": sampling.get("point_cap"),
            "digest": digest,
            "digest_reason": None,
            "data": data,
        },
        "parameters": {
            "origin": origin,
            "method": spec.method,
            "parameters": trusted_params,
        },
        "units": spec.units(response),
        "sampling": sampling,
        "warnings": list(warnings or []),
        "execution": {
            "execution_ref": f"producer:{site.get('source_adapter', 'pgv-03')}",
            "result_ref": result_ref,
            "computed_at": computed_at,
            "computed_at_reason": (
                None if computed_at else "producer_not_reported"
            ),
        },
    }


# ── Freeze-оркестрация (поверх PGV-02 durable-слоя) ──────────────────


def freeze_visual_from_response(
    run_id: str,
    subject: Any,
    *,
    view_id: str,
    response: Mapping[str, Any],
    session_id: str = "",
    params: Optional[Mapping[str, Any]] = None,
    computed_at: Optional[str] = None,
    origin: str = TRUSTED_ORIGIN_FREEZE,
    expected_context_id: Optional[str] = None,
    expected_data_revision: Optional[int] = None,
    created_by: Optional[str] = None,
    warnings: Optional[list[Any]] = None,
    extra_refs: Optional[dict[str, Any]] = None,
    source_facts: Optional[Mapping[str, Any]] = None,
) -> Any:
    """Freeze VisualResult из фактического ответа (producer_freeze /
    producer_first_export): сборка payload -> freeze_visual_result
    (PGV-02) с CAS по явным expected_* (AC07: расхождение -> 409
    context_changed, ничего не регистрируется).

    source_facts -- SVIS-11.1: the same deep-copied versioned facts used for
    cache ref construction. Eager and lazy paths pass the identical snapshot;
    None retains the legacy ref. No current Session is read by this function.

    extra_refs -- SVIS-02: аддитивные refs-ключи durable-метаданных
    (dataset_fingerprint/dataset_source_kind из снимка идентичности
    момента ответа); payload VisualResult/1 не меняется (wire v1
    заморожен SVIS-01), идемпотентность producer_key сохраняется."""
    payload = build_visual_result_payload(
        view_id,
        response,
        result_ref=visual_result_ref(params, response, source_facts=source_facts),
        computed_at=computed_at,
        params=params,
        origin=origin,
        warnings=warnings,
    )
    from apps.api.visual_artifacts import freeze_visual_result

    return freeze_visual_result(
        run_id,
        subject,
        payload=payload,
        session_id=session_id,
        expected_context_id=expected_context_id,
        expected_data_revision=expected_data_revision,
        created_by=created_by,
        extra_refs=extra_refs,
    )


def freeze_saved_visual(
    run_id: str,
    subject: Any,
    *,
    view_id: str,
    result_ref: str,
    session_id: str = "",
    created_by: Optional[str] = None,
) -> Any:
    """Первый explicit export (producer_first_export; §6): freeze
    СОХРАНЁННОГО ответа по result_ref БЕЗ пересчёта науки (AC06 --
    renderer не вызывает GET для повторной науки). CAS ВСЕГДА сверяет
    контекст сохранённого ответа с текущим durable-состоянием запуска
    (AC07: смена данных между показом и export -> 409 context_changed;
    клиент выбирает обновление или уже сохранённую версию).

    PGV-03-FIX (F-P3C1) -- «ВСЕГДА» enforced: сверка возможна только
    при ПОЛНОМ снимке контекста момента ответа. Деградировавший снимок
    не даёт доказательства неизменности durable-состояния -- fail-closed,
    НЕ тихий пропуск сверки (класс F-P2C2, прецедент PGV-02-FIX):
    пустой снимок (context_id и data_revision неизвестны) -- честный
    VisualSourceUnavailable; частичный снимок -- PrintContextConflict
    (409 context_changed); НИЧЕГО не регистрируется."""
    # Сначала честный резолв вида (unknown/out-of-scope -- до кэша,
    # чтобы семантика ошибок не зависела от состояния кэша).
    resolve_producer_view(view_id)
    saved = get_saved_visual_response(run_id, result_ref)
    if saved is None:
        raise VisualSourceUnavailable(
            "Сохранённый ответ для result_ref недоступен (вытеснен из "
            "кэша либо ответ другого запуска) -- source_unavailable; "
            "повторный экспорт после обновления представления "
            "(пересчёт науки не выполняется)"
        )
    # CAS ВСЕГДА (PGV-03-FIX, F-P3C1): полный снимок -- сверку обоих
    # измерений выполняет PGV-02 (expected_* ниже); деградировавший --
    # fail-closed отказ: экспорт «мимо сверки» невозможен.
    if saved.context_id is None and saved.data_revision is None:
        raise VisualSourceUnavailable(
            "Сохранённый ответ не несёт контекста момента (context_id и "
            "data_revision неизвестны) -- безопасный экспорт невозможен, "
            "сверять нечем (source_unavailable); обновите представление "
            "(новый ответ -> новый полный снимок)"
        )
    if saved.context_id is None or saved.data_revision is None:
        from apps.api.visual_artifacts import PrintContextConflict

        raise PrintContextConflict(
            "freeze_saved_visual: снимок контекста сохранённого ответа "
            f"неполон (context_id={saved.context_id!r}, "
            f"data_revision={saved.data_revision!r}) -- сверка «CAS "
            "ВСЕГДА» невозможна честно -- 409 context_changed: обновите "
            "представление или выберите сохранённую версию"
        )
    return freeze_visual_from_response(
        run_id,
        subject,
        view_id=view_id,
        response=saved.response,
        session_id=session_id,
        params=saved.params,
        computed_at=saved.computed_at,
        origin=TRUSTED_ORIGIN_FIRST_EXPORT,
        # CAS: ожидание = контекст МОМЕНТА ОТВЕТА (то, что видел клиент)
        expected_context_id=saved.context_id,
        expected_data_revision=saved.data_revision,
        created_by=created_by,
        # SVIS-02 (DoD «совпадение dataset identity через source->freeze»):
        # идентичность момента ответа переносится в refs durable-
        # артефакта; legacy-записи кэша без снимка -- честное отсутствие
        # ключей (не фабрикация). Payload v1 не меняется.
        extra_refs=saved_visual_refs(saved),
        source_facts=saved.source_facts,
    )


def list_run_visual_results_count(run_id: str, view_id: str) -> int:
    """Число visual_result запуска по view (для счётчиков sweep; без
    SessionStore/Redis)."""
    try:
        from apps.api.visual_artifacts import list_visual_results

        return len(list_visual_results(run_id, view_id=view_id))
    except Exception:  # pragma: no cover -- счётчик не критичен
        return 0
