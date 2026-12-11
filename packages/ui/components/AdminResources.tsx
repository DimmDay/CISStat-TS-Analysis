"use client";
import { useEffect, useRef, useState } from "react";
import { PersonalProfileEditor } from "./PersonalProfileEditor";
import { AccountLifecycleControls } from "./AccountLifecycleControls";
import { AccountDiagnostics } from "./AccountDiagnostics";
import { commandKey } from "../lib/team";
import {
  cu,
  diagnosticTime,
  type DiagnosticsResponseDTO,
  microCu,
  ResourceFailure,
  resourcesRequest,
  type ResourceView,
} from "../lib/adminResources";
type Form = {
  rows: string;
  api: string;
  analysis: string;
  concurrency: string;
  unlimitedConcurrency: boolean;
  credit: string;
  expiry: string;
  reason: string;
  expand: boolean;
};
function formFor(v: ResourceView): Form {
  const value = (
    key: "max_dataset_rows" | "max_api_calls_per_month" | "max_analyses_total",
    metric: string,
  ) => {
    const limits = [
      v.limits[key],
      v.effective_limits[key],
      ...v.budgets
        .filter(
          (b) =>
            b.own &&
            b.metric === metric &&
            b.limit_units !== null &&
            (metric !== "api" || b.period === v.api_period),
        )
        .map((b) => Number(b.limit_units)),
    ].filter((n): n is number => n !== null);
    return limits.length ? String(Math.min(...limits)) : "";
  };
  return {
    rows: value("max_dataset_rows", "rows"),
    api: value("max_api_calls_per_month", "api"),
    analysis: value("max_analyses_total", "analysis"),
    concurrency: v.concurrency === null ? "" : String(v.concurrency),
    unlimitedConcurrency: v.concurrency === null,
    credit: "0",
    expiry: "",
    reason: "",
    expand: false,
  };
}
export function AdminResources() {
  const [email, setEmail] = useState("");
  const [label, setLabel] = useState("");
  const [accounts, setAccounts] = useState<DiagnosticsResponseDTO["accounts"]>(
    [],
  );
  const [view, setView] = useState<ResourceView | null>(null);
  const [diagnosis, setDiagnosis] =
    useState<DiagnosticsResponseDTO["report"]>(null);
  const [diagnosticIdentity, setDiagnosticIdentity] = useState<
    DiagnosticsResponseDTO["identity"] | null
  >(null);
  const [selectedId, setSelectedId] = useState("");
  const generation = useRef(0);
  const target = useRef<{ self: true } | { email: string }>({ self: true });
  const allocationRef = useRef<HTMLFieldSetElement>(null);
  const [form, setForm] = useState<Form | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [errorRelogin, setErrorRelogin] = useState(false);
  const [success, setSuccess] = useState("");
  const pending = useRef<{ signature: string; key: string } | null>(null);
  const showError = (e: unknown) => {
    setError(
      e instanceof Error ? e.message : "Управление ресурсами недоступно.",
    );
    setErrorRelogin(e instanceof ResourceFailure && e.relogin);
  };
  async function load(aid?: string, ticket = ++generation.current) {
    const result = await resourcesRequest<DiagnosticsResponseDTO>(
      "/diagnostics",
      {
        ...target.current,
        ...(aid ? { account_id: aid } : {}),
      },
    );
    if (ticket !== generation.current) return null;
    if (
      result.schema_version !== "arp.diagnostics/1" ||
      !Array.isArray(result.accounts) ||
      (result.report &&
        (typeof result.report.allocation_eligible !== "boolean" ||
          typeof result.report.has_resource_view !== "boolean"))
    ) {
      throw new ResourceFailure(
        "diagnostics_protocol",
        "Не удалось прочитать диагностику. Обновите страницу или повторите запрос позже.",
      );
    }
    setSelectedId(result.selected_account_id ?? "");
    setLabel(result.label);
    setAccounts(result.accounts);
    setDiagnosticIdentity(result.identity);
    setDiagnosis(result.report);
    if (!result.accounts.length)
      setError("У пользователя нет привязанных аккаунтов.");
    if (result.truncated)
      setError("Показаны первые 100 аккаунтов; список неполный.");
    if (!result.selected_account_id || !result.report?.has_resource_view) {
      setView(null);
      setForm(null);
      return null;
    }
    const v = await resourcesRequest<ResourceView>(
      "/accounts/" + encodeURIComponent(result.selected_account_id),
    );
    if (ticket !== generation.current) return null;
    if (v.account.account_id !== result.selected_account_id)
      throw new ResourceFailure(
        "diagnostics_protocol",
        "Ответ относится к другому аккаунту. Обновите состояние.",
      );
    setView(v);
    setForm(formFor(v));
    return v;
  }
  async function lookup(self: boolean) {
    const ticket = ++generation.current;
    setBusy(true);
    setError("");
    setErrorRelogin(false);
    setSuccess("");
    setView(null);
    setForm(null);
    setDiagnosis(null);
    setDiagnosticIdentity(null);
    setAccounts([]);
    setLabel("");
    setSelectedId("");
    pending.current = null;
    target.current = self ? { self: true } : { email };
    try {
      await load(undefined, ticket);
    } catch (e) {
      if (ticket === generation.current) showError(e);
    } finally {
      if (ticket === generation.current) setBusy(false);
    }
  }
  useEffect(() => {
    void lookup(true);
  }, []);
  async function select(aid: string) {
    const ticket = ++generation.current;
    setSelectedId(aid);
    setView(null);
    setForm(null);
    setDiagnosis(null);
    setDiagnosticIdentity(null);
    pending.current = null;
    setError("");
    setErrorRelogin(false);
    setSuccess("");
    if (!aid) {
      setBusy(false);
      return;
    }
    setBusy(true);
    try {
      await load(aid, ticket);
    } catch (e) {
      if (ticket === generation.current) showError(e);
    } finally {
      if (ticket === generation.current) setBusy(false);
    }
  }
  async function apply() {
    if (!view || !form) return;
    const ticket = ++generation.current;
    setError("");
    setErrorRelogin(false);
    setSuccess("");
    setBusy(true);
    try {
      const integer = (
        s: string,
        min: number,
        max: number,
        nullable = false,
      ) => {
        if (nullable && !s.trim()) return null;
        if (!/^\d+$/.test(s) || Number(s) < min || Number(s) > max)
          throw new Error(
            "Проверьте целые неотрицательные лимиты; число параллельных операций — от 1 до 32.",
          );
        return Number(s);
      };
      if (!form.reason.trim()) throw new Error("Укажите основание изменения.");
      const body = {
        expected_version: view.account.entitlement_version,
        api_period: view.api_period,
        limits: {
          max_dataset_rows: integer(form.rows, 1, 1000000000, true),
          max_api_calls_per_month: integer(form.api, 0, 1000000000, true),
          max_analyses_total: integer(form.analysis, 0, 1000000000, true),
        },
        concurrency:
          form.unlimitedConcurrency && view.can_unlimit
            ? null
            : integer(form.concurrency, 1, 32),
        credit_micro_cu: microCu(form.credit),
        credit_expires_at: form.expiry
          ? new Date(form.expiry).toISOString()
          : null,
        reason: form.reason.trim(),
        expand_parent_budgets: form.expand,
      };
      const signature = JSON.stringify([view.account.account_id, body]);
      if (pending.current?.signature !== signature)
        pending.current = { signature, key: commandKey() };
      const receipt = await resourcesRequest<{ entitlement_version: number }>(
        "/accounts/" +
          encodeURIComponent(view.account.account_id) +
          "/allocations",
        { ...body, idempotency_key: pending.current.key },
      );
      pending.current = null;
      setForm({ ...form, credit: "0", expiry: "" });
      try {
        const fresh = await load(view.account.account_id, ticket);
        if (
          !fresh ||
          fresh.account.entitlement_version < receipt.entitlement_version
        )
          throw new Error("stale resource projection");
        setSuccess("Изменения сохранены.");
      } catch {
        setErrorRelogin(false);
        setError(
          "Изменения сохранены, но состояние не обновилось. Нажмите «Обновить состояние» перед следующей выдачей.",
        );
        setView(null);
        setForm(null);
      }
    } catch (e) {
      showError(e);
    } finally {
      setBusy(false);
    }
  }
  const field = (
    key: keyof Form,
    title: string,
    min = 0,
    max = 1000000000,
    disabled = false,
  ) => (
    <label className="block" key={key}>
      {title}
      <input
        aria-label={title}
        className="block w-full rounded border p-2"
        type="number"
        min={min}
        max={max}
        step="1"
        disabled={disabled}
        value={String(form?.[key] ?? "")}
        onChange={(e) =>
          setForm((f) => (f ? { ...f, [key]: e.target.value } : f))
        }
      />
    </label>
  );
  const feedback = (
    <>
      {error && (
        <div role="alert">
          {error}{" "}
          {errorRelogin && (
            <a href="/login?return_to=%2Fadmin%2Fresources">
              Подтвердить вход заново
            </a>
          )}
        </div>
      )}
      {success && <p role="status">{success}</p>}
    </>
  );
  return (
    <section
      className="mx-auto max-w-5xl space-y-5 p-6"
      aria-label="Ресурсы исследований"
    >
      <h1 className="text-xl font-bold">Ресурсы исследований</h1>
      <p>
        Индивидуальные квоты аккаунта для собственных исследований и
        исследований пользователей. Для изменений требуется свежий личный вход
        администратора с MFA.
      </p>
      <div className="flex flex-wrap items-end gap-3">
        <button disabled={busy} onClick={() => void lookup(true)}>
          Мой аккаунт
        </button>
        <label>
          Email пользователя
          <input
            aria-label="Email пользователя"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="block rounded border p-2"
          />
        </label>
        <button
          disabled={busy || !email.trim()}
          onClick={() => void lookup(false)}
        >
          Найти пользователя
        </button>
      </div>
      {label && <p>{label}</p>}
      {accounts.length > 1 && (
        <label>
          Аккаунт
          <select
            aria-label="Аккаунт"
            value={selectedId}
            disabled={busy}
            onChange={(e) => void select(e.target.value)}
          >
            <option value="">Выберите аккаунт</option>
            {accounts.map((a) => (
              <option key={a.account_id} value={a.account_id}>
                {a.account_type.toUpperCase()} · {a.plan} · {a.account_id}
              </option>
            ))}
          </select>
        </label>
      )}
      {(!(view && form) || diagnosis?.access_period) && feedback}
      {!!accounts.length && (
        <button
          disabled={busy || !selectedId}
          onClick={() => void select(selectedId)}
        >
          Обновить состояние
        </button>
      )}
      {accounts
        .filter((a) => a.account_id === selectedId)
        .map((a) => (
          <div key={a.account_id}>
            <p>
              Аккаунт {a.account_id} · {a.account_type.toUpperCase()} · {a.plan}{" "}
              · {a.status}. Срок: {diagnosticTime(a.plan_expires_at)}.
            </p>
            {a.account_type === "multi" && (
              <p>Ресурсы этого аккаунта общие для всех его участников.</p>
            )}
          </div>
        ))}
      {diagnosis &&
        diagnosticIdentity &&
        diagnosticIdentity.subject_version &&
        "email" in target.current &&
        accounts
          .filter((a) => a.account_id === selectedId)
          .map((a) => (
            <AccountLifecycleControls
              key={`${a.account_id}:${a.entitlement_version}:${diagnosticIdentity.subject_id}:${diagnosticIdentity.subject_version}`}
              account={a}
              identity={diagnosticIdentity}
              disabled={busy}
              walletLocked={diagnosis.wallet.status === "locked"}
              onCommitted={() => select(a.account_id)}
              onBusy={setBusy}
            />
          ))}
      {diagnosis &&
        diagnosticIdentity &&
        "email" in target.current &&
        accounts
          .filter((a) => a.account_id === selectedId)
          .map((a) => (
            <PersonalProfileEditor
              key={`profile:${generation.current}:${a.account_id}:${a.entitlement_version}:${diagnosticIdentity.subject_id}:${diagnosticIdentity.subject_version}`}
              account={a}
              identity={diagnosticIdentity}
              disabled={busy}
              onBusy={setBusy}
              onCommitted={async () => {
                await select(a.account_id);
                setSuccess("Новый период выдан.");
              }}
            />
          ))}
      {diagnosis && (
        <AccountDiagnostics
          report={diagnosis}
          profileAvailable={
            "email" in target.current &&
            diagnosticIdentity?.kind === "person" &&
            diagnosticIdentity.status === "active" &&
            accounts.some(
              (a) =>
                a.account_id === selectedId &&
                a.membership_status === "active" &&
                a.status !== "closed" &&
                ["starter", "professional", "enterprise"].includes(a.plan),
            )
          }
          onAdjustQuotas={
            view && form
              ? () =>
                  allocationRef.current
                    ?.querySelector<HTMLInputElement>("input:not(:disabled)")
                    ?.focus()
              : undefined
          }
        />
      )}
      {view && form && (
        <>
          {!diagnosis?.access_period && (
            <fieldset
              ref={allocationRef}
              disabled={
                busy || !view.can_allocate || !diagnosis?.allocation_eligible
              }
              className="space-y-3"
            >
              <legend className="font-bold">Лимиты и начисления</legend>
              <p>
                Лимиты — итоговые значения, CU — дополнительное начисление.
                Пустое поле лимита возвращает тарифное значение; ограничения
                персонального гранта сохраняются. Изменение не обнуляет расход и
                резерв.
              </p>
              {!view.managed && (
                <p>
                  Для обычного аккаунта учёт числа исследований начинается с
                  первой выдачи индивидуальных квот. Исторические исследования
                  задним числом не списываются.
                </p>
              )}
              {view.can_unlimit && (
                <div className="space-y-2">
                  <button
                    type="button"
                    onClick={() =>
                      setForm({
                        ...form,
                        rows: "",
                        api: "",
                        analysis: "",
                        concurrency: "",
                        unlimitedConcurrency: true,
                        credit: "0",
                        expiry: "",
                      })
                    }
                  >
                    Все ресурсы без ограничений
                  </button>
                  <p>
                    Внутренний аккаунт: без квот на строки, API, исследования и
                    число операций. Резервы незавершённых задач сохраняются. Для
                    сохранения укажите основание и примените ресурсы.
                  </p>
                </div>
              )}
              <div className="grid gap-3 md:grid-cols-2">
                {field("rows", "Строк в датасете", 1)}
                {field("api", "API-запросов в месяц")}
                {field("analysis", "Всего исследований")}
                {field(
                  "concurrency",
                  "Одновременных операций",
                  1,
                  32,
                  form.unlimitedConcurrency,
                )}
                {view.can_unlimit && (
                  <label>
                    <input
                      type="checkbox"
                      checked={form.unlimitedConcurrency}
                      onChange={(e) =>
                        setForm({
                          ...form,
                          unlimitedConcurrency: e.target.checked,
                          concurrency: e.target.checked
                            ? ""
                            : String(view.concurrency ?? 2),
                        })
                      }
                    />{" "}
                    Без ограничения числа операций
                  </label>
                )}
                <label>
                  Добавить CU
                  <input
                    aria-label="Добавить CU"
                    inputMode="decimal"
                    value={form.credit}
                    onChange={(e) =>
                      setForm({ ...form, credit: e.target.value })
                    }
                    disabled={
                      !view.wallet.enabled ||
                      diagnosis?.wallet.status === "locked"
                    }
                    className="block w-full rounded border p-2"
                  />
                </label>
                <label>
                  Срок новых CU (необязательно; местное время браузера)
                  <input
                    aria-label="Срок новых CU"
                    type="datetime-local"
                    value={form.expiry}
                    onChange={(e) =>
                      setForm({ ...form, expiry: e.target.value })
                    }
                    disabled={
                      !view.wallet.enabled ||
                      diagnosis?.wallet.status === "locked"
                    }
                    className="block w-full rounded border p-2"
                  />
                </label>
              </div>
              {!view.wallet.enabled && (
                <p>Коммерческие CU этому аккаунту не требуются.</p>
              )}
              <label className="block">
                <input
                  type="checkbox"
                  checked={form.expand}
                  onChange={(e) =>
                    setForm({ ...form, expand: e.target.checked })
                  }
                />{" "}
                Разрешить минимально необходимое увеличение вышестоящих бюджетов
              </label>
              <label className="block">
                Основание изменения
                <input
                  aria-label="Основание изменения"
                  maxLength={256}
                  value={form.reason}
                  onChange={(e) => setForm({ ...form, reason: e.target.value })}
                  className="block w-full rounded border p-2"
                />
              </label>
              <button onClick={() => void apply()} aria-busy={busy}>
                {busy ? "Применение ресурсов…" : "Применить ресурсы"}
              </button>
              {feedback}
            </fieldset>
          )}
          <p>
            Кошелёк: {view.wallet.status}; доступно{" "}
            {cu(view.wallet.available_micro_cu)} CU; в резерве{" "}
            {cu(view.wallet.reserved_micro_cu)} CU.
          </p>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <caption>Действующие бюджеты и расход</caption>
              <thead>
                <tr>
                  {[
                    "Уровень",
                    "Ресурс",
                    "Период",
                    "Лимит",
                    "Использовано",
                    "Резерв",
                    "Доступно",
                  ].map((h) => (
                    <th key={h}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {view.budgets.map((b) => (
                  <tr key={[b.scope_id, b.metric, b.period].join(":")}>
                    <td>
                      {b.scope_kind} · {b.scope_id}
                    </td>
                    <td>{b.metric === "cu" ? "CU" : b.metric}</td>
                    <td>{b.period}</td>
                    {[b.limit_units, b.spent, b.reserved, b.available].map(
                      (n, i) => (
                        <td key={i}>
                          {n === null
                            ? "без ограничения"
                            : b.metric === "cu"
                              ? cu(n)
                              : n}
                        </td>
                      ),
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {view.scopes.map((s) => (
            <p key={s.scope_id}>
              {s.kind} · {s.status} · срок {diagnosticTime(s.ends_at)}
            </p>
          ))}
          {view.jobs.length > 0 && (
            <div>
              <h2>Незавершённые операции</h2>
              {view.jobs.map((j) => (
                <p key={j.worker_id}>
                  {j.kind} · {j.state} · {j.external_id}
                  {j.state === "uncertain" &&
                    ". Остановка исполнителя ещё не подтверждена; резерв сохраняется."}
                </p>
              ))}
            </div>
          )}
        </>
      )}
    </section>
  );
}
