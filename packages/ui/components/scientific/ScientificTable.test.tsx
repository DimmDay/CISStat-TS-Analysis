// packages/ui/components/scientific/ScientificTable.test.tsx
//
// SVIS-04 — общая экранная таблица поверх pgv.scientific_presentation/1.
//
// Требования плана (§6 SVIS-04): column-ID/order/headers/units/precision/NA;
// числовые значения сохраняются отдельно от formatted text (data-value);
// row identity; честные NA с причиной.

import { render, screen } from "@testing-library/react";
import { ScientificTable, type SpTableVM as TableVM } from "./ScientificTable";

const VM: TableVM = {
  caption: "Дескриптивные статистики",
  columns: [
    { id: "date", label: "Дата", unitsText: null, precision: null, naText: null, isRowIdentity: true, type: "date" },
    { id: "value", label: "Значение", unitsText: "млн руб.", precision: 1, naText: "не измерялось", isRowIdentity: false, type: "number" },
  ],
  rows: [
    [
      { raw: "2020-01-01", text: "2020-01-01", isNa: false },
      { raw: 12.34, text: "12,3", isNa: false },
    ],
    [
      { raw: "2020-01-02", text: "2020-01-02", isNa: false },
      { raw: null, text: "нет данных (не измерялось)", isNa: true },
    ],
  ],
  rowIdentityIndex: 0,
  denominatorNote: "Доля: value/value",
  ignoredCellCount: 0,
};

describe("ScientificTable: семантика и честные значения", () => {
  test("caption, порядок колонок, th scope=col с единицами", () => {
    render(<ScientificTable vm={VM} />);
    const table = screen.getByTestId("scientific-table");
    expect(table.tagName).toBe("TABLE");
    expect(screen.getByTestId("table-caption").textContent).toContain("Дескриптивные");
    const headers = screen.getAllByTestId("th-date");
    expect(headers.length).toBe(1);
    expect(headers[0].getAttribute("scope")).toBe("col");
    expect(headers[0].textContent).toContain("Дата");
    const valueHeader = screen.getAllByTestId("th-value")[0];
    expect(valueHeader.textContent).toContain("Значение");
    expect(valueHeader.textContent).toContain("млн руб.");
    // порядок колонок сохранён (column order из контракта)
    const headCells = Array.from(table.querySelectorAll("thead th"));
    expect(headCells.map((c) => c.textContent)).toEqual(["Дата", "Значение, млн руб."]);
  });

  test("row identity — th scope=row; число отдельно от текста (data-value)", () => {
    render(<ScientificTable vm={VM} />);
    const rowHeaders = screen.getAllByTestId("row-identity");
    expect(rowHeaders.length).toBe(2);
    expect(rowHeaders[0].getAttribute("scope")).toBe("row");
    const numeric = screen.getByTestId("cell-value-0");
    expect(numeric.getAttribute("data-value")).toBe("12.34");
    expect(numeric.textContent).toBe("12,3");
  });

  test("NA честен: текст с причиной, не пустая ячейка и не ноль", () => {
    render(<ScientificTable vm={VM} />);
    const na = screen.getByTestId("cell-value-1");
    expect(na.textContent).toContain("нет данных");
    expect(na.textContent).toContain("не измерялось");
    expect(na.getAttribute("data-value")).toBeNull();
    expect(na.className).toContain("svis-na");
  });

  test("заметка знаменателей выводится, когда задана; скрыта при отсутствии", () => {
    const { unmount } = render(<ScientificTable vm={VM} />);
    expect(screen.getByTestId("table-denominators").textContent).toContain("value/value");
    unmount();
    render(<ScientificTable vm={{ ...VM, denominatorNote: null }} />);
    expect(screen.queryByTestId("table-denominators")).toBeNull();
  });
});
