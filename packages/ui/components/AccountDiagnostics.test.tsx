import { render, screen } from "@testing-library/react";
import "@testing-library/jest-dom";
import { AccountDiagnostics } from "./AccountDiagnostics";
import { diagnosticTime } from "../lib/adminResources";

const report: any = {
  observed_at: "2026-12-10T12:25:49.529321Z",
  account_eligible: false,
  allocation_eligible: false,
  has_resource_view: true,
  admission_evaluated: false,
  snapshot_read_only: true,
  snapshot_isolation: "repeatable read",
  entry_lockdown: false,
  account_issues: [
    {
      code: "account_expired",
      level: "account",
      resource_id: "a",
      at: "2026-12-01T13:54:58Z",
    },
  ],
  resource_issues: [
    {
      code: "scope_expired",
      level: "grant",
      resource_id: "g",
      at: "2026-12-01T13:54:58Z",
    },
  ],
  observations: [
    {
      code: "budget_exhausted",
      level: "grant",
      resource_id: "g",
      metric: "analysis",
      period: "lifetime",
      at: null,
    },
  ],
  scopes: [
    {
      scope_id: "g",
      parent_id: "a",
      kind: "grant",
      status: "active",
      state: "expired",
      starts_at: "2026-11-17T13:54:58Z",
      ends_at: "2026-12-01T13:54:58Z",
    },
  ],
  scope_state: "complete",
  trial: {
    issued_at: "2026-11-17T13:54:58Z",
    expires_at: "2026-12-01T13:54:58Z",
  },
  configured_limits: {
    max_dataset_rows: null,
    max_api_calls_per_month: 0,
    max_analyses_total: 20,
  },
  policy_limits: {
    max_dataset_rows: 50000,
    max_api_calls_per_month: 0,
    max_analyses_total: 20,
  },
  wallet: {
    enabled: true,
    status: "active",
    available_micro_cu: "0",
    reserved_micro_cu: "0",
    expired_available_micro_cu: "100000000",
  },
};
test("expired Account and grant explain blocked form without a fake renewal action", () => {
  render(<AccountDiagnostics report={report} />);
  expect(
    screen.getByRole("region", { name: "Диагностика доступа" }),
  ).toBeInTheDocument();
  expect(screen.getByText(/Срок доступа аккаунта истёк/)).toBeInTheDocument();
  expect(
    screen.getByText(/Срок персонального гранта истёк/),
  ).toBeInTheDocument();
  expect(
    screen.getByText(/Выдача нового периода пока не подключена/),
  ).toBeInTheDocument();
  expect(
    screen.queryByRole("button", { name: /Продлить|Выдать период/ }),
  ).not.toBeInTheDocument();
  expect(screen.getByText(/Просроченный остаток/)).toHaveTextContent(
    "100.000000 CU",
  );
  expect(screen.getByText(/израсходован/)).toBeInTheDocument();
});
test("resource and wallet restrictions do not label an active Account as login-denied", () => {
  render(
    <AccountDiagnostics
      report={{
        ...report,
        account_eligible: true,
        account_issues: [],
        observations: [
          {
            code: "wallet_locked",
            level: "wallet",
            resource_id: "a",
            at: null,
          },
        ],
      }}
    />,
  );
  expect(
    screen.getByText(/Условия Account для входа соблюдены/),
  ).toBeInTheDocument();
  expect(screen.getByText(/Кошелёк заблокирован/)).toBeInTheDocument();
});
test("tariff inheritance and explicit zero have distinct meaning", () => {
  render(<AccountDiagnostics report={report} />);
  expect(screen.getByText("По плану: 50000")).toBeInTheDocument();
  expect(screen.getByText("Задано: 0")).toBeInTheDocument();
  expect(screen.getByText("Задано: 20")).toBeInTheDocument();
});
test("dates always include explicit UTC and Moscow time, independent of host timezone", () => {
  const value = diagnosticTime("2026-12-01T13:54:58Z");
  expect(value).toContain("2026-12-01T13:54:58.000Z");
  expect(value).toContain("16:54:58");
  expect(value).toContain("МСК");
  expect(diagnosticTime(null)).toBe("без срока");
});

test("closed Account does not suggest a new period as a way to restore access", () => {
  render(
    <AccountDiagnostics
      report={{
        ...report,
        account_issues: [
          ...report.account_issues,
          {
            code: "account_closed",
            level: "account",
            resource_id: "a",
            at: null,
          },
        ],
      }}
    />,
  );
  expect(
    screen.getByText(/Закрытый аккаунт не восстанавливается/),
  ).toBeInTheDocument();
  expect(screen.queryByText(/Нужен новый период/)).not.toBeInTheDocument();
});

test("active period and prepared policy are distinct and legacy scope is history", () => {
  render(
    <AccountDiagnostics
      report={{
        ...report,
        access_period: {
          period_id: "period-1",
          profile_version: 2,
          access_version: 1,
          funding_scope_id: "fund-1",
          starts_at: "2026-12-11T00:00:00Z",
          ends_at: "2026-12-20T00:00:00Z",
        },
        prepared_profile_version: 3,
        legacy_scopes: [
          {
            scope_id: "old-grant",
            kind: "grant",
            parent_id: "old-account",
            status: "active",
            starts_at: "2026-11-17T00:00:00Z",
            ends_at: "2026-12-01T00:00:00Z",
            version: 1,
          },
        ],
        resource_issues: [
          {
            code: "personal_profile_managed",
            level: "resources",
            resource_id: "a",
          },
        ],
      }}
    />,
  );
  expect(screen.getByText(/period-1/)).toBeInTheDocument();
  expect(screen.getByText(/fund-1/)).toBeInTheDocument();
  expect(screen.getByText(/Подготовлен/)).toHaveTextContent("3");
  expect(screen.getByText(/old-grant/)).toBeInTheDocument();
});

test("connected profile editor replaces the obsolete not-connected renewal message", () => {
  render(
    <AccountDiagnostics report={report} {...{ profileAvailable: true }} />,
  );
  expect(
    screen.queryByText(/Выдача нового периода пока не подключена/),
  ).not.toBeInTheDocument();
  expect(screen.getByText(/Индивидуальный профиль/)).toBeInTheDocument();
  expect(
    screen.getByText(/не восстанавливает просроченные CU/),
  ).toBeInTheDocument();
});
