import { apiFetch } from "./browserTransport";
import { AuthFailure, type AuthSession } from "./authClient";
import type { PersonalAccountRunsDTO } from "./access-contract.generated";
import { STAGE_DEFS } from "./stages";

export const RUN_STATUSES = {
  active: "В работе",
  paused: "Приостановлено",
  completed: "Завершено",
  abandoned: "Оставлено",
} as const;
import { runId } from "./researchRunId";
export { runId } from "./researchRunId";
const obj = (x: any) => x && typeof x === "object" && !Array.isArray(x);
const date = (x: any) =>
  typeof x === "string" && Number.isFinite(Date.parse(x));
export const runReasons: Record<string, string> = {
  history_not_included: "История не входит в текущие возможности доступа.",
  run_completed: "Исследование завершено. Доступен только просмотр.",
  source_missing:
    "Исходник отсутствует. Загрузите файл заново на странице загрузки; это создаст обычное новое исследование.",
  source_state_unknown:
    "Доступность исходника неизвестна. Обновите список для проверки.",
  session_pointer_unknown: "Рабочая сессия этого исследования не подтверждена.",
  source_unavailable: "Источник временно недоступен.",
  account_expired: "Срок доступа завершён. Требуется продление.",
  demo_expired: "Демо-доступ завершён.",
};
export function validateRuns(
  x: any,
  expected: AuthSession,
  status: string | null,
): PersonalAccountRunsDTO {
  if (
    !obj(x) ||
    x.schema_version !== "personal_account.runs/1" ||
    !date(x.observed_at) ||
    !date(x.server_now) ||
    x.account_id !== expected.account_id ||
    typeof x.tenant_id !== "string" ||
    (expected.tenant_id && x.tenant_id !== expected.tenant_id) ||
    !["saved_history", "current_session_only"].includes(x.history_mode) ||
    !obj(x.filters) ||
    (x.filters.status ?? null) !== status ||
    !Array.isArray(x.rows) ||
    x.rows.length > 50 ||
    (x.next_cursor != null &&
      (typeof x.next_cursor !== "string" ||
        !x.next_cursor ||
        x.next_cursor.length > 512)) ||
    (x.next_cursor && !x.rows.length)
  )
    throw new Error("Некорректный список или изменившийся аккаунт.");
  const ids = new Set();
  for (const row of x.rows) {
    // Old/unknown identifiers stay visible but never become URL path segments.
    if (
      !obj(row) ||
      typeof row.run_id !== "string" ||
      row.run_id.length > 128 ||
      ids.has(row.run_id) ||
      typeof row.dataset_name !== "string" ||
      row.dataset_name.length > 4096 ||
      (row.target_column != null && typeof row.target_column !== "string") ||
      !Object.prototype.hasOwnProperty.call(RUN_STATUSES, row.status) ||
      !date(row.created_at) ||
      !date(row.last_active_at) ||
      (status && row.status !== status) ||
      ![
        undefined,
        "unknown",
        "session_pointer",
        "raw_available",
        "source_missing",
      ].includes(row.working_data) ||
      !Array.isArray(row.availability) ||
      row.availability.length > 4 ||
      new Set(row.availability.map((a: any) => a?.action)).size !==
        row.availability.length ||
      row.availability.some(
        (a: any) =>
          !obj(a) ||
          !["open", "resume", "restore", "view"].includes(a.action) ||
          !["allowed", "blocked", "unknown"].includes(a.state) ||
          !Array.isArray(a.reasons) ||
          a.reasons.some((r: any) => typeof r !== "string"),
      )
    )
      throw new Error("Некорректная строка исследования.");
    ids.add(row.run_id);
  }
  return x;
}
async function read(path: string, signal?: AbortSignal) {
  const response = await apiFetch(path, {
    credentials: "same-origin",
    cache: "no-store",
    redirect: "error",
    signal,
  });
  if (!response.ok)
    throw new AuthFailure(response.status, "source_unavailable");
  return response.json();
}
export async function personalAccountRuns(
  session: AuthSession,
  query: { status: string | null; cursor: string | null; limit: number },
  signal?: AbortSignal,
) {
  const q = new URLSearchParams({ limit: String(query.limit) });
  if (query.status) q.set("status", query.status);
  if (query.cursor) q.set("cursor", query.cursor);
  return validateRuns(
    await read("/api/v1/personal-account/runs?" + q, signal),
    session,
    query.status,
  );
}
export async function workingRun(signal?: AbortSignal) {
  const [trace, current] = await Promise.all([
    read("/api/v1/progress/trace", signal),
    read("/api/v1/session/current", signal),
  ]);
  if (
    !obj(trace) ||
    !obj(current) ||
    (trace.run_id != null && !runId(trace.run_id)) ||
    typeof current.has_active_dataset !== "boolean" ||
    (trace.context_id &&
      current.context_id &&
      trace.context_id !== current.context_id)
  )
    throw new Error("Рабочий контекст изменился. Обновите состояние.");
  return {
    run_id: trace.run_id ?? null,
    has_dataset: current.has_active_dataset && !!current.dataset,
    last_active_stage:
      typeof current.last_active_stage === "string"
        ? current.last_active_stage
        : null,
    context_id: current.context_id ?? null,
    data_revision: current.data_revision ?? null,
  };
}
export async function resumePersonalRun(id: string) {
  if (!runId(id)) throw new Error("Некорректный ID исследования");
  const response = await apiFetch(`/api/v1/progress/runs/${id}/resume`, {
    method: "POST",
    cache: "no-store",
  });
  if (!response.ok)
    throw Object.assign(
      new Error(`Продолжение недоступно (${response.status})`),
      { status: response.status },
    );
  const result = await response.json();
  if (result.run_id !== id || result.status !== "active")
    throw new Error("Исход команды неизвестен");
  return result;
}
export interface RunHistory {
  run_id: string;
  status: keyof typeof RUN_STATUSES;
  context_id: string | null;
  data_revision: number | null;
  events_total: number | null;
  events: {type: string; stage: string | null; ts: string | null}[];
  checkpoints: {label: string; created_at: string | null}[];
}
export async function readRunHistory(id: string, signal?: AbortSignal): Promise<RunHistory> {
  if (!runId(id)) throw new Error("Некорректный ID исследования");
  const x = await read(`/api/v1/progress/runs/${id}?limit=50`, signal);
  if (
    !obj(x) ||
    x.run_id !== id ||
    !Object.prototype.hasOwnProperty.call(RUN_STATUSES, x.status) ||
    !Array.isArray(x.events) ||
    x.events.length > 50
  )
    throw new Error("Некорректная история исследования");
  // Deliberate safe projection: no raw payload, session IDs or fingerprints.
  return {
    run_id: id,
    status: x.status,
    context_id: typeof x.context_id === "string" ? x.context_id : null,
    data_revision: Number.isSafeInteger(x.data_revision)
      ? x.data_revision
      : null,
    events_total: Number.isSafeInteger(x.events_total) && x.events_total >= 0 ? x.events_total : null,
    events: x.events.map((e: any) => ({
      type: typeof e.type === "string" ? e.type : "Неизвестное событие",
      stage: typeof e.stage === "string" ? e.stage : null,
      ts: date(e.ts) ? e.ts : null,
    })),
    checkpoints: Array.isArray(x.checkpoints)
      ? x.checkpoints.map((c: any) => ({
          label: typeof c.label === "string" ? c.label : "Без названия",
          created_at: date(c.created_at) ? c.created_at : null,
        }))
      : [],
  };
}
export function researchDestination(
  stage: string | null,
  restricted: readonly string[],
) {
  return (
    STAGE_DEFS.find((s) => s.key === stage && !restricted.includes(s.key))
      ?.href ?? "/upload"
  );
}
export function navigateResearch(
  stage: string | null,
  restricted: readonly string[],
) {
  window.location.assign(researchDestination(stage, restricted));
}

/** All commands use the first-party CSRF transport. Uncertain writes are never replayed. */
export async function researchWorkspaceCommand(id: string, command: "save" | "continue" | "delete") {
  if (!runId(id)) throw new Error("Некорректный ID исследования");
  const suffix = command === "save" ? "/workspace" : command === "continue" ? "/workspace/restore" : "";
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 30000);
  try {
    const response = await apiFetch(`/api/v1/progress/runs/${id}${suffix}`, {
      method: command === "delete" ? "DELETE" : "POST", cache: "no-store", signal: controller.signal,
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw Object.assign(new Error(typeof result.detail === "string" ? result.detail : `Действие недоступно (${response.status})`), { status: response.status });
    if (result.run_id !== id || (command === "delete" ? result.deleted !== true : result.mode !== "workspace"))
      throw new Error("Исход команды неизвестен");
    return result;
  } finally { clearTimeout(timer); }
}
