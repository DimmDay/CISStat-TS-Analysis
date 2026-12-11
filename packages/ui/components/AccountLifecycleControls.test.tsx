import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { AccountLifecycleControls } from "./AccountLifecycleControls";
import { resourcesRequest, ResourceFailure } from "../lib/adminResources";
jest.mock("../lib/adminResources", () => ({
  ...jest.requireActual("../lib/adminResources"),
  resourcesRequest: jest.fn(),
}));
const request = resourcesRequest as jest.Mock;
const account = {
  account_id: "00000000-0000-4000-8000-000000000001",
  account_type: "mono",
  plan: "starter",
  status: "suspended",
  entitlement_version: 3,
  plan_expires_at: "2026-12-01T12:00:00Z",
  membership_status: "active",
};
const identity = {
  subject_id: "00000000-0000-4000-8000-000000000002",
  subject_version: 1,
  kind: "person",
  status: "active",
  email_verified: true,
};
const props = {
  account,
  identity,
  walletLocked: false,
  onCommitted: jest.fn(),
  onBusy: jest.fn(),
};
beforeEach(() => jest.clearAllMocks());
test("requires explicit confirmation and reason; preserves key after lost response and refreshes after receipt", async () => {
  request
    .mockRejectedValueOnce(new ResourceFailure("network", "Ответ не получен"))
    .mockResolvedValueOnce({
      account_id: account.account_id,
      operation: "restore_account",
      status: "active",
      entitlement_version: 4,
      resource_period_issued: false,
    });
  render(<AccountLifecycleControls {...props} />);
  const button = screen.getByRole("button", {
    name: "Восстановить состояние аккаунта",
  });
  expect(button).toBeDisabled();
  fireEvent.change(screen.getByLabelText("Основание изменения состояния"), {
    target: { value: "Support decision" },
  });
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.click(button);
  await screen.findByText("Ответ не получен");
  const first = request.mock.calls[0][1];
  expect(first).toMatchObject({
    operation: "restore_account",
    account_id: account.account_id,
    subject_id: identity.subject_id,
    expected_account_version: 3,
    expected_subject_version: 1,
  });
  expect(first).not.toHaveProperty("plan_expires_at");
  fireEvent.click(button);
  await waitFor(() => expect(props.onCommitted).toHaveBeenCalledTimes(1));
  expect(request.mock.calls[1][1].idempotency_key).toBe(first.idempotency_key);
  expect(
    screen.getByText(/Срок доступа и ресурсный период не изменяются/),
  ).toBeInTheDocument();
});
test("locked wallet and closed account cannot be restored; MULTI has explicit account bound acknowledgment", () => {
  const { rerender } = render(
    <AccountLifecycleControls {...props} walletLocked />,
  );
  expect(
    screen.queryByRole("button", { name: "Восстановить состояние аккаунта" }),
  ).not.toBeInTheDocument();
  rerender(
    <AccountLifecycleControls
      {...props}
      account={{ ...account, status: "closed" }}
    />,
  );
  expect(screen.queryByRole("button")).not.toBeInTheDocument();
  rerender(
    <AccountLifecycleControls
      {...props}
      account={{ ...account, account_type: "multi" }}
    />,
  );
  expect(screen.getByLabelText(/всех участников/)).toBeInTheDocument();
});

test("a late receipt after leaving the selected target cannot refresh another Account", async () => {
  let resolve: (value: unknown) => void = () => {};
  request.mockReturnValue(
    new Promise((r) => {
      resolve = r;
    }),
  );
  const { unmount } = render(<AccountLifecycleControls {...props} />);
  fireEvent.change(screen.getByLabelText("Основание изменения состояния"), {
    target: { value: "Support decision" },
  });
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.click(
    screen.getByRole("button", { name: "Восстановить состояние аккаунта" }),
  );
  unmount();
  resolve({
    account_id: account.account_id,
    operation: "restore_account",
    resource_period_issued: false,
  });
  await waitFor(() => expect(props.onBusy).toHaveBeenLastCalledWith(false));
  expect(props.onCommitted).not.toHaveBeenCalled();
});

test("unsafe JavaScript versions cannot round a stale CAS into a valid command", () => {
  render(
    <AccountLifecycleControls
      {...props}
      account={{ ...account, entitlement_version: 9007199254740992 }}
    />,
  );
  expect(screen.queryByRole("button")).not.toBeInTheDocument();
  expect(request).not.toHaveBeenCalled();
});
