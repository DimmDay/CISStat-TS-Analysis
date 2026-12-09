// packages/ui/components/AdminHome.test.tsx
//
// ADMIN-BANNER-RESOURCES (10.12.2026): четвёртый тематический баннер
// лендинга /admin. Постановка тимлида: сетка 2x2 -- второй ряд, второе
// место; дизайн -- по шаблону страницы (те же token-классы, что у трёх
// существующих баннеров: тёмная тема обеспечивается .dark-ревизией
// токенов globals.css §6.1 и применяется одинаково к старым и новому
// баннеру); заголовок «Ресурсы в продакшн»; ссылка /admin/resources.
//
// Оракулы на СВОИХ данных: компонент рендерится без сети/сессии
// (навигация по разделам, AdminGate -- отдельный suite AdminGate.test.tsx).
//
// Размещение «второй ряд, второе место»: сетка md:grid-cols-2, поток
// элементов -- 4-й по порядку SECTIONS занимает ячейку (row 2, col 2).
// jsdom не выполняет CSS-layout, поэтому оракул -- класс сетки +
// порядок ссылок; рендер-приёмка на production-сборке в чате/журнале.

import "@testing-library/jest-dom";
import { render } from "@testing-library/react";
import { AdminHome } from "./AdminHome";

const EXPECTED_HREFS = [
  "/admin/demo-campaigns",
  "/admin/progress",
  "/admin/logs",
  "/admin/resources",
] as const;

function bannerLinks() {
  const links = Array.from(
    document.querySelectorAll<HTMLAnchorElement>("a[href^='/admin/']"),
  );
  return links.filter((a) => a.getAttribute("href") !== "/admin");
}

describe("AdminHome banners", () => {
  beforeEach(() => {
    render(<AdminHome />);
  });

  test("сетка баннеров -- md:grid-cols-2 (2x2 при четырёх элементах)", () => {
    const grid = document.querySelector("ul");
    expect(grid).not.toBeNull();
    expect(grid!.className).toContain("grid");
    expect(grid!.className).toContain("md:grid-cols-2");
  });

  test("четыре баннера в порядке сетки 2x2: ресурсы -- второй ряд, второе место", () => {
    const links = bannerLinks();
    expect(links).toHaveLength(4);
    expect(links.map((a) => a.getAttribute("href"))).toEqual(
      EXPECTED_HREFS,
    );
    // 4-й элемент потока при двух колонках = (row 2, col 2) -- последнее
    // место сетки; он же -- последний <li> списка.
    const grid = document.querySelector("ul")!;
    const items = Array.from(grid.querySelectorAll(":scope > li"));
    expect(items).toHaveLength(4);
    const lastItemLink = items[3].querySelector("a");
    expect(lastItemLink).not.toBeNull();
    expect(lastItemLink!.getAttribute("href")).toBe("/admin/resources");
  });

  test("первые три баннера без изменений (href и заголовки)", () => {
    const links = bannerLinks().slice(0, 3);
    expect(links.map((a) => a.textContent)).toEqual([
      expect.stringContaining("Демо-кампании"),
      expect.stringContaining("Прогресс запусков"),
      expect.stringContaining("Журналы и поддержка"),
    ]);
    expect(links[0].getAttribute("href")).toBe("/admin/demo-campaigns");
    expect(links[1].getAttribute("href")).toBe("/admin/progress");
    expect(links[2].getAttribute("href")).toBe("/admin/logs");
  });

  test("четвёртый баннер: заголовок «Ресурсы в продакшн», ссылка /admin/resources", () => {
    const [banner] = bannerLinks().filter(
      (a) => a.getAttribute("href") === "/admin/resources",
    );
    expect(banner).toBeDefined();
    // Заголовок -- первая строка баннера (span), не aria-label.
    const title = banner!.querySelector("span")!;
    expect(title.textContent).toBe("Ресурсы в продакшн");
    // Ссылка -- обычный <a> по шаблону страницы (не next/link),
    // переход на страницу панели ресурсов.
    expect(banner!.tagName).toBe("A");
    expect(banner!.getAttribute("href")).toBe("/admin/resources");
  });

  test("поясняющий текст баннера описывает функционал панели ресурсов", () => {
    const [banner] = bannerLinks().filter(
      (a) => a.getAttribute("href") === "/admin/resources",
    );
    const description = banner!.querySelector(
      "span.mt-1.block",
    )!.textContent as string;
    // Стабильные факты функционала /admin/resources (ADMIN-RESOURCES):
    // квоты аккаунтов, безлимитный INTERNAL, подтверждение receipt.
    expect(description).toContain("Квоты аккаунтов");
    expect(description).toContain("INTERNAL");
    expect(description).toContain("receipt");
    // Честная подача: применение ресурсов -- с основанием.
    expect(description).toContain("основанием");
  });

  test("дизайн баннера -- по шаблону: все четыре баннера в одном классе-шаблоне", () => {
    const links = bannerLinks();
    const classes = links.map((a) => a.className);
    expect(links).toHaveLength(4);
    // Единый шаблон карточки-баннера: обычный шаблон страницы, тёмная
    // тема -- через общие token-классы (bg-white/text-neutral-*/border).
    for (const cls of classes) {
      expect(cls).toBe(classes[0]);
      expect(cls).toContain("bg-white");
      expect(cls).toContain("border");
      expect(cls).toContain("hover:border-brand");
    }
  });
});
