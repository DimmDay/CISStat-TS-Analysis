// Главная страница: подтверждённые механизмы защиты и лимит 140 символов.
// TLS: deployment/cisstat-stack/Caddyfile; server ACL: apps/api/identity.py;
// HttpOnly: authentication router + firstPartyProxy responseCookies.

import "@testing-library/jest-dom";
import { CAPABILITIES } from "../lib/capabilities";
import { render, screen } from "@testing-library/react";
import { HomeCapabilities } from "./HomeCapabilities";

const SECURITY_CARD = CAPABILITIES.find(
  (card) => card.title === "Безопасность данных"
);

describe("Главная: карточка «Безопасность данных»", () => {
  it("карточка существует в CAPABILITIES", () => {
    expect(SECURITY_CARD).toBeDefined();
  });

  it("описывает HTTPS, серверную проверку прав и ограничение HttpOnly", () => {
    expect(SECURITY_CARD!.description).toBe(
      "HTTPS шифрует обмен между браузером и сайтом.\nСервер проверяет права доступа к вашим данным.\nHttpOnly блокирует чтение cookie из JavaScript."
    );
  });

  it("содержит около 140 символов в описании, без заголовка", () => {
    const length = Array.from(SECURITY_CARD!.description).length;
    expect(length).toBeGreaterThanOrEqual(135);
    expect(length).toBeLessThanOrEqual(140);
  });

  it("показывает заголовок и три отдельные строки описания", () => {
    render(<HomeCapabilities />);
    const heading = screen.getByRole("heading", { level: 3, name: "Безопасность данных" });
    const description = heading.parentElement!.querySelector("p")!;
    expect(description.textContent).toBe(SECURITY_CARD!.description);
    expect(description.textContent!.split("\n")).toHaveLength(3);
    expect(description).toHaveClass("whitespace-pre-line");
  });

  it("устаревшее упоминание Redis удалено из ВСЕХ карточек секции", () => {
    for (const card of CAPABILITIES) {
      expect(card.description).not.toContain("Redis");
    }
  });

  it("остальное в карточке не тронуто: заголовок и иконка прежние", () => {
    expect(SECURITY_CARD!.title).toBe("Безопасность данных");
    expect(SECURITY_CARD!.icon).toBeDefined();
  });
});
