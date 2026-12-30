import { apiFetch, csrfProof } from "./browserTransport";
export type ResourceAccount = {
  account_id: string;
  account_type: string;
  plan: string;
  status: string;
  entitlement_version: number;
  plan_expires_at: string | null;
};
export type Limits = {
  max_dataset_rows: number | null;
  max_api_calls_per_month: number | null;
  max_analyses_total: number | null;
};
export type Budget = {
  scope_id: string;
  scope_kind: string;
  own: boolean;
  metric: string;
  period: string;
  limit_units: string | null;
  spent: string;
  reserved: string;
  available: string | null;
};
export type ResourceView = {
  account: ResourceAccount;
  managed: boolean;
  can_allocate: boolean;
  api_period: string;
  limits: Limits;
  effective_limits: Limits;
  concurrency: number | null;
  can_unlimit: boolean;
  budgets: Budget[];
  scopes: {
    scope_id: string;
    kind: string;
    status: string;
    ends_at: string | null;
  }[];
  wallet: {
    enabled: boolean;
    status: string;
    available_micro_cu: string;
    reserved_micro_cu: string;
  };
  operation_deletion_ready?: boolean;
  operation_schema?: {ready:boolean;code:string;contract:string};
  hold_schema?: {ready:boolean;code:string;migration?:string};
  retained_operations?: ResourceView['jobs'];
  retained_operations_total?: number;
  jobs_total?: number;
  deleted_operations_total?: number;
  deleted_operations?: ResourceView["jobs"];
  jobs: {
    worker_id: string;
    external_id: string;
    kind: string;
    state: string;
    error_code: string | null;
    run_id?: string | null;
    created_at?: string | null;
    deadline?: string | null;
    lease_until?: string | null;
    retained_slots?: number;
    accrued_micro_cu?: string;
    reservation_version?: number;
    can_close_hold?: boolean;
    hold_decision?: HoldReceipt | null;
    blocks_research_deletion?: boolean;
    context_available?: boolean;
    research?: {run_id:string;dataset_name:string;target_column:string|null;status:string;created_at?:string;deleted:boolean}|null;
    operation?: {title:string;format:string|null;model_id:string|null;view_id:string|null;stage:string|null;profile:string|null;document_version:number|null};
    fence?: number;
    can_delete?: boolean;
    hold_retained?: boolean;
    retained_micro_cu?: string;
    deleted_at?: string | null;
    reason?: string;
  }[];
};
export type HoldReceipt = {
  hold_closed: true;worker_id:string;account_id:string;command_id:string;
  decision:'release'|'charge';reason:string;closed_at:string;
  released_slots:number;held_micro_cu:string;charged_micro_cu:string;released_micro_cu:string;
  execution_stop_confirmed:false;fence:number;
};
export class ResourceFailure extends Error {
  constructor(
    readonly code: string,
    message: string,
    readonly status = 0,
    // A repeated personal login can only help identity/permission failures;
    // server-side outages and unapplied migrations reject it unchanged.
    readonly relogin = false,
  ) {
    super(message);
  }
}
const messages: Record<string, string> = {
  hold_schema_not_ready: 'Решения по удержаниям недоступны: проверьте миграцию 0043.',
  hold_accounting_mismatch: "Резерв CU не согласован с историей источников. Закрытие заблокировано; требуется проверка учёта.",
  hold_changed: 'Удержание изменилось или уже закрыто. Закройте диалог и обновите состояние.',
  invalid_hold_decision: 'Проверьте решение, основание и принятие риска.',
  operation_schema_not_ready: "Миграция удаления операций ещё не применена. Требуется миграция 0042.",
  operation_changed: "Операция изменилась или уже удалена. Перечитайте состояние перед новым подтверждением.",
  operation_not_found: "Операция в выбранном аккаунте не найдена.",
  operation_service_managed: "Служебная доставка управляется автоматически и сохраняет аудит.",
  funding_context_too_large:
    "Источник содержит слишком много бюджетных периодов. Требуется проверка эксплуатации; выдача не выполнена.",
  funding_capacity_not_finite:
    "У источника есть бюджет без конечной ёмкости. Выберите источник с явно согласованными пределами.",
  funding_inactive:
    "Источник ресурсов неактивен. Выберите другой одобренный источник.",
  resource_explicitly_inactive:
    "Ресурсный уровень приостановлен или закрыт. Настройка профиля не снимает эту блокировку.",
  counter_scope_incompatible:
    "История ресурсного учёта требует проверки эксплуатации. Выдача периода заблокирована.",
  access_period_invalid:
    "Проверьте конечный срок: начало — серверное время, длительность — не более 366 дней.",
  access_period_changed:
    "Сменился календарный UTC-месяц. Перечитайте профиль и источник, затем повторите предпросмотр.",
  access_target_mismatch:
    "Состояние относится к другому аккаунту или источнику. Перечитайте профиль.",
  wallet_amount_overflow:
    "Начисление превышает допустимую ёмкость кошелька. Изменения не применены.",
  personal_profile_managed:
    "Аккаунт управляется профилем периода. Прежняя числовая форма его не изменяет.",
  funding_capacity_insufficient:
    "Свободной ёмкости источника после расхода и резервов недостаточно. Период не выдан.",
  funding_not_approved: "Источник не одобрен или его одобрение приостановлено.",
  funding_period_not_covered: "Срок источника не покрывает весь период.",
  funding_budget_missing:
    "У источника отсутствует обязательный конечный бюджет.",
  funding_precondition_conflict:
    "Версии или календарное окно источника изменились. Обновите предпросмотр.",
  access_transition_busy:
    "Есть незавершённые работы или удержания. Период не переключён.",
  profile_limit_below_usage:
    "Лимит профиля меньше накопленного расхода и резервов.",
  wallet_funding_insufficient:
    "Доступных непросроченных CU недостаточно для периода.",
  access_precondition_conflict:
    "Состояние аккаунта или пользователя изменилось. Обновите состояние перед новой командой.",
  access_resources_not_ready:
    "Ресурсный runtime ещё не включён эксплуатацией. Срок и ресурсы не изменены.",
  lifecycle_self_target:
    "Нельзя изменить состояние текущего аккаунта администратора.",
  lifecycle_state_conflict: "Состояние уже изменено. Обновите данные.",
  access_identity_inactive:
    "Выбранный пользователь неактивен или является служебным.",
  account_closed: "Закрытый аккаунт не восстанавливается.",
  account_suspended:
    "Сначала требуется явное восстановление состояния аккаунта.",
  membership_revoked: "Участие выбранного пользователя отозвано.",
  personal_plan_required:
    "Поддерживаются только персональные коммерческие планы.",
  wallet_locked:
    "Кошелёк заблокирован. Восстановление состояния аккаунта не снимает финансовую блокировку.",
  invalid_lifecycle_command: "Проверьте параметры команды жизненного цикла.",
  csrf_invalid:
    "Проверка безопасности запроса не пройдена. Обновите страницу и повторите действие.",
  resource_account_not_found:
    "Подтверждённый пользователь или доступный аккаунт не найден.",
  resource_email_ambiguous:
    "Адрес связан с несколькими личностями. Требуется исправление привязки адреса.",
  resource_policy_conflict:
    "Параметры аккаунта изменились. Обновите состояние и повторите изменение.",
  resource_parent_budget_limited:
    "Вышестоящий бюджет ограничивает выдачу. Проверьте бюджеты и явно разрешите их увеличение.",
  resource_limit_below_usage:
    "Лимит меньше уже использованных и зарезервированных ресурсов.",
  resource_period_changed: "Начался новый месяц. Обновите состояние аккаунта.",
  resource_wallet_locked: "Кошелёк заблокирован. Начисление недоступно.",
  resource_account_inactive: "Аккаунт или срок доступа неактивен.",
  resource_unlimited_unavailable:
    "Безлимит доступен внутреннему аккаунту без вышестоящих бюджетов и грантов.",
  resource_schema_not_ready:
    "Миграции ресурсов ещё не применены на сервере. Управление квотами недоступно до применения миграций эксплуатации.",
  budget_scope_inactive:
    "Состояние или срок ресурсного уровня изменились. Обновите состояние аккаунта.",
  resource_forum_managed:
    "Общий форумный доступ управляется через демо-кампании.",
  mfa_required: "Подтвердите личный вход с MFA.",
  recent_login_required:
    "Для изменения ресурсов подтвердите вход с MFA заново.",
  idempotency_conflict:
    "Параметры повторного запроса отличаются. Обновите состояние.",
};
export async function resourcesRequest<T>(
  path: string,
  body?: unknown,
  method?: "DELETE",
): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) {
    headers["X-CSRF-Token"] = await csrfProof();
    headers["Content-Type"] = "application/json";
  }
  let response: Response;
  try {
    response = await apiFetch("/api/v1/admin/resources" + path, {
      method: method ?? (body === undefined ? "GET" : "POST"),
      credentials: "same-origin",
      cache: "no-store",
      redirect: "error",
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ResourceFailure(
      "network",
      "Ответ не получен. Повторите отправку: повторное начисление защищено от дублирования.",
    );
  }
  if (!response.ok) {
    let code = "";
    try {
      const data = await response.json();
      code = data.detail?.code ?? data.code ?? "";
    } catch {}
    throw new ResourceFailure(
      code,
      messages[code] ??
        (response.status === 401
          ? "Требуется личный вход."
          : response.status === 403
            ? "Доступ запрещён. Требуются права администратора и MFA."
            : response.status === 422
              ? "Проверьте числовые значения и срок начисления."
              : "Управление ресурсами временно недоступно."),
      response.status,
      response.status === 401 ||
        [
          "mfa_required",
          "recent_login_required",
          "admin_role_required",
          "authentication_required",
          "invalid_credential",
        ].includes(code),
    );
  }
  return response.json();
}
export function microCu(value: string): number {
  const s = value.trim().replace(",", ".") || "0";
  if (!/^\d+(?:\.\d{1,6})?$/.test(s))
    throw new Error(
      "CU: укажите неотрицательное число с точностью до 6 знаков.",
    );
  const [whole, fraction = ""] = s.split(".");
  const units =
    BigInt(whole) * BigInt(1000000) + BigInt(fraction.padEnd(6, "0"));
  if (units > BigInt(1000000000000))
    throw new Error("За одну операцию доступно не более 1 000 000 CU.");
  return Number(units);
}
export function cu(value: string) {
  const n = BigInt(value);
  return `${n / BigInt(1000000)}.${(n % BigInt(1000000)).toString().padStart(6, "0")}`;
}

export type {
  AccountDiagnosisDTO,
  DiagnosticIssueDTO,
  DiagnosticsResponseDTO,
} from "./access-contract.generated";
export function diagnosticTime(value: string | null): string {
  if (value === null) return "без срока";
  const date = new Date(value);
  if (!Number.isFinite(date.getTime())) return "срок неизвестен";
  const moscow = new Intl.DateTimeFormat("ru-RU", {
    timeZone: "Europe/Moscow",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hourCycle: "h23",
  }).format(date);
  return `${moscow} МСК · ${date.toISOString()} (UTC)`;
}
