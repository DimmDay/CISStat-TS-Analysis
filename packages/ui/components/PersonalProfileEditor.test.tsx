import {
  render,
  screen,
  fireEvent,
  waitFor,
  act,
} from "@testing-library/react";
import { PersonalProfileEditor } from "./PersonalProfileEditor";
import { resourcesRequest, ResourceFailure } from "../lib/adminResources";
import {
  context,
  profile,
  account,
  identity,
} from "../lib/personalProfile.fixture";
jest.mock("../lib/adminResources", () => ({
  ...jest.requireActual("../lib/adminResources"),
  resourcesRequest: jest.fn(),
}));
const request = resourcesRequest as jest.Mock;
const props = { account, identity, onCommitted: jest.fn(), onBusy: jest.fn() };
const ready = {
  ...context,
  sources: [
    {
      scope_id: context.source.scope_id,
      version: 2,
      starts_at: context.source.starts_at,
      ends_at: context.source.ends_at,
    },
  ],
};
const preview = {
  contract_version: "arp.personal_access/1",
  runtime_effect: "none",
  legacy_history_action: "retain",
  account_id: account.account_id,
  account_type: "mono",
  profile_version: 1,
  replaces_period_id: null,
  starts_at: "2026-12-11T12:00:00Z",
  ends_at: "2027-02-01T00:00:00.000Z",
  api_periods: ["2026-12", "2027-01"],
  remaining_analyses: 10,
  current_month_api_available: 0,
  concurrency_available: 1,
  funding_scope_id: context.source.scope_id,
  funding_is_shared: true,
  wallet_available_after_credit_micro_cu: 100000000,
  issue_promotional_micro_cu: 100000000,
  credit_expires_at: "2027-02-01T00:00:00.000Z",
};
const receipt = {
  command_id: "00000000-0000-4000-8000-000000000004",
  account_id: account.account_id,
  operation: "issue_access",
  entitlement_version: 4,
  profile_version: 1,
  access_version: 1,
  period_id: "00000000-0000-4000-8000-000000000005",
  ends_at: preview.ends_at,
  resource_period_issued: true,
  credited_micro_cu: "100000000",
};
beforeEach(() => {
  jest.clearAllMocks();
  request.mockReset();
});
async function open(c: any = { ...ready, source: null }) {
  request.mockResolvedValueOnce(c);
  render(<PersonalProfileEditor {...props} />);
  fireEvent.click(
    screen.getByRole("button", { name: "Загрузить индивидуальный профиль" }),
  );
  await screen.findByLabelText("План профиля");
}
async function fillPreview() {
  for (const [label, value] of Object.entries({
    "Конец периода (UTC)": "2027-02-01T00:00",
    "Исследований в новом периоде": "20",
    "API в месяц нового периода": "1000",
    "Параллельность периода": "1",
    "CU бюджета периода": "100",
    "Дополнительно начислить CU": "100",
    "Основание профиля и периода": "Explicit support decision",
  }))
    fireEvent.change(screen.getByLabelText(label), { target: { value } });
  fireEvent.change(screen.getByLabelText("Источник ресурсов"), {
    target: { value: context.source.scope_id },
  });
  // Reloading the selected source returns an authoritative context and invalidates preview.
  await waitFor(() =>
    expect(
      screen.getByRole("button", { name: "Проверить новый период" }),
    ).not.toBeDisabled(),
  );
  fireEvent.click(screen.getByLabelText(/Источник общий/));
}
test("loads inactive access without issuing, shows nullable zero and tariff capabilities", async () => {
  await open();
  expect(request).toHaveBeenCalledTimes(1);
  expect(screen.getByLabelText("Всего исследований профиля")).toHaveValue(20);
  expect(screen.getByLabelText("API в месяц профиля")).toHaveValue(0);
  expect(screen.getByLabelText("Строк профиля")).toHaveValue(null);
  expect(screen.getByText(/Только подготовка политики/)).toBeInTheDocument();
  expect(
    screen.getByRole("button", { name: "Выдать новый период" }),
  ).toBeDisabled();
});
test("dirty policy cannot issue; saving only calls edit_policy then re-reads", async () => {
  await open();
  fireEvent.change(screen.getByLabelText("Всего исследований профиля"), {
    target: { value: "30" },
  });
  fireEvent.change(screen.getByLabelText("Основание профиля и периода"), {
    target: { value: "Prepare limits" },
  });
  request
    .mockResolvedValueOnce({
      ...receipt,
      operation: "edit_policy",
      profile_version: 2,
      period_id: null,
      resource_period_issued: false,
      credited_micro_cu: "0",
    })
    .mockResolvedValueOnce({
      ...ready,
      source: null,
      prepared_profile_version: 2,
      prepared_policy: {
        ...profile,
        limits: { ...profile.limits, max_analyses_total: 30 },
      },
      initial_policy: {
        ...profile,
        limits: { ...profile.limits, max_analyses_total: 30 },
      },
    });
  fireEvent.click(
    screen.getByRole("button", { name: "Сохранить подготовленный профиль" }),
  );
  await screen.findByText(/Подготовленный профиль сохранён/);
  expect(request.mock.calls[1][1]).toMatchObject({
    operation: "edit_policy",
    expected_profile_version: 1,
    policy: { limits: { max_analyses_total: 30 } },
  });
  expect(request.mock.calls.map((c) => c[0])).not.toContain("/access-preview");
  expect(props.onCommitted).not.toHaveBeenCalled();
});
test("preview is bound to exact inputs; explicit issue retry retains full payload and key after lost response", async () => {
  await open();
  request.mockResolvedValueOnce(ready);
  await fillPreview();
  request.mockResolvedValueOnce(preview);
  fireEvent.click(
    screen.getByRole("button", { name: "Проверить новый период" }),
  );
  await screen.findByText(/Осталось исследований: 10/);
  const button = screen.getByRole("button", { name: "Выдать новый период" });
  expect(button).toBeDisabled();
  fireEvent.click(screen.getByLabelText(/Подтверждаю выдачу/));
  request.mockRejectedValueOnce(
    new ResourceFailure("network", "Ответ не получен"),
  );
  fireEvent.click(button);
  await screen.findByText("Ответ не получен");
  expect(screen.getByLabelText("Дополнительно начислить CU")).toBeDisabled();
  const first = request.mock.calls.find((c) => c[0] === "/lifecycle")![1];
  request.mockResolvedValueOnce(receipt).mockResolvedValueOnce({
    ...ready,
    account: { ...account, entitlement_version: 4 },
    access_period: {
      period_id: receipt.period_id,
      profile_version: 1,
      access_version: 1,
      starts_at: preview.starts_at,
      ends_at: preview.ends_at,
      funding_scope_id: context.source.scope_id,
    },
    active_policy: profile,
  });
  fireEvent.click(
    screen.getByRole("button", { name: "Повторить ту же команду" }),
  );
  await waitFor(() => expect(props.onCommitted).toHaveBeenCalledTimes(1));
  expect(request.mock.calls.filter((c) => c[0] === "/lifecycle")[1][1]).toEqual(
    first,
  );
  expect(first).toMatchObject({
    credit: { micro_cu: 100000000 },
    expected_profile_version: 1,
  });
});
test("changes invalidate preview; missing or changed bindings fail closed", async () => {
  await open();
  request.mockResolvedValueOnce(ready);
  await fillPreview();
  request.mockResolvedValueOnce(preview);
  fireEvent.click(
    screen.getByRole("button", { name: "Проверить новый период" }),
  );
  await screen.findByText(/Осталось исследований: 10/);
  fireEvent.change(screen.getByLabelText("Дополнительно начислить CU"), {
    target: { value: "0" },
  });
  expect(
    screen.getByRole("button", { name: "Выдать новый период" }),
  ).toBeDisabled();
  expect(
    screen.queryByText(/Осталось исследований: 10/),
  ).not.toBeInTheDocument();
});
test("no sources explains operator provisioning; runtime disabled permits preparing policy only", async () => {
  await open({ ...ready, source: null, sources: [], runtime_enabled: false });
  expect(screen.getByText(/Нет одобренных источников/)).toBeInTheDocument();
  expect(
    screen.getByRole("button", { name: "Проверить новый период" }),
  ).toBeDisabled();
  expect(screen.getByText(/не включён/)).toBeInTheDocument();
});
test("late context after leaving target never changes current UI", async () => {
  let resolve: (v: any) => void = () => {};
  request.mockReturnValueOnce(new Promise((r) => (resolve = r)));
  const { unmount } = render(<PersonalProfileEditor {...props} />);
  fireEvent.click(
    screen.getByRole("button", { name: "Загрузить индивидуальный профиль" }),
  );
  unmount();
  await act(async () => resolve(ready));
  expect(props.onCommitted).not.toHaveBeenCalled();
});

test("MULTI and shared funding need separate acknowledgments; policy values remain nullable", async () => {
  request.mockResolvedValueOnce({
    ...ready,
    source: null,
    account: { ...account, account_type: "multi" },
  });
  render(
    <PersonalProfileEditor
      {...props}
      account={{ ...account, account_type: "multi" }}
    />,
  );
  fireEvent.click(
    screen.getByRole("button", { name: "Загрузить индивидуальный профиль" }),
  );
  await screen.findByLabelText("План профиля");
  fireEvent.change(screen.getByLabelText("Основание профиля и периода"), {
    target: { value: "Support MULTI" },
  });
  expect(
    screen.getByRole("button", { name: "Сохранить подготовленный профиль" }),
  ).toBeDisabled();
  fireEvent.click(screen.getByLabelText(/всех участников MULTI/));
  request.mockRejectedValueOnce(
    new ResourceFailure(
      "access_precondition_conflict",
      "Обновите состояние",
      409,
    ),
  );
  fireEvent.click(
    screen.getByRole("button", { name: "Сохранить подготовленный профиль" }),
  );
  await screen.findByText("Обновите состояние");
  expect(request.mock.calls[1][1]).toMatchObject({
    operation: "edit_policy",
    acknowledge_multi_account_id: account.account_id,
    policy: { limits: { max_dataset_rows: null, max_api_calls_per_month: 0 } },
  });
  expect(
    screen.queryByRole("button", { name: "Повторить ту же команду" }),
  ).not.toBeInTheDocument();
});
test("foreign or unsafe context never enables form writes", async () => {
  await open({
    ...ready,
    source: null,
    account: { ...account, entitlement_version: Number.MAX_SAFE_INTEGER + 1 },
  }).catch(() => {});
  expect(screen.queryByLabelText("План профиля")).not.toBeInTheDocument();
  expect(screen.getByRole("alert")).toHaveTextContent(/не представима точно/);
  expect(request).toHaveBeenCalledTimes(1);
});
test("an unrelated preview cannot enable issue", async () => {
  await open();
  request.mockResolvedValueOnce(ready);
  await fillPreview();
  request.mockResolvedValueOnce({ ...preview, account_id: "foreign" });
  fireEvent.click(
    screen.getByRole("button", { name: "Проверить новый период" }),
  );
  await screen.findByRole("alert");
  expect(
    screen.getByRole("button", { name: "Выдать новый период" }),
  ).toBeDisabled();
  expect(request.mock.calls.filter((c) => c[0] === "/lifecycle")).toHaveLength(
    0,
  );
});
test("source refresh failure discards old context; MFA has an explicit login link", async () => {
  await open();
  request.mockRejectedValueOnce(
    new ResourceFailure(
      "mfa_required",
      "Подтвердите личный вход с MFA.",
      403,
      true,
    ),
  );
  fireEvent.change(screen.getByLabelText("Источник ресурсов"), {
    target: { value: context.source.scope_id },
  });
  await screen.findByRole("alert");
  expect(screen.queryByLabelText("План профиля")).not.toBeInTheDocument();
  expect(
    screen.getByRole("link", { name: /Подтвердить вход с MFA/ }),
  ).toHaveAttribute("href", "/login?return_to=%2Fadmin%2Fresources");
});

test("paused selected source can be cleared after failure so another source can be selected", async () => {
  await open();
  request.mockResolvedValueOnce(ready);
  fireEvent.change(screen.getByLabelText("Источник ресурсов"), {
    target: { value: context.source.scope_id },
  });
  await waitFor(() =>
    expect(screen.getByLabelText("Источник ресурсов")).toHaveValue(
      context.source.scope_id,
    ),
  );
  request.mockRejectedValueOnce(
    new ResourceFailure("funding_not_approved", "Источник приостановлен", 404),
  );
  fireEvent.click(
    screen.getByRole("button", { name: "Загрузить индивидуальный профиль" }),
  );
  await screen.findByText("Источник приостановлен");
  request.mockResolvedValueOnce({ ...ready, source: null });
  fireEvent.click(
    screen.getByRole("button", { name: "Загрузить индивидуальный профиль" }),
  );
  await screen.findByLabelText("План профиля");
  expect(
    request.mock.calls[request.mock.calls.length - 1][1],
  ).not.toHaveProperty("funding_scope_id");
});
