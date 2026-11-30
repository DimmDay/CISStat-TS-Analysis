// packages/ui/print/scientificPresentation.ts
//
// SVIS-01 — контракт научного представления pgv.scientific_presentation/1.
//
// Канонический TypeScript-источник контракта (§5.1 upgrade_science_visual.md):
// обязательность полей по kind, XOR unknown-reason, закрытый набор причин
// единиц, canonical IDs серий, знаменатели/лестница counts, kind-specific
// дескриптор и дословный колонтитул платформы platform_notice/1 (§5.4).
//
// Это контрактная задача: runtime-пayload'ы v1 (pgv.visual_result/1,
// pgv.visual_print_snapshot/1, pgv.render_payload/1) не меняются; legacy v1
// читается явно функциями readLegacy*V1 без фабрикации значений. Интеграция
// presenters — задачи SVIS-04/09/10.
//
// Правила паритета: Python-зеркало apps/api/scientific_presentation.py и
// JSON-twin config/scientific_presentation.json проверяются общим корпусом
// фикстур tests/fixtures/scientific_presentation (manifest expected.json).

export const SP_SCHEMA_VERSION = "pgv.scientific_presentation/1";
export const SP_CONTRACT_VERSION = "1";
export const SP_GENERATED_FROM = "packages/ui/print/scientificPresentation.ts";
export const SP_PGV_TASK = "SVIS-01";

// §5.4 upgrade_science_visual.md — точный текст, заданный тимлидом.
// Не сокращать и не перефразировать: 267 символов, один ASCII-дефис,
// без точки в конце.
export const PLATFORM_NOTICE_VERSION = "platform_notice/1";
export const PLATFORM_NOTICE_TEXT =
  "Исследование проводится на платформе CISStat DataTime Lab. Лаборатория предоставляет инструментарий - единое аналитическое пространство для исследования временных рядов. Результат зависит от последовательности используемых аналитиком методов и алгоритмов исследования";

export const SP_KINDS = ["chart", "table", "heatmap", "cards"] as const;
export const SP_SCOPES = ["demo", "research", "passport", "comparison"] as const;
export const SP_UNIT_REASON_TOKENS = [
  "dimensionless",
  "unknown",
  "not_applicable",
  "legacy_unknown",
  "producer_not_reported",
] as const;
export const SP_DIGEST_SUBJECTS = ["dataset_bytes", "dataset_extract", "result_slice"] as const;
export const SP_FREQUENCY_ORIGINS = ["declared", "inferred", "inferred_and_confirmed"] as const;
export const SP_FREQUENCY_STATUSES = ["confirmed", "inferred", "unknown"] as const;
export const SP_SAMPLING_MODES = ["full", "downsampled", "windowed", "aggregated", "truncated"] as const;
export const SP_SORTING_ORDERS = ["asc", "desc"] as const;
export const SP_DUPLICATES_POLICIES = ["kept", "deduplicated", "aggregated", "unknown"] as const;
export const SP_GAPS_POLICIES = ["kept_breaks", "connected", "unknown"] as const;
export const SP_ORIENTATIONS = ["x", "y"] as const;
export const SP_AXIS_SCALES = ["linear", "time", "log", "category", "point"] as const;
export const SP_INTERPOLATIONS = ["none", "linear", "monotone"] as const;
export const SP_MISSING_POLICIES = ["connect", "break", "unknown"] as const;
export const SP_SERIES_ROLES = [
  "actual",
  "forecast",
  "interval_lower",
  "interval_upper",
  "anomaly",
  "component",
  "auxiliary",
] as const;
export const SP_COLUMN_TYPES = ["date", "datetime", "number", "string", "boolean", "unknown"] as const;
export const SP_VALUE_KINDS = ["number", "string", "boolean", "unknown"] as const;
export const SP_HEATMAP_PALETTES = ["sequential", "diverging", "categorical"] as const;
export const SP_NULL_POLICIES = ["distinct", "absent"] as const;
export const SP_METHOD_ORIGINS = ["producer_freeze", "producer_first_export"] as const;

export const SP_VIOLATION_CODES = [
  "SP_V001_SCHEMA_VERSION_UNKNOWN",
  "SP_V002_KIND_UNKNOWN",
  "SP_V003_KIND_SECTION_MISSING",
  "SP_V004_SECTION_CONFLICT",
  "SP_V005_UNITS_XOR",
  "SP_V006_UNITS_REASON_UNKNOWN",
  "SP_V007_NOTICE_MISMATCH",
  "SP_V008_SERIES_EMPTY",
  "SP_V009_ID_DUPLICATE",
  "SP_V010_LEGEND_UNKNOWN_SERIES",
  "SP_V011_LEGEND_EMPTY_WITHOUT_REASON",
  "SP_V012_AXES_EMPTY",
  "SP_V013_AXIS_UNITS_MISSING",
  "SP_V014_COUNTS_LADDER",
  "SP_V015_EXCLUSION_INVALID",
  "SP_V016_TIMESTAMP_FORMAT",
  "SP_V017_TIMESTAMP_XOR",
  "SP_V018_RANGE_INCOMPLETE",
  "SP_V019_DOMAIN_INVERTED",
  "SP_V020_TABLE_COLUMNS_EMPTY",
  "SP_V021_PRECISION_INVALID",
  "SP_V022_IDENTITY_REF_MISSING",
  "SP_V023_SOURCE_DESCRIPTION_UNSAFE",
  "SP_V024_ENUM_UNKNOWN",
  "SP_V025_FIELD_TYPE_INVALID",
  "SP_V026_SELECTION_NOT_ALLOWLISTED",
  "SP_V027_FIELD_UNKNOWN",
  "SP_V028_ID_MALFORMED",
  "SP_V029_LABEL_EMPTY",
  "SP_V030_COUNT_NEGATIVE",
  "SP_V031_INTERPOLATION_NOTE_REQUIRED",
  "SP_V032_REFERENCE_UNKNOWN",
  "SP_V033_STRUCTURE_CONTRADICTION",
  "SP_V034_VALUE_REASON_XOR",
] as const;

export interface SpUnits {
  value: string | null;
  reason: string | null;
}

export interface SpViolation {
  code: string;
  path: string;
  message: string;
}

export interface SpValidationResult {
  ok: boolean;
  violations: SpViolation[];
}

export interface SpLegacyUnresolved {
  path: string;
  reason: string;
}

export interface SpLegacyRead {
  producer_schema_version: string;
  mapped: Record<string, unknown>;
  unresolved: SpLegacyUnresolved[];
}

// ---------------------------------------------------------------------------
// Примитивы валидации. TS и Python-зеркало обязаны вести себя одинаково.
// ---------------------------------------------------------------------------

type Dict = Record<string, unknown>;

function isPlainObject(value: unknown): value is Dict {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function missing(value: unknown): boolean {
  return value === undefined || value === null || (typeof value === "string" && value === "");
}

function present(value: unknown): boolean {
  return !missing(value);
}

const ID_PATTERN = /^[a-z][a-z0-9_-]*$/;
const TIMESTAMP_PATTERN =
  /^\d{4}-\d{2}-\d{2}([Tt ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?([Zz]|[+-]\d{2}:?\d{2})?)?$/;
const UNSAFE_PATTERNS: RegExp[] = [
  /(?:postgres(?:ql)?|mysql|sqlite|mongodb|redis|amqp|https?|ftp):\/\//i,
  /^[a-z]:\\/i,
  /(?:^|\s)\/(?:home|opt|var|etc|tmp)\//,
  /(?:password|passwd|secret|dsn|token)\s*=/i,
];

class Validator {
  readonly violations: SpViolation[] = [];

  add(code: string, path: string, message: string): void {
    this.violations.push({ code, path, message });
  }

  /** Ровно одно значение/причина; нарушение — SP_V034. */
  xor(value: unknown, reason: unknown, path: string, code = "SP_V034_VALUE_REASON_XOR"): void {
    if (present(value) === present(reason)) {
      this.add(code, path, "ровно одно из значение/причина должно быть задано");
    }
  }

  enum(value: unknown, allowed: readonly string[], path: string): boolean {
    if (!present(value)) {
      return false;
    }
    if (typeof value !== "string" || !(allowed as readonly string[]).includes(value)) {
      this.add("SP_V024_ENUM_UNKNOWN", path, "значение вне закрытого набора");
      return false;
    }
    return true;
  }

  stringField(value: unknown, path: string, opts: { required?: boolean; nonEmpty?: boolean } = {}): void {
    if (value === undefined || value === null) {
      if (opts.required) {
        this.add("SP_V025_FIELD_TYPE_INVALID", path, "обязательное поле отсутствует");
      }
      return;
    }
    if (typeof value !== "string") {
      this.add("SP_V025_FIELD_TYPE_INVALID", path, "ожидается строка");
    } else if (opts.nonEmpty && value === "") {
      this.add("SP_V029_LABEL_EMPTY", path, "подпись не может быть пустой");
    }
  }

  /** Известные поля объекта; неизвестные — SP_V027. */
  knownFields(obj: Dict, known: readonly string[], path: string): void {
    for (const key of Object.keys(obj)) {
      if (!known.includes(key)) {
        this.add("SP_V027_FIELD_UNKNOWN", `${path}.${key}`, "неизвестное поле контракта");
      }
    }
  }

  /** Единицы: строгий XOR и закрытый набор причин. */
  units(entry: unknown, path: string, opts: { required: boolean; missingCode?: string }): void {
    if (entry === undefined || entry === null) {
      if (opts.required) {
        this.add(opts.missingCode ?? "SP_V025_FIELD_TYPE_INVALID", path, "декларация единиц отсутствует");
      }
      return;
    }
    if (!isPlainObject(entry)) {
      this.add("SP_V025_FIELD_TYPE_INVALID", path, "единицы должны быть объектом");
      return;
    }
    this.knownFields(entry, ["value", "reason"], path);
    if (present(entry.value) === present(entry.reason)) {
      this.add("SP_V005_UNITS_XOR", path, "ровно одно из значение/причина единиц");
      return;
    }
    if (present(entry.value)) {
      if (typeof entry.value !== "string" || entry.value === "") {
        this.add("SP_V025_FIELD_TYPE_INVALID", `${path}.value`, "единица — непустая строка");
      }
      return;
    }
    if (
      typeof entry.reason !== "string" ||
      !(SP_UNIT_REASON_TOKENS as readonly string[]).includes(entry.reason)
    ) {
      this.add("SP_V006_UNITS_REASON_UNKNOWN", `${path}.reason`, "причина вне закрытого набора");
    }
  }
}

// ---------------------------------------------------------------------------
// Белые списки полей
// ---------------------------------------------------------------------------

const TOP_FIELDS = [
  "schema_version",
  "kind",
  "platform_notice",
  "identity",
  "dataset",
  "research_object",
  "time",
  "preparation",
  "series",
  "axes",
  "legend",
  "table",
  "heatmap",
  "cards",
  "method",
  "timestamps",
  "selection",
  "warnings",
] as const;

const IDENTITY_FIELDS = [
  "view_id",
  "scope",
  "producer_schema_version",
  "producer_schema_version_reason",
  "result_ref",
  "result_ref_reason",
  "context_id",
  "data_revision",
  "data_revision_reason",
  "research_run_id",
  "demo_dataset_id",
  "comparison_id",
  "data_digest",
] as const;

const DATA_DIGEST_FIELDS = ["value", "algorithm", "subject", "reason"] as const;
const DATASET_FIELDS = [
  "name",
  "name_reason",
  "source_type",
  "source_type_reason",
  "source_description",
  "synthetic",
  "synthetic_reason",
] as const;
const RESEARCH_OBJECT_FIELDS = [
  "goal",
  "goal_reason",
  "feature_column",
  "feature_column_reason",
  "feature_display_name",
  "date_column",
  "entity_column",
  "entities",
  "entities_reason",
  "structure",
] as const;
const TIME_FIELDS = [
  "observed_start",
  "observed_end",
  "observed_range_reason",
  "selected_start",
  "selected_end",
  "selected_range_reason",
  "frequency",
  "timezone",
  "timezone_reason",
  "granularity",
  "granularity_reason",
] as const;
const FREQUENCY_FIELDS = ["value", "origin", "status", "reason"] as const;
const PREPARATION_FIELDS = [
  "counts",
  "exclusions",
  "sorting",
  "duplicates_policy",
  "duplicates_policy_reason",
  "gaps_policy",
  "gaps_policy_reason",
  "sampling",
] as const;
const COUNTS_FIELDS = [
  "input_rows",
  "input_rows_reason",
  "valid_pairs",
  "valid_pairs_reason",
  "selected_rows",
  "selected_rows_reason",
  "displayed_points",
  "displayed_points_reason",
] as const;
const EXCLUSION_FIELDS = ["count", "reason"] as const;
const SORTING_FIELDS = ["column", "order", "was_resorted", "reason"] as const;
const SAMPLING_FIELDS = ["applicable", "mode", "point_cap", "reason"] as const;
const SERIES_FIELDS = ["id", "label", "role", "units", "color", "dash", "marker", "visible"] as const;
const AXIS_FIELDS = [
  "id",
  "label",
  "orientation",
  "units",
  "scale",
  "scale_reason",
  "domain",
  "domain_reason",
  "interpolation",
  "interpolation_note",
  "missing_policy",
] as const;
const LEGEND_FIELDS = ["ordering", "reason", "style_note"] as const;
const TABLE_FIELDS = ["columns", "row_identity_note", "denominators"] as const;
const COLUMN_FIELDS = [
  "id",
  "label",
  "type",
  "units",
  "precision",
  "precision_reason",
  "na_reason",
  "is_row_identity",
] as const;
const DENOMINATOR_FIELDS = ["id", "numerator_column_id", "denominator_column_id", "definition"] as const;
const HEATMAP_FIELDS = [
  "domain",
  "domain_reason",
  "center",
  "center_reason",
  "palette",
  "palette_reason",
  "null_policy",
  "null_policy_reason",
  "units",
  "row_dimension",
  "column_dimension",
] as const;
const DIMENSION_FIELDS = ["id", "label"] as const;
const CARD_FIELDS = [
  "id",
  "label",
  "value_kind",
  "units",
  "precision",
  "precision_reason",
  "source_field",
] as const;
const METHOD_FIELDS = [
  "name",
  "name_reason",
  "method_version",
  "method_version_reason",
  "origin",
  "origin_reason",
  "parameters",
  "interval",
  "protocol",
  "applicability",
  "limitations",
] as const;
const INTERVAL_FIELDS = ["level", "level_reason", "type", "method", "reason"] as const;
const TIMESTAMPS_FIELDS = [
  "computed_at",
  "computed_at_reason",
  "prepared_at",
  "prepared_at_reason",
  "frozen_at",
  "frozen_at_reason",
  "print_requested_at",
  "print_requested_at_reason",
  "timezone",
  "timezone_reason",
] as const;
const SELECTION_FIELDS = ["allowlist", "values"] as const;
const NOTICE_FIELDS = ["version", "text"] as const;

// Секции, разрешённые для каждого kind; прочие ненулевые → SP_V004.
const KIND_SECTIONS: Record<string, readonly string[]> = {
  chart: ["series", "axes", "legend"],
  table: ["table"],
  heatmap: ["heatmap"],
  cards: ["cards"],
};

// Обязательные identity-refs по scope (SP_V022, агрегированно).
const SCOPE_REQUIRED_REFS: Record<string, readonly string[]> = {
  demo: ["demo_dataset_id"],
  research: ["context_id", "data_revision"],
  passport: ["context_id", "data_revision"],
  comparison: ["research_run_id", "comparison_id"],
};

// ---------------------------------------------------------------------------
// Валидация контракта
// ---------------------------------------------------------------------------

export function validateScientificPresentation(data: unknown): SpValidationResult {
  const v = new Validator();
  if (!isPlainObject(data)) {
    v.add("SP_V025_FIELD_TYPE_INVALID", "", "контракт должен быть JSON-объектом");
    return { ok: false, violations: v.violations };
  }
  v.knownFields(data, TOP_FIELDS, "");

  // schema_version
  if (data.schema_version !== SP_SCHEMA_VERSION) {
    v.add("SP_V001_SCHEMA_VERSION_UNKNOWN", "schema_version", "ожидается pgv.scientific_presentation/1");
  }

  // kind
  const kind = data.kind;
  const kindValid = typeof kind === "string" && (SP_KINDS as readonly string[]).includes(kind);
  if (!kindValid) {
    v.add("SP_V002_KIND_UNKNOWN", "kind", "kind вне закрытого набора");
  }

  validateNotice(data.platform_notice, v);
  validateIdentity(data.identity, v);
  validateGroup(data, "dataset", DATASET_FIELDS, v, (g, path) => {
    v.xor(g.name, g.name_reason, `${path}.name`);
    v.enum(g.source_type, ["file", "db", "demo"], `${path}.source_type`);
    v.xor(g.source_type, g.source_type_reason, `${path}.source_type`);
    v.stringField(g.source_description, `${path}.source_description`);
    if (present(g.source_description) && typeof g.source_description === "string") {
      if (UNSAFE_PATTERNS.some((re) => re.test(g.source_description as string))) {
        v.add("SP_V023_SOURCE_DESCRIPTION_UNSAFE", `${path}.source_description`, "небезопасное описание источника");
      }
    }
    if (present(g.synthetic) && typeof g.synthetic !== "boolean") {
      v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.synthetic`, "ожидается boolean");
    }
    v.xor(g.synthetic, g.synthetic_reason, `${path}.synthetic`);
  });
  validateGroup(data, "research_object", RESEARCH_OBJECT_FIELDS, v, (g, path) => {
    v.xor(g.goal, g.goal_reason, `${path}.goal`);
    v.xor(g.feature_column, g.feature_column_reason, `${path}.feature_column`);
    v.stringField(g.feature_display_name, `${path}.feature_display_name`);
    v.stringField(g.date_column, `${path}.date_column`);
    v.stringField(g.entity_column, `${path}.entity_column`);
    if (!Array.isArray(g.entities) || (g.entities as unknown[]).some((e) => typeof e !== "string")) {
      if (g.entities !== undefined && g.entities !== null) {
        v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.entities`, "ожидается массив строк");
      }
    }
    if (g.structure === "panel") {
      if (!present(g.entity_column) || !Array.isArray(g.entities) || (g.entities as unknown[]).length === 0) {
        v.add("SP_V033_STRUCTURE_CONTRADICTION", `${path}.structure`, "panel требует entity_column и выбранные сущности");
      }
    }
    v.enum(g.structure, ["univariate", "panel", "unknown"], `${path}.structure`);
  });
  validateGroup(data, "time", TIME_FIELDS, v, (g, path) => {
    validateRange(g.observed_start, g.observed_end, g.observed_range_reason, `${path}.observed`, v);
    validateRange(g.selected_start, g.selected_end, g.selected_range_reason, `${path}.selected`, v);
    if (isPlainObject(g.frequency)) {
      v.knownFields(g.frequency, FREQUENCY_FIELDS, `${path}.frequency`);
      v.xor(g.frequency.value, g.frequency.reason, `${path}.frequency.value`);
      v.enum(g.frequency.origin, SP_FREQUENCY_ORIGINS, `${path}.frequency.origin`);
      v.enum(g.frequency.status, SP_FREQUENCY_STATUSES, `${path}.frequency.status`);
    } else if (g.frequency !== undefined && g.frequency !== null) {
      v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.frequency`, "ожидается объект");
    }
    v.xor(g.timezone, g.timezone_reason, `${path}.timezone`);
    v.xor(g.granularity, g.granularity_reason, `${path}.granularity`);
  });
  validateGroup(data, "preparation", PREPARATION_FIELDS, v, (g, path) => {
    if (isPlainObject(g.counts)) {
      v.knownFields(g.counts, COUNTS_FIELDS, `${path}.counts`);
      const ladder: Array<[string, number | null]> = [];
      for (const field of ["input_rows", "valid_pairs", "selected_rows", "displayed_points"] as const) {
        const value = g.counts[field];
        const reason = g.counts[`${field}_reason`];
        v.xor(value, reason, `${path}.counts.${field}`);
        if (present(value)) {
          if (typeof value !== "number" || !Number.isFinite(value) || !Number.isInteger(value)) {
            v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.counts.${field}`, "ожидается целое число");
          } else if ((value as number) < 0) {
            v.add("SP_V030_COUNT_NEGATIVE", `${path}.counts.${field}`, "количество не может быть отрицательным");
          } else {
            ladder.push([field, value as number]);
          }
        }
      }
      for (let i = 1; i < ladder.length; i += 1) {
        if ((ladder[i][1] as number) > (ladder[i - 1][1] as number)) {
          v.add("SP_V014_COUNTS_LADDER", `${path}.counts`, "лестница counts убывает");
          break;
        }
      }
    } else {
      v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.counts`, "ожидается объект");
    }
    if (Array.isArray(g.exclusions)) {
      for (const [i, item] of (g.exclusions as unknown[]).entries()) {
        const p = `${path}.exclusions[${i}]`;
        if (!isPlainObject(item)) {
          v.add("SP_V025_FIELD_TYPE_INVALID", p, "ожидается объект");
          continue;
        }
        v.knownFields(item, EXCLUSION_FIELDS, p);
        if (typeof item.count !== "number" || !Number.isInteger(item.count) || item.count <= 0) {
          v.add("SP_V015_EXCLUSION_INVALID", `${p}.count`, "требуется целое число больше нуля");
        }
        if (!present(item.reason)) {
          v.add("SP_V015_EXCLUSION_INVALID", `${p}.reason`, "требуется причина исключения");
        }
      }
    } else if (g.exclusions !== undefined && g.exclusions !== null) {
      v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.exclusions`, "ожидается массив");
    }
    if (isPlainObject(g.sorting)) {
      v.knownFields(g.sorting, SORTING_FIELDS, `${path}.sorting`);
      v.enum(g.sorting.order, SP_SORTING_ORDERS, `${path}.sorting.order`);
      if (present(g.sorting.was_resorted) && typeof g.sorting.was_resorted !== "boolean") {
        v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.sorting.was_resorted`, "ожидается boolean");
      }
    } else if (g.sorting !== undefined && g.sorting !== null) {
      v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.sorting`, "ожидается объект");
    }
    v.enum(g.duplicates_policy, SP_DUPLICATES_POLICIES, `${path}.duplicates_policy`);
    v.xor(g.duplicates_policy, g.duplicates_policy_reason, `${path}.duplicates_policy`);
    v.enum(g.gaps_policy, SP_GAPS_POLICIES, `${path}.gaps_policy`);
    v.xor(g.gaps_policy, g.gaps_policy_reason, `${path}.gaps_policy`);
    if (isPlainObject(g.sampling)) {
      v.knownFields(g.sampling, SAMPLING_FIELDS, `${path}.sampling`);
      if (typeof g.sampling.applicable !== "boolean") {
        v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.sampling.applicable`, "ожидается boolean");
      }
      v.enum(g.sampling.mode, SP_SAMPLING_MODES, `${path}.sampling.mode`);
      if (present(g.sampling.point_cap)) {
        const cap = g.sampling.point_cap;
        if (typeof cap !== "number" || !Number.isInteger(cap) || (cap as number) <= 0) {
          v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.sampling.point_cap`, "ожидается целое число больше нуля");
        }
      }
    } else {
      v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.sampling`, "ожидается объект");
    }
  });

  const seriesState = validateSeriesSection(data, kindValid ? (kind as string) : null, v);
  validateAxesSection(data, kindValid ? (kind as string) : null, v);
  validateLegendSection(data, kindValid ? (kind as string) : null, seriesState, v);
  validateTableSection(data, kindValid ? (kind as string) : null, v);
  validateHeatmapSection(data, kindValid ? (kind as string) : null, v);
  validateCardsSection(data, kindValid ? (kind as string) : null, v);
  if (kindValid) {
    validateSectionConflicts(data, kind as string, v);
  }

  validateGroup(data, "method", METHOD_FIELDS, v, (g, path) => {
    v.xor(g.name, g.name_reason, `${path}.name`);
    v.xor(g.method_version, g.method_version_reason, `${path}.method_version`);
    v.enum(g.origin, SP_METHOD_ORIGINS, `${path}.origin`);
    v.xor(g.origin, g.origin_reason, `${path}.origin`);
    if (g.parameters !== undefined && g.parameters !== null && !isPlainObject(g.parameters)) {
      v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.parameters`, "ожидается объект");
    }
    if (isPlainObject(g.interval)) {
      v.knownFields(g.interval, INTERVAL_FIELDS, `${path}.interval`);
      v.xor(g.interval.level, g.interval.level_reason, `${path}.interval.level`);
      if (present(g.interval.level)) {
        const level = g.interval.level;
        if (typeof level !== "number" || !Number.isFinite(level) || (level as number) <= 0 || (level as number) >= 1) {
          v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.interval.level`, "уровень интервала — число в (0,1)");
        }
      }
      v.stringField(g.interval.type, `${path}.interval.type`);
      v.stringField(g.interval.method, `${path}.interval.method`);
    } else if (g.interval !== undefined && g.interval !== null) {
      v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.interval`, "ожидается объект");
    }
    v.stringField(g.protocol, `${path}.protocol`);
    v.stringField(g.applicability, `${path}.applicability`);
    if (g.limitations !== undefined && g.limitations !== null) {
      if (!Array.isArray(g.limitations) || (g.limitations as unknown[]).some((s) => typeof s !== "string" || s === "")) {
        v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.limitations`, "ожидается массив непустых строк");
      }
    }
  });
  validateGroup(data, "timestamps", TIMESTAMPS_FIELDS, v, (g, path) => {
    for (const field of ["computed_at", "prepared_at", "frozen_at", "print_requested_at"] as const) {
      const value = g[field];
      const reason = g[`${field}_reason`];
      v.xor(value, reason, `${path}.${field}`, "SP_V017_TIMESTAMP_XOR");
      if (present(value) && (typeof value !== "string" || !TIMESTAMP_PATTERN.test(value))) {
        v.add("SP_V016_TIMESTAMP_FORMAT", `${path}.${field}`, "ожидается ISO-8601 дата/дата-время");
      }
    }
    v.xor(g.timezone, g.timezone_reason, `${path}.timezone`, "SP_V017_TIMESTAMP_XOR");
  });
  validateGroup(data, "selection", SELECTION_FIELDS, v, (g, path) => {
    if (!Array.isArray(g.allowlist) || (g.allowlist as unknown[]).some((s) => typeof s !== "string")) {
      v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.allowlist`, "ожидается массив строк");
      return;
    }
    if (!isPlainObject(g.values)) {
      v.add("SP_V025_FIELD_TYPE_INVALID", `${path}.values`, "ожидается объект");
      return;
    }
    const allowlist = g.allowlist as string[];
    const unknown = Object.keys(g.values).filter((key) => !allowlist.includes(key));
    if (unknown.length > 0) {
      v.add("SP_V026_SELECTION_NOT_ALLOWLISTED", `${path}.values`, "ключи вне allowlist: " + unknown.join(", "));
    }
  });
  validateGroup(data, "warnings", [], v, (g, path) => {
    if (!Array.isArray(g) || (g as unknown[]).some((s) => typeof s !== "string" || s === "")) {
      v.add("SP_V025_FIELD_TYPE_INVALID", path, "ожидается массив непустых строк");
    }
  });

  return { ok: v.violations.length === 0, violations: v.violations };
}

function validateNotice(block: unknown, v: Validator): void {
  if (!isPlainObject(block)) {
    v.add("SP_V007_NOTICE_MISMATCH", "platform_notice", "блок колонтитула отсутствует");
    return;
  }
  v.knownFields(block, NOTICE_FIELDS, "platform_notice");
  if (block.version !== PLATFORM_NOTICE_VERSION || block.text !== PLATFORM_NOTICE_TEXT) {
    v.add("SP_V007_NOTICE_MISMATCH", "platform_notice", "текст/версия колонтитула не совпадают с каноном §5.4");
  }
}

function validateGroup(
  data: Dict,
  key: string,
  fields: readonly string[],
  v: Validator,
  rules: (group: Dict, path: string) => void,
): void {
  const value = data[key];
  const path = key;
  if (key === "warnings") {
    rules(value as Dict, path);
    return;
  }
  if (!isPlainObject(value)) {
    v.add("SP_V025_FIELD_TYPE_INVALID", path, "ожидается объект");
    return;
  }
  v.knownFields(value, fields, path);
  rules(value, path);
}

function validateRange(
  start: unknown,
  end: unknown,
  reason: unknown,
  path: string,
  v: Validator,
): void {
  const hasStart = present(start);
  const hasEnd = present(end);
  if (hasStart && hasEnd) {
    if (
      typeof start === "string" &&
      typeof end === "string" &&
      TIMESTAMP_PATTERN.test(start) &&
      TIMESTAMP_PATTERN.test(end) &&
      start > end
    ) {
      v.add("SP_V019_DOMAIN_INVERTED", path, "начало диапазона больше конца");
    }
    return;
  }
  if (!hasStart && !hasEnd) {
    if (!present(reason)) {
      v.add("SP_V034_VALUE_REASON_XOR", `${path}_range`, "диапазон или его причина должны быть заданы");
    }
    return;
  }
  if (!present(reason)) {
    v.add("SP_V018_RANGE_INCOMPLETE", `${path}_range`, "односторонний диапазон требует причину");
  }
}

function validateIdentity(identity: unknown, v: Validator): void {
  if (!isPlainObject(identity)) {
    v.add("SP_V025_FIELD_TYPE_INVALID", "identity", "ожидается объект");
    return;
  }
  v.knownFields(identity, IDENTITY_FIELDS, "identity");
  v.stringField(identity.view_id, "identity.view_id", { required: true, nonEmpty: true });
  if (typeof identity.view_id === "string" && identity.view_id !== "" && !ID_PATTERN.test(identity.view_id.replace(/\./g, "_").replace(/^/, ""))) {
    // view_id допускает точки: проверяем каноническую форму отдельно.
    if (!/^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$/.test(identity.view_id)) {
      v.add("SP_V028_ID_MALFORMED", "identity.view_id", "view_id вне канонической формы");
    }
  }
  const scopeValid = v.enum(identity.scope, SP_SCOPES, "identity.scope");
  v.xor(identity.producer_schema_version, identity.producer_schema_version_reason, "identity.producer_schema_version");
  v.xor(identity.result_ref, identity.result_ref_reason, "identity.result_ref");
  v.xor(identity.data_revision, identity.data_revision_reason, "identity.data_revision");
  v.stringField(identity.context_id, "identity.context_id");
  v.stringField(identity.research_run_id, "identity.research_run_id");
  v.stringField(identity.demo_dataset_id, "identity.demo_dataset_id");
  v.stringField(identity.comparison_id, "identity.comparison_id");
  if (scopeValid) {
    const required = SCOPE_REQUIRED_REFS[identity.scope as string];
    const absent = required.filter((ref) => !present(identity[ref]));
    if (absent.length > 0) {
      v.add("SP_V022_IDENTITY_REF_MISSING", "identity", "отсутствуют обязательные refs: " + absent.join(", "));
    }
  }
  if (isPlainObject(identity.data_digest)) {
    v.knownFields(identity.data_digest, DATA_DIGEST_FIELDS, "identity.data_digest");
    v.xor(identity.data_digest.value, identity.data_digest.reason, "identity.data_digest.value");
    if (present(identity.data_digest.value)) {
      v.stringField(identity.data_digest.algorithm, "identity.data_digest.algorithm", { required: true, nonEmpty: true });
      v.enum(identity.data_digest.subject, SP_DIGEST_SUBJECTS, "identity.data_digest.subject");
    }
  } else if (identity.data_digest !== undefined && identity.data_digest !== null) {
    v.add("SP_V025_FIELD_TYPE_INVALID", "identity.data_digest", "ожидается объект");
  }
}

function collectIds(list: unknown, path: string, v: Validator): Set<string> {
  const ids = new Set<string>();
  let duplicate = false;
  let malformed = false;
  if (!Array.isArray(list)) {
    return ids;
  }
  for (const [i, item] of (list as unknown[]).entries()) {
    if (!isPlainObject(item)) {
      continue;
    }
    const id = item.id;
    if (typeof id !== "string" || !ID_PATTERN.test(id)) {
      malformed = true;
    }
    if (typeof id === "string") {
      if (ids.has(id)) {
        duplicate = true;
      }
      ids.add(id);
    }
    void i;
  }
  if (duplicate) {
    v.add("SP_V009_ID_DUPLICATE", path, "дубликаты идентификаторов");
  }
  if (malformed) {
    v.add("SP_V028_ID_MALFORMED", path, "идентификаторы вне канонической формы");
  }
  return ids;
}

function validateSeriesSection(
  data: Dict,
  kind: string | null,
  v: Validator,
): { ids: Set<string>; broken: boolean } {
  const series = data.series;
  if (kind === "chart") {
    if (series === undefined || series === null) {
      v.add("SP_V003_KIND_SECTION_MISSING", "series", "для chart обязателен ряд");
      return { ids: new Set(), broken: true };
    }
    if (!Array.isArray(series)) {
      v.add("SP_V025_FIELD_TYPE_INVALID", "series", "ожидается массив");
      return { ids: new Set(), broken: true };
    }
    if (series.length === 0) {
      v.add("SP_V008_SERIES_EMPTY", "series", "нужен хотя бы один ряд");
    }
  }
  if (!Array.isArray(series)) {
    return { ids: new Set(), broken: true };
  }
  const ids = collectIds(series, "series", v);
  for (const [i, item] of (series as unknown[]).entries()) {
    const p = `series[${i}]`;
    if (!isPlainObject(item)) {
      v.add("SP_V025_FIELD_TYPE_INVALID", p, "ожидается объект");
      continue;
    }
    v.knownFields(item, SERIES_FIELDS, p);
    v.stringField(item.label, `${p}.label`, { nonEmpty: true });
    v.enum(item.role, SP_SERIES_ROLES, `${p}.role`);
    v.units(item.units, `${p}.units`, { required: true });
    v.stringField(item.color, `${p}.color`);
    v.stringField(item.dash, `${p}.dash`);
    v.stringField(item.marker, `${p}.marker`);
    if (present(item.visible) && typeof item.visible !== "boolean") {
      v.add("SP_V025_FIELD_TYPE_INVALID", `${p}.visible`, "ожидается boolean");
    }
  }
  return { ids, broken: false };
}

function validateAxesSection(data: Dict, kind: string | null, v: Validator): boolean {
  const axes = data.axes;
  if (kind === "chart") {
    if (axes === undefined || axes === null) {
      v.add("SP_V003_KIND_SECTION_MISSING", "axes", "для chart обязательны оси");
      return false;
    }
    if (!Array.isArray(axes)) {
      v.add("SP_V025_FIELD_TYPE_INVALID", "axes", "ожидается массив");
      return false;
    }
    if (axes.length === 0) {
      v.add("SP_V012_AXES_EMPTY", "axes", "нужна хотя бы одна ось");
    }
  }
  if (!Array.isArray(axes)) {
    return false;
  }
  collectIds(axes, "axes", v);
  for (const [i, item] of (axes as unknown[]).entries()) {
    const p = `axes[${i}]`;
    if (!isPlainObject(item)) {
      v.add("SP_V025_FIELD_TYPE_INVALID", p, "ожидается объект");
      continue;
    }
    v.knownFields(item, AXIS_FIELDS, p);
    v.stringField(item.label, `${p}.label`, { nonEmpty: true });
    v.enum(item.orientation, SP_ORIENTATIONS, `${p}.orientation`);
    if (item.units === undefined || item.units === null) {
      v.add("SP_V013_AXIS_UNITS_MISSING", `${p}.units`, "декларация единиц оси отсутствует");
    } else {
      v.units(item.units, `${p}.units`, { required: false });
    }
    v.enum(item.scale, SP_AXIS_SCALES, `${p}.scale`);
    validateNumericDomain(item.domain, `${p}.domain`, v);
    v.enum(item.interpolation, SP_INTERPOLATIONS, `${p}.interpolation`);
    if (item.interpolation === "monotone" && !present(item.interpolation_note)) {
      v.add("SP_V031_INTERPOLATION_NOTE_REQUIRED", `${p}.interpolation_note`, "monotone требует явное пояснение");
    }
    v.stringField(item.interpolation_note, `${p}.interpolation_note`);
    v.enum(item.missing_policy, SP_MISSING_POLICIES, `${p}.missing_policy`);
  }
  return true;
}

function validateNumericDomain(domain: unknown, path: string, v: Validator): void {
  if (!present(domain)) {
    return;
  }
  if (!Array.isArray(domain) || domain.length !== 2) {
    v.add("SP_V025_FIELD_TYPE_INVALID", path, "ожидается пара чисел");
    return;
  }
  const [lo, hi] = domain as unknown[];
  if (typeof lo !== "number" || typeof hi !== "number" || !Number.isFinite(lo) || !Number.isFinite(hi)) {
    v.add("SP_V025_FIELD_TYPE_INVALID", path, "ожидается пара чисел");
    return;
  }
  if (lo > hi) {
    v.add("SP_V019_DOMAIN_INVERTED", path, "домен перевёрнут");
  }
}

function validateLegendSection(
  data: Dict,
  kind: string | null,
  seriesState: { ids: Set<string>; broken: boolean },
  v: Validator,
): void {
  const legend = data.legend;
  if (kind === "chart") {
    if (!isPlainObject(legend)) {
      v.add("SP_V011_LEGEND_EMPTY_WITHOUT_REASON", "legend", "легенда отсутствует без причины");
      return;
    }
    v.knownFields(legend, LEGEND_FIELDS, "legend");
    if (!Array.isArray(legend.ordering) || (legend.ordering as unknown[]).some((s) => typeof s !== "string")) {
      v.add("SP_V025_FIELD_TYPE_INVALID", "legend.ordering", "ожидается массив строк");
      return;
    }
    const ordering = legend.ordering as string[];
    if (ordering.length === 0 && !present(legend.reason)) {
      v.add("SP_V011_LEGEND_EMPTY_WITHOUT_REASON", "legend", "пустая легенда требует причину");
    }
    if (seriesState.broken) {
      // Структура series сломана — проверки ссылок легенды дают только шум.
      v.stringField(legend.reason, "legend.reason");
      v.stringField(legend.style_note, "legend.style_note");
      return;
    }
    const unknown = ordering.filter((id) => !seriesState.ids.has(id));
    if (unknown.length > 0) {
      v.add("SP_V010_LEGEND_UNKNOWN_SERIES", "legend.ordering", "ссылки на неизвестные ряды: " + unknown.join(", "));
    }
    v.stringField(legend.reason, "legend.reason");
    v.stringField(legend.style_note, "legend.style_note");
    return;
  }
  // Ненулевая legend для не-chart kind проверяется в validateSectionConflicts (SP_V004).
}

function validateTableSection(data: Dict, kind: string | null, v: Validator): void {
  const table = data.table;
  if (kind === "table") {
    if (!isPlainObject(table)) {
      v.add("SP_V003_KIND_SECTION_MISSING", "table", "для table обязателен дескриптор таблицы");
      return;
    }
  }
  if (!isPlainObject(table)) {
    return;
  }
  v.knownFields(table, TABLE_FIELDS, "table");
  if (!Array.isArray(table.columns)) {
    if (kind === "table") {
      v.add("SP_V025_FIELD_TYPE_INVALID", "table.columns", "ожидается массив");
    }
    return;
  }
  if (kind === "table" && (table.columns as unknown[]).length === 0) {
    v.add("SP_V020_TABLE_COLUMNS_EMPTY", "table.columns", "нужна хотя бы одна колонка");
  }
  const columnIds = collectIds(table.columns, "table.columns", v);
  for (const [i, item] of (table.columns as unknown[]).entries()) {
    const p = `table.columns[${i}]`;
    if (!isPlainObject(item)) {
      v.add("SP_V025_FIELD_TYPE_INVALID", p, "ожидается объект");
      continue;
    }
    v.knownFields(item, COLUMN_FIELDS, p);
    v.stringField(item.label, `${p}.label`, { nonEmpty: true });
    v.enum(item.type, SP_COLUMN_TYPES, `${p}.type`);
    v.units(item.units, `${p}.units`, { required: true });
    if (present(item.precision)) {
      const precision = item.precision;
      if (typeof precision !== "number" || !Number.isInteger(precision) || (precision as number) < 0) {
        v.add("SP_V021_PRECISION_INVALID", `${p}.precision`, "точность — целое число ≥ 0");
      }
    }
    v.stringField(item.na_reason, `${p}.na_reason`);
    if (present(item.is_row_identity) && typeof item.is_row_identity !== "boolean") {
      v.add("SP_V025_FIELD_TYPE_INVALID", `${p}.is_row_identity`, "ожидается boolean");
    }
  }
  v.stringField(table.row_identity_note, "table.row_identity_note");
  if (Array.isArray(table.denominators)) {
    for (const [i, item] of (table.denominators as unknown[]).entries()) {
      const p = `table.denominators[${i}]`;
      if (!isPlainObject(item)) {
        v.add("SP_V025_FIELD_TYPE_INVALID", p, "ожидается объект");
        continue;
      }
      v.knownFields(item, DENOMINATOR_FIELDS, p);
      v.stringField(item.definition, `${p}.definition`, { required: true, nonEmpty: true });
      const numerator = item.numerator_column_id;
      if (typeof numerator !== "string" || !columnIds.has(numerator)) {
        v.add("SP_V032_REFERENCE_UNKNOWN", `${p}.numerator_column_id`, "ссылка на неизвестную колонку");
      }
      if (present(item.denominator_column_id)) {
        const denominator = item.denominator_column_id;
        if (typeof denominator !== "string" || !columnIds.has(denominator)) {
          v.add("SP_V032_REFERENCE_UNKNOWN", `${p}.denominator_column_id`, "ссылка на неизвестную колонку");
        }
      }
    }
  } else if (table.denominators !== undefined && table.denominators !== null) {
    v.add("SP_V025_FIELD_TYPE_INVALID", "table.denominators", "ожидается массив");
  }
}

function validateHeatmapSection(data: Dict, kind: string | null, v: Validator): void {
  const heatmap = data.heatmap;
  if (kind === "heatmap" && !isPlainObject(heatmap)) {
    v.add("SP_V003_KIND_SECTION_MISSING", "heatmap", "для heatmap обязателен дескриптор теплокарты");
    return;
  }
  if (!isPlainObject(heatmap)) {
    return;
  }
  v.knownFields(heatmap, HEATMAP_FIELDS, "heatmap");
  validateNumericDomain(heatmap.domain, "heatmap.domain", v);
  v.xor(heatmap.center, heatmap.center_reason, "heatmap.center");
  if (present(heatmap.center) && (typeof heatmap.center !== "number" || !Number.isFinite(heatmap.center))) {
    v.add("SP_V025_FIELD_TYPE_INVALID", "heatmap.center", "ожидается число");
  }
  v.enum(heatmap.palette, SP_HEATMAP_PALETTES, "heatmap.palette");
  v.xor(heatmap.palette, heatmap.palette_reason, "heatmap.palette");
  v.enum(heatmap.null_policy, SP_NULL_POLICIES, "heatmap.null_policy");
  v.xor(heatmap.null_policy, heatmap.null_policy_reason, "heatmap.null_policy");
  v.units(heatmap.units, "heatmap.units", { required: true });
  for (const key of ["row_dimension", "column_dimension"] as const) {
    const dimension = heatmap[key];
    if (!isPlainObject(dimension)) {
      v.add("SP_V025_FIELD_TYPE_INVALID", `heatmap.${key}`, "ожидается объект {id,label}");
      continue;
    }
    v.knownFields(dimension, DIMENSION_FIELDS, `heatmap.${key}`);
    if (typeof dimension.id !== "string" || !ID_PATTERN.test(dimension.id)) {
      v.add("SP_V028_ID_MALFORMED", `heatmap.${key}.id`, "идентификатор вне канонической формы");
    }
    v.stringField(dimension.label, `heatmap.${key}.label`, { nonEmpty: true });
  }
}

function validateCardsSection(data: Dict, kind: string | null, v: Validator): void {
  const cards = data.cards;
  if (kind === "cards") {
    if (!Array.isArray(cards) || cards.length === 0) {
      v.add("SP_V003_KIND_SECTION_MISSING", "cards", "для cards обязателен непустой список");
      return;
    }
  }
  if (!Array.isArray(cards)) {
    return;
  }
  collectIds(cards, "cards", v);
  for (const [i, item] of (cards as unknown[]).entries()) {
    const p = `cards[${i}]`;
    if (!isPlainObject(item)) {
      v.add("SP_V025_FIELD_TYPE_INVALID", p, "ожидается объект");
      continue;
    }
    v.knownFields(item, CARD_FIELDS, p);
    v.stringField(item.label, `${p}.label`, { nonEmpty: true });
    v.enum(item.value_kind, SP_VALUE_KINDS, `${p}.value_kind`);
    v.units(item.units, `${p}.units`, { required: true });
    if (present(item.precision)) {
      const precision = item.precision;
      if (typeof precision !== "number" || !Number.isInteger(precision) || (precision as number) < 0) {
        v.add("SP_V021_PRECISION_INVALID", `${p}.precision`, "точность — целое число ≥ 0");
      }
    }
    v.stringField(item.source_field, `${p}.source_field`);
  }
}

function validateSectionConflicts(data: Dict, kind: string, v: Validator): void {
  const allowed = KIND_SECTIONS[kind];
  for (const section of ["series", "axes", "legend", "table", "heatmap", "cards"] as const) {
    if (allowed.includes(section)) {
      continue;
    }
    if (present(data[section])) {
      v.add("SP_V004_SECTION_CONFLICT", section, "секция не принадлежит kind " + kind);
    }
  }
}

// ---------------------------------------------------------------------------
// Чтение legacy v1 — явно, без фабрикации значений
// ---------------------------------------------------------------------------

const LEGACY_RESULT_UNRESOLVED: readonly string[] = [
  "identity.context_id",
  "identity.data_revision",
  "identity.research_run_id",
  "dataset.name",
  "dataset.source_type",
  "dataset.source_description",
  "dataset.synthetic",
  "research_object.goal",
  "research_object.entity_column",
  "research_object.entities",
  "research_object.structure",
  "time.observed_start",
  "time.observed_end",
  "time.selected_start",
  "time.selected_end",
  "time.frequency",
  "time.timezone",
  "time.granularity",
  "preparation.counts.input_rows",
  "preparation.counts.valid_pairs",
  "preparation.counts.selected_rows",
  "preparation.counts.displayed_points",
  "preparation.duplicates_policy",
  "preparation.gaps_policy",
  "series",
  "axes",
  "legend",
  "table",
  "heatmap",
  "cards",
  "method.method_version",
  "method.interval",
  "method.protocol",
  "method.applicability",
  "method.limitations",
  "timestamps.prepared_at",
  "timestamps.frozen_at",
  "timestamps.print_requested_at",
  "timestamps.timezone",
  "platform_notice",
];

const LEGACY_KIND_BY_RENDERER: Record<string, string> = {
  recharts_svg: "chart",
  html_table: "table",
  html_heatmap: "heatmap",
  html_cards: "cards",
};

function unresolvedFor(paths: readonly string[], schema: string): SpLegacyUnresolved[] {
  return paths.map((path) => ({
    path,
    reason: `legacy ${schema} не записывает ${path}; значение не фабрикуется`,
  }));
}

export function readLegacyVisualResultV1(result: unknown): SpLegacyRead {
  if (!isPlainObject(result) || result.schema_version !== "pgv.visual_result/1") {
    throw new Error("ожидается dict со schema_version pgv.visual_result/1");
  }
  const mapped: Record<string, unknown> = {};
  const set = (path: string, value: unknown): void => {
    if (value !== undefined && value !== null) {
      mapped[path] = value;
    }
  };
  set("identity.view_id", result.view_id);
  set("identity.scope", "research");
  set("identity.producer_schema_version", result.schema_version);
  const payload = isPlainObject(result.payload) ? result.payload : {};
  const execution = isPlainObject(result.execution) ? result.execution : {};
  const parameters = isPlainObject(result.parameters) ? result.parameters : {};
  const data = isPlainObject(payload.data) ? payload.data : {};
  set("identity.result_ref", execution.result_ref);
  if (present(payload.digest)) {
    set("identity.data_digest.value", payload.digest);
    set("identity.data_digest.algorithm", "sha256(canonical_json)");
    set("identity.data_digest.subject", "result_slice");
  }
  set("kind", LEGACY_KIND_BY_RENDERER[String(payload.kind)]);
  set("research_object.feature_column", data.column);
  set("research_object.date_column", data.date_column);
  set("preparation.sorting.was_resorted", data.was_resorted);
  set("preparation.sampling", result.sampling);
  set("method.name", parameters.method);
  set("method.origin", parameters.origin);
  set("method.parameters", parameters.parameters);
  set("timestamps.computed_at", execution.computed_at);
  set("timestamps.computed_at_reason", execution.computed_at_reason);
  set("warnings", result.warnings);
  const mappedKeys = new Set(Object.keys(mapped));
  const unresolved = unresolvedFor(
    LEGACY_RESULT_UNRESOLVED.filter((p) => !mappedKeys.has(p)),
    "pgv.visual_result/1",
  );
  if (!mappedKeys.has("kind")) {
    unresolved.unshift({
      path: "kind",
      reason: "legacy pgv.visual_result/1 renderer_kind смешанный (mixed) — разбиение на презентации не определено",
    });
  }
  return { producer_schema_version: "pgv.visual_result/1", mapped, unresolved };
}

const LEGACY_SNAPSHOT_UNRESOLVED: readonly string[] = [
  "dataset.name",
  "dataset.source_type",
  "dataset.source_description",
  "dataset.synthetic",
  "research_object.goal",
  "time.observed_start",
  "time.observed_end",
  "time.selected_start",
  "time.selected_end",
  "time.frequency",
  "time.granularity",
  "preparation.counts.input_rows",
  "preparation.counts.valid_pairs",
  "preparation.counts.selected_rows",
  "preparation.counts.displayed_points",
  "preparation.exclusions",
  "preparation.sorting",
  "preparation.duplicates_policy",
  "preparation.gaps_policy",
  "series",
  "axes",
  "legend",
  "table",
  "heatmap",
  "cards",
  "method.method_version",
  "method.interval",
  "method.protocol",
  "method.applicability",
  "method.limitations",
  "timestamps.prepared_at",
  "platform_notice",
];

export function readLegacyPrintSnapshotV1(snapshot: unknown): SpLegacyRead {
  if (!isPlainObject(snapshot) || snapshot.schema_version !== "pgv.visual_print_snapshot/1") {
    throw new Error("ожидается dict со schema_version pgv.visual_print_snapshot/1");
  }
  const mapped: Record<string, unknown> = {};
  const set = (path: string, value: unknown): void => {
    if (value !== undefined && value !== null) {
      mapped[path] = value;
    }
  };
  const refs = isPlainObject(snapshot.refs) ? snapshot.refs : {};
  const result = isPlainObject(snapshot.result) ? snapshot.result : {};
  const dataArtifact = isPlainObject(snapshot.data_artifact) ? snapshot.data_artifact : {};
  const times = isPlainObject(snapshot.times) ? snapshot.times : {};
  const dimensions = isPlainObject(snapshot.dimensions) ? snapshot.dimensions : {};
  set("identity.view_id", snapshot.view_id);
  set("identity.scope", snapshot.scope);
  set("identity.producer_schema_version", result.result_schema_version);
  set("identity.context_id", refs.context_id);
  set("identity.data_revision", refs.data_revision);
  set("identity.research_run_id", refs.research_run_id);
  set("identity.result_ref", result.result_ref);
  if (present(result.result_digest)) {
    set("identity.data_digest.value", result.result_digest);
    set("identity.data_digest.algorithm", dataArtifact.hash_algorithm);
    set("identity.data_digest.subject", "result_slice");
  }
  set("research_object.feature_column", refs.target_column);
  set("research_object.date_column", refs.date_column);
  set("research_object.entity_column", refs.entity_column);
  set("research_object.structure", dimensions.mode);
  if (Array.isArray(dimensions.entity_ids) && (dimensions.entity_ids as unknown[]).length > 0) {
    set("research_object.entities", dimensions.entity_ids);
  } else if (present(dimensions.entity_id)) {
    set("research_object.entities", [dimensions.entity_id]);
  }
  set("preparation.sampling", snapshot.sampling);
  set("method.name", isPlainObject(snapshot.method) ? (snapshot.method as Dict).method : undefined);
  set("method.origin", isPlainObject(snapshot.method) ? (snapshot.method as Dict).origin : undefined);
  set("method.parameters", isPlainObject(snapshot.method) ? (snapshot.method as Dict).parameters : undefined);
  set("timestamps.computed_at", times.computed_at);
  set("timestamps.computed_at_reason", times.computed_at_reason);
  set("timestamps.frozen_at", times.captured_at);
  set("timestamps.frozen_at_reason", times.captured_at_reason);
  set("timestamps.print_requested_at", times.render_requested_at);
  set("timestamps.print_requested_at_reason", times.render_requested_at_reason);
  set("timestamps.timezone", times.timezone);
  set("selection", snapshot.selection);
  const mappedKeys = new Set(Object.keys(mapped));
  const unresolved = unresolvedFor(
    LEGACY_SNAPSHOT_UNRESOLVED.filter((p) => !mappedKeys.has(p)),
    "pgv.visual_print_snapshot/1",
  );
  return { producer_schema_version: "pgv.visual_print_snapshot/1", mapped, unresolved };
}

// ---------------------------------------------------------------------------
// JSON twin
// ---------------------------------------------------------------------------

export function serializeScientificPresentation(): Dict {
  return {
    schema_version: SP_SCHEMA_VERSION,
    contract_version: SP_CONTRACT_VERSION,
    generated_from: SP_GENERATED_FROM,
    pgv_task: SP_PGV_TASK,
    violation_codes: [...SP_VIOLATION_CODES],
    platform_notice: { version: PLATFORM_NOTICE_VERSION, text: PLATFORM_NOTICE_TEXT },
    kinds: [...SP_KINDS],
    scopes: [...SP_SCOPES],
    unit_reason_tokens: [...SP_UNIT_REASON_TOKENS],
    enums: {
      digest_subjects: [...SP_DIGEST_SUBJECTS],
      frequency_origins: [...SP_FREQUENCY_ORIGINS],
      frequency_statuses: [...SP_FREQUENCY_STATUSES],
      sampling_modes: [...SP_SAMPLING_MODES],
      sorting_orders: [...SP_SORTING_ORDERS],
      duplicates_policies: [...SP_DUPLICATES_POLICIES],
      gaps_policies: [...SP_GAPS_POLICIES],
      orientations: [...SP_ORIENTATIONS],
      axis_scales: [...SP_AXIS_SCALES],
      interpolations: [...SP_INTERPOLATIONS],
      missing_policies: [...SP_MISSING_POLICIES],
      series_roles: [...SP_SERIES_ROLES],
      column_types: [...SP_COLUMN_TYPES],
      value_kinds: [...SP_VALUE_KINDS],
      heatmap_palettes: [...SP_HEATMAP_PALETTES],
      null_policies: [...SP_NULL_POLICIES],
      method_origins: [...SP_METHOD_ORIGINS],
    },
  };
}
