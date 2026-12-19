import forecastReportCatalog from "../../../config/forecast_print_scenes.json";
import {modelingReportScene} from '../../../packages/ui/print/modelingReport';
import modelingCatalog from '../../../config/modeling_print_scenes.json';
import edaCatalog from "../../../config/eda_print_scenes.json";
import preprocessingCatalog from "../../../config/preprocessing_print_scenes.json";
// apps/print-renderer/src/rendererCore.tsx
//
// PGV-08 — Sandboxed renderer container: ЧИСТОЕ ЯДРО рендерера
// (spec_passport_graphics_visual.md §13 строка PGV-08; критерий
// «Final image smoke кириллица/IH/A4, no-network/non-root/hard timeout»).
//
// Границы ядра (jest-оракулы rendererCore.test.ts):
//   • версии контрактов (pgv.render_payload/1, print-renderer/1, порт 8907);
//   • валидация payload (паритет кодов PGV-01: invalid_profile,
//     invalid_section_kind, empty_sections, missing_field, ...);
//   • dependency-манифест (AC17: missing browser/fonts/bundle → честный
//     render_dependency_unavailable, никогда не ложный ready; §12
//     «Readiness отдельно проверяет browser/fonts/print bundle»);
//   • sandbox-политика (AC19: JS/serviceWorkers выключены, все внешние
//     схемы блокируются, --force-color-profile=srgb для детерминизма);
//   • санитайзер frozen SVG (AC19: script/foreignObject/on*/внешние href);
//   • pHYs-инъекция 300 ppi (AC16: px⇄мм⇄ppi согласованы, PNG несёт
//     физический размер; 300 dpi = 11811 px/m);
//   • SSR print page ИЗ ОБЩЕГО БАНДЛА PGV-07 (§4.1: «без второй
//     реализации» — PrintPageFrame/printSections/printIh используются
//     напрямую, react-dom/server);
//   • hard timeout контракт (AC20: зажим в [1, hard], kill по превышении
//     — в renderWorker; тела ошибок с честной retryability).
//
// Чистота: без fetch/сети/времени/случайности; БЕЗ playwright-core
// (браузерный слой — renderWorker.ts, jest-оракулы ядро не тянут).

import React from "react";
import {SCIENCE_LAYOUT_VERSION,scienceSheetError} from "../../../packages/ui/print/scienceSheet";
import {PRINT_SPACING_PX} from "../../../packages/ui/print/printTheme";
import { renderToStaticMarkup } from "react-dom/server";
import { deflateSync } from "node:zlib";
import { pngCrc32 } from "./pngCrc32";
import { frozenSvgViewport } from "./frozenSvgViewport";
import { SharedPrintSection, SHARED_PRINT_VERSION, SHARED_WIRE_VERSION, SHARED_PRINT_CSS, SECTION_SPEC_KEYS, validateSharedSection } from "../../../packages/ui/print/sharedPrintPresenter";
import { PLATFORM_NOTICE_TEXT, PLATFORM_NOTICE_VERSION } from "../../../packages/ui/print/scientificPresentation";
import { CHART_VARS_LIGHT } from "../../../packages/ui/lib/chartVars";

import type { PrintProfileId, UnitDeclaration, VisualPrintSnapshotV1 } from "../../../packages/ui/print/printSchema";
import { PRINT_PROFILE_CATALOG, resolvePrintProfile } from "../../../packages/ui/print/printSchema";
import { PRINT_LIMITS } from "../../../packages/ui/print/printSchema";
import { PRINT_TYPE_SCALE } from "../../../packages/ui/print/printTheme";
import {
  PrintPageFrame,
  formatNumberRu,
} from "../../../packages/ui/print/printLayout";
import {
  PrintTableSection,
  PrintHeatmapSection,
  PrintCardsSection,
  PrintChartSection,
} from "../../../packages/ui/print/printSections";
import { PrintIhConditionalMatrix } from "../../../packages/ui/print/printIh";
import type { PrintIhConditionalInput } from "../../../packages/ui/print/printIh";
// PGV-13: печатные виды паспортов маршрутизируются на компоненты PGV-07 --
// единственная реализация печатной композиции паспорта/сравнения (§4.1),
// без второй реализации на Python (AC09/AC12/AC13).
import { PrintPassportPage, PrintPassportConfirmation } from "../../../packages/ui/print/printPassport";
import type { PrintPassportRecord, PrintPassportConfirmationMeta } from "../../../packages/ui/print/printPassport";
import { PrintPassportComparisonPage } from "../../../packages/ui/print/printComparison";
import type { PrintComparisonSnapshot } from "../../../packages/ui/print/printComparison";

// ── Версии контрактов ─────────────────────────────────────────────

/** Версия payload рендера (versioned, паритет схем PGV-01). */
export const RENDER_PAYLOAD_SCHEMA_VERSION = "pgv.render_payload/1";
export const SUPPORTED_RENDER_PAYLOAD_VERSIONS = [RENDER_PAYLOAD_SCHEMA_VERSION, SHARED_WIRE_VERSION] as const;

/** Версия рендерера (renderer_env.renderer_value снапшота, PGV-01 §6). */
export const RENDERER_VERSION = "print-renderer/1";

/** Пин шрифтового профиля контейнера (§12: fonts pinned). */
export const RENDERER_FONT_PROFILE = "print-fonts-dejavu/1";

/** Порт HTTP-сервиса рендера по умолчанию (не пересекается с 8000/3000/8501). */
export const RENDER_PORT_DEFAULT = 8907;

/**
 * Hard timeout по умолчанию — render_timeout_s каталога PGV-01 (60 s;
 * spec §18 «PDF до 60 s», §11 «Timeout убивает browser process/context»).
 * Пин через каталог: изменение PGV-01 автоматически видно оракулу.
 */
export const DEFAULT_HARD_TIMEOUT_S: number = PRINT_LIMITS.render_timeout_s;

// ── Payload: pgv.render_payload/1 ─────────────────────────────────

/**
 * Содержимое секции для рендера. Спек-метаданные (title/axes/legend/
 * units) живут в snapshot.display.sections (PGV-01); payload несёт
 * КОНТЕНТ секции — frozen данные producer'а, без пересчёта науки (AC06).
 */
export type RenderSectionContent =
  | { section_id: string; kind: "html_table"; title?: string | null; headings: { row: string[]; column: string[] }; rows: readonly (readonly string[])[]; rows_per_page?: number; caption?: string | null; units?: UnitDeclaration[] }
  | { section_id: string; kind: "html_heatmap"; title?: string | null; row_headings: readonly string[]; column_headings: readonly string[]; cells: readonly (readonly (number | null)[])[]; cell_texts: readonly (readonly (string | null)[])[]; domain?: [number, number] | null; units?: UnitDeclaration }
  | { section_id: string; kind: "html_cards"; title?: string | null; cards: readonly { label: string; value: string; unit?: { value: string | null; reason: string | null } }[] }
  | { section_id: string; kind: "ih_conditional"; title?: string | null; ih_input: PrintIhConditionalInput }
  | { section_id: string; kind: "recharts_svg"; title?: string | null; svg_xml?: string | null; height_px?: number }
  | { section_id: string; kind: "passport_record"; title?: string | null; record: PrintPassportRecord }
  | { section_id: string; kind: "passport_comparison"; title?: string | null; comparison: PrintComparisonSnapshot };

export type SharedRenderSection = RenderSectionContent & {spec?: any; shared_chart?: any; shared_table?: any; shared_heatmap?: any};

/** Payload POST /v1/render: frozen снапшот PGV-01 + контент секций. */
export interface RenderPagePayload {
  schema_version: typeof RENDER_PAYLOAD_SCHEMA_VERSION | typeof SHARED_WIRE_VERSION;
  request_id: string;
  snapshot: VisualPrintSnapshotV1;
  sections: readonly SharedRenderSection[];
  /** Опции рендера: timeout_s (зажим hard cap'ом, AC20); scale — только probe. */
  options?: { timeout_s?: number | null; scale?: number | null; page_set?: boolean; modeling_collection?: string; output_format?: "png"|"pdf" };
}

/** Нарушение валидации (паритет кодов PGV-01 для PGV-09-интеграции). */
export interface RenderPayloadViolation {
  code: string;
  path: string;
  message: string;
}

const SECTION_KINDS: readonly string[] = [
  "html_table",
  "html_heatmap",
  "html_cards",
  "ih_conditional",
  "recharts_svg",
  // PGV-13: печатные виды паспортов (P01/P02, §10.2).
  "passport_record",
  "passport_comparison",
];

function violation(code: string, path: string, message: string): RenderPayloadViolation {
  return { code, path, message };
}

/** Валидация payload: коды — паритет VIOLATION_CODES PGV-01 (422). */
export function validateRenderPayload(raw: unknown): {
  violations: RenderPayloadViolation[];
  payload: RenderPagePayload | null;
} {
  const out: RenderPayloadViolation[] = [];
  if (typeof raw !== "object" || raw === null) {
    return { violations: [violation("missing_field", ".", "payload обязан быть объектом")], payload: null };
  }
  const value = raw as Record<string, unknown>;

  const shared = value.schema_version === SHARED_WIRE_VERSION;
  if (value.schema_version !== RENDER_PAYLOAD_SCHEMA_VERSION && !shared) {
    out.push(
      violation(
        "schema_version_mismatch",
        "schema_version",
        `ожидается ${SUPPORTED_RENDER_PAYLOAD_VERSIONS.join(", ")}`,
      ),
    );
  }
  if (typeof value.request_id !== "string" || value.request_id.length === 0) {
    out.push(violation("missing_field", "request_id", "request_id обязателен"));
  }
  const snapshot = value.snapshot as VisualPrintSnapshotV1 | undefined;
  if (typeof snapshot !== "object" || snapshot === null) {
    out.push(violation("missing_field", "snapshot", "frozen snapshot (PGV-01) обязателен"));
    return { violations: out, payload: null };
  }
  const display=(snapshot as any).display;
  if(display?.presentation_version === modelingCatalog.report_version){
    const scene=modelingReportScene((snapshot as any).view_id,(snapshot as any).selection?.values||{});
    if(!scene || JSON.stringify(display.sections?.map((s:any)=>s.section_id))!==JSON.stringify(scene.section_ids) ||
       JSON.stringify(display.sections?.map((s:any)=>s.renderer_kind))!==JSON.stringify(scene.kinds))
      out.push(violation('invalid_payload','snapshot.display','incomplete modeling report composition'));
  } else if(display?.presentation_version === forecastReportCatalog.version){
    if((snapshot as any).view_id!==forecastReportCatalog.view_id ||
       JSON.stringify(display.sections?.map((s:any)=>[s.section_id,s.renderer_kind]))!==JSON.stringify([[forecastReportCatalog.section_id,forecastReportCatalog.kind]]) ||
       JSON.stringify(display.sections?.[0]?.shared_table?.columns?.map((c:any)=>c.id))!==JSON.stringify(forecastReportCatalog.columns))
      out.push(violation('invalid_payload','snapshot.display','incomplete forecast report composition'));
  } else if(display?.presentation_version != null){
    const catalog=display.presentation_version===modelingCatalog.version?modelingCatalog:display.presentation_version===edaCatalog.version?edaCatalog:preprocessingCatalog;
    const tabKey=display.presentation_version===modelingCatalog.version ? (((snapshot as any).view_id)==='modeling.traceability.cards'?'node_filter':((snapshot as any).view_id)==='modeling.backtest.comparison'?'modeling_tab':'modeling_stage') : display.presentation_version===edaCatalog.version?'eda_tab':'preprocessing_tab';
    const scene=catalog.scenes.find(s=>s.view_id===(snapshot as any).view_id && s.tab===(snapshot as any).selection?.values?.[tabKey]);
    if(display.presentation_version===edaCatalog.version && scene && 'series_keys' in scene && JSON.stringify(display.sections?.[0]?.shared_chart?.data?.series?.map((s:any)=>s.key))!==JSON.stringify(scene.series_keys)) out.push(violation('invalid_payload','snapshot.display.sections','incomplete EDA chart series'));
    if(display.presentation_version!==catalog.version || !scene || JSON.stringify(display.sections?.map((s:any)=>s.renderer_kind))!==JSON.stringify(scene.kinds)) out.push(violation("invalid_payload","snapshot.display","unknown preprocessing presentation or incomplete tab composition"));
  }
  const scienceError= scienceSheetError(snapshot);
  if(scienceError)out.push(violation("invalid_payload","snapshot.print.layout_version",scienceError));
  if (shared) {
    const notice = (snapshot as any).platform_notice;
    if ((snapshot as any).print?.presenter_version !== SHARED_PRINT_VERSION || notice?.version !== PLATFORM_NOTICE_VERSION || notice?.text !== PLATFORM_NOTICE_TEXT) {
      out.push(violation("invalid_payload", "snapshot.platform_notice", "versioned presenter and exact notice required"));
    }
  } else if ((snapshot as any).print?.presenter_version === SHARED_PRINT_VERSION) {
    out.push(violation("invalid_payload", "schema_version", "shared snapshot requires v2 wire"));
  }
  // Python's durable snapshot may omit optional notes. If supplied, they
  // must be strings before the payload reaches SSR; never coerce or mutate it.
  if (snapshot.warnings !== undefined &&
      (!Array.isArray(snapshot.warnings) || snapshot.warnings.some(item => typeof item !== "string"))) {
    out.push(violation("missing_field", "snapshot.warnings", "warnings обязан быть массивом строк"));
  }
  const profile = (snapshot as VisualPrintSnapshotV1).print?.profile_id;
  if (typeof profile !== "string" || resolvePrintProfile(profile) === undefined) {
    out.push(
      violation("invalid_profile", "snapshot.print.profile_id", "профиль обязан быть из каталога PGV-01"),
    );
  }

  // All entry points (HTTP and direct worker) share the same geometry gate.
  const options = value.options;
  if (options != null && (typeof options !== "object" || Array.isArray(options))) {
    out.push(violation("invalid_scale", "options", "options обязан быть объектом"));
  }
  const scale = (options as RenderPagePayload["options"])?.scale ?? 1;
  const geometry = typeof profile === "string" ? resolvePrintProfile(profile) : undefined;
  if (typeof scale !== "number" || !Number.isFinite(scale) || scale < 0.05 || scale > 1) {
    out.push(violation("invalid_scale", "options.scale", "scale: конечное число от 0.05 до 1 (mini-probe или полный профиль)"));
  } else if (geometry && Math.round(geometry.width_px * scale) * Math.round(geometry.height_px * scale) > PRINT_LIMITS.max_megapixels_per_page * 1_000_000) {
    out.push(violation("page_too_large", "options.scale", "страница превышает pixel budget PGV-01"));
  }

  if ((options as RenderPagePayload["options"])?.page_set != null) {
    if (typeof (options as RenderPagePayload["options"]).page_set !== "boolean" ||
      ((options as RenderPagePayload["options"]).page_set && (scale !== 1 || !Array.isArray(value.sections) ||
       value.sections.some((s: any) => !["passport_record", "passport_comparison"].includes(s?.kind) &&
        !((snapshot as any).print?.layout_version===SCIENCE_LAYOUT_VERSION && shared &&
          ["recharts_svg","html_table","html_heatmap","html_cards","ih_conditional"].includes(s?.kind))))))
      out.push(violation("invalid_selection", "options.page_set", "page-set requires full-size P01/P02 or versioned scientific V01"));
  }
  const collectionOptions=options as RenderPagePayload['options'];
  if(collectionOptions?.modeling_collection != null || collectionOptions?.output_format != null){
    if(collectionOptions?.modeling_collection!=='pgv.modeling_collection/1' ||
       (snapshot.print as any).collection_version!=='pgv.modeling_collection/1' ||
       display?.presentation_version!=='pgv.modeling_report/1' ||
       !['png','pdf'].includes(collectionOptions.output_format||'') ||
       collectionOptions.output_format!==((snapshot.print as any).output_format??'png') ||
       collectionOptions.page_set!==true || scale!==1)
      out.push(violation('invalid_selection','options.modeling_collection','versioned Modeling report collection required'));
  }
  const sections = value.sections;
  if (!Array.isArray(sections) || sections.length === 0) {
    out.push(violation("empty_sections", "sections", "список секций не может быть пустым"));
  } else {
    if (shared && (snapshot as any).display?.sections?.length !== sections.length) out.push(violation("invalid_payload", "sections", "frozen section coverage differs"));
    const seen = new Set<string>();
    sections.forEach((section, index) => {
      const path = `sections[${index}]`;
      const rec = section as Record<string, unknown> | null;
      if (typeof rec !== "object" || rec === null) {
        out.push(violation("missing_field", path, "секция обязана быть объектом"));
        return;
      }
      const kind = rec.kind;
      if (typeof kind !== "string" || !SECTION_KINDS.includes(kind)) {
        out.push(violation("invalid_section_kind", `${path}.kind`, "недопустимый renderer_kind секции"));
        return;
      }
      const sectionId = rec.section_id;
      if (typeof sectionId !== "string" || sectionId.length === 0) {
        out.push(violation("missing_field", `${path}.section_id`, "section_id обязателен"));
      } else if (seen.has(sectionId)) {
        out.push(violation("duplicate_section", `${path}.section_id`, "section_id не уникален"));
      } else {
        seen.add(sectionId);
      }
      if (shared) {
        const meta = ((snapshot as any).display?.sections ?? [])[index];
        const wanted = meta ? Object.fromEntries(SECTION_SPEC_KEYS.filter(k => k in meta).map(k => [k, meta[k]])) : null;
        if (!wanted || !sameFrozenValue(rec.spec, wanted) || meta.section_id !== rec.section_id || meta.renderer_kind !== kind) out.push(violation("invalid_payload", path + ".spec", "section metadata differs from frozen snapshot"));
        for (const key of ["shared_chart", "shared_table", "shared_heatmap"]) {
          if (!sameFrozenValue(rec[key], meta?.[key])) out.push(violation("invalid_payload", path + "." + key, "content differs from frozen snapshot"));
        }
        if ((['eda-cartesian/1','eda-intervals/1'].includes((rec.shared_chart as any)?.kind) || (rec.shared_heatmap as any)?.render_as==='eda-matrix/1') && (snapshot as any).display?.presentation_version!==edaCatalog.version) out.push(violation('invalid_payload',path,'EDA models require the versioned EDA presentation'));
        const error = validateSharedSection(rec);
        if (error) out.push(violation("invalid_payload", path, error));
        if (rec.shared_chart || rec.shared_table || rec.shared_heatmap) return;
      }
      if (kind === "ih_conditional" && typeof rec.ih_input !== "object") {
        out.push(
          violation("missing_field", `${path}.ih_input`, "ih_conditional обязан нести frozen ih_input"),
        );
      }
      if (kind === "html_table" && typeof rec.headings !== "object") {
        out.push(violation("missing_table_headings", `${path}.headings`, "таблица обязана нести headings"));
      }
      if (kind === "html_heatmap") {
        if (!Array.isArray(rec.row_headings) || !Array.isArray(rec.column_headings)) {
          out.push(violation("missing_field", `${path}`, "теплокарта обязана нести заголовки строк/колонок"));
        }
        if (!Array.isArray(rec.cells)) {
          out.push(violation("missing_field", `${path}.cells`, "теплокарта обязана нести ячейки"));
        }
      }
      if (kind === "html_cards" && !Array.isArray(rec.cards)) {
        out.push(violation("missing_field", `${path}.cards`, "карточки обязаны нести cards"));
      }
      if (kind === "passport_record") {
        // PGV-13 (P01): полная запись pgv.passport_history/1 обязана
        // быть встроена (контент не фабрикуется, §3.6/AC09/AC12).
        const record = rec.record;
        if (typeof record !== "object" || record === null || Array.isArray(record)) {
          out.push(violation("missing_field", `${path}.record`, "passport_record обязан нести frozen запись паспорта"));
        } else if (typeof (record as Record<string, unknown>).schema_version !== "string") {
          out.push(violation("missing_field", `${path}.record.schema_version`, "запись паспорта обязана нести schema_version"));
        }
      }
      if (kind === "passport_comparison") {
        // PGV-13 (P02): frozen сравнение pgv.passport_comparison/1
        // обязано быть встроено (AC13).
        const comparison = rec.comparison;
        if (typeof comparison !== "object" || comparison === null || Array.isArray(comparison)) {
          out.push(violation("missing_field", `${path}.comparison`, "passport_comparison обязан нести frozen сравнение"));
        } else if (typeof (comparison as Record<string, unknown>).schema_version !== "string") {
          out.push(violation("missing_field", `${path}.comparison.schema_version`, "сравнение обязано нести schema_version"));
        }
      }
    });
  }

  if (out.length > 0) return { violations: out, payload: null };
  return { violations: [], payload: value as unknown as RenderPagePayload };
}

// ── Dependency-манифест (AC17: без ложного ready) ─────────────────

export const DEPENDENCY_CHECKS: readonly string[] = ["browser", "fonts", "bundle"];

export interface DependencyInputs {
  /** Путь к executable Chromium (null/пустой — зависимости нет). */
  browserExecutable: string | null;
  /** Пинованные файлы шрифтов (пусто — зависимости нет). */
  fontFiles: readonly string[];
  /** Print-бандл PGV-07 импортирован и резолвится. */
  bundleLoaded: boolean;
}

export interface DependencyManifest {
  dependency_status: "available" | "unavailable" | "unknown";
  unavailable_reason: string | null;
  checks: { browser: boolean; fonts: boolean; bundle: boolean };
  renderer_version: string;
  font_profile: string;
}

/**
 * Честный манифест зависимостей (§12): readiness отдельно проверяет
 * browser/fonts/print bundle; первый недостающий ресурс даёт
 * детерминированную причину (missing_browser/missing_fonts/missing_bundle).
 * Код причины потребляется как render_dependency_unavailable (AC17,
 * terminal — бесполезный retry исключён).
 */
export function buildDependencyManifest(inputs: DependencyInputs): DependencyManifest {
  const browserOk = typeof inputs.browserExecutable === "string" && inputs.browserExecutable.length > 0;
  const fontsOk = Array.isArray(inputs.fontFiles) && inputs.fontFiles.length > 0;
  const bundleOk = inputs.bundleLoaded === true;
  let status: DependencyManifest["dependency_status"] = "available";
  let reason: string | null = null;
  if (!browserOk) {
    status = "unavailable";
    reason = "missing_browser";
  } else if (!fontsOk) {
    status = "unavailable";
    reason = "missing_fonts";
  } else if (!bundleOk) {
    status = "unavailable";
    reason = "missing_bundle";
  }
  return {
    dependency_status: status,
    unavailable_reason: reason,
    checks: { browser: browserOk, fonts: fontsOk, bundle: bundleOk },
    renderer_version: RENDERER_VERSION,
    font_profile: RENDERER_FONT_PROFILE,
  };
}

// ── Sandbox-политика (AC19) ───────────────────────────────────────

/**
 * Аргументы запуска Chromium: детерминизм (--force-color-profile=srgb,
 * --font-render-hinting=none, --hide-scrollbars) + отключение фоновых
 * сетевых/компонентных служб. Chromium-песочница НЕ выключается
 * (--no-sandbox не используется) — контейнер работает от non-root
 * пользователя; в orchestrator-средах без user namespaces документируется
 * deployment-README (risks R1) — граница сети/скриптов держится слоями
 * ниже (JS off, request-block, CSP, network none).
 */
export function buildSandboxLaunchSpec(): {
  chromiumArgs: string[];
  pageContextOptions: { javaScriptEnabled: false; serviceWorkers: "block"; bypassCSP: false };
} {
  return {
    chromiumArgs: [
      "--disable-background-networking",
      "--disable-component-update",
      "--disable-sync",
      "--disable-extensions",
      "--disable-breakpad",
      "--disable-dev-shm-usage",
      "--disable-gpu",
      "--no-first-run",
      "--no-default-browser-check",
      "--no-pings",
      "--metrics-recording-only",
      "--force-color-profile=srgb",
      "--font-render-hinting=none",
      "--hide-scrollbars",
      "--disable-features=Translate,BackForwardCache,OptimizationHints,MediaRouter",
    ],
    pageContextOptions: {
      javaScriptEnabled: false,
      serviceWorkers: "block",
      bypassCSP: false,
    },
  };
}

export interface RequestPolicy {
  shouldBlock(url: string): boolean;
  /** Причина блокировки (для журнала; null — не блокируется). */
  blockReason(url: string): string | null;
}

/**
 * Политика запросов страницы (AC19: «Script/remote image/SSRF/file URL
 * не исполняются»): все внешние/файловые схемы блокируются ДО сети;
 * разрешены только data: и about:blank (страница — инлайн-HTML от SSR).
 */
export function buildRequestPolicy(): RequestPolicy {
  const shouldBlock = (url: string): boolean => {
    const normalized = (url ?? "").trim().toLowerCase();
    // Empty is a non-request sentinel retained for compatibility, not a URL.
    return !(normalized === "" || normalized === "about:blank" || normalized.startsWith("data:"));
  };
  return {
    shouldBlock,
    blockReason(url: string): string | null {
      if (!shouldBlock(url)) return null;
      const lowered = url.toLowerCase().trim();
      if (lowered.startsWith("file://")) return "file_url_blocked";
      if (lowered.startsWith("data:") || lowered === "about:blank") return null;
      return "external_url_blocked";
    },
  };
}

// ── Санитайзер frozen SVG (AC19) ──────────────────────────────────

export interface SanitizeResult {
  xml: string;
  warnings: string[];
}

/**
 * Санитайзер СЕРИАЛИЗОВАННОЙ научной геометрии (frozen producer SVG,
 * §4.1 passthrough). Пользовательский HTML/SVG запрещён — вход идёт
 * только из frozen снапшота; санитайзер — защита в глубину:
 *   • <script>…</script> удаляются;
 *   • foreignObject удаляется (HTML-in-SVG);
 *   • on*-обработчики удаляются;
 *   • внешние ссылки (http/https/file/blob/protocol-relative) в
 *     href/src/xlink:href заменяются честным пустым значением.
 * Удаления НЕ молчаливы: каждое попадает в warnings (fail-visible).
 */
export function sanitizeFrozenSvg(xml: string): SanitizeResult {
  const warnings: string[] = [];
  let out = xml ?? "";
  if (/<script[\s>]/i.test(out)) {
    out = out.replace(/<script[\s\S]*?<\/script\s*>/gi, "").replace(/<script[^>]*\/?>/gi, "");
    warnings.push("svg: удалён <script>");
  }
  if (/foreignObject/i.test(out)) {
    out = out.replace(/<foreignObject[\s\S]*?<\/foreignObject\s*>/gi, "").replace(/<foreignObject[^>]*\/?>/gi, "");
    warnings.push("svg: удалён foreignObject");
  }
  if (/\son[a-zA-Z]+\s*=/i.test(out)) {
    out = out.replace(/\son[a-zA-Z]+\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)/gi, "");
    warnings.push("svg: удалены on*-обработчики");
  }
  // Allow only local fragments / inline data, including unquoted references.
  // Unknown schemes and relative URLs are denied, not guessed to be harmless.
  out = out.replace(/(\s(?:href|xlink:href|src)\s*=\s*)(?:"([^"]*)"|'([^']*)'|([^\s>]+))/gi,
    (_match, prefix: string, double: string, single: string, bare: string) => {
      const value = double ?? single ?? bare ?? "";
      if (value.startsWith("#") || !buildRequestPolicy().shouldBlock(value)) {
        const quote = double !== undefined ? '"' : single !== undefined ? "'" : '"';
        return `${prefix}${quote}${value}${quote}`;
      }
      warnings.push("svg: удалены внешние ссылки (href/src)");
      return `${prefix}""`;
    });
  return { xml: out, warnings: [...new Set(warnings)] };
}

// ── Hard timeout (AC20) ───────────────────────────────────────────

/**
 * Эффективный таймаут: зажим запроса в [1, hardCap]. Запрос больше cap
 * НЕ расширяет hard limit (§11: «Timeout убивает … не оставляет
 * неограниченный thread»); неположительные значения — минимум 1 s.
 */
export function clampTimeoutSeconds(requested: number | null | undefined, hardCap: number): number {
  const cap = Math.max(1, Math.floor(hardCap));
  if (typeof requested !== "number" || !Number.isFinite(requested)) return cap;
  return Math.min(cap, Math.max(1, Math.floor(requested)));
}

/** Коды ошибок рендера и их честная повторяемость (для X-Render-Retryable). */
export const ERROR_BODY_RETRYABILITY: Record<string, boolean> = {
  render_dependency_unavailable: false,
  render_timeout: true,
  renderer_busy: true,
  invalid_payload: false,
  payload_too_large: false,
  // PGV13-VIS-01: контент не умещается в страницу при обязательной
  // типографике — явный отказ (§7 «без скрытого усечения»), не повтор.
  render_content_overflow: false,
  export_too_large: false,
  internal_render_error: false,
};

/** HTTP-статус overflow-guard'а — семья §7 «Превышение — 413». */
export const RENDER_CONTENT_OVERFLOW_HTTP_STATUS = 413;

/** Допуск на субпиксельное округление при замере поверхности (px). */
export const SURFACE_OVERFLOW_TOLERANCE_PX = 1;

export interface SurfaceOverflowMetrics {
  scrollWidth: number;
  clientWidth: number;
  scrollHeight: number;
  clientHeight: number;
}

/**
 * PGV13-VIS-01: умещается ли контент в печатную поверхность (§7 «Длинные
 * таблицы/подписи пагинируются до rasterization … не разрезать строки» и
 * «Превышение … без скрытого усечения»). Переполнение по ширине ИЛИ
 * высоте (с допуском 1px) — violation: страница не может молча обрезать
 * строки/оси/легенду. Pure-функция (оракул rendererCore.test).
 */
export function detectSurfaceOverflow(
  metrics: SurfaceOverflowMetrics,
  tolerancePx: number = SURFACE_OVERFLOW_TOLERANCE_PX,
): boolean {
  return (
    metrics.scrollWidth > metrics.clientWidth + tolerancePx ||
    metrics.scrollHeight > metrics.clientHeight + tolerancePx
  );
}

/**
 * Ошибка overflow-guard'а: контент превышает геометрию профиля при
 * обязательной физической типографике. Операторский выбор — другой
 * профиль/размер либо явный отказ (§7).
 */
export class RenderContentOverflowError extends Error {
  readonly code = "render_content_overflow";
  readonly retryable = false;
  constructor(metrics: SurfaceOverflowMetrics) {
    super(
      `render_content_overflow: контент превышает печатную поверхность ` +
        `${metrics.clientWidth}x${metrics.clientHeight} px ` +
        `(scroll ${metrics.scrollWidth}x${metrics.scrollHeight} px); ` +
        `скрытое усечение запрещено (spec §7) — выберите другой профиль/размер либо страничный комплект (page-set)`,
    );
    this.name = "RenderContentOverflowError";
  }
}

export interface RenderErrorBody {
  error: { code: string; message: string; retryable: boolean; renderer_version: string };
}

/** Единое тело ошибки рендера (потребитель — PGV-09 document_jobs). */
export function buildErrorBody(code: string, message: string): RenderErrorBody {
  const retryable = ERROR_BODY_RETRYABILITY[code] ?? false;
  return { error: { code, message, retryable, renderer_version: RENDERER_VERSION } };
}

// ── PNG: pHYs-инъекция (AC16) ─────────────────────────────────────

const PNG_SIGNATURE = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

function pngChunk(type: string, data: Buffer): Buffer {
  const len = Buffer.alloc(4);
  len.writeUInt32BE(data.length, 0);
  const typeBuf = Buffer.from(type, "ascii");
  const crc = Buffer.alloc(4);
  crc.writeUInt32BE(pngCrc32(Buffer.concat([typeBuf, data])), 0);
  return Buffer.concat([len, typeBuf, data, crc]);
}

/** ppi → px/метр (PNG pHYs, unit=1): 300 ppi → 11811 px/m. */
export function ppiToPixelsPerMeter(ppi: number): number {
  return Math.round(ppi / 0.0254);
}

export interface PngStructureInfo {
  width: number;
  height: number;
  hasPhys: boolean;
  physPpuX: number | null;
  physPpuY: number | null;
  idatBytes: number;
}

/** Байт-разбор PNG (смоук внутри контейнера — без растровых библиотек). */
export function parsePngChunks(png: Buffer): PngStructureInfo {
  if (png.length < 8 || !png.subarray(0, 8).equals(PNG_SIGNATURE)) {
    throw new Error("Не PNG: сигнатура не совпала");
  }
  let offset = 8;
  let width = 0;
  let height = 0;
  let hasPhys = false;
  let physPpuX: number | null = null;
  let physPpuY: number | null = null;
  let idatBytes = 0;
  while (offset + 8 <= png.length) {
    const len = png.readUInt32BE(offset);
    const type = png.toString("ascii", offset + 4, offset + 8);
    const data = png.subarray(offset + 8, offset + 8 + len);
    if (type === "IHDR") {
      width = data.readUInt32BE(0);
      height = data.readUInt32BE(4);
    } else if (type === "pHYs") {
      hasPhys = true;
      physPpuX = data.readUInt32BE(0);
      physPpuY = data.readUInt32BE(4);
    } else if (type === "IDAT") {
      idatBytes += len;
    }
    offset += 12 + len;
    if (type === "IEND") break;
  }
  return { width, height, hasPhys, physPpuX, physPpuY, idatBytes };
}

/**
 * Вставка/замена pHYs чанка (AC16): PNG рендера несёт ФИЗИЧЕСКИЙ размер
 * профиля (300 ppi → 11811 px/m). Чанк ставится сразу после IHDR (до
 * PLTE/IDAT — требования PNG-спеки к порядку ancillary chunks), CRC
 * пересчитывается, существующий pHYs заменяется (идемпотентность).
 * Байты изображения (IHDR/IDAT/IEND) не меняются.
 */
export function injectPngPhys(png: Buffer, ppi: number): Buffer {
  if (png.length < 8 || !png.subarray(0, 8).equals(PNG_SIGNATURE)) {
    throw new Error("injectPngPhys: вход не PNG (сигнатура)");
  }
  const ppu = ppiToPixelsPerMeter(ppi);
  const phys = Buffer.alloc(9);
  phys.writeUInt32BE(ppu, 0);
  phys.writeUInt32BE(ppu, 4);
  phys[8] = 1; // unit = метр
  const physChunk = pngChunk("pHYs", phys);
  const chunks: Buffer[] = [PNG_SIGNATURE];
  let offset = 8;
  let ended = false;
  while (offset + 12 <= png.length) {
    const length = png.readUInt32BE(offset);
    const end = offset + length + 12;
    if (end > png.length) throw new Error("injectPngPhys: truncated PNG chunk");
    const type = png.toString("ascii", offset + 4, offset + 8);
    if (offset === 8 && (type !== "IHDR" || length !== 13)) throw new Error("injectPngPhys: missing IHDR");
    if (type !== "pHYs") chunks.push(png.subarray(offset, end));
    if (type === "IHDR") chunks.push(physChunk);
    offset = end;
    if (type === "IEND") { ended = true; break; }
  }
  if (!ended || offset !== png.length) throw new Error("injectPngPhys: incomplete PNG");
  return Buffer.concat(chunks);
}

// ── SSR print page (§4.1: общий бандл PGV-07, без второй реализации) ──

const CSP_META =
  "default-src 'none'; img-src data:; style-src 'unsafe-inline'; font-src 'none'; script-src 'none'; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'";

function renderSectionElement(
  section: SharedRenderSection,
  pageIndex: number,
  pageCount: number,
  shared = false,
  width = 1900,
  layout?: {pageHeight:number;single:boolean;profileId:string;reportTables?:boolean},
): React.ReactElement {
  if (shared && (section.shared_chart || section.shared_table || section.shared_heatmap)) {
    return React.createElement(SharedPrintSection, {key: section.section_id, section, width, layout});
  }
  if (section.kind === "passport_record") {
    // PGV-13 (P01): печатная страница паспорта -- компонент PGV-07
    // (PrintPassportPage): провенанс + ВСЕ группы существующей схемы,
    // honest-баннеры content-гэпов/unsupported_schema (AC09/AC12/§8).
    return React.createElement(PrintPassportPage, {
      key: section.section_id,
      record: section.record,
      scienceMode: Boolean(layout),
      pageIndex,
      pageCount,
    });
  }
  if (section.kind === "passport_comparison") {
    // PGV-13 (P02): печатное сравнение -- компонент PGV-07
    // (PrintPassportComparisonPage): дельты по этапам, категории/
    // списки/качественные изменения, confirmation reused, honest gaps
    // (AC11/AC13/§9).
    return React.createElement(PrintPassportComparisonPage, {
      key: section.section_id,
      snapshot: section.comparison,
      scienceMode: Boolean(layout),
      pageIndex,
      pageCount,
    });
  }
  if (section.kind === "html_table") {
    return React.createElement(PrintTableSection, {
      key: section.section_id,
      spec: shared ? section.spec : {
        section_id: section.section_id,
        renderer_kind: "html_table",
        title: section.title ?? null,
        axes: [],
        legend_ordering: [],
        table_headings: section.headings,
        heatmap_scale: null,
        units: section.units ?? [],
      },
      headings: section.headings,
      rows: section.rows,
      rowsPerPage: section.rows_per_page,
      caption: section.caption ?? null,
    });
  }
  if (section.kind === "html_heatmap") {
    const domain: [number, number] = section.domain ?? defaultHeatDomain(section.cells);
    return React.createElement(PrintHeatmapSection, {
      key: section.section_id,
      spec: shared ? section.spec : {
        section_id: section.section_id,
        renderer_kind: "html_heatmap",
        title: section.title ?? null,
        axes: [],
        legend_ordering: [],
        table_headings: null,
        heatmap_scale: {
          domain,
          units: section.units ?? { value: null, reason: "dimensionless" },
        },
        units: [],
      },
      rowHeadings: section.row_headings,
      columnHeadings: section.column_headings,
      cellValue: (row: number, column: number) => section.cells[row]?.[column] ?? null,
      cellText: (row: number, column: number) => {
        const text = section.cell_texts?.[row]?.[column];
        if (text !== null && text !== undefined) return text;
        const cell = section.cells[row]?.[column];
        return cell === null || cell === undefined ? "нет данных" : formatNumberRu(cell, 1);
      },
    });
  }
  if (section.kind === "html_cards") {
    return React.createElement(PrintCardsSection, {
      key: section.section_id,
      spec: shared ? section.spec : {
        section_id: section.section_id,
        renderer_kind: "html_cards",
        title: section.title ?? null,
        axes: [],
        legend_ordering: [],
        table_headings: null,
        heatmap_scale: null,
        units: [],
      },
      cards: section.cards,
    });
  }
  if (section.kind === "ih_conditional") {
    return React.createElement(
      "section",
      { key: section.section_id, style: { display: "flex", flexDirection: "column", gap: 8 } },
      [
        section.title ? React.createElement("h3", { key: "t", style: { fontSize: PRINT_TYPE_SCALE.section, fontWeight: 600, margin: 0 } }, section.title) : null,
        React.createElement(PrintIhConditionalMatrix, { key: "ih", input: section.ih_input }),
      ],
    );
  }
  // recharts_svg: научная геометрия — сериализованный frozen SVG
  // (§4.1 passthrough: экранная геометрия, не вторая реализация).
  const sanitized = sanitizeFrozenSvg(section.svg_xml ?? "");
  if (!sanitized.xml.trim()) {
    return React.createElement(
      "section",
      { key: section.section_id, "data-testid": "print-chart-unwired" },
      React.createElement(
        "p",
        { style: { fontSize: PRINT_TYPE_SCALE.body, color: "#525252" } },
        "научная геометрия не приложена к frozen снапшоту (подключение экранной геометрии — PGV-10…12); график не фабрикуется",
      ),
    );
  }
  const viewport = frozenSvgViewport(sanitized.xml);
  return React.createElement(PrintChartSection, {
    key: section.section_id,
    legendMode: shared ? "source" : "legacy",
    spec: shared ? section.spec : {
      section_id: section.section_id,
      renderer_kind: "recharts_svg",
      title: section.title ?? null,
      axes: [],
      legend_ordering: [],
      table_headings: null,
      heatmap_scale: null,
      units: [],
    },
    // Frozen SVG already declares its viewport. Do not invent 900px of blank space.
    heightPx: section.height_px ?? null,
    // The full-width viewport belongs to science_sheet/1. Historical v1/v2
    // frames retain their frozen physical geometry and overflow semantics.
    children: layout && viewport ? React.createElement("svg", {
      "data-testid": "frozen-svg-print-width",
      xmlns: "http://www.w3.org/2000/svg",
      width: width - 2,
      height: viewport.height * (width - 2) / viewport.width,
      viewBox: `0 0 ${viewport.width} ${viewport.height}`,
      preserveAspectRatio: "xMinYMin meet",
      style: {display: "block", ...Object.fromEntries(Object.entries(CHART_VARS_LIGHT).map(([name,value])=>["--"+name,value]))},
    }, React.createElement("g", {
      "data-testid": "frozen-svg-geometry",
      // A vector viewport scales the frozen coordinate system and typography
      // together. No XML rewrite, CSS transform overflow, raster stretch or crop.
      dangerouslySetInnerHTML: {__html: sanitized.xml},
    })) : React.createElement("div", {
      style: {...Object.fromEntries(Object.entries(CHART_VARS_LIGHT).map(([name,value])=>["--"+name,value])),
        ...(viewport ? {width:viewport.width,height:viewport.height} : {width:"100%",maxWidth:"100%"})},
      dangerouslySetInnerHTML: {__html:sanitized.xml},
    }),
  });
}

/** Домен шкалы теплокарты по фактическим ячейкам (без фабкации: пусто → [0, 1]). */
function defaultHeatDomain(cells: readonly (readonly (number | null)[])[]): [number, number] {
  let min = Number.POSITIVE_INFINITY;
  let max = Number.NEGATIVE_INFINITY;
  for (const row of cells) {
    for (const cell of row) {
      if (cell === null || cell === undefined) continue;
      if (cell < min) min = cell;
      if (cell > max) max = cell;
    }
  }
  if (!Number.isFinite(min) || !Number.isFinite(max)) return [0, 1];
  return [min, max];
}

export interface PrintHtmlResult {
  html: string;
  /** Предупреждения санитайзера (fail-visible, AC19). */
  sanitizer_warnings: string[];
}

/**
 * Полный HTML print page из frozen снапшота И ОБЩЕГО БАНДЛА PGV-07:
 * lang="ru", CSP meta (default-src 'none'), base about:blank, инлайн-тело
 * (print-бандл сам несёт светлую тему инлайном — AC04). Никаких <script>
 * и внешних URL: страница рендерится с JS-off и request-block'ом (AC19).
 */
export function buildPrintHtml(
  payload: RenderPagePayload,
  pageIndex: number,
  pageCount: number,
): string {
  const snapshot = payload.snapshot;
  const shared = payload.schema_version === SHARED_WIRE_VERSION;
  const science = (snapshot.print as any).layout_version === SCIENCE_LAYOUT_VERSION;
  const passportSnapshot = snapshot as unknown as {
    documents?: { print_kind?: string };
    checkpoint?: PrintPassportConfirmationMeta | null;
  };
  const confirmation = passportSnapshot.documents?.print_kind === "P01"
    ? passportSnapshot.checkpoint : null;
  const profileId = snapshot.print.profile_id;
  const profile = resolvePrintProfile(profileId) ?? PRINT_PROFILE_CATALOG[0];
  // scale — только для быстрого probe/readiness (мини-рендер); продовые
  // рендеры всегда scale=1 (полные px профиля, лимит 12 MP PGV-01).
  const scale = payload.options?.scale ?? 1;
  // PGV13-VIS-01: P01/P02 — документные секции; верх страницы несёт
  // документ (h1 + провенанс), рамка не дублирует мету (консолидация
  // колонтитулов). Подвал §7 печатается рамкой всегда.
  const documentSections =
    payload.sections.length > 0 &&
    payload.sections.every(
      (section) => section.kind === "passport_record" || section.kind === "passport_comparison",
    );
  const reportFlow=(snapshot.display as any).presentation_version === "pgv.modeling_report/1";
  const ReportContainer = (reportFlow ? "article" : React.Fragment) as React.ElementType;
  const body = renderToStaticMarkup(
    React.createElement(
      PrintPageFrame,
      {
        snapshot,
        pageIndex,
        pageCount,
        profileId: profile.id,
        scale,
        headerMode: documentSections ? "none" : "meta",
        platformNotice: shared ? (snapshot as any).platform_notice : undefined,
      },
      confirmation ? React.createElement(PrintPassportConfirmation, { checkpoint: confirmation }) : null,
      React.createElement(ReportContainer, reportFlow?{
        "data-testid":"print-science-article","data-print-role":"V01","data-report-flow":"true",
        "data-print-source-refs":JSON.stringify([snapshot.result.result_ref]),
      }:null, payload.sections.map((section,sectionIndex) => {
        const layout = science ? {pageHeight:profile.height_px,single:payload.sections.length===1,profileId:profile.id,reportTables:reportFlow || (snapshot.display as any).presentation_version === "pgv.forecast_report/1"} : undefined;
        const content = React.createElement(React.Fragment, {key:section.section_id},
          renderSectionElement(section,pageIndex,pageCount,shared,science ? profile.width_px-2*PRINT_SPACING_PX.page_margin : profile.width_px-284,layout),
          shared && section.spec?.caption ? React.createElement("p",{style:{fontSize:PRINT_TYPE_SCALE.small}},section.spec.caption) : null,
          shared && section.spec?.notes?.length ? React.createElement("ul",{style:{fontSize:PRINT_TYPE_SCALE.small}},section.spec.notes.map((note:string,i:number)=>React.createElement("li",{key:i},note))) : null);
        if(reportFlow)return React.createElement("section",{key:section.section_id,"data-report-section":section.section_id,"data-report-section-index":sectionIndex},
          React.createElement("div",{"data-print-keep":section.kind==="recharts_svg"?"true":undefined},content));
        if (!science || documentSections) return content;
        return React.createElement("article",{key:section.section_id,"data-testid":"print-science-article","data-print-role":"V01","data-print-source-refs":JSON.stringify([snapshot.result.result_ref])},
          React.createElement("div",{"data-print-keep":section.kind==="recharts_svg"?"true":undefined},content));
      })),
    ),
  );
  const sanitizerWarnings: string[] = [];
  for (const section of payload.sections) {
    if (section.kind === "recharts_svg" && section.svg_xml) {
      sanitizerWarnings.push(...sanitizeFrozenSvg(section.svg_xml).warnings);
    }
  }
  const html = [
    "<!DOCTYPE html>",
    '<html lang="ru">',
    "<head>",
    '<meta charset="utf-8">',
    `<meta http-equiv="Content-Security-Policy" content="${CSP_META}">`,
    '<base href="about:blank">',
    // Reset: поверхность профиля — от (0,0); фон страницы белый на весь
    // документ (AC04: непрозрачный light-print, без прозрачных полей).
    "<style>html,body{margin:0;padding:0;background:#FFFFFF}</style>",
    shared ? `<style>${SHARED_PRINT_CSS}</style>` : "",
    `<title>${escapeHtml(snapshot.display.title)}</title>`,
    "</head>",
    "<body>",
    body,
    "</body>",
    "</html>",
  ].join("");
  return html;
}

export function escapeHtml(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

/** Key order is not significant; frozen values and types are. */
function sameFrozenValue(a: any, b: any): boolean {
  if (a === b) return true;
  if (Array.isArray(a) && Array.isArray(b)) return a.length === b.length && a.every((v, i) => sameFrozenValue(v, b[i]));
  if (a && b && typeof a === "object" && typeof b === "object" && !Array.isArray(a) && !Array.isArray(b)) {
    const keys = Object.keys(a); return keys.length === Object.keys(b).length && keys.every(k => Object.prototype.hasOwnProperty.call(b, k) && sameFrozenValue(a[k], b[k]));
  }
  return false;
}
