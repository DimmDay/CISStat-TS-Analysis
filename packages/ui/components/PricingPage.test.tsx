// packages/ui/components/PricingPage.test.tsx
//
// Контракт композиции страницы «Доступ и тарифы» (/pricing,
// Task ACCESS-TARIFFS-PAGE). Дизайн-постановка
// docs/access_tariffs_page_design.md §3.2/§5: секции с H2 по канону
// PlatformIntroduction (черта border-t border-brand + центрирование),
// таблица тарифов из PLAN_DEFINITIONS с семантикой th scope,
// статические Q/A на dl без JS-аккордеонов, RouteCard для маршрутных
// сеток, CapabilityCard-паттерн для статичных карточек. Компонент
// полностью статичен (v1 без API), без "use client".

import { render, screen, within } from "@testing-library/react";
import "@testing-library/jest-dom";
import { PricingPage } from "./PricingPage";
import { PLAN_COLUMNS, planFactsRows, RULES_FAQ } from "../lib/pricing";

describe("PricingPage — композиция «Доступ и тарифы»", () => {
  it("единственная H1 «Доступ и тарифы» + hero-подзаголовок и supporting line", () => {
    render(<PricingPage />);
    const h1 = screen.getByRole("heading", { level: 1, name: "Доступ и тарифы" });
    expect(h1).toBeInTheDocument();
    expect(
      screen.getByText(/Один аккаунт — один тариф/),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/независимые оси доступа/),
    ).toBeInTheDocument();
  });

  it("hero CTA: «Попробовать бесплатно» → /demo, «Войти» → /dashboard (пивот кабинета)", () => {
    render(<PricingPage />);
    expect(screen.getByRole("link", { name: "Попробовать бесплатно" })).toHaveAttribute(
      "href",
      "/demo",
    );
    expect(screen.getByRole("link", { name: "Войти" })).toHaveAttribute(
      "href",
      "/dashboard",
    );
  });

  it("шесть секций с H2 по канону (черта сверху + центрирование)", () => {
    render(<PricingPage />);
    const titles = [
      "Как получить доступ",
      "Тарифы и возможности",
      "Вычислительные единицы (CU)",
      "Пополнение CU",
      "Правила и границы",
      "Готовы начать?",
    ];
    for (const title of titles) {
      expect(
        screen.getByRole("heading", { level: 2, name: title }),
      ).toBeInTheDocument();
    }
    expect(screen.getAllByRole("heading", { level: 2 })).toHaveLength(6);
  });

  it("S1: четыре карточки-маршрута получения доступа (RouteCard)", () => {
    render(<PricingPage />);
    const grid = screen.getByRole("list", { name: "Маршруты получения доступа" });
    const cards = within(grid).getAllByRole("listitem");
    expect(cards).toHaveLength(4);
    // Точный конверт пробного доступа (постановка тимлида 02.01.2027:
    // числа задаются явно, без «порядка»/«до»).
    expect(
      within(cards[0]).getByText(/Конверт пробного доступа: срок 14 дней, баланс 100 CU, 10 исследований/),
    ).toBeInTheDocument();
    expect(within(cards[1]).getByText(/общий бюджет кампании/)).toBeInTheDocument();
    expect(within(cards[2]).getByText(/тарифом Starter/)).toBeInTheDocument();
    // Коммерческий контакт — admin@datasetup.ru (решение тимлида).
    expect(within(cards[3]).getByText(/admin@datasetup\.ru/)).toBeInTheDocument();
    expect(within(cards[3]).getByRole("link")).toHaveAttribute(
      "href",
      "mailto:admin@datasetup.ru",
    );
  });

  it("S2: таблица тарифов — 4 столбца планов, 12 строк, значения из PLAN_DEFINITIONS", () => {
    render(<PricingPage />);
    for (const column of PLAN_COLUMNS) {
      expect(
        screen.getByRole("columnheader", { name: column.label }),
      ).toBeInTheDocument();
    }
    const rows = planFactsRows();
    for (const row of rows) {
      expect(
        screen.getByRole("rowheader", { name: row.label }),
      ).toBeInTheDocument();
    }
    // Ключевые пины видны в DOM (полный литеральный пин — drift-тест
    // pricing.plan-facts.test.ts).
    expect(screen.getAllByRole("cell", { name: "5 000" })).toHaveLength(1); // dataset-rows demo
    expect(screen.getAllByRole("cell", { name: "50 000" })).toHaveLength(2); // dataset-rows starter + api-calls professional
    expect(screen.getAllByRole("cell", { name: "Ограничены" })).toHaveLength(1);
    const unlimited = screen.getAllByRole("cell", {
      name: "Без тарифного ограничения",
    });
    expect(unlimited).toHaveLength(6); // dataset-rows ×2 + api-calls ×1 + analyses-total ×3 (см. пин)
  });

  it("S2: семантика таблицы — th scope=\"col\" и th scope=\"row\"", () => {
    const { container } = render(<PricingPage />);
    const table = container.querySelector("table");
    expect(table).not.toBeNull();
    expect(table?.querySelectorAll("thead th[scope='col']")).toHaveLength(5);
    expect(table?.querySelectorAll("tbody th[scope='row']")).toHaveLength(12);
    // Коробка с мобильной прокруткой и минимальной шириной таблицы.
    const wrapper = table?.parentElement;
    expect(wrapper?.className).toContain("overflow-x-auto");
    expect(table?.className).toContain("min-w-[720px]");
  });

  it("S2: два примечания — технические потолки и различие конверт/план", () => {
    render(<PricingPage />);
    expect(
      screen.getByText(/означает отсутствие ограничения тарифа, но не отсутствие/),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/числа конверта и числа плана намеренно не смешиваются/),
    ).toBeInTheDocument();
    // На странице нет денежного прайс-листа тарифов (честная граница 1):
    // таблица планов не содержит денежных сумм. Формулировка формата
    // пакетов пополнения «N CU за X ₽» в S4 — не цена, а указание, где
    // показываются актуальные цены (граница 2); поэтому проверка — по
    // таблице, а не по всей странице.
    const { container } = render(<PricingPage />);
    const tableText = container.querySelector("table")?.textContent ?? "";
    expect(tableText).not.toContain("₽");
    expect(tableText).not.toContain("руб");
  });

  it("S2: блок «Командная работа (MULTI)» по факту AUTH-17/18", () => {
    render(<PricingPage />);
    expect(
      screen.getByRole("heading", { level: 3, name: "Командная работа (MULTI)" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Один аккаунт — один кошелёк CU/),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/снижение числа мест выполняется без возврата средств/),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Кошелёк сохраняется при переходе MONO → MULTI/),
    ).toBeInTheDocument();
  });

  it("S3: четыре карточки CU с расшифровкой микро-CU при первом употреблении", () => {
    render(<PricingPage />);
    expect(
      screen.getByText(/1 CU = 1 000 000 микро-CU/),
    ).toBeInTheDocument();
    for (const title of [
      "Как CU тратятся",
      "Откуда CU берутся",
      "Чего CU не делают",
      "Если CU не хватает",
    ]) {
      expect(screen.getByRole("heading", { level: 3, name: title })).toBeInTheDocument();
    }
    // Лоты включённых/купленных/подарочных CU и FEFO — по spec_billing §13.
    expect(screen.getByText(/included — в составе периода или подписки/)).toBeInTheDocument();
    expect(screen.getByText(/purchased — купленные, бессрочные/)).toBeInTheDocument();
    expect(screen.getByText(/Расход идёт из лота с ближайшим сроком/)).toBeInTheDocument();
    // Тарифный барьер 402 — код причины из спецификации.
    expect(screen.getByText(/ошибкой тарифного барьера \(402\)/)).toBeInTheDocument();
  });

  it("S4: пополнение CU — тестовый контур оплаты, CTA кабинета, без цен пакетов", () => {
    render(<PricingPage />);
    // Формулировка синхронизирована с BillingPanel («Тестовый контур…
    // Реальная оплата пока недоступна»).
    expect(screen.getByText(/работает в тестовом контуре/)).toBeInTheDocument();
    expect(screen.getByText(/реальный приём платежей пока не включён/)).toBeInTheDocument();
    expect(screen.getByText(/Для демо-доступа и служебных внутренних аккаунтов пополнение не предусмотрено/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Открыть кабинет" })).toHaveAttribute(
      "href",
      "/dashboard",
    );
    expect(screen.getByText("Кабинет → Баланс CU → пакеты пополнения")).toBeInTheDocument();
  });

  it("S5: шесть статических Q/A на семантическом dl (без JS-аккордеонов)", () => {
    render(<PricingPage />);
    const dl = document.querySelector("dl");
    expect(dl).not.toBeNull();
    const questions = dl?.querySelectorAll("dt") ?? [];
    expect(questions).toHaveLength(RULES_FAQ.length);
    for (const item of RULES_FAQ) {
      expect(screen.getByText(item.question)).toBeInTheDocument();
      expect(screen.getByText(item.answer)).toBeInTheDocument();
    }
    // Внутренний пользователь — короткий пункт; административные роли
    // и поверхности не упоминаются (постановка тимлида).
    expect(screen.getByText(/Служебный внутренний доступ выдаётся платформой автоматически/)).toBeInTheDocument();
    const text = document.body.textContent ?? "";
    expect(text).not.toContain("админ");
    expect(text).not.toContain("Админ");
    expect(text).not.toContain("MFA");
  });

  it("S6: три финальных маршрута, mailto — коммерческий контакт", () => {
    render(<PricingPage />);
    const grid = screen.getByRole("list", { name: "Финальные маршруты" });
    expect(within(grid).getAllByRole("listitem")).toHaveLength(3);
    const request = within(grid).getByRole("link", { name: /Запросить доступ/ });
    expect(request).toHaveAttribute("href", "mailto:admin@datasetup.ru");
  });

  it("декоративные иконки aria-hidden, маршрутные сетки role=\"list\"", () => {
    const { container } = render(<PricingPage />);
    // Иконки в брендовых кружках — decorative.
    const iconSpans = container.querySelectorAll("span[aria-hidden='true']");
    expect(iconSpans.length).toBeGreaterThanOrEqual(8); // 4 RouteCard S1 + 4 IconCard S3
    // Три именованные маршрутные сетки: S1, S3, S6 (Q/A S5 — dl, не list).
    expect(
      screen.getByRole("list", { name: "Маршруты получения доступа" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("list", {
        name: "Правила расходования вычислительных единиц",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("list", { name: "Финальные маршруты" }),
    ).toBeInTheDocument();
  });
});
