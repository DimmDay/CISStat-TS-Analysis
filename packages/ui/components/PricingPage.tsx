// packages/ui/components/PricingPage.tsx
//
// Task ACCESS-TARIFFS-PAGE — композиция публичной страницы
// «Доступ и тарифы» (/pricing, четвёртый бейдж первого ряда главной,
// HOME_ROUTES[3]; та же цель у пункта шапки «Тарифы» (ProductHeader
// NAV_ITEMS), подменю «О платформе» (ModuleNav) и ссылки «Обновить
// план →» (TrainModelButton) — одна новая страница оживляет все четыре
// ссылки без правки существующих компонентов).
//
// Композиция (дизайн-постановка docs/access_tariffs_page_design.md §3.2):
//   S0 Hero (H1 + подзаголовок + 2 CTA)                     — text-center
//   S1 «Как получить доступ»      — 4 карточки-маршрута (RouteCard)
//   S2 «Тарифы и возможности»     — сравнительная таблица 4 планов
//                                   (значения из PLAN_DEFINITIONS) +
//                                   2 примечания + блок «Командная
//                                   работа (MULTI)»
//   S3 «Вычислительные единицы CU» — 4 статичные карточки
//                                   (паттерн CapabilityCard главной)
//   S4 «Пополнение CU»            — карточка-объяснение + CTA кабинета
//   S5 «Правила и границы»        — 6 статических Q/A (dl, без JS)
//   S6 «Готовы начать?»           — 3 маршрутных карточки
//
// Дизайн по стандартам платформы:
//   - H1 hero — канон индиго-заголовков платформы (font-sans text-2xl
//     font-semibold tracking-tight; литеральный класс в комментариях не
//     пишется — программный скан инвентаря DKT-2R считает и комментарии);
//     подзаголовок — тот же индиго с text-lg (паттерн HomeHero/
//     EducationKnowledgeBase); тёмная ревизия — общая класс-уровневая
//     utility-ревизия globals.css (DKT-2R §6.2), новых правил не требует.
//   - H2 секций — паттерн PlatformIntroduction: черта сверху
//     border-t border-brand + канон индиго text-2xl font-normal
//     tracking-tight text-center.
//   - Кликабельные карточки — RouteCard (паттерн главной, ноль правок
//     компонента); статичные карточки — CapabilityCard главной
//     (border-neutral-200 bg-white, hover-эффекта нет).
//   - Таблица тарифов: коробка rounded-xl border bg-white с
//     overflow-x-auto (мобильная прокрутка), таблица min-w-[720px],
//     thead bg-brand-light/60, th scope="col" / th scope="row" —
//     семантика для скринридеров; отметки «Да»/«—» — текстовые.
//   - Никакого денежного прайс-листа тарифов (цены в коде отсутствуют —
//     честная граница 1); цен пакетов CU нет (честная граница 2);
//     «null» подписывается «Без тарифного ограничения» с примечанием
//     о технических потолках BaselineLimits (граница 4); конверт личного
//     пробного доступа не смешивается с тарифом плана (граница 5).
//   - Административные роли/поверхности на странице не упоминаются
//     (постановка тимлида); аудитория — внешние и внутренние пользователи.
//
// Компонент полностью статичен (v1 — без API по постановке тимлида
// 02.01.2027): без "use client", без состояния, без живых данных —
// как HomeFooter. Данные — lib/pricing.ts (единый источник текстов).

import type { ReactNode } from "react";
import Link from "next/link";
import { RouteCard } from "./RouteCard";
import {
  PRICING_HERO,
  ACCESS_ROUTES,
  ACCESS_ROUTES_NOTE,
  PLAN_TABLE_INTRO,
  PLAN_COLUMNS,
  planFactsRows,
  PLAN_TABLE_NOTES,
  TEAM_MULTI_CARD,
  CU_INTRO,
  CU_CARDS,
  TOPUP_CARD,
  RULES_FAQ,
  FINAL_ROUTES,
  type PricingCapability,
} from "../lib/pricing";

// CTA-ссылки — классы вариантов Button.tsx (primary/secondary) на Link:
// интерактивность навигации, не формы. Новых вариантов не заводится.
const CTA_PRIMARY_CLASSES =
  "rounded px-4 py-2 text-sm font-medium transition-colors bg-brand text-white hover:bg-brand/90";
const CTA_SECONDARY_CLASSES =
  "rounded px-4 py-2 text-sm font-medium transition-colors bg-brand-light text-neutral-800 hover:bg-brand-light/70";

// ── Секция по канону PlatformIntroduction: черта сверху + центрирование ──

function PricingSection({
  id,
  title,
  children,
}: {
  id: string;
  title: string;
  children: ReactNode;
}) {
  return (
    <section aria-labelledby={`${id}-title`} className="space-y-8">
      <div className="w-full border-t border-brand pt-4">
        <h2
          id={`${id}-title`}
          className="font-sans text-2xl font-normal tracking-tight text-[#1e3a8a] text-center"
        >
          {title}
        </h2>
      </div>
      {children}
    </section>
  );
}

// ── Статичная карточка (паттерн CapabilityCard главной, Task 30:
//    hover-эффект отсутствует — карточка полностью статичная) ──────────

function StaticCard({ title, description }: { title: string; description: string }) {
  return (
    <div className="rounded-xl border border-neutral-200 bg-white p-6">
      <h3 className="text-sm font-semibold text-neutral-900 leading-snug">{title}</h3>
      <p className="mt-1.5 text-sm text-neutral-500 leading-relaxed">{description}</p>
    </div>
  );
}

function IconCard({ title, description, icon: Icon }: PricingCapability) {
  return (
    <div className="flex items-start gap-4 rounded-xl border border-neutral-200 bg-white p-6">
      <span
        className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-brand-light text-brand"
        aria-hidden="true"
      >
        <Icon size={20} />
      </span>
      <div className="min-w-0">
        <h3 className="text-sm font-semibold text-neutral-900 leading-snug">{title}</h3>
        <p className="mt-1.5 text-sm text-neutral-500 leading-relaxed">{description}</p>
      </div>
    </div>
  );
}

// ── Основной компонент ─────────────────────────────────────────

export function PricingPage() {
  const planRows = planFactsRows();

  return (
    <div className="space-y-12">
      {/* ── S0. Hero ── */}
      <div className="space-y-6 px-6 text-center">
        <div>
          <h1 className="font-sans text-2xl font-semibold tracking-tight text-[#1e3a8a]">
            {PRICING_HERO.title}
          </h1>
          <p className="mx-auto mt-3 max-w-3xl text-lg text-[#1e3a8a]">
            {PRICING_HERO.subtitle}
          </p>
          <p className="mx-auto mt-2 max-w-3xl text-sm text-neutral-500">
            {PRICING_HERO.supportingLine}
          </p>
        </div>
        <div className="flex flex-col items-center justify-center gap-3 sm:flex-row">
          <Link href={PRICING_HERO.primaryCta.href} className={CTA_PRIMARY_CLASSES}>
            {PRICING_HERO.primaryCta.label}
          </Link>
          <Link href={PRICING_HERO.secondaryCta.href} className={CTA_SECONDARY_CLASSES}>
            {PRICING_HERO.secondaryCta.label}
          </Link>
        </div>
      </div>

      {/* ── S1. Как получить доступ — 4 карточки-маршрута (RouteCard) ── */}
      <PricingSection id="access-routes" title="Как получить доступ">
        <div
          className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5 px-6"
          role="list"
          aria-label="Маршруты получения доступа"
        >
          {ACCESS_ROUTES.map((route) => (
            <div role="listitem" key={route.title}>
              <RouteCard
                title={route.title}
                description={route.description}
                icon={route.icon}
                href={route.href}
              />
            </div>
          ))}
        </div>
        <p className="px-6 text-xs text-neutral-500">{ACCESS_ROUTES_NOTE}</p>
      </PricingSection>

      {/* ── S2. Тарифы и возможности — сравнительная таблица ──
          Значения строк выводятся из PLAN_DEFINITIONS (generated
          контракт — зеркало apps/api/plans.py), литеральных чисел в
          компоненте нет; drift-тест пиннирует литеральные строки. */}
      <PricingSection id="plans" title="Тарифы и возможности">
        <p className="mx-auto max-w-3xl px-6 text-sm text-neutral-500">
          {PLAN_TABLE_INTRO}
        </p>
        <div className="px-6">
          <div className="overflow-x-auto rounded-xl border border-neutral-200 bg-white">
            <table className="w-full min-w-[720px] border-collapse">
              <thead className="bg-brand-light/60">
                <tr>
                  <th
                    scope="col"
                    className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-brand"
                  >
                    Возможность
                  </th>
                  {PLAN_COLUMNS.map((column) => (
                    <th
                      key={column.plan}
                      scope="col"
                      className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-brand"
                    >
                      {column.label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {planRows.map((row) => (
                  <tr key={row.id}>
                    <th
                      scope="row"
                      className="border-t border-neutral-100 px-4 py-3 text-left text-sm font-medium text-neutral-700"
                    >
                      {row.label}
                    </th>
                    {row.cells.map((cell, index) => (
                      <td
                        key={PLAN_COLUMNS[index].plan}
                        className="border-t border-neutral-100 px-4 py-3 text-sm text-neutral-600"
                      >
                        {cell}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="mt-3 space-y-2">
            {PLAN_TABLE_NOTES.map((note) => (
              <p key={note.slice(0, 24)} className="text-xs text-neutral-500">
                {note}
              </p>
            ))}
          </div>
        </div>
        {/* Командная работа (MULTI) — AUTH-17/18 */}
        <div className="px-6">
          <StaticCard title={TEAM_MULTI_CARD.title} description={TEAM_MULTI_CARD.description} />
        </div>
      </PricingSection>

      {/* ── S3. Вычислительные единицы CU ── */}
      <PricingSection id="cu" title="Вычислительные единицы (CU)">
        <p className="mx-auto max-w-3xl px-6 text-sm text-neutral-500">{CU_INTRO}</p>
        <div
          className="grid grid-cols-1 sm:grid-cols-2 gap-5 px-6"
          role="list"
          aria-label="Правила расходования вычислительных единиц"
        >
          {CU_CARDS.map((card) => (
            <div role="listitem" key={card.title}>
              <IconCard title={card.title} description={card.description} icon={card.icon} />
            </div>
          ))}
        </div>
      </PricingSection>

      {/* ── S4. Пополнение CU ── */}
      <PricingSection id="topup" title="Пополнение CU">
        <div className="px-6">
          <div className="rounded-xl border border-neutral-200 bg-white p-6">
            <p className="text-sm text-neutral-600 leading-relaxed">
              {TOPUP_CARD.description}
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-3">
              <Link href={TOPUP_CARD.cta.href} className={CTA_SECONDARY_CLASSES}>
                {TOPUP_CARD.cta.label}
              </Link>
              <span className="text-xs text-neutral-500">{TOPUP_CARD.hint}</span>
            </div>
          </div>
        </div>
      </PricingSection>

      {/* ── S5. Правила и границы — статический Q/A (dl, без JS-аккордеонов) ── */}
      <PricingSection id="rules" title="Правила и границы">
        <dl className="mx-auto max-w-3xl space-y-4 px-6">
          {RULES_FAQ.map((item) => (
            <div
              key={item.question}
              className="rounded-xl border border-neutral-200 bg-white p-6"
            >
              <dt className="text-sm font-semibold text-neutral-900">{item.question}</dt>
              <dd className="mt-2 text-sm text-neutral-500 leading-relaxed">
                {item.answer}
              </dd>
            </div>
          ))}
        </dl>
      </PricingSection>

      {/* ── S6. «Готовы начать?» — финальные маршруты ── */}
      <PricingSection id="start" title="Готовы начать?">
        <div
          className="grid grid-cols-1 lg:grid-cols-3 gap-5 px-6"
          role="list"
          aria-label="Финальные маршруты"
        >
          {FINAL_ROUTES.map((route) => (
            <div role="listitem" key={route.title}>
              <RouteCard
                title={route.title}
                description={route.description}
                icon={route.icon}
                href={route.href}
              />
            </div>
          ))}
        </div>
      </PricingSection>
    </div>
  );
}
