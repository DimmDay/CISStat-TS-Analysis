import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom";
import { AdminResources } from "./AdminResources";
const transport = jest.fn();
jest.mock("../lib/browserTransport", () => ({
  apiFetch: (...args: unknown[]) => transport(...args),
  csrfProof: async () => "proof",
}));
const account = {
  account_id: "account-1",
  account_type: "mono",
  plan: "starter",
  status: "active",
  entitlement_version: 3,
  plan_expires_at: null,
};
const base = {
  account,
  managed: true,
  can_allocate: true,
  api_period: "2026-11",
  limits: {
    max_dataset_rows: null,
    max_api_calls_per_month: null,
    max_analyses_total: null,
  },
  effective_limits: {
    max_dataset_rows: 50000,
    max_api_calls_per_month: 1000,
    max_analyses_total: null,
  },
  concurrency: 2,
  scopes: [
    { scope_id: "account-1", kind: "account", status: "active", ends_at: null },
    { scope_id: "grant-1", kind: "grant", status: "active", ends_at: null },
  ],
  budgets: [
    {
      scope_id: "grant-1",
      scope_kind: "grant",
      own: true,
      metric: "analysis",
      period: "lifetime",
      limit_units: "10",
      spent: "10",
      reserved: "0",
      available: "0",
    },
  ],
  wallet: {
    enabled: true,
    status: "active",
    available_micro_cu: "100000000",
    reserved_micro_cu: "0",
  },
  jobs: [
    {
      worker_id: "worker-1",
      external_id: "document-1",
      kind: "render",
      state: "uncertain",
      error_code: "worker_uncertain",
    },
  ],
};
function diagnosticReport(overrides: any = {}) {
  return {
    observed_at: "2026-12-10T12:25:49Z",
    account_eligible: true,
    allocation_eligible: true,
    has_resource_view: true,
    admission_evaluated: false,
    snapshot_read_only: true,
    snapshot_isolation: "repeatable read",
    entry_lockdown: false,
    account_issues: [],
    resource_issues: [],
    observations: [],
    scopes: [],
    scope_state: "not_provisioned",
    trial: null,
    configured_limits: base.limits,
    policy_limits: base.effective_limits,
    wallet: { ...base.wallet, expired_available_micro_cu: "0" },
    ...overrides,
  };
}
const reply = (status: number, body: any) => {
  let value = body;
  if (status === 200 && Array.isArray(body.accounts)) {
    const selected =
      body.selected_account_id ??
      (body.accounts.length === 1 ? body.accounts[0].account_id : null);
    value = {
      schema_version: "arp.diagnostics/1",
      identity: {
        subject_id: "subject",
        kind: "person",
        status: "active",
        email_verified: true,
      },
      truncated: false,
      selected_account_id: selected,
      report: selected ? diagnosticReport() : null,
      ...body,
    };
  }
  return { ok: status >= 200 && status < 300, status, json: async () => value };
};
function server() {
  let version = account.entitlement_version;
  transport.mockImplementation(async (url: string, init?: RequestInit) => {
    if (url.endsWith("/diagnostics"))
      return reply(200, {
        label: JSON.parse(String(init?.body)).email ?? "Мой текущий аккаунт",
        accounts: [account],
      });
    if (url.endsWith("/allocations")) {
      version = 4;
      return reply(200, { entitlement_version: version });
    }
    return reply(200, {
      ...base,
      account: {
        ...account,
        account_id: url.split("/").at(-1)!,
        entitlement_version: version,
      },
    });
  });
}
beforeEach(() => transport.mockReset());
test("internal account can explicitly remove all quotas and see preserved holds", async () => {
  const internal = {
    ...base,
    account: { ...account, plan: "internal" },
    can_unlimit: true,
    scopes: [base.scopes[0]],
    effective_limits: base.limits,
    budgets: [
      {
        ...base.budgets[0],
        metric: "concurrency",
        scope_id: account.account_id,
        scope_kind: "account",
        limit_units: "2",
        spent: "0",
        reserved: "2",
        available: "0",
      },
    ],
  };
  let saved = false;
  transport.mockImplementation(async (url: string, init?: RequestInit) => {
    if (url.endsWith("/diagnostics"))
      return reply(200, { label: "Мой аккаунт", accounts: [internal.account] });
    if (url.endsWith("/allocations")) {
      saved = true;
      return reply(200, { entitlement_version: 4 });
    }
    return reply(
      200,
      saved
        ? {
            ...internal,
            account: { ...internal.account, entitlement_version: 4 },
            concurrency: null,
            budgets: [
              { ...internal.budgets[0], limit_units: null, available: null },
            ],
          }
        : internal,
    );
  });
  render(<AdminResources />);
  await screen.findByText("Лимиты и начисления");
  fireEvent.click(
    screen.getByRole("button", { name: "Все ресурсы без ограничений" }),
  );
  fireEvent.change(screen.getByLabelText("Основание изменения"), {
    target: { value: "Администратор: собственные исследования" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Применить ресурсы" }));
  await screen.findByText("Изменения сохранены.");
  const posted = JSON.parse(
    String(
      transport.mock.calls.find(([url]) => url.endsWith("/allocations"))[1]
        .body,
    ),
  );
  expect(posted.concurrency).toBeNull();
  expect(Object.values(posted.limits)).toEqual([null, null, null]);
  expect(
    screen.getByRole("checkbox", { name: "Без ограничения числа операций" }),
  ).toBeChecked();
  expect(screen.getAllByText("без ограничения").length).toBeGreaterThanOrEqual(
    2,
  );
  expect(
    screen.getByText(/Остановка исполнителя ещё не подтверждена/),
  ).toBeInTheDocument();
});
test("checkbox alone posts null concurrency with Admin ресурсы and preserves other limits", async () => {
  const limits = {
    max_dataset_rows: 123,
    max_api_calls_per_month: 456,
    max_analyses_total: 50,
  };
  const internal = {
    ...base,
    account: { ...account, plan: "internal" },
    can_unlimit: true,
    scopes: [base.scopes[0]],
    limits,
    effective_limits: limits,
    budgets: [
      {
        ...base.budgets[0],
        metric: "concurrency",
        scope_id: account.account_id,
        scope_kind: "account",
        limit_units: "2",
        spent: "0",
        reserved: "2",
        available: "0",
      },
    ],
  };
  let saved = false;
  transport.mockImplementation(async (url: string) => {
    if (url.endsWith("/diagnostics"))
      return reply(200, { label: "Мой аккаунт", accounts: [internal.account] });
    if (url.endsWith("/allocations")) {
      saved = true;
      return reply(200, { entitlement_version: 4 });
    }
    return reply(
      200,
      saved
        ? {
            ...internal,
            account: { ...internal.account, entitlement_version: 4 },
            concurrency: null,
            budgets: [
              { ...internal.budgets[0], limit_units: null, available: null },
            ],
          }
        : internal,
    );
  });
  render(<AdminResources />);
  const checkbox = await screen.findByRole("checkbox", {
    name: "Без ограничения числа операций",
  });
  fireEvent.click(checkbox);
  fireEvent.change(screen.getByLabelText("Основание изменения"), {
    target: { value: "Admin ресурсы" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Применить ресурсы" }));
  await screen.findByText("Изменения сохранены.");
  const posted = JSON.parse(
    String(
      transport.mock.calls.find(([url]) => url.endsWith("/allocations"))[1]
        .body,
    ),
  );
  expect(posted).toMatchObject({
    concurrency: null,
    limits,
    credit_micro_cu: 0,
    reason: "Admin ресурсы",
  });
  expect(
    screen.getByRole("checkbox", { name: "Без ограничения числа операций" }),
  ).toBeChecked();
  expect(screen.getByLabelText("Всего исследований")).toHaveValue(50);
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});
test("finite 25 shows pending and only confirms the fresh server state", async () => {
  let resolve!: (value: unknown) => void;
  let saved = false;
  transport.mockImplementation(async (url: string) => {
    if (url.endsWith("/diagnostics"))
      return reply(200, { label: "Мой аккаунт", accounts: [account] });
    if (url.endsWith("/allocations"))
      return new Promise((r) => {
        resolve = r;
      });
    return reply(
      200,
      saved
        ? {
            ...base,
            account: { ...account, entitlement_version: 4 },
            concurrency: 25,
          }
        : base,
    );
  });
  render(<AdminResources />);
  await screen.findByText("Лимиты и начисления");
  expect(
    screen.queryByRole("button", { name: "Все ресурсы без ограничений" }),
  ).not.toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Одновременных операций"), {
    target: { value: "25" },
  });
  fireEvent.change(screen.getByLabelText("Основание изменения"), {
    target: { value: "Проверка 25" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Применить ресурсы" }));
  await waitFor(() => expect(resolve).toBeDefined());
  expect(
    screen.getByRole("button", { name: "Применение ресурсов…" }),
  ).toBeDisabled();
  expect(screen.queryByText("Изменения сохранены.")).not.toBeInTheDocument();
  saved = true;
  resolve(reply(200, { entitlement_version: 4 }));
  await screen.findByText("Изменения сохранены.");
  expect(screen.getByLabelText("Одновременных операций")).toHaveValue(25);
  expect(screen.getByRole("status").parentElement).toBe(
    screen.getByRole("button", { name: "Применить ресурсы" }).parentElement,
  );
});
test("a stale reread cannot silently confirm unchanged limits", async () => {
  server();
  const normal = transport.getMockImplementation()!;
  transport.mockImplementation(async (url: string, init?: RequestInit) =>
    url.includes("/accounts/") && !url.endsWith("/allocations")
      ? reply(200, base)
      : normal(url, init),
  );
  render(<AdminResources />);
  await screen.findByText("Лимиты и начисления");
  fireEvent.change(screen.getByLabelText("Основание изменения"), {
    target: { value: "Проверка ответа" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Применить ресурсы" }));
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "состояние не обновилось",
  );
  expect(screen.queryByText("Изменения сохранены.")).not.toBeInTheDocument();
});
test("self and email expose used grant/held job and post real quota command", async () => {
  server();
  render(<AdminResources />);
  await screen.findByText("Лимиты и начисления");
  expect(screen.getByLabelText("Всего исследований")).toHaveValue(10);
  expect(screen.getByText("Срок новых CU (необязательно; местное время браузера)")).toBeInTheDocument();
  expect(
    screen.getByText(/Остановка исполнителя ещё не подтверждена/),
  ).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Email пользователя"), {
    target: { value: "person@example.test" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Найти пользователя" }));
  await screen.findByText("person@example.test");
  await screen.findByText("Лимиты и начисления");
  fireEvent.change(screen.getByLabelText("Всего исследований"), {
    target: { value: "25" },
  });
  fireEvent.change(screen.getByLabelText("Основание изменения"), {
    target: { value: "Индивидуальная выдача" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Применить ресурсы" }));
  await screen.findByText(/Изменения сохранены/);
  const [url, init] = transport.mock.calls.find(([url]) =>
    url.endsWith("/allocations"),
  );
  expect(url).toBe("/api/v1/admin/resources/accounts/account-1/allocations");
  const body = JSON.parse(init.body);
  expect(body).toMatchObject({
    expected_version: 3,
    concurrency: 2,
    credit_micro_cu: 0,
    limits: { max_analyses_total: 25 },
    reason: "Индивидуальная выдача",
  });
  expect(body).not.toHaveProperty("actor_id");
  expect(body).not.toHaveProperty("reserved");
});
test("lost response reuses exact credit idempotency key and decimal micro-CU", async () => {
  server();
  const normal = transport.getMockImplementation()!;
  let n = 0;
  transport.mockImplementation(async (u: string, i?: RequestInit) => {
    if (u.endsWith("/allocations") && n++ === 0) throw new Error("lost");
    return normal(u, i);
  });
  render(<AdminResources />);
  await screen.findByText("Лимиты и начисления");
  fireEvent.change(screen.getByLabelText("Добавить CU"), {
    target: { value: "1,000001" },
  });
  fireEvent.change(screen.getByLabelText("Основание изменения"), {
    target: { value: "Новая выдача" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Применить ресурсы" }));
  await screen.findByRole("alert");
  fireEvent.click(screen.getByRole("button", { name: "Применить ресурсы" }));
  await screen.findByText(/Изменения сохранены/);
  const bodies = transport.mock.calls
    .filter(([u]) => u.endsWith("/allocations"))
    .map(([, i]) => JSON.parse(i.body));
  expect(bodies).toHaveLength(2);
  expect(bodies[0]).toEqual(bodies[1]);
  expect(bodies[0].credit_micro_cu).toBe(1000001);
});
test("email with multiple accounts requires explicit selection", async () => {
  server();
  const normal = transport.getMockImplementation()!;
  transport.mockImplementation(async (u: string, i?: RequestInit) =>
    u.endsWith("/diagnostics") && JSON.parse(String(i?.body)).email
      ? reply(200, {
          label: "multi@example.test",
          ...(JSON.parse(String(i?.body)).account_id
            ? {
                selected_account_id: JSON.parse(String(i?.body)).account_id,
                report: diagnosticReport(),
              }
            : {}),
          accounts: [
            account,
            { ...account, account_id: "account-2", account_type: "multi" },
          ],
        })
      : normal(u, i),
  );
  render(<AdminResources />);
  await screen.findByText("Лимиты и начисления");
  fireEvent.change(screen.getByLabelText("Email пользователя"), {
    target: { value: "multi@example.test" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Найти пользователя" }));
  await screen.findByLabelText("Аккаунт");
  expect(
    screen.queryByRole("button", { name: "Применить ресурсы" }),
  ).not.toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Аккаунт"), {
    target: { value: "account-2" },
  });
  await screen.findByText("Лимиты и начисления");
  expect(
    transport.mock.calls.some(([u]) => u.endsWith("/accounts/account-2")),
  ).toBe(true);
});
test("fresh MFA refusal provides a safe login return link", async () => {
  transport.mockResolvedValue(
    reply(403, {
      detail: { code: "mfa_required", message: "Подтвердите вход" },
    }),
  );
  render(<AdminResources />);
  await screen.findByRole("alert");
  expect(
    screen.getByRole("link", { name: "Подтвердить вход заново" }),
  ).toHaveAttribute("href", "/login?return_to=%2Fadmin%2Fresources");
});

test("unapplied server resource migrations show an operational message without relogin", async () => {
  transport.mockResolvedValue(
    reply(503, {
      detail: {
        code: "resource_schema_not_ready",
        message: "Миграции ресурсов не применены",
      },
    }),
  );
  render(<AdminResources />);
  const alert = await screen.findByRole("alert");
  expect(alert).toHaveTextContent("Миграции ресурсов");
  expect(
    screen.queryByRole("link", { name: "Подтвердить вход заново" }),
  ).not.toBeInTheDocument();
});

test("server outage fallback does not suggest a relogin that cannot help", async () => {
  transport.mockResolvedValue(
    reply(503, {
      detail: {
        code: "auth_authority_unavailable",
        message: "Сервис аутентификации недоступен",
      },
    }),
  );
  render(<AdminResources />);
  const alert = await screen.findByRole("alert");
  expect(alert).toHaveTextContent("Управление ресурсами временно недоступно.");
  expect(
    screen.queryByRole("link", { name: "Подтвердить вход заново" }),
  ).not.toBeInTheDocument();
});

import { microCu } from "../lib/adminResources";
test("CU parsing is exact, finite and bounded", () => {
  expect(microCu("0.000001")).toBe(1);
  expect(microCu("1000000")).toBe(1000000000000);
  for (const value of ["-1", "1e6", "1.0000001", "1000000.000001", "NaN"])
    expect(() => microCu(value)).toThrow();
});

test("inactive selected Account remains selected and refreshable without the allocation view", async () => {
  const accounts = [
    account,
    { ...account, account_id: "account-2", account_type: "multi" },
  ];
  transport.mockImplementation(async (u: string, i?: RequestInit) => {
    if (u.endsWith("/diagnostics")) {
      const body = JSON.parse(String(i?.body));
      if (body.self) return reply(200, { label: "self", accounts: [account] });
      const selected = body.account_id ?? null;
      return reply(200, {
        label: body.email,
        accounts,
        selected_account_id: selected,
        report: selected
          ? diagnosticReport({
              has_resource_view: false,
              allocation_eligible: false,
              account_eligible: false,
              account_issues: [
                {
                  code: "identity_suspended",
                  level: "identity",
                  resource_id: "subject",
                  at: null,
                },
              ],
            })
          : null,
      });
    }
    return reply(200, base);
  });
  render(<AdminResources />);
  await screen.findByText("Лимиты и начисления");
  fireEvent.change(screen.getByLabelText("Email пользователя"), {
    target: { value: "inactive@example.test" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Найти пользователя" }));
  await screen.findByLabelText("Аккаунт");
  fireEvent.change(screen.getByLabelText("Аккаунт"), {
    target: { value: "account-2" },
  });
  await screen.findByText(/Пользователь приостановлен/);
  expect(screen.getByLabelText("Аккаунт")).toHaveValue("account-2");
  expect(
    screen.getByRole("button", { name: "Обновить состояние" }),
  ).toBeEnabled();
  expect(screen.getByText(/Ресурсы этого аккаунта общие/)).toBeInTheDocument();
  expect(
    screen.queryByRole("button", { name: "Применить ресурсы" }),
  ).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Обновить состояние" }));
  await waitFor(() =>
    expect(
      transport.mock.calls.filter(
        ([u, i]) =>
          u.endsWith("/diagnostics") &&
          JSON.parse(i.body).account_id === "account-2",
      ),
    ).toHaveLength(2),
  );
});
test("domain refusal after state change does not suggest reauthentication", async () => {
  server();
  const normal = transport.getMockImplementation()!;
  transport.mockImplementation(async (u: string, i?: RequestInit) =>
    u.endsWith("/allocations")
      ? reply(403, { detail: { code: "budget_scope_inactive" } })
      : normal(u, i),
  );
  render(<AdminResources />);
  await screen.findByText("Лимиты и начисления");
  fireEvent.change(screen.getByLabelText("Основание изменения"), {
    target: { value: "Изменение квоты" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Применить ресурсы" }));
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Состояние или срок ресурсного уровня изменились",
  );
  expect(
    screen.queryByRole("link", { name: "Подтвердить вход заново" }),
  ).not.toBeInTheDocument();
});
test("StrictMode delayed initial response cannot overwrite a later email selection", async () => {
  const React = await import("react");
  let release!: (v: unknown) => void;
  let selfCalls = 0;
  transport.mockImplementation(async (u: string, i?: RequestInit) => {
    if (u.endsWith("/diagnostics")) {
      const body = JSON.parse(String(i?.body));
      if (body.self && ++selfCalls === 1)
        return new Promise((r) => {
          release = r;
        });
      return reply(200, {
        label: body.email ?? "self",
        accounts: [
          body.email ? { ...account, account_id: "target-account" } : account,
        ],
      });
    }
    return reply(200, {
      ...base,
      account: { ...account, account_id: u.split("/").at(-1) },
    });
  });
  render(
    <React.StrictMode>
      <AdminResources />
    </React.StrictMode>,
  );
  await screen.findByText("Лимиты и начисления");
  fireEvent.change(screen.getByLabelText("Email пользователя"), {
    target: { value: "chosen@example.test" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Найти пользователя" }));
  await screen.findByText("chosen@example.test");
  await screen.findByText(/Аккаунт target-account/);
  release(reply(200, { label: "old self", accounts: [account] }));
  await waitFor(() =>
    expect(screen.queryByText("old self")).not.toBeInTheDocument(),
  );
  expect(screen.getByText(/Аккаунт target-account/)).toBeInTheDocument();
});
