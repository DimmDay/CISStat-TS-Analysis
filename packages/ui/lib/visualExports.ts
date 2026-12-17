import { parseExportErrorBody, exportAuthorityErrorText } from "./exportErrors";
import { apiFetch } from "./browserTransport";
// packages/ui/lib/visualExports.ts
//
// PGV-10 (spec_passport_graphics_visual.md §10.1/§11/§13, строка
// PGV-10): клиент «Скачать PNG» научных визуализаций остановок
// upload/validation/preprocessing.
//
// Контракт §11: POST /v1/documentation/runs/{run_id}/visuals ->
// freeze durable visual_result -> VisualPrintSnapshot/1 (screen_svg --
// сериализация СВОЕГО chart-узла) -> V01 revision -> PNG job -> 202 +
// status_url. Наука не запускается (AC06); CAS expected_context
// (context_id трассы -- единый источник слоя 1, паритет
// resolveCurrentRun) -- 409 context_changed при смене данных (AC07).
//
// run_id резолвится тем же GET /v1/progress/trace, что и «Документы»
// (урок C01 DOCLOG-E2E-RECHECK-1: единый источник run_id слоя 1).

import { getApiBase } from "./apiClient";
import { documentationApiUrl } from "./documentation";

export interface VisualExportJob {
  job_id: string;
  state: string;
  format: string;
  attempt: number;
  print_revision_id: string | null;
  error_code: string | null;
  created_at: string | null;
  rendition_id?: string | null;
  rendition_state?: string | null;
}

export interface VisualExportOutcome {
  run_id: string;
  view_id: string;
  result_artifact_id: string | null;
  result_ref: string | null;
  snapshot_artifact_id: string | null;
  document_id: string;
  print_revision_id: string;
  print_kind: string;
  profile_id: string;
  job: VisualExportJob;
  status_url: string;
}

export interface VisualSourceSummary {
  view_id: string;
  module_id: string;
  stop_id: string;
  renderer_kind: string;
  applicability: string;
  title: string;
  export_ready: boolean;
  latest_result: {
    artifact_id: string;
    result_ref: string | null;
    digest: string | null;
    computed_at: string | null;
    computed_at_reason: string | null;
    context_id: string | null;
    data_revision: number | null;
  } | null;
  latest_snapshot: {
    artifact_id: string;
    profile_id: string | null;
    captured_at: string | null;
  } | null;
  unavailable_reason: string | null;
}

export interface ApiResult<T> {
  ok: boolean;
  status: number | null;
  data?: T;
  /** Плоское тело ошибки §17 ({code, message}) при HTTP-отказе. */
  error?: { code: string | null; message: string | null };
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<ApiResult<T>> {
  try {
    const resp = await apiFetch(url, {
      credentials: "include",
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
    });
    if (!resp.ok) {
      let error: { code: string | null; message: string | null } = {
        code: null,
        message: null,
      };
      try {
        error = parseExportErrorBody(await resp.json());
      } catch {
        // тело не JSON -- честные null-коды (статус остаётся).
      }
      return { ok: false, status: resp.status, error };
    }
    const data = (await resp.json()) as T;
    return { ok: true, status: resp.status, data };
  } catch {
    // Сеть недоступна -- честный offline (§12.3).
    return { ok: false, status: null };
  }
}

/** run_id текущего исследования (единый источник слоя 1 -- /trace). */
export function resolveCurrentRunForExport(): Promise<ApiResult<{ run_id: string | null; context_id?: string | null }>> {
  return requestJson<{ run_id?: string | null; context_id?: string | null }>(
    `${getApiBase()}/v1/progress/trace`,
  ).then((result): ApiResult<{ run_id: string | null; context_id?: string | null }> =>
    result.ok
      ? {
          ok: true,
          status: result.status,
          data: {
            run_id: result.data?.run_id || null,
            context_id: result.data?.context_id || null,
          },
        }
      : { ok: false, status: result.status },
  );
}

/**
 * SVIS-09: response-bound identity показанного frozen результата
 * (result_ref/context/data_revision). UI СОХРАНЯЕТ её в момент показа
 * и переиспользует при экспорте -- клик не делает свежего
 * «доказательства показа» (§6 SVIS-09, строка 1).
 */
export interface VisualSourceIdentity {
  result_ref: string | null;
  context_id: string | null;
  data_revision: number | null;
  digest: string | null;
}

/** Bind export to the same response as the displayed data, never a later latest. */
export function visualSourceIdentityFromHeaders(
  headers?: Pick<Headers, "get">,
): VisualSourceIdentity | null {
  const resultRef = headers?.get("X-Visual-Result-Ref");
  const contextId = headers?.get("X-Visual-Context-Id");
  const revision = headers?.get("X-Visual-Data-Revision");
  if (!resultRef || !contextId || revision == null || !/^\d+$/.test(revision)) return null;
  const dataRevision = Number(revision);
  if (!Number.isSafeInteger(dataRevision)) return null;
  return { result_ref: resultRef, context_id: contextId, data_revision: dataRevision, digest: null };
}

export interface VisualResponseIdentity { visualIdentity?: VisualSourceIdentity | null }
/** Commit scientific body and identity from the same HTTP response, including detail caches. */
export async function readVisualResponse<T>(response:Response):Promise<T & VisualResponseIdentity>{
  const body=await response.json();
  const identity=visualSourceIdentityFromHeaders(response.headers);
  return identity?{...body,visualIdentity:identity}:body;
}

export interface RequestVisualExportInput {
  runId: string;
  viewId: string;
  /** Сериализованный SVG chart-узла ЭТОГО view (не первый SVG документа). */
  screenSvg?: string | null;
  /** CAS: контекст, который видит аналитик (context_id трассы). */
  expectedContextId?: string | null;
  /**
   * SVIS-09: response-bound привязка -- result_ref показанного ответа
   * (бэкенд сверяет связь ДО создания артефакта; расхождение -- 409).
   */
  resultRef?: string | null;
  /** SVIS-09: ревизия данных показанного ответа (CAS -- 409 при гонке). */
  expectedDataRevision?: number | null;
  /**
   * SVIS-09: resolved display selection (active subview/series/entity/
   * window/table sort/filter) -- значимая метадата print identity.
   */
  selection?: Record<string, string | number | boolean | null> | null;
  profileId?: string;
  format?: "png"|"pdf";
  dateColumn?: string | null;
}

/**
 * SVIS-09: captureVisualSourceIdentity -- ОДНОКРАТНЫЙ захват identity
 * последнего frozen результата view (GET /visual-sources) в МОМЕНТ
 * ПОКАЗА; view без frozen результата/сеть недоступны -- честное null
 * (не фабрикация).
 */
export async function captureVisualSourceIdentity(
  runId: string,
  viewId: string,
): Promise<VisualSourceIdentity | null> {
  const result = await listVisualSources(runId);
  if (!result.ok || !result.data) return null;
  const source = (result.data.sources ?? []).find(
    (item) => item.view_id === viewId,
  );
  const latest = source?.latest_result ?? null;
  if (!latest) return null;
  return {
    result_ref: latest.result_ref ?? null,
    context_id: latest.context_id ?? null,
    data_revision: latest.data_revision ?? null,
    digest: latest.digest ?? null,
  };
}

/** POST /visuals: поставить PNG-экспорт view в очередь (202). */
export function requestVisualExport(
  input: RequestVisualExportInput,
): Promise<ApiResult<VisualExportOutcome>> {
  const body: Record<string, unknown> = {
    view_id: input.viewId,
    ...(input.format ? {format:input.format} : {}),
    ...(input.profileId ? { profile_id: input.profileId } : {}),
    ...(input.screenSvg ? { screen_svg: input.screenSvg } : {}),
    ...(input.expectedContextId ? { expected_context_id: input.expectedContextId } : {}),
    // SVIS-09: response-bound identity + resolved display selection.
    ...(input.resultRef ? { result_ref: input.resultRef } : {}),
    ...(typeof input.expectedDataRevision === "number"
      ? { expected_data_revision: input.expectedDataRevision }
      : {}),
    ...(input.selection && Object.keys(input.selection).length > 0
      ? { selection: input.selection }
      : {}),
    ...(input.dateColumn ? { date_column: input.dateColumn } : {}),
  };
  return requestJson<VisualExportOutcome>(
    documentationApiUrl(`/runs/${encodeURIComponent(input.runId)}/visuals`),
    { method: "POST", body: JSON.stringify(body) },
  );
}

/** GET /visual-sources: доступные frozen inputs (без запуска науки). */
export function listVisualSources(
  runId: string,
): Promise<ApiResult<{ run_id: string; sources: VisualSourceSummary[] }>> {
  return requestJson(
    documentationApiUrl(`/runs/${encodeURIComponent(runId)}/visual-sources`),
  );
}

/**
 * Человеческая фраза честного отказа (§10.1 «Unavailable/loading имеет
 * причину»; паритет кодов роутера PGV-10).
 */
export function visualExportErrorText(status: number | null, code: string | null): string {
  if (status === null) return "Сеть недоступна — экспорт не выполнен.";
  const authorityError = exportAuthorityErrorText(code);
  if (authorityError) return authorityError;
  switch (code) {
    case "context_changed":
      return "Данные изменились после показа — обновите представление и повторите экспорт.";
    case "source_unavailable":
      return "Зафиксированный результат недоступен — откройте представление заново и повторите.";
    case "screen_svg_required":
    case "invalid_screen_svg":
      return "Печатная геометрия графика не приложена — разверните график и повторите.";
    case "view_out_of_scope":
      return "Экспорт этого вида появится в отдельной поставке.";
    case "unknown_view":
      return "Неизвестный вид визуализации.";
    case "invalid_profile":
      return "Профиль печати вне каталога.";
    case "quota_exceeded":
      return status === 402 ? "Лимит ресурсов для экспорта исчерпан — обратитесь к администратору."
        : "Очередь печати переполнена — повторите позднее.";
    case "export_too_large":
      return "Экспорт превышает допустимый объём. Для печатного отчёта сузьте выборку или выберите CSV/JSON.";
    case "render_content_overflow":
      return "Таблица или график не помещается в печатное поле. Выберите A4, сузьте выборку или скачайте CSV/JSON.";
    case "retry_limit_exceeded":
      return "Исчерпаны попытки рендера — обратитесь в поддержку.";
    case "not_found":
      return "Исследование недоступно в этой среде.";
    default:
      return status >= 500
        ? "Экспорт временно недоступен — повторите позднее."
        : "Экспорт не выполнен — повторите попытку.";
  }
}


/** Full frozen Modeling tables and JSON; no PNG job, no SVG requirement. */
export async function requestVisualData(input:RequestVisualExportInput):Promise<ApiResult<Blob>> {
  try {
    const response=await apiFetch(documentationApiUrl(`/runs/${encodeURIComponent(input.runId)}/visuals`),{
      method:'POST',credentials:'include',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({view_id:input.viewId,format:'data',result_ref:input.resultRef,
        expected_context_id:input.expectedContextId,expected_data_revision:input.expectedDataRevision,
        selection:input.selection??{}}),
    });
    if(!response.ok)return {ok:false,status:response.status,error:parseExportErrorBody(await response.json())};
    if(!response.headers.get('content-type')?.startsWith('application/zip'))return {ok:false,status:response.status,error:{code:'unsupported_format',message:null}};
    return {ok:true,status:response.status,data:await response.blob()};
  } catch {return {ok:false,status:null};}
}
