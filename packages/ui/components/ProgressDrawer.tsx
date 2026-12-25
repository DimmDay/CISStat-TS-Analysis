"use client";
import { apiFetch } from "../lib/browserTransport";

// packages/ui/components/ProgressDrawer.tsx
//
// Контейнер правой панели «Прогресс» (Task PROGR-4, spec_progress.md
// §6.1-§6.2 + аддендум §4.2). Механика -- прямой повтор архитектуры
// EventsLogDrawer (fixed top-0 right-0 h-full, транзишн translate-x,
// затемнение bg-black/20 закрывает по клику вне панели, крестик в
// правом верхнем углу), ширина -- ровно в два раза шире w-80:
// w-[40rem] (аддендум §4.2 -- 2×w-80 не совпадает с именованным
// токеном Tailwind, поэтому произвольный класс).
//
// Шапка §6.1: датасет (activeDataset из AppShellContext), признак
// (target_column -- отдаётся GET /v1/session/current, §6.1: «поле есть,
// новых данных не требуется»), календарная дата открытия (клиентский
// рендер), run_id («новое, см. §5») и «Начат N мин назад» (в слое 1 --
// ts первого события; research_runs.created_at придёт с PROGR-5).
//
// PROGR-5.1: под шапкой -- полоса действий ProgressCheckpointBar (§6.3:
// «Пауза»/«Сохранить точку»/«Наставник» (PROGR-6)); статусы запуска и
// чекпоинты -- GET /v1/progress/runs/{run_id} (слой 2, PROGR-5),
// запрашивается при известном run_id (best-effort: 404/503 -- кнопки
// disabled, панель жива). После успешного действия -- обновление
// трассы слоя 1 (run-level событие зеркалится в неё) и детали запуска.
// N-4: действия панель НЕ закрывают (состояние панели -- во фронтенде).
//
// PROGR-6: кнопка «Наставник →» в полосе (слот §6.2) открывает секцию
// MentorPanel (§7.1 «Следующий шаг» + history-предупреждения §7.2);
// секция живёт ВНУТРИ панели, закрытия не инициирует (N-4).
//
// Данные: ОДИН запрос GET /v1/progress/trace (PROGR-10, Расхождение
// №1) -- сервер сам сливает слой 1 с ForecastRun.trace, сортирует
// хронологически и отдаёт ГОТОВОЕ состояние (events + node_statuses +
// stages единого движка app/core/node_status.py); второй опрос
// /v1/session/modeling/forecast и клиентское слияние/вычисление
// удалены. Деталь запуска полосы действий (§6.3) -- независимый
// запрос GET /v1/progress/runs/{run_id}. Запросы best-effort (паттерн
// хука PROGR-3): сбой сети не роняет панель.
//
// ПРОГР-25-B (spec_progress_target_column.md §4-B): признак в шапке
// читается из ТОГО ЖЕ ответа /trace (поля target_column/
// target_column_source введены задачей ПРОГР-25-A) -- один источник
// с трассой, fetch-эффект уже перечитывает /trace на КАЖДОЕ открытие,
// поэтому шапка всегда актуальна (закрывает Г2 -- устаревший контекст
// /current, гидратируемый однократно). Три состояния: «value (авто)» /
// «value» / «не выбран — выбрать» (ссылка на селектор /upload, панель
// закрывается); прочерк «—» -- только при отсутствии датасета.
// Аддитивная деградация (N-3): на ответе старого бэкенда без полей
// (undefined) / при сбое сети -- прежнее поведение (контекст /current,
// «—»). Пометка «(авто)» -- честный факт source="auto" из бэкенда
// (ПРОГР-25-A); source=null/другое -- ручной выбор без пометки.

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useAppShell } from "../context/AppShellContext";
import { progressApiUrl } from "../lib/apiClient";
import {
  lastCheckpointableEvent,
  type CheckpointInfo,
  type NodeStateInfo,
  type StageStateInfo,
  type TraceEventInfo,
} from "../lib/progress";
import { ProgressCheckpointBar } from "./ProgressCheckpointBar";
import { MentorPanel } from "./MentorPanel";
import { ProgressStageFlow } from "./ProgressStageFlow";
import { ProgressTraceLog } from "./ProgressTraceLog";

interface ProgressTraceState {
  loading: boolean;
  runId: string | null;
  startedAt: string | null;
  events: TraceEventInfo[];
  /** Готовые статусы узлов из /trace (PROGR-10); {} -- ответ не пришёл. */
  statuses: Record<string, string>;
  /** Готовые свёртки стадий из /trace (PROGR-10); [] -- ответ не пришёл. */
  stages: StageStateInfo[];
  /** Полные состояния узлов §3 из /trace (PROGR-11); [] -- ответ не
   * пришёл / старый бэкенд (рендер как прежде, N-3). */
  nodes: NodeStateInfo[];
  /** Исследуемый признак из /trace (ПРОГР-25-B, поле задачи A).
   * undefined -- поля нет в ответе (старый бэкенд) / ответ не пришёл:
   * шапка честно деградирует к прежнему источнику (контекст /current).
   * null -- бэкенд нового поколения подтвердил: признак не выбран. */
  targetColumn: string | null | undefined;
  /** Происхождение фиксации из /trace: "auto" | "user" | null | undefined
   * (семантика как у targetColumn -- см. ПРОГР-25-A/B). */
  targetColumnSource: string | null | undefined;
  // ── AUDIT-5B: полная проекция и watermark (аддитивно, N-3) ──
  /** Позиция истории (число фактов канонического корпуса); undefined --
   * поле не передано (старый бэкенд). */
  watermark?: number;
  /** Источник проекции: "ledger" | "session_tail" | "session"; undefined
   * -- старый бэкенд. */
  projectionSource?: string;
  /** False -- слой 2 недоступен/запуск не найден: панель видит только
   * хвост сессии; шапка честно предупреждает о неполной истории (PR-8). */
  projectionComplete?: boolean;
}

interface RunDetailState {
  /** Статус запуска слоя 2 (§5); null -- деталь недоступна (503/404/сеть). */
  status: string | null;
  checkpoints: CheckpointInfo[];
}

const EMPTY_TRACE: ProgressTraceState = {
  loading: false,
  runId: null,
  startedAt: null,
  events: [],
  statuses: {},
  stages: [],
  nodes: [],
  targetColumn: undefined,
  targetColumnSource: undefined,
};

const RUN_DETAIL_UNAVAILABLE: RunDetailState = { status: null, checkpoints: [] };

function startedAgoLabel(startedAt: string | null): string {
  if (!startedAt) return "";
  const started = new Date(startedAt).getTime();
  if (Number.isNaN(started)) return "";
  const minutes = Math.floor((Date.now() - started) / 60000);
  if (minutes < 1) return "Начат менее минуты назад";
  return `Начат ${minutes} мин назад`;
}

export function ProgressDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { activeDataset, targetColumn } = useAppShell();
  const [trace, setTrace] = useState<ProgressTraceState>(EMPTY_TRACE);
  const [runDetail, setRunDetail] = useState<RunDetailState | null>(null);
  const [traceExpanded, setTraceExpanded] = useState(false);
  // PROGR-6: секция «Наставник» открыта (тоглер -- кнопка полосы §6.2).
  const [mentorOpen, setMentorOpen] = useState(false);
  // Инкремент после успешного действия полосы: перечитывает трассу слоя 1
  // (run-level событие зеркалится в неё) и деталь запуска слоя 2.
  const [refreshCounter, setRefreshCounter] = useState(0);
  // Контент монтируется с первого открытия и остаётся (плавное
  // закрывание, как у EventsLogDrawer); на никогда не открывавшейся
  // панели содержимого нет -- закрытая панель не дублирует тексты
  // стадий в DOM рядом с бейджами меню.
  const [hasOpened, setHasOpened] = useState(false);
  // Календарная дата открытия панели (§6.1) -- только клиентский рендер
  // при открытой панели: setState в эффекте исключает SSR-расхождение.
  const [openedDate, setOpenedDate] = useState<string>("");

  useEffect(() => {
    if (open) setHasOpened(true);
  }, [open]);

  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    setOpenedDate(new Date().toLocaleDateString("ru-RU"));

    const load = async (): Promise<void> => {
      setTrace((previous) => ({ ...previous, loading: true }));
      try {
        // ОДИН запрос трассы (PROGR-10): сервер сам сливает слой 1 с
        // ForecastRun.trace и отдаёт готовое состояние -- панель больше
        // не опрашивает /v1/session/modeling/forecast и не вычисляет
        // статусы/свёртки сама (минус один запрос и клиентское слияние).
        const traceResp = await apiFetch(progressApiUrl("/trace"), {
          credentials: "include",
        });
        const traceData = traceResp.ok ? await traceResp.json() : null;
        if (cancelled) return;
        // Поля node_statuses/stages аддитивны (N-3): ответ старого
        // бэкенда честно деградирует к пустому состоянию, стадии
        // рендерятся «не начато» из реестра узлов. nodes -- полный
        // узел §3 (PROGR-11), тоже аддитивно. AUDIT-5B: watermark/
        // projection_complete -- позиция и полнота проекции (undefined
        // у старого бэкенда -- метка неполной истории не рендерится).
        setTrace({
          loading: false,
          runId: traceData?.run_id ?? null,
          startedAt: traceData?.started_at ?? null,
          events: traceData?.events ?? [],
          statuses: traceData?.node_statuses ?? {},
          stages: traceData?.stages ?? [],
          nodes: traceData?.nodes ?? [],
          watermark: traceData?.watermark,
          projectionSource: traceData?.projection_source,
          projectionComplete: traceData?.projection_complete,
          // ПРОГР-25-B: признак из того же ответа, что и трасса -- без
          // подмены дефолтами: отсутствующее поле (старый бэкенд/сбой)
          // остаётся undefined и деградирует к контексту в шапке.
          targetColumn: traceData?.target_column,
          targetColumnSource: traceData?.target_column_source,
        });

        // Слой 2 (PROGR-5): статус запуска + чекпоинты для полосы действий
        // (§6.3). run_id известен из слоя 1; деталь недоступна (503/404/сеть)
        // -- кнопки честно disabled (best-effort, панель не роняем).
        const runId: string | null = traceData?.run_id ?? null;
        if (runId) {
          try {
            const runResp = await apiFetch(progressApiUrl(`/runs/${runId}`), {
              credentials: "include",
            });
            const runData = runResp.ok ? await runResp.json() : null;
            if (cancelled) return;
            setRunDetail(
              runData
                ? {
                    status: runData.status ?? null,
                    checkpoints: runData.checkpoints ?? [],
                  }
                : RUN_DETAIL_UNAVAILABLE,
            );
          } catch {
            if (!cancelled) setRunDetail(RUN_DETAIL_UNAVAILABLE);
          }
        } else if (!cancelled) {
          setRunDetail(null);
        }
      } catch {
        // Бэкенд недоступен -- панель остаётся с пустой трассой и
        // прочерками шапки (best-effort, §4.2: трасса вспомогательна).
        if (!cancelled) setTrace((previous) => ({ ...previous, loading: false }));
      }
    };
    void load();

    return () => {
      cancelled = true;
    };
  }, [open, refreshCounter]);

  const handleBackdropClick = useCallback(() => onClose(), [onClose]);
  const handleToggleTrace = useCallback(() => setTraceExpanded((v) => !v), []);
  // N-4: действие полосы обновляет ДАННЫЕ (панель не закрывается).
  const handleBarChanged = useCallback(() => setRefreshCounter((c) => c + 1), []);
  // N-4: «Наставник» открывает/закрывает секцию, панель не трогает.
  const handleToggleMentor = useCallback(() => setMentorOpen((v) => !v), []);

  // ── Признак в шапке (PROGR-25-B) ────────────────────────────────
  // Источник -- /trace (тот же ответ, что у трассы); контекст /current --
  // только аддитивная деградация (поле отсутствует: старый бэкенд /
  // сбой сети -- прежнее поведение N-3). Прочерк «—» -- только при
  // отсутствии датасета (§4-B): при загруженном датасете панель обязана
  // показать либо признак, либо честное «не выбран» со ссылкой.
  const targetDisplay = (() => {
    if (!activeDataset) return { kind: "dash" as const };
    if (trace.targetColumn === undefined) {
      return targetColumn
        ? { kind: "value" as const, value: targetColumn, source: undefined }
        : { kind: "dash" as const };
    }
    if (trace.targetColumn === null) return { kind: "missing" as const };
    return { kind: "value" as const, value: trace.targetColumn, source: trace.targetColumnSource };
  })();

  return (
    <>
      {/* Затемнение фона -- закрывает панель по клику вне неё (§6.1 дословно) */}
      {open && (
        <div className="fixed inset-0 bg-black/20 z-40" onClick={handleBackdropClick} aria-hidden />
      )}

      <aside
        id="progress-drawer"
        aria-hidden={!open}
        style={{ display: open ? undefined : "none" }}
        aria-label="Прогресс исследования"
        className={`fixed top-0 right-0 h-full w-[40rem] max-w-full bg-white shadow-xl z-50 transform transition-transform duration-200 ${
          open ? "translate-x-0" : "translate-x-full"
        } flex flex-col`}
      >
        {!hasOpened ? null : (
          <>
        <div className="flex items-center justify-between px-4 py-3 border-b border-neutral-200">
          <h3 className="font-semibold">Прогресс исследования</h3>
          <button
            onClick={onClose}
            aria-label="Закрыть"
            className="text-neutral-500 hover:text-neutral-900"
          >
            ✕
          </button>
        </div>

        <div className="border-b border-neutral-100 px-4 py-2 text-sm text-neutral-600">
          <p>
            Датасет: {activeDataset?.name ?? "—"} · Признак:{" "}
            <span data-testid="progress-target-column">
              {targetDisplay.kind === "dash" && "—"}
              {targetDisplay.kind === "missing" && "не выбран"}
              {targetDisplay.kind === "value" &&
                `${targetDisplay.value}${targetDisplay.source === "auto" ? " (авто)" : ""}`}
            </span>
            {targetDisplay.kind === "missing" && (
              <>
                {" — "}
                {/* Селектор исследуемого признака -- на «Загрузке»;
                    переход закрывает панель, чтобы селектор был виден. */}
                <Link
                  href="/upload"
                  onClick={onClose}
                  className="text-brand hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-1"
                >
                  выбрать
                </Link>
              </>
            )}
            {openedDate && <span> · {openedDate}</span>}
          </p>
          <p className="mt-0.5 text-xs text-neutral-500">
            Запуск:{" "}
            <span className="font-mono">{trace.runId ?? "—"}</span>
            {trace.startedAt && <span> · {startedAgoLabel(trace.startedAt)}</span>}
            {/* AUDIT-5B (PR-8): проекция из хвоста сессии (слой 2 недоступен /
                запуск не найден) -- честное предупреждение, хвост не выдаётся
                за полную историю. undefined (старый бэкенд) -- прежний рендер. */}
            {trace.projectionComplete === false && (
              <span className="text-amber-600">
                {" "}
                · история неполна: долговременный слой недоступен, показан
                хвост текущей сессии
              </span>
            )}
          </p>
        </div>

        {/* Полоса действий (§6.3): «Пауза»/«Сохранить точку»/«Наставник →»
            (PROGR-6, слот §6.2); без запуска не рендерится -- действиям
            запуска неоткуда взяться. */}
        {trace.runId && (
          <ProgressCheckpointBar
            runId={trace.runId}
            status={runDetail?.status ?? null}
            lastEvent={lastCheckpointableEvent(trace.events)}
            checkpoints={runDetail?.checkpoints ?? []}
            onChanged={handleBarChanged}
            mentorOpen={mentorOpen}
            onToggleMentor={handleToggleMentor}
          />
        )}

        {/* DOCLOG-4 (спека §12.1): «Из Прогресса -- Открыть отчёт истории»
            и переход к документам; открытие раздела не меняет степпер и
            не создаёт документ фактом открытия. Ссылка только при запуске
            (run_id трассы); паттерн ссылок панели -- onClose сохранён. */}
        {trace.runId && (
          <div className="px-4 pb-2">
            <Link
              href={`/documentation?run=${encodeURIComponent(trace.runId)}`}
              onClick={onClose}
              className="text-sm text-brand hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-1"
            >
              Открыть отчёт истории →
            </Link>
          </div>
        )}

        {/* Секция «Наставник» (§6.2/§7.1) -- внутри панели, N-4. */}
        {trace.runId && mentorOpen && <MentorPanel runId={trace.runId} />}

        <div className="overflow-y-auto flex-1 min-h-0 feed-scroll">
          <ProgressStageFlow
            statuses={trace.statuses}
            stages={trace.stages}
            nodes={trace.nodes}
          />

          <div className="px-4 pb-2">
            <button
              type="button"
              onClick={handleToggleTrace}
              aria-expanded={traceExpanded}
              className="text-sm text-neutral-600 hover:text-neutral-900"
            >
              Развернуть трассу {traceExpanded ? "▴" : "▾"}
            </button>
          </div>

          {traceExpanded && <ProgressTraceLog events={trace.events} />}
        </div>
          </>
        )}
      </aside>
    </>
  );
}
