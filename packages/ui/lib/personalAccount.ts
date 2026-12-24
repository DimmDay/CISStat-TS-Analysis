import { apiFetch } from "./browserTransport";
import { AuthFailure, type AuthSession } from "./authClient";
import type {
  MetricRowDTO,
  MetricValueDTO,
  PersonalAccountOverviewDTO,
} from "./access-contract.generated";

export const ACCOUNT_TABS = ["mono", "multi", "demo"] as const;
export type AccountTab = (typeof ACCOUNT_TABS)[number];
export function accountTab(value: string): AccountTab | null {
  return ACCOUNT_TABS.includes(value as AccountTab)
    ? (value as AccountTab)
    : null;
}
const states = [
  "finite",
  "unlimited",
  "not_applicable",
  "not_configured",
  "unavailable",
];
const metrics = [
  "compute_budget_cu",
  "researches",
  "concurrent_computations",
  "dataset_rows",
  "dataset_file_bytes",
  "api_calls_month",
  "demo_requests",
  "team_seats",
];
const metricSpecs: Record<string, readonly [string, string]> = {
  compute_budget_cu: ["micro_cu", "wallet_and_budget_scopes"],
  researches: ["count", "lifetime_counter"],
  concurrent_computations: ["slots", "concurrency_budget"],
  dataset_rows: ["rows", "per_dataset_limit"],
  dataset_file_bytes: ["bytes", "upload_channel_limit"],
  api_calls_month: ["count", "monthly_counter"],
  demo_requests: ["count", "demo_counter"],
  team_seats: ["seats", "memberships"],
};
const obj = (x: unknown): x is Record<string, any> =>
  !!x && typeof x === "object" && !Array.isArray(x);
const date = (x: unknown) =>
  typeof x === "string" && Number.isFinite(Date.parse(x));
const strings = (x: unknown) =>
  Array.isArray(x) && x.every((v) => typeof v === "string");
function metricValue(x: unknown, micro: boolean): x is MetricValueDTO {
  if (
    !obj(x) ||
    !states.includes(x.state) ||
    (x.reason != null && typeof x.reason !== "string")
  )
    return false;
  return x.state === "finite"
    ? micro
      ? typeof x.value === "string" && /^(0|[1-9][0-9]*)$/.test(x.value)
      : (typeof x.value === "string" && /^(0|[1-9][0-9]*)$/.test(x.value)) ||
        (Number.isSafeInteger(x.value) && x.value >= 0)
    : x.value == null;
}
/** Runtime wire/context fence. Unknown DTO fields are never rendered. */
export function validateOverview(
  x: unknown,
  expected: AuthSession,
): PersonalAccountOverviewDTO {
  if (
    !obj(x) ||
    x.schema_version !== "personal_account.overview/1" ||
    !date(x.server_now) ||
    !date(x.observed_at) ||
    !obj(x.context) ||
    !obj(x.session) ||
    !obj(x.access_origin) ||
    !obj(x.state) ||
    !obj(x.capabilities) ||
    !obj(x.diagnostics)
  )
    throw new Error("Некорректный ответ кабинета. Обновите вход.");
  const c = x.context,
    s = x.session,
    a = x.access_origin,
    p = x.capabilities;
  if (
    c.subject_id !== expected.subject_id ||
    c.account_id !== expected.account_id ||
    c.entitlement_version !== expected.entitlement_version ||
    c.account_type !== expected.account_type ||
    c.membership_role !== expected.membership_role ||
    c.plan !== expected.account_plan ||
    (expected.tenant_id && c.tenant_id !== expected.tenant_id) ||
    typeof c.tenant_id !== "string" ||
    !["owner", "member"].includes(c.membership_role) ||
    s.session_id !== expected.auth_session_id
  )
    throw new Error("Рабочий аккаунт изменился. Обновите вход.");
  if (
    !["personal", "demo"].includes(s.timing_kind) ||
    ![
      "issued_at",
      "last_seen_at",
      "idle_expires_at",
      "absolute_expires_at",
    ].every((k) => date(s[k])) ||
    (s.auth_time !== null && !date(s.auth_time)) ||
    ![
      "personal_trial",
      "personal_access_period",
      "campaign_demo",
      "standard",
    ].includes(a.origin) ||
    typeof a.source_label !== "string" ||
    [a.starts_at, a.ends_at].some((d) => d != null && !date(d)) ||
    typeof x.state.account_active !== "boolean" ||
    typeof x.state.can_operate !== "boolean" ||
    (x.state.reasons !== undefined && !strings(x.state.reasons))
  )
    throw new Error("Некорректные сроки кабинета.");
  const flags = [
    "can_run_baseline_models",
    "can_tune_models",
    "can_train_custom_models",
    "can_save_history",
    "can_use_api",
    "can_upload_own_data",
    "watermark_exports",
  ];
  if (
    flags.some((k) => typeof p[k] !== "boolean") ||
    (p.restricted_stage_ids !== undefined &&
      !strings(p.restricted_stage_ids)) ||
    (p.baseline_limits != null &&
      (!obj(p.baseline_limits) ||
        [
          "max_rows",
          "max_folds",
          "max_horizon",
          "max_seasonal_period",
          "max_models",
        ].some(
          (k) =>
            !Number.isSafeInteger(p.baseline_limits[k]) ||
            p.baseline_limits[k] < 0,
        ))) ||
    (x.diagnostics.errors !== undefined && !strings(x.diagnostics.errors))
  )
    throw new Error("Некорректные возможности кабинета.");
  if (
    !Array.isArray(x.resources) ||
    x.resources.length < 5 ||
    x.resources.length > 8 ||
    new Set(x.resources.map((r: any) => r?.metric)).size !==
      x.resources.length ||
    x.resources.some(
      (r: any) =>
        !obj(r) ||
        !metrics.includes(r.metric) ||
        r.unit !== metricSpecs[r.metric]?.[0] ||
        r.accounting !== metricSpecs[r.metric]?.[1] ||
        !["issued", "used", "available"].every((k) =>
          metricValue(r[k], r.metric === "compute_budget_cu"),
        ) ||
        (r.reserved != null &&
          !metricValue(r.reserved, r.metric === "compute_budget_cu")) ||
        (r.source_labels !== undefined && !strings(r.source_labels)) ||
        (r.expires_at != null && !date(r.expires_at)) ||
        (r.period != null && typeof r.period !== "string") ||
        (r.bottleneck != null &&
          (!obj(r.bottleneck) ||
            !["own", "shared"].includes(r.bottleneck.level))) ||
        (r.enforcement !== undefined &&
          !["server", "client_channel"].includes(r.enforcement)),
    )
  )
    throw new Error("Некорректная таблица ресурсов.");
  for (const name of metrics.slice(0, 5))
    if (!x.resources.some((r: any) => r.metric === name))
      throw new Error("Неполная таблица ресурсов.");
  if (x.demo != null) {
    const d = x.demo,
      t = d.personal_trial,
      g = d.campaign;
    if (
      !obj(d) ||
      Object.keys(d).some((k) => !["personal_trial", "campaign"].includes(k)) ||
      (t != null &&
        (!obj(t) ||
          Object.keys(t).some(
            (k) => !["state", "issued_at", "expires_at"].includes(k),
          ) ||
          !["active", "ended", "superseded"].includes(t.state) ||
          !date(t.issued_at) ||
          !date(t.expires_at) ||
          Date.parse(t.issued_at) >= Date.parse(t.expires_at))) ||
      (g != null &&
        (!obj(g) ||
          x.access_origin.origin !== "campaign_demo" ||
          Object.keys(g).some(
            (k) =>
              ![
                "issued_at",
                "expires_at",
                "campaign_starts_at",
                "campaign_ends_at",
                "retention_hours",
                "cleanup_not_before",
              ].includes(k),
          ) ||
          ![
            "issued_at",
            "expires_at",
            "campaign_starts_at",
            "campaign_ends_at",
            "cleanup_not_before",
          ].every((k) => date(g[k])) ||
          !Number.isSafeInteger(g.retention_hours) ||
          g.retention_hours < 1 ||
          g.retention_hours > 720 ||
          Date.parse(g.issued_at) >= Date.parse(g.expires_at) ||
          Date.parse(g.campaign_starts_at) >= Date.parse(g.campaign_ends_at) ||
          Date.parse(g.cleanup_not_before) < Date.parse(g.expires_at)))
    )
      throw new Error("Некорректная проекция демо-доступа.");
  }
  return x as PersonalAccountOverviewDTO;
}
export async function personalAccountOverview(
  expected: AuthSession,
  signal?: AbortSignal,
) {
  const r = await apiFetch("/api/v1/personal-account/overview", {
    credentials: "same-origin",
    cache: "no-store",
    redirect: "error",
    signal,
  });
  if (!r.ok) {
    let code = "source_unavailable";
    try {
      const data = await r.json();
      if (typeof data.detail?.code === "string") code = data.detail.code;
    } catch {}
    throw new AuthFailure(r.status, code);
  }
  return validateOverview(await r.json(), expected);
}
export function formatMetricValue(v: MetricValueDTO, unit: string): string {
  if (v.reason === "api_not_included") return "Не включён";
  if (v.reason === "current_dataset_unknown") return "Не измерено";
  if (v.state !== "finite")
    return (
      {
        unlimited: "Без ограничений",
        not_applicable: "Не применяется",
        not_configured: "Ресурс не настроен",
        unavailable: "Данные недоступны",
      } as const
    )[v.state];
  if (unit === "micro_cu") {
    const n = BigInt(v.value!),
      whole = n / BigInt(1000000),
      part = (n % BigInt(1000000))
        .toString()
        .padStart(6, "0")
        .replace(/0+$/, "");
    return whole.toString() + (part ? "," + part : "");
  }
  return String(v.value);
}
export function formatAvailable(row: MetricRowDTO) {
  const perDataset = row.metric === "dataset_rows",
    perFile = row.metric === "dataset_file_bytes";
  if (perDataset || perFile) {
    const v =
      row.available.state === "finite"
        ? row.available
        : row.available.reason === "per_dataset_limit" ||
            row.available.reason === "per_file_limit"
          ? row.issued
          : null;
    if (v?.state === "finite")
      return (
        "До " +
        formatMetricValue(v, row.unit) +
        (perDataset ? " в каждом датасете" : " байт на файл")
      );
  }
  return formatMetricValue(row.available, row.unit);
}
export function resourceName(row: MetricRowDTO) {
  return {
    compute_budget_cu: "Вычислительный бюджет, CU",
    researches: "Научные исследования",
    concurrent_computations: "Одновременные вычисления",
    dataset_rows: "Строк в датасете",
    dataset_file_bytes: "Размер файла датасета, байт",
    api_calls_month: "Вызовы публичного API за месяц",
    demo_requests: "Научные запросы демо",
    team_seats: "Места команды",
  }[row.metric];
}
export function remainingTime(
  deadline: string,
  server: number,
  anchor: number,
  now: number,
) {
  const seconds = Math.max(
    0,
    Math.ceil(
      (Date.parse(deadline) - server - Math.max(0, now - anchor)) / 1000,
    ),
  );
  return [
    Math.floor(seconds / 3600),
    Math.floor(seconds / 60) % 60,
    seconds % 60,
  ]
    .map((n) => String(n).padStart(2, "0"))
    .join(":");
}
export function accessFailure(error: unknown): string {
  if (error instanceof AuthFailure) return error.message;
  return "Данные кабинета временно недоступны. Повторите попытку.";
}

/** Full document navigation clears all in-memory analysis/UI caches. */
export function reloadAccountTab(tab: AccountTab) {
  const target = "/account#" + tab;
  // Assigning a fragment on /account is same-document navigation. Replace
  // the enum-only fragment first, then really discard all old analysis caches.
  if (window.location.pathname === "/account") {
    window.history.replaceState(null, "", target);
    window.location.reload();
  } else window.location.assign(target);
}
