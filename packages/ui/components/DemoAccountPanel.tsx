"use client";
import type { ReactNode } from "react";
import type { PersonalAccountOverviewDTO } from "../lib/access-contract.generated";
import { DemoEntry } from "./DemoEntry";
import { PersonalDemoEntry } from "./PersonalDemoEntry";
import { DemoLimits } from "./DemoLimits";
const stamp = (value: string) =>
  new Date(value).toLocaleString("ru-RU", { timeZone: "UTC" }) + " UTC";
/** Both cards are views of the current account snapshot, never new budgets. */
export function DemoAccountPanel({
  snapshot,
  onPersonal,
  children,
}: {
  snapshot: PersonalAccountOverviewDTO | null;
  onPersonal: () => void;
  children?: ReactNode;
}) {
  const trial = snapshot?.demo?.personal_trial,
    activeTrial =
      trial?.state === "active" &&
      snapshot?.access_origin.origin === "personal_trial",
    campaign = snapshot?.access_origin.origin === "campaign_demo";
  return (
    <div className="space-y-5">
      {snapshot && (
        <p className="text-sm text-neutral-600">
          Обновлено на сервере: {stamp(snapshot.observed_at)}
        </p>
      )}
      <div className="grid min-w-0 gap-4 lg:grid-cols-2">
        <section
          aria-labelledby="pa-personal-demo"
          className="min-w-0 space-y-3 rounded-xl border border-neutral-200 bg-white p-4"
        >
          <h2 id="pa-personal-demo" className="text-xl font-semibold">
            Личный пробный MONO
          </h2>
          {trial ? (
            <>
              <p>
                {trial.state === "active"
                  ? "Личная проба действует."
                  : trial.state === "superseded"
                    ? "Личная проба — завершённый источник истории. Сейчас действует новый период доступа."
                    : "Личный пробный период завершён."}
              </p>
              <p>
                Период личной пробы: {stamp(trial.issued_at)} —{" "}
                {stamp(trial.expires_at)}.
              </p>
              <p>
                {snapshot?.context.account_type === "multi"
                  ? "Аккаунт личной пробы преобразован в командный; его действующие ресурсы показаны также в «Командной работе»."
                  : "Тот же личный аккаунт и бюджет, что в «Личном кабинете»."}
                Повторный вход не обнуляет расход и не выдаёт новую пробу.
              </p>
            </>
          ) : (
            <>
              <p>
                Для просмотра личной пробы выберите свой MONO-аккаунт.
                Отсутствие её данных в текущем рабочем доступе не даёт права на
                повторную выдачу.
              </p>
              {!snapshot && <PersonalDemoEntry cabinet />}
            </>
          )}
          <button type="button" className="underline" onClick={onPersonal}>
            Открыть личный кабинет
          </button>
        </section>
        <section
          aria-labelledby="pa-campaign-demo"
          className="min-w-0 space-y-3 rounded-xl border border-neutral-200 bg-white p-4"
        >
          <h2 id="pa-campaign-demo" className="text-xl font-semibold">
            Участник демо-кампании
          </h2>
          {campaign && snapshot ? (
            <DemoLimits snapshot={snapshot} />
          ) : (
            <p>
              Активный демонстрационный доступ не выбран. Каждый участник
              кампании работает в отдельном временном аккаунте.
            </p>
          )}
          <details>
            <summary className="cursor-pointer">
              {campaign
                ? "Продолжение, смена или завершение демо"
                : "Войти или продолжить демо-кампанию"}
            </summary>
            <DemoEntry campaignOnly cabinet activeCampaign={!!campaign} />
          </details>
          <a className="block underline" href="/demo" target="_top">
            Открыть демо
          </a>
        </section>
      </div>
      {(activeTrial || campaign) && (
        <section
          className="min-w-0 space-y-4"
          aria-label={
            campaign
              ? "Ресурсы текущего участника кампании"
              : "Ресурсы той же личной пробы"
          }
        >
          {children}
        </section>
      )}
    </div>
  );
}
