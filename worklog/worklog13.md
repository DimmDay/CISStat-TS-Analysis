# CISStat TS Analysis — Worklog

---

## 29.11.2026 — ADMIN-RESOURCES: собственные и пользовательские квоты

### База af3c3d9371cf8dfed533d7d1cabd73c3abefa6c4,
отдельный checkout по прямому указанию тимлида. Предыдущая описанная панель в этой базе отсутствует.
Спроектирован и реализован действительный общий компонент AdminResources,
страницы /admin/resources в обеих оболочках и карточка общей админки.
Администратор с именованной сессией/MFA выбирает свой Account либо вводит
verified email пользователя; при нескольких аккаунтах выбор явный. MULTI
бюджет общий. Нет создания пользователей/приглашений/отправки писем.

0038 — отдельная таблица числовых overrides и immutable command receipts;
Account SELECT* совместим. Квоты строк/API/исследований/параллельности,
дополнительный promotional CU с точными micro-CU, собственные grant и месяцы
API, явное минимальное расширение parent. Все authoritative cap readers
обновлены; новые исследования обычного аккаунта/администратора реально
учитываются существующим атомарным analysis claim. Старые неучтённые
исследования задним числом не тарифицируются. План/feature/seats/сроки/finance
locks не меняются. Spent/reserved/uncertain jobs/proofs сохраняются.

Named ADMIN auth_session + platform.resources.manage, обязательное MFA,
для записи свежесть<=5min, CSRF/exact Origin, серверный CAS, payload/actor/
Account-scoped idempotency. Policy/budgets/wallet/audit/receipt одной tx.
Потеря ответа не дублирует выдачу. Нет доступа Owner/API key/legacy admin.
Проект/риски: docs/admin_resources.md. Выпуск и пользовательские шаги:
docs/admin_resources_vm.md, новый coherent API/web/renderer bundle и явный
python -m apps.api.billing.resource_migrations --apply/--check.

### TDD
RED контрактов/отсутствующего компонента сохранён, затем GREEN. Native
временный PostgreSQL:13 новых HTTP/SQL сценариев плюс5 прежних PGV-PNG =18
PASS, без skips/оставленных БД. Включены: self cap2→3, плохая загрузка без
расхода, обычный пользователь, verified/ambiguous/unverified email, MULTI,
trial10→20/11th research, будущий API month, явное расширение parent,
лимит ниже spent, CAS/replay/concurrent credit one lot, immutable receipt,
mandatory audit rollback, устаревшее MFA/expired Account/locked wallet,
anonymous/admin API key denial, checksum/idempotent migration. Удержание
uncertain PNG сохранено байт-в-байт; новый слот разрешает другую PNG job.

### Роуты затронуты аддитивно:
3 API +2 страницы. AUTH00 review/inventory,
AUTH01 contracts, proxy allowlist и safe return path обновлены. Фактический
ASGI OpenAPI:288 API/292 bindings/676 entries, added/missing пусты относительно
карты. Точная delta от af3c3d9 проверяется scripts/admin_resources/check_routes.py;
семантика всех прежних API/pages сохранена. Добавлены default admin-resources
и строгий opt-in admin-resources-postgres, CI Linux/Windows и PG16/18.

Протоколы и окончательные результаты полного Node22 local_gates, обеих
production сборок и ZIP overlay перечислены ниже после их завершения.
Основной INDEX/HEAD/refs не меняются; review ведётся отдельным INDEX.
Commit/push и работа на VM не выполнялись.

Полный первый default run выявил PGV coverage unknown html-table у новой
AdminResources. В existing ops_admin exclusion добавлен именно этот служебный
render-site с явной причиной, синхронизирован JSON twin;92 научных sites и11
групп exclusions не меняются, unknown oracle не ослаблен. Также новый CI
checkout получает fetch-depth0 для точной сверки с исторической базой af3c3d9.
Первоначальный FAIL сохранён в local-gates-first.txt. Финальный полный прогон
запущен после этих правок и review/inventory обновления.

### Финал ADMIN-RESOURCES:
все 38 default local_gates PASS наNode22.23.5,
включая новый admin-resources, PGV PNG/SSR/coverage, строгий полный pgv1314cert,
AUTH00–25/контракты, rules и полный Jest. Full Jest: 3042 PASS,
2 existing optional skipped; failures0. PGV selected Jest367/367 иpytest168/168
без skips, typography18/CP1252/actual routes/source fence/typecheck/renderer
build/обе Next production builds/evidence validation PASS. Task certification
PGV13/14 flags остаются false, native Chromium/VM certification не заявляется.

Чистая база af3c3d9 + task ZIP: strict reviewed INDEX и фактические роуты PASS,
13/13 native admin tests без skips/остаточных БД, полный source-bound PGV
report повторно валидируется по bytes именно распакованных новых исходников.
Raw evidence SHA-bound упакован binary local-evidence.zip, первый проход
сохранён в local-evidence-first.zip. Полный Jest — jest-evidence.zip.
Task manifest scripts/admin_resources/files.txt, акт protocols/delivery.json.
Download ZIP + docs/admin_resources_vm.md + этот worklog12. Миграция0038 и
новые coherent images нужны на VM по инструкции; локальные tests не являются
подтверждением production deployment. Основной INDEX/HEAD/refs сохранены,
commit/push/извлечение VM secrets не выполнялись.
