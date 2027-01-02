// packages/ui/lib/pricing.ts
//
// Task ACCESS-TARIFFS-PAGE — данные публичной страницы «Доступ и тарифы»
// (/pricing, четвёртый бейдж первого ряда главной, HOME_ROUTES[3]).
//
// Страница standalone-only, v1 — статическая информационная поверхность
// БЕЗ обращения к API (постановка тимлида 02.01.2027: «пока статическая
// страница без API; API настроим позже»). Персональные проекции доступа
// остаются в кабинете; страница описывает УРОВНИ доступа, а не текущее
// состояние пользователя.
//
// Источники контента — только факты из кода (дизайн-постановка
// docs/access_tariffs_page_design.md §2):
//   - Тарифы demo/starter/professional/enterprise — PLAN_DEFINITIONS из
//     сгенерированного контракта (packages/ui/lib/plans.ts →
//     access-contract.generated.ts, зеркало apps/api/plans.py; паритет
//     Python/TS гоняет гейт auth01). Строки таблицы тарифов НЕ
//     копируются вручную: PLAN_FACTS выводится из PLAN_DEFINITIONS
//     функцией planFactsRows(), а drift-тест пиннирует литеральные
//     строки — любое изменение тарифов в plans.py падает осознанно.
//   - Конверт личного пробного доступа — PROFILE
//     (apps/api/authentication/personal_demo.py: days=14, micro_cu
//     =100_000_000=100 CU, analyses=10, concurrency=1, max_rows=50000).
//     Постановка тимлида 02.01.2027: числа задаются ЯВНО и точно (не
//     «порядка», не «до»). Значения пинятся PERSONAL_TRIAL_FACTS;
//     live-лимиты показывает страница /demo (GET /v1/auth/personal-demo).
//   - Демо-кампании, CU-кошелёк, пополнение, возврат, места команды —
//     docs/ROLES_AND_PLANS_SPEC.md §4/§8, spec_billing_accounts.md §13
//     (AUTH-21/22/23/17/18), формулировки кабинета BillingPanel/TopupPanel.
//   - Коммерческий контакт — admin@datasetup.ru (решение тимлида
//     02.01.2027; PRICING_COMMERCIAL_EMAIL — единственная константа).
//
// Честные границы (правила страницы, постановка §2 дизайн-документа):
//   1. Никакого денежного прайс-листа тарифов — цены планов в коде
//      отсутствуют, публикация изобретённых цен запрещена.
//   2. Без фиксации цен пакетов CU — каталог auth_topup_packages
//      настраивается оператором; страница отсылает к кабинету.
//   3. Пометка о тестовом контуре оплаты — формулировка синхронизирована
//      с BillingPanel («Тестовый контур ЮKassa. Реальная оплата пока
//      недоступна»).
//   4. null ≠ «безлимит навсегда» — «Без тарифного ограничения» с
//      примечанием о технических потолках BaselineLimits.
//   5. Тариф плана ≠ конверт личного пробного доступа — числа не
//      смешиваются, различие зафиксировано примечанием под таблицей.
//   6. Внутренний пользователь — короткий пункт Q/A; административные
//      роли и поверхности на странице не упоминаются (постановка).
//   Терминология «микро-CU» в публичном тексте сохраняется (решение
//   тимлида 02.01.2027).

import {
  Gauge,
  Layers,
  ShieldCheck,
  CircleAlert,
  KeyRound,
  Users,
  Mail,
  Briefcase,
  type LucideIcon,
} from "lucide-react";
import { PLAN_DEFINITIONS, type PlanName } from "./plans";

// ── Коммерческий контакт (решение тимлида 02.01.2027) ──────────

export const PRICING_COMMERCIAL_EMAIL = "admin@datasetup.ru";

// ── Точные числа конверта личного пробного доступа (PROFILE) ───
//
// apps/api/authentication/personal_demo.py::PROFILE — единственный
// источник; live-значения оператора показывает /demo. Страница
// публикует дефолтный профиль ЯВНО (постановка тимлида).

export const PERSONAL_TRIAL_FACTS = {
  days: 14,
  cu: 100,
  analyses: 10,
  concurrency: 1,
  maxRows: 50000,
} as const;

const formatInt = (value: number): string =>
  String(value).replace(/\B(?=(\d{3})+(?!\d))/g, " ");

export const PERSONAL_TRIAL_ENVELOPE_TEXT =
  `Конверт пробного доступа: срок ${PERSONAL_TRIAL_FACTS.days} дней, ` +
  `баланс ${formatInt(PERSONAL_TRIAL_FACTS.cu)} CU, ` +
  `${PERSONAL_TRIAL_FACTS.analyses} исследований, ` +
  `${PERSONAL_TRIAL_FACTS.concurrency} одновременное вычисление, ` +
  `датасеты до ${formatInt(PERSONAL_TRIAL_FACTS.maxRows)} строк. ` +
  `Актуальные лимиты и доступность показываются на странице демо-режима.`;

// ── Hero ───────────────────────────────────────────────────────

export const PRICING_HERO = {
  title: "Доступ и тарифы",
  subtitle:
    "Один аккаунт — один тариф. Попробуйте платформу бесплатно, работайте " +
    "с собственными данными по тарифу Starter или откройте подбор параметров " +
    "и кастомные модели в Professional и Enterprise.",
  supportingLine:
    "Роль, тариф и возможности — независимые оси доступа; всё, что ниже, " +
    "описывает их для внешних пользователей и сотрудников.",
  primaryCta: { label: "Попробовать бесплатно", href: "/demo" },
  secondaryCta: { label: "Войти", href: "/dashboard" },
} as const;

// ── S1. Как получить доступ — 4 карточки-маршрута ──────────────

export interface PricingRoute {
  title: string;
  description: string;
  icon: LucideIcon;
  href: string;
}

export const ACCESS_ROUTES: PricingRoute[] = [
  {
    title: "Личный пробный доступ",
    description: `Вход по электронной почте без заявки. ${PERSONAL_TRIAL_ENVELOPE_TEXT}`,
    icon: KeyRound,
    href: "/demo",
  },
  {
    title: "Демо-кампания",
    description:
      "Учебные и отраслевые кампании по приглашению организатора: общий бюджет " +
      "кампании, у каждого участника — отдельное временное пространство и " +
      "частные исследования.",
    icon: Users,
    href: "/demo",
  },
  {
    title: "Вход по email — тариф Starter",
    description:
      "Первый вход по электронной почте создаёт личный аккаунт с тарифом " +
      "Starter: загрузка собственных данных, сохранение истории, продуктовый " +
      "API до 1 000 вызовов в месяц.",
    icon: Mail,
    href: "/dashboard",
  },
  {
    title: "Professional и Enterprise",
    description:
      "Подбор гиперпараметров, кастомные модели, расширенные квоты API и " +
      `индивидуальные условия — по согласованию. Напишите нам: ${PRICING_COMMERCIAL_EMAIL}.`,
    icon: Briefcase,
    href: `mailto:${PRICING_COMMERCIAL_EMAIL}`,
  },
];

export const ACCESS_ROUTES_NOTE =
  "Командная работа (MULTI) подключается владельцем аккаунта в кабинете — " +
  "см. блок «Командная работа» ниже.";

// ── S2. Тарифы и возможности — сравнительная таблица ───────────

export const PLAN_TABLE_INTRO =
  "Состав каждого тарифа зафиксирован в контракте «Роль / План / Возможности». " +
  "Денежные условия подключения Professional и Enterprise согласуются " +
  "индивидуально; на странице публикуются только возможности.";

export const PLAN_COLUMNS: { plan: PlanName; label: string }[] = [
  { plan: "demo", label: "Демо" },
  { plan: "starter", label: "Starter" },
  { plan: "professional", label: "Professional" },
  { plan: "enterprise", label: "Enterprise" },
];

const YES = "Да";
const NO = "—";
const UNLIMITED = "Без тарифного ограничения";
const RESTRICTED = "Ограничены";

const boolCell = (value: boolean): string => (value ? YES : NO);
const optionalNumber = (value: number | null): string =>
  value === null ? UNLIMITED : formatInt(value);

export interface PlanFactsRow {
  id: string;
  label: string;
  /** Ячейки по порядку PLAN_COLUMNS: demo, starter, professional, enterprise. */
  cells: [string, string, string, string];
}

/**
 * Строки сравнительной таблицы — выводятся из PLAN_DEFINITIONS
 * (сгенерированный контракт, зеркало apps/api/plans.py). Ручное
 * копирование чисел запрещено: drift-тест пиннирует литеральные
 * строки и рвётся при любом изменении тарифов.
 */
export function planFactsRows(
  definitions: Record<PlanName, (typeof PLAN_DEFINITIONS)[PlanName]> = PLAN_DEFINITIONS,
): PlanFactsRow[] {
  const order = PLAN_COLUMNS.map((c) => c.plan);
  const cell = (pick: (plan: PlanName) => string): [string, string, string, string] =>
    order.map(pick) as [string, string, string, string];

  return [
    {
      id: "baseline-models",
      label: "Базовые модели прогнозирования",
      cells: cell((p) => boolCell(definitions[p].canRunBaselineModels)),
    },
    {
      id: "tune-models",
      label: "Подбор гиперпараметров моделей",
      cells: cell((p) => boolCell(definitions[p].canTuneModels)),
    },
    {
      id: "custom-models",
      label: "Кастомные (небазовые) модели",
      cells: cell((p) => boolCell(definitions[p].canTrainCustomModels)),
    },
    {
      id: "applied-stages",
      label: "Прикладные этапы: сценарии, причинность, решения, мониторинг",
      cells: cell((p) =>
        definitions[p].restrictedStageIds.length > 0 ? RESTRICTED : YES,
      ),
    },
    {
      id: "own-data",
      label: "Загрузка собственных данных",
      cells: cell((p) => boolCell(definitions[p].canUploadOwnData)),
    },
    {
      id: "history",
      label: "Сохранение истории исследований",
      cells: cell((p) => boolCell(definitions[p].canSaveHistory)),
    },
    {
      id: "api",
      label: "Продуктовый API",
      cells: cell((p) => boolCell(definitions[p].canUseApi)),
    },
    {
      id: "dataset-rows",
      label: "Строк в датасете",
      cells: cell((p) => optionalNumber(definitions[p].maxDatasetRows)),
    },
    {
      id: "api-calls",
      label: "Вызовов API в месяц",
      cells: cell((p) => optionalNumber(definitions[p].maxApiCallsPerMonth)),
    },
    {
      id: "analyses-total",
      label: "Число анализов за весь срок",
      cells: cell((p) => optionalNumber(definitions[p].maxAnalysesTotal)),
    },
    {
      id: "trial-days",
      label: "Срок действия тарифа",
      cells: cell((p) =>
        definitions[p].trialDays === null
          ? "Бессрочно"
          : `${definitions[p].trialDays} дней`,
      ),
    },
    {
      id: "watermark",
      label: "Водяной знак на экспортах",
      cells: cell((p) => boolCell(definitions[p].watermarkExports)),
    },
  ];
}

export const PLAN_TABLE_NOTES: string[] = [
  `«${UNLIMITED}» означает отсутствие ограничения тарифа, но не отсутствие ` +
    "технических потолков платформы: число фолдов, горизонт прогноза и другие " +
    "базовые пределы продолжают действовать.",
  "Возможности демо-тарифа описывают план. Личный пробный доступ выдаётся с " +
    "собственным конвертом ресурсов (см. «Личный пробный доступ» выше) — числа " +
    "конверта и числа плана намеренно не смешиваются.",
];

// ── Блок «Командная работа (MULTI)» (AUTH-17/18) ───────────────

export const TEAM_MULTI_CARD = {
  title: "Командная работа (MULTI)",
  description:
    "Один аккаунт — один кошелёк CU. Владелец приглашает участников команды " +
    "(приглашение действует ограниченное время, одно приглашение не создаёт " +
    "новую учётную запись), изменяет число мест с оплатой изменения; снижение " +
    "числа мест выполняется без возврата средств. Участники видят общий баланс " +
    "и собственный расход; финансовые детали — только владельцу. Кошелёк " +
    "сохраняется при переходе MONO → MULTI.",
} as const;

// ── S3. Вычислительные единицы CU ──────────────────────────────

export const CU_INTRO =
  "CU — внутренняя расчётная единица потребления вычислений платформы. " +
  "1 CU = 1 000 000 микро-CU; учёт ведётся целыми микро-CU без округлений " +
  "на границах.";

export interface PricingCapability {
  title: string;
  description: string;
  icon: LucideIcon;
}

export const CU_CARDS: PricingCapability[] = [
  {
    title: "Как CU тратятся",
    description:
      "Ресурсоёмкая операция (структурные сдвиги, подбор параметров) резервирует " +
      "CU до запуска, по завершении списывается фактическое потребление, " +
      "неиспользованный резерв возвращается. Каждой платной операции нужен один " +
      "слот одновременных вычислений.",
    icon: Gauge,
  },
  {
    title: "Откуда CU берутся",
    description:
      "Три раздельных источника: included — в составе периода или подписки, " +
      "сгорают в конце периода; purchased — купленные, бессрочные; promotional — " +
      "целевые начисления платформы. Расход идёт из лота с ближайшим сроком.",
    icon: Layers,
  },
  {
    title: "Чего CU не делают",
    description:
      "Покупка CU не меняет тариф и не открывает новые возможности; CU не " +
      "передаются между аккаунтами, не выводятся в деньги и не оплачивают места " +
      "команды. Баланс принадлежит аккаунту, а не отдельному пользователю.",
    icon: ShieldCheck,
  },
  {
    title: "Если CU не хватает",
    description:
      "Операция не начинается, платформа отвечает понятной ошибкой тарифного " +
      "барьера (402). Заблокированный кошелёк запрещает новые списания, но не " +
      "уничтожает остаток. Баланс, резервы и журнал — в кабинете, раздел «Баланс CU».",
    icon: CircleAlert,
  },
];

// ── S4. Пополнение CU ──────────────────────────────────────────

export const TOPUP_CARD = {
  description:
    "Пополнение доступно владельцу платного аккаунта: пакеты вида «N CU за X ₽» " +
    "показываются в кабинете с актуальными ценами и условиями, оплата — через " +
    "внешний платёжный провайдер. Сейчас оплата работает в тестовом контуре, " +
    "реальный приём платежей пока не включён — о том же предупреждает кабинет " +
    "рядом с подтверждением заказа. Возврат возможен для целого неиспользованного " +
    "купленного лота по исходному заказу через запрос в кабинете. Для демо-доступа " +
    "и служебных внутренних аккаунтов пополнение не предусмотрено.",
  cta: { label: "Открыть кабинет", href: "/dashboard" },
  hint: "Кабинет → Баланс CU → пакеты пополнения",
} as const;

// ── S5. Правила и границы — статический Q/A ────────────────────

export const RULES_FAQ: { question: string; answer: string }[] = [
  {
    question: "Чем личный пробный доступ отличается от демо-кампании?",
    answer:
      "Пробный доступ персонален: конверт только ваш, выдача однократная на " +
      "аккаунт. В кампании бюджет общий на всех участников, исследования у " +
      "каждого свои, срок задаёт организатор.",
  },
  {
    question: "Что происходит, когда исследование заканчивается неудачей?",
    answer:
      "Фактическое потребление списывается по результату операции; прерванная " +
      "работа не возвращает резерв автоматически и не является stop-доказательством " +
      "— правила совпадают с формулировками кабинета.",
  },
  {
    question: "Кто может пополнять кошелёк?",
    answer:
      "Владелец платного аккаунта. Участники команды видят общий баланс и свой " +
      "расход, но не финансовые детали.",
  },
  {
    question: "Меняется ли что-то при истечении срока доступа?",
    answer:
      "По истечении срока аккаунт перестаёт быть активным, новые операции " +
      "запрещены; финансовая история и документы с собственной retention " +
      "сохраняются.",
  },
  {
    question: "Я сотрудник CISStat.",
    answer:
      "Служебный внутренний доступ выдаётся платформой автоматически: демо, " +
      "покупка CU и смена тарифа не требуются.",
  },
  {
    question: "Где посмотреть свои текущие возможности?",
    answer:
      "Кабинет показывает источник доступа, тариф, сроки, ресурсы и возможности " +
      "фактически выданного состояния; страница «Доступ и тарифы» описывает " +
      "уровни, а не персональное состояние.",
  },
];

// ── S6. «Готовы начать?» — финальные маршруты ──────────────────

export const FINAL_ROUTES: PricingRoute[] = [
  {
    title: "Попробовать бесплатно",
    description: "Личный пробный доступ или демо-кампания.",
    icon: KeyRound,
    href: "/demo",
  },
  {
    title: "Войти",
    description: "Кабинет, исследования и баланс CU.",
    icon: Users,
    href: "/dashboard",
  },
  {
    title: "Запросить доступ",
    description: "Professional, Enterprise и командные условия.",
    icon: Mail,
    href: `mailto:${PRICING_COMMERCIAL_EMAIL}`,
  },
];
