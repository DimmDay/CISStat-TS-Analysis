"use client";
import { useEffect, useRef, useState } from "react";
import {
  resourcesRequest,
  ResourceFailure,
  cu,
  diagnosticTime,
  type ResourceAccount,
} from "../lib/adminResources";
import { commandKey } from "../lib/team";
import {
  PLAN_DEFINITIONS,
  type EditPolicyRequestDTO,
  type IssueAccessRequestDTO,
  type PersonalAccessReceiptDTO,
  type TransitionPlanDTO,
} from "../lib/access-contract.generated";
import {
  baseCommand,
  issueFromInputs,
  policyFromInputs,
  policyInputs,
  profileSignature,
  safeVersion,
  type PolicyInputs,
  type PeriodInputs,
  type ProfileContext,
} from "../lib/personalProfile";
type Identity = {
  subject_id: string;
  subject_version: number;
  kind: string;
  status: string;
};
type Command = EditPolicyRequestDTO | IssueAccessRequestDTO;
type Proof = { plan: TransitionPlanDTO; command: IssueAccessRequestDTO };
const emptyPeriod: PeriodInputs = {
  ends: "",
  analyses: "",
  api: "",
  concurrency: "1",
  envelopeCu: "0",
  credit: "0",
  reason: "",
  shared: false,
  multi: false,
};

export function PersonalProfileEditor({
  account,
  identity,
  disabled = false,
  onCommitted,
  onBusy,
}: {
  account: ResourceAccount & { membership_status?: string };
  identity: Identity;
  disabled?: boolean;
  onCommitted: () => void | Promise<void>;
  onBusy: (busy: boolean) => void;
}) {
  const [context, setContext] = useState<ProfileContext | null>(null);
  const [policy, setPolicy] = useState<PolicyInputs | null>(null);
  const [period, setPeriod] = useState<PeriodInputs>(emptyPeriod);
  const [sourceId, setSourceId] = useState("");
  const [sourceLookup, setSourceLookup] = useState("");
  const [proof, setProof] = useState<Proof | null>(null);
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState<Command | null>(null);
  const pendingRef = useRef<Command | null>(null);
  const [error, setError] = useState("");
  const [relogin, setRelogin] = useState(false);
  const [notice, setNotice] = useState("");
  const alive = useRef(true),
    generation = useRef(0),
    working = useRef(false);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      ++generation.current;
    };
  }, []);
  const supported =
    ["starter", "professional", "enterprise"].includes(account.plan) &&
    account.status !== "closed" &&
    identity.kind === "person" &&
    identity.status === "active" &&
    account.membership_status === "active";
  const blocked = busy || disabled || pending !== null;
  let dirty = true;
  try {
    dirty =
      !context?.prepared_policy ||
      !policy ||
      profileSignature(policyFromInputs(policy)) !==
        profileSignature(context.prepared_policy);
  } catch {}
  const invalidate = () => {
    setProof(null);
    setConfirm(false);
    setNotice("");
  };
  const problem = (e: unknown) => {
    setError(e instanceof Error ? e.message : "Профиль недоступен.");
    setRelogin(e instanceof ResourceFailure && e.relogin);
  };
  const start = () => {
    working.current = true;
    setBusy(true);
    onBusy(true);
    setError("");
    setRelogin(false);
  };
  const finish = () => {
    working.current = false;
    if (alive.current) {
      setBusy(false);
      onBusy(false);
    }
  };
  async function read(source: string, resetPolicy: boolean) {
    const ticket = ++generation.current;
    const c = await resourcesRequest<ProfileContext>("/access-context", {
      account_id: account.account_id,
      subject_id: identity.subject_id,
      ...(source ? { funding_scope_id: source } : {}),
    });
    if (!alive.current || ticket !== generation.current) return null;
    if (
      c.schema_version !== "arp.profile-context/1" ||
      c.account.account_id !== account.account_id ||
      c.identity.subject_id !== identity.subject_id ||
      (source && c.source?.scope_id !== source) ||
      (!source && c.source !== null)
    )
      throw new Error(
        "Ответ относится к другому профилю или источнику. Обновите состояние.",
      );
    safeVersion(c.account.entitlement_version);
    safeVersion(c.identity.subject_version);
    safeVersion(c.prepared_profile_version, true);
    safeVersion(c.access_period?.access_version ?? 0, true);
    if (c.source) {
      safeVersion(c.source.version);
      c.source.budgets.forEach((b) => safeVersion(b.version));
    }
    setContext(c);
    if (resetPolicy) setPolicy(policyInputs(c.initial_policy));
    return c;
  }
  async function load(source = "", resetPolicy = true) {
    if (working.current || pendingRef.current) return;
    invalidate();
    start();
    // An unsuccessful refresh must never leave the old context usable.
    setContext(null);
    try {
      const c = await read(source, resetPolicy);
      if (c) setSourceId(source);
    } catch (e) {
      if (alive.current) {
        setSourceId("");
        problem(e);
      }
    } finally {
      finish();
    }
  }
  async function send(command: Command) {
    if (working.current) return;
    pendingRef.current = command;
    setPending(command);
    start();
    let received = false;
    try {
      const receipt = await resourcesRequest<PersonalAccessReceiptDTO>(
        "/lifecycle",
        command,
      );
      if (!alive.current) return;
      if (
        receipt.account_id !== command.account_id ||
        receipt.operation !== command.operation ||
        !receipt.command_id ||
        !Number.isSafeInteger(receipt.entitlement_version) ||
        !Number.isSafeInteger(receipt.profile_version) ||
        receipt.profile_version !==
          (command.operation === "edit_policy"
            ? command.expected_profile_version + 1
            : command.expected_profile_version) ||
        (command.operation === "issue_access"
          ? !receipt.resource_period_issued ||
            !receipt.period_id ||
            !Number.isSafeInteger(receipt.access_version) ||
            receipt.access_version !== command.expected_access_version + 1 ||
            receipt.credited_micro_cu !== String(command.credit.micro_cu) ||
            new Date(receipt.ends_at ?? "").getTime() !==
              new Date(command.ends_at).getTime()
          : receipt.resource_period_issued || receipt.credited_micro_cu !== "0")
      )
        throw new Error(
          "Ответ сервера не подтверждает точную команду. Повторите ту же команду для получения подтверждения.",
        );
      received = true;
      pendingRef.current = null;
      setPending(null);
      setProof(null);
      setConfirm(false);
      setContext(null);
      const c = await read(sourceId, true);
      if (!c) return;
      if (command.operation === "issue_access") {
        if (
          !c.access_period ||
          c.access_period.access_version < receipt.access_version ||
          c.account.entitlement_version < receipt.entitlement_version
        )
          throw new Error("Получена устаревшая проекция периода.");
        setPeriod(emptyPeriod);
        setNotice("Новый период выдан; состояние перечитано.");
        await onCommitted();
      } else {
        if (c.prepared_profile_version < receipt.profile_version)
          throw new Error("Получена устаревшая проекция профиля.");
        setNotice(
          "Подготовленный профиль сохранён. Действующий доступ ещё не изменён.",
        );
      }
    } catch (e) {
      if (!alive.current) return;
      // A definite domain refusal has no committed effect. An unknown outcome
      // freezes all inputs: retry ONLY the identical body/key, without preview.
      if (received) {
        setContext(null);
        setSourceId("");
        setNotice(
          command.operation === "issue_access"
            ? "Период выдан по подтверждению сервера, но состояние не обновилось. Перечитайте профиль перед новой командой."
            : "Профиль сохранён по подтверждению сервера, но состояние не обновилось. Перечитайте профиль.",
        );
      } else if (
        e instanceof ResourceFailure &&
        e.status >= 400 &&
        e.status < 500
      ) {
        pendingRef.current = null;
        setPending(null);
        invalidate();
      }
      problem(e);
    } finally {
      finish();
    }
  }
  async function save() {
    if (blocked || !context || !policy) return;
    try {
      safeVersion(context.prepared_profile_version + 1);
      const body: EditPolicyRequestDTO = {
        ...baseCommand(context, period.reason, period.multi),
        operation: "edit_policy",
        expected_profile_version: safeVersion(
          context.prepared_profile_version,
          true,
        ),
        policy: policyFromInputs(policy),
        idempotency_key: commandKey(),
      };
      invalidate();
      await send(body);
    } catch (e) {
      problem(e);
    }
  }
  async function preview() {
    if (blocked || dirty || !context || account.status !== "active") return;
    invalidate();
    start();
    try {
      const command = issueFromInputs(context, period, commandKey());
      const p = await resourcesRequest<TransitionPlanDTO>(
        "/access-preview",
        command,
      );
      if (!alive.current) return;
      if (
        p.contract_version !== "arp.personal_access/1" ||
        p.runtime_effect !== "none" ||
        p.account_id !== command.account_id ||
        p.profile_version !== command.expected_profile_version ||
        p.funding_scope_id !== command.funding.scope_id ||
        p.replaces_period_id !== command.expected_current_period_id ||
        p.account_type !== command.expected_account_type ||
        new Date(p.ends_at).getTime() !== new Date(command.ends_at).getTime() ||
        p.issue_promotional_micro_cu !== command.credit.micro_cu ||
        ![
          p.remaining_analyses,
          p.current_month_api_available,
          p.concurrency_available,
          p.wallet_available_after_credit_micro_cu,
        ].every((n) => Number.isSafeInteger(n) && n >= 0)
      )
        throw new Error(
          "Предпросмотр не подтверждает выбранную команду или точность чисел. Обновите состояние.",
        );
      setProof({ plan: p, command });
    } catch (e) {
      if (alive.current) problem(e);
    } finally {
      finish();
    }
  }
  const changePolicy = (key: keyof PolicyInputs, value: string) => {
    invalidate();
    setPolicy((p) => (p ? { ...p, [key]: value } : p));
  };
  const changePeriod = (key: keyof PeriodInputs, value: string | boolean) => {
    invalidate();
    setPeriod((p) => ({ ...p, [key]: value }));
  };
  const input = (key: keyof PeriodInputs, label: string, type = "text") => (
    <label className="block" key={key}>
      {label}
      <input
        className="block w-full rounded border p-2"
        aria-label={label}
        type={type}
        value={String(period[key])}
        onChange={(e) => changePeriod(key, e.target.value)}
        maxLength={key === "reason" ? 256 : undefined}
      />
    </label>
  );
  const caps =
    policy && ["starter", "professional", "enterprise"].includes(policy.plan)
      ? PLAN_DEFINITIONS[
          policy.plan as "starter" | "professional" | "enterprise"
        ]
      : null;
  return (
    <section
      aria-label="Индивидуальный профиль"
      className="space-y-3 rounded border p-4"
    >
      <h2 className="font-bold">Индивидуальный профиль</h2>
      <p>
        Только подготовка политики не меняет действующий доступ. Выдача нового
        периода выполняется отдельно, после предпросмотра; старый расход, trial
        и удержания сохраняются.
      </p>
      {!supported ? (
        <p>
          Настройка недоступна для закрытого аккаунта, отозванного участия,
          служебной или неактивной личности и специальных планов.
        </p>
      ) : (
        <>
          <button
            type="button"
            disabled={blocked}
            onClick={() => void load(sourceId)}
          >
            Загрузить индивидуальный профиль
          </button>
          {context && policy && (
            <>
              <p>
                Снимок: {diagnosticTime(context.observed_at)}. Подготовленная
                версия: {context.prepared_profile_version}; действующая:{" "}
                {context.access_period?.profile_version ??
                  "нет административного периода"}
                .
              </p>
              {context.active_policy && (
                <p>
                  Действующий план: {context.active_policy.plan}. Новая
                  подготовленная политика действует только после явной выдачи
                  периода.
                </p>
              )}
              <fieldset disabled={blocked} className="space-y-3">
                <legend>Политика выбранного аккаунта</legend>
                <label className="block">
                  План профиля
                  <select
                    aria-label="План профиля"
                    value={policy.plan}
                    onChange={(e) => changePolicy("plan", e.target.value)}
                  >
                    {["starter", "professional", "enterprise"].map((p) => (
                      <option key={p}>{p}</option>
                    ))}
                  </select>
                </label>
                <p>
                  Пустые лимиты наследуют тариф; 0 — явный нулевой лимит. Число
                  исследований — итог за всю историю аккаунта.
                </p>
                {(
                  [
                    ["rows", "Строк профиля", 1, 1e9],
                    ["api", "API в месяц профиля", 0, 1e9],
                    ["analyses", "Всего исследований профиля", 0, 1e9],
                    ["concurrency", "Параллельность профиля", 1, 32],
                  ] as const
                ).map(([k, label, min, max]) => (
                  <label key={k} className="block">
                    {label}
                    <input
                      aria-label={label}
                      className="block w-full rounded border p-2"
                      type="number"
                      min={min}
                      max={max}
                      step="1"
                      value={policy[k]}
                      onChange={(e) => changePolicy(k, e.target.value)}
                    />
                  </label>
                ))}
                {caps && (
                  <p>
                    Возможности выбранного тарифа: baseline{" "}
                    {caps.canRunBaselineModels ? "да" : "нет"}; tuning{" "}
                    {caps.canTuneModels ? "да" : "нет"}; custom-модели{" "}
                    {caps.canTrainCustomModels ? "да" : "нет"}; API{" "}
                    {caps.canUseApi ? "да" : "нет"}. Права администратора этим
                    не выдаются.
                  </p>
                )}
                {caps && (
                  <p>
                    Наследуемые лимиты тарифа: строки{" "}
                    {caps.maxDatasetRows ?? "без ограничения"}, API/UTC-месяц{" "}
                    {caps.maxApiCallsPerMonth ?? "без ограничения"}, всего
                    исследований {caps.maxAnalysesTotal ?? "без ограничения"}.
                    Конечный бюджет периода и остаток источника проверяются
                    отдельно.
                  </p>
                )}
                {input("reason", "Основание профиля и периода")}
                {account.account_type === "multi" && (
                  <label className="block">
                    <input
                      type="checkbox"
                      checked={period.multi}
                      onChange={(e) => changePeriod("multi", e.target.checked)}
                    />
                    Подтверждаю последствия для всех участников MULTI{" "}
                    {account.account_id}.
                  </label>
                )}
                <button
                  type="button"
                  disabled={
                    !period.reason.trim() ||
                    (account.account_type === "multi" && !period.multi)
                  }
                  onClick={() => void save()}
                >
                  Сохранить подготовленный профиль
                </button>
              </fieldset>
              <fieldset disabled={blocked} className="space-y-3">
                <legend>Новый период и ресурсы</legend>
                {!context.runtime_enabled && (
                  <p>
                    Ресурсный runtime не включён эксплуатацией. Можно
                    подготовить политику.
                  </p>
                )}
                {account.status !== "active" && (
                  <p>Перед выдачей отдельно восстановите состояние аккаунта.</p>
                )}
                {dirty && (
                  <p>
                    Сначала сохраните подготовленный профиль. Изменённые поля не
                    являются действующей политикой.
                  </p>
                )}
                {context.sources.length === 0 && (
                  <p>
                    Нет одобренных источников. Владелец должен отдельно
                    согласовать ёмкости и UTC окно, затем эксплуатация создаёт и
                    одобряет источник. Форма не расширяет общий пилот.
                  </p>
                )}
                {context.sources_truncated && (
                  <p>
                    Показаны первые 100 источников. Выберите точный UUID
                    согласованного источника ниже.
                  </p>
                )}
                <label className="block">
                  Источник ресурсов
                  <select
                    aria-label="Источник ресурсов"
                    value={sourceId}
                    onChange={(e) => void load(e.target.value, false)}
                  >
                    <option value="">Выберите одобренный источник</option>
                    {context.sources.map((s) => (
                      <option key={s.scope_id} value={s.scope_id}>
                        {s.scope_id}
                      </option>
                    ))}
                    {context.source &&
                      !context.sources.some(
                        (s) => s.scope_id === context.source!.scope_id,
                      ) && (
                        <option value={context.source.scope_id}>
                          {context.source.scope_id}
                        </option>
                      )}
                  </select>
                </label>
                <label className="block">
                  Точный UUID источника
                  <input
                    aria-label="Точный UUID источника"
                    value={sourceLookup}
                    onChange={(e) => {
                      invalidate();
                      setSourceLookup(e.target.value);
                    }}
                  />
                </label>
                <button
                  type="button"
                  disabled={
                    !/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(
                      sourceLookup,
                    )
                  }
                  onClick={() => void load(sourceLookup, false)}
                >
                  Прочитать выбранный источник
                </button>
                {context.source && (
                  <div>
                    <p>
                      Источник {context.source.scope_id}:{" "}
                      {diagnosticTime(context.source.starts_at)} —{" "}
                      {diagnosticTime(context.source.ends_at)}.
                    </p>
                    <dl>
                      {context.source.budgets.map((b) => (
                        <div key={`${b.metric}:${b.period}`}>
                          <dt>
                            {
                              {
                                analysis: "Исследования",
                                api: "API",
                                concurrency: "Параллельность",
                                cu: "CU",
                              }[b.metric]
                            }{" "}
                            ·{" "}
                            {b.period === "lifetime"
                              ? "за всё время"
                              : b.period}
                          </dt>
                          <dd>
                            Лимит{" "}
                            {b.limit_units === null
                              ? "не конечный"
                              : b.metric === "cu"
                                ? cu(b.limit_units)
                                : b.limit_units}
                            ; расход {b.metric === "cu" ? cu(b.spent) : b.spent}
                            ; резерв{" "}
                            {b.metric === "cu" ? cu(b.reserved) : b.reserved};
                            доступно{" "}
                            {b.available === null
                              ? "не определено"
                              : b.metric === "cu"
                                ? cu(b.available)
                                : b.available}
                            {b.metric === "cu" ? " CU" : ""}.
                          </dd>
                        </div>
                      ))}
                    </dl>
                  </div>
                )}
                {input("ends", "Конец периода (UTC)", "datetime-local")}
                <p>
                  Начало — серверное время применения. Максимум 366 дней. Новое
                  начисление CU истекает вместе с периодом.
                </p>
                {input("analyses", "Исследований в новом периоде", "number")}
                {input("api", "API в месяц нового периода", "number")}
                {input("concurrency", "Параллельность периода", "number")}
                {input("envelopeCu", "CU бюджета периода")}
                {input("credit", "Дополнительно начислить CU")}
                <label className="block">
                  <input
                    type="checkbox"
                    checked={period.shared}
                    onChange={(e) => changePeriod("shared", e.target.checked)}
                  />
                  Источник общий: подтверждаю расход его доступной ёмкости;
                  предпросмотр не резервирует её.
                </label>
                <button
                  type="button"
                  disabled={
                    dirty ||
                    !context.runtime_enabled ||
                    !context.source ||
                    account.status !== "active"
                  }
                  onClick={() => void preview()}
                >
                  Проверить новый период
                </button>
              </fieldset>
            </>
          )}
          {proof && (
            <div role="status" className="space-y-2">
              <p>
                Осталось исследований: {proof.plan.remaining_analyses}; API
                текущего UTC-месяца: {proof.plan.current_month_api_available};
                параллельность: {proof.plan.concurrency_available}.
              </p>
              <p>
                Доступный кошелёк после начисления:{" "}
                {cu(String(proof.plan.wallet_available_after_credit_micro_cu))}{" "}
                CU; начислить:{" "}
                {cu(String(proof.plan.issue_promotional_micro_cu))} CU.
              </p>
              <p>
                Конец: {diagnosticTime(proof.plan.ends_at)}. UTC-месяцы:{" "}
                {proof.plan.api_periods.join(", ")}.
              </p>
              <p>
                Реальная операция повторно проверит общий источник и действующие
                CU. Просроченные CU не оживают. Старые сессии аккаунта будут
                отозваны; потребуется новый вход.
              </p>
              <label>
                <input
                  disabled={blocked}
                  type="checkbox"
                  checked={confirm}
                  onChange={(e) => setConfirm(e.target.checked)}
                />
                Подтверждаю выдачу нового периода аккаунту {account.account_id}{" "}
                по этому предпросмотру.
              </label>
            </div>
          )}
          <button
            type="button"
            disabled={blocked || !proof || !confirm}
            onClick={() => {
              if (proof && confirm) void send(proof.command);
            }}
          >
            Выдать новый период
          </button>
          {pending && !busy && (
            <p>
              Результат команды неизвестен. Поля заблокированы до получения
              receipt.{" "}
              <button
                type="button"
                disabled={disabled}
                onClick={() => void send(pending)}
              >
                Повторить ту же команду
              </button>
            </p>
          )}
        </>
      )}
      {notice && <p role="status">{notice}</p>}
      {error && <p role="alert">{error}</p>}
      {relogin && (
        <a href="/login?return_to=%2Fadmin%2Fresources">
          Подтвердить вход с MFA заново
        </a>
      )}
    </section>
  );
}
