"use client";

// apps/standalone/components/DashboardPivot.tsx
//
// PA03: /dashboard stays the header entry; guest and recognized sessions
// reach the existing /account role branch. AUTH outages never redirect.

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@cisstat/ui/context/AuthContext";

export function DashboardPivot() {
  const { status, refresh } = useAuth();
  const router = useRouter();
  useEffect(() => {
    if (status === "authenticated") router.replace("/account");
    else if (status === "anonymous")
      router.replace("/account");
  }, [status, router]);
  if (status === "loading")
    return (
      <p role="status" className="p-6 text-sm text-neutral-500">
        Проверяем вход…
      </p>
    );
  if (status === "unavailable")
    return (
      <div className="mx-auto max-w-md space-y-3 p-6 text-sm text-neutral-700">
        <p role="alert">
          Сервис авторизации недоступен. Повторите попытку позже.
        </p>
        <p className="space-x-4">
          <a href="/" className="text-brand underline">
            На главную
          </a>
          <button
            type="button"
            className="text-brand underline"
            onClick={() => void refresh().catch(() => {})}
          >
            Повторить
          </button>
        </p>
      </div>
    );
  return (
    <p role="status" className="p-6 text-sm text-neutral-500">
      Перенаправляем…
    </p>
  );
}
