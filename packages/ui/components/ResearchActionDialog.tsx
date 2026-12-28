"use client";
import { useEffect, useRef, type ReactNode } from "react";

/** A short, visible decision beside the viewport, with native focus trapping. */
export function ResearchActionDialog({ title, children, onCancel }: {
  title: string; children: ReactNode; onCancel: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    const previous = document.activeElement as HTMLElement | null;
    if (dialog && typeof dialog.showModal === "function") dialog.showModal();
    else dialog?.setAttribute("open", "");
    dialog?.querySelector<HTMLElement>("button")?.focus();
    return () => { dialog?.close?.(); previous?.focus(); };
  }, []);
  return <dialog ref={ref} aria-label={title} aria-modal="true"
    onCancel={(event) => { event.preventDefault(); onCancel(); }}
    className="fixed inset-0 z-50 m-auto max-h-[85vh] w-[min(95vw,40rem)] overflow-auto rounded-lg border border-neutral-300 bg-white p-5 text-neutral-900 shadow-xl backdrop:bg-black/40">
    <h3 className="mb-3 text-lg font-semibold">{title}</h3>{children}
  </dialog>;
}
