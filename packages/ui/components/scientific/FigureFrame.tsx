// packages/ui/components/scientific/FigureFrame.tsx
//
// SVIS-04 — общий FigureFrame экранного научного представления
// (план upgrade_science_visual.md §5.4/§6 SVIS-04).
//
// Обязанность:
//  - дословный колонтитул платформы platform_notice/1 (§5.4, канон —
//    PLATFORM_NOTICE_TEXT контракта SVIS-01; текст НЕ дублируется здесь)
//    над КАЖДЫМ самостоятельным научным представлением;
//  - составная форма: FigureFrame выводит колонтитул ОДИН раз, секции
//    (FigureSection) его не повторяют — одна составная форма получает один
//    общий блок, а не копию над каждым subplot/рядом таблицы;
//  - постоянный смысл на экране: заголовок, подзаголовок (признак/единицы),
//    caption, coverage (лестница counts), warnings — Tooltip не является
//    единственным источником смысла;
//  - доступность: фокус с клавиатуры (tabIndex=0), aria-имя, текстовая
//    альтернатива (sr-only таблица значений).
//
// Чистота: компонент без fetch/state/времени; презентационные стили —
// tailwind-классы экрана; данные/цвета серий/штрихов поступают из
// scientificPresenters (единый набор compact/expanded/print).
//
// Границы: печатная композиция колонтитула — SVIS-10/11 (общий presenter
// печати); паспортные шаблоны подключают тот же канон (§5.4 правило 2).
// Модуль НЕ экспортируется barrel'ом packages/ui/index.ts; подключение
// существующих сцен — SVIS-05+ (первая — экран «Загрузка» и демо
// Навигатора, SVIS-05).
//
// SVIS-05: demoLabel — ОТДЕЛЬНАЯ видимая демо-метка (§5.4: «Static demo
// сохраняет отдельную демо-маркировку»; §6 SVIS-05: «Демо используют те
// же presenters, маркируются как демо»). Демо — тот же presenter с
// колонтитулом §5.4 ПЛЮС явная демо-метка: не результат исследования,
// не подменяет SOURCE-акт экранного источника; demo-export остаётся
// закрытым (SC_V025, реестр сцен).

import React from "react";
import { PLATFORM_NOTICE_TEXT } from "../../print/scientificPresentation";
import type { SpFigureAlternative } from "../../lib/scientificPresenters";

export type FigureAlternative = SpFigureAlternative;

export interface FigureFrameProps {
  title: string;
  /** Признак/единицы или иной смысловой подзаголовок. */
  subtitle?: string | null;
  /** Figcaption под телом представления. */
  caption?: string | null;
  /** Coverage-строки (лестница counts — describeCountsLadder presenters). */
  coverage?: readonly string[];
  /** Предупреждения/ограничения, видимые без наведения. */
  warnings?: readonly string[];
  /** Текстовая альтернатива (sr-only): значения рядов/ячеек. */
  alternative?: SpFigureAlternative | null;
  /**
   * SVIS-05: отдельная видимая демо-метка («Демо используют те же
   * presenters, маркируются как демо», §6 SVIS-05). null — экранный
   * источник без демо-маркировки.
   */
  demoLabel?: string | null;
  ariaLabel?: string;
  testId?: string;
  className?: string;
  children?: React.ReactNode;
}

function AlternativeTable({
  alternative,
  testId,
}: {
  alternative: SpFigureAlternative;
  testId: string;
}) {
  return (
    <table data-testid={testId} className="sr-only">
      {alternative.caption ? <caption>{alternative.caption}</caption> : null}
      {alternative.head && alternative.head.length > 0 ? (
        <thead>
          <tr>
            {alternative.head.map((cell, i) => (
              <th key={i} scope="col">
                {cell ?? ""}
              </th>
            ))}
          </tr>
        </thead>
      ) : null}
      <tbody>
        {(alternative.rows ?? []).map((row, r) => (
          <tr key={r}>
            {row.map((cell, c) => (
              <td key={c}>{cell ?? ""}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/**
 * Рамка самостоятельного научного представления с дословным колонтитулом
 * §5.4. Перенос строк колонтитула допустим, слова и пунктуация дословны
 * (текст приходит одним значением из канона SVIS-01).
 */
export function FigureFrame({
  title,
  subtitle,
  caption,
  coverage,
  warnings,
  alternative,
  demoLabel = null,
  ariaLabel,
  testId = "figure-frame",
  className = "",
  children,
}: FigureFrameProps) {
  return (
    <figure
      data-testid={testId}
      data-svis="figure-frame"
      tabIndex={0}
      aria-label={ariaLabel ?? title}
      className={`svis-figure rounded-lg border border-neutral-200 bg-white p-3 ${className}`}
    >
      {/* §5.4: дословный колонтитул платформы, ровно один на самостоятельное представление */}
      <p
        data-testid="platform-notice"
        className="svis-platform-notice mb-2 whitespace-pre-line text-[11px] leading-snug text-neutral-500"
      >
        {PLATFORM_NOTICE_TEXT}
      </p>
      <div className="svis-figure-head mb-2">
        <div className="flex items-start justify-between gap-2">
          <h4 data-testid="figure-title" className="text-sm font-semibold text-neutral-800 break-words">
            {title}
          </h4>
          {demoLabel ? (
            <span
              data-testid="figure-demo-badge"
              className="inline-block shrink-0 rounded bg-neutral-100 px-1.5 py-0.5 text-[10px] uppercase tracking-wide text-neutral-500"
            >
              {demoLabel}
            </span>
          ) : null}
        </div>
        {subtitle ? (
          <div data-testid="figure-subtitle" className="text-xs text-neutral-500 break-words">
            {subtitle}
          </div>
        ) : null}
      </div>
      <div data-testid="figure-body" className="svis-figure-body">
        {children}
      </div>
      {caption ? (
        <figcaption data-testid="figure-caption" className="mt-2 text-xs text-neutral-500">
          {caption}
        </figcaption>
      ) : null}
      {coverage && coverage.length > 0 ? (
        <ul data-testid="figure-coverage" className="mt-1.5 list-none space-y-0.5 text-[11px] text-neutral-500">
          {coverage.map((line, i) => (
            <li key={i}>{line}</li>
          ))}
        </ul>
      ) : null}
      {warnings && warnings.length > 0 ? (
        <ul data-testid="figure-warnings" className="mt-1 list-none space-y-0.5 text-[11px] text-amber-700">
          {warnings.map((line, i) => (
            <li key={i}>{line}</li>
          ))}
        </ul>
      ) : null}
      {alternative && (alternative.rows?.length || alternative.head?.length) ? (
        <AlternativeTable alternative={alternative} testId="figure-alternative" />
      ) : null}
    </figure>
  );
}

export interface FigureSectionProps {
  title?: string;
  ariaLabel?: string;
  testId?: string;
  className?: string;
  children?: React.ReactNode;
}

/**
 * Секция составной научной формы: БЕЗ колонтитула §5.4 — он выводится
 * один раз на уровне FigureFrame (правило §5.4 «составная форма … не
 * дублирует его над каждым subplot/рядом таблицы»).
 */
export function FigureSection({
  title,
  ariaLabel,
  testId = "figure-section",
  className = "",
  children,
}: FigureSectionProps) {
  return (
    <section
      data-testid={testId}
      data-svis="figure-section"
      aria-label={ariaLabel ?? title}
      className={`svis-figure-section ${className}`}
    >
      {title ? (
        <h5 data-testid="figure-section-title" className="mb-1 text-xs font-semibold text-neutral-700">
          {title}
        </h5>
      ) : null}
      {children}
    </section>
  );
}
