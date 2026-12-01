// packages/ui/components/scientific/ScientificCards.test.tsx
//
// SVIS-04 — общие экранная карточка-примитив поверх pgv.scientific_presentation/1.
//
// Требования плана (§6 SVIS-04): карточки как четвёртый kind научного
// представления; единицы/отсутствие значения — честно, без фабрикации.

import { render, screen } from "@testing-library/react";
import { ScientificCards, type SpCardVM as CardsVM } from "./ScientificCards";

const VM: CardsVM[] = [
  { id: "mean", label: "Среднее", valueText: "3,14", unitsText: "млн руб." },
  { id: "count", label: "Наблюдений", valueText: "42", unitsText: "безразмерная величина" },
  { id: "missing", label: "Медиана", valueText: "значение неизвестно", unitsText: null },
];

describe("ScientificCards: честные карточки", () => {
  test("label/value/units отображаются; отсутствие значения не фабрикуется", () => {
    render(<ScientificCards vm={VM} />);
    expect(screen.getByTestId("card-mean").textContent).toContain("3,14");
    expect(screen.getByTestId("card-mean").textContent).toContain("млн руб.");
    expect(screen.getByTestId("card-count").textContent).toContain("42");
    // причина вместо единицы — видима честно
    expect(screen.getByTestId("card-count").textContent).toContain("безразмерная величина");
    const missing = screen.getByTestId("card-missing");
    expect(missing.textContent).toContain("значение неизвестно");
    expect(missing.textContent).not.toContain("млн");
  });

  test("пустой список — честное отсутствие карточек", () => {
    render(<ScientificCards vm={[]} />);
    expect(screen.queryAllByTestId(/^card-/).length).toBe(0);
  });
});
