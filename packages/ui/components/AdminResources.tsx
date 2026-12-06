"use client";
import { useEffect, useRef, useState } from "react";
import { commandKey } from "../lib/team";
import {
  cu,
  microCu,
  ResourceFailure,
  resourcesRequest,
  type ResourceAccount,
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
  const [accounts, setAccounts] = useState<ResourceAccount[]>([]);
  const [view, setView] = useState<ResourceView | null>(null);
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
  async function load(aid: string) {
    const v = await resourcesRequest<ResourceView>(
      "/accounts/" + encodeURIComponent(aid),
    );
    setView(v);
    setForm(formFor(v));
    return v;
  }
  async function lookup(self: boolean) {
    setBusy(true);
    setError("");
    setErrorRelogin(false);
    setSuccess("");
    setView(null);
    setForm(null);
    setAccounts([]);
    setLabel("");
    pending.current = null;
    try {
      const result = await resourcesRequest<{
        label: string;
        accounts: ResourceAccount[];
      }>("/lookup", self ? { self: true } : { email });
      setLabel(result.label);
      setAccounts(result.accounts);
      if (result.accounts.length === 1)
        await load(result.accounts[0].account_id);
      else if (!result.accounts.length) {
        setErrorRelogin(false);
        setError("У пользователя нет доступного аккаунта.");
      }
    } catch (e) {
      showError(e);
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    void lookup(true);
  }, []);
  async function select(aid: string) {
    setView(null);
    setForm(null);
    pending.current = null;
    setError("");
    setErrorRelogin(false);
    setSuccess("");
    if (!aid) return;
    setBusy(true);
    try {
      await load(aid);
    } catch (e) {
      showError(e);
    } finally {
      setBusy(false);
    }
  }
  async function apply() {
    if (!view || !form) return;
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
        concurrency: form.unlimitedConcurrency && view.can_unlimit
          ? null : integer(form.concurrency, 1, 32),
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
        const fresh = await load(view.account.account_id);
        if (fresh.account.entitlement_version < receipt.entitlement_version)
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
  const field = (key: keyof Form, title: string, min = 0, max = 1000000000, disabled = false) => (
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
  const feedback = <>
    {error && <div role="alert">
      {error}{" "}
      {errorRelogin && (
        <a href="/login?return_to=%2Fadmin%2Fresources">Подтвердить вход заново</a>
      )}
    </div>}
    {success && <p role="status">{success}</p>}
  </>;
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
            value={view?.account.account_id ?? ""}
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
      {!(view && form) && feedback}
      {!!accounts.length && (
        <button
          disabled={busy || (!view && accounts.length !== 1)}
          onClick={() =>
            void select(view?.account.account_id ?? accounts[0].account_id)
          }
        >
          Обновить состояние
        </button>
      )}
      {view && form && (
        <>
          <p>
            Аккаунт {view.account.account_id} ·{" "}
            {view.account.account_type.toUpperCase()} · {view.account.plan} ·{" "}
            {view.account.status}. Срок:{" "}
            {view.account.plan_expires_at ?? "без срока"}.
          </p>
          {view.account.account_type === "multi" && (
            <p>Ресурсы этого аккаунта общие для всех его участников.</p>
          )}
          {!view.can_allocate && (
            <p role="alert">
              Аккаунт или ресурсный доступ неактивен. Выдача ресурсов не
              продлевает срок доступа.
            </p>
          )}
          <fieldset disabled={busy || !view.can_allocate} className="space-y-3">
            <legend className="font-bold">Лимиты и начисления</legend>
            <p>
              Лимиты — итоговые значения, CU — дополнительное начисление. Пустое
              поле лимита возвращает тарифное значение; ограничения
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
                <button type="button" onClick={() => setForm({
                  ...form, rows: "", api: "", analysis: "", concurrency: "",
                  unlimitedConcurrency: true, credit: "0", expiry: "",
                })}>Все ресурсы без ограничений</button>
                <p>Внутренний аккаунт: без квот на строки, API, исследования и
                  число операций. Резервы незавершённых задач сохраняются.
                  Для сохранения укажите основание и примените ресурсы.</p>
              </div>
            )}
            <div className="grid gap-3 md:grid-cols-2">
              {field("rows", "Строк в датасете", 1)}
              {field("api", "API-запросов в месяц")}
              {field("analysis", "Всего исследований")}
              {field("concurrency", "Одновременных операций", 1, 32, form.unlimitedConcurrency)}
              {view.can_unlimit && <label>
                <input type="checkbox" checked={form.unlimitedConcurrency}
                  onChange={e => setForm({ ...form,
                    unlimitedConcurrency: e.target.checked,
                    concurrency: e.target.checked ? "" : String(view.concurrency ?? 2),
                  })} />{" "}Без ограничения числа операций
              </label>}
              <label>
                Добавить CU
                <input
                  aria-label="Добавить CU"
                  inputMode="decimal"
                  value={form.credit}
                  onChange={(e) => setForm({ ...form, credit: e.target.value })}
                  disabled={!view.wallet.enabled}
                  className="block w-full rounded border p-2"
                />
              </label>
              <label>
                Срок новых CU (необязательно)
                <input
                  aria-label="Срок новых CU"
                  type="datetime-local"
                  value={form.expiry}
                  onChange={(e) => setForm({ ...form, expiry: e.target.value })}
                  disabled={!view.wallet.enabled}
                  className="block w-full rounded border p-2"
                />
              </label>
            </div>
            {!view.wallet.enabled && (
              <p>
                Коммерческие CU этому аккаунту не требуются.
              </p>
            )}
            <label className="block">
              <input
                type="checkbox"
                checked={form.expand}
                onChange={(e) => setForm({ ...form, expand: e.target.checked })}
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
              {s.kind} · {s.status} · срок {s.ends_at ?? "без срока"}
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
