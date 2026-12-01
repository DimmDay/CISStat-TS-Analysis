// packages/ui/lib/scientificUploadSource.ts
//
// SVIS-05 -- presenter-слой «источника» для эталонного экрана
// «Загрузка» и демо Навигатора (upgrade_science_visual.md §6 SVIS-05,
// этап B «Источник пилота»; §5.1 «Датасет и происхождение»/«Единицы»).
//
// Обязанность: один слой человекочитаемых подписей источника для
// экрана -- dataset/source, признак/единицы, период, осевые числа,
// head/tail-превью, факты KDE и декомпозиции. Экран читает эти факты
// ИЗ ОТВЕТОВ producer'ов (trusted-слой SVIS-02, chart_data SVIS-03/05)
// и не додумывает их: неизвестность остаётся честной меткой, а не
// догадкой.
//
// Правила:
//  - единицы -- XOR {value}|{reason} из доверенного слоя (SVIS-02);
//    значения колонок НЕ читаются, единицы не изобретаются;
//  - происхождение -- закрытый набор normalize_source_kind (SVIS-02):
//    file/db/demo; "" -- честный legacy-unknown (имя файла не выдаётся
//    за первоисточник, §5.1);
//  - время -- явный UTC через formatUtcInstant (SVIS-04), без
//    toLocaleDateString и зависимости от таймзоны машины;
//  - числа -- ru-формат через formatSpNumber (SVIS-04, паритет
//    printLayout); осевые тики не сваливают малые числа в одинаковые
//    подписи (§6 SVIS-05: «не округлять все малые числа до одинаковых
//    ticks»);
//  - демо -- маркируются отдельно экранной стороной (FigureFrame
//    demoLabel, SVIS-05); этот слой не регистрирует демо как результат
//    исследования и не открывает demo-export.
//
// Чистота: функции без состояния/времени/сети, детерминированы --
// общий корпус с печатью не требуется (подписи источника -- экранная
// зона SVIS-05; паритет форматов чисел/времени гвардится тестами на
// formatSpNumber/formatUtcInstant SVIS-04).

import {
  formatSpNumber,
  formatUtcInstant,
  formatUnitsText,
  type SpUnitsLike,
} from "./scientificPresenters";

export const SP_UPLOAD_SOURCE_VERSION = "pgv.scientific_upload_source/1";
export const SP_UPLOAD_SOURCE_PGV_TASK = "SVIS-05";

// ── Происхождение: закрытый набор normalize_source_kind (SVIS-02) ──

/**
 * Человекочитаемые метки происхождения. Ключи -- канонические токены
 * normalize_source_kind (SVIS-02); "" -- честный legacy-unknown:
 * старые документы без маркировки не превращаются в "file" догадкой.
 */
export const SOURCE_KIND_LABELS: Record<string, string> = {
  file: "файл",
  db: "база данных",
  demo: "демо-датасет платформы (синтетические данные)",
  "": "не зафиксирован (legacy-данные)",
};

export function formatSourceKindLabel(kind: string | null | undefined): string {
  if (kind === null || kind === undefined || kind === "") {
    return SOURCE_KIND_LABELS[""];
  }
  const known = SOURCE_KIND_LABELS[kind];
  if (known) return known;
  // неизвестный токен -- честная метка, не маскировка под известный kind
  return `неизвестно (${kind})`;
}

export interface UploadDatasetIdentityLike {
  name?: string | null;
  source_kind?: string | null;
  source_description?: string | null;
}

/**
 * Caption «датасет/источник» для экранного представления (§5.1:
 * название, безопасное описание источника; имя файла не доказывает
 * первоисточник). Без датасета -- null (не выдуманная строка).
 */
export function buildDatasetSourceCaption(
  dataset: UploadDatasetIdentityLike | null | undefined,
): string | null {
  const name = typeof dataset?.name === "string" ? dataset.name.trim() : "";
  if (!dataset || !name) return null;
  const kind = formatSourceKindLabel(dataset.source_kind);
  return `Датасет «${name}» · источник: ${kind}`;
}

// ── Единицы/признак: доверенный слой SVIS-02, честные причины SVIS-01 ──

/**
 * Подпись «признак/единицы» для subtitle экранного представления.
 * Декларация из доверенного слоя передаётся как есть; отсутствие
 * декларации (null/XOR-reason) -- честная причина из закрытого набора
 * SVIS-01, никогда не выдуманное значение единиц.
 */
export function buildUnitsSubtitle(column: string, units: SpUnitsLike | null | undefined): string {
  const unitsText = formatUnitsText(units) ?? "единицы неизвестны";
  return `Признак: ${column} · единицы: ${unitsText}`;
}

// ── Период наблюдений: детерминированный UTC (SVIS-03/04 канон) ──

/**
 * «Период наблюдений: A … B» по фактическим точкам. year_only --
 * гранулярность года (годовые метки не переезжают в другой день);
 * остальные -- дни (UTC). Пустой ряд -- null (не выдуманный период).
 */
export function buildPeriodLabel(
  points: ReadonlyArray<{ t: number }>,
  timeKind?: string | null,
): string | null {
  if (!points.length) return null;
  const granularity = timeKind === "year_only" ? "year" : "day";
  const first = formatUtcInstant(points[0].t, granularity);
  const last = formatUtcInstant(points[points.length - 1].t, granularity);
  if (first === last) {
    return granularity === "year"
      ? `Период наблюдений: ${first}`
      : `Период наблюдений: ${first} (UTC)`;
  }
  return granularity === "year"
    ? `Период наблюдений: ${first} … ${last}`
    : `Период наблюдений: ${first} … ${last} (UTC)`;
}

// ── Осевые числа: малые значения не сваливаются в одинаковые тики ──

/** Порог перехода на компактные суффиксы (тыс./млн/мрд). */
const COMPACT_THRESHOLD = 100_000;

/**
 * Формат числа для тиков осей: до порога -- точное ru-представление
 * (0,05 остаётся 0,05 -- «не округлять все малые числа до одинаковых
 * ticks», §6 SVIS-05); выше -- компактный суффикс. Не-конечные --
 * честное «—».
 */
export function formatAxisNumber(value: number): string {
  if (!Number.isFinite(value)) return "—";
  const abs = Math.abs(value);
  if (abs >= 1_000_000_000) return `${formatSpNumber(value / 1_000_000_000, 2)} млрд`;
  if (abs >= 1_000_000) return `${formatSpNumber(value / 1_000_000, 2)} млн`;
  if (abs >= COMPACT_THRESHOLD) return `${formatSpNumber(value / 1_000, 1)} тыс.`;
  return formatSpNumber(value, null);
}

// ── Head/tail превью: явный пропуск середины (§6 SVIS-05) ──

export interface HeadTailSkip {
  /** Число пропущенных строк середины; null -- общий размер неизвестен. */
  skippedCount: number | null;
  /** Явная подпись для экрана; «показаны все N строк» без середины. */
  label: string;
}

/**
 * Явный пропуск середины head/tail-превью: счётчик из ФАКТИЧЕСКОГО
 * rows, без выдуманного «…» без счётчика; малый датасет -- «показаны
 * все N строк» (середина не фабрикуется); неизвестный total -- честная
 * подпись без счётчика.
 */
export function describeHeadTailSkip(params: {
  totalRows: number | null;
  headRowCount: number;
  tailRowCount: number;
}): HeadTailSkip {
  const { totalRows, headRowCount, tailRowCount } = params;
  const shown = headRowCount + tailRowCount;
  if (totalRows == null || !Number.isFinite(totalRows)) {
    return { skippedCount: null, label: `Показаны первые ${headRowCount} и последние ${tailRowCount} строк` };
  }
  if (totalRows <= shown) {
    return { skippedCount: 0, label: `Показаны все ${formatSpNumber(totalRows, null)} строк` };
  }
  const skipped = totalRows - shown;
  return {
    skippedCount: skipped,
    label:
      `Показаны первые ${headRowCount} и последние ${tailRowCount} строк · ` +
      `пропущено ${formatSpNumber(skipped, null)} строк середины`,
  };
}

// ── Факты KDE: метод/bandwidth из фактического расчёта (§6 SVIS-05) ──

export interface KdeMetaLike {
  kde_method?: string | null;
  kde_bandwidth?: number | null;
  kde_bandwidth_rule?: string | null;
  kde_not_applicable_reason?: string | null;
}

/**
 * Строка фактов KDE для экрана: метод/правило/фактор полосы из
 * РЕАЛЬНОГО расчёта (scipy gaussian_kde/Scott) либо честная причина
 * неприменимости. Legacy-payload без меты -- null (никаких выдуманных
 * «метод по умолчанию»).
 */
export function buildKdeMetaLine(meta: KdeMetaLike | null | undefined): string | null {
  if (!meta) return null;
  if (meta.kde_not_applicable_reason) return meta.kde_not_applicable_reason;
  if (meta.kde_method) {
    const rule = meta.kde_bandwidth_rule ? ` · полоса ${meta.kde_bandwidth_rule}` : "";
    const factor =
      typeof meta.kde_bandwidth === "number" && Number.isFinite(meta.kde_bandwidth)
        ? `, фактор ${formatSpNumber(meta.kde_bandwidth, null)}`
        : "";
    return `KDE: метод ${meta.kde_method} (scipy)${rule}${factor}`;
  }
  return null;
}

// ── Декомпозиция: метод/частота/период из результата (§6 SVIS-05) ──

export interface DecompositionResultLike {
  method?: string | null;
  frequency_label?: string | null;
  period_used?: number | null;
}

/**
 * Строка метода/частоты/периода декомпозиции ИЗ РЕЗУЛЬТАТА (общий
 * гейт с бейджами). Без метода (legacy/неприменимо) -- null; частота/
 * период без значения -- честное «не определена/не определён».
 */
export function buildDecompositionResultLine(
  result: DecompositionResultLike | null | undefined,
): string | null {
  if (!result || !result.method) return null;
  const freq = result.frequency_label || "не определена";
  const period = result.period_used != null ? String(result.period_used) : "не определён";
  return `Метод: ${result.method} · частота: ${freq} · период: ${period}`;
}
