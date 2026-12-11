import { microCu } from "./adminResources";
import type {
  PersonalPolicyDTO,
  ProfileContextResponseDTO,
  IssueAccessRequestDTO,
} from "./access-contract.generated";
export type ProfileContext = ProfileContextResponseDTO;
export type PolicyInputs = {
  plan: string;
  rows: string;
  api: string;
  analyses: string;
  concurrency: string;
};
export type PeriodInputs = {
  ends: string;
  analyses: string;
  api: string;
  concurrency: string;
  envelopeCu: string;
  credit: string;
  reason: string;
  shared: boolean;
  multi: boolean;
};
export function safeVersion(n: number, zero = false): number {
  if (!Number.isSafeInteger(n) || n < (zero ? 0 : 1))
    throw new Error(
      "Версия не представима точно. Обновите состояние; команда не отправлена.",
    );
  return n;
}
function integer(s: string, min = 0, max = 1_000_000_000): number {
  if (
    !/^\d+$/.test(s) ||
    !Number.isSafeInteger(Number(s)) ||
    Number(s) < min ||
    Number(s) > max
  )
    throw new Error("Укажите целые лимиты в допустимых границах.");
  return Number(s);
}
export function policyFromInputs(f: PolicyInputs): PersonalPolicyDTO {
  if (!["starter", "professional", "enterprise"].includes(f.plan))
    throw new Error("Выберите персональный тариф.");
  const nullable = (s: string, min = 0) =>
    s.trim() === "" ? null : integer(s, min);
  return {
    plan: f.plan as PersonalPolicyDTO["plan"],
    limits: {
      max_dataset_rows: nullable(f.rows, 1),
      max_api_calls_per_month: nullable(f.api),
      max_analyses_total: nullable(f.analyses),
    },
    concurrency: integer(f.concurrency, 1, 32),
  };
}
export function policyInputs(p: PersonalPolicyDTO): PolicyInputs {
  return {
    plan: p.plan,
    rows:
      p.limits.max_dataset_rows === null
        ? ""
        : String(p.limits.max_dataset_rows),
    api:
      p.limits.max_api_calls_per_month === null
        ? ""
        : String(p.limits.max_api_calls_per_month),
    analyses:
      p.limits.max_analyses_total === null
        ? ""
        : String(p.limits.max_analyses_total),
    concurrency: String(p.concurrency),
  };
}
export function profileSignature(p: PersonalPolicyDTO): string {
  return JSON.stringify([
    p.plan,
    p.limits.max_dataset_rows,
    p.limits.max_api_calls_per_month,
    p.limits.max_analyses_total,
    p.concurrency,
  ]);
}
export function utcEnd(s: string): string {
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(s))
    throw new Error("Укажите конечное время периода в UTC.");
  const date = new Date(s + ":00Z");
  if (!Number.isFinite(date.getTime()) || date.toISOString().slice(0, 16) !== s)
    throw new Error("Проверьте время UTC.");
  return date.toISOString();
}
export function baseCommand(c: ProfileContext, reason: string, multi: boolean) {
  if (!reason.trim() || reason.trim().length > 256)
    throw new Error("Укажите основание до 256 символов.");
  if (c.account.account_type === "multi" && !multi)
    throw new Error("Подтвердите последствия для всех участников MULTI.");
  return {
    contract_version: "arp.personal_access/1" as const,
    account_id: c.account.account_id,
    subject_id: c.identity.subject_id,
    expected_account_version: safeVersion(c.account.entitlement_version),
    expected_subject_version: safeVersion(c.identity.subject_version),
    expected_account_type: c.account.account_type,
    acknowledge_multi_account_id:
      c.account.account_type === "multi" ? c.account.account_id : null,
    reason: reason.trim(),
  };
}
export function issueFromInputs(
  c: ProfileContext,
  f: PeriodInputs,
  key: string,
): IssueAccessRequestDTO {
  if (!c.runtime_enabled || !c.prepared_policy || !c.source)
    throw new Error(
      "Нужны подготовленный профиль, включённый runtime и одобренный источник.",
    );
  if (!f.shared) throw new Error("Подтвердите общий источник ресурсов.");
  // The committed head/Account versions must remain exactly readable too.
  safeVersion(c.account.entitlement_version + 1);
  safeVersion((c.access_period?.access_version ?? 0) + 1);
  const ends = utcEnd(f.ends),
    start = new Date(c.observed_at),
    end = new Date(ends);
  if (!(start < end) || end.getTime() - start.getTime() > 366 * 86400000)
    throw new Error(
      "Период должен закончиться в течение 366 дней после серверного времени.",
    );
  const months: string[] = [];
  const cursor = new Date(
    Date.UTC(start.getUTCFullYear(), start.getUTCMonth(), 1),
  );
  while (cursor < end) {
    months.push(cursor.toISOString().slice(0, 7));
    cursor.setUTCMonth(cursor.getUTCMonth() + 1);
  }
  const required = [
    ["analysis", "lifetime"],
    ["cu", "lifetime"],
    ["concurrency", "lifetime"],
    ...months.map((p) => ["api", p]),
  ];
  const budgets = required.map(([metric, period]) => {
    const b = c.source!.budgets.find(
      (b) => b.metric === metric && b.period === period,
    );
    if (!b || b.limit_units === null)
      throw new Error(
        "Нет конечного бюджета источника для каждого UTC-месяца. Обновите источник.",
      );
    return {
      metric: b.metric,
      period: b.period,
      version: safeVersion(b.version),
    };
  });
  const envelope = {
    analyses: integer(f.analyses),
    api_calls_per_month: integer(f.api),
    concurrency: integer(f.concurrency, 1, 32),
    cu_micro: microCu(f.envelopeCu),
  };
  const credit = { micro_cu: microCu(f.credit) };
  if (credit.micro_cu > envelope.cu_micro)
    throw new Error("Дополнительное начисление CU превышает бюджет периода.");
  return {
    ...baseCommand(c, f.reason, f.multi),
    operation: "issue_access",
    idempotency_key: key,
    expected_profile_version: safeVersion(c.prepared_profile_version),
    expected_access_version: safeVersion(
      c.access_period?.access_version ?? 0,
      true,
    ),
    expected_current_period_id: c.access_period?.period_id ?? null,
    start_mode: "immediate",
    ends_at: ends,
    envelope,
    credit,
    acknowledge_shared_funding: true,
    funding: {
      scope_id: c.source.scope_id,
      expected_version: safeVersion(c.source.version),
      budgets,
    },
  };
}
