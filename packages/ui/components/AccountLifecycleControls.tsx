"use client";
import { useEffect, useRef, useState } from "react";
import {
  resourcesRequest,
  ResourceFailure,
  type ResourceAccount,
} from "../lib/adminResources";
import { commandKey } from "../lib/team";

type Identity = {
  subject_id: string;
  subject_version: number;
  status: string;
  kind: string;
};
export function AccountLifecycleControls({
  account,
  identity,
  walletLocked,
  disabled = false,
  onCommitted,
  onBusy,
}: {
  account: ResourceAccount & { membership_status?: string };
  identity: Identity;
  walletLocked: boolean;
  disabled?: boolean;
  onCommitted: () => void | Promise<void>;
  onBusy: (busy: boolean) => void;
}) {
  const [reason, setReason] = useState("");
  const [ack, setAck] = useState(false);
  const [multi, setMulti] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [relogin, setRelogin] = useState(false);
  const pending = useRef<{ signature: string; key: string } | null>(null);
  const alive = useRef(true);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);
  const blocked = busy || disabled;
  const restoring = account.status === "suspended";
  const supported =
    Number.isSafeInteger(account.entitlement_version) &&
    Number.isSafeInteger(identity.subject_version) &&
    ["starter", "professional", "enterprise"].includes(account.plan) &&
    ["active", "suspended"].includes(account.status) &&
    identity.kind === "person" &&
    identity.status === "active" &&
    account.membership_status === "active" &&
    !(restoring && walletLocked);
  async function apply() {
    if (
      !supported ||
      blocked ||
      !ack ||
      !reason.trim() ||
      (account.account_type === "multi" && !multi)
    )
      return;
    const body = {
      contract_version: "arp.lifecycle/1",
      operation: restoring ? "restore_account" : "suspend_account",
      account_id: account.account_id,
      subject_id: identity.subject_id,
      expected_account_version: account.entitlement_version,
      expected_subject_version: identity.subject_version,
      expected_account_type: account.account_type,
      acknowledge_multi_account_id:
        account.account_type === "multi" ? account.account_id : null,
      reason: reason.trim(),
    };
    const signature = JSON.stringify(body);
    if (pending.current?.signature !== signature)
      pending.current = { signature, key: commandKey() };
    setBusy(true);
    onBusy(true);
    setError("");
    setRelogin(false);
    try {
      const receipt = await resourcesRequest<{
        account_id: string;
        operation: string;
        resource_period_issued: boolean;
      }>("/lifecycle", { ...body, idempotency_key: pending.current.key });
      if (!alive.current) return;
      if (
        receipt.account_id !== account.account_id ||
        receipt.operation !== body.operation ||
        receipt.resource_period_issued !== false
      )
        throw new Error(
          "Ответ относится к другой команде. Обновите состояние.",
        );
      pending.current = null;
      await onCommitted();
    } catch (e) {
      if (alive.current) {
        setError(e instanceof Error ? e.message : "Состояние не изменено.");
        setRelogin(e instanceof ResourceFailure && e.relogin);
      }
    } finally {
      if (alive.current) setBusy(false);
      onBusy(false);
    }
  }
  return (
    <section
      aria-label="Управление состоянием аккаунта"
      className="space-y-3 rounded border p-4"
    >
      <h2 className="font-bold">Состояние аккаунта</h2>
      <p>
        Срок доступа и ресурсный период не изменяются. Восстановление состояния
        не возвращает отозванные сессии, участие, CU и приостановленные ресурсы.
      </p>
      <p>
        Выдача и продление выполняются отдельной командой нового периода с
        ресурсным обеспечением. Эта форма меняет только состояние аккаунта.
      </p>
      {supported ? (
        <>
          <label>
            Основание изменения состояния
            <input
              value={reason}
              maxLength={256}
              disabled={blocked}
              onChange={(e) => setReason(e.target.value)}
            />
          </label>
          <label>
            <input
              type="checkbox"
              checked={ack}
              disabled={blocked}
              onChange={(e) => setAck(e.target.checked)}
            />
            Подтверждаю явное изменение состояния аккаунта {account.account_id}.
          </label>
          {account.account_type === "multi" && (
            <label>
              <input
                type="checkbox"
                checked={multi}
                disabled={blocked}
                onChange={(e) => setMulti(e.target.checked)}
              />
              Подтверждаю последствия для всех участников MULTI{" "}
              {account.account_id}.
            </label>
          )}
          <button
            type="button"
            disabled={
              blocked ||
              !ack ||
              !reason.trim() ||
              (account.account_type === "multi" && !multi)
            }
            onClick={() => void apply()}
          >
            {restoring
              ? "Восстановить состояние аккаунта"
              : "Приостановить аккаунт"}
          </button>
        </>
      ) : (
        <p>
          Изменение состояния недоступно для выбранного пользователя, плана или
          финансового состояния. Закрытые аккаунты и отозванное участие не
          восстанавливаются.
        </p>
      )}
      {error && <p role="alert">{error}</p>}
      {relogin && (
        <a href="/login?return_to=%2Fadmin%2Fresources">
          Подтвердить вход с MFA заново
        </a>
      )}
    </section>
  );
}
