import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import Standalone from "../../../apps/standalone/app/account/page";
import Embedded from "../../../apps/embedded/app/account/page";
import { useAuth } from "../context/AuthContext";
import {
  personalAccountOverview,
  formatMetricValue,
  remainingTime,
  reloadAccountTab,
} from "../lib/personalAccount";
import { teamRequest } from "../lib/team";
import type { PersonalAccountOverviewDTO } from "../lib/access-contract.generated";
jest.mock("../context/AuthContext", () => ({ useAuth: jest.fn() }));
jest.mock("../lib/personalAccount", () => ({
  ...jest.requireActual("../lib/personalAccount"),
  personalAccountOverview: jest.fn(),
  reloadAccountTab: jest.fn(),
}));
jest.mock("../lib/team", () => ({
  teamRequest: jest.fn(),
  commandKey: () => "test",
}));
const auth = useAuth as jest.Mock,
  read = personalAccountOverview as jest.Mock,
  team = teamRequest as jest.Mock;
import fixture from "../../../tests/fixtures/pa03/mono.json";
const session = fixture.session;
const metric = (state: string, value?: string | number) => ({ state, value });
const overview = fixture.overview as PersonalAccountOverviewDTO;
beforeEach(() => {
  jest.clearAllMocks();
  window.history.replaceState(null, "", "/account");
  auth.mockReturnValue({
    status: "authenticated",
    session,
    refresh: jest.fn().mockResolvedValue(session),
    logout: jest.fn(),
  });
  read.mockResolvedValue(overview);
  team.mockResolvedValue({
    accounts: [
      { account_id: "b", account_type: "multi", plan: "professional" },
    ],
  });
});
test.each([Standalone, Embedded])(
  "same MONO table and three tabs in both wrappers",
  async (Page) => {
    render(<Page />);
    await screen.findByRole("table", { name: "Ресурсы аккаунта" });
    expect(screen.getAllByRole("tab").map((x) => x.textContent)).toEqual([
      "Личный кабинет",
      "Командная работа",
      "Демо-режим",
    ]);
    expect(
      screen.getAllByRole("columnheader").map((x) => x.textContent),
    ).toEqual([
      "Ресурс (лимит)",
      "Выдано",
      "Использовано",
      "Доступно",
      "Источник",
    ]);
    expect(screen.getByText("9007199254740993,000001")).toBeInTheDocument();
    expect(screen.getByText("До 50000 в каждом датасете")).toBeInTheDocument();
    expect(
      screen.getByText("Личный пробный период", { selector: "p" }),
    ).toBeInTheDocument();
  },
);
test("guest shell does not request private data; keyboard/hash are UI only", () => {
  auth.mockReturnValue({ status: "anonymous", session: null });
  render(<Standalone />);
  const tabs = screen.getAllByRole("tab");
  fireEvent.keyDown(tabs[0], { key: "ArrowRight" });
  expect(tabs[1]).toHaveFocus();
  expect(tabs[1]).toHaveAttribute("aria-selected", "true");
  expect(location.hash).toBe("#multi");
  expect(screen.getByRole("link", { name: "Войти" })).toHaveAttribute(
    "href",
    "/login?return_to=%2Faccount",
  );
  expect(read).not.toHaveBeenCalled();
  expect(team).not.toHaveBeenCalled();
});
test("tab never selects account, wrong type never displays current resources", async () => {
  render(<Standalone />);
  await screen.findByRole("table");
  fireEvent.click(screen.getByRole("tab", { name: "Командная работа" }));
  expect(screen.queryByRole("table")).not.toBeInTheDocument();
  await screen.findByRole("button", { name: /Выбрать для работы/ });
  expect(team.mock.calls.every((c) => c.length < 2)).toBe(true);
  fireEvent(window, new HashChangeEvent("hashchange"));
  expect(read).toHaveBeenCalledTimes(1);
});
test("manual refresh failure removes old figures and never shows fake zero", async () => {
  render(<Standalone />);
  await screen.findByRole("table");
  read.mockRejectedValueOnce(new Error("offline"));
  fireEvent.click(screen.getByRole("button", { name: "Обновить ресурсы" }));
  await screen.findByRole("alert");
  expect(screen.queryByRole("table")).not.toBeInTheDocument();
});
test("late snapshot is discarded after context switch and on unmount", async () => {
  let resolve!: (v: unknown) => void;
  read.mockReturnValueOnce(new Promise((r) => (resolve = r)));
  const { rerender } = render(<Standalone />);
  auth.mockReturnValue({ status: "anonymous", session: null });
  rerender(<Standalone />);
  await act(async () => resolve(overview));
  expect(screen.queryByRole("table")).not.toBeInTheDocument();
});
test("failure reasons are distinct from outage", () => {
  auth.mockReturnValue({
    status: "unavailable",
    session: null,
    failure: { status: 403, code: "account_expired" },
    refresh: jest.fn(),
  });
  render(<Standalone />);
  expect(screen.getByRole("alert")).toHaveTextContent(
    /Срок доступа аккаунта истёк/,
  );
  expect(read).not.toHaveBeenCalled();
});
test("format states, exact micro decimals and monotonic deadline", () => {
  expect(formatMetricValue(metric("finite", "1") as any, "micro_cu")).toBe(
    "0,000001",
  );
  expect(formatMetricValue(metric("finite", "0") as any, "micro_cu")).toBe("0");
  expect(
    new Set(
      ["unlimited", "not_applicable", "not_configured", "unavailable"].map(
        (s) => formatMetricValue(metric(s) as any, "count"),
      ),
    ).size,
  ).toBe(4);
  expect(
    remainingTime(
      "2026-12-23T11:00:00Z",
      Date.parse("2026-12-23T09:00:00Z"),
      1000,
      61000,
    ),
  ).toBe("01:59:00");
});

test("explicit selection confirms, refreshes AUTH and reloads the same cabinet", async () => {
  const refresh = jest.fn().mockResolvedValue({ ...session, account_id: "b" });
  auth.mockReturnValue({
    status: "authenticated",
    session,
    refresh,
    logout: jest.fn(),
  });
  render(<Standalone />);
  await screen.findByRole("table");
  fireEvent.click(screen.getByRole("tab", { name: "Командная работа" }));
  fireEvent.click(
    await screen.findByRole("button", { name: /Выбрать для работы/ }),
  );
  expect(team.mock.calls.some((c) => c.length === 2)).toBe(false);
  const confirm = screen.getByRole("button", { name: "Подтвердить выбор" });
  fireEvent.click(confirm);
  fireEvent.click(confirm);
  await waitFor(() => expect(reloadAccountTab).toHaveBeenCalledWith("multi"));
  expect(team.mock.calls.filter((c) => c.length === 2)).toEqual([
    ["/b/select", {}],
  ]);
  expect(refresh).toHaveBeenCalledTimes(1);
});
test("uncertain select is not retried automatically or by another click", async () => {
  render(<Standalone />);
  await screen.findByRole("table");
  fireEvent.click(screen.getByRole("tab", { name: "Командная работа" }));
  fireEvent.click(
    await screen.findByRole("button", { name: /Выбрать для работы/ }),
  );
  team.mockRejectedValueOnce(new Error("lost response"));
  fireEvent.click(screen.getByRole("button", { name: "Подтвердить выбор" }));
  await screen.findByRole("alert");
  expect(
    screen.getByRole("button", { name: /Выбрать для работы/ }),
  ).toBeDisabled();
  expect(reloadAccountTab).not.toHaveBeenCalled();
  expect(team.mock.calls.filter((c) => c.length === 2)).toHaveLength(1);
});
test("default MULTI and campaign are derived from current snapshot", async () => {
  auth.mockReturnValue({
    status: "authenticated",
    session: { ...session, account_type: "multi" },
  });
  read.mockResolvedValueOnce({
    ...overview,
    context: { ...overview.context, account_type: "multi" },
  });
  const { unmount } = render(<Standalone />);
  await waitFor(() =>
    expect(
      screen.getByRole("tab", { name: "Командная работа" }),
    ).toHaveAttribute("aria-selected", "true"),
  );
  unmount();
  auth.mockReturnValue({ status: "authenticated", session });
  read.mockResolvedValueOnce({
    ...overview,
    access_origin: { ...overview.access_origin, origin: "campaign_demo" },
  });
  render(<Embedded />);
  await waitFor(() =>
    expect(screen.getByRole("tab", { name: "Демо-режим" })).toHaveAttribute(
      "aria-selected",
      "true",
    ),
  );
  expect(team).not.toHaveBeenCalled();
});
test("valid hash and browser history choose UI only", async () => {
  history.replaceState(null, "", "/account#multi");
  render(<Standalone />);
  await screen.findByRole("button", { name: /Выбрать для работы/ });
  expect(screen.getByRole("tab", { name: "Командная работа" })).toHaveAttribute(
    "aria-selected",
    "true",
  );
  history.replaceState(null, "", "/account#mono");
  fireEvent(window, new PopStateEvent("popstate"));
  expect(screen.getByRole("table")).toBeInTheDocument();
  expect(team.mock.calls.some((c) => c.length === 2)).toBe(false);
});
test("local countdown does not poll AUTH, sessions or overview", async () => {
  jest.useFakeTimers();
  try {
    render(<Standalone />);
    await act(async () => {});
    expect(screen.getByRole("table")).toBeInTheDocument();
    act(() => jest.advanceTimersByTime(65000));
    expect(read).toHaveBeenCalledTimes(1);
    expect(team).not.toHaveBeenCalled();
    expect(screen.getByText("01:58:55")).toBeInTheDocument();
  } finally {
    jest.useRealTimers();
  }
});

test("current mode still offers another Account of the same type", async () => {
  team.mockResolvedValueOnce({
    accounts: [{ account_id: "c", account_type: "mono", plan: "internal" }],
  });
  render(<Standalone />);
  await screen.findByRole("table");
  const summary = screen.getByText("Другие аккаунты этого режима");
  const details = summary.parentElement as HTMLDetailsElement;
  details.open = true;
  fireEvent(details, new Event("toggle"));
  expect(
    await screen.findByRole("button", { name: /Выбрать для работы/ }),
  ).toHaveTextContent("internal");
  expect(team.mock.calls.some((c) => c.length === 2)).toBe(false);
});
test("Account list loading and source failure never claim that no Account exists", async () => {
  let reject!: (e: unknown) => void;
  team.mockReturnValueOnce(new Promise((_, r) => (reject = r)));
  render(<Standalone />);
  await screen.findByRole("table");
  fireEvent.click(screen.getByRole("tab", { name: "Командная работа" }));
  expect(screen.getByRole("status")).toHaveTextContent(
    "Читаем доступные аккаунты",
  );
  expect(
    screen.queryByText(/Подходящий аккаунт не найден/),
  ).not.toBeInTheDocument();
  await act(async () => reject(new Error("offline")));
  await screen.findByRole("alert");
  expect(
    screen.queryByText(/Подходящий аккаунт не найден/),
  ).not.toBeInTheDocument();
});
