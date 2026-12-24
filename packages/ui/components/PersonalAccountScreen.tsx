"use client";
import {
  useEffect,
  useRef,
  useState,
  useCallback,
  type KeyboardEvent,
} from "react";
import { useAuth } from "../context/AuthContext";
import { AuthFailure, type AuthSession } from "../lib/authClient";
import {
  accountTab,
  ACCOUNT_TABS,
  personalAccountOverview,
  formatMetricValue,
  formatAvailable,
  resourceName,
  remainingTime,
  accessFailure,
  reloadAccountTab,
  type AccountTab,
} from "../lib/personalAccount";
import type { PersonalAccountOverviewDTO } from "../lib/access-contract.generated";
import { teamRequest } from "../lib/team";
import { AccountScreen } from "./AccountScreen";
import { DemoAccountPanel } from "./DemoAccountPanel";
import { PersonalAccountRuns } from "./PersonalAccountRuns";
const labels = {
  mono: "Личный кабинет",
  multi: "Командная работа",
  demo: "Демо-режим",
};
const headings = {
  mono: "MONO-доступ",
  multi: "MULTI-доступ",
  demo: "Демонстрационный доступ",
};
const stamp = (value: string) =>
  new Date(value).toLocaleString("ru-RU", { timeZone: "UTC" }) + " UTC";

export function PersonalAccountScreen() {
  const auth = useAuth();
  if (auth.status === "authenticated" && auth.session?.role === "admin")
    return <AccountScreen />;
  return (
    <UserAccount
      key={
        auth.session
          ? [
              auth.session.subject_id,
              auth.session.account_id,
              auth.session.auth_session_id,
              auth.session.entitlement_version,
            ].join(":")
          : auth.status
      }
    />
  );
}
function UserAccount() {
  const auth = useAuth(),
    [tab, setTab] = useState<AccountTab>("mono"),
    explicit = useRef(false),
    defaultTab = useRef<AccountTab>(
      auth.session?.account_type === "multi" ? "multi" : "mono",
    ),
    tabs = useRef<(HTMLButtonElement | null)[]>([]);
  useEffect(() => {
    const changed = () => {
      const value = accountTab(location.hash.slice(1));
      explicit.current = !!value;
      if (value) setTab(value);
      else setTab(defaultTab.current);
    };
    changed();
    window.addEventListener("hashchange", changed);
    window.addEventListener("popstate", changed);
    return () => {
      window.removeEventListener("hashchange", changed);
      window.removeEventListener("popstate", changed);
    };
  }, [auth.session?.account_type]);
  function choose(value: AccountTab) {
    explicit.current = true;
    setTab(value);
    if (location.hash !== "#" + value) history.pushState(null, "", "#" + value);
  }
  function keyboard(e: KeyboardEvent<HTMLButtonElement>, i: number) {
    let next = i;
    if (e.key === "ArrowRight") next = (i + 1) % 3;
    else if (e.key === "ArrowLeft") next = (i + 2) % 3;
    else if (e.key === "Home") next = 0;
    else if (e.key === "End") next = 2;
    else return;
    e.preventDefault();
    choose(ACCOUNT_TABS[next]);
    tabs.current[next]?.focus();
  }
  const [logoutError, setLogoutError] = useState("");
  return (
    <section className="mx-auto min-w-0 max-w-5xl space-y-5 p-4 text-neutral-900 sm:p-6">
      <div className="max-w-full overflow-x-auto pb-2">
        <div
          role="tablist"
          aria-label="Режим доступа"
          className="inline-grid w-max grid-flow-col auto-cols-fr gap-2"
        >
          {ACCOUNT_TABS.map((value, i) => (
            <button
              key={value}
              ref={(el) => {
                tabs.current[i] = el;
              }}
              role="tab"
              type="button"
              id={"pa-tab-" + value}
              aria-selected={value === tab}
              aria-controls="pa-panel"
              tabIndex={value === tab ? 0 : -1}
              onClick={() => choose(value)}
              onKeyDown={(e) => keyboard(e, i)}
              className={
                "h-9 whitespace-nowrap rounded-full px-4 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 " +
                (value === tab
                  ? "bg-brand text-white"
                  : "bg-neutral-100 text-neutral-700 hover:bg-neutral-200")
              }
            >
              {labels[value]}
            </button>
          ))}
        </div>
      </div>
      <div
        role="tabpanel"
        id="pa-panel"
        aria-labelledby={"pa-tab-" + tab}
        tabIndex={0}
        className="min-w-0 space-y-5"
      >
        <h1 className="break-words text-xl font-semibold sm:text-2xl">
          {headings[tab]}
        </h1>
        {auth.status === "loading" ? (
          <p role="status">Проверяем личный вход…</p>
        ) : auth.status === "unavailable" ? (
          <>
            <p role="alert">
              {auth.failure
                ? new AuthFailure(auth.failure.status, auth.failure.code)
                    .message
                : "Сервис авторизации недоступен. Повторите попытку позже."}
            </p>
            <button
              className="underline"
              onClick={() => void auth.refresh().catch(() => {})}
            >
              Повторить
            </button>
          </>
        ) : auth.status === "anonymous" ? (
          <>
            <p>
              {tab === "mono"
                ? "Личные ресурсы и сроки доступа доступны после входа."
                : tab === "multi"
                  ? "Войдите, чтобы выбрать доступную команду или принять приглашение."
                  : "Откройте страницу демо для выбора демонстрационного доступа."}
            </p>
            <a
              className="underline"
              href="/login?return_to=%2Faccount"
              target="_top"
            >
              Войти
            </a>
            {tab === "demo" && (
              <DemoAccountPanel
                snapshot={null}
                onPersonal={() => choose("mono")}
              />
            )}
          </>
        ) : (
          auth.session && (
            <AccountContent
              key={auth.session.account_id}
              session={auth.session}
              tab={tab}
              onSelectTab={choose}
              onDefault={(value) => {
                defaultTab.current = value;
                if (!explicit.current) setTab(value);
              }}
            />
          )
        )}
      </div>
      {auth.status === "authenticated" && (
        <footer className="space-y-2 border-t border-neutral-200 pt-4 text-sm">
          <a
            href="/login?return_to=%2Faccount"
            target="_top"
            className="mr-4 underline"
          >
            Вход и безопасность
          </a>
          <button
            className="underline"
            onClick={() => {
              setLogoutError("");
              void auth.logout().catch((e) => setLogoutError(accessFailure(e)));
            }}
          >
            Выйти
          </button>
          {logoutError && <p role="alert">{logoutError}</p>}
        </footer>
      )}
    </section>
  );
}
function AccountContent({
  session,
  tab,
  onDefault,
  onSelectTab,
}: {
  session: AuthSession;
  tab: AccountTab;
  onDefault: (value: AccountTab) => void;
  onSelectTab: (value: AccountTab) => void;
}) {
  const auth = useAuth();
  const [data, setData] = useState<{
      value: PersonalAccountOverviewDTO;
      anchor: number;
    } | null>(null),
    [error, setError] = useState(""),
    [loading, setLoading] = useState(true),
    [mode, setMode] = useState<AccountTab | null>(null);
  const generation = useRef(0),
    pending = useRef<{
      controller: AbortController;
      work: Promise<void>;
    } | null>(null),
    defaultRef = useRef(onDefault);
  defaultRef.current = onDefault;
  const read = useCallback(
    (force = false): Promise<void> => {
      if (pending.current && !force) return pending.current.work;
      if (pending.current) pending.current.controller.abort();
      const seq = ++generation.current,
        controller = new AbortController();
      setData(null);
      setError("");
      setLoading(true);
      const work = personalAccountOverview(session, controller.signal)
        .then((value) => {
          if (seq !== generation.current) return;
          const current =
            value.access_origin.origin === "campaign_demo"
              ? "demo"
              : value.context.account_type;
          setData({ value, anchor: performance.now() });
          setMode(current);
          defaultRef.current(current);
        })
        .catch((e) => {
          if (seq === generation.current) {
            setError(accessFailure(e));
            if (e instanceof AuthFailure && [401, 403].includes(e.status))
              setMode(null);
          }
        })
        .finally(() => {
          if (seq === generation.current) {
            pending.current = null;
            setLoading(false);
          }
        });
      pending.current = { controller, work };
      return work;
    },
    [
      session.subject_id,
      session.account_id,
      session.auth_session_id,
      session.entitlement_version,
    ],
  );
  useEffect(() => {
    void read();
    const focus = () => {
      if (document.visibilityState !== "hidden") void read();
    };
    window.addEventListener("focus", focus);
    return () => {
      generation.current++;
      pending.current?.controller.abort();
      pending.current = null;
      window.removeEventListener("focus", focus);
    };
  }, [read]);
  async function changed() {
    const current = await auth.refresh();
    if (
      current &&
      current.subject_id === session.subject_id &&
      current.account_id === session.account_id &&
      current.auth_session_id === session.auth_session_id &&
      current.entitlement_version === session.entitlement_version
    )
      await read(true);
  }
  return (
    <>
      <button
        type="button"
        className="rounded border border-neutral-300 px-3 py-2 text-sm"
        disabled={loading}
        onClick={() => void read()}
      >
        Обновить ресурсы
      </button>
      {loading && <p role="status">Читаем ресурсы аккаунта…</p>}
      {error && <p role="alert">{error}</p>}
      {data &&
        !loading &&
        !error &&
        (tab === "demo" ? (
          <DemoAccountPanel
            snapshot={data.value}
            onPersonal={() => onSelectTab("mono")}
          >
            <ResourceOverview snapshot={data.value} anchor={data.anchor} />
          </DemoAccountPanel>
        ) : tab !== mode ? (
          mode === "demo" ? (
            <section className="space-y-2">
              <p>
                Для личного или командного аккаунта требуется личный вход.
                Доступ участника кампании не становится командным аккаунтом.
              </p>
              <a
                className="underline"
                href="/login?return_to=%2Faccount"
                target="_top"
              >
                Выполнить личный вход
              </a>
            </section>
          ) : (
            <AccountChoices key={tab} tab={tab} session={session} />
          )
        ) : (
          <>
            <p>{data.value.access_origin.source_label}</p>
            <p className="text-sm">
              Тариф: {data.value.context.plan}. Роль:{" "}
              {data.value.context.membership_role === "owner"
                ? "владелец"
                : "участник"}
              . Доступ: {data.value.state.can_operate ? "активен" : "ограничен"}
              .
            </p>
            {mode === "multi" && (
              <p>
                Ресурсы общие для выбранной команды. Личные ресурсы участников с
                бюджетом команды не суммируются.
              </p>
            )}
            {mode === "multi" &&
              data.value.context.membership_role === "member" && (
                <p>
                  При нехватке ресурсов обратитесь к владельцу команды.
                  Финансовые действия доступны в пределах его прав и условий
                  доступа.
                </p>
              )}
            <p className="text-sm text-neutral-600">
              Обновлено на сервере: {stamp(data.value.observed_at)}
            </p>
            <ResourceOverview snapshot={data.value} anchor={data.anchor} />
            <details className="text-sm">
              <summary>Данные для поддержки</summary>
              <p className="break-all">
                Account: {data.value.context.account_id}; версия:{" "}
                {data.value.context.entitlement_version}
              </p>
            </details>
          </>
        ))}
      {data && !loading && !error && tab === mode && (
        <PersonalAccountRuns session={session} snapshot={data.value} />
      )}
      {mode && mode !== "demo" && tab === mode && (
        <div key={session.account_id + ":controls"} className="space-y-4">
          <OtherAccounts tab={tab} session={session} />
          <ExistingActions mode={mode} onChanged={changed} />
        </div>
      )}
    </>
  );
}
function OtherAccounts({
  tab,
  session,
}: {
  tab: AccountTab;
  session: AuthSession;
}) {
  const [open, setOpen] = useState(false);
  return (
    <details
      onToggle={(e) => setOpen(e.currentTarget.open)}
      className="rounded border border-neutral-200 p-3"
    >
      <summary className="cursor-pointer font-medium">
        Другие аккаунты этого режима
      </summary>
      {open && <AccountChoices key={tab} tab={tab} session={session} />}
    </details>
  );
}
function ExistingActions({
  mode,
  onChanged,
}: {
  mode: AccountTab;
  onChanged: () => Promise<void>;
}) {
  const [open, setOpen] = useState(false);
  return (
    <details
      onToggle={(e) => setOpen(e.currentTarget.open)}
      className="rounded border border-neutral-200 p-3"
    >
      <summary className="cursor-pointer font-medium">
        {mode === "multi"
          ? "Управление командой"
          : "Управление аккаунтом и приглашениями"}
      </summary>
      {open && <AccountScreen presentation="actions" onChanged={onChanged} />}
    </details>
  );
}
export function ResourceOverview({
  snapshot,
  anchor,
}: {
  snapshot: PersonalAccountOverviewDTO;
  anchor: number;
}) {
  const [now, setNow] = useState(() => performance.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(performance.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  const s = snapshot.session,
    c = snapshot.capabilities,
    server = Date.parse(snapshot.server_now);
  const clocks = [
    ["До завершения окна бездействия", s.idle_expires_at],
    ["До абсолютного завершения сессии", s.absolute_expires_at],
  ];
  return (
    <>
      <div
        className="max-w-full overflow-x-auto rounded border border-neutral-200"
        tabIndex={0}
        role="region"
        aria-label="Прокрутка таблицы ресурсов"
      >
        <table
          aria-label="Ресурсы аккаунта"
          className="w-full min-w-[640px] border-collapse text-left text-sm"
        >
          <thead className="bg-neutral-100">
            <tr>
              {[
                "Ресурс (лимит)",
                "Выдано",
                "Использовано",
                "Доступно",
                "Источник",
              ].map((h) => (
                <th
                  key={h}
                  scope="col"
                  className="border-b border-neutral-200 p-3"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {snapshot.resources.map((r) => (
              <tr key={r.metric}>
                <th
                  scope="row"
                  className="border-b border-neutral-200 p-3 font-medium"
                >
                  {resourceName(r)}
                  {r.period && (
                    <small className="block font-normal">
                      Период: {r.period}
                    </small>
                  )}
                </th>
                <td className="border-b border-neutral-200 p-3">
                  {formatMetricValue(r.issued, r.unit)}
                </td>
                <td className="border-b border-neutral-200 p-3">
                  {formatMetricValue(r.used, r.unit)}
                </td>
                <td className="border-b border-neutral-200 p-3">
                  {formatAvailable(r)}
                  {r.bottleneck?.level === "shared" && (
                    <small className="block">Ограничено общим ресурсом</small>
                  )}
                </td>
                <td className="border-b border-neutral-200 p-3">
                  {r.source_labels?.join(", ") || "Источник не указан"}
                  {r.enforcement === "client_channel" && (
                    <small className="block">Ограничение канала загрузки</small>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <section className="space-y-2">
        <h2 className="text-lg font-semibold">В резерве и ограничения</h2>
        {snapshot.resources
          .filter((r) => r.reserved || r.expires_at)
          .map((r) => (
            <p key={r.metric}>
              {resourceName(r)}:{" "}
              {r.reserved && (
                <>в резерве {formatMetricValue(r.reserved, r.unit)}. </>
              )}
              {r.expires_at && <>Ближайшее сгорание: {stamp(r.expires_at)}.</>}
            </p>
          ))}
        <p className="text-sm text-neutral-600">
          Доступный остаток учитывает общие ограничения. Удержания не
          освобождаются при закрытии страницы. Остаток не гарантирует допуск
          конкретного вычисления.
        </p>
      </section>
      <section className="space-y-2">
        <h2 className="text-lg font-semibold">Сроки доступа и сессии</h2>
        <p>
          Период доступа:{" "}
          {snapshot.access_origin.starts_at
            ? stamp(snapshot.access_origin.starts_at)
            : "начало не указано"}{" "}
          —{" "}
          {snapshot.access_origin.ends_at
            ? stamp(snapshot.access_origin.ends_at)
            : "окончание не указано"}
          .
        </p>
        {clocks.map(([label, deadline]) => (
          <p key={label}>
            {label}:{" "}
            <time dateTime={deadline}>
              {remainingTime(deadline, server, anchor, now)}
            </time>{" "}
            ({stamp(deadline)})
          </p>
        ))}
        <p className="text-sm text-neutral-600">
          Сроки рассчитаны по времени сервера. Обратный отсчёт не продлевает
          сессию. Продолжение исследования проверяется сервером отдельно.
        </p>
      </section>
      <section className="space-y-2">
        <h2 className="text-lg font-semibold">Возможности</h2>
        <dl className="grid gap-2 sm:grid-cols-2">
          {(
            [
              ["Базовые модели", c.can_run_baseline_models],
              ["Настройка моделей", c.can_tune_models],
              ["Собственные модели", c.can_train_custom_models],
              ["Сохранение истории", c.can_save_history],
              ["Публичный API", c.can_use_api],
              ["Загрузка своих данных", c.can_upload_own_data],
              ["Водяной знак экспорта", c.watermark_exports],
            ] as const
          ).map(([label, enabled]) => (
            <div key={label}>
              <dt className="inline">{label}: </dt>
              <dd className="inline">{enabled ? "Да" : "Нет"}</dd>
            </div>
          ))}
        </dl>
        {c.baseline_limits && (
          <p>
            Базовые модели: до {c.baseline_limits.max_rows} строк,{" "}
            {c.baseline_limits.max_folds} разбиений, горизонт{" "}
            {c.baseline_limits.max_horizon}, сезонный период{" "}
            {c.baseline_limits.max_seasonal_period}, моделей{" "}
            {c.baseline_limits.max_models}.
          </p>
        )}
        {!!c.restricted_stage_ids?.length && (
          <details>
            <summary>Ограниченные этапы</summary>
            <p>{c.restricted_stage_ids.join(", ")}</p>
          </details>
        )}
      </section>
    </>
  );
}
function AccountChoices({
  tab,
  session,
}: {
  tab: AccountTab;
  session: AuthSession;
}) {
  const auth = useAuth(),
    [choices, setChoices] = useState<
      { account_id: string; account_type: string; plan: string }[]
    >([]),
    [error, setError] = useState(""),
    [pending, setPending] = useState<string | null>(null),
    [busy, setBusy] = useState(false),
    [uncertain, setUncertain] = useState(false),
    [listLoading, setListLoading] = useState(tab !== "demo"),
    lock = useRef(false);
  useEffect(() => {
    if (tab === "demo") return;
    let live = true;
    void teamRequest()
      .then((value) => {
        if (live)
          setChoices(
            value.accounts.filter(
              (a: any) =>
                a.account_id !== session.account_id &&
                a.account_type === tab &&
                a.plan !== "demo",
            ),
          );
      })
      .catch((e) => {
        if (live) setError(accessFailure(e));
      })
      .finally(() => {
        if (live) setListLoading(false);
      });
    return () => {
      live = false;
    };
  }, [session.account_id, tab]);
  async function select() {
    if (lock.current || !pending) return;
    lock.current = true;
    setBusy(true);
    setError("");
    try {
      await teamRequest("/" + encodeURIComponent(pending) + "/select", {});
      const current = await auth.refresh();
      if (!current || current.account_id !== pending)
        throw new Error("context changed");
      reloadAccountTab(tab);
    } catch {
      setUncertain(true);
      setError(
        "Не удалось подтвердить переключение. Обновите вход, прежде чем повторять действие.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="space-y-3">
      <p>
        Для этого раздела выберите подходящий рабочий аккаунт. Ресурсы разных
        аккаунтов не суммируются.
      </p>
      {error && <p role="alert">{error}</p>}
      {tab === "demo" ? (
        <a className="underline" href="/demo" target="_top">
          Открыть демо
        </a>
      ) : listLoading ? (
        <p role="status">Читаем доступные аккаунты…</p>
      ) : error && !uncertain ? null : choices.length ? (
        choices.map((c) => (
          <button
            key={c.account_id}
            className="mr-2 rounded border border-neutral-300 p-2"
            disabled={busy || uncertain}
            onClick={() => setPending(c.account_id)}
          >
            Выбрать для работы · {c.plan} · {c.account_id.slice(0, 8)}
          </button>
        ))
      ) : (
        <p>
          Подходящий аккаунт не найден. Личный аккаунт не создаётся
          автоматически.
        </p>
      )}
      {pending && !uncertain && (
        <div
          role="group"
          aria-label="Подтверждение смены аккаунта"
          className="space-y-2 rounded border border-neutral-300 p-3"
        >
          <p>
            Рабочий аккаунт изменится. Открытое исследование останется в прежнем
            аккаунте, а его данные будут убраны из текущего интерфейса.
          </p>
          <button
            className="mr-3 underline"
            disabled={busy}
            onClick={() => void select()}
          >
            Подтвердить выбор
          </button>
          <button
            className="underline"
            disabled={busy}
            onClick={() => setPending(null)}
          >
            Отмена
          </button>
        </div>
      )}
      {uncertain && (
        <a href={"/account#" + tab} className="underline">
          Обновить вход и состояние
        </a>
      )}
    </section>
  );
}
