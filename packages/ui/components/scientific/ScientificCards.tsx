// packages/ui/components/scientific/ScientificCards.tsx
//
// SVIS-04 — общие экранная карточка-примитив поверх pgv.scientific_presentation/1
// (план upgrade_science_visual.md §6 SVIS-04; kind="cards").
//
// Принципы: label/value/units из view-модели presenters; отсутствие
// значения и отсутствие единиц честны (причина вместо догадки).

import React from "react";
import type { SpCardVM } from "../../lib/scientificPresenters";

export type { SpCardVM } from "../../lib/scientificPresenters";

export interface ScientificCardsProps {
  vm: SpCardVM[];
  focusable?: boolean;
  testId?: string;
  className?: string;
}

/** Общие научные карточки (например, дескриптивные статистики). */
export function ScientificCards({
  vm,
  focusable = true,
  testId = "scientific-cards",
  className = "",
}: ScientificCardsProps) {
  if (vm.length === 0) return null;
  return (
    <dl
      data-testid={testId}
      data-svis="scientific-cards"
      tabIndex={focusable ? 0 : undefined}
      aria-label="Показатели представления"
      className={`svis-scientific-cards grid grid-cols-2 gap-2 ${className}`}
    >
      {vm.map((card) => (
        <div key={card.id} className="rounded-lg border border-neutral-200 bg-white px-2.5 py-2">
          <dt className="text-[11px] text-neutral-500">{card.label}</dt>
          <dd data-testid={`card-${card.id}`} className="text-sm text-neutral-800">
            {card.valueText}
            {card.unitsText ? <span className="ml-1 text-[11px] text-neutral-500">{card.unitsText}</span> : null}
          </dd>
        </div>
      ))}
    </dl>
  );
}
