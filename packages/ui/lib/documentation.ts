import { apiFetch } from "./browserTransport";
// packages/ui/lib/documentation.ts
//
// DOCLOG-4 (спека §12, §17): клиент API документирования /v1/documentation.
// Типы -- контракты роутера apps/api/routers/documentation.py; все запросы
// credentials: include (cookie-сессия -- субъект-суррогат DOCLOG-0).
// Каждый клиент возвращает дискриминированный результат
// { ok: true, data } | { ok: false, status } -- UI честно рендерит
// негативные состояния §12.3 (forbidden/offline/409), не бросая исключения
// в слой компонентов.

import { getApiBase } from "./apiClient";

/** База /v1/documentation (тот же first-party /api-прокси в проде). */
export function documentationApiUrl(path: string): string {
  return `${getApiBase()}/v1/documentation${path}`;
}

// ── Типы контракта (§11 состояния генерации, §17 ответы) ────────────

export type RenditionState = "ready" | "failed";
export type JobState = "queued" | "rendering" | "ready" | "failed" | "cancelled";
export type CompletenessStatus = "complete" | "partial";

export interface RenditionSummary {
  rendition_id: string;
  revision_id: string;
  snapshot_id: string;
  run_id: string;
  format: string;
  redaction_profile: string;
  state: RenditionState;
  media_type: string;
  size_bytes: number;
  content_sha256: string;
  storage_key: string;
  job_id: string | null;
  created_by: string | null;
  created_at: string;
  // DOCLOG-9: организационный профиль выпуска ('' -- безпрофильный).
  org_profile_id?: string;
}

export interface RevisionSummary {
  revision_id: string;
  document_id: string;
  snapshot_id: string;
  run_id: string;
  version_no: number;
  created_by: string | null;
  created_at: string;
  captured_at?: string | null;
  completeness_status?: CompletenessStatus | null;
  /** DOCLOG-6 (§11): вычисленное состояние оси содержания. */
  lifecycle_state?: LifecycleState | null;
  renditions: RenditionSummary[];
}

export interface DocumentSummary {
  document_id: string;
  run_id: string;
  kind_code: string;
  title: string;
  current_revision_id: string | null;
  created_by: string | null;
  created_at: string;
  revisions: RevisionSummary[];
}

export interface SnapshotClaim {
  text: string;
  event_refs: string[];
  result_refs: string[];
  validity: "current" | "stale" | "unknown";
  evidence_level: string | null;
}

export interface SnapshotSection {
  code: string;
  kind: string;
  title: string;
  methodology_stage: string | null;
  claims: SnapshotClaim[];
}

/** Frozen ReportSnapshot (doclog.report_snapshot/1, §10.1). */
export interface SnapshotPayload {
  schema_version: string;
  snapshot_id: string;
  research_run_id: string;
  context_id: string | null;
  data_revision: number | null;
  data_ref: string | null;
  data_digest: { algorithm: string; value: string } | null;
  source_cutoff: Record<string, unknown>;
  captured_at: string;
  template: { id: string; version: string };
  knowledge_version: string | null;
  locale: string;
  display_timezone: string;
  classification: string;
  redaction_profile: string;
  completeness: { status: CompletenessStatus; missing_refs: string[] };
  reproducibility: { status: string; reasons: string[] };
  sections: SnapshotSection[];
  dependencies: string[];
  approval: null;
}

export interface JobPayload {
  execution_state?: string | null;
  job_id: string;
  run_id: string;
  snapshot_id: string;
  format: string;
  redaction_profile: string;
  revision_id: string | null;
  rendition_id: string | null;
  state: JobState;
  error_code: string | null;
  attempt: number;
  created_at: string;
  updated_at: string;
  rendition: RenditionSummary | null;
  // PGV-14 (аддитивно в ready job DTO): фактический формат готовых байтов
  // (запрошенный png intent может быть опубликован как zip page-set) и
  // ссылка на metadata JSON sidecar (protected rendition content route).
  output_format?: string;
  metadata_url?: string;
}

export interface ApiResult<T> {
  /** false -- HTTP-отказ (403/404/409/400) либо сеть недоступна. */
  ok: boolean;
  /** HTTP-статус; null -- сеть/исключение (offline, §12.3). */
  status: number | null;
  /** Тело ответа (только при ok=true). */
  data?: T;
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
      return { ok: false, status: resp.status };
    }
    const data = (await resp.json()) as T;
    return { ok: true, status: resp.status, data };
  } catch {
    // Сеть недоступна -- честный offline (§12.3: offline не «нет документов»).
    return { ok: false, status: null };
  }
}

// ── Клиенты §17 ─────────────────────────────────────────────────────

/**
 * C01 (DOCLOG-E2E-RECHECK-1-FIX): разрешение ТЕКУЩЕГО исследования для
 * перехода в «Документы» без ?run= (общий пункт меню /documentation не
 * передаёт активный ResearchRun). Источник -- тот же GET /v1/progress/
 * trace, что использует ProgressDrawer (единый источник run_id слоя 1):
 * cookie-сессия -- субъект-суррогат DOCLOG-0. Отсутствие run (нет
 * датасета/запуска) -- честная { ok: true, data: { run_id: null } },
 * не ошибка сети.
 */
export function resolveCurrentRun(): Promise<
  ApiResult<{ run_id: string | null }>
> {
  return requestJson<{ run_id?: string | null }>(
    `${getApiBase()}/v1/progress/trace`,
  ).then((result): ApiResult<{ run_id: string | null }> =>
    result.ok
      ? {
          ok: true,
          status: result.status,
          data: { run_id: result.data?.run_id || null },
        }
      : { ok: false, status: result.status },
  );
}

export function listDocuments(
  runId: string,
  kind?: string | null,
): Promise<ApiResult<{ run_id: string; documents: DocumentSummary[] }>> {
  const suffix = kind ? `?kind=${encodeURIComponent(kind)}` : "";
  return requestJson(documentationApiUrl(`/runs/${encodeURIComponent(runId)}/documents${suffix}`));
}

export function createDraft(
  runId: string,
  kind: string,
  options?: { refresh?: boolean; idempotency_key?: string },
): Promise<ApiResult<{ document: DocumentSummary; revision: RevisionSummary }>> {
  return requestJson(documentationApiUrl(`/runs/${encodeURIComponent(runId)}/documents`), {
    method: "POST",
    body: JSON.stringify({
      kind,
      refresh: options?.refresh ?? false,
      ...(options?.idempotency_key ? { idempotency_key: options.idempotency_key } : {}),
    }),
  });
}

export function getRevision(
  revisionId: string,
): Promise<ApiResult<{
  revision: RevisionSummary;
  document: DocumentSummary;
  snapshot: SnapshotPayload;
  renditions: RenditionSummary[];
}>> {
  return requestJson(documentationApiUrl(`/revisions/${encodeURIComponent(revisionId)}`));
}

export function requestRendition(
  revisionId: string,
  format: string,
  options?: { org_profile_id?: string },
): Promise<ApiResult<{ job: JobPayload; status_url: string }>> {
  return requestJson(documentationApiUrl(`/revisions/${encodeURIComponent(revisionId)}/renditions`), {
    method: "POST",
    // DOCLOG-9 (§19): организационный профиль -- часть формы выпуска
    // (обязателен для docx/pdfa; resolve/валидатор -- сервер).
    body: JSON.stringify({
      format,
      ...(options?.org_profile_id ? { org_profile_id: options.org_profile_id } : {}),
    }),
  });
}

export function getJob(jobId: string): Promise<ApiResult<{ job: JobPayload }>> {
  return requestJson(documentationApiUrl(`/jobs/${encodeURIComponent(jobId)}`));
}

export function cancelJob(jobId: string): Promise<ApiResult<{ job: JobPayload }>> {
  return requestJson(documentationApiUrl(`/jobs/${encodeURIComponent(jobId)}/cancel`), {
    method: "POST",
  });
}

/** Прямая ссылка на байты готового rendition (GET content, §17). */
export function renditionContentUrl(renditionId: string): string {
  return documentationApiUrl(`/renditions/${encodeURIComponent(renditionId)}/content`);
}

/** Прямая ссылка на preview HTML (GET, §17) -- для iframe src, не fetch. */
export function revisionPreviewUrl(revisionId: string): string {
  return documentationApiUrl(`/revisions/${encodeURIComponent(revisionId)}/preview`);
}

// ── DOCLOG-9: профили организации (§15, §19 строка DOCLOG-9) ─────────

export interface OrgProfileSummary {
  profile_id: string;
  schema_version: string;
  name: string;
  version_no: number;
  format: string;
  status: "active" | "retired";
  language: string;
  title_prefix: string;
  footer_text: string;
  organization: string;
  validate_conformance: boolean;
  sign_contents: boolean;
  anchor_registry: boolean;
  worm_lock: boolean;
  created_by: string | null;
  created_at: string;
  retired_by: string | null;
  retired_at: string | null;
}

/** Список профилей организации (фильтр по формату; аноним -- 404). */
export function listOrgProfiles(
  format?: string,
): Promise<ApiResult<{ profiles: OrgProfileSummary[]; count: number }>> {
  const suffix = format ? `?format=${encodeURIComponent(format)}` : "";
  return requestJson(documentationApiUrl(`/org-profiles${suffix}`));
}

export interface RenditionValidationRecord {
  validation_id: string;
  rendition_id: string;
  job_id: string;
  run_id: string;
  profile_id: string;
  profile_version_no: number;
  format: string;
  validator: string;
  result: "passed" | "failed";
  findings: string[];
  signature_manifest: Record<string, unknown> | null;
  checked_at: string;
}

/** Записи валидации выпуска (passed/failed -- обе честно). */
export function getRenditionValidations(
  renditionId: string,
): Promise<ApiResult<{ validations: RenditionValidationRecord[]; count: number }>> {
  return requestJson(
    documentationApiUrl(`/renditions/${encodeURIComponent(renditionId)}/validations`),
  );
}

export interface SignatureVerification {
  validator: string;
  result: "passed" | "failed" | "not_signed";
  findings: string[];
}

/** Верификация detached-подписи (HMAC; НЕ юридическая ЭП). */
export function verifyRenditionSignature(
  renditionId: string,
): Promise<ApiResult<{ verification: SignatureVerification }>> {
  return requestJson(
    documentationApiUrl(`/renditions/${encodeURIComponent(renditionId)}/verify-signature`),
    { method: "POST" },
  );
}

// ── DOCLOG-6: согласование и архив (§11, §16, §17) ──────────────────

export type LifecycleState =
  | "draft"
  | "ready_for_review"
  | "approved"
  | "published"
  | "rejected"
  | "retracted"
  | "superseded";

export type LifecycleEvent =
  | "approval_requested"
  | "approved"
  | "rejected"
  | "published"
  | "retracted"
  | "superseded";

export interface ApprovalPayload {
  approval_id: string;
  revision_id: string;
  document_id: string;
  run_id: string;
  decision: "approve" | "reject";
  actor_subject: string;
  actor_via: string;
  policy: string;
  policy_version: string;
  reason: string;
  snapshot_payload_sha256: string;
  approval_manifest: Array<{
    rendition_id: string;
    format: string;
    content_sha256: string;
  }>;
  created_at: string;
}

export interface LifecycleRecordPayload {
  record_id: string;
  document_id: string;
  revision_id: string;
  run_id: string;
  event: LifecycleEvent;
  actor_subject: string | null;
  reason: string;
  details: Record<string, unknown>;
  created_at: string;
}

export interface RetentionPayload {
  document_id: string;
  run_id: string;
  hold: boolean;
  hold_reason: string;
  updated_by: string | null;
  updated_at: string;
}

/** Различия двух ревизий одного документа (§17 diff; без пересчётов). */
export interface DiffPayload {
  revision_id: string;
  against_revision_id: string;
  metadata: Record<string, { from: unknown; to: unknown }>;
  claims: {
    added: Array<{ code: string; text: string; validity: string | null }>;
    removed: Array<{ code: string; text: string; validity: string | null }>;
    validity_changed: Array<{
      text: string;
      from: string | null;
      to: string | null;
    }>;
  };
  recalculated: false;
}

export interface ArchiveBundlePayload {
  bundle_id: string;
  run_id: string;
  member_count: number;
  manifest_sha256: string;
  created_at: string;
}

export interface RestoreDrillReport {
  bundle_id: string;
  run_id: string;
  ok: boolean;
  checked_refs: number;
  missing: string[];
  mismatched: string[];
  ref_errors: string[];
  duration_ms: number;
}

/** Запрос согласования: draft -> ready_for_review (§11). */
export function requestApproval(
  revisionId: string,
): Promise<ApiResult<{ revision: RevisionSummary }>> {
  return requestJson(
    documentationApiUrl(`/revisions/${encodeURIComponent(revisionId)}/approvals`),
    { method: "POST", body: JSON.stringify({ action: "request" }) },
  );
}

/** Решение согласующего: approve | reject (§11/AC07, bound hash). */
export function decideApproval(
  revisionId: string,
  decision: "approve" | "reject",
  options?: { reason?: string; expected_snapshot_sha256?: string },
): Promise<ApiResult<{ revision: RevisionSummary; approval: ApprovalPayload }>> {
  return requestJson(
    documentationApiUrl(`/revisions/${encodeURIComponent(revisionId)}/approvals`),
    {
      method: "POST",
      body: JSON.stringify({
        decision,
        ...(options?.reason ? { reason: options.reason } : {}),
        ...(options?.expected_snapshot_sha256
          ? { expected_snapshot_sha256: options.expected_snapshot_sha256 }
          : {}),
      }),
    },
  );
}

/** Публикация согласованной версии (§11; bound-hash верификация). */
export function publishRevision(
  revisionId: string,
): Promise<ApiResult<{ revision: RevisionSummary }>> {
  return requestJson(
    documentationApiUrl(`/revisions/${encodeURIComponent(revisionId)}/publish`),
    { method: "POST" },
  );
}

/** Отзыв опубликованной версии с причиной (append-only, §11). */
export function retractRevision(
  revisionId: string,
  reason: string,
): Promise<ApiResult<{ revision: RevisionSummary }>> {
  return requestJson(
    documentationApiUrl(`/revisions/${encodeURIComponent(revisionId)}/retract`),
    { method: "POST", body: JSON.stringify({ reason }) },
  );
}

/** История жизненного цикла ревизии (§12.2 «История»). */
export function getLifecycle(
  revisionId: string,
): Promise<ApiResult<{ revision_id: string; records: LifecycleRecordPayload[] }>> {
  return requestJson(
    documentationApiUrl(`/revisions/${encodeURIComponent(revisionId)}/lifecycle`),
  );
}

/** Diff двух ревизий одного документа (§17; по замороженным данным). */
export function getRevisionDiff(
  revisionId: string,
  againstRevisionId: string,
): Promise<ApiResult<DiffPayload>> {
  return requestJson(
    documentationApiUrl(
      `/revisions/${encodeURIComponent(revisionId)}/diff?against=${encodeURIComponent(againstRevisionId)}`,
    ),
  );
}

/** Retention hold/release на документе (§16.1). */
export function setRetention(
  documentId: string,
  action: "hold" | "release",
  reason?: string,
): Promise<ApiResult<{ retention: RetentionPayload }>> {
  return requestJson(
    documentationApiUrl(`/documents/${encodeURIComponent(documentId)}/retention`),
    {
      method: "POST",
      body: JSON.stringify({ action, ...(reason ? { reason } : {}) }),
    },
  );
}

/** Архивный пакет запуска (§16/AC18; manifest без self-hash §13.3). */
export function createArchiveBundle(
  runId: string,
): Promise<ApiResult<ArchiveBundlePayload>> {
  return requestJson(documentationApiUrl(`/runs/${encodeURIComponent(runId)}/archive`), {
    method: "POST",
  });
}

/** Restore drill пакета: missing/mismatched НЕ маскируются (AC18). */
export function verifyArchiveBundle(
  runId: string,
  bundleId: string,
): Promise<ApiResult<RestoreDrillReport>> {
  return requestJson(
    documentationApiUrl(`/runs/${encodeURIComponent(runId)}/archive/verify`),
    { method: "POST", body: JSON.stringify({ bundle_id: bundleId }) },
  );
}
