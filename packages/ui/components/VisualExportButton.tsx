"use client";

// packages/ui/components/VisualExportButton.tsx
//
// PGV-10 (spec_passport_graphics_visual.md §10.1/§13, строка PGV-10):
// общее действие «Скачать PNG» научной визуализации остановок
// upload/validation/preprocessing (§10.1 «В action bar — «Скачать PNG»
// с accessible названием вида»).
//
// Честные состояния (§10.1 «Unavailable/loading имеет причину»):
//   idle -> queued  : PNG поставлен в очередь (V01 в «Документах
//                     исследования → Визуализации» — переход между
//                     модулями job не теряет);
//   idle -> error   : человеческая причина отказа (409 context_changed,
//                     source_unavailable, screen_svg_required, ...);
//   disabled+reason : view без frozen результата (export_ready=false).

import {DEFAULT_PRINT_PROFILE_ID, type PrintProfileId} from "../print/printSchema";
import {PrintProfileSelect} from "./PrintProfileSelect";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  requestVisualExport,
  requestVisualData,
  resolveCurrentRunForExport,
  visualExportErrorText,
  type VisualSourceIdentity,
} from "../lib/visualExports";
import { serializeChartSvgSafe } from "../lib/serializeChartSvg";

export interface VisualExportButtonProps {
  /** view_id реестра PGV-00 (pgv-03 research view трёх остановок). */
  viewId: string;
  /** Accessible название вида (§10.1). */
  label?: string;
  /** Optional visible action text; label still names the scientific view. */
  buttonText?: string;
  /**
   * Сериализатор frozen геометрии ЭТОГО view (serializeChartSvgSafe
   * над ref-ом СВОЕГО chart-контейнера). Для таблиц/карточек не
   * передаётся -- контент печатается из frozen data.
   */
  getScreenSvg?: () => string | null;
  /** Дата отображаемого вида; null — ещё не выбрана, undefined — server fallback. */
  dateColumn?: string | null;
  /**
   * SVIS-09: захватить response-bound identity (result_ref/context/
   * data_revision) В МОМЕНТ ПОКАЗА -- один GET /visual-sources на
   * маунт; клик переиспользует сохранённое (без свежего «доказательства
   * показа»). Не удался -- честный legacy-поток без identity.
   */
  captureIdentity?: boolean;
  /**
   * SVIS-09: resolved display selection (active subview/series/entity/
   * window/table sort/filter) -- значимая метадата print identity.
   */
  selection?: Record<string, string | number | boolean | null>;
  /**
   * SVIS-09: готовая response-bound identity (если показывающий
   * компонент уже сохранил её) -- приоритет над self-capture.
   */
  sourceIdentity?: VisualSourceIdentity | null;
  /** view без frozen результата (visual-sources export_ready=false). */
  disabled?: boolean;
  /** Честная причина disabled (показывается в title/рядом). */
  disabledReason?: string | null;
  /** Компактный вариант (в шапке Обзора). */
  compact?: boolean;
}

type Phase =
  | { kind: "idle" }
  | { kind: "downloaded" }
  | { kind: "submitting" }
  | { kind: "queued"; jobId: string }
  | { kind: "error"; message: string };

export function VisualExportButton({
  viewId,
  label = "Скачать PNG",
  buttonText = label,
  getScreenSvg,
  dateColumn,
  captureIdentity = false,
  selection,
  sourceIdentity = null,
  disabled = false,
  disabledReason = null,
  compact = false,
}: VisualExportButtonProps) {
  const [format,setFormat]=useState<"png"|"pdf"|"data">("png");
  const [profileId, setProfileId] = useState<PrintProfileId>(DEFAULT_PRINT_PROFILE_ID);
  const [phase, setPhase] = useState<Phase>({ kind: "idle" });
  useEffect(() => {
    setPhase({kind:'idle'});
    if(!viewId.startsWith('modeling.') || viewId==='modeling.backtest.oof')
      setFormat(value=>value==='pdf'?'png':value);
  },[viewId]);
  // SVIS-09: identity, СОХРАНЁННАЯ в момент показа (не на клик).
  const identityRef = useRef<VisualSourceIdentity | null>(null);
  useEffect(() => {
    if (!captureIdentity) return;
    let cancelled = false;
    void (async () => {
      const { captureVisualSourceIdentity } = await import("../lib/visualExports");
      const run = await resolveCurrentRunForExport();
      if (!run.ok || !run.data?.run_id) return;
      const identity = await captureVisualSourceIdentity(run.data.run_id, viewId);
      if (!cancelled && identity) {
        identityRef.current = identity;
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [captureIdentity, viewId]);
  const blocked = disabled || dateColumn === null;
  const blockedReason = disabledReason ?? (dateColumn === null
    ? "Для экспорта PNG выберите временную колонку на остановке «Структура»."
    : "Экспорт недоступен");

  const onClick = useCallback(async () => {
    if (blocked || phase.kind === "queued" || phase.kind === "submitting") return;
    setPhase({ kind: "submitting" });
    // 1) run_id -- единый источник слоя 1 (паритет resolveCurrentRun).
    const run = await resolveCurrentRunForExport();
    if (!run.ok || !run.data?.run_id) {
      setPhase({
        kind: "error",
        message:
          run.status === null
            ? "Сеть недоступна — экспорт не выполнен."
            : "Исследование не выбрано — экспорт недоступен.",
      });
      return;
    }
    if(format==='data') {
      const identity=sourceIdentity??identityRef.current;
      const outcome=await requestVisualData({runId:run.data.run_id,viewId,
        resultRef:identity?.result_ref,expectedContextId:identity?.context_id,
        expectedDataRevision:identity?.data_revision,selection});
      if(!outcome.ok||!outcome.data){setPhase({kind:'error',message:outcome.error?.code==='export_too_large'?'Полный набор превышает допустимый объём выгрузки. Выберите менее объёмный сохранённый результат.':visualExportErrorText(outcome.status,outcome.error?.code??null)});return;}
      const url=URL.createObjectURL(outcome.data),link=document.createElement('a');
      link.href=url;link.download='modeling-data.zip';document.body.appendChild(link);link.click();link.remove();
      setTimeout(()=>URL.revokeObjectURL(url),1000);setPhase({kind:'downloaded'});return;
    }
    // 2) frozen геометрия СВОЕГО chart-узла (не первый SVG документа).
    const screenSvg = getScreenSvg ? getScreenSvg() : null;
    if (getScreenSvg && !screenSvg) {
      setPhase({
        kind: "error",
        message:
          "Печатная геометрия графика не приложена — разверните график и повторите.",
      });
      return;
    }
    // SVIS-09: response-bound identity, СОХРАНЁННАЯ при показе
    // (приоритет у явно переданной sourceIdentity); сохранённой нет --
    // честный legacy-поток без result_ref.
    const identity = sourceIdentity ?? identityRef.current;
    // 3) POST /visuals: freeze -> snapshot -> V01 -> PNG job (202).
    const outcome = await requestVisualExport({
      runId: run.data.run_id,
      viewId,
      profileId,
      format:format==='pdf'?'pdf':'png',
      screenSvg,
      dateColumn,
      expectedContextId: identity?.context_id ?? run.data.context_id ?? null,
      resultRef: identity?.result_ref ?? null,
      expectedDataRevision: identity?.data_revision ?? null,
      selection: selection ?? null,
    });
    if (!outcome.ok || !outcome.data) {
      setPhase({
        kind: "error",
        message: visualExportErrorText(outcome.status, outcome.error?.code ?? null),
      });
      return;
    }
    setPhase({ kind: "queued", jobId: outcome.data.job.job_id });
  }, [phase.kind, getScreenSvg, viewId, dateColumn, blocked, selection, sourceIdentity, profileId,format]);

  const isQueued = phase.kind === "queued";
  return (
    <span className="inline-flex min-w-0 max-w-full flex-col items-start gap-1">
      {viewId.startsWith('modeling.')&&<label className="max-w-full text-[11px]">Содержимое экспорта
        <select className="max-w-full" aria-label="Содержимое экспорта" value={format} disabled={blocked||phase.kind==='submitting'} onChange={e=>{setFormat(e.target.value as 'png'|'pdf'|'data');setPhase({kind:'idle'});}}>
          <option value="png">Научный отчёт PNG / комплект страниц</option>
          {viewId!=='modeling.backtest.oof'&&<option value="pdf">Научный отчёт PDF / комплект томов</option>}
          <option value="data">Полные данные CSV/JSON (ZIP)</option>
        </select>
      </label>}
      {format==='png'&&viewId.startsWith('modeling.')&&<span className="text-[11px] text-neutral-500">Большой отчёт разбивается на тома до 20 страниц. Полные данные доступны в CSV/JSON.</span>}
      {format==='data'&&<span className="text-[11px] text-neutral-500">CSV: все строки выбранного представления; JSON: полный сохранённый ответ, включая другие модели в нём.</span>}
      <span className="inline-flex max-w-full flex-nowrap items-center gap-2 overflow-x-auto align-middle">
      {format!=='data'&&<PrintProfileSelect value={profileId} disabled={blocked || phase.kind === "submitting"} onChange={value=>{setProfileId(value);setPhase({kind:"idle"});}} />}
      <button
        type="button"
        onClick={onClick}
        disabled={blocked || isQueued || phase.kind === "submitting"}
        data-testid={`visual-export-${viewId}`}
        data-export-state={isQueued ? "queued" : phase.kind === "error" ? "error" : "idle"}
        title={
          blocked
            ? blockedReason
            : `Экспорт печатного PNG: ${label}`
        }
        aria-label={format==='data'?'Скачать CSV/JSON':`Скачать ${format.toUpperCase()}: ${label}`}
        className={`inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full border px-3 py-1 text-xs transition-colors ${
          blocked
            ? "cursor-not-allowed border-neutral-200 bg-neutral-50 text-neutral-400"
            : isQueued
              ? "border-green-300 bg-green-50 text-green-800"
              : "border-neutral-200 bg-white text-neutral-700 hover:bg-neutral-100"
        } ${compact ? "text-[11px] px-2 py-0.5" : ""}`}
      >
        {isQueued ? `${format.toUpperCase()} в очереди` : phase.kind === "submitting" ? "Подготовка экспорта…" : format==='data'?"Скачать CSV/JSON":format==='pdf'?"Скачать PDF":buttonText}
      </button>
      </span>
      {phase.kind==='downloaded'&&<span role="status">Файл CSV/JSON подготовлен, скачивание запущено.</span>}
      {phase.kind === "error" && (
        <span role="alert" data-testid={`visual-export-error-${viewId}`} className="text-[11px] text-red-700">
          {phase.message}
        </span>
      )}
      {phase.kind === "queued" && (
        <span role="status" data-testid={`visual-export-status-${viewId}`} className="text-[11px] text-neutral-500">
          Задание {phase.jobId}: готовый {format.toUpperCase()} или ZIP с {viewId.startsWith("modeling.")?"томами":"листами"} появится в «Документах исследования → Визуализации».
        </span>
      )}
      {blocked && (
        <span data-testid={`visual-export-disabled-reason-${viewId}`} className="text-[11px] text-neutral-400">
          {blockedReason}
        </span>
      )}
    </span>
  );
}

/**
 * Скоуп chart-ячейки для остановок с инлайн-графиками (TsAnalysisUpload):
 * ref на СВОЙ контейнер + кнопка «Скачать PNG» — сериализуется геометрия
 * ЭТОГО вида, не первый SVG документа (критерий §13).
 */
export function VisualExportChartScope({
  viewId,
  label,
  dateColumn,
  captureIdentity,
  selection,
  sourceIdentity,
  children,
  disabled,
  disabledReason,
  className = "",
}: {
  viewId: string;
  label: string;
  dateColumn?: string | null;
  /** SVIS-09: см. VisualExportButton (captureIdentity/selection/sourceIdentity). */
  captureIdentity?: boolean;
  selection?: Record<string, string | number | boolean | null>;
  sourceIdentity?: VisualSourceIdentity | null;
  disabled?: boolean;
  disabledReason?: string | null;
  children: React.ReactNode;
  className?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  return (
    <div className={`flex min-h-0 flex-col gap-1 ${className}`} data-testid={`export-chart-scope-${viewId}`}>
      <div ref={ref} className="min-h-0">
        {children}
      </div>
      <VisualExportButton
        viewId={viewId}
        label={`Скачать PNG: ${label}`}
        dateColumn={dateColumn}
        captureIdentity={captureIdentity}
        selection={selection}
        sourceIdentity={sourceIdentity}
        disabled={disabled}
        disabledReason={disabledReason}
        compact
        getScreenSvg={() => serializeChartSvgSafe(() => ref.current)}
      />
    </div>
  );
}
