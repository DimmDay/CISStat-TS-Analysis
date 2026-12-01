// packages/ui/components/scientific/ScientificTable.tsx
//
// SVIS-04 — общая экранная таблица поверх pgv.scientific_presentation/1
// (план upgrade_science_visual.md §6 SVIS-04).
//
// Принципы:
//  - column-ID/порядок/заголовки/units/precision/NA из view-модели
//    scientificPresenters; порядок колонок = порядок контракта;
//  - числовые значения сохраняются отдельно от formatted text
//    (data-value = сырое значение, text = ru-формат);
//  - row identity — <th scope="row">; NA — честный текст с причиной,
//    не пустая ячейка и не ноль;
//  - доступность: caption, scope у заголовков, фокус.
//
// Модуль не экспортируется barrel'ом; подключение сцен — SVIS-05+.

import React from "react";
import type { SpTableVM } from "../../lib/scientificPresenters";

export type { SpTableVM } from "../../lib/scientificPresenters";

export interface ScientificTableProps {
  vm: SpTableVM;
  focusable?: boolean;
  testId?: string;
  className?: string;
}

/** Общая научная таблица: семантика, units/precision/NA, число отдельно от текста. */
export function ScientificTable({
  vm,
  focusable = true,
  testId = "scientific-table",
  className = "",
}: ScientificTableProps) {
  return (
    <div
      data-svis="scientific-table"
      tabIndex={focusable ? 0 : undefined}
      aria-label={vm.caption ?? "Научная таблица"}
      className={`svis-scientific-table overflow-x-auto ${className}`}
    >
      <table data-testid={testId} className="w-full border-collapse text-xs">
        {vm.caption ? (
          <caption data-testid="table-caption" className="text-left text-xs text-neutral-500 pb-1">
            {vm.caption}
          </caption>
        ) : null}
        <thead>
          <tr>
            {vm.columns.map((col) => (
              <th
                key={col.id}
                data-testid={`th-${col.id}`}
                scope="col"
                className="border-b border-neutral-200 bg-neutral-50 px-2 py-1 text-left font-semibold text-neutral-700"
              >
                <span>{col.label}</span>
                {col.unitsText ? <span className="text-neutral-500">{`, ${col.unitsText}`}</span> : null}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {vm.rows.map((row, r) => (
            <tr key={r} className="border-b border-neutral-100">
              {row.map((cell, c) => {
                const col = vm.columns[c];
                if (c === vm.rowIdentityIndex) {
                  return (
                    <th
                      key={c}
                      data-testid="row-identity"
                      scope="row"
                      className="px-2 py-1 text-left font-medium text-neutral-700"
                    >
                      {cell.text}
                    </th>
                  );
                }
                if (cell.isNa) {
                  return (
                    <td
                      key={c}
                      data-testid={`cell-${col.id}-${r}`}
                      className={`svis-na px-2 py-1 text-neutral-400 italic`}
                      title={col.naText ?? undefined}
                    >
                      {cell.text}
                    </td>
                  );
                }
                return (
                  <td
                    key={c}
                    data-testid={`cell-${col.id}-${r}`}
                    data-value={cell.raw === null ? undefined : String(cell.raw)}
                    className="px-2 py-1 text-neutral-800"
                  >
                    {cell.text}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      {vm.denominatorNote ? (
        <p data-testid="table-denominators" className="mt-1 text-[11px] text-neutral-500">
          Знаменатели: {vm.denominatorNote}
        </p>
      ) : null}
    </div>
  );
}
