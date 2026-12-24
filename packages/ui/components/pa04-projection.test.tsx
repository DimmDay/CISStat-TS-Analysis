import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import Standalone from "../../../apps/standalone/app/account/page";
import Embedded from "../../../apps/embedded/app/account/page";
import { useAuth } from "../context/AuthContext";
import {
  personalAccountOverview,
  reloadAccountTab,
  validateOverview,
} from "../lib/personalAccount";
import { teamRequest } from "../lib/team";
import { demoRequest } from "../lib/demo";
import fixture from "../../../tests/fixtures/pa03/mono.json";
import type { AuthSession } from "../lib/authClient";
jest.mock("../context/AuthContext", () => ({ useAuth: jest.fn() }));
jest.mock("../lib/personalAccount", () => ({
  ...jest.requireActual("../lib/personalAccount"),
  personalAccountOverview: jest.fn(),
  reloadAccountTab: jest.fn(),
}));
jest.mock("../lib/team", () => ({
  teamRequest: jest.fn(),
  commandKey: () => "pa04-key",
}));
jest.mock("../lib/demo", () => ({
  ...jest.requireActual("../lib/demo"),
  demoRequest: jest.fn(),
  publicDemoCredentials: () => null,
}));
jest.mock("./BillingPanel", () => ({
  BillingPanel: () => <p>Тестовая оплата мест</p>,
}));
jest.mock("./TopupPanel", () => ({ TopupPanel: () => <p>Покупка CU</p> }));
jest.mock("./WalletPanel", () => ({
  WalletPanel: ({ presentation }: { presentation?: string }) => (
    <p>Кошелёк: {presentation ?? "legacy"}</p>
  ),
}));
const auth = useAuth as jest.Mock,
  read = personalAccountOverview as jest.Mock,
  team = teamRequest as jest.Mock,
  demo = demoRequest as jest.Mock;
const clone = <T,>(x: T): T => JSON.parse(JSON.stringify(x));
const base = () => ({
  ...clone(fixture.overview),
  demo: {
    personal_trial: {
      state: "active",
      issued_at: "2026-12-23T09:00:00Z",
      expires_at: "2026-12-30T09:00:00Z",
    },
    campaign: null,
  },
});
let session: any, snapshot: any, account: any, refresh: jest.Mock;
beforeEach(() => {
  jest.clearAllMocks();
  history.replaceState(null, "", "/account");
  session = clone(fixture.session);
  snapshot = base();
  account = {
    account_id: "a",
    tenant_id: "t",
    account_type: "multi",
    plan: "starter",
    entitlement_version: 3,
    can_manage: true,
    seats: 3,
    occupied: 2,
    free_seats: 1,
    members: [
      {
        subject_id: "p",
        account_role: "owner",
        status: "active",
        label: "Собственная запись",
      },
      {
        subject_id: "other",
        account_role: "member",
        status: "active",
        label: "Закрытый коллега",
      },
    ],
    invitations: [],
    seat_requests: [],
  };
  refresh = jest.fn().mockImplementation(async () => session);
  auth.mockImplementation(() => ({
    status: "authenticated",
    session,
    refresh,
    logout: jest.fn(),
  }));
  read.mockImplementation(async () => snapshot);
  team.mockImplementation(async (path = "", body?: unknown) =>
    body
      ? { invitation_token: "i17_pa04_disposable", token_available: true }
      : path
        ? account
        : { current_account_id: "a", accounts: [] },
  );
  demo.mockImplementation(async () => ({
    available: false,
    limits: {
      days: 14,
      micro_cu: 100000000,
      analyses: 10,
      concurrency: 1,
      max_rows: 50000,
    },
  }));
});
function multi(role = "owner", plan = "starter") {
  session = {
    ...session,
    account_type: "multi",
    membership_role: role,
    account_plan: plan,
  };
  snapshot = {
    ...snapshot,
    context: {
      ...snapshot.context,
      account_type: "multi",
      membership_role: role,
      plan,
    },
    access_origin: {
      origin: "standard",
      source_label: "Ресурсы команды",
      ends_at: null,
    },
    demo: { personal_trial: null, campaign: null },
  };
  snapshot.resources.push({
    metric: "team_seats",
    unit: "seats",
    accounting: "memberships",
    issued: { state: "finite", value: 3 },
    used: { state: "finite", value: 2 },
    available: { state: "finite", value: 1 },
    source_labels: ["Ресурсы команды"],
  });
  account = {
    ...account,
    plan,
    can_manage: role === "owner",
    members:
      role === "owner"
        ? account.members
        : [
            {
              subject_id: "p",
              account_role: "member",
              status: "active",
              label: "Собственная запись",
            },
          ],
  };
}
function openManagement() {
  const summary = screen.getByText("Управление командой");
  const details = summary.parentElement as HTMLDetailsElement;
  details.open = true;
  fireEvent(details, new Event("toggle"));
}
test.each([Standalone, Embedded])(
  "MULTI shares resource projection and seats in both shells",
  async (Page) => {
    multi();
    render(<Page />);
    await screen.findByRole("table", { name: "Ресурсы аккаунта" });
    expect(
      screen.getByRole("heading", { name: "MULTI-доступ" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("rowheader", { name: /Места команды/ }),
    ).toBeInTheDocument();
    expect(read).toHaveBeenCalledTimes(1);
    expect(team).not.toHaveBeenCalled();
  },
);
test("OWNER controls keep handlers; MEMBER never gets finance or colleague catalog", async () => {
  multi();
  const { unmount } = render(<Standalone />);
  await screen.findByRole("table");
  openManagement();
  await screen.findByText("Тестовая оплата мест");
  expect(screen.getByText("Кошелёк: details")).toBeInTheDocument();
  expect(screen.getByText("Покупка CU")).toBeInTheDocument();
  unmount();
  multi("member");
  render(<Standalone />);
  await screen.findByRole("table");
  openManagement();
  await screen.findByRole("heading", { name: "Участники" });
  expect(screen.queryByText("Тестовая оплата мест")).not.toBeInTheDocument();
  expect(screen.queryByText("Покупка CU")).not.toBeInTheDocument();
  expect(screen.queryByText(/Закрытый коллега/)).not.toBeInTheDocument();
  expect(
    screen.queryByRole("button", { name: /Создать приглашение/ }),
  ).not.toBeInTheDocument();
});
test("internal MULTI does not acquire commercial controls", async () => {
  multi("owner", "internal");
  render(<Standalone />);
  await screen.findByRole("table");
  openManagement();
  await screen.findByRole("heading", { name: "Участники" });
  expect(screen.queryByText("Покупка CU")).not.toBeInTheDocument();
  expect(screen.queryByText("Тестовая оплата мест")).not.toBeInTheDocument();
});
test("two demo cards use the same trial snapshot, tab clicks do not mutate", async () => {
  render(<Standalone />);
  await screen.findByRole("table");
  fireEvent.click(screen.getByRole("tab", { name: "Демо-режим" }));
  expect(
    await screen.findByRole("heading", { name: "Личный пробный MONO" }),
  ).toBeInTheDocument();
  expect(
    screen.getByRole("heading", { name: "Участник демо-кампании" }),
  ).toBeInTheDocument();
  expect(screen.getAllByRole("table")).toHaveLength(1);
  expect(read).toHaveBeenCalledTimes(1);
  expect(demo).not.toHaveBeenCalled();
  expect(screen.getByText(/Тот же личный аккаунт/)).toBeInTheDocument();
});
function campaign() {
  session = { ...session, account_plan: "demo" };
  snapshot = {
    ...snapshot,
    context: { ...snapshot.context, plan: "demo" },
    access_origin: {
      origin: "campaign_demo",
      source_label: "Демо-кампания",
      starts_at: "2026-12-23T08:00:00Z",
      ends_at: "2026-12-23T10:00:00Z",
    },
    demo: {
      personal_trial: null,
      campaign: {
        issued_at: "2026-12-23T09:00:00Z",
        expires_at: "2026-12-23T10:00:00Z",
        campaign_starts_at: "2026-12-23T08:00:00Z",
        campaign_ends_at: "2026-12-23T20:00:00Z",
        retention_hours: 24,
        cleanup_not_before: "2026-12-24T10:00:00Z",
      },
    },
  };
}
test("campaign uses actual window and cleanup lower bound without demo/me polling", async () => {
  campaign();
  render(<Embedded />);
  await screen.findByRole("table");
  expect(
    screen.getByRole("heading", { name: "Участник демо-кампании" }),
  ).toBeInTheDocument();
  expect(screen.getByText(/Очистка возможна не ранее/)).toHaveTextContent(
    "24.12.2026",
  );
  expect(
    screen.getByText(/Срок хранения не продлевает права/),
  ).toBeInTheDocument();
  expect(demo).not.toHaveBeenCalled();
});
test("resume is explicit, confirmed and cannot double submit; returns to same cabinet", async () => {
  campaign();
  render(<Standalone />);
  await screen.findByRole("table");
  fireEvent.click(
    screen.getByRole("button", { name: "Продолжить свой демо-доступ" }),
  );
  expect(demo).not.toHaveBeenCalled();
  const confirm = screen.getByRole("button", {
    name: "Подтвердить смену доступа",
  });
  fireEvent.click(confirm);
  fireEvent.click(confirm);
  await waitFor(() => expect(reloadAccountTab).toHaveBeenCalledWith("demo"));
  expect(demo.mock.calls).toEqual([["auth/demo/resume", "POST"]]);
});
test("successful invitation refresh preserves one-time code and uses current detail only", async () => {
  multi();
  render(<Standalone />);
  await screen.findByRole("table");
  openManagement();
  await screen.findByRole("heading", { name: "Участники" });
  fireEvent.change(screen.getByLabelText("Причина действия"), {
    target: { value: "Причина PA04" },
  });
  fireEvent.change(screen.getByLabelText("Получатель"), {
    target: { value: "new@example.test" },
  });
  fireEvent.click(
    screen.getByRole("button", { name: "Создать приглашение на 24 часа" }),
  );
  await screen.findByDisplayValue("i17_pa04_disposable");
  await waitFor(() => expect(read).toHaveBeenCalledTimes(2));
  expect(screen.getByDisplayValue("i17_pa04_disposable")).toBeInTheDocument();
  expect(team.mock.calls.some((c) => c.length === 0 || c[0] === "")).toBe(
    false,
  );
  expect(team.mock.calls.filter((c) => c.length === 2)).toHaveLength(1);
});
test("wire bytes accepts canonical string returned by actual reader", () => {
  const wire = base();
  wire.resources.find((r) => r.metric === "dataset_file_bytes")!.issued.value =
    "4194304" as any;
  wire.resources.find(
    (r) => r.metric === "dataset_file_bytes",
  )!.available.value = "4194304" as any;
  expect(() => validateOverview(wire, session as AuthSession)).not.toThrow();
});

test("superseded trial is history and never a second active resource table", async () => {
  snapshot.access_origin = {
    origin: "personal_access_period",
    source_label: "Индивидуальный период доступа",
  };
  snapshot.demo.personal_trial.state = "superseded";
  history.replaceState(null, "", "/account#demo");
  render(<Standalone />);
  await screen.findByText(/Личная проба — завершённый источник истории/);
  expect(screen.queryByRole("table")).not.toBeInTheDocument();
  expect(screen.getByText(/^Обновлено на сервере:/)).toBeInTheDocument();
  expect(read).toHaveBeenCalledTimes(1);
  expect(demo).not.toHaveBeenCalled();
});
test("real focus coalesces one in-flight snapshot without interval polling", async () => {
  render(<Standalone />);
  await screen.findByRole("table");
  let resolve!: (v: unknown) => void;
  read.mockReturnValueOnce(new Promise((r) => (resolve = r)));
  fireEvent(window, new Event("focus"));
  fireEvent(window, new Event("focus"));
  expect(read).toHaveBeenCalledTimes(2);
  await act(async () => resolve(snapshot));
  await screen.findByRole("table");
});
test("campaign context does not call personal team API on another badge", async () => {
  campaign();
  render(<Standalone />);
  await screen.findByRole("table");
  fireEvent.click(screen.getByRole("tab", { name: "Командная работа" }));
  expect(
    await screen.findByRole("link", { name: "Выполнить личный вход" }),
  ).toHaveAttribute("href", "/login?return_to=%2Faccount");
  expect(team).not.toHaveBeenCalled();
  expect(screen.queryByRole("table")).not.toBeInTheDocument();
});
test("uncertain resume never replays automatically; full leave needs confirmation", async () => {
  campaign();
  const { unmount } = render(<Standalone />);
  await screen.findByRole("table");
  fireEvent.click(
    screen.getByRole("button", { name: "Завершить демо на этом устройстве" }),
  );
  expect(
    screen.getByText(
      /Возможность продолжения через браузер может быть утрачена/,
    ),
  ).toBeInTheDocument();
  expect(demo).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Отмена" }));
  fireEvent.click(
    screen.getByRole("button", { name: "Продолжить свой демо-доступ" }),
  );
  demo.mockRejectedValueOnce(new Error("lost response"));
  fireEvent.click(
    screen.getByRole("button", { name: "Подтвердить смену доступа" }),
  );
  await screen.findByText(/Исход команды не подтверждён/);
  expect(
    screen.getByRole("button", { name: "Продолжить свой демо-доступ" }),
  ).toBeDisabled();
  expect(demo.mock.calls).toEqual([["auth/demo/resume", "POST"]]);
  expect(reloadAccountTab).not.toHaveBeenCalled();
  unmount();
});
test("guest demo has two cards and public metadata only, never automatic enrollment", async () => {
  auth.mockReturnValue({ status: "anonymous", session: null });
  history.replaceState(null, "", "/account#demo");
  render(<Embedded />);
  await screen.findByRole("heading", { name: "Личный пробный MONO" });
  await waitFor(() => expect(demo).toHaveBeenCalledWith("auth/personal-demo"));
  expect(
    screen.getByRole("heading", { name: "Участник демо-кампании" }),
  ).toBeInTheDocument();
  expect(read).not.toHaveBeenCalled();
  expect(demo.mock.calls.every((c) => c.length === 1)).toBe(true);
});

test("campaign form prepares and enters only after explicit confirmation", async () => {
  history.replaceState(null, "", "/account#demo");
  render(<Standalone />);
  await screen.findByRole("table");
  fireEvent.change(screen.getByLabelText("Логин кампании"), {
    target: { value: "event-fixture" },
  });
  fireEvent.change(screen.getByLabelText("Пароль кампании"), {
    target: { value: "synthetic-demo-pair" },
  });
  fireEvent.submit(
    screen.getByRole("form", { name: "Вход в кампанию организатора" }),
  );
  expect(demo).not.toHaveBeenCalled();
  fireEvent.click(
    screen.getByRole("button", { name: "Подтвердить смену доступа" }),
  );
  await waitFor(() => expect(reloadAccountTab).toHaveBeenCalledWith("demo"));
  expect(demo.mock.calls).toEqual([
    ["auth/demo/prepare", "POST"],
    [
      "auth/demo/enter",
      "POST",
      { login: "event-fixture", password: "synthetic-demo-pair" },
    ],
  ]);
});
test("confirmed leave uses existing endpoint and returns to cabinet", async () => {
  campaign();
  render(<Standalone />);
  await screen.findByRole("table");
  fireEvent.click(
    screen.getByRole("button", { name: "Завершить демо на этом устройстве" }),
  );
  fireEvent.click(
    screen.getByRole("button", { name: "Подтвердить завершение демо" }),
  );
  await waitFor(() => expect(reloadAccountTab).toHaveBeenCalledWith("demo"));
  expect(demo.mock.calls).toEqual([["auth/demo/leave", "POST"]]);
});

test("ADMIN legacy account choices still wait for the matching detail response", async () => {
  session.role = "admin";
  session.account_type = "multi";
  let resolve!: (value: unknown) => void;
  team.mockImplementation((path = "") =>
    path
      ? new Promise((r) => (resolve = r))
      : Promise.resolve({ current_account_id: "a", accounts: [account] }),
  );
  render(<Standalone />);
  await waitFor(() => expect(team).toHaveBeenCalledWith("/a"));
  expect(
    screen.queryByRole("button", { name: /Командный.*выбрать/ }),
  ).not.toBeInTheDocument();
  await act(async () => resolve(account));
  expect(
    await screen.findByRole("button", { name: /Командный.*выбран/ }),
  ).toBeDisabled();
  expect(read).not.toHaveBeenCalled();
});
