"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { useAuth } from "../context/AuthContext";
import type { AuthSession } from "../lib/authClient";
import { accessFailure, personalAccountOverview } from "../lib/personalAccount";
import type { PersonalAccountOverviewDTO } from "../lib/access-contract.generated";
import { ResourceOverview } from "./PersonalAccountScreen";
import { PersonalAccountRuns } from "./PersonalAccountRuns";

/** Navigation admission only. Every API still verifies the named session,
 * MFA, current Account/tenant and object permissions on the server. */
export function AdminResearchScreen() {
  const auth = useAuth();
  if (auth.status === "loading") return <p role="status">Проверяем личный вход…</p>;
  if (auth.status === "unavailable") return (
    <section className="space-y-3 p-6">
      <p role="alert">Проверка сессии недоступна.</p>
      <button onClick={() => void auth.refresh().catch(() => {})}>Повторить проверку входа</button>
    </section>
  );
  if (auth.status !== "authenticated" || auth.session?.role !== "admin") return (
    <section className="space-y-3 p-6">
      <p role="alert">Раздел доступен после личного входа администратора.</p>
      <a href="/login?return_to=%2Fadmin%2Fresearch">Войти как администратор</a>
    </section>
  );
  const s = auth.session;
  return <AdminResearchAccount
    key={[s.subject_id,s.account_id,s.tenant_id,s.auth_session_id,s.entitlement_version,s.account_type,s.account_plan,s.membership_role].join(":")}
    session={s}
  />;
}

function AdminResearchAccount({ session }: {session: AuthSession}) {
  const [data,setData] = useState<{value:PersonalAccountOverviewDTO;anchor:number}|null>(null);
  const [loading,setLoading] = useState(true), [error,setError] = useState("");
  const generation = useRef(0);
  const liveSession = useRef(session);
  liveSession.current = session;
  const pending = useRef<{controller:AbortController;work:Promise<void>}|null>(null);
  const read = useCallback((force=false):Promise<void> => {
    if (pending.current && !force) return pending.current.work;
    pending.current?.controller.abort();
    const seq=++generation.current, controller=new AbortController();
    setLoading(true); setError("");
    const work=personalAccountOverview(liveSession.current,controller.signal)
      .then(value => {
        if(seq===generation.current) setData({value,anchor:performance.now()});
      })
      .catch(e => { if(seq===generation.current) {setData(null);setError(accessFailure(e));} })
      .finally(() => {
        if(seq===generation.current) {pending.current=null;setLoading(false);}
      });
    pending.current={controller,work};
    return work;
  },[]);
  useEffect(() => {
    void read();
    const focus=() => {if(document.visibilityState!=="hidden") void read();};
    window.addEventListener("focus",focus);
    return () => {
      generation.current++;pending.current?.controller.abort();pending.current=null;
      window.removeEventListener("focus",focus);
    };
  },[read]);
  return (
    <section className="mx-auto min-w-0 max-w-5xl space-y-5 p-4 text-neutral-900 sm:p-6">
      <header className="space-y-2">
        <a className="underline" href="/admin">Администрирование</a>
        <h1 className="text-xl font-semibold sm:text-2xl">Исследования админа</h1>
        <p>Ресурсы и исследования текущего рабочего аккаунта, включая исследования его участников.</p>
        <p className="break-all text-sm">Рабочий аккаунт: {session.account_id}.</p>
        <nav className="flex flex-wrap gap-4 text-sm" aria-label="Действия исследователя">
          <a className="underline" href="/upload">Новое исследование</a>
          <a className="underline" href="/account">Аккаунт и команда</a>
          <a className="underline" href="/login?return_to=%2Fadmin%2Fresearch" target="_top">Вход и безопасность</a>
        </nav>
      </header>
      <button className="rounded border border-brand px-3 py-2 text-sm text-brand disabled:opacity-50"
        disabled={loading} onClick={() => void read(true)}>Обновить данные</button>
      {loading && <p role="status">{data ? "Обновляем состояние аккаунта…" : "Читаем состояние аккаунта…"}</p>}
      {error && <div className="space-y-2">
        <p role="alert">{error}</p>
        <button className="underline" onClick={() => void read(true)}>Повторить</button>
      </div>}
      {data && !error && <>
        <p>{data.value.access_origin.source_label}</p>
        <p className="text-sm">Тариф: {data.value.context.plan}. Роль: администратор;
          {data.value.context.membership_role==="owner"?" владелец аккаунта":" участник аккаунта"}.
          Доступ: {data.value.state.can_operate?"активен":"ограничен"}.</p>
        <p className="text-sm text-neutral-600">Обновлено на сервере: {new Date(data.value.observed_at).toLocaleString("ru-RU",{timeZone:"UTC"})} UTC</p>
        <ResourceOverview snapshot={data.value} anchor={data.anchor} />
        <PersonalAccountRuns session={session} snapshot={data.value} />
      </>}
    </section>
  );
}
