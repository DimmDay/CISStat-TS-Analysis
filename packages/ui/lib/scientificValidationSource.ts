// packages/ui/lib/scientificValidationSource.ts
//
// SVIS-06 — presenter-слой pgv.scientific_validation_source/1:
// честные строки остановок «Валидации» (план §6 SVIS-06):
//  - имя правила/источник порога (rule_source/mode/status_reason);
//  - знаменатель (пропуски не считаются нарушениями — контракт
//    validation/engine.py: total_count = notna().sum());
//  - примеры не выдаются за полный список (backend cap: до 5
//    уникальных значений — fact validation/engine.py head(5));
//  - status vs не применимо/неизвестно различаются;
//  - матрицы не смешивают 0 и NA.
//
// Функции чистые, детерминированные; корпус
// scripts/svis06/fixtures/validation_source_fixtures.json гвардится
// реальными функциями (Jest).

export const SP_VALIDATION_SOURCE_VERSION =
  "pgv.scientific_validation_source/1";
export const SP_VALIDATION_SOURCE_PGV_TASK = "SVIS-06";

// ── Источник правил/порога и режим остановки ─────────────────────────

export type ValidationRuleSource =
  | "system"
  | "template"
  | "session"
  | "not_applicable"
  | null
  | undefined;

export type ValidationCheckMode = "auto" | "enabled" | "disabled" | null | undefined;

export type ValidationStatusReason =
  | "not_required"
  | "disabled"
  | "needs_rule"
  | null
  | undefined;

const RULE_SOURCE_LABELS: Record<string, string | null> = {
  system: "системные",
  template: "шаблон правил",
  session: "настроены аналитиком",
  not_applicable: null, // честное «правило не задано» — отдельная фраза
};

const MODE_LABELS: Record<string, string> = {
  auto: "режим: авто",
  enabled: "режим: включено аналитиком",
  disabled: "режим: отключено аналитиком",
};

const STATUS_REASON_LABELS: Record<string, string | null> = {
  not_required: "не требуется для этого датасета",
  disabled: null, // уже покрыто mode=disabled
  needs_rule: "требуется настройка правила",
};

export interface ValidationCheckMeta {
  rule_source?: ValidationRuleSource;
  mode?: ValidationCheckMode;
  status_reason?: ValidationStatusReason;
}

/** Строка источника правил/порога остановки: собирает ТОЛЬКО известные
 * факты; неизвестное не фабрикуется (null — строка не строится). */
export function buildCheckRuleLine(check: ValidationCheckMeta): string | null {
  const parts: string[] = [];
  const source = check.rule_source;
  if (typeof source === "string") {
    const label = RULE_SOURCE_LABELS[source];
    if (label === undefined) return null; // неизвестный токен не маскируется
    parts.push(label === null ? "Правило не задано" : `Правила: ${label}`);
  }
  const mode = check.mode;
  if (typeof mode === "string") {
    const label = MODE_LABELS[mode];
    if (label === undefined) return null;
    parts.push(label);
  }
  const reason = check.status_reason;
  if (typeof reason === "string") {
    const label = STATUS_REASON_LABELS[reason];
    if (label === undefined) return null;
    if (label !== null) parts.push(label);
  }
  if (parts.length === 0) return null;
  return parts.join(" · ");
}

// ── Знаменатель ──────────────────────────────────────────────────────

/** Строка знаменателя: backend считает нарушения по непустым значениям
 * (total_count = notna().sum()) — пропуски НЕ считаются нарушениями. */
export function buildDenominatorLine(
  validCount: number,
  invalidCount: number,
  totalCount: number,
): string | null {
  if (totalCount <= 0) return null;
  return `Проверено ${totalCount} непустых значений; пропуски не считаются нарушениями`;
}

// ── Примеры — не полный список ───────────────────────────────────────

/** Backend cap: head(5) уникальных значений (validation/engine.py). */
export const EXAMPLES_NOTE =
  "Примеры — до 5 уникальных значений, не полный список нарушений.";

/** Подпись примеров с явным cap. */
export function buildExamplesCaption(count: number): string {
  return `Примеры (до 5 уникальных, не полный список нарушений)`;
}

// ── Матрицы: NA ≠ 0 ──────────────────────────────────────────────────

export interface MissingShareCell {
  isNA: boolean;
  share: number | null;
  title: string;
}

/** Ячейка тепловой карты покрытия: отсутствующий ключ — NA (честное
 * «нет данных»), НЕ 0% (идеальное покрытие); 0 — настоящий ноль. */
export function buildMissingShareCell(share: number | null | undefined): MissingShareCell {
  if (share === null || share === undefined || !Number.isFinite(share)) {
    return { isNA: true, share: null, title: "нет данных по этой колонке в бине" };
  }
  return {
    isNA: false,
    share,
    title: `пропуск ${(share * 100).toFixed(0)}%`,
  };
}
