// PA-08: common card design and preserved destinations in a desktop 2x3 grid.

import "@testing-library/jest-dom";
import { render } from "@testing-library/react";
import { AdminHome } from "./AdminHome";

const EXPECTED_HREFS = [
  "/admin/demo-campaigns",
  "/admin/progress",
  "/admin/logs",
  "/admin/resources",
  "/admin/research",
  "/account",
] as const;

function bannerLinks() {
  const links = Array.from(
    document.querySelectorAll<HTMLAnchorElement>("ul a[href]"),
  );
  return links.filter((a) => a.getAttribute("href") !== "/admin");
}

describe("AdminHome banners", () => {
  beforeEach(() => {
    render(<AdminHome />);
  });

  test("сетка баннеров -- md:grid-cols-3 (2x3 при шести элементах)", () => {
    const grid = document.querySelector("ul");
    expect(grid).not.toBeNull();
    expect(grid!.className).toContain("grid");
    expect(grid!.className).toContain("md:grid-cols-3");
  });

  test("шесть баннеров в порядке сетки 2x3: ресурсы -- второй ряд, первое место", () => {
    const links = bannerLinks();
    expect(links).toHaveLength(6);
    expect(links.map((a) => a.getAttribute("href"))).toEqual(
      EXPECTED_HREFS,
    );
    // Existing resources keep their fourth position; PA-08 appends two cards.
    const grid = document.querySelector("ul")!;
    const items = Array.from(grid.querySelectorAll(":scope > li"));
    expect(items).toHaveLength(6);
    const resourceItemLink = items[3].querySelector("a");
    expect(resourceItemLink).not.toBeNull();
    expect(resourceItemLink!.getAttribute("href")).toBe("/admin/resources");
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

  test("дизайн баннера -- по шаблону: все шесть баннеров в одном классе-шаблоне", () => {
    const links = bannerLinks();
    const classes = links.map((a) => a.className);
    expect(links).toHaveLength(6);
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
