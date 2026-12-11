"use client";
import {
  cu,
  diagnosticTime,
  type AccountDiagnosisDTO,
  type DiagnosticIssueDTO,
} from "../lib/adminResources";

const level: Record<string, string> = {
  account: "Аккаунт",
  access_period: "Административный период",
  identity: "Пользователь",
  membership: "Участие",
  grant: "Персональный грант",
  sponsor: "Общий источник",
  campaign: "Кампания",
  wallet: "Кошелёк",
  resources: "Ресурсная цепочка",
};
const messages: Record<DiagnosticIssueDTO["code"], string> = {
  personal_profile_managed:
    "Действует административный профиль. Прежняя числовая форма его не изменяет; нужен подготовленный профиль и новый период с ресурсным обеспечением.",
  funding_not_approved: "Одобрение источника приостановлено или отозвано.",
  account_expired: "Срок доступа аккаунта истёк.",
  account_suspended: "Аккаунт приостановлен.",
  account_closed: "Аккаунт закрыт.",
  identity_suspended: "Пользователь приостановлен.",
  identity_not_person: "Это служебная учётная запись.",
  membership_revoked: "Участие выбранного пользователя в аккаунте отозвано.",
  email_unverified:
    "Найденная email-привязка не подтверждена; это не подтверждает возможность email-входа.",
  scope_expired: "Срок ресурсного уровня истёк.",
  scope_not_started: "Период ресурсного уровня ещё не начался.",
  scope_paused: "Ресурсный уровень приостановлен.",
  scope_closed: "Ресурсный уровень закрыт.",
  scope_chain_inconsistent:
    "Ресурсная цепочка неполна. Требуется проверка эксплуатации.",
  resource_account_not_found:
    "У аккаунта нет активного личного участника; назначение ресурсов недоступно.",
  resource_forum_managed:
    "Общий форумный доступ управляется через демо-кампании.",
  wallet_locked:
    "Кошелёк заблокирован. Начисление CU недоступно; изменение квот не снимает блокировку.",
  wallet_not_configured: "Кошелёк пока не создан.",
  cu_insufficient_for_positive_quote:
    "Для операций с положительной стоимостью CU нет доступных средств.",
  budget_exhausted: "Лимит ресурса нулевой, израсходован или занят резервами.",
};
const metric: Record<string, string> = {
  analysis: "Исследования",
  api: "API-запросы",
  concurrency: "Одновременные операции",
  cu: "CU",
};
function IssueList({ items }: { items: DiagnosticIssueDTO[] }) {
  return (
    <ul className="list-disc space-y-2 pl-5">
      {items.map((i, n) => (
        <li key={[i.code, i.resource_id, i.metric, i.period, n].join(":")}>
          {i.code === "scope_expired" && i.level === "grant"
            ? "Срок персонального гранта истёк."
            : messages[i.code]}{" "}
          <span className="text-sm">
            {level[i.level]}
            {i.resource_id ? ` · ${i.resource_id}` : ""}
            {i.metric
              ? ` · ${metric[i.metric]} · ${i.period === "lifetime" ? "за всё время" : i.period}`
              : ""}
            {i.at ? ` · ${diagnosticTime(i.at)}` : ""}
          </span>
        </li>
      ))}
    </ul>
  );
}
export function AccountDiagnostics({
  report: r,
  onAdjustQuotas,
  profileAvailable = false,
}: {
  report: AccountDiagnosisDTO;
  onAdjustQuotas?: () => void;
  profileAvailable?: boolean;
}) {
  const accountKeys = new Set(
    r.account_issues.map((i) => `${i.code}:${i.resource_id}`),
  );
  const resources = r.resource_issues.filter(
    (i) => !accountKeys.has(`${i.code}:${i.resource_id}`),
  );
  const expired = [...r.account_issues, ...r.resource_issues].some(
    (i) => i.code === "account_expired" || i.code === "scope_expired",
  );
  const explicitBlock =
    r.account_issues.some((i) => i.code !== "account_expired") ||
    resources.some((i) => ["scope_paused", "scope_closed"].includes(i.code));
  return (
    <section
      aria-label="Диагностика доступа"
      className="space-y-4 rounded border p-4"
    >
      <h2 className="font-bold">Диагностика доступа</h2>
      <p className="text-sm">
        Снимок: {diagnosticTime(r.observed_at)}. Время указано в МСК и UTC.
      </p>
      <div role={r.account_issues.length ? "alert" : undefined}>
        <h3 className="font-semibold">Доступ выбранного пользователя</h3>
        {r.account_eligible ? (
          <p>Условия Account для входа соблюдены.</p>
        ) : (
          <IssueList items={r.account_issues} />
        )}
        <p className="text-sm">
          Проверены пользователь, участие и срок аккаунта. Пароль и MFA
          проверяются при входе.
        </p>
        {r.entry_lockdown && (
          <p>Новые входы временно закрыты оператором для всей платформы.</p>
        )}
      </div>
      <div>
        <h3 className="font-semibold">Назначение квот</h3>
        <p>
          {r.allocation_eligible
            ? "Числовые квоты можно изменять с подтверждением администратора."
            : "Форма назначения ресурсов недоступна."}
        </p>
        <IssueList items={resources} />
        {expired &&
          !explicitBlock &&
          r.wallet.status !== "locked" &&
          !r.resource_issues.some(
            (i) => i.code === "resource_forum_managed",
          ) && (
            <p>
              Нужен новый период доступа с ресурсным обеспечением.{" "}
              {profileAvailable
                ? "Настройте его в блоке «Индивидуальный профиль» на этой странице."
                : "Выдача нового периода пока не подключена на этой странице."}{" "}
              Увеличение прежних квот не продлевает срок доступа и не
              восстанавливает просроченные CU.
            </p>
          )}
        {r.account_issues.some((i) => i.code === "account_closed") && (
          <p>Закрытый аккаунт не восстанавливается выдачей ресурсов.</p>
        )}
        {explicitBlock && (
          <p>
            Проверьте причину приостановки или отзыва участия. Состояние Account
            изменяется отдельной явной командой; участие, Identity и ресурсные
            блокировки она не восстанавливает.
          </p>
        )}
        {r.resource_issues.some((i) => i.code === "resource_forum_managed") && (
          <a href="/admin/demo-campaigns">Открыть демо-кампании</a>
        )}
        {r.allocation_eligible && onAdjustQuotas && (
          <button type="button" onClick={onAdjustQuotas}>
            Перейти к настройке квот
          </button>
        )}
      </div>
      {r.access_period && (
        <p>
          Административный период {r.access_period.period_id}; профиль v
          {r.access_period.profile_version}, версия доступа{" "}
          {r.access_period.access_version}.{" "}
          {diagnosticTime(r.access_period.starts_at)} —{" "}
          {diagnosticTime(r.access_period.ends_at)}. Источник:{" "}
          {r.access_period.funding_scope_id}.
        </p>
      )}
      {(r.prepared_profile_version ?? 0) >
        (r.access_period?.profile_version ?? 0) && (
        <p>
          Подготовлен профиль v{r.prepared_profile_version}. До выдачи нового
          периода он не меняет действующие условия.
        </p>
      )}
      {!!r.legacy_scopes?.length && (
        <details>
          <summary>История прежних ресурсных оснований</summary>
          <ul>
            {r.legacy_scopes.map((s) => (
              <li key={s.scope_id}>
                {level[s.kind]} · {s.scope_id}
                {s.counter_only
                  ? " · Общий счётчик Account; прежний parent не используется как финансирование"
                  : ""}{" "}
                · {s.state} · {diagnosticTime(s.ends_at)}. Исторический уровень,
                не текущее финансирование.
              </li>
            ))}
          </ul>
        </details>
      )}
      {r.trial && (
        <p>
          Личный пробный период: {diagnosticTime(r.trial.issued_at)} —{" "}
          {diagnosticTime(r.trial.expires_at)}.
        </p>
      )}
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <caption>Статусы и сроки ресурсных уровней</caption>
          <thead>
            <tr>
              {["Уровень", "Состояние", "Начало", "Окончание"].map((x) => (
                <th key={x}>{x}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {r.scopes.map((s) => (
              <tr key={s.scope_id}>
                <td>
                  {level[s.kind]} · {s.scope_id}
                  {s.counter_only
                    ? " · Общий счётчик Account; прежний parent не используется как финансирование"
                    : ""}
                </td>
                <td>
                  {
                    {
                      active: "Действует",
                      expired: "Срок истёк",
                      not_started: "Ещё не начался",
                      paused: "Приостановлен",
                      closed: "Закрыт",
                    }[s.state]
                  }
                </td>
                <td>{diagnosticTime(s.starts_at)}</td>
                <td>{diagnosticTime(s.ends_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {r.scope_state === "not_provisioned" && (
        <p>
          Ресурсная цепочка ещё не создана. Отсутствующие бюджеты не означают
          нулевой остаток.
        </p>
      )}
      <dl>
        {(
          [
            ["max_dataset_rows", "Строк в датасете"],
            ["max_api_calls_per_month", "API за календарный UTC-месяц"],
            ["max_analyses_total", "Всего исследований за всё время"],
          ] as const
        ).map(([key, title]) => (
          <div key={key}>
            <dt>{title}</dt>
            <dd>
              {r.configured_limits[key] === null
                ? `По плану: ${r.policy_limits[key] === null ? "без ограничения" : r.policy_limits[key]}`
                : `Задано: ${r.configured_limits[key]}`}
            </dd>
          </div>
        ))}
      </dl>
      <p>
        Числовая политика не заменяет ограничения гранта и общего источника.
        Ноль — нулевой лимит; пустое поле формы возвращает значение плана.
      </p>
      <p>
        Доступный остаток: {cu(r.wallet.available_micro_cu)} CU; в резерве:{" "}
        {cu(r.wallet.reserved_micro_cu)} CU.
      </p>
      <p>
        Просроченный остаток: {cu(r.wallet.expired_available_micro_cu)} CU. Он
        исключён из доступных средств, даже если ещё не перенесён отдельной
        проводкой в списанные.
      </p>
      <IssueList items={r.observations} />
      <p className="text-sm">
        Доступность конкретного вычисления здесь не проверяется. Стоимость,
        права на функции, лимиты и резервы проверяются при запуске операции.
      </p>
    </section>
  );
}
