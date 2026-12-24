import { render, screen, fireEvent } from "@testing-library/react";
import { WalletPanel } from "./WalletPanel";
import { TopupPanel } from "./TopupPanel";
import { billingRequest } from "../lib/billing";
import type { TeamAccount } from "../lib/team";
jest.mock("../lib/billing", () => ({
  billingRequest: jest.fn(),
  safeCheckout: () => null,
}));
const request = billingRequest as jest.Mock;
const account = {
  account_id: "a",
  tenant_id: "t",
  account_type: "multi",
  plan: "starter",
  seats: 2,
  occupied: 1,
  free_seats: 1,
  entitlement_version: 3,
  can_manage: true,
  members: [],
  invitations: [],
  seat_requests: [],
} as TeamAccount;
beforeEach(() => request.mockReset());
test("cabinet OWNER wallet details keep exact micro-CU without a second aggregate balance", async () => {
  request.mockResolvedValue({
    wallet_id: "w",
    status: "active",
    available: 1,
    reserved: 0,
    next_expiry: null,
    can_purchase_cu: true,
    can_spend_cu: true,
    account_active: true,
    spending_blocked_reason: null,
    sources: {
      promotional: {
        available: 1,
        reserved: 0,
        spent: 0,
        expired: 0,
        refund_pending: 0,
      },
    },
  });
  render(<WalletPanel account={account} presentation="details" />);
  await screen.findByRole("heading", { name: "Источники и журнал CU" });
  expect(screen.getByText(/доступно 0,000001 CU/)).toBeInTheDocument();
  expect(screen.queryByText(/^Доступно:/)).not.toBeInTheDocument();
  expect(
    screen.getByRole("button", { name: "Показать журнал" }),
  ).toBeInTheDocument();
});
test("unsafe legacy API number is unavailable rather than an invented rounded source balance", async () => {
  request.mockResolvedValue({
    wallet_id: "w",
    status: "active",
    available: 0,
    reserved: 0,
    account_active: true,
    sources: {
      promotional: {
        available: 9007199254740992,
        reserved: 0,
        spent: 0,
        expired: 0,
        refund_pending: 0,
      },
    },
  });
  render(<WalletPanel account={account} presentation="details" />);
  await screen.findByText(/Данные недоступны/);
  expect(screen.queryByText(/9007199254/)).not.toBeInTheDocument();
});
test("cabinet top-up package display does not round positive micro-CU to zero", async () => {
  request.mockResolvedValue({
    packages: [
      {
        package_id: "one",
        title: "Тестовый пакет",
        units: 1,
        price_minor: 100,
        currency: "RUB",
      },
    ],
    orders: [],
  });
  render(<TopupPanel account={account} exactCu />);
  fireEvent.click(
    screen.getByRole("button", { name: "Показать пакеты пополнения" }),
  );
  expect(
    await screen.findByRole("button", { name: /0,000001 CU/ }),
  ).toBeInTheDocument();
});

test("financial command completion notifies the shared snapshot owner", async () => {
  const changed = jest.fn().mockResolvedValue(undefined);
  request.mockResolvedValue({ packages: [], orders: [] });
  render(<TopupPanel account={account} exactCu {...{ onChanged: changed }} />);
  fireEvent.click(
    screen.getByRole("button", { name: "Показать пакеты пополнения" }),
  );
  await screen.findByText(
    "Пополнение CU ещё не настроено. Обратитесь к оператору.",
  );
  expect(changed).toHaveBeenCalledTimes(1);
});
