import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { AuthProvider } from "../context/AuthContext";
import { LoginScreen } from "./LoginScreen";
import { authMe, authCommand, AuthFailure } from "../lib/authClient";
import { authEntryFlags } from "../lib/browserTransport";
jest.mock("../lib/authClient", () => ({
  ...jest.requireActual("../lib/authClient"),
  authMe: jest.fn(),
  authCommand: jest.fn(),
}));
jest.mock("../lib/browserTransport", () => ({
  ...jest.requireActual("../lib/browserTransport"),
  authEntryFlags: jest.fn(),
}));
const me = authMe as jest.Mock,
  command = authCommand as jest.Mock,
  flags = authEntryFlags as jest.Mock;
beforeEach(() => {
  jest.clearAllMocks();
  me.mockResolvedValue(null);
  flags.mockResolvedValue({ oidc: true, email_trial: true });
  window.history.replaceState(null, "", "/login");
});
function form() {
  const navigate = jest.fn();
  render(
    <AuthProvider>
      <LoginScreen onNavigate={navigate} />
    </AuthProvider>,
  );
  return navigate;
}
async function password() {
  fireEvent.change(await screen.findByLabelText("Логин"), {
    target: { value: "verified-person" },
  });
  fireEvent.change(screen.getByLabelText("Пароль"), {
    target: { value: "PRIVATE-password" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Войти" }));
}
test.each([
  ["account_expired", /новый период доступа/],
  ["account_suspended", /приостановлен/],
  ["account_closed", /закрыт/],
  ["login_membership_revoked", /Участие.*отозвано/],
  ["login_account_missing", /нет привязанного аккаунта/],
  ["login_accounts_unavailable", /Нет доступного аккаунта/],
])(
  "password denial %s is clear without issuing or navigating",
  async (code, text) => {
    command.mockRejectedValueOnce(new AuthFailure(403, code as string));
    const nav = form();
    await password();
    expect(await screen.findByRole("alert")).toHaveTextContent(text as RegExp);
    expect(nav).not.toHaveBeenCalled();
    expect(me).toHaveBeenCalledTimes(1);
    expect(screen.getByLabelText("Пароль")).toHaveValue("");
  },
);
test("email expiry is not a wrong-code message and cannot auto-start another trial", async () => {
  command
    .mockResolvedValueOnce({ status: "email_sent" })
    .mockRejectedValueOnce(new AuthFailure(403, "account_expired"));
  const nav = form();
  fireEvent.change(await screen.findByLabelText("Вход по email"), {
    target: { value: "proof@example.test" },
  });
  fireEvent.click(
    screen.getByRole("button", { name: "Отправить письмо для входа" }),
  );
  fireEvent.change(await screen.findByLabelText("Код из письма"), {
    target: { value: "12345678" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Подтвердить код" }));
  expect(await screen.findByRole("alert")).toHaveTextContent(
    /новый период доступа/,
  );
  expect(screen.queryByText(/Код неверен/)).not.toBeInTheDocument();
  expect(nav).not.toHaveBeenCalled();
  expect(command.mock.calls.map((c) => c[0])).toEqual([
    "email/start",
    "email/consume",
  ]);
  expect(screen.getByLabelText("Код из письма")).toHaveValue("");
});
test("OIDC verified refusal is rendered without redirecting as authenticated", async () => {
  window.history.replaceState(
    null,
    "",
    "/login?code=PRIVATE-code&state=PRIVATE-state",
  );
  command.mockRejectedValueOnce(
    new AuthFailure(403, "login_membership_revoked"),
  );
  const nav = form();
  expect(await screen.findByRole("alert")).toHaveTextContent(
    /Участие.*отозвано/,
  );
  expect(nav).not.toHaveBeenCalled();
  expect(window.location.search).not.toContain("PRIVATE");
});
test("unverified generic refusal does not claim expiration or show raw server text", async () => {
  command.mockRejectedValueOnce(new AuthFailure(401, "PRIVATE-server-detail"));
  form();
  await password();
  const alert = await screen.findByRole("alert");
  expect(alert).toHaveTextContent(/Вход не подтверждён/);
  expect(alert).not.toHaveTextContent(/истёк|PRIVATE|приостановлен/);
});

test("changing username discards account choices disclosed by the previous verified login", async () => {
  command
    .mockResolvedValueOnce({
      status: "account_required",
      accounts: [
        {
          account_id: "previous-private-account",
          label: "Previous verified account",
        },
      ],
    })
    .mockRejectedValueOnce(new AuthFailure(401, "invalid_credential"));
  form();
  await password();
  await screen.findByText("Previous verified account");
  fireEvent.change(screen.getByLabelText("Логин"), {
    target: { value: "another-person" },
  });
  expect(
    screen.queryByText("Previous verified account"),
  ).not.toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Пароль"), {
    target: { value: "second-password" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Войти" }));
  await screen.findByRole("alert");
  expect(command.mock.calls[1][1]).not.toHaveProperty("account_id");
});

test("external account refusal can restart without retaining the previous proved identity choices", async () => {
  window.history.replaceState(
    null,
    "",
    "/login?code=PRIVATE-code&state=PRIVATE-state",
  );
  command.mockResolvedValueOnce({
    status: "account_required",
    accounts: [
      {
        account_id: "previous-private-account",
        label: "Previous verified account",
      },
    ],
    selection_token: "k1_" + "A".repeat(43),
  });
  form();
  await screen.findByText("Previous verified account");
  fireEvent.click(screen.getByRole("button", { name: "Начать заново" }));
  expect(await screen.findByLabelText("Логин")).toBeInTheDocument();
  expect(
    screen.queryByText("Previous verified account"),
  ).not.toBeInTheDocument();
});
