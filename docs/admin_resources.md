# ADMIN-RESOURCES — квоты через именованную админку

База af3c3d9371cf8dfed533d7d1cabd73c3abefa6c4, 29.11.2026 Москва.
AGENTS, worklog12/summary2, AUTH08/12/13/15/21 и текущая структура изучены.
Предыдущая описанная в чате отдельная панель отсутствует в main. Эта задача
поставляет её код/миграцию/обе страницы и проверяет наложение ZIP на точную базу.

## Проект и точки изменений

1. /admin/resources в standalone/embedded под AdminGate, карточка AdminHome.
   Мой текущий Account либо verified email (POST, email не URL). Email
   неоднозначен —409; несколько Accounts — явный выбор. MULTI бюджет общий.
   Пользователя не создаём, email/приглашения не отправляем. Shared forum demo
   identities без verified person управляются прежними DemoCampaign tools.
2. Три API lookup/show/allocations. Только auth_session+current named ADMIN,
   platform.resources.manage, MFA; mutation<=5min, Origin/CSRF. Service повторяет
   named/MFA проверку в SQL transaction. Owner/API key/legacy admin не допущены.
3. Numeric cap overrides rows/API monthly/analyses total и concurrency1..32;
   CU — дополнительный promotional credit в целых micro-CU (1CU=1000000),
   optional bounded expiry. Не фабриковать purchased/included, не менять
   feature flags/plan/seats/status/срок Account/grant и finance lock.
   INTERNAL служебный Account имеет технические квоты, без commercial wallet.
4. CAS entitlement_version, account/actor/payload-scoped idempotency; лимиты/
   budget chain/credit/receipt/mandatory named audit — одна транзакция.
   Spent/reserved/usage postings/jobs/proofs не обнулять. Лимит>=spent+reserved.
   Обновлять свой grant, включая уже выделенные будущие месяцы API. Parents
   не перепривязывать; недостаточную общую ёмкость расширять только по явному
   checkbox, минимально и конечным числом с before/after audit. Общий потолок
   не резервирует личную ёмкость от расхода других людей.
5. Additive0038: отдельная auth_account_resource_limits JSONB и immutable
   auth_resource_commands. auth_accounts SELECT* формат прежний. До миграции
   обычная работа использует прежние caps, панель503. После — все authoritative
   cap readers (context/API key/coordinator/worker) читают policy в своей tx.
6. Новые исследования всех managed named Accounts (не только trial) считают
   существующим AUTH12 analysis claim в той же upload tx. Создание/DB/demo
   aliases покрыты общей governor. Исторические неучтённые исследования не
   тарифицируются задним числом; UI объясняет начало учёта. Trial spent10
   сохраняется. Restore/повтор чтения/неудачная загрузка не тратят новый анализ.
7. Панель показывает свои и parent budget total/spent/reserved/available,
   wallet доступный баланс/резервы, сроки и queued/running/uncertain jobs без
   научных данных. Uncertain сохраняет hold; увеличение concurrency не
   завершает старый job. Новое тестовое исследование проверяет свободный слот.

Риски: ложная «выдача» только frontend/Account без grant; лимит CU без wallet;
двойной credit после потери ответа; обход API key/Owner/CSRF; audit rollback;
непроверенные shared budgets; сброс reservations; изменение Account SELECT*;
неисполняемый лимит analyses для обычного администратора. Все покрыть TDD.

Проверки: contract RED/GREEN; UI self/email/multi/account totals/idempotency/
MFA; native Postgres named/MFA verified email, exhausted trial10→20/11th run,
self numeric analysis enforcement, no-spend invalid upload, held PNG slot,
CAS/replay/concurrent credit, explicit parent expansion, named audit rollback,
active/expiry/locked-wallet/schema checksum failures. Старые quota/wallet/PNG.
Новые routes/pages требуют AUTH00 review, access registry/proxy/return path,
AUTH01 generator; default/strict opt-in native gates и CI. Полный pgv1314cert
каталог367/168 не меняется: новые suites вне его selection. Node22 обе Next
builds/renderer/full evidence. Основной INDEX/HEAD/refs не менять; no commit/push.
ZIP текущих файлов, worklog12 и пошаговая VM/пользовательская инструкция.

Дополнение ADMIN-RESOURCES-2: [внутренний аккаунт без квот](admin_unlimited_design.md)
и [применение0039](admin_unlimited_vm.md). Явная ADMIN/MFA allocation допускает
concurrency=null только для INTERNAL корневого Account. UI позволяет одним
выбором убрать его числовые квоты; spent/reserved и uncertain holds сохраняются.
Обычные планы и shared sponsor/grant по-прежнему используют конечную concurrency.
