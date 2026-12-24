"use client";
import { useEffect, useRef, useState } from "react";
import { demoRequest } from "../lib/demo";
import type { PersonalAccountOverviewDTO } from "../lib/access-contract.generated";
/** Cabinet projection never mounts the legacy polling component. */
export function DemoLimits({
  snapshot,
}: { snapshot?: PersonalAccountOverviewDTO } = {}) {
  if (snapshot !== undefined) {
    const campaign = snapshot.demo?.campaign;
    const stamp = (v: string) =>
      new Date(v).toLocaleString("ru-RU", { timeZone: "UTC" }) + " UTC";
    return (
      <aside aria-label="Сроки демо-кампании" className="space-y-2 text-sm">
        {campaign ? (
          <>
            <p>
              Окно кампании: {stamp(campaign.campaign_starts_at)} —{" "}
              {stamp(campaign.campaign_ends_at)}.
            </p>
            <p>
              Ваш демо-доступ: {stamp(campaign.issued_at)} —{" "}
              {stamp(campaign.expires_at)}.
            </p>
            <p>
              Очистка возможна не ранее {stamp(campaign.cleanup_not_before)}.
              Срок хранения после завершения доступа: {campaign.retention_hours}{" "}
              ч.
            </p>
            <p>
              Удержания, опубликованные материалы и незавершённые работы могут
              задержать очистку. Срок хранения не продлевает права чтения и не
              гарантирует время удаления.
            </p>
          </>
        ) : (
          <p>Условия хранения текущей кампании недоступны. Обновите ресурсы.</p>
        )}
      </aside>
    );
  }
  return <LegacyDemoLimits />;
}
function LegacyDemoLimits() {
  const [limits, setLimits] = useState<{
      expires_at: string;
      requests_remaining: number;
      analyses_remaining: number;
    } | null>(null),
    [error, setError] = useState("");
  const known = useRef(false);
  useEffect(() => {
    let live = true;
    const read = () =>
      demoRequest("auth/demo/me")
        .then(() => {
          known.current = true;
          return demoRequest("auth/demo/limits");
        })
        .then((r) => {
          if (live) {
            setLimits(r);
            setError("");
          }
        })
        .catch((e) => {
          if (live) {
            setLimits(null);
            if (known.current) setError(e.message);
          }
        });
    void read();
    const timer = setInterval(read, 30000);
    return () => {
      live = false;
      clearInterval(timer);
    };
  }, []);
  if (!known.current && !limits && !error) return null;
  return (
    <aside className="border-b p-2 text-sm" aria-label="Лимиты демо">
      {error ||
        (limits
          ? `Демо до ${new Date(limits.expires_at).toLocaleString("ru-RU")}. Осталось исследований: ${limits.analyses_remaining}; научных запросов: ${limits.requests_remaining}.`
          : "Проверяем лимиты демо…")}{" "}
      <a className="underline" href="/demo">
        Демо-доступ
      </a>
    </aside>
  );
}
