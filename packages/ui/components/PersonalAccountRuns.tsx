"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import type { AuthSession } from "../lib/authClient";
import type {
  PersonalAccountOverviewDTO,
  PersonalAccountRunsDTO,
  RunRowDTO,
} from "../lib/access-contract.generated";
import { accessFailure } from "../lib/personalAccount";
import { restoreResearchRun } from "../lib/researchOwnership";
import {
  personalAccountRuns,
  workingRun,
  resumePersonalRun,
  readRunHistory,
  navigateResearch,
  runId,
  runReasons,
  RUN_STATUSES,
} from "../lib/personalAccountRuns";
import { STAGE_DEFS } from "../lib/stages";
const stamp = (value: string) =>
  new Date(value).toLocaleString("ru-RU", { timeZone: "UTC" }) + " UTC";
const dataLabels = {
  session_pointer: "Указатель текущей сессии; требуется проверка при открытии",
  raw_available:
    "Исходник найден; итоговый допуск проверяется при восстановлении",
  source_missing: "Исходник отсутствует",
  unknown: "Состояние данных неизвестно",
};
const button =
  "rounded border border-neutral-300 px-3 py-2 text-sm disabled:opacity-50";
type Action = "open" | "resume" | "restore";
export function PersonalAccountRuns({
  session,
  snapshot,
}: {
  session: AuthSession;
  snapshot: PersonalAccountOverviewDTO;
}) {
  const [page, setPage] = useState<PersonalAccountRunsDTO | null>(null),
    [status, setStatus] = useState<string | null>(null),
    [cursors, setCursors] = useState<(string | null)[]>([null]),
    [revision, setRevision] = useState(0),
    [loading, setLoading] = useState(true),
    [error, setError] = useState("");
  const [busy, setBusy] = useState(false),
    [pending, setPending] = useState<{ row: RunRowDTO; other: boolean } | null>(
      null,
    ),
    [ready, setReady] = useState<{
      stage: string | null;
      raw: boolean;
      context?: string | null;
      dataRevision?: number | null;
    } | null>(null),
    [uncertain, setUncertain] = useState<RunRowDTO | null>(null),
    [history, setHistory] = useState<Awaited<
      ReturnType<typeof readRunHistory>
    > | null>(null);
  const live = useRef(true),
    generation = useRef(0),
    locked = useRef(false),
    controller = useRef<AbortController | null>(null);
  useEffect(() => {
    live.current = true;
    return () => {
      live.current = false;
      generation.current++;
      controller.current?.abort();
    };
  }, []);
  const cursor = cursors[cursors.length - 1];
  const read = useCallback(
    async (signal: AbortSignal) =>
      personalAccountRuns(session, { status, cursor, limit: 20 }, signal),
    [session, status, cursor],
  );
  useEffect(() => {
    const seq = ++generation.current,
      c = new AbortController();
    controller.current = c;
    setLoading(true);
    setPage(null);
    setHistory(null);
    setError("");
    void read(c.signal)
      .then((p) => {
        if (live.current && seq === generation.current) setPage(p);
      })
      .catch((e) => {
        if (live.current && seq === generation.current)
          setError(accessFailure(e));
      })
      .finally(() => {
        if (live.current && seq === generation.current) setLoading(false);
      });
    return () => c.abort();
  }, [read, revision]);
  const refresh = () => {
    setCursors([null]);
    setRevision((n) => n + 1);
    setPending(null);
    setReady(null);
  };
  async function action(row: RunRowDTO, kind: Action) {
    if (locked.current || !runId(row.run_id)) return;
    locked.current = true;
    setBusy(true);
    setError("");
    setReady(null);
    setHistory(null);
    try {
      const current = await workingRun(controller.current?.signal);
      if (!live.current) return;
      if (kind === "restore") {
        setPending({
          row,
          other: !!current.run_id && current.run_id !== row.run_id,
        });
        return;
      }
      if (current.run_id !== row.run_id || !current.has_dataset)
        throw new Error(
          "Рабочие данные этого исследования недоступны. Обновите список и проверьте исходник.",
        );
      if (kind === "open") {
        const detail = await readRunHistory(
          row.run_id,
          controller.current?.signal,
        );
        if (!live.current) return;
        if (detail.status !== "active")
          throw new Error("Статус исследования изменился. Обновите список.");
      }
      if (kind === "resume") {
        try {
          await resumePersonalRun(row.run_id);
        } catch (e) {
          if (live.current) commandError(e, row);
          return;
        }
      }
      if (live.current)
        setReady({
          stage: current.last_active_stage,
          raw: false,
          context: current.context_id,
          dataRevision: current.data_revision,
        });
    } catch (e) {
      if (live.current)
        setError(e instanceof Error ? e.message : accessFailure(e));
    } finally {
      locked.current = false;
      if (live.current) setBusy(false);
    }
  }
  function commandError(e: unknown, row: RunRowDTO) {
    const code = (e as any)?.status;
    if ([401, 403, 404, 409, 402, 429].includes(code))
      setError(
        (
          {
            401: "Требуется повторный вход.",
            403: "Действие запрещено текущими правами доступа.",
            404: "Исследование недоступно.",
            409: "Состояние изменилось или исходник отсутствует. Обновите список.",
            402: "Недостаточно ресурсов для этой операции.",
            429: "Лимит операции или слотов исчерпан.",
          } as Record<number, string>
        )[code],
      );
    else {
      setUncertain(row);
      setError(
        "Исход команды неизвестен. Сначала проверьте состояние; повтор автоматически не выполняется.",
      );
    }
  }
  async function confirmRestore() {
    if (!pending || locked.current) return;
    const row = pending.row;
    locked.current = true;
    setBusy(true);
    setPending(null);
    setError("");
    try {
      const result: any = await restoreResearchRun(row.run_id);
      if (
        result?.run_id !== row.run_id ||
        result?.status !== "active" ||
        result?.mode !== "raw"
      )
        throw new Error("Неизвестный результат восстановления");
      if (live.current)
        setReady({
          stage:
            typeof result.last_active_stage === "string"
              ? result.last_active_stage
              : null,
          raw: true,
          context: result.context_id ?? null,
          dataRevision: result.data_revision ?? null,
        });
    } catch (e) {
      if (live.current) commandError(e, row);
    } finally {
      locked.current = false;
      if (live.current) setBusy(false);
    }
  }
  async function reconcile() {
    if (!uncertain || locked.current) return;
    locked.current = true;
    setBusy(true);
    setError("");
    try {
      const [current, updated, detail] = await Promise.all([
        workingRun(),
        personalAccountRuns(session, { status: null, cursor: null, limit: 20 }),
        readRunHistory(uncertain.run_id),
      ]);
      if (!live.current) return;
      if (
        current.run_id === uncertain.run_id &&
        current.has_dataset &&
        detail.status === "active"
      ) {
        setReady({
          stage: current.last_active_stage,
          raw: false,
          context: current.context_id,
          dataRevision: current.data_revision,
        });
        setUncertain(null);
      } else {
        setUncertain(null);
        setPending(null);
        setPage(status === null ? updated : null);
        setError(
          "Состояние перечитано. Успешное продолжение не подтверждено; обновите список перед новой явной попыткой.",
        );
      }
    } catch (e) {
      if (live.current)
        setError(
          "Не удалось подтвердить состояние. Повторите проверку, не команду.",
        );
    } finally {
      locked.current = false;
      if (live.current) setBusy(false);
    }
  }
  async function view(row: RunRowDTO) {
    if (locked.current || !runId(row.run_id)) return;
    locked.current = true;
    setBusy(true);
    setHistory(null);
    setError("");
    try {
      const value = await readRunHistory(
        row.run_id,
        controller.current?.signal,
      );
      if (live.current) setHistory(value);
    } catch (e) {
      if (live.current) setError(accessFailure(e));
    } finally {
      locked.current = false;
      if (live.current) setBusy(false);
    }
  }
  const disabled = busy || loading || !!pending || !!uncertain || !!ready;
  const restricted = snapshot.capabilities.restricted_stage_ids ?? [];
  return (
    <section
      aria-label="Исследования аккаунта"
      className="min-w-0 space-y-3 border-t border-neutral-200 pt-4"
    >
      <h2 className="text-lg font-semibold">Исследования аккаунта</h2>
      <p className="text-sm">
        {snapshot.context.account_type === "multi"
          ? "Общая история выбранной команды, включая исследования коллег."
          : "Исследования выбранного аккаунта."}{" "}
        Пауза не останавливает worker и не возвращает CU. Общий срок хранения
        run не задан; доступ зависит от действующих прав и наличия исходника.
      </p>
      <div className="flex flex-wrap items-center gap-3">
        <label>
          Статус исследования{" "}
          <select
            aria-label="Статус исследования"
            className={button}
            disabled={disabled}
            value={status ?? ""}
            onChange={(e) => {
              setStatus(e.target.value || null);
              setCursors([null]);
              setReady(null);
            }}
          >
            <option value="">Все статусы</option>
            {Object.entries(RUN_STATUSES).map(([v, label]) => (
              <option key={v} value={v}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <button className={button} disabled={disabled} onClick={refresh}>
          Обновить исследования
        </button>
      </div>
      {loading && <p role="status">Читаем список исследований…</p>}
      {error && <p role="alert">{error}</p>}
      {page && (
        <>
          <p className="text-xs text-neutral-600">
            Список обновлён: {stamp(page.observed_at)}. Проверка файлов не
            атомарна с ресурсным snapshot.
          </p>
          {page.history_mode === "current_session_only" && (
            <p>
              История между сессиями не включена. Доступно только разрешённое
              продолжение текущей рабочей сессии.
            </p>
          )}
          {!page.rows.length ? (
            <p>Исследований не найдено.</p>
          ) : (
            <div
              role="region"
              aria-label="Прокрутка списка исследований"
              tabIndex={0}
              className="max-w-full overflow-x-auto rounded border border-neutral-200"
            >
              <table
                aria-label="Исследования"
                className="w-full min-w-[960px] border-collapse text-left text-sm"
              >
                <thead className="bg-neutral-100">
                  <tr>
                    {[
                      "Исследование",
                      "Цель / этап",
                      "Даты UTC",
                      "Статус / автор",
                      "Рабочие данные",
                      "Действия",
                    ].map((x) => (
                      <th key={x} scope="col" className="border-b p-3">
                        {x}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {page.rows.map((row) => {
                    const allowed = (kind: string) =>
                      row.availability.some(
                        (a) => a.action === kind && a.state === "allowed",
                      );
                    const resume = row.status === "paused" && allowed("resume"),
                      open = row.status === "active" && allowed("open");
                    const restore =
                      page.history_mode === "saved_history" &&
                      row.status !== "completed" &&
                      allowed("restore");
                    const reasons = [
                      ...new Set(
                        row.availability
                          .filter((a) => a.action === "restore")
                          .flatMap((a) => a.reasons ?? []),
                      ),
                    ];
                    const idOk = runId(row.run_id);
                    return (
                      <tr key={row.run_id}>
                        <th
                          scope="row"
                          className="max-w-[240px] break-words border-b p-3 font-medium"
                        >
                          <span>{row.dataset_name || "Имя не сохранено"}</span>
                          <small className="block break-all font-normal">
                            {row.run_id}
                          </small>
                        </th>
                        <td className="border-b p-3">
                          {row.target_column || "Цель не сохранена"}
                          <small className="block">
                            Этап не определён; уточняется при открытии
                          </small>
                        </td>
                        <td className="border-b p-3">
                          <span className="block">
                            Создано: {stamp(row.created_at)}
                          </span>
                          Последнее действие: {stamp(row.last_active_at)}
                        </td>
                        <td className="border-b p-3">
                          {RUN_STATUSES[row.status]}
                          <small className="block break-all">
                            {row.author && !row.author.includes("@")
                              ? row.author
                              : "Автор не указан"}
                          </small>
                        </td>
                        <td className="border-b p-3">
                          {dataLabels[row.working_data ?? "unknown"]}
                        </td>
                        <td className="min-w-[220px] space-y-2 border-b p-3">
                          {open && (
                            <button
                              className={button}
                              disabled={disabled || !idOk}
                              onClick={() => void action(row, "open")}
                            >
                              Открыть
                            </button>
                          )}
                          {resume && (
                            <button
                              className={button}
                              disabled={disabled || !idOk}
                              onClick={() => void action(row, "resume")}
                            >
                              Продолжить
                            </button>
                          )}
                          {restore && !open && !resume && (
                            <button
                              className={button}
                              disabled={disabled || !idOk}
                              onClick={() => void action(row, "restore")}
                            >
                              Восстановить из исходного файла
                            </button>
                          )}
                          {allowed("view") && (
                            <button
                              className={button}
                              disabled={disabled || !idOk}
                              onClick={() => void view(row)}
                            >
                              Только просмотр
                            </button>
                          )}
                          {!idOk && (
                            <p>
                              Формат старой записи не поддерживает это действие.
                            </p>
                          )}
                          {!open &&
                            !resume &&
                            !restore &&
                            reasons.map((r) => (
                              <p key={r} className="text-xs">
                                {runReasons[r] ??
                                  "Действие требует повторной проверки сервером."}
                              </p>
                            ))}
                          {row.working_data === "unknown" &&
                            !open &&
                            !resume && (
                              <button
                                className={button}
                                disabled={disabled}
                                onClick={refresh}
                              >
                                Проверить ещё раз
                              </button>
                            )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
          <div className="flex flex-wrap gap-3">
            <button
              className={button}
              disabled={disabled || cursors.length === 1}
              onClick={() => setCursors((x) => x.slice(0, -1))}
            >
              Предыдущая страница
            </button>
            <button
              className={button}
              disabled={disabled || !page.next_cursor}
              onClick={() => setCursors((x) => [...x, page.next_cursor!])}
            >
              Следующая страница
            </button>
            <span>Страница {cursors.length}, до 20 строк</span>
          </div>
        </>
      )}
      {pending && (
        <div
          role="group"
          aria-label="Подтверждение восстановления"
          className="space-y-3 rounded border border-neutral-300 p-3"
        >
          <p>
            Восстановить исходный файл исследования {pending.row.run_id}?
            Промежуточные преобразования и вычисления автоматически не
            пересчитываются.
          </p>
          {pending.other && (
            <p>
              Сейчас открыто другое исследование. Рабочая сессия будет заменена;
              скрытое сохранение и отмена jobs не выполняются.
            </p>
          )}
          <button
            className={button}
            disabled={busy}
            onClick={() => void confirmRestore()}
          >
            Подтвердить восстановление
          </button>{" "}
          <button
            className={button}
            disabled={busy}
            onClick={() => setPending(null)}
          >
            Отмена
          </button>
        </div>
      )}
      {uncertain && (
        <button
          className={button}
          disabled={busy}
          onClick={() => void reconcile()}
        >
          Проверить состояние
        </button>
      )}
      {ready && (
        <div
          role="status"
          className="space-y-2 rounded border border-neutral-300 p-3"
        >
          <p>
            {ready.raw
              ? "Восстановлен исходный файл и история. Промежуточные преобразования и вычисления автоматически не пересчитаны."
              : "Рабочая сессия подтверждена. Исследование готово к открытию."}
          </p>
          <p className="break-all text-xs">
            Текущий контекст: {ready.context ?? "неизвестен"}; ревизия данных:{" "}
            {ready.dataRevision ?? "неизвестна"}.
          </p>
          {!STAGE_DEFS.some(
            (s) => s.key === ready.stage && !restricted.includes(s.key),
          ) && (
            <p>
              Сохранённый этап неизвестен или запрещён текущим доступом. Переход
              на страницу загрузки.
            </p>
          )}
          <button
            className={button}
            onClick={() => navigateResearch(ready.stage, restricted)}
          >
            Перейти к исследованию
          </button>
          <button className={button} onClick={refresh}>
            Вернуться к списку
          </button>
        </div>
      )}
      {history && (
        <div
          role="region"
          aria-label="История исследования"
          className="min-w-0 space-y-2 rounded border border-neutral-300 p-3"
        >
          <h3 className="font-medium">
            История {history.run_id} — только просмотр
          </h3>
          <p>
            Статус: {RUN_STATUSES[history.status as keyof typeof RUN_STATUSES]}.
            Контекст run:{" "}
            <span className="break-all">
              {history.context_id ?? "неизвестен"}
            </span>
            ; ревизия: {history.data_revision ?? "неизвестна"}. Это сохранённый
            контекст, а не восстановленные рабочие данные.
          </p>
          <p>
            Событий: {history.events_total ?? "неизвестно"}; показаны последние{" "}
            {history.events.length}.
          </p>
          <ul>
            {history.events.map((e, i) => (
              <li className="break-words text-sm" key={i}>
                {e.ts ? stamp(e.ts) : "Время неизвестно"} · {e.type} ·{" "}
                {STAGE_DEFS.find((s) => s.key === e.stage)?.label ??
                  "Этап неизвестен"}
              </li>
            ))}
          </ul>
          {history.checkpoints.map((c, i) => (
            <p key={i}>
              Точка: {c.label};{" "}
              {c.created_at ? stamp(c.created_at) : "дата неизвестна"}. Снимок
              автоматически не применяется.
            </p>
          ))}
          <a
            className="underline"
            href={`/api/v1/progress/runs/${history.run_id}/report?format=html`}
            target="_blank"
            rel="noopener noreferrer"
          >
            Открыть доступный отчёт
          </a>{" "}
          <button className={button} onClick={() => setHistory(null)}>
            Закрыть историю
          </button>
        </div>
      )}
    </section>
  );
}
