"""SVIS-10: pure transfer of frozen source facts to a versioned print presenter.

No store/session/network/scientific imports. This is called only while creating
a NEW snapshot; historical snapshots are never upgraded at read/render time.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any
import json
import math

from apps.api.scientific_presentation import PLATFORM_NOTICE_TEXT, PLATFORM_NOTICE_VERSION

SHARED_PRINT_VERSION = "pgv.print_presenter/2"
SHARED_RENDER_PAYLOAD_VERSION = "pgv.render_payload/2"
SECTION_SPEC_KEYS = ("section_id", "renderer_kind", "title", "axes", "legend_ordering", "units", "table_headings", "heatmap_scale", "caption", "notes")
SHARED_CONTENT_KEYS = ("shared_chart", "shared_table", "shared_heatmap")


def _cell(value: Any) -> Any:
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("non-finite frozen table value")
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    # Keep structured cells complete and deterministic, never '[object Object]'.
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def _table(data: dict[str, Any]) -> dict[str, Any] | None:
    names, rows = data.get("columns"), data.get("rows")
    matrix = data.get("matrix")
    if rows is None and isinstance(names, list) and isinstance(matrix, list):
        if len(matrix) != len(names) or any(not isinstance(row, list) or len(row) != len(names) for row in matrix):
            raise ValueError("frozen square matrix/header dimensions differ")
        row_id = "__row_label"
        while row_id in names:
            row_id = "_" + row_id
        return _table({"columns": [row_id] + names,
                       "rows": [[name] + row for name, row in zip(names, matrix)]})
    if not isinstance(names, list) or not names or not isinstance(rows, list):
        return None
    if not all(isinstance(n, str) and n for n in names) or len(set(names)) != len(names):
        raise ValueError("frozen column IDs must be unique non-empty strings")
    normalized = []
    for row in rows:
        if isinstance(row, dict):
            if set(row) - set(names):
                raise ValueError("frozen row contains unknown column IDs")
            normalized.append({n: _cell(row.get(n)) for n in names})
        elif isinstance(row, (list, tuple)) and len(row) == len(names):
            normalized.append({n: _cell(v) for n, v in zip(names, row)})
        else:
            raise ValueError("frozen row/header width differs")
    supplied = data.get("column_specs")
    if supplied is not None:
        if not isinstance(supplied, list) or [c.get("id") for c in supplied if isinstance(c, dict)] != names:
            raise ValueError("frozen column descriptors differ from column IDs")
        columns = deepcopy(supplied)
    else:
        columns = []
        for name in names:
            present = [r[name] for r in normalized if r[name] is not None]
            numeric = bool(present) and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in present)
            columns.append({"id": name, "label": name, "type": "number" if numeric else "unknown",
                            "units": {"value": None, "reason": "unknown"}, "precision": None,
                            "na_reason": "значение отсутствует в сохранённом результате"})
    return {"columns": columns, "rows": normalized, "caption": None,
            "denominators": deepcopy(data.get("denominators") or [])}


def prepare_shared_snapshot(snapshot: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
    """Return a new envelope. No inference from current data or mutation of v1."""
    out = deepcopy(snapshot)
    out["print"]["presenter_version"] = SHARED_PRINT_VERSION
    out["platform_notice"] = {"version": PLATFORM_NOTICE_VERSION, "text": PLATFORM_NOTICE_TEXT}
    for section in out["display"]["sections"]:
        kind = section["renderer_kind"]
        if out.get("view_id") == "forecasting.forecast.sensitivity":
            # Newly frozen print form only; the scientific result and old
            # snapshots retain their original cards/data representation.
            out["display"]["presentation_version"] = "pgv.forecast_report/1"
            section["renderer_kind"] = kind = "html_table"
            section["notes"] = [
                f"Сохранённый расчёт усечён: показаны все {len(data.get('rows') or [])} сохранённых комбинаций. Это не полный перебор пространства параметров."
                if data.get("truncated") else f"Показаны все {len(data.get('rows') or [])} сохранённых комбинаций.",
                "Конечный прогноз — значение последнего сохранённого шага каждой комбинации.",
            ]
            if data.get("varied_axes"):
                section["notes"].append("Варьируемые параметры: " + ", ".join(map(str, data["varied_axes"])))
        if isinstance(data.get("caption"), str):
            section["caption"] = data["caption"]
        if isinstance(data.get("notes"), list):
            section["notes"] = deepcopy(data["notes"])
        if out.get("view_id") == "forecasting.forecast.panel_chart":
            selected = (out.get("selection") or {}).get("values", {}).get("entity")
            if isinstance(selected, str):
                section.setdefault("notes", []).append("Показанные сущности: " + (selected or "не выбраны") + ". Таблица экспорта содержит полный сохранённый панельный прогноз.")
        if out.get("view_id") == "forecasting.forecast.chart":
            section["shared_chart"] = {"kind": "forecast/1", "data": deepcopy(data)}
        if kind == "html_table":
            table = _table(data)
            if table is not None:
                if out.get("view_id") == "forecasting.forecast.sensitivity":
                    labels_by_id = {"combo": "Комбинация", "params": "Параметры", "terminal": "Конечный прогноз", "steps": "Шагов"}
                    for column in table["columns"]:
                        column["label"] = labels_by_id.get(column["id"], column["id"])
                        if column["id"] in ("combo", "steps"):
                            column["units"] = {"value": None, "reason": "dimensionless"}
                        elif column["id"] == "params":
                            column["units"] = {"value": None, "reason": "not_applicable"}
                section["shared_table"] = table
                labels = [str(c.get("label") or c["id"]) for c in table["columns"]]
                section["table_headings"] = {"row": labels[:1], "column": labels[1:]}
                section["presenter_version"] = SHARED_PRINT_VERSION
        if kind == "html_heatmap":
            scale = data.get("heatmap_scale")
            if isinstance(scale, dict):
                descriptor = deepcopy(scale)
                descriptor.setdefault("row_dimension", {"label": "Строка"})
                descriptor.setdefault("column_dimension", {"label": "Колонка"})
                section["heatmap_scale"] = deepcopy(scale)
                matrix_data = data
                if out.get("view_id") == "eda.feature_select.matrix":
                    method = (out.get("selection") or {}).get("values", {}).get("method") or "pearson"
                    methods = data.get("matrix_methods")
                    if isinstance(methods, dict):
                        if method not in ("pearson", "spearman") or not isinstance(methods.get(method), dict):
                            raise ValueError("selected matrix is not present in the frozen response")
                        matrix_data = methods[method]
                    elif method != "pearson":
                        raise ValueError("legacy frozen matrix has no selected Spearman values")
                    section["caption"] = "Матрица корреляций: " + ("Spearman" if method == "spearman" else "Pearson")
                section["shared_heatmap"] = {"descriptor": descriptor, "matrix": {
                    "row_ids": deepcopy(matrix_data.get("row_headings") or []),
                    "column_ids": deepcopy(matrix_data.get("column_headings") or []),
                    "values": deepcopy(matrix_data.get("cells") or []),
                }}
        if kind == "recharts_svg" and isinstance(data.get("shared_chart"), dict):
            section["shared_chart"] = deepcopy(data["shared_chart"])
            chart = section["shared_chart"]
            if chart.get("kind") == "distribution-triptych/1":
                source_unit = deepcopy(chart["data"]["units"])
                dimensionless = {"value": None, "reason": "dimensionless"}
                density_unit = {"value": "1/" + source_unit["value"], "reason": None} if source_unit.get("value") else deepcopy(source_unit)
                section["axes"] = [
                    {"name": name, "scale": "linear", "limits": None, "units": deepcopy(unit)}
                    for name, unit in [("Точечный: Позиция в очищенном ряде", dimensionless),
                        ("Точечный: Значение", source_unit), ("Гистограмма: Значение", source_unit),
                        ("Гистограмма: Число наблюдений", dimensionless), ("KDE: Значение", source_unit),
                        ("KDE: Плотность", density_unit)]
                ]
                section["legend_ordering"] = []
                section["units"] = [deepcopy(chart["data"]["units"])]
                section["title"] = None
            if chart.get("kind") == "timeseries":
                source = chart["data"]
                section["axes"] = [
                    {"name": "Год" if source.get("time_kind") == "year_only" else "Время (UTC)", "scale": "time", "limits": None, "units": {"value": None, "reason": "not_applicable"}},
                    {"name": source.get("display_name") or "Значение", "scale": "linear", "limits": None, "units": deepcopy(source["units"])},
                ]
                section["legend_ordering"] = [source.get("display_name") or source["column"]]
                section["units"] = [deepcopy(source["units"])]
            # Дефект печати декомпозиции (UI-приёмка 14.12.2026):
            # scientific-серии получают метаданные секции из presentation --
            # паритет ветки timeseries (форма wire -- {kind, presentation,
            # series_data} на верхнем уровне, читает rendererCore).
            if chart.get("kind") == "scientific":
                presentation = chart.get("presentation") or {}
                series = presentation.get("series") or []
                axes = presentation.get("axes") or []
                by_orientation = {}
                for axis in axes:
                    if isinstance(axis, dict) and axis.get("orientation") in ("x", "y"):
                        by_orientation[axis["orientation"]] = axis
                x_axis = by_orientation.get("x") or {}
                y_axis = by_orientation.get("y") or {}
                section["axes"] = [
                    {"name": x_axis.get("label") or "Время (UTC)", "scale": x_axis.get("scale") or "time",
                     "limits": None, "units": deepcopy(x_axis.get("units") or {"value": None, "reason": "not_applicable"})},
                    {"name": y_axis.get("label") or "Значение", "scale": y_axis.get("scale") or "linear",
                     "limits": None, "units": deepcopy(y_axis.get("units") or {"value": None, "reason": "unknown"})},
                ]
                section["legend_ordering"] = [
                    s.get("label") or s.get("id")
                    for s in series if isinstance(s, dict) and (s.get("label") or s.get("id"))
                ]
                units: list = []
                for s in series:
                    if isinstance(s, dict) and isinstance(s.get("units"), dict) and s["units"] not in units:
                        units.append(deepcopy(s["units"]))
                section["units"] = units
    return out
