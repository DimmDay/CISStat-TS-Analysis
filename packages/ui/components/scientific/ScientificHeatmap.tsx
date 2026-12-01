// packages/ui/components/scientific/ScientificHeatmap.tsx
//
// SVIS-04 — общая экранная теплокарта поверх pgv.scientific_presentation/1
// (план upgrade_science_visual.md §6 SVIS-04).
//
// Принципы:
//  - signed/unsigned domain и center решаются в view-модели
//    scientificPresenters (фиксированный meaningful range, честный зажим);
//  - continuous/discrete legend; отдельный цвет NA — отсутствие ≠ ноль;
//  - null_policy=absent: ячейка без заливки не рисуется вовсе;
//  - цвет не единственный носитель смысла: значения и NA-подпись видны
//    текстом (aria-label ячейки), зажим сообщается честно.
//
// Модуль не экспортируется barrel'ом; подключение сцен — SVIS-05+.

import React from "react";
import type { SpHeatmapVM } from "../../lib/scientificPresenters";

export type { SpHeatmapVM } from "../../lib/scientificPresenters";

export interface ScientificHeatmapProps {
  vm: SpHeatmapVM;
  cellSize?: number;
  showLegend?: boolean;
  focusable?: boolean;
  testId?: string;
  className?: string;
}

/** Общая научная теплокарта: SVG-сетка + честная легенда + отдельный NA. */
export function ScientificHeatmap({
  vm,
  cellSize = 28,
  showLegend = true,
  focusable = true,
  testId = "scientific-heatmap",
  className = "",
}: ScientificHeatmapProps) {
  const width = vm.columns.length * cellSize + 4;
  const height = vm.rows.length * cellSize + 4;
  const naId = "svis-hm-na-pattern";

  return (
    <figure
      data-testid={testId}
      data-svis="scientific-heatmap"
      tabIndex={focusable ? 0 : undefined}
      aria-label={`Теплокарта: ${vm.rowDimension} × ${vm.columnDimension}`}
      className={`svis-scientific-heatmap ${className}`}
    >
      <div className="flex items-baseline gap-2 text-[11px] text-neutral-500">
        <span data-testid="hm-row-dim">{vm.rowDimension}</span>
        <span aria-hidden="true">×</span>
        <span data-testid="hm-col-dim">{vm.columnDimension}</span>
        {vm.unitsText ? (
          <span data-testid="hm-units">, {vm.unitsText}</span>
        ) : null}
      </div>
      <svg width={width} height={height} role="img" aria-label={vm.unitsText ?? "теплокарта"}>
        <defs>
          <pattern id={naId} width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width="6" height="6" fill={vm.naColor} />
            <line x1="0" y1="0" x2="0" y2="6" stroke="var(--chart-surface)" strokeWidth="1.5" />
          </pattern>
        </defs>
        {vm.cells.map((cell) => {
          const r = vm.rows.indexOf(cell.rowId);
          const c = vm.columns.indexOf(cell.colId);
          if (r < 0 || c < 0) return null;
          if (cell.color === null) return null; // null_policy=absent — ячейки нет
          return (
            <rect
              key={`${cell.rowId}:${cell.colId}`}
              data-testid="hm-cell"
              data-row={cell.rowId}
              data-col={cell.colId}
              data-na={cell.isNa ? "true" : undefined}
              x={c * cellSize + 2}
              y={r * cellSize + 2}
              width={cellSize - 4}
              height={cellSize - 4}
              fill={cell.isNa ? `url(#${naId})` : cell.color}
              stroke="var(--chart-border)"
              strokeWidth={1}
              aria-label={`${cell.rowId} × ${cell.colId}: ${cell.isNa ? vm.naLabel : cell.text}`}
            >
              <title>{cell.isNa ? vm.naLabel : cell.text}</title>
            </rect>
          );
        })}
      </svg>
      {showLegend ? (
        <div data-testid="hm-legend" className="svis-hm-legend mt-1.5 text-[11px] text-neutral-500">
          {vm.legend.kind === "continuous" ? (
            <span className="inline-flex items-center gap-1.5">
              <svg width={72} height={10} aria-hidden="true">
                <defs>
                  <linearGradient id="svis-hm-legend-gradient" x1="0" x2="1" y1="0" y2="0">
                    {vm.cells
                      .filter((cell) => !cell.isNa && cell.intensity !== null && cell.color !== null)
                      .sort((a, b) => (a.intensity ?? 0) - (b.intensity ?? 0))
                      .map((cell, i, arr) => (
                        <stop key={i} offset={arr.length > 1 ? i / (arr.length - 1) : 0} stopColor={cell.color ?? undefined} />
                      ))}
                  </linearGradient>
                </defs>
                <rect x={0} y={0} width={72} height={10} fill="url(#svis-hm-legend-gradient)" />
              </svg>
              <span data-testid="hm-legend-min">{vm.legend.min}</span>
              {vm.legend.mid !== null ? <span data-testid="hm-legend-mid">{vm.legend.mid}</span> : null}
              <span data-testid="hm-legend-max">{vm.legend.max}</span>
            </span>
          ) : (
            <ul className="list-none">
              {vm.legend.entries.map((entry) => (
                <li key={entry.label} className="inline-flex items-center gap-1.5 mr-3">
                  <span
                    data-testid="hm-legend-swatch"
                    className="inline-block h-2.5 w-2.5"
                    style={{ background: entry.color }}
                    aria-hidden="true"
                  />
                  <span>{entry.label}</span>
                </li>
              ))}
            </ul>
          )}
          {vm.clampedCount > 0 ? (
            <span data-testid="hm-clamped"> · вне domain: {vm.clampedCount} (зажим)</span>
          ) : null}
        </div>
      ) : null}
    </figure>
  );
}
