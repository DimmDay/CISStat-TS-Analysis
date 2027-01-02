// apps/standalone/app/pricing/page.test.tsx
//
// Контракт страницы «Доступ и тарифы» /pricing (standalone).
// Task ACCESS-TARIFFS-PAGE: маршрут standalone рендерит общую
// композицию @cisstat/ui, по паттерну /education
// (apps/standalone/app/education/page.test.tsx).
//
// Постановка фон/футер — по паттерну главной страницы:
//   - обёртка relative isolate -mt-6 pt-6: компенсация padding-top
//     <main> (py-6 в layout.tsx) — фон доходит вплотную к ModuleNav,
//     содержимое не сдвигается ни на пиксель (один токен шкалы);
//   - PricingPageBackground — первый дочерний элемент обёртки:
//     aria-hidden коробка rounded-2xl на токене --wave-home-2
//     (светлый #EFF6FD; тёмная ревизия #17212C — DKT-CERT);
//   - HomeFooter — последний элемент потока контента, тематический
//     фон var(--c-footer-bg) (как на главной и /navigator), rounded-2xl.
//
// Метаданные: публичная маркетинговая поверхность (как /demo) —
// robots index:true, referrer no-referrer; v1 — без API, персонализации
// нет (постановка тимлида 02.01.2027).
// Страница standalone-only: embedded маршрут и хаб не использует.

import { render, screen } from "@testing-library/react";
import "@testing-library/jest-dom";
import { AppShellProvider } from "@cisstat/ui";
import Page, { metadata } from "./page";

function renderPage() {
  return render(
    <AppShellProvider>
      <Page />
    </AppShellProvider>,
  );
}

describe("Standalone /pricing page", () => {
  it("рендерит композицию «Доступ и тарифы» (@cisstat/ui PricingPage)", () => {
    renderPage();
    expect(
      screen.getByRole("heading", { level: 1, name: "Доступ и тарифы" }),
    ).toBeInTheDocument();
  });

  it("страница содержит сравнительную таблицу тарифов и финальные маршруты", () => {
    renderPage();
    expect(screen.getByRole("table")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 2, name: "Тарифы и возможности" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("list", { name: "Финальные маршруты" }),
    ).toBeInTheDocument();
  });

  it("обёртка компенсирует padding-top <main> (-mt-6 pt-6 на одной обёртке, один токен шкалы)", () => {
    const { container } = renderPage();
    const root = container.firstElementChild;
    const classes = root?.className ?? "";

    expect(classes).toContain("relative");
    expect(classes).toContain("isolate");
    const negMargin = classes.match(/-mt-(\d+)/)?.[1];
    const posPadding = classes.match(/(?<!-)pt-(\d+)/)?.[1];
    expect(negMargin).toBeDefined();
    expect(posPadding).toBeDefined();
    expect(negMargin).toBe(posPadding);
  });

  it("фон --wave-home-2 — первый дочерний элемент обёртки: декоративная коробка rounded-2xl", () => {
    const { container } = renderPage();
    const root = container.firstElementChild;
    const bg = root?.firstElementChild;

    expect(bg).toHaveAttribute("aria-hidden", "true");
    expect(bg?.className).toContain("absolute");
    expect(bg?.className).toContain("inset-0");
    expect(bg?.className).toContain("rounded-2xl");
    // jsdom не резолвит var() — контракт через атрибут style (как в
    // тесте футера navigator: var(--c-footer-bg)).
    expect((bg as HTMLElement)?.getAttribute("style") ?? "").toContain(
      "var(--wave-home-2)",
    );
  });

  it("футер — последний элемент потока контента (HomeFooter: тематический фон, rounded-2xl)", () => {
    const { container } = renderPage();
    const root = container.firstElementChild;
    const content = root?.children[1]; // relative space-y-12 обёртка контента
    const footer = content?.lastElementChild;

    expect(content?.className).toContain("space-y-12");
    expect(footer?.tagName).toBe("FOOTER");
    expect(footer?.className).toContain("rounded-2xl");
    expect((footer as HTMLElement)?.getAttribute("style") ?? "").toContain(
      "var(--c-footer-bg)",
    );
    expect(content?.querySelector(":scope > footer")).toBe(footer);
  });

  it("метаданные публичной поверхности: title, robots index:true, no-referrer (как /demo)", () => {
    expect(metadata.title).toBe("Доступ и тарифы — CISStat DataTime Lab");
    expect(metadata.robots).toEqual({ index: true, follow: true });
    expect(metadata.referrer).toBe("no-referrer");
  });
});
