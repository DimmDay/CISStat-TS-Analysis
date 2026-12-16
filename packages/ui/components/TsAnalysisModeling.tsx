"use client";
import { scientificErrorMessage } from "../lib/scientificErrors";
import { apiFetch } from "../lib/browserTransport";

// packages/ui/components/TsAnalysisModeling.tsx
//
// ОБЩИЙ компонент фичи «Моделирование» — используется И embedded-,
// И standalone-приложением. 3-колоночный лейаут (как TsAnalysisEDA).
//
// Компоновка:
//   [Левая ~240px]       [Центр flex-1]          [Правая ~320px]
//   Modeling              Описание                Панель управления
//   Контекст hand-off     [таблица кандидатов]    модели с бейджами
//   4/11 ░░░             [метрики-сводка]        [Метрики и алгоритм]
//   ┌─Определение──○─┐   [фильтр по уровню]     [Полный пайплайн]
//   ├─Структура───○─┤                           [Запустить бэктест]
//   └──────────────┘
//
// UI-MODELING-HDR-1 (2026-10-15): заголовки колонок 3-колоночного layout
// («Моделирование», «Описание», «Панель управления») приведены к единому
// виду по паттерну UI-PREPR-HDR-1 «Предобработки» (UI-VALIDATION-HDR-1
// «Валидации» / UI-UPLOAD-HDR-1 «Загрузки» / UI-EDA-HDR-1 EDA): строка
// flex items-center gap-2 + lucide-иконка (FlaskConical/Info/Settings,
// size 16, text-brand, aria-hidden) + заголовок text-lg font-semibold
// text-neutral-800; низы заголовков колонок на одной горизонтали (pt-1
// обеих aside убран). Modeling НЕ имеет окон «Обзор»/«Мастер» в
// центральной колонке -- описание ЕДИНОЕ текстовое поле, чья подпись
// (descriptionSubtitle) переключается между остановкой/справкой/
// операциями, поэтому заголовок центральной колонки ВСЕГДА «Описание»
// с иконкой Info -- режимных Eye/Wrench в этой вкладке нет. Пин
// контракта: modeling-column-headers-unified.test.tsx.
//
// FIX-MODELING-TITLE-1 (2026-10-15): в h2 левой колонки при переносе на
// строку-паттерн случайно попал англ. «Modeling» -- текст заголовка
// ИЗМЕНИЛСЯ, хотя контракт UI-MODELING-HDR-1 требует неизменности текстов
// (легаси-пин TsAnalysisModeling.test.tsx «renders the module title»
// ждёт «Моделирование»; имя модуля «Моделирование» используется по всей
// платформе: TasksHub «Перейти к этапу Моделирование», TaskCard,
// task-stops, реестр знаний). Восстановлен текст «Моделирование»,
// пин unified-теста скорректирован на то же имя.
//
// UI-MODELING-HDR-2 (2026-10-15, постановка тимлида): заголовок левой
// колонки «Моделирование» переименован в "Modeling" ПО ПРЯМОМУ УКАЗАНИЮ
// -- мотив FIX-MODELING-TITLE-1 снят: там текст изменился СЛУЧАЙНО без
// обновления пинов, здесь переименование ОСОЗНАННОЕ, все 4 пин-точки
// обновлены синхронно (легаси-пин «renders the module title» + 3 запроса
// unified-сюита). Модульное имя «Моделирование» на других поверхностях
// (TasksHub, TaskCard, task-stops, реестр знаний, навигация, прогресс)
// НЕ менялось -- вне скоупа постановки; зеркально UI-EDA-HDR-2
// («Exploration»). Прецедент EN-заголовков левых колонок:
// «Preprocessing», «Data Quality», «Exploration".

import {
  useState,
  useRef,
  useEffect,
  useCallback,
} from "react";
// Иконки заголовков layout (UI-MODELING-HDR-1, паттерн UI-PREPR-HDR-1
// «Предобработки» / UI-EDA-HDR-1 EDA): FlaskConical -- левая колонка
// («моделирование» -- экспериментальная подгонка моделей; семантически
// отличима от FileText «Загрузки», ShieldCheck «Валидации»,
// SlidersHorizontal «Предобработки», Telescope EDA), Info -- блок
// «Описание» (как во всех вкладках), Settings -- «Панель управления»
// (тот же значок, что в «Валидации»/«Предобработке»/EDA). Плюс прежние
// BadgeCheck/ChevronDown/ChevronUp/RefreshCw/Filter/Loader2 (бейджи,
// шевроны, перезагрузка пула, фильтр, спиннеры). FlaskConical/Info/
// Settings присутствуют в lucide-react 0.427.0 (проверено node-пробой).
import { BadgeCheck, ChevronDown, ChevronUp, RefreshCw, Filter, Loader2, FlaskConical, Info, Settings } from "lucide-react";
import { Button } from "./Button";
import { StepperNextModuleButton } from "./StepperNextModuleButton";
import { Metric } from "./Metric";
import { BacktestComparisonChart } from "./BacktestComparisonChart";
// PGV-12: «Скачать PNG» панельных метрик (html_table -- печать из
// frozen данных, freeze в момент ответа POST /panel/backtest).
import {visualSourceIdentityFromHeaders, type VisualSourceIdentity} from "../lib/visualExports";
import { VisualExportButton } from "./VisualExportButton";
import { BacktestOofChart } from "./BacktestOofChart";
import { StatusIcon, type CheckStatus } from "./StatusIcon";
import {
  type ModelCandidate,
  type CandidatesResponse,
  type ApplicabilityLevel,
  type BacktestResponse,
  type ModelingContext,
  type ModelingExecutionScope,
  type ModelAction,
  type TargetColumnResponse,
  APPLICABILITY_LABEL,
  APPLICABILITY_BADGE,
  MODEL_FAMILIES,
  PIPELINE_STAGES,
} from "../lib/modeling";
import { useAppShell } from "../context/AppShellContext";
import { getApiBase } from "../lib/apiClient";
import { ModelingTraceabilityOverview } from "./ModelingTraceabilityOverview";
import { ModelingWorkflowOverview } from "./ModelingWorkflowOverview";
import { describeNode } from "../lib/knowledge/knowledge";

// ── Константы ──────────────────────────────────────────────────

// В проде -- ОТНОСИТЕЛЬНЫЙ путь "/api" (Next.js rewrite проксирует на
// бэкенд). НЕ дёргаем NEXT_PUBLIC_API_URL напрямую -- иначе обойдём
// прокси и потеряем first-party cookie (см. lib/apiClient.ts::getApiBase).
const API_BASE = getApiBase();

const FREQUENCY_LABELS: Record<string, string> = {
  D: "Дневная",
  W: "Недельная",
  M: "Месячная",
  Q: "Квартальная",
  Y: "Годовая",
};

const VALIDATION_STRATEGY_LABELS: Record<string, string> = {
  expanding: "Expanding",
  sliding: "Sliding",
  single: "Single holdout",
};

// ── Утилита для рендера detail ошибок (Task 14 fix) ──────────────
// FastAPI/Pydantic v2 возвращает ошибки ДВУХ форм:
//   1. HTTPException(detail="строка") → detail = "строка" → просто вернуть
//   2. Pydantic validation error → detail = [{loc:[...], msg:..., type:...}, ...]
//      → если просто сделать String(arr), получим "[object Object],[object Object]"
//      (это и было причиной бага в UI до Task 14 fix).
//   3. Массив строк (редкий случай) — джойним.
//
// Эта функция нормализует все три случая в человекочитаемую строку.
function formatErrorDetail(detail: unknown): string | null {
  const policyMessage = scientificErrorMessage(detail);
  if (policyMessage !== null) return policyMessage;
  if (detail == null) return null;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    // Каждый элемент — объект с полями {loc, msg, type} (Pydantic v2)
    const parts = detail.map((item) => {
      if (typeof item === "string") return item;
      if (item && typeof item === "object") {
        const itemObj = item as Record<string, unknown>;
        const rawLoc = itemObj.loc;
        const locArr = Array.isArray(rawLoc)
          ? (rawLoc as unknown[]).map((x) => String(x))
          : null;
        const msg = itemObj.msg;
        if (locArr && typeof msg === "string") {
          return `${locArr.join(".")}: ${msg}`;
        }
        if (typeof msg === "string") return msg;
      }
      try {
        return JSON.stringify(item);
      } catch {
        return String(item);
      }
    });
    return parts.filter(Boolean).join("; ");
  }
  // Неожиданный тип (число, объект без array) — stringify
  try {
    return JSON.stringify(detail);
  } catch {
    return String(detail);
  }
}

// ── Справка по целям модуля «Моделирование» ────────────────────




type DescriptionSection =
  | "metrics"
  | "pipeline"
  | "backtest"
  | "scope"
  | "help"
  | null;

// ── Компонент ──────────────────────────────────────────────────

export function TsAnalysisModeling() {
  // ── Контекст: активный датасет ──
  const { activeDataset } = useAppShell();

  // ── Состояние ──
  const [candidates, setCandidates] = useState<ModelCandidate[]>([]);
  const [catalog, setCatalog] = useState<ModelCandidate[]>([]);
  const [statistics, setStatistics] = useState<{
    total_candidates: number;
    by_level: Record<string, number>;
    total_models_in_spec: number;
    runnable_candidates?: number;
    catalog_only_candidates?: number;
    blocked_candidates?: number;
  } | null>(null);
  const [specVersion, setSpecVersion] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasFetched, setHasFetched] = useState(false);

  // UI-состояние
  const [activeStageId, setActiveStageId] = useState("candidate_generation");
  const [activeFamilyId, setActiveFamilyId] = useState<string | null>(null);
  const [activeCandidateId, setActiveCandidateId] = useState<string | null>(
    null
  );
  const [levelFilter, setLevelFilter] = useState<string>("all");
  const [availabilityFilter, setAvailabilityFilter] = useState<"runnable" | "production" | "all">("runnable");
  // null — каноническое описание активной остановки. Любая операция
  // временно замещает его и всегда имеет явный путь возврата.
  const [descriptionSection, setDescriptionSection] = useState<DescriptionSection>(null);
  const [descriptionExpanded, setDescriptionExpanded] = useState(false);
  const [hasOverflow, setHasOverflow] = useState(false);
  const descRef = useRef<HTMLDivElement>(null);

  // ── Бэктест ──
  const [candidateIdentity, setCandidateIdentity] = useState<VisualSourceIdentity | null>(null);
  const [backtestResults, setBacktestResults] = useState<
    Record<string, BacktestResponse>
  >({});
  const [backtestLoading, setBacktestLoading] = useState(false);
  const [backtestError, setBacktestError] = useState<string | null>(null);
  const [executionScope, setExecutionScope] = useState<ModelingExecutionScope | null>(null);
  const [exclusionReason, setExclusionReason] = useState("");

  // ── Read-only target_column (мост Upload/EDA → Modeling) ──
  // Модуль читает уже подтверждённую цель из session API, но не
  // меняет её: POST здесь сбросил бы upstream-паспорта и artifacts.
  const [targetColumn, setTargetColumn] = useState<string | null>(null);
  const [hasDataset, setHasDataset] = useState(false);
  const [targetColumnLoading, setTargetColumnLoading] = useState(false);
  const [targetColumnError, setTargetColumnError] = useState<string | null>(
    null
  );

  // Канонический hand-off EDA → Modeling — единственный источник
  // профиля, валидационного плана и checkpoint для расчётов.
  const [modelingContext, setModelingContext] = useState<ModelingContext | null>(null);
  const [modelingContextError, setModelingContextError] = useState<string | null>(null);

  // Первый render происходит до useEffect/fetchModelingContext, поэтому один
  // isLoading (он включается только внутри fetchCandidates) оставлял кадр со
  // «Сравнением бэктестов». Держим bootstrap активным от самого первого
  // render до результата Движка применимости. Неготовый EDA hand-off и ошибки
  // завершают ожидание и передают управление предметным gate/error-состояниям.
  const isApplicabilityBootstrapping = !hasFetched
    && !error
    && !modelingContextError
    && (modelingContext === null || modelingContext.ready === true);

  // ── Завершённые стадии пайплайна ──
  const [completedStages, setCompletedStages] = useState<Set<string>>(new Set<string>());
  const modelingStateRequestRef = useRef<Promise<void> | null>(null);

  const fetchModelingState = useCallback((): Promise<void> => {
    if (modelingStateRequestRef.current) return modelingStateRequestRef.current;
    const pending = (async () => {
      try {
        const response = await apiFetch(`${API_BASE}/v1/session/modeling/state`, {
          credentials: "include",
        });
        if (!response.ok) return;
        const body = await response.json();
        if (body?.pipeline) {
          setCompletedStages(new Set(
            Object.entries(body.pipeline)
              .filter(([, status]) => status === "done")
              .map(([stage]) => stage),
          ));
        }
        if (body?.artifacts?.backtests) {
          setBacktestResults(Object.fromEntries(Object.entries(body.artifacts.backtests).map(([id, value]) => [id, {...(value as BacktestResponse), visualIdentity: visualSourceIdentityFromHeaders(response.headers)}])));
        }
        if (body?.artifacts?.execution_scope) {
          setExecutionScope(body.artifacts.execution_scope as ModelingExecutionScope);
        }
      } catch {
        // Контекст остаётся рабочим; state boot можно повторить после операции.
      }
    })();
    modelingStateRequestRef.current = pending;
    void pending.finally(() => {
      if (modelingStateRequestRef.current === pending) {
        modelingStateRequestRef.current = null;
      }
    });
    return pending;
  }, []);

  const fetchModelingContext = useCallback(async () => {
    setModelingContextError(null);
    try {
      const response = await apiFetch(`${API_BASE}/v1/session/modeling/context`, {
        credentials: "include",
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) {
        setModelingContextError(formatErrorDetail(body.detail) || `HTTP ${response.status}`);
        setModelingContext(null);
        return;
      }
      if (body?.profile && body?.checkpoint && body?.validation_strategy) {
        const context = {...body, visualIdentity: visualSourceIdentityFromHeaders(response.headers)} as ModelingContext;
        if (context.ready) {
          // GET state may persist a Redis artifact migration.  Finish that
          // optimistic write before POST candidates starts from this context.
          await fetchModelingState();
          setCompletedStages((previous) => {
            const next = new Set(previous);
            next.add("problem_definition");
            next.add("data_structure");
            next.add("constraint_mapping");
            return next;
          });
        }
        setModelingContext(context);
        setModelingContextError(null);
        return;
      }
      setModelingContext(null);
      setModelingContextError("Ответ EDA hand-off не содержит полный контекст.");
    } catch (reason) {
      setModelingContext(null);
      setModelingContextError(reason instanceof Error ? reason.message : "Контекст моделирования недоступен");
    }
  }, [fetchModelingState]);

  // ── Read-only target_column из сессии ──
  // Modeling только показывает уже подтверждённую upstream-цель. Изменение
  // target здесь запрещено: POST сбросил бы паспорта, EDA hand-off и все
  // Modeling artifacts.
  const fetchTargetColumn = useCallback(async () => {
    setTargetColumnLoading(true);
    setTargetColumnError(null);
    try {
      const res = await apiFetch(`${API_BASE}/v1/session/target-column`, {
        method: "GET",
        credentials: "include", // cookie сессии обязателен (см. apiClient.ts)
      });
      if (!res.ok) {
        const errBody = await res.json().catch(() => ({}));
        throw new Error(
          formatErrorDetail(errBody.detail) || `HTTP ${res.status}: ${res.statusText}`
        );
      }
      const data: TargetColumnResponse = await res.json();
      setTargetColumn(data.target_column);
      setHasDataset(data.has_dataset);
    } catch (err) {
      // Ошибка чтения target_column не подменяется синтетическим рядом.
      setTargetColumnError(
        err instanceof Error ? err.message : "Не удалось получить колонки"
      );
    } finally {
      setTargetColumnLoading(false);
    }
  }, []);

  // datasetId различает повторную загрузку одноимённого файла. Имя остаётся
  // fallback для старого AppShell-контракта.
  const activeDatasetKey = activeDataset?.datasetId ?? activeDataset?.name;
  useEffect(() => {
    // Не показываем цель, контекст и результаты предыдущего
    // dataset, пока session API повторно не подтвердит hand-off.
    setTargetColumn(null);
    setHasDataset(false);
    setModelingContext(null);
    setModelingContextError(null);
    setCandidates([]);
    setCatalog([]);
    setStatistics(null);
    setBacktestResults({});
    setError(null);
    setBacktestError(null);
    setExecutionScope(null);
    setExclusionReason("");
    setActiveCandidateId(null);
    setHasFetched(false);
    setCompletedStages(new Set<string>());
    void fetchTargetColumn();
    void fetchModelingContext();
  }, [activeDatasetKey, fetchTargetColumn, fetchModelingContext]);

  // ── Fetch кандидатов ──
  // Профиль формируется на сервере из подтверждённого EDA hand-off.
  // Ручной профиль и синтетический fallback в рабочий контур не попадают.
  const fetchCandidates = useCallback(async () => {
    if (modelingContext?.ready !== true) {
      setError("Подтвердите финальный паспорт «Для моделирования» на вкладке EDA.");
      return;
    }
    setIsLoading(true);
    setError(null);
    try {
      const res = await apiFetch(`${API_BASE}/v1/session/modeling/candidates`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          min_level: "CONDITIONALLY_APPLICABLE",
          strategy: modelingContext.validation_strategy.strategy || "expanding",
          horizon: Number(modelingContext.validation_strategy.horizon || 12),
          n_splits: Number(modelingContext.validation_strategy.n_splits || 5),
          gap: Number(modelingContext.validation_strategy.gap || 0),
          train_window: Number(modelingContext.validation_strategy.train_window || 60),
        }),
      });
      if (!res.ok) {
        const errBody = await res.json().catch(() => ({}));
        throw new Error(
          formatErrorDetail(errBody.detail) || `HTTP ${res.status}: ${res.statusText}`
        );
      }
      const data: CandidatesResponse = await res.json();
      setCandidateIdentity(visualSourceIdentityFromHeaders(res.headers));
      const baselineRes = await apiFetch(`${API_BASE}/v1/session/modeling/baselines`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
      });
      if (!baselineRes.ok) {
        const errBody = await baselineRes.json().catch(() => ({}));
        throw new Error(
          formatErrorDetail(errBody.detail)
          || `Baseline bootstrap: HTTP ${baselineRes.status}: ${baselineRes.statusText}`
        );
      }
      const baselineData = await baselineRes.json() as {
        backtests: Record<string, BacktestResponse>;
      };
      if (!baselineData.backtests || Object.keys(baselineData.backtests).length === 0) {
        throw new Error("Baseline bootstrap завершён без рассчитанных моделей.");
      }
      setCandidates(data.candidates);
      setCatalog(data.catalog ?? data.candidates);
      setStatistics(data.statistics);
      setSpecVersion(data.spec_version);
      setBacktestResults((previous) => ({ ...previous, ...baselineData.backtests }));
      setCompletedStages((previous) => {
        const next = new Set(previous);
        next.add("candidate_generation");
        return next;
      });
      void fetchModelingState();
      setHasFetched(true);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Неизвестная ошибка запроса"
      );
    } finally {
      setIsLoading(false);
    }
  }, [modelingContext, fetchModelingState]);

  // ── Авто-fetch только после успешного EDA hand-off ──
  useEffect(() => {
    if (modelingContext?.ready) void fetchCandidates();
  }, [modelingContext?.fingerprint]); // eslint-disable-line react-hooks/exhaustive-deps

  // ── Продвижение пайплайна при загрузке пула ──
  useEffect(() => {
    if (hasFetched && candidates.length > 0) {
      setCompletedStages((prev) => {
        const next = new Set(prev);
        next.add("candidate_generation");
        return next;
      });
    }
  }, [hasFetched, candidates.length]);

  // ── Запуск бэктеста ──
  // Маршрут читает канонический, отсортированный по дате ряд из checkpoint.
  // Синтетический fallback намеренно запрещён.
  const runBacktest = useCallback(
    async (modelId: string) => {
      const candidate = catalog.find((item) => item.model_id === modelId);
      if (!candidate?.available_actions.includes("backtest")) {
        setBacktestError(candidate?.blocking_reason || "Production backtest для модели недоступен.");
        return;
      }
      if (modelingContext?.ready !== true) {
        setBacktestError("Бэктест заблокирован: нет подтверждённого EDA hand-off.");
        return;
      }
      setBacktestLoading(true);
      setBacktestError(null);
      try {
        const res = await apiFetch(`${API_BASE}/v1/session/modeling/backtest`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "include", // cookie сессии — для чтения target_column
          body: JSON.stringify({ model_id: modelId }),
        });
        if (!res.ok) {
          const errBody = await res.json().catch(() => ({}));
          throw new Error(
            formatErrorDetail(errBody.detail) || `HTTP ${res.status}: ${res.statusText}`
          );
        }
        const data: BacktestResponse = await res.json();
        if (data.data_source !== "session") {
          throw new Error("Нарушена трассируемость: backend вернул не сессионный ряд.");
        }
        setBacktestResults((prev) => ({ ...prev, [modelId]: data }));
        void fetchModelingState();
      } catch (err) {
        setBacktestError(
          err instanceof Error ? err.message : "Ошибка бэктеста"
        );
      } finally {
        setBacktestLoading(false);
      }
    },
    [catalog, modelingContext, fetchModelingState]
  );

  const decideBacktestScope = useCallback(async (modelId: string, decision: "exclude" | "include") => {
    setBacktestError(null);
    try {
      const reason = decision === "exclude" ? exclusionReason.trim() : undefined;
      if (decision === "exclude" && (!reason || reason.length < 3)) {
        setBacktestError("Укажите причину исключения модели из comparison.");
        return;
      }
      const response = await apiFetch(`${API_BASE}/v1/session/modeling/backtest/exclude`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ model_id: modelId, decision, reason, acknowledge: decision === "exclude" }),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(formatErrorDetail(body.detail) || `HTTP ${response.status}`);
      setExclusionReason("");
      await fetchModelingState();
    } catch (reason) {
      setBacktestError(reason instanceof Error ? reason.message : "Не удалось изменить execution scope");
    }
  }, [exclusionReason, fetchModelingState]);

  // ── Collapse/Expand description ──
  useEffect(() => {
    setDescriptionExpanded(false);
  }, [activeStageId, descriptionSection]);

  const handleOutsideClick = useCallback((e: MouseEvent) => {
    if (descRef.current && !descRef.current.contains(e.target as Node)) {
      setDescriptionExpanded(false);
    }
  }, []);
  useEffect(() => {
    if (descriptionExpanded) {
      document.addEventListener("mousedown", handleOutsideClick);
      return () => document.removeEventListener("mousedown", handleOutsideClick);
    }
  }, [descriptionExpanded, handleOutsideClick]);

  // ── Overflow detection ──
  useEffect(() => {
    const el = descRef.current;
    if (!el) return;
    const checkOverflow = () => {
      setHasOverflow(el.scrollHeight > el.clientHeight + 2);
    };
    checkOverflow();
    const observer = new ResizeObserver(checkOverflow);
    observer.observe(el);
    return () => observer.disconnect();
  }, [activeStageId, descriptionSection, catalog]);

  // ── Фильтрация и группировка ──
  const visibleModels = availabilityFilter === "all"
    ? catalog
    : availabilityFilter === "production"
      ? catalog.filter((candidate) => candidate.platform_status === "ready")
      : candidates;
  const filteredCandidates = visibleModels.filter((c) => {
    if (availabilityFilter === "runnable" && !c.available_actions.includes("backtest")) return false;
    if (levelFilter !== "all" && c.level !== levelFilter) return false;
    return true;
  });

  // Группировка по семействам
  const candidatesByFamily = MODEL_FAMILIES.map((fam) => ({
    ...fam,
    models: filteredCandidates.filter((c) => c.family_id === fam.id),
  })).filter((fam) => fam.models.length > 0);

  // Активный кандидат
  const activeCandidate = catalog.find(
    (c) => c.model_id === activeCandidateId
  );

  useEffect(() => {
    if (activeCandidateId && !filteredCandidates.some((item) => item.model_id === activeCandidateId)) {
      setActiveCandidateId(null);
      setDescriptionSection(null);
    }
  }, [activeCandidateId, availabilityFilter, levelFilter, filteredCandidates]);

  // Пайплайн — динамические статусы на основе completedStages
  const dynamicStages = PIPELINE_STAGES.map((s) => {
    if (completedStages.has(s.id)) return { ...s, status: "done" as const };
    // Первая не-done стадия — active
    const firstNotDone = PIPELINE_STAGES.find(
      (st) => !completedStages.has(st.id)
    );
    if (firstNotDone && firstNotDone.id === s.id)
      return { ...s, status: "active" as const };
    return { ...s, status: "pending" as const };
  });
  const doneStages = dynamicStages.filter((s) => s.status === "done").length;
  const progressPct = Math.round(
    (doneStages / dynamicStages.length) * 100
  );

  const activeStage = PIPELINE_STAGES.find((stage) => stage.id === activeStageId)
    ?? PIPELINE_STAGES[0];
  // Описание активной стадии графа — из единого реестра справки (Шаг 3,
  // ревизия 2026-09-22: describeNode по (stage_id, node_id, facet); паритет
  // миграции застрахован фиксстурой help-parity.fixture.json, §13)
  const activeStageDescription =
    describeNode("modeling", activeStageId, "stage_overview") ??
    describeNode("modeling", "problem_definition", "stage_overview");

  // Контекстное описание: активная остановка → выбранная операция → возврат.
  // Динамические описания кандидатов/операций вычисляются из фактов рантайма
  // (не методологический контент — не мигрируют); статические тексты — из реестра.
  const descriptionContent = (() => {
    if (descriptionSection === "help") {
      return describeNode("modeling", null, "module_help")?.text ?? null;
    }
    if (!descriptionSection) return activeStageDescription?.text ?? null;
    if (descriptionSection === "metrics") {
      if (activeCandidate) {
        return `Метрики и алгоритм: ${activeCandidate.model_name}\n\nСемейство: ${activeCandidate.family_id}\nУровень применимости: ${APPLICABILITY_LABEL[activeCandidate.level as ApplicabilityLevel]}\nСтатус исполнения: ${activeCandidate.available_actions.includes("backtest") ? "production backtest готов" : "только методологический каталог"}\n${activeCandidate.blocking_reason || ""}\n${activeCandidate.rule_id ? `Правило: ${activeCandidate.rule_id}` : ""}\n${activeCandidate.message}\n\nАлгоритм: движок применимости оценивает 24 правила (5 forbidden, 7 discouraged, 5 conditional, 7 preferred) и определяет наивысший уровень применимости модели для данного профиля данных. Статус исполнения формируется отдельно из реестра реальных backend-dispatch.`;
      }
      return `Метрики и алгоритм: Пул кандидатов\n\nАлгоритм формирования пула:\n1. Применить 24 правила применимости ко всем 24 моделям\n2. Отфильтровать по минимальному уровню (≥ CONDITIONALLY_APPLICABLE)\n3. Baseline-модели включаются всегда\n4. Сортировка по рангу уровня (RECOMMENDED → CONDITIONALLY_APPLICABLE → NOT_RECOMMENDED)`;
    }
    if (descriptionSection === "backtest") {
      return activeCandidate
        ? `Запуск бэктеста: ${activeCandidate.model_name}\n\nОперация рассчитывает фактические OOF-прогнозы на каноническом BacktestPlan из EDA. Предобработка обучается отдельно внутри train-части каждого fold; метрики возвращаются на исходной шкале.\n\nПовторный запуск заменит текущий backtest этой модели и потребует актуализировать зависящие от него диагностику, сравнение и выбор.`
        : activeStageDescription?.text ?? null;
    }
    if (descriptionSection === "scope") {
      return activeCandidate
        ? `Execution scope: ${activeCandidate.model_name}\n\nИсключение разрешает продолжить сравнение без ещё не рассчитанной модели, но требует явной причины и подтверждения. Возврат модели в scope снова делает её бэктест обязательным.\n\nРешение сохраняется в сессии и остаётся видимым в трассе моделирования.`
        : activeStageDescription?.text ?? null;
    }
    if (activeCandidate?.stage_capabilities) {
      const labels: Record<string, string> = Object.fromEntries(
        PIPELINE_STAGES.map((stage) => [stage.id, stage.label]),
      );
      const lines = Object.entries(activeCandidate.stage_capabilities).map(([stage, capability]) => (
        `${labels[stage] ?? stage}: ${capability.status}${capability.required ? " · required" : ""} — ${capability.reason}`
      ));
      return `Полный пайплайн: ${activeCandidate.model_name}\n\nCapability contract по 11 стадиям:\n${lines.join("\n")}\n\nСтатус capability не подменяет execution status: завершённость вычисляется по полному session scope.`;
    }
    return `Полный пайплайн: Моделирование\n\n1. Определение задачи → 2. Структура данных → 3. Ограничения → 4. Пул кандидатов → 5. Baseline → 6. Бэктест → 7. Тюнинг → 8. Диагностика → 9. Сравнение → 10. Выбор модели → 11. Model Card\n\nВход: checkpoint modeling_entry и трасса 30 источников. Синтетические метрики в рабочем session-контуре запрещены.`;
  })();

  const descriptionSubtitle = (() => {
    if (descriptionSection === "help")
      return "Справка — Цели модуля и результаты моделирования";
    if (!descriptionSection) return `Остановка · ${activeStage.label}`;
    if (descriptionSection === "metrics")
      return activeCandidate
        ? `Операция · Метрики и алгоритм — ${activeCandidate.model_name}`
        : "Операция · Метрики и алгоритм — Пул кандидатов";
    if (descriptionSection === "backtest")
      return `Операция · ${backtestResults[activeCandidate?.model_id ?? ""] ? "Пересчитать бэктест" : "Запустить бэктест"}${activeCandidate ? ` — ${activeCandidate.model_name}` : ""}`;
    if (descriptionSection === "scope")
      return `Операция · Execution scope${activeCandidate ? ` — ${activeCandidate.model_name}` : ""}`;
    return `Операция · Полный пайплайн${activeCandidate ? ` — ${activeCandidate.model_name}` : ""}`;
  })();

  const descriptionTestId = descriptionSection === null
    ? "description-stage"
    : descriptionSection === "help"
      ? "description-help"
      : "description-operation";

  const contextProfile = modelingContext?.profile;
  const validationStrategy = modelingContext?.validation_strategy;
  const rawDateColumn = validationStrategy?.order_column;
  const dateColumn = typeof rawDateColumn === "string" ? rawDateColumn : "—";
  const frequencyLabel = contextProfile
    ? FREQUENCY_LABELS[contextProfile.frequency] ?? contextProfile.frequency
    : "—";
  const strategyLabel = validationStrategy
    ? VALIDATION_STRATEGY_LABELS[validationStrategy.strategy] ?? validationStrategy.strategy
    : "—";
  const seasonalPeriods = contextProfile?.seasonal_periods ?? [];

  // ── Рендер ──
  return (
    <div className="flex gap-6">
      {/* ══ ЛЕВАЯ КОЛОНКА: read-only контекст + прогресс + степпер ══ */}
      {/* Офсет pt-1 УБРАН (UI-MODELING-HDR-1): строка заголовка -- первая
          ветка колонки, низы заголовков трёх колонок на одной горизонтали
          (как в «Загрузке»/«Валидации»/«Предобработке»/EDA). */}
      <aside className="w-60 shrink-0 flex flex-col gap-3">
        {/* Заголовок модуля + справка */}
        {/* Единый вид заголовков (UI-MODELING-HDR-1, паттерн UI-PREPR-HDR-1
            «Предобработки» / UI-EDA-HDR-1 EDA): строка flex items-center
            gap-2 + иконка FlaskConical («моделирование» -- экспериментальная
            подгонка моделей, size 16, text-brand, aria-hidden) + h2 text-lg
            font-semibold text-neutral-800 (растяжение flex-1 min-w-0
            прижимает кнопку «Справка» к правому краю узкой колонки --
            раньше здесь был justify-between без иконки; truncate --
            защита узкой колонки, кнопка -- shrink-0). Пин контракта:
            modeling-column-headers-unified.test.tsx. */}
        <div className="mb-1">
          <div className="flex items-center gap-2">
            <FlaskConical size={16} className="text-brand" aria-hidden="true" />
            <h2 className="text-lg font-semibold text-neutral-800 truncate min-w-0 flex-1">
              Modeling
            </h2>
            <button
              onClick={() =>
                setDescriptionSection((prev) =>
                  prev === "help" ? null : "help"
                )
              }
              className={`shrink-0 text-xs px-2 py-1 rounded transition-colors ${
                descriptionSection === "help"
                  ? "bg-brand text-white"
                  : "bg-brand-light text-neutral-700 hover:bg-brand-light/80"
              }`}
            >
              Справка
            </button>
          </div>
          <p className="text-[11px] text-neutral-500 mt-0.5">
            Выбор модели для прогнозирования
          </p>
        </div>

        {/* ── Канонический read-only контекст EDA → Modeling ── */}
        <div
          className="space-y-2 rounded-lg border border-neutral-200 bg-neutral-50/70 p-2.5"
          data-testid="modeling-context-summary"
        >
          <div className="flex items-center justify-between">
            <p className="text-[11px] font-semibold text-neutral-700">
              Контекст моделирования
            </p>
            <span className={`rounded px-1.5 py-0.5 text-[9px] font-medium ${
              modelingContext?.ready
                ? "bg-brand-light text-brand"
                : "bg-amber-100 text-amber-800"
            }`}>
              {modelingContext?.ready
                ? "EDA hand-off"
                : modelingContext
                  ? "есть ограничения"
                  : "ожидает EDA"}
            </span>
          </div>

          {/* Визуально сохраняем селектор, но его значение является фактом
              upstream-контракта и никогда не редактируется в Modeling. */}
          <div
            className="border-t border-neutral-200 pt-2"
            data-testid="target-column-block"
          >
            <div className="flex items-center justify-between mb-0.5">
              <label className="text-[10px] text-neutral-500 font-medium">
                Целевая колонка
              </label>
              {targetColumnLoading && (
                <Loader2
                  size={10}
                  className="animate-spin text-neutral-400"
                  data-testid="target-column-loading"
                />
              )}
            </div>
            <select
              value={targetColumn ?? ""}
              disabled
              aria-label="Целевая колонка — только чтение"
              className="w-full rounded border border-neutral-300 bg-neutral-100 px-2 py-1 text-xs text-neutral-600 disabled:cursor-not-allowed disabled:opacity-100"
              data-testid="target-column-select"
            >
              {targetColumn ? (
                <option value={targetColumn}>{targetColumn}</option>
              ) : (
                <option value="">
                  {hasDataset ? "Цель не выбрана" : "Нет активного датасета"}
                </option>
              )}
            </select>
            <p className="mt-0.5 text-[9px] text-neutral-500">
              Зафиксирована предыдущими этапами; изменение выполняется до EDA hand-off.
            </p>

            {targetColumnError && (
              <p
                className="text-[10px] text-red-600 mt-0.5"
                data-testid="target-column-error"
              >
                {targetColumnError}
              </p>
            )}
          </div>

          {modelingContext && contextProfile && validationStrategy ? (
            <>
              <dl className="grid grid-cols-2 gap-x-2 gap-y-1 border-t border-neutral-200 pt-2 text-[10px]">
                <div>
                  <dt className="text-neutral-500">Наблюдений</dt>
                  <dd className="font-semibold text-neutral-800" data-testid="context-observations">
                    {contextProfile.n_observations}
                  </dd>
                </div>
                <div>
                  <dt className="text-neutral-500">Частота</dt>
                  <dd className="font-semibold text-neutral-800" data-testid="context-frequency">
                    {frequencyLabel}
                  </dd>
                </div>
                <div>
                  <dt className="text-neutral-500">Рядов / X</dt>
                  <dd className="font-semibold text-neutral-800">
                    {contextProfile.n_series} / {contextProfile.n_exogenous}
                  </dd>
                </div>
                <div>
                  <dt className="text-neutral-500">Сезонность</dt>
                  <dd className="font-semibold text-neutral-800">
                    {contextProfile.has_seasonality
                      ? seasonalPeriods.length > 0
                        ? `Да · ${seasonalPeriods.join(", ")}`
                        : "Да"
                      : "Нет"}
                  </dd>
                </div>
                <div>
                  <dt className="text-neutral-500">Регулярность</dt>
                  <dd className="font-semibold text-neutral-800">
                    {contextProfile.is_regular ? "Регулярный" : "Нерегулярный"}
                  </dd>
                </div>
                <div>
                  <dt className="text-neutral-500">Колонка времени</dt>
                  <dd className="truncate font-semibold text-neutral-800" data-testid="context-date-column" title={dateColumn}>
                    {dateColumn}
                  </dd>
                </div>
              </dl>

              <div className="rounded border border-neutral-200 bg-white px-2 py-1.5 text-[9px] text-neutral-600" data-testid="context-validation-plan">
                <span className="font-semibold text-neutral-800">{strategyLabel}</span>
                {` · H=${validationStrategy.horizon} · folds=${validationStrategy.n_splits} · gap=${validationStrategy.gap}`}
              </div>

              <div className="text-[9px] text-neutral-500" data-testid="context-checkpoint">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-medium text-neutral-700">modeling_entry</span>
                  <span>{modelingContext.checkpoint.source_stage}</span>
                </div>
                <p className="truncate font-mono" title={modelingContext.fingerprint}>
                  SHA {modelingContext.fingerprint.slice(0, 12)}…
                </p>
              </div>

              {!modelingContext.ready && (
                <p className="rounded border border-amber-200 bg-amber-50 px-2 py-1.5 text-[9px] text-amber-800" data-testid="context-restrictions">
                  EDA hand-off зафиксирован, но пул моделей заблокирован ограничениями контекста.
                </p>
              )}
            </>
          ) : (
            <p className="rounded border border-amber-200 bg-amber-50 px-2 py-1.5 text-[9px] text-amber-800" data-testid="context-unavailable">
              {modelingContextError || "Подтвердите финальный паспорт «Для моделирования» на вкладке EDA."}
            </p>
          )}

          {/* Кнопка «Загрузить пул» */}
          <Button
            onClick={fetchCandidates}
            disabled={isLoading || modelingContext?.ready !== true}
            className="w-full text-xs"
            data-testid="fetch-candidates-btn"
          >
            {isLoading ? (
              <span className="flex items-center justify-center gap-1">
                <Loader2 size={12} className="animate-spin" /> Загрузка…
              </span>
            ) : (
              <span className="flex items-center justify-center gap-1">
                <RefreshCw size={12} /> Загрузить пул
              </span>
            )}
          </Button>
        </div>

        {/* Прогресс пайплайна */}
        <div className="flex items-center gap-2">
          <p className="text-[11px] text-neutral-500 tabular-nums">
            {doneStages}/{dynamicStages.length}
          </p>
          <div className="flex-1 bg-neutral-200 rounded-full h-1.5">
            <div
              className="bg-brand h-1.5 rounded-full transition-all"
              style={{ width: `${progressPct}%` }}
            />
          </div>
        </div>

        {/* Степпер: 11 стадий пайплайна */}
        <div className="flex flex-col gap-1.5">
          {dynamicStages.map((stage) => (
            <button
              key={stage.id}
              onClick={() => {
                setActiveStageId(stage.id);
                setDescriptionSection(null);
              }}
              className={`w-full flex items-center justify-between rounded-md border px-3 py-2 text-xs transition-colors ${
                stage.id === activeStageId
                  ? "bg-brand text-white border-brand"
                  : stage.status === "done"
                  ? "bg-green-50 border-green-200 text-green-800"
                  : "bg-white border-neutral-200 hover:bg-neutral-50 text-neutral-800"
              }`}
            >
              <span className="truncate">{stage.label}</span>
              <span className="ml-2 shrink-0">
                <StatusIcon
                  status={
                    stage.status === "done"
                      ? "done"
                      : stage.status === "active"
                      ? "warning"
                      : "pending"
                  }
                />
              </span>
            </button>
          ))}
           {/* ── Приглашение «Перейти к прогнозированию» — паттерн цепочки ──
+              Общий StepperNextModuleButton ("Ведём исследователя за руку"):
+              тот же дизайн, что на «Загрузке», «Предобработке» и в EDA
+              (геометрия степпер-кнопок, пастельная заливка, индиго при
+              наведении); светло-серая полоса border-t встроена в обёртку
+              компонента. Ставится последним элементом списка степпера:
+              это переход к ДРУГОМУ модулю пайплайна, а не ещё одна
+              остановка моделирования. */}
          <StepperNextModuleButton label="Перейти к прогнозированию" href="/forecasting" />
        </div>
      </aside>

      {/* ══ ЦЕНТРАЛЬНАЯ КОЛОНКА: описание + таблица + метрики ══ */}
      <section className="flex-1 min-w-0">
        {/* Блок «Описание» */}
        {/* Заголовок блока «Описание» -- единый паттерн заголовков layout
            страницы (UI-MODELING-HDR-1, паттерн «Предобработки»/EDA):
            строка flex items-center gap-2 + иконка Info (как у «Описаний»
            всех вкладок) + text-lg font-semibold text-neutral-800 (был
            дефолтный text-base без иконки). mb-1 строки сохраняет исходный
            ритм «заголовок → подпись» (под строкой -- {descriptionSubtitle}
            с кнопкой возврата). В Modeling окно описания ЕДИНОЕ, режимных
            заголовков «Обзор»/«Мастер» нет -- контракт центральной колонки
            пинится на этой строке. */}
        <div className="mb-5">
          <div className="flex items-center gap-2 mb-1">
            <Info size={16} className="text-brand" aria-hidden="true" />
            <h3 className="text-lg font-semibold text-neutral-800">
              Описание
            </h3>
          </div>
          <div className="mb-2 flex min-h-5 items-start justify-between gap-3">
            <p
              className="text-xs text-neutral-500"
              data-testid={descriptionTestId}
            >
              {descriptionSubtitle}
            </p>
            {descriptionSection !== null && (
              <button
                type="button"
                onClick={() => setDescriptionSection(null)}
                className="shrink-0 text-[11px] font-medium text-brand underline decoration-brand/40 underline-offset-2 hover:decoration-brand"
                aria-label={`Вернуться к описанию остановки «${activeStage.label}»`}
              >
                К описанию остановки
              </button>
            )}
          </div>
          <div className="relative min-h-[220px]">
            <div
              ref={descRef}
              className={`rounded-lg border border-neutral-200 px-4 py-3 overflow-y-auto text-sm text-neutral-600 whitespace-pre-wrap ${
                descriptionExpanded
                  ? "absolute top-0 left-0 right-0 z-20 max-h-[calc(100vh-180px)] shadow-lg border-brand/30 min-h-[220px] bg-brand-light"
                  : "max-h-[220px] min-h-[220px] bg-brand-light/50"
              }`}
            >
              {descriptionContent}
              {descriptionExpanded && (
                <div className="sticky bottom-0 flex justify-center py-1 bg-brand-light rounded-b-lg">
                  <button
                    onClick={() => setDescriptionExpanded(false)}
                    className="flex items-center justify-center w-8 h-5 rounded-t bg-brand/10 hover:bg-brand/20 text-brand transition-colors"
                    aria-label="Свернуть описание"
                    data-testid="desc-collapse-btn"
                  >
                    <ChevronUp size={14} />
                  </button>
                </div>
              )}
            </div>
            {hasOverflow && !descriptionExpanded && (
              <button
                onClick={() => setDescriptionExpanded(true)}
                className="absolute bottom-1 left-1/2 -translate-x-1/2 flex items-center justify-center w-8 h-5 rounded-t bg-brand/10 hover:bg-brand/20 text-brand transition-colors"
                aria-label="Развернуть описание"
                data-testid="desc-expand-btn"
              >
                <ChevronDown size={14} />
              </button>
            )}
          </div>
        </div>

        {(["problem_definition", "data_structure", "constraint_mapping"].includes(activeStageId)) && (
          modelingContext ? (
            <ModelingTraceabilityOverview context={modelingContext} />
          ) : (
            <div className="flex h-[468px] items-center justify-center rounded-lg border border-amber-200 bg-amber-50 p-6 text-center text-sm text-amber-800" data-testid="modeling-context-gate">
              {modelingContextError || "Подтвердите финальный паспорт «Для моделирования» на вкладке EDA."}
            </div>
          )
        )}

        {(["tuning", "diagnostics", "comparison", "selection", "model_card"].includes(activeStageId)) && (
          <ModelingWorkflowOverview
            stageId={activeStageId}
            modelIds={Object.keys(backtestResults)}
            modelActions={Object.fromEntries(
              catalog.map((candidate) => [candidate.model_id, candidate.available_actions as ModelAction[]]),
            )}
            tuningSkippedModelIds={Object.keys(executionScope?.tuning_skips ?? {})}
            tuningCompletedModelIds={executionScope?.completed_tuning_model_ids ?? []}
            tuningPendingModelIds={executionScope?.pending_tuning_model_ids}
            onStageComplete={() => fetchModelingState()}
            onBacktestPromoted={(promoted) => setBacktestResults((previous) => ({
              ...previous,
              [promoted.model_id]: promoted,
            }))}
          />
        )}

        {(["candidate_generation", "baseline_estimation", "backtest"].includes(activeStageId)) && (<>
        {activeStageId === "candidate_generation" && <VisualExportButton key={`${candidateIdentity?.result_ref ?? "pending"}-${availabilityFilter}-${levelFilter}`} viewId="modeling.workflow.overview" label="Кандидаты" selection={{modeling_stage:"candidate_generation",availability_filter:availabilityFilter,level_filter:levelFilter}} captureIdentity={false} sourceIdentity={candidateIdentity} disabled={!candidateIdentity} disabledReason="Сначала загрузите кандидатов."/>}

        {/* ── Ошибка API ── */}
        {error && (
          <div
            className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
            data-testid="api-error"
          >
            Ошибка: {error}
          </div>
        )}

        {executionScope && (
          <div className="mb-3 rounded border border-blue-200 bg-blue-50 px-3 py-2 text-[10px] text-blue-900" data-testid="execution-scope-summary">
            <b>Execution scope:</b> {executionScope.completed_backtest_model_ids.length}/{executionScope.included_backtest_model_ids.length} backtests · {executionScope.pending_backtest_model_ids.length} ожидают · {Object.keys(executionScope.backtest_exclusions).length} исключены с обоснованием.
          </div>
        )}

        {/* ── Единая строка фильтров исполнения и применимости ── */}
        {hasFetched && (
          <div className="mb-3 overflow-x-auto pb-1">
            <div
              className="flex min-w-max items-center justify-between gap-6"
              data-testid="model-filter-toolbar"
            >
              <div
                className="flex items-center gap-2"
                data-testid="execution-filter-group"
              >
                <Filter size={14} className="text-neutral-500" aria-hidden="true" />
                <span className="text-xs text-neutral-500">Исполнение:</span>
                <button
                  onClick={() => setAvailabilityFilter("runnable")}
                  className={`rounded border px-2 py-1 text-xs ${availabilityFilter === "runnable" ? "border-brand bg-brand text-white" : "border-neutral-200 bg-white text-neutral-700"}`}
                >
                  Для текущего ряда ({candidates.filter((item) => item.available_actions.includes("backtest")).length})
                </button>
                <button
                  onClick={() => setAvailabilityFilter("production")}
                  className={`rounded border px-2 py-1 text-xs ${availabilityFilter === "production" ? "border-brand bg-brand text-white" : "border-neutral-200 bg-white text-neutral-700"}`}
                >
                  Подключённые ({catalog.filter((item) => item.platform_status === "ready").length})
                </button>
                <button
                  onClick={() => setAvailabilityFilter("all")}
                  className={`rounded border px-2 py-1 text-xs ${availabilityFilter === "all" ? "border-brand bg-brand text-white" : "border-neutral-200 bg-white text-neutral-700"}`}
                >
                  Весь каталог ({catalog.length})
                </button>
              </div>

              <div
                className="ml-auto flex items-center justify-end gap-2"
                data-testid="applicability-filter-group"
              >
                <BadgeCheck
                  size={14}
                  className="text-neutral-500"
                  aria-hidden="true"
                  data-testid="applicability-icon"
                />
                <span className="text-xs text-neutral-500">Применимость:</span>
                {[
                  { value: "all", label: "Все" },
                  { value: "RECOMMENDED", label: "Рекоменд." },
                  {
                    value: "CONDITIONALLY_APPLICABLE",
                    label: "Условно",
                  },
                  {
                    value: "NOT_RECOMMENDED",
                    label: "Не реком.",
                  },
                ].map((opt) => (
                  <button
                    key={opt.value}
                    onClick={() => setLevelFilter(opt.value)}
                    className={`text-xs px-2 py-1 rounded border transition-colors ${
                      levelFilter === opt.value
                        ? "bg-brand text-white border-brand"
                        : "bg-white border-neutral-200 text-neutral-700 hover:bg-neutral-50"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* ── Таблица пула кандидатов по семействам ── */}
        {hasFetched && (
          <div data-testid="candidate-pool">
            {candidatesByFamily.map((fam) => (
              <div key={fam.id} className="mb-4">
                {/* Заголовок семейства */}
                <button
                  onClick={() =>
                    setActiveFamilyId(
                      activeFamilyId === fam.id ? null : fam.id
                    )
                  }
                  className="w-full flex items-center justify-between rounded border border-neutral-300 bg-white px-2 py-1 text-xs focus:outline-none focus:ring-1 focus:ring-brand"
                  data-testid={`family-header-${fam.id}`}
                >
                  <h4 className="text-sm font-semibold text-neutral-800">
                    {fam.name}
                    <span className="ml-2 text-xs font-normal text-neutral-500">
                      ({fam.models.length})
                    </span>
                  </h4>
                  <ChevronDown
                    size={14}
                    strokeWidth={2.5}
                    // DKT-2 §6.2 (класс ≠ роль): text-black живёт на
                    // нетокенизированных поверхностях (HomeFooter) и НЕ
                    // инвертируется; здесь шеврон на карточке bg-white —
                    // точечный dark:-оверрайд возвращает контраст.
                    className={`text-black dark:text-neutral-900 transition-transform ${
                      activeFamilyId === fam.id ? "rotate-180" : ""
                    }`}
                  />
                </button>

                {/* Модели семейства */}
                <div
                  className={`space-y-1.5 ${
                    activeFamilyId === fam.id ? "" : "hidden"
                  }`}
                  data-testid={`family-models-${fam.id}`}
                >
                  {fam.models.map((c) => {
                    const badge = APPLICABILITY_BADGE[c.level as ApplicabilityLevel];
                    return (
                      <div
                        key={c.model_id}
                        onClick={() => {
                          setActiveCandidateId(c.model_id);
                          setDescriptionSection(null);
                        }}
                        className={`flex items-center justify-between rounded-md border px-3 py-2 text-sm cursor-pointer transition-colors ${
                          c.model_id === activeCandidateId
                            ? "border-brand bg-brand-light/50"
                            : "border-neutral-200 bg-white hover:bg-neutral-50"
                        }`}
                        data-testid={`candidate-${c.model_id}`}
                      >
                        <span className="truncate text-neutral-800">
                          {c.model_name}
                        </span>
                        <span className="ml-2 flex shrink-0 items-center gap-1">
                          <span
                            className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-medium ${badge.bg} ${badge.text} ${badge.border}`}
                            data-testid={`badge-${c.model_id}`}
                          >
                            {APPLICABILITY_LABEL[c.level as ApplicabilityLevel]}
                          </span>
                          <span
                            className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-medium ${c.available_actions.includes("backtest") ? "border-green-200 bg-green-50 text-green-700" : "border-neutral-200 bg-neutral-100 text-neutral-600"}`}
                            data-testid={`execution-badge-${c.model_id}`}
                          >
                            {c.available_actions.includes("backtest") ? "Готово" : c.platform_status === "catalog_only" ? "В каталоге" : "Ограничено"}
                          </span>
                        </span>
                      </div>
                    );
                  })}
                </div>
              </div>
            ))}

            {filteredCandidates.length === 0 && !isLoading && (
              <p className="text-sm text-neutral-500 text-center py-8">
                Нет моделей с выбранным фильтром применимости.
              </p>
            )}
          </div>
        )}

        {/* ── Метрики-сводка ── */}
        {statistics && (
          <div className="grid grid-cols-4 gap-3 mt-4" data-testid="statistics-grid">
            <Metric label="Кандидатов" value={String(statistics.total_candidates)} />
            <Metric
              label="Доступно"
              value={String(statistics.runnable_candidates ?? candidates.filter((item) => item.available_actions.includes("backtest")).length)}
            />
            <Metric
              label="Только каталог"
              value={String(statistics.catalog_only_candidates ?? catalog.filter((item) => item.platform_status === "catalog_only").length)}
            />
            <Metric
              label="Всего в спецификации"
              value={String(statistics.total_models_in_spec)}
            />
          </div>
        )}

        {/* ── Сравнение бэктестов (Recharts) ──
            Реальные данные -- backtestResults, накопленный компонентом
            при клике «Запустить бэктест» (справа). Не новый запрос к API.
            Показывается всегда (не только при statistics), т.к. не зависит
            от пула кандидатов -- от факта хотя бы одного бэктеста.

            Гейт паспорта (регрессия 2026-09-23): пока modeling_context
            не готов (паспорт «Для моделирования» не подтверждён на EDA —
            context 409; либо hand-off зафиксирован, но пул заблокирован
            ограничениями), бэктест невозможен: «Загрузить пул» disabled
            (fetchCandidates), runBacktest отклоняет запуск. Пустое состояние
            графика «Запустите бэктест хотя бы для одной модели...» в этом
            состоянии указывало на невыполнимое действие и вводило аналитика
            в заблуждение. Вместо него -- то же сообщение гейта, что и на
            «context-unavailable» (левая колонка) и «modeling-context-gate»
            (центр): modelingContextError || канонический fallback. Условие
            гейта -- modelingContext?.ready === true, зеркально guard'ам
            fetchCandidates и runBacktest. */}
        <div className="mt-4" data-testid="backtest-comparison-panel">
          {isApplicabilityBootstrapping ? (
            <>
              <h3 className="mb-1 text-sm font-semibold text-neutral-800">
                Загружаю доступные модели, минутку...
              </h3>
              <div
                role="status"
                className="flex h-[198px] items-center justify-center gap-2 rounded-lg border border-neutral-200 bg-neutral-50 text-sm text-neutral-500"
              >
                <Loader2 size={16} className="animate-spin" aria-hidden="true" />
                Движок применимости анализирует профиль ряда
              </div>
            </>
          ) : (
            <>
              <h3 className="mb-1 text-sm font-semibold text-neutral-800">
                Сравнение бэктестов
              </h3>
              {modelingContext?.ready === true ? (
                <BacktestComparisonChart backtestResults={backtestResults} />
              ) : (
                <div
                  data-testid="backtest-comparison-gate"
                  className="flex h-[180px] items-center justify-center rounded-lg border border-amber-200 bg-amber-50 px-4 text-center text-xs text-amber-800"
                >
                  {modelingContextError
                    || (modelingContext === null
                      ? "Подтвердите финальный паспорт «Для моделирования» на вкладке EDA."
                      : "EDA hand-off зафиксирован, но пул моделей заблокирован ограничениями контекста.")}
                </div>
              )}
            </>
          )}
        </div>

        {activeCandidateId && backtestResults[activeCandidateId] && (
          <div className="mt-4" data-testid="active-oof-backtest">
            <h3 className="mb-1 text-sm font-semibold text-neutral-800">
              Out-of-fold: {backtestResults[activeCandidateId].model_name}
            </h3>
            <BacktestOofChart result={backtestResults[activeCandidateId]} />
          </div>
        )}

        {/* ── Спецификация ── */}
        {specVersion && (
          <p className="text-[11px] text-neutral-400 mt-2">
            Спецификация v{specVersion}
          </p>
        )}
        </>)}

        {/* ══ ПАНЕЛЬНЫЙ КОНТУР (PANEL-MODELS-3c): entity-pivot, checkpoint
            panel_entry, карточки панельного семейства №9 с гейтами,
            панельный бэктест (per-entity + pooled метрики). Изолирован от
            однорядного контура (R4): собственные эндпоинты /panel/*. ══ */}
        {hasDataset && <PanelContourSection />}
      </section>

      {/* ══ ПРАВАЯ КОЛОНКА: панель управления ══ */}
      {/* Офсет pt-1 УБРАН (UI-MODELING-HDR-1): строка заголовка -- первая
          ветка колонки, низы заголовков трёх колонок на одной горизонтали.
          Иконка Settings -- семантика «руль и педали» (тот же значок, что
          у «Панелей управления» «Валидации»/«Предобработки»/EDA). */}
      <aside className="w-80 shrink-0">
        <div className="flex items-center gap-2 mb-4">
          <Settings size={16} className="text-brand" aria-hidden="true" />
          <h2 className="text-lg font-semibold text-neutral-800">
            Панель управления
          </h2>
        </div>
        <div className="h-[468px] overflow-y-auto pr-2 space-y-5 feed-scroll">
          {/* Карточка активного кандидата */}
          {activeCandidate && (
            <article
              className="pb-5 border-b border-neutral-100 border-l-4 border-l-brand pl-3"
              data-testid="active-candidate-detail"
            >
              <h3 className="font-semibold mb-1">
                {activeCandidate.model_name}
              </h3>

              <p className="text-sm text-neutral-600 mb-2">
                Семейство: {activeCandidate.family_id}
              </p>

              {/* Бейдж */}
              {(() => {
                const badge = APPLICABILITY_BADGE[
                  activeCandidate.level as ApplicabilityLevel
                ];
                return (
                  <p
                    className={`text-sm rounded px-3 py-2 mb-2 border ${badge.bg} ${badge.text} ${badge.border}`}
                  >
                    {APPLICABILITY_LABEL[
                      activeCandidate.level as ApplicabilityLevel
                    ]}
                  </p>
                );
              })()}

              <p
                className={`mb-2 rounded border px-3 py-2 text-xs ${activeCandidate.available_actions.includes("backtest") ? "border-green-200 bg-green-50 text-green-700" : "border-neutral-200 bg-neutral-50 text-neutral-700"}`}
                data-testid="candidate-runtime-status"
              >
                {activeCandidate.available_actions.includes("backtest")
                  ? "Production backtest подключён"
                  : activeCandidate.platform_status === "catalog_only"
                    ? "Метод есть в методологическом каталоге, но ещё не реализован в production"
                    : "Production-модель ограничена для текущего ряда"}
              </p>

              {/* Сообщение движка */}
              {activeCandidate.message && (
                <p className="text-xs text-neutral-500 mb-2">
                  {activeCandidate.message}
                </p>
              )}

              {/* Правило */}
              {activeCandidate.rule_id && (
                <p className="text-xs text-neutral-400 mb-2">
                  Правило: {activeCandidate.rule_id}
                </p>
              )}

              {/* Кнопка «Метрики и алгоритм» */}
              <button
                onClick={() => {
                  setActiveCandidateId(activeCandidate.model_id);
                  setDescriptionSection("metrics");
                }}
                aria-pressed={descriptionSection === "metrics"}
                className={`w-full mb-2 rounded px-3 py-2 text-sm text-left font-medium transition-colors ${
                  descriptionSection === "metrics"
                    ? "bg-brand text-white"
                    : "bg-brand-light hover:bg-brand-light/80 text-neutral-800"
                }`}
              >
                Метрики и алгоритм
              </button>

              {/* Кнопка «Полный пайплайн» */}
              <button
                onClick={() => {
                  setActiveCandidateId(activeCandidate.model_id);
                  setDescriptionSection("pipeline");
                }}
                aria-pressed={descriptionSection === "pipeline"}
                className={`w-full mb-3 rounded px-3 py-2 text-sm text-left font-medium transition-colors ${
                  descriptionSection === "pipeline"
                    ? "bg-brand text-white"
                    : "bg-brand-light hover:bg-brand-light/80 text-neutral-800"
                }`}
              >
                Полный пайплайн
              </button>

              {/* Кнопка / Результат «Запустить бэктест» */}
              {!activeCandidate.available_actions.includes("backtest") ? (
                <div
                  className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800"
                  data-testid="backtest-unavailable"
                >
                  <p className="font-medium">Бэктест недоступен</p>
                  <p className="mt-1">{activeCandidate.blocking_reason}</p>
                </div>
              ) : backtestResults[activeCandidate.model_id] ? (
                <div
                  className="mt-2 p-3 rounded-lg border border-brand/30 bg-brand-light/50 space-y-2"
                  data-testid="backtest-result"
                >
                  <p className="text-[11px] font-semibold text-brand">
                    Бэктест завершён
                  </p>
                  {(() => {
                    const bt = backtestResults[activeCandidate.model_id];
                    const m = bt.metrics;
                    return (
                      <>
                        <span
                          className="inline-flex items-center rounded-full border border-green-200 bg-green-50 px-2 py-0.5 text-[10px] font-medium text-green-700"
                          data-testid="data-source-badge"
                        >
                          Реальные данные
                        </span>
                        <div className="grid grid-cols-2 gap-2 text-[11px]">
                          <div>
                            <span className="text-neutral-500">MAE</span>
                            <p className="font-mono font-semibold text-neutral-800">
                              {m.mae.toFixed(2)}
                            </p>
                          </div>
                          <div>
                            <span className="text-neutral-500">RMSE</span>
                            <p className="font-mono font-semibold text-neutral-800">
                              {m.rmse.toFixed(2)}
                            </p>
                          </div>
                          <div>
                            <span className="text-neutral-500">MAPE</span>
                            <p className="font-mono font-semibold text-neutral-800">
                              {m.mape == null ? "—" : `${m.mape.toFixed(1)}%`}
                            </p>
                          </div>
                          <div>
                            <span className="text-neutral-500">MASE</span>
                            <p className="font-mono font-semibold text-neutral-800">
                              {m.mase == null ? "—" : m.mase.toFixed(2)}
                            </p>
                          </div>
                        </div>
                        <div
                          className="flex items-center justify-between text-[10px] text-neutral-500 pt-1 border-t border-neutral-200"
                          data-testid="backtest-fold-summary"
                        >
                          <span>{bt.strategy ?? "single"} · {bt.n_folds ?? 1} folds · h={bt.horizon ?? bt.n_test}</span>
                          <span>
                            train(last) {bt.n_train} · OOF {bt.n_test}
                          </span>
                        </div>
                        {(bt.warnings ?? []).map((warning) => (
                          <p key={warning} className="text-[10px] text-amber-700">{warning}</p>
                        ))}
                        <Button
                          onClick={() => {
                            setDescriptionSection("backtest");
                            void runBacktest(activeCandidate.model_id);
                          }}
                          disabled={backtestLoading}
                          className="w-full text-xs"
                          data-testid="run-backtest-btn"
                        >
                          {backtestLoading ? "Расчёт…" : "Пересчитать бэктест"}
                        </Button>
                      </>
                    );
                  })()}
                </div>
              ) : (
                <Button
                  onClick={() => {
                    setDescriptionSection("backtest");
                    void runBacktest(activeCandidate.model_id);
                  }}
                  disabled={backtestLoading}
                  className="w-full text-xs"
                  data-testid="run-backtest-btn"
                >
                  {backtestLoading ? (
                    <span className="flex items-center justify-center gap-1">
                      <Loader2 size={12} className="animate-spin" /> Расчёт…
                    </span>
                  ) : (
                    "Запустить бэктест"
                  )}
                </Button>
              )}

              {activeCandidate.family_id !== "baselines"
                && activeCandidate.available_actions.includes("backtest")
                && !backtestResults[activeCandidate.model_id]
                && (executionScope?.backtest_exclusions[activeCandidate.model_id] ? (
                  <div className="mt-2 rounded border border-amber-200 bg-amber-50 p-2 text-[10px] text-amber-800" data-testid="backtest-excluded">
                    <p>Исключена из текущего comparison: {executionScope.backtest_exclusions[activeCandidate.model_id].reason}</p>
                    <button
                      className="mt-1 underline"
                      onClick={() => {
                        setDescriptionSection("scope");
                        void decideBacktestScope(activeCandidate.model_id, "include");
                      }}
                    >
                      Вернуть в execution scope
                    </button>
                  </div>
                ) : (
                  <div className="mt-2 space-y-1 rounded border border-neutral-200 p-2" data-testid="backtest-exclusion-control">
                    <input className="w-full rounded border border-neutral-300 px-2 py-1 text-[10px]" value={exclusionReason} onChange={(event) => setExclusionReason(event.target.value)} placeholder="Причина осознанного исключения" />
                    <button
                      className="text-[10px] text-amber-700 underline disabled:text-neutral-300"
                      disabled={exclusionReason.trim().length < 3}
                      onClick={() => {
                        setDescriptionSection("scope");
                        void decideBacktestScope(activeCandidate.model_id, "exclude");
                      }}
                    >
                      Исключить из comparison
                    </button>
                  </div>
                ))}

              {/* Ошибка бэктеста */}
              {backtestError && (
                <p className="text-xs text-red-600 mt-1" data-testid="backtest-error">
                  {backtestError}
                </p>
              )}
            </article>
          )}

          {/* Сводка по семействам (если нет активного кандидата) */}
          {!activeCandidate &&
            candidatesByFamily.map((fam) => (
              <article
                key={fam.id}
                className="pb-5 border-b border-neutral-100"
              >
                <h3 className="font-semibold mb-1">{fam.name}</h3>
                <p className="text-sm text-neutral-600 mb-2">
                  {fam.models.length} моделей-кандидатов
                </p>
                {/* Мини-бейджи */}
                <div className="flex flex-wrap gap-1">
                  {fam.models.slice(0, 5).map((c) => {
                    const badge = APPLICABILITY_BADGE[
                      c.level as ApplicabilityLevel
                    ];
                    return (
                      <span
                        key={c.model_id}
                        className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[9px] font-medium ${badge.bg} ${badge.text} ${badge.border}`}
                      >
                        {c.model_name}
                      </span>
                    );
                  })}
                  {fam.models.length > 5 && (
                    <span className="text-[9px] text-neutral-400">
                      +{fam.models.length - 5}
                    </span>
                  )}
                </div>
              </article>
            ))}

          {/* Placeholder при отсутствии данных (нет ошибки) */}
          {!hasFetched && !isLoading && !error && (
            <article className="pb-5">
              <h3 className="font-semibold mb-1">Пул кандидатов</h3>
              <p className="text-sm text-neutral-500">
                Настройте профиль данных слева и нажмите «Загрузить пул» для
                получения списка моделей-кандидатов с оценкой применимости.
              </p>
            </article>
          )}

          {/* Fallback при ошибке API — показываем инструкцию в правой колонке */}
          {error && !isLoading && (
            <article className="pb-5">
              <h3 className="font-semibold mb-1">Пул кандидатов</h3>
              <p className="text-sm text-red-600 mb-2">
                Не удалось загрузить пул: {error}
              </p>
              <p className="text-sm text-neutral-500">
                Убедитесь, что API-сервер запущен (переменная
                <code className="text-xs bg-neutral-100 px-1 rounded">
                          API_URL
                </code>
                на Vercel) и повторите попытку кнопкой «Загрузить пул».
              </p>
            </article>
          )}

          {/* Loading */}
          {isLoading && (
            <article className="pb-5">
              <h3 className="font-semibold mb-1">Загрузка…</h3>
              <p className="text-sm text-neutral-500 flex items-center gap-2">
                <Loader2 size={14} className="animate-spin" />
                Движок применимости оценивает 24 модели…
              </p>
            </article>
          )}
        </div>
      </aside>
    </div>
  );
}


// ══════════════════════════════════════════════════════════════════════════════
// PANEL-MODELS-3c: панельный контур «Моделирования» (entity-pivot).
// Pre-flight: паспорт панели -> карточки семейства №9 с гейтами ->
// подтверждение checkpoint panel_entry -> панельный бэктест
// (run_panel_entity_backtest_plan: per-entity + pooled метрики).
// Изолирован от однорядного контура: prepare_passport_series /
// modeling_entry не затрагиваются (R4 спеки).
// ══════════════════════════════════════════════════════════════════════════════

interface PanelModelCardInfo {
  model_id: string;
  name: string;
  applicable: boolean;
  reasons: string[];
  gates: Record<string, unknown>;
  engine: string | null;
  runtime_available: boolean;
  supports_prediction_intervals: boolean;
  description: string;
}

interface PanelCandidatesInfo {
  panel: Record<string, unknown>;
  checkpoint: Record<string, unknown>;
  models: PanelModelCardInfo[];
  warnings: string[];
}

interface PanelPassportInfo {
  snapshot_id: string;
  stage: string;
  passport: Record<string, any>;
  fingerprint: string;
}

interface PanelBacktestInfo {
  visualIdentity?: VisualSourceIdentity | null;
  model_id: string;
  model_name: string;
  status: string;
  metrics: Record<string, any>;
  panel: Record<string, any>;
  warnings: string[];
  horizon: number;
  n_folds: number;
  n_test: number;
  cohort_contract: Record<string, any>;
}

function PanelContourSection() {
  const [panelOpen, setPanelOpen] = useState(false);
  const [datasetColumns, setDatasetColumns] = useState<
    { name: string; dtype: string }[]
  >([]);
  const [dateColumn, setDateColumn] = useState("");
  const [entityColumn, setEntityColumn] = useState("");
  const [targetColumnPanel, setTargetColumnPanel] = useState("");
  const [passport, setPassport] = useState<PanelPassportInfo | null>(null);
  const [candidates, setCandidates] = useState<PanelCandidatesInfo | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [backtest, setBacktest] = useState<PanelBacktestInfo | null>(null);
  const [backtestModel, setBacktestModel] = useState<string>("");
  const [horizon, setHorizon] = useState(4);
  const [nFolds, setNFolds] = useState(2);
  const [seasonalPeriod, setSeasonalPeriod] = useState(12);

  const loadColumns = useCallback(async () => {
    try {
      const res = await apiFetch(`${API_BASE}/v1/session/dataset`, {
        credentials: "include",
      });
      if (!res.ok) return;
      const body = await res.json();
      const columnsInfo = (body?.columns_info ?? []) as {
        column?: string;
        name?: string;
        dtype?: string;
      }[];
      const names = columnsInfo
        .map((item) => String(item.column ?? item.name ?? ""))
        .filter(Boolean)
        .map((name) => ({
          name,
          dtype: String(
            columnsInfo.find(
              (item) => String(item.column ?? item.name ?? "") === name,
            )?.dtype ?? "",
          ),
        }));
      setDatasetColumns(names);
    } catch {
      // колонки недоступны -- секция честно покажет пустые селекторы
    }
  }, []);

  useEffect(() => {
    if (panelOpen && datasetColumns.length === 0) void loadColumns();
  }, [panelOpen, datasetColumns.length, loadColumns]);

  const buildPassport = useCallback(async () => {
    setBusy("passport");
    setError(null);
    setBacktest(null);
    try {
      const res = await apiFetch(`${API_BASE}/v1/session/modeling/panel/passport`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          date_column: dateColumn,
          entity_column: entityColumn,
          value_columns: [targetColumnPanel],
          target_column: targetColumnPanel,
        }),
      });
      const body = await res.json();
      if (!res.ok) throw new Error(formatErrorDetail(body?.detail) ?? "Не удалось построить паспорт панели");
      setPassport(body as PanelPassportInfo);
      setConfirmed(false);
      setCandidates(null);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Ошибка построения паспорта");
    } finally {
      setBusy(null);
    }
  }, [dateColumn, entityColumn, targetColumnPanel]);

  const confirmEntry = useCallback(async () => {
    setBusy("confirm");
    setError(null);
    try {
      const res = await apiFetch(
        `${API_BASE}/v1/session/modeling/panel/passport/confirm`,
        { method: "POST", credentials: "include" },
      );
      const body = await res.json();
      if (!res.ok) throw new Error(body?.detail ?? "Не удалось подтвердить panel_entry");
      setConfirmed(true);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Ошибка подтверждения");
    } finally {
      setBusy(null);
    }
  }, []);

  const loadCandidates = useCallback(async () => {
    try {
      const res = await apiFetch(`${API_BASE}/v1/session/modeling/panel/candidates`, {
        credentials: "include",
      });
      const body = await res.json();
      if (!res.ok) throw new Error(body?.detail ?? "Панельные кандидаты недоступны");
      setCandidates(body as PanelCandidatesInfo);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Ошибка загрузки кандидатов");
    }
  }, []);

  useEffect(() => {
    if (confirmed) void loadCandidates();
  }, [confirmed, loadCandidates]);

  const runPanelBacktest = useCallback(
    async (modelId: string) => {
      setBusy(`backtest:${modelId}`);
      setError(null);
      try {
        const res = await apiFetch(`${API_BASE}/v1/session/modeling/panel/backtest`, {
          method: "POST",
          credentials: "include",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            model_id: modelId,
            validation: { strategy: "expanding", horizon, n_folds: nFolds, gap: 0 },
            seasonal_period: seasonalPeriod,
          }),
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body?.detail ?? "Панельный бэктест не выполнен");
        setBacktest({...body,visualIdentity:visualSourceIdentityFromHeaders(res.headers)} as PanelBacktestInfo);
        setBacktestModel(modelId);
      } catch (exc) {
        setError(exc instanceof Error ? exc.message : "Ошибка панельного бэктеста");
      } finally {
        setBusy(null);
      }
    },
    [horizon, nFolds, seasonalPeriod],
  );

  const panelFacture = candidates?.panel ?? passport?.passport ?? null;
  const capacityWarning = (panelFacture as any)?.capacity?.warning;

  return (
    <div className="mt-4 rounded-lg border border-neutral-200 bg-white" data-testid="panel-contour-section">
      <button
        type="button"
        className="w-full flex items-center justify-between px-4 py-3 text-left"
        onClick={() => setPanelOpen((v) => !v)}
      >
        <span className="flex items-center gap-2 text-sm font-semibold text-neutral-800">
          <FlaskConical size={15} className="text-neutral-500" />
          Панельный контур: сущностная панель (PANEL-MODELS-3c)
        </span>
        {panelOpen ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
      </button>
      {panelOpen && (
        <div className="px-4 pb-4 space-y-3 text-xs text-neutral-700">
          <p className="text-[11px] text-neutral-500">
            Панель entity x время: FE/RE/Panel VAR (этап 3b) и DeepAR
            entity-pivot -- глобальная нейромодель с по-сущностным прогнозом
            (этап 3c). Checkpoint panel_entry изолирован от однорядного
            modeling_entry.
          </p>

          {/* ── Состав панели ── */}
          <div className="grid grid-cols-3 gap-2">
            <label className="flex flex-col gap-1">
              <span className="text-[10px] text-neutral-500">Дата</span>
              <select
                className="border rounded px-2 py-1 text-xs"
                value={dateColumn}
                onChange={(e) => setDateColumn(e.target.value)}
                data-testid="panel-date-select"
              >
                <option value="">--</option>
                {datasetColumns.map((column) => (
                  <option key={column.name} value={column.name}>{column.name}</option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1">
              <span className="text-[10px] text-neutral-500">Сущность</span>
              <select
                className="border rounded px-2 py-1 text-xs"
                value={entityColumn}
                onChange={(e) => setEntityColumn(e.target.value)}
                data-testid="panel-entity-select"
              >
                <option value="">--</option>
                {datasetColumns.map((column) => (
                  <option key={column.name} value={column.name}>{column.name}</option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1">
              <span className="text-[10px] text-neutral-500">Target</span>
              <select
                className="border rounded px-2 py-1 text-xs"
                value={targetColumnPanel}
                onChange={(e) => setTargetColumnPanel(e.target.value)}
                data-testid="panel-target-select"
              >
                <option value="">--</option>
                {datasetColumns.map((column) => (
                  <option key={column.name} value={column.name}>{column.name}</option>
                ))}
              </select>
            </label>
          </div>
          <Button
            onClick={() => void buildPassport()}
            disabled={!dateColumn || !entityColumn || !targetColumnPanel || busy !== null}
            className="w-full text-xs"
            data-testid="panel-passport-build"
          >
            {busy === "passport" ? "Расчёт паспорта…" : "Построить паспорт панели"}
          </Button>

          {/* ── Фактура паспорта ── */}
          {(passport || panelFacture) && (
            <div className="rounded border border-neutral-200 p-2 space-y-1" data-testid="panel-passport-facts">
              <div className="flex flex-wrap gap-3 text-[11px]">
                <span>Сущностей: <b>{String((panelFacture as any)?.n_entities ?? "—")}</b></span>
                <span>Баланс: <b>{String((panelFacture as any)?.balance ?? "—")}</b></span>
                <span>Общих дат: <b>{String((panelFacture as any)?.n_dates_common ?? "—")}</b></span>
                <span>
                  T (min/med/max):{" "}
                  <b>
                    {(() => {
                      const t = (panelFacture as any)?.t_per_entity;
                      return t ? `${t.min}/${t.median}/${t.max}` : "—";
                    })()}
                  </b>
                </span>
              </div>
              {capacityWarning && (
                <p className="text-[10px] text-amber-700">{capacityWarning}</p>
              )}
              {passport && !confirmed && (
                <Button
                  onClick={() => void confirmEntry()}
                  disabled={busy !== null}
                  className="w-full text-xs"
                  data-testid="panel-entry-confirm"
                >
                  {busy === "confirm" ? "Подтверждение…" : "Подтвердить checkpoint panel_entry"}
                </Button>
              )}
              {confirmed && (
                <p className="text-[11px] text-emerald-700" data-testid="panel-entry-confirmed">
                  Checkpoint panel_entry подтверждён.
                </p>
              )}
            </div>
          )}

          {/* ── Карточки панельного семейства ── */}
          {candidates && (
            <div className="space-y-2" data-testid="panel-model-cards">
              {candidates.models.map((card) => (
                <div
                  key={card.model_id}
                  className={`rounded border p-2 ${card.applicable ? "border-emerald-300 bg-emerald-50/40" : "border-neutral-200 bg-neutral-50"}`}
                  data-testid={`panel-card-${card.model_id}`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-[11px] text-neutral-800">{card.name}</span>
                    <span
                      className={`text-[9px] px-1.5 py-0.5 rounded-full border ${card.applicable ? "border-emerald-300 text-emerald-700" : "border-neutral-300 text-neutral-500"}`}
                    >
                      {card.applicable ? "Применима" : "Недоступна"}
                    </span>
                  </div>
                  <p className="text-[10px] text-neutral-500 mt-0.5">
                    engine: {card.engine ?? "—"} · интервалы: {card.supports_prediction_intervals ? "да" : "нет"}
                    {" "}· runtime: {card.runtime_available ? "готов" : "нет"}
                  </p>
                  {card.reasons.length > 0 && (
                    <ul className="mt-1 space-y-0.5">
                      {card.reasons.map((reason) => (
                        <li key={reason} className="text-[10px] text-amber-700">• {reason}</li>
                      ))}
                    </ul>
                  )}
                  {card.applicable && confirmed && (
                    <Button
                      onClick={() => void runPanelBacktest(card.model_id)}
                      disabled={busy !== null}
                      className="mt-1 w-full text-[11px]"
                      data-testid={`panel-run-backtest-${card.model_id}`}
                    >
                      {busy === `backtest:${card.model_id}` ? "Расчёт…" : "Бэктест панели"}
                    </Button>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* ── Параметры валидации ── */}
          {confirmed && (
            <div className="grid grid-cols-3 gap-2">
              <label className="flex flex-col gap-1">
                <span className="text-[10px] text-neutral-500">Horizon</span>
                <input
                  type="number" min={1} max={100} className="border rounded px-2 py-1 text-xs"
                  value={horizon} onChange={(e) => setHorizon(Number(e.target.value) || 1)}
                  data-testid="panel-horizon-input"
                />
              </label>
              <label className="flex flex-col gap-1">
                <span className="text-[10px] text-neutral-500">Folds</span>
                <input
                  type="number" min={1} max={10} className="border rounded px-2 py-1 text-xs"
                  value={nFolds} onChange={(e) => setNFolds(Number(e.target.value) || 1)}
                />
              </label>
              <label className="flex flex-col gap-1">
                <span className="text-[10px] text-neutral-500">Сезон</span>
                <input
                  type="number" min={1} max={366} className="border rounded px-2 py-1 text-xs"
                  value={seasonalPeriod} onChange={(e) => setSeasonalPeriod(Number(e.target.value) || 1)}
                />
              </label>
            </div>
          )}

          {/* ── Результат панельного бэктеста ── */}
          {backtest && (
            <div className="rounded border border-neutral-300 p-2 space-y-1" data-testid="panel-backtest-result">
              <h4 className="text-[11px] font-semibold text-neutral-800">
                Бэктест: {backtest.model_name} · {backtest.status}
              </h4>
              <div className="flex flex-wrap gap-3 text-[11px]">
                <span>Pooled MAE: <b>{backtest.metrics?.mae?.toFixed?.(3) ?? "—"}</b></span>
                <span>RMSE: <b>{backtest.metrics?.rmse?.toFixed?.(3) ?? "—"}</b></span>
                <span>MASE: <b>{backtest.metrics?.mase == null ? "—" : backtest.metrics.mase.toFixed(2)}</b></span>
                <span>OOF: <b>{backtest.n_test}</b></span>
                <span>Folds: <b>{backtest.n_folds}</b> · h={backtest.horizon}</span>
              </div>
              {backtest.panel?.entity_metrics && (
                <div className="overflow-x-auto">
                  {/* PGV-12: печать per-entity метрик (AC14 -- entity scope
                      в frozen данных и panel_columns сессии). */}
                  <div className="mb-1 flex justify-end">
                    <VisualExportButton
                      key={backtest.visualIdentity?.result_ref ?? 'pending'}
                      viewId="modeling.panel.metrics"
                      sourceIdentity={backtest.visualIdentity}
                      captureIdentity={false}
                      disabled={!backtest.visualIdentity}
                      label="Скачать PNG: метрики по сущностям"
                      compact
                    />
                  </div>
                  <table className="text-[10px] w-full" data-testid="panel-entity-metrics">
                    <thead>
                      <tr className="text-left text-neutral-500">
                        <th className="pr-2">Сущность</th>
                        <th className="pr-2">MAE</th>
                        <th className="pr-2">RMSE</th>
                        <th className="pr-2">MASE</th>
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(backtest.panel.entity_metrics as Record<string, any>).map(
                        ([entity, metrics]) => (
                          <tr key={entity} className="border-t border-neutral-100">
                            <td className="pr-2 font-medium">{entity}</td>
                            <td className="pr-2">{metrics?.mae?.toFixed?.(3) ?? "—"}</td>
                            <td className="pr-2">{metrics?.rmse?.toFixed?.(3) ?? "—"}</td>
                            <td className="pr-2">{metrics?.mase == null ? "—" : metrics.mase.toFixed(2)}</td>
                          </tr>
                        ),
                      )}
                    </tbody>
                  </table>
                </div>
              )}
              {backtest.warnings.map((warning) => (
                <p key={warning} className="text-[10px] text-amber-700">{warning}</p>
              ))}
            </div>
          )}

          {error && (
            <p className="text-[11px] text-red-600" data-testid="panel-error">{error}</p>
          )}
        </div>
      )}
    </div>
  );
}
