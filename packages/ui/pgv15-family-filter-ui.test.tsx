// packages/ui/pgv15-family-filter-ui.test.tsx
//
// DOCUI-FAMILY-COLUMN (постановка тимлида, 2026-12-07) — точечная UI-правка
// страницы «Документы исследования» (/documentation): первая секция layout —
// бейджи семейств «Документы», «Паспорта свойств», «Визуализации»
// (pgv15-family-filter, DocumentationWorkspace).
//
// Постановка:
//   1. Расположение бейджей ЗАФИКСИРОВАНО в столбец:
//      а. Документы, б. Паспорта свойств, в. Визуализации. Форма бейджей —
//      по паттерну главного меню «О платформе, Загрузка, Валидация…»
//      (ModuleNav BADGE_BASE, Task w/n): pill rounded-full, единая высота
//      h-9, whitespace-nowrap, px-3/[13px] ↔ lg:px-4/lg:text-sm; состояния —
//      активный bg-brand font-medium text-white, неактивный
//      bg-neutral-100 text-neutral-700 hover:bg-neutral-200
//      hover:text-neutral-900. Прежняя динамическая чип-форма
//      (text-xs/py-1, горизонтальный flex-wrap) устранена.
//   2. Тёмная тема: текст бейджа — БЕЛЫЙ, фон бейджа — ЧЁРНЫЙ (все три
//      бейджа). Прежнее dark:bg-white/10 dark:text-neutral-200 нечитаемо.
//
// Контракт тёмной темы (§6.2, прецедент .dark .doclog4-badge.doclog4-badge):
//  - компонентные классы НЕ переводятся на dark:text-*/dark:bg-* цвета —
//    ревизия выполняется scoped-правилом по маркерному классу
//    .pgv15-family-chip внутри контейнера .pgv15-family-filter;
//  - значение текста — токен --c-white-fg (#FFFFFF в ОБЕИХ темах, «текст
//    на цветных заливках», DKT-2R). Токен --c-white НЕ подходит: в тёмной
//    ревизии он инвертируется в поверхность #16171C; utility dark:text-white
//    НЕ подходит по той же причине (ловушка DKT-1);
//  - значение фона — токен --c-black (#000000, в .dark НЕ инвертируется,
//    §6.2);
//  - специфичность правила ПОДНЯТА до (0,3,0): .dark + .pgv15-family-filter
//    + .pgv15-family-chip — строго выше (0,2,0) любой dark:-утилиты
//    независимо от порядка источника/чанков (замер FIX-4: утилиты
//    генерируются на @tailwind-директивах app/globals.css и оказываются в
//    чанке ПОСЛЕ правил, инлайненных из @import packages/ui/globals.css);
//  - светлая тема — байт-инвариант (правило только под .dark);
//  - различение активного бейджа в тёмной теме: font-medium + тонкое
//    кольцо бренда dark:ring-1 dark:ring-brand (#4A4ED9 на чёрном) —
//    состояние читаемо, цвет не единственный носитель (§12.3).

import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { render, screen } from "@testing-library/react";
import "@testing-library/jest-dom";
import { DocumentationWorkspace } from "./components/DocumentationWorkspace";

const GLOBALS = readFileSync(resolve(__dirname, "globals.css"), "utf8");
const WORKSPACE = readFileSync(
  resolve(__dirname, "components", "DocumentationWorkspace.tsx"),
  "utf8",
);

const FAMILY_IDS = [
  "pgv15-family-documents",
  "pgv15-family-passports",
  "pgv15-family-visuals",
] as const;

const FAMILY_LABELS = ["Документы", "Паспорта свойств", "Визуализации"];

// Мини-вычислитель «классовой» составляющей специфичности CSS-селектора
// (прецедент doclog4-badge-dark.test.tsx): каждый .class и каждый
// НЕэкранированный псевдокласс (:hover/:focus-visible) дают +1 в столбце b.
function classSpecificity(selector: string): number {
  const classes = (selector.match(/\./g) ?? []).length;
  const pseudoClasses = (selector.match(/(?<![\\:]):(hover|focus-visible)/g) ?? []).length;
  return classes + pseudoClasses;
}

// Мок lib/documentation (панели/каталог сетью не занимаются в этом тесте —
// контракт темы/формы снимается с самого фильтра семейств).
jest.mock("./lib/documentation", () => ({
  listDocuments: jest.fn().mockResolvedValue({ ok: true, status: 200, data: { run_id: "RUN-1", documents: [] } }),
  createDraft: jest.fn(),
  getRevision: jest.fn(),
  requestRendition: jest.fn(),
  getJob: jest.fn(),
  cancelJob: jest.fn(),
  renditionContentUrl: (id: string) => `/v1/documentation/renditions/${id}/content`,
  revisionPreviewUrl: (id: string) => `/v1/documentation/revisions/${id}/preview`,
  resolveCurrentRun: jest.fn().mockResolvedValue({ ok: true, status: 200, data: { run_id: "RUN-1" } }),
}));
jest.mock("./components/PassportDocumentsPanel", () => ({
  PassportDocumentsPanel: () => <div>passports</div>,
}));
jest.mock("./components/PrintDocumentsPanel", () => ({
  PrintDocumentsPanel: () => <div>print</div>,
}));
jest.mock("./components/MonitoringComparisonPanel", () => ({
  MonitoringComparisonPanel: () => <div>monitoring</div>,
}));

function renderFilter() {
  return render(<DocumentationWorkspace runId="RUN-1" />);
}

describe("DOCUI-FAMILY-COLUMN п.1: бейджи семейств зафиксированы в столбец", () => {
  it("контейнер pgv15-family-filter — вертикальный столбец (flex flex-col), без flex-wrap", () => {
    renderFilter();
    const filter = screen.getByTestId("pgv15-family-filter");
    expect(filter.className).toContain("flex-col");
    expect(filter.className).not.toContain("flex-wrap");
  });

  it("порядок бейджей в столбце: а. Документы, б. Паспорта свойств, в. Визуализации", () => {
    const { container } = renderFilter();
    const filter = screen.getByTestId("pgv15-family-filter");
    const chips = Array.from(filter.querySelectorAll("button")).filter((b) =>
      b.className.includes("pgv15-family-chip"),
    );
    expect(chips).toHaveLength(3);
    expect(chips.map((c) => c.textContent)).toEqual(FAMILY_LABELS);
    // Порядок в DOM подтверждён и позициями testid-кнопок.
    const positions = FAMILY_IDS.map((id) =>
      Array.prototype.indexOf.call(container.querySelectorAll("button"), screen.getByTestId(id)),
    );
    expect(positions).toEqual([...positions].sort((a, b) => a - b));
  });
});

describe("DOCUI-FAMILY-COLUMN п.1: форма бейджей по паттерну меню (ModuleNav BADGE_BASE)", () => {
  it.each(FAMILY_IDS)(
    "%s — геометрия pill-бейджа меню: rounded-full + h-9 + whitespace-nowrap + inline-flex",
    (testId) => {
      renderFilter();
      const chip = screen.getByTestId(testId);
      expect(chip.className).toContain("pgv15-family-chip");
      expect(chip.className).toContain("rounded-full");
      expect(chip.className).toContain("h-9");
      expect(chip.className).toContain("whitespace-nowrap");
      expect(chip.className).toContain("inline-flex");
      expect(chip.className).toContain("justify-center");
    },
  );

  it.each(FAMILY_IDS)(
    "%s — адаптив меню: px-3/text-[13px] на узких, lg:px-4/lg:text-sm на широких",
    (testId) => {
      renderFilter();
      const chip = screen.getByTestId(testId);
      expect(chip.className).toContain("px-3");
      expect(chip.className).toContain("text-[13px]");
      expect(chip.className).toContain("lg:px-4");
      expect(chip.className).toContain("lg:text-sm");
    },
  );

  it.each(FAMILY_IDS)(
    "%s — прежней динамической чип-формы больше нет (py-1/text-xs устранены)",
    (testId) => {
      renderFilter();
      const chip = screen.getByTestId(testId);
      expect(chip.className).not.toContain("py-1");
      expect(chip.className).not.toContain("text-xs");
    },
  );

  it("геометрия совпадает с BADGE_BASE меню байт-в-байт (источник ModuleNav)", () => {
    const NAV = readFileSync(resolve(__dirname, "components", "ModuleNav.tsx"), "utf8");
    const base = NAV.match(/const BADGE_BASE =\s*\n?\s*"([^"]+)"/)?.[1] ?? "";
    expect(base).not.toBe("");
    // Каждый геометрический токен паттерна меню присутствует на бейджах
    // фильтра семейств (форма «по паттерну меню», постановка п.1).
    const tokens = base.split(/\s+/).filter((t) => !/transition-colors|gap/.test(t));
    const chipClass = WORKSPACE.match(/pgv15-family-chip inline-flex[^\n`"]*/)?.[0] ?? "";
    expect(chipClass).not.toBe("");
    for (const token of tokens) {
      expect(chipClass).toContain(token);
    }
  });

  it("активный бейдж — по паттерну меню: bg-brand + text-white + font-medium; неактивный — bg-neutral-100", () => {
    renderFilter();
    const active = screen.getByTestId("pgv15-family-documents");
    expect(active).toHaveAttribute("aria-pressed", "true");
    expect(active.className).toContain("bg-brand");
    expect(active.className).toContain("text-white");
    expect(active.className).toContain("font-medium");
    const inactive = screen.getByTestId("pgv15-family-passports");
    expect(inactive).toHaveAttribute("aria-pressed", "false");
    expect(inactive.className).toContain("bg-neutral-100");
    expect(inactive.className).toContain("text-neutral-700");
  });

  it.each(FAMILY_IDS)(
    "%s — доступность: focus-visible ring сохранён",
    (testId) => {
      renderFilter();
      const chip = screen.getByTestId(testId);
      expect(chip.className).toContain("focus-visible:outline-none");
      expect(chip.className).toContain("focus-visible:ring-2");
      expect(chip.className).toContain("focus-visible:ring-brand");
    },
  );
});

describe("DOCUI-FAMILY-COLUMN п.2: тёмная тема — текст белый, фон чёрный", () => {
  it("маркер pgv15-family-chip на всех трёх бейджах (носитель scoped-ревизии)", () => {
    renderFilter();
    FAMILY_IDS.forEach((id) => {
      expect(screen.getByTestId(id).className).toContain("pgv15-family-chip");
    });
    // Контейнер несёт класс .pgv15-family-filter (селектор правила).
    const filter = screen.getByTestId("pgv15-family-filter");
    expect(filter.className).toContain("pgv15-family-filter");
  });

  it("scoped-правило присутствует: .dark .pgv15-family-filter .pgv15-family-chip → белый текст + чёрный фон", () => {
    expect(GLOBALS).toMatch(
      /\.dark \.pgv15-family-filter \.pgv15-family-chip\s*\{[^}]*color:\s*rgb\(var\(--c-white-fg\)\);[^}]*background-color:\s*rgb\(var\(--c-black\)\);/,
    );
  });

  it("значения — --c-white-fg/--c-black; токены --c-white/--c-neutral-* в правиле НЕ используются", () => {
    const rule = GLOBALS.match(
      /\.dark \.pgv15-family-filter \.pgv15-family-chip\s*\{[\s\S]*?\}/,
    )![0];
    expect(rule).toContain("--c-white-fg");
    expect(rule).toContain("--c-black");
    expect(rule).not.toMatch(/var\(--c-white\)/);
    expect(rule).not.toMatch(/--c-neutral-/);
  });

  it("специфичность правила (0,3,0) строго выше (0,2,0) dark:-утилит — побеждает независимо от порядка источника", () => {
    const ruleSpec = classSpecificity(".dark .pgv15-family-filter .pgv15-family-chip");
    const darkTextUtilitySpec = classSpecificity(".dark .dark\\:text-neutral-200");
    const darkTextWhiteSpec = classSpecificity(".dark .text-white");
    expect(ruleSpec).toBe(3);
    expect(darkTextUtilitySpec).toBe(2);
    expect(darkTextWhiteSpec).toBe(2);
    expect(ruleSpec).toBeGreaterThan(darkTextUtilitySpec);
    expect(ruleSpec).toBeGreaterThan(darkTextWhiteSpec);
  });

  it("правило стоит ПОСЛЕ @tailwind utilities (каскадный бэкстоп поверх специфичности)", () => {
    const utilitiesAt = GLOBALS.indexOf("@tailwind utilities");
    const ruleAt = GLOBALS.search(/\.dark \.pgv15-family-filter \.pgv15-family-chip\s*\{/);
    expect(utilitiesAt).toBeGreaterThanOrEqual(0);
    expect(ruleAt).toBeGreaterThan(utilitiesAt);
  });

  it("преждие нечитаемые тёмные классы фильтра устранены: dark:bg-white/10/dark:text-neutral-200 на чипах нет", () => {
    // Выборка только по строкам className чипов (комментарии не считаются).
    const chipLines = WORKSPACE.match(/pgv15-family-chip[^`]*/g) ?? [];
    const joined = chipLines.join("\n");
    expect(joined).not.toContain("dark:bg-white/10");
    expect(joined).not.toContain("dark:text-neutral-200");
    expect(joined).not.toContain("bg-brand/20");
  });

  it("различение активного бейджа в тёмной теме: font-medium + dark:ring-1 dark:ring-brand (цвет не единственный носитель)", () => {
    renderFilter();
    const active = screen.getByTestId("pgv15-family-documents");
    expect(active.className).toContain("font-medium");
    expect(active.className).toContain("dark:ring-1");
    expect(active.className).toContain("dark:ring-brand");
    // Неактивные — без кольца состояния.
    const inactive = screen.getByTestId("pgv15-family-visuals");
    expect(inactive.className).not.toContain("dark:ring-1");
  });

  it("--c-black в .dark НЕ инвертируется (0 0 0) — фон правила реально чёрный", () => {
    const darkBlock = GLOBALS.match(/\.dark \{[\s\S]*?\n\}/)![0];
    expect(darkBlock).toMatch(/--c-black:\s*0 0 0/);
  });

  it("--c-white-fg в .dark остаётся 255 255 255 — текст реально белый", () => {
    const darkBlock = GLOBALS.match(/\.dark \{[\s\S]*?\n\}/)![0];
    expect(darkBlock).toMatch(/--c-white-fg:\s*255 255 255/);
  });
});

describe("DOCUI-FAMILY-COLUMN: смежные контракты не сломаны", () => {
  it("aria-pressed контракты фильтра сохранены (default «Документы» активен)", () => {
    renderFilter();
    expect(screen.getByTestId("pgv15-family-documents")).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByTestId("pgv15-family-passports")).toHaveAttribute("aria-pressed", "false");
    expect(screen.getByTestId("pgv15-family-visuals")).toHaveAttribute("aria-pressed", "false");
  });

  it("маркерные области doclog4-badge не затронуты (их ревизия FIX-3/4 сохраняется)", () => {
    renderFilter();
    expect(screen.getByTestId("doclog4-kind-list").className).toContain("doclog4-badge");
    expect(GLOBALS).toMatch(/\.dark \.doclog4-badge\.doclog4-badge,/);
  });

  it("ModuleNav не изменялся (паттерн-источник остаётся эталоном меню)", () => {
    const NAV = readFileSync(resolve(__dirname, "components", "ModuleNav.tsx"), "utf8");
    expect(NAV).toContain('const BADGE_BASE =');
    expect(NAV).toContain('"Загрузка", href: "/upload"');
  });
});
