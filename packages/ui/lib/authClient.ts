import type { AuthMeResponseDTO } from "./access-contract.generated";
import { capabilitiesFromDTO } from "./access-contract.generated";
import { apiFetch, csrfProof, AUTH_PREFIX } from "./browserTransport";
const RETURNS = new Set([
  "/",
  "/admin",
  "/admin/progress",
  "/admin/logs",
  "/admin/demo-campaigns",
  "/admin/resources",
  "/admin/research",
  "/demo",
  "/account",
  "/upload",
  "/validation",
  "/preprocessing",
  "/eda",
  "/modeling",
  "/forecasting",
  "/navigator",
]);
export function safeReturnTo(value: unknown): string {
  return typeof value === "string" && RETURNS.has(value) ? value : "/";
}
export type AuthSession = AuthMeResponseDTO;
export type Challenge = {
  status: "challenge_required";
  challenge_token: string;
  purpose:
    | "login"
    | "enroll_start"
    | "enroll"
    | "recovery"
    | "step_up"
    | "proof";
  expires_at: string;
};
export type LoginResult =
  | Challenge
  | { status: "authenticated"; session?: unknown; recovery_codes?: string[] }
  | {
      status: "account_required";
      accounts: { account_id: string; label: string }[];
      // AUTH-19: one-time external selection token (absent for password login).
      selection_token?: string;
    }
  | { status: "linked" }
  | { status: "email_bound" }
  | { status: "email_sent" };
const messages: Record<string, string> = {
  // AUTH-KABINET-DEMO: лексика самообслуживаемого демо — перезапуск со
  // страницы «Демо» или личный вход, без «стенда».
  demo_expired: "Демо-доступ завершён. Запустите демо заново на странице «Демо» или войдите в личный аккаунт.",
  campaign_inactive: "Демо-кампания приостановлена или ещё не началась. Попробуйте позже.",
  csrf_invalid: "Защита запроса устарела. Повторите попытку.",
  too_many_attempts: "Слишком много попыток. Попробуйте позже.",
  mfa_required:
    "Для этой учётной записи требуется настройка MFA через администратора.",
  password_policy: "Пароль не соответствует политике безопасности.",
  account_expired: "Срок доступа аккаунта истёк. Для продления нужен новый период доступа. Обратитесь к владельцу или администратору. Повторный вход не продлевает срок.",
  account_suspended: "Аккаунт приостановлен. Обратитесь к владельцу или администратору для проверки доступа.",
  account_closed: "Аккаунт закрыт. Обратитесь к владельцу или администратору.",
  login_membership_revoked: "Участие в аккаунте отозвано. Обратитесь к владельцу или администратору.",
  login_account_missing: "Для этой учётной записи нет привязанного аккаунта. Обратитесь к администратору.",
  login_accounts_unavailable: "Нет доступного аккаунта для входа. У аккаунтов разные ограничения доступа. Обратитесь к владельцу или администратору.",
  account_access_denied: "Доступ к аккаунту запрещён. Обратитесь к владельцу или администратору.",
  oidc_unavailable: "Корпоративный вход не настроен.",
  oidc_already_linked: "Этот корпоративный вход уже привязан к другой учётной записи.",
  personal_demo_unavailable: "Регистрация личного демо временно закрыта. Попробуйте позже или обратитесь к администратору.",
  email_unavailable: "Вход по email не настроен.",
  email_delivery_unavailable: "Отправка письма недоступна; попробуйте позже.",
  email_already_bound: "Этот адрес уже привязан к другой учётной записи.",
};
export class AuthFailure extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
  ) {
    super(
      messages[code] ??
        (status === 401
          ? "Вход не подтверждён. Проверьте данные и повторите попытку."
          : "Сервис входа временно недоступен. Повторите попытку."),
    );
  }
}
async function decoded(response: Response) {
  if (!response.ok) {
    let code = "auth_unavailable";
    try {
      code = (await response.json()).detail?.code ?? code;
    } catch {}
    throw new AuthFailure(response.status, code);
  }
  return response.status === 204 ? null : response.json();
}
export async function authMe(
  signal?: AbortSignal,
): Promise<AuthSession | null> {
  const r = await apiFetch(AUTH_PREFIX + "/me", { cache: "no-store", signal });
  if (r.status === 401) return null;
  const data = await decoded(r);
  if (
    !data ||
    data.auth_method !== "auth_session" ||
    typeof data.subject_id !== "string" ||
    typeof data.account_id !== "string" ||
    !["demo", "starter", "professional", "enterprise", "internal"].includes(data.account_plan) ||
    !["mono", "multi"].includes(data.account_type) ||
    !Number.isSafeInteger(data.entitlement_version) || data.entitlement_version < 1 ||
    !data.capabilities
  )
    throw new AuthFailure(503, "auth_unavailable");
  try {
    // Version guard plus generated projection. No role-to-plan inference.
    capabilitiesFromDTO(data.capabilities);
  } catch {
    throw new AuthFailure(503, "auth_unavailable");
  }
  const keys = [
    "subject_id",
    "account_id",
    "tenant_id",
    "membership_role",
    "role",
    "auth_method",
    "auth_session_id",
    "auth_time",
    "mfa_verified_at",
    "account_plan",
    "account_type",
    "plan_expires_at",
    "entitlement_version",
    "capabilities",
  ] as const;
  return Object.fromEntries(keys.map((key) => [key, data[key]])) as AuthSession;
}
const commands = new Set([
  "login",
  "mfa/enroll",
  "mfa/verify",
  "step-up",
  "mfa/replace",
  "recovery",
  "recovery/rotate",
  "logout",
  "password",
  "sessions/revoke-all",
  // AUTH-19 external entry commands; consume is POST-only by contract.
  "oidc/start",
  "oidc/callback",
  "email/start",
  "email/consume",
]);
export async function authCommand<T = LoginResult>(
  command: string,
  payload: unknown = {},
  signal?: AbortSignal,
): Promise<T> {
  if (!commands.has(command)) throw new AuthFailure(400, "invalid_request");
  const proof = await csrfProof(signal);
  return decoded(
    await apiFetch(AUTH_PREFIX + "/" + command, {
      method: "POST",
      cache: "no-store",
      redirect: "error",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": proof },
      body: JSON.stringify(payload),
      signal,
    }),
  );
}
