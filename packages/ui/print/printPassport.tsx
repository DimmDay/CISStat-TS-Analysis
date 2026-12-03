// packages/ui/print/printPassport.tsx
//
// PGV-07 — Shared pure print layout: печатная страница паспорта свойств
// ряда (spec_passport_graphics_visual.md §8 «Печатный паспорт выводит все
// группы существующей схемы, units, unavailable reasons/warnings/schema/
// calculation version и provenance. Не сокращается до rows/columns/claim
// counts. Неизвестная schema — unsupported_schema/missing fields, не
// пустая «готовая» картинка»).
//
// Вход — frozen запись истории паспортов (зеркало item'а
// PassportHistoryReader PGV-05: schema pgv.passport_history/1, XOR-поля
// «ключ»+«ключ_reason», content_status/content_gap_reason). Компонент
// НЕ пересчитывает паспорт и НЕ фетчит: pure presentation.
//
// Честность (AC12/§8): отсутствие факта печатается причиной
// (legacy_unknown/integrity_failure), не выдуманным значением; content-гэп
// — баннер без паспортных таблиц; неизвестная схема — баннер
// unsupported_schema; неизвестные print'у группы НЕ выбрасываются —
// печатаются по ключу словаря.

import {PassportScienceHeading} from "./scienceSheet";
import React from "react";
import {
  formatNumberRu,
  formatPrintTime,
  shortRef,
} from "./printLayout";
import { PRINT_PALETTE,
  PRINT_SPACING_PX, PRINT_TYPE_SCALE } from "./printTheme";

/**
 * Версии схемы паспорта, известные печатному слою (§8: «Неизвестная
 * schema — unsupported_schema»). Источник — документация движка сравнения
 * app/core/passport.py («v1.0 vs v1.1 / v1.1 vs v1.2»); будущие версии
 * добавляются в этот allowlist вместе с их печатной поддержкой.
 */
export const KNOWN_PASSPORT_SCHEMA_VERSIONS: readonly string[] = [
  "passport/1.0",
  "passport/1.1",
  "passport/1.2",
];

/** Известные группы паспорта с человекочитаемыми подписями (§8 «все группы»). */
export const KNOWN_PASSPORT_GROUPS: readonly { key: string; label: string }[] = [
  { key: "basic_stats", label: "Базовые статистики" },
  { key: "freq", label: "Частота ряда" },
  { key: "stationarity", label: "Стационарность (ADF)" },
  { key: "determinism", label: "Детерминированность (R² тренда)" },
  { key: "autocorrelation", label: "Автокорреляция (Ljung–Box)" },
  { key: "normality", label: "Нормальность (Jarque–Bera)" },
  { key: "trend", label: "Тренд" },
  { key: "seasonality", label: "Сезонность" },
  { key: "hurst", label: "Показатель Хёрста" },
  { key: "correlations", label: "Автокорреляции (топ)" },
  { key: "fft", label: "FFT — периоды" },
  { key: "wavelet", label: "Вейвлет-анализ" },
];

export type PrintPassportContentStatus = "present" | "missing_artifact" | "corrupt";

/**
 * Frozen запись паспорта (зеркало item'а PGV-05). XOR-конвенция полей:
 * значение присутствует → reason null; отсутствует → null + явная причина.
 */
export interface PrintPassportRecord {
  schema_version: string;
  snapshot_ref: string | null;
  session_snapshot_id?: string | null;
  artifact_id: string | null;
  stage: string | null;
  universe: string | null;
  passport: Record<string, unknown> | null;
  content_status: PrintPassportContentStatus;
  content_gap_reason: string | null;
  target_column: string | null;
  date_column: string | null;
  context_id: string | null;
  data_revision: string | null;
  captured_at: string | null;
  created_at: string | null;
  fingerprint: string | null;
  fingerprint_reason: string | null;
  source_hash: string | null;
  source_hash_reason: string | null;
  passport_schema_version: string | null;
  passport_schema_version_reason: string | null;
  calculation_version: string | null;
  calculation_version_reason: string | null;
}

/** Frozen checkpoint metadata; a confirmation is not another passport. */
export interface PrintPassportConfirmationMeta {
  checkpoint_id: string | null;
  stage: string | null;
  confirmed_at: string | null;
  confirmed_at_reason: string | null;
  source_snapshot_ref: string | null;
  source_snapshot_ref_reason?: string | null;
  reused: boolean;
}

export function PrintPassportConfirmation({ checkpoint }: { checkpoint: PrintPassportConfirmationMeta }) {
  return (
    <section data-testid="passport-confirmation" style={{ border: `1px solid ${PRINT_PALETTE.border}`, padding: 8 }}>
      <h2 style={{ fontSize: PRINT_TYPE_SCALE.section, margin: "0 0 4px" }}>Подтверждение паспорта</h2>
      <ProvItem label="checkpoint" value={xorText(checkpoint.checkpoint_id, "legacy_unknown")} />
      <ProvItem label="этап подтверждения" value={checkpoint.stage ?? "неизвестно (legacy_unknown)"} />
      <ProvItem label="подтверждено" value={formatPrintTime(checkpoint.confirmed_at, checkpoint.confirmed_at_reason, "UTC")} />
      <ProvItem label="исходный снимок" value={xorText(checkpoint.source_snapshot_ref, checkpoint.source_snapshot_ref_reason)} />
      <ProvItem label="повторное использование" value={checkpoint.reused ? "Да — сохранён исходный паспорт" : "Нет"} />
    </section>
  );
}

// ── Универсальный рендер значений групп ──────────────────────────

const TREND_DIRECTIONS: Record<string, string> = {
  up: "восходящий",
  down: "нисходящий",
  flat: "горизонтальный",
};

function renderScalar(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "number") return formatNumberRu(value, 4);
  if (typeof value === "boolean") return value ? "Да" : "Нет";
  if (typeof value === "string") return value;
  if (Array.isArray(value)) {
    return value.length === 0 ? "—" : value.map((item) => renderScalar(item)).join("; ");
  }
  return String(value);
}

export interface PassportFieldRow {
  /** Метка поля (вложенные dict'ы — через точку). */
  label: string;
  value: string;
  /** Приглушение для служебных/неаппликабельных значений. */
  muted?: boolean;
}

/**
 * Плоское развёртывание группы паспорта в строки «метка — значение».
 * Особые случаи существующей схемы: trend.direction — словами;
 * is_stationary — «стационарен/нестационарен»; applicable=false + reason —
 * «не применимо: <причина>» (§8: unavailable reasons печатаются).
 * Неизвестные поля печатаются по ключу — ничего не выбрасывается.
 */
export function flattenPassportGroup(group: Record<string, unknown>, prefix = ""): PassportFieldRow[] {
  const rows: PassportFieldRow[] = [];
  for (const [key, value] of Object.entries(group)) {
    const label = prefix ? `${prefix}.${key}` : key;
    if (key === "applicable" && value === false) continue; // причина печатается рядом
    if (value !== null && typeof value === "object" && !Array.isArray(value)) {
      const nested = value as Record<string, unknown>;
      // §3.6: applicable:false + reason — «не применимо: <причина>». Ветка
      // достижима (PGV-07-FIX: ранее перехватывалась рекурсией по полям —
      // dead code, находка сертификации F-P7C3).
      if (nested.applicable === false) {
        rows.push({
          label,
          value: `не применимо: ${typeof nested.reason === "string" ? nested.reason : "причина не указана"}`,
          muted: true,
        });
        continue;
      }
      // Остальные plain-объекты — включая обёртки applicable:true —
      // разворачиваются по полям с префиксом (applicable печатается «Да»,
      // как на уровне группы); «[object Object]» невозможен (PGV-07-FIX).
      rows.push(...flattenPassportGroup(nested, label));
      continue;
    }
    if (key === "direction" && typeof value === "string" && TREND_DIRECTIONS[value]) {
      rows.push({ label, value: TREND_DIRECTIONS[value] });
      continue;
    }
    if (key === "is_stationary" && typeof value === "boolean") {
      rows.push({ label, value: value ? "стационарен" : "нестационарен" });
      continue;
    }
    rows.push({ label, value: renderScalar(value) });
  }
  return rows;
}

// ── Атомы ────────────────────────────────────────────────────────

function ProvItem({ label, value }: { label: string; value: string }) {
  return (
    <div style={{ display: "flex", gap: PRINT_SPACING_PX.item_gap, alignItems: "baseline" }}>
      <span style={{ fontSize: PRINT_TYPE_SCALE.small, color: PRINT_PALETTE.ink_faint, whiteSpace: "nowrap" }}>
        {label}:
      </span>
      <span
        style={{
          fontSize: PRINT_TYPE_SCALE.small,
          color: PRINT_PALETTE.ink_muted,
          fontFamily: "monospace",
          // Перенос длинных durable-refs внутри значения (без обрезания).
          overflowWrap: "anywhere",
        }}
      >
        {value}
      </span>
    </div>
  );
}

function xorText(value: string | null, reason: string | null | undefined): string {
  if (value) return value;
  if (reason) return `неизвестно (${reason})`;
  return "—";
}

// ── Страница паспорта ────────────────────────────────────────────

export interface PrintPassportPageProps {
  record: PrintPassportRecord;
  scienceMode?: boolean;
  pageIndex: number;
  pageCount: number;
}

/**
 * Печатный паспорт: провенанс (этап/снимок/время/context/data_revision/
 * fingerprint/source_hash/schema/версия расчёта) + ВСЕ группы существующей
 * схемы + неизвестные группы по ключу. Content-гэп — честный баннер без
 * фабкации таблиц; неизвестная схема — баннер unsupported_schema (§8).
 */
export function PrintPassportPage({ record, scienceMode = false }: PrintPassportPageProps) {
  const isKnownSchema =
    typeof record.passport_schema_version === "string" &&
    KNOWN_PASSPORT_SCHEMA_VERSIONS.includes(record.passport_schema_version);
  const contentGap = record.content_status !== "present" || record.passport === null;

  const knownKeys = new Set(KNOWN_PASSPORT_GROUPS.map((g) => g.key));
  const unknownGroupKeys = record.passport
    ? Object.keys(record.passport).filter((key) => !knownKeys.has(key))
    : [];

  return (
    <article
      data-testid="print-passport-page"
      data-print-source-refs={JSON.stringify([record.snapshot_ref])}
      data-print-role="P01"
      style={{
        backgroundColor: PRINT_PALETTE.page_background,
        color: PRINT_PALETTE.ink,
        // PGV13-VIS-01: документ внутри рамки PrintPageFrame — поля
        // страницы даёт рамка (12 мм); зазоры секций — 2 мм.
        padding: 0,
        boxSizing: "border-box",
        display: "flex",
        flexDirection: "column",
        gap: PRINT_SPACING_PX.block_gap,
      }}
    >
      <header style={{ borderBottom: `1px solid ${PRINT_PALETTE.border}`, paddingBottom: PRINT_SPACING_PX.item_gap }}>
        {scienceMode ? <PassportScienceHeading record={record} /> : <>
        <h1 style={{ fontSize: PRINT_TYPE_SCALE.title, fontWeight: 700, margin: 0 }}>
          Паспорт свойств ряда
          {record.stage ? `: ${record.stage}` : ""}
        </h1>
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: `${PRINT_SPACING_PX.item_gap}px ${PRINT_SPACING_PX.block_gap}px`,
            marginTop: PRINT_SPACING_PX.item_gap,
          }}
        >
          <ProvItem label="снимок" value={record.session_snapshot_id ?? shortRef(record.snapshot_ref)} />
          <ProvItem label="этап" value={record.stage ?? "—"} />
          <ProvItem label="вселенная" value={record.universe ?? "—"} />
          <ProvItem label="target" value={record.target_column ?? "—"} />
          <ProvItem label="даты" value={record.date_column ?? "—"} />
          <ProvItem label="context" value={record.context_id ?? "—"} />
          <ProvItem label="data_revision" value={record.data_revision ?? "—"} />
          <ProvItem
            label="captured_at"
            value={formatPrintTime(record.captured_at, record.captured_at ? null : "legacy_unknown")}
          />
          <ProvItem label="fingerprint" value={xorText(record.fingerprint, record.fingerprint_reason)} />
          <ProvItem label="source_hash" value={xorText(record.source_hash, record.source_hash_reason)} />
          <ProvItem
            label="schema"
            value={xorText(record.passport_schema_version, record.passport_schema_version_reason)}
          />
          <ProvItem
            label="версия расчёта"
            value={xorText(record.calculation_version, record.calculation_version_reason)}
          />
        </div>
        </>}
      </header>

      {contentGap ? (
        <div
          data-testid="print-passport-content-gap"
          style={{
            border: `1px solid ${PRINT_PALETTE.status_warning}`,
            color: PRINT_PALETTE.status_warning,
            padding: `${PRINT_SPACING_PX.item_gap}px ${PRINT_SPACING_PX.cell_pad}px`,
            fontSize: PRINT_TYPE_SCALE.body,
          }}
        >
          {scienceMode ? "Содержимое сохранённого паспорта недоступно. Значения не подменены текущими данными; точная причина сохранена в метаданных документа." : <>Паспорт недоступен из durable-источника: статус «{record.content_status}», причина
          «{record.content_gap_reason ?? "не указана"}». Содержимое не фабрикуется и не заменяется
          текущими данными (§8).</>}
        </div>
      ) : (
        <>
          {!isKnownSchema && (
            <div
              data-testid="print-passport-unsupported-schema"
              style={{
                border: `1px solid ${PRINT_PALETTE.status_warning}`,
                color: PRINT_PALETTE.status_warning,
                padding: `${PRINT_SPACING_PX.item_gap}px ${PRINT_SPACING_PX.cell_pad}px`,
                fontSize: PRINT_TYPE_SCALE.body,
              }}
            >
              {scienceMode ? "Неизвестная версия схемы:" : "unsupported_schema:"} версия схемы паспорта «{record.passport_schema_version}» неизвестна
              печатному слою; группы печатаются как есть, интерпретация полей не гарантируется.
            </div>
          )}
          {/* PGV13-VIS-01: группы — ЕДИНАЯ таблица с band-строками групп
              (заголовок группы — строка таблицы, не отдельный h3+таблица):
              экономит физическую высоту страницы при честной типографике,
              сохраняя все группы существующей схемы (§8) и их читаемость. */}
          <div data-testid="print-passport-groups">
            <table style={{ borderCollapse: "collapse", width: "100%", fontSize: PRINT_TYPE_SCALE.body }}>
              <tbody>
                {KNOWN_PASSPORT_GROUPS.filter((group) => {
                  const value = (record.passport ?? {})[group.key];
                  return value !== undefined && value !== null;
                }).flatMap((group) => {
                  const raw = (record.passport ?? {})[group.key] as Record<string, unknown>;
                  const rows = flattenPassportGroup(raw && typeof raw === "object" && !Array.isArray(raw) ? raw : { value: raw });
                  return [
                    <tr key={`${group.key}-band`}>
                      <th
                        colSpan={2}
                        scope="colgroup"
                        style={{
                          border: `1px solid ${PRINT_PALETTE.border}`,
                          padding: `${PRINT_SPACING_PX.cell_pad_y}px ${PRINT_SPACING_PX.cell_pad}px`,
                          backgroundColor: PRINT_PALETTE.band_fill,
                          fontSize: PRINT_TYPE_SCALE.section,
                          fontWeight: 600,
                          textAlign: "left",
                        }}
                      >
                        {group.label}
                      </th>
                    </tr>,
                    ...rows.map((row) => (
                      <tr key={`${group.key}-${row.label}`}>
                        <td
                          style={{
                            border: `1px solid ${PRINT_PALETTE.border}`,
                            padding: `${PRINT_SPACING_PX.cell_pad_y}px ${PRINT_SPACING_PX.cell_pad}px`,
                            width: "40%",
                            color: row.muted ? PRINT_PALETTE.ink_faint : PRINT_PALETTE.ink_muted,
                            overflowWrap: "anywhere",
                          }}
                        >
                          {row.label}
                        </td>
                        <td
                          style={{
                            border: `1px solid ${PRINT_PALETTE.border}`,
                            padding: `${PRINT_SPACING_PX.cell_pad_y}px ${PRINT_SPACING_PX.cell_pad}px`,
                            fontVariantNumeric: "tabular-nums",
                            color: row.muted ? PRINT_PALETTE.ink_faint : PRINT_PALETTE.ink,
                            overflowWrap: "anywhere",
                          }}
                        >
                          {row.value}
                        </td>
                      </tr>
                    )),
                  ];
                })}
                {unknownGroupKeys.flatMap((key) => {
                  const raw = (record.passport ?? {})[key];
                  const rows = flattenPassportGroup(
                    raw && typeof raw === "object" && !Array.isArray(raw)
                      ? (raw as Record<string, unknown>)
                      : { value: raw },
                  );
                  return [
                    <tr key={`${key}-band`}>
                      <th
                        colSpan={2}
                        scope="colgroup"
                        style={{
                          border: `1px solid ${PRINT_PALETTE.border}`,
                          padding: `${PRINT_SPACING_PX.cell_pad_y}px ${PRINT_SPACING_PX.cell_pad}px`,
                          backgroundColor: PRINT_PALETTE.band_fill,
                          fontSize: PRINT_TYPE_SCALE.section,
                          fontWeight: 600,
                          textAlign: "left",
                        }}
                      >
                        {key}
                      </th>
                    </tr>,
                    <tr key={`${key}-hint`}>
                      <td
                        colSpan={2}
                        style={{
                          border: `1px solid ${PRINT_PALETTE.border}`,
                          padding: `${PRINT_SPACING_PX.cell_pad_y}px ${PRINT_SPACING_PX.cell_pad}px`,
                          fontSize: PRINT_TYPE_SCALE.small,
                          color: PRINT_PALETTE.ink_faint,
                        }}
                      >
                        группа вне известного print'у набора — печатается по ключу без интерпретации
                      </td>
                    </tr>,
                    ...rows.map((row) => (
                      <tr key={`${key}-${row.label}`}>
                        <td
                          style={{
                            border: `1px solid ${PRINT_PALETTE.border}`,
                            padding: `${PRINT_SPACING_PX.cell_pad_y}px ${PRINT_SPACING_PX.cell_pad}px`,
                            width: "40%",
                            color: PRINT_PALETTE.ink_muted,
                            overflowWrap: "anywhere",
                          }}
                        >
                          {row.label}
                        </td>
                        <td
                          style={{
                            border: `1px solid ${PRINT_PALETTE.border}`,
                            padding: `${PRINT_SPACING_PX.cell_pad_y}px ${PRINT_SPACING_PX.cell_pad}px`,
                            fontVariantNumeric: "tabular-nums",
                            overflowWrap: "anywhere",
                          }}
                        >
                          {row.value}
                        </td>
                      </tr>
                    )),
                  ];
                })}
              </tbody>
            </table>
          </div>
        </>
      )}

      <footer
        style={{
          borderTop: `1px solid ${PRINT_PALETTE.border}`,
          paddingTop: PRINT_SPACING_PX.item_gap,
          display: "flex",
          justifyContent: "space-between",
          fontSize: PRINT_TYPE_SCALE.small,
          color: PRINT_PALETTE.ink_faint,
        }}
      >
        <span>источник: pgv.passport_history/1 (PassportHistoryReader, durable refs без SessionStore)</span>
      </footer>
    </article>
  );
}
