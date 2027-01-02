// apps/standalone/app/pricing/page.tsx
//
// Страница «Доступ и тарифы» (/pricing) — четвёртый бейдж первого ряда
// главной страницы (HOME_ROUTES[3], Task ACCESS-TARIFFS-PAGE). Клик по
// бейджу на https://datasetup.ru/ и пункту «Тарифы» шапки теперь ведёт
// на эту страницу вместо 404; ссылка «Обновить план →»
// (TrainModelButton) приземляется сюда же.
//
// Композиция живёт в @cisstat/ui (PricingPage), по паттерну
// /education (apps/standalone/app/education/page.tsx): провайдеры уже
// в layout.tsx. Страница standalone-only: embedded маршрут не
// использует — shared-композиция PricingPage не менялась.
//
// v1 — статическая информационная поверхность БЕЗ обращения к API
// (постановка тимлида 02.01.2027): контент из lib/pricing.ts,
// живых данных нет, dynamic = "force-dynamic" не требуется (в отличие
// от /demo). Персонализация «Ваш текущий тариф» — возможное отдельное
// продолжение, в v1 не включается, чтобы страница осталась кешируемой
// статической поверхностью без новых поверхностей в AUTH00-инвентаре.
//
// Постановка фон/футер — по паттерну /education (прецедент /navigator):
//
// -mt-6 pt-6: <main> в layout.tsx задаёт py-6 — фон PricingPageBackground
// (absolute inset-0 этой обёртки) без компенсации начинался бы НИЖЕ
// верхнего меню (ModuleNav), оставляя незакрашенный зазор в py-6 над
// заголовком. -mt-6 сдвигает саму обёртку (и вместе с ней abs-фон)
// вверх ровно на величину padding-top <main>, вплотную к меню;
// компенсирующий pt-6 на той же обёртке возвращает PricingPage
// и футер ровно на прежнюю позицию. Значения -mt-6/pt-6 — один и
// тот же токен шкалы Tailwind (1.5rem), поэтому компенсация точная.
// isolate удерживает -z-10 фона внутри обёртки.
//
// PricingPageBackground — сплошной фон токена --wave-home-2 (светлый
// #EFF6FD, тёмная ревизия #17212C — DKT-CERT), 1:1 клон
// EducationPageBackground под новым именем; углы rounded-2xl.
//
// HomeFooter — последний элемент потока контента; фон — тематический
// токен компонента var(--c-footer-bg) (светлая #CAD7F7 / тёмная
// #171D2C), углы rounded-2xl.
//
// Метаданные: публичная маркетинговая поверхность (как /demo) —
// robots index:true; credentials в URL не передаются, no-referrer
// сохранён; noindex /login, /account, /dashboard не затронуты.

import {
  PricingPage,
  PricingPageBackground,
  HomeFooter,
} from "@cisstat/ui";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Доступ и тарифы — CISStat DataTime Lab",
  robots: { index: true, follow: true },
  referrer: "no-referrer",
};

export default function PricingRoute() {
  return (
    <div className="relative isolate -mt-6 pt-6">
      <PricingPageBackground />
      <div className="relative space-y-12">
        <PricingPage />
        <HomeFooter />
      </div>
    </div>
  );
}
