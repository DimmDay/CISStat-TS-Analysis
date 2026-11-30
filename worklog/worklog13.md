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

---

## Task ID: PGV-PNG-OVERFLOW, база98e8018 (30.11.2026)

Продолжение после ADMIN-RESOURCES: панель работает, worker credentials и native
UDS smoke ready, но свежий upload.chart.series получает413: page2400×1500,
content2400×1948. Nov30 job djob-46b0acc504db45ad9588d5ff972446b1 uncertain,
document rendering; вместе с отдельным Nov27unknown заняты2/2 concurrency.

На исходном frozen backend payload реальным Chromium получено ровно1948.
Причина — принудительный900px plot viewport при intrinsic SVG600×300 плюс
обязательные header/footer. Исправлен только default frozen plot container:
height:auto; исходный SVG/шрифты/подписи не масштабируются и не обрезаются.
Явная высота сохраняется, реальный overflow по высоте/ширине по-прежнему413.

Renderer после awaited cleanup выдаёт узкое terminal completion с request_id и
SHA256 точных request bytes. Только matching reply + принадлежащий print target
+ joined child exit0 допускают signed positive stop и атомарный failed/settle/
audit. Timeout/disconnect/старый413 без completion сохраняют unknown/hold.
Restart reconciliation проверяет подписанный completion; actual error_code
сохраняется. Print listing добавляет optional latest_job, UI восстанавливает
задачу после перехода, показывает очередь/ошибку/uncertain, polling готовности.
Новых HTTP/page routes нет: actual288API/292bindings; semantic parity98e8018.
AUTH00 review и fingerprints обновлены,678 entries (2 новых reviewed CLI/test
surface). scripts/local_gates: новый default contracts и отдельный strict native
Chromium/PG gate; CI contracts Linux/Windows и PG16/18. Нового DDL нет.

Для существующего Nov30hold подготовлен incident-only check/repair: исходные
immutable98images и IPC, единственный original-correlated terminal log внутри
attempt и HMAC local join, account/attempt lock, audit+settle одной транзакцией.
Выполнять ДО замены старых контейнеров; исходный proof сохраняется, повтор
идемпотентен, Nov27unknown не освобождается. Ни TTL, ни diagnostic retry, ни
сброс счётчиков доказательством завершения не являются.

TDD RED/GREEN и исходный numeric Chromium RED сохранены. Новые native4 cases:
реальный child→Chromium→download с проверкой синих пикселей; true overflow и
следующий экспорт; ackless unknown + scoped recovery + wrong evidence/audit
rollback/idempotence; audit failure и signed spool restart settlement.
Объединённый дополнительный прогон AUTH13 выявил прежний baseline failure:
test_actual_sync_render_ready_and_settled_once, MD download503; тот же FAIL
изолированно подтверждён на чистом98e8018. Его не скрывали и не ослабляли.
Результаты обязательных гейтов/сборок и пакет фиксируются в delivery.json и
protocols этой поставки. Локальный PASS не утверждает production deployment или
окончательную PGV13/14 certification. Task-only ZIP и полная VM инструкция —
download; без commit/push агента. Дизайн: docs/pgv_png_overflow_fix.md.

Финал поставки PGV-PNG-OVERFLOW:39/39 default local gates PASS наNode22.23.5;
PGV полный CI procedure PASS:168pytest/367Jest/typography18/CP1252/AUTH00/
routes/typecheck/renderer+обе Next builds, source fence и evidence validation.
Общий Jest:3048 PASS/3050 total, 2 прежних optional skipped.
На отдельной чистой exact98+overlay базе strict native gate PASS:реальный
Chromium6 scenarios и PostgreSQL4 cases без skipped; объединённый native22 PASS.
Separate INDEX/source parity и соответствие полного raw evidence чистому overlay
PASS. Основной Git INDEX/HEAD/refs не изменялись. Пакет проверен побайтово;
список scripts/pgv_png_overflow/files.txt, итоги/хеши delivery.json, raw локальные
evidence в protocols/local-evidence.zip. Full VM команды —
docs/pgv_png_overflow_vm.md. Существующий отдельный baseline AUTH13 MD503 и
production/native certification ограничения явно сохранены в delivery.json.

### 30.11.2026 — PGV-PNG-OVERFLOW / AUTH00 Windows CJS parity

Локальный прогон тимлида:38 default gates PASS, только AUTH00 INDEX FAIL.
Приложенный auth00(9).log не указывает на смысловой drift: оба actualSHA точно
равны CRLF-вариантам chromium.cjs/host_renderer.cjs, expectedSHA — исходнымLF.
Упущение поставки: AUTH00 source_digest нормализовал .js/.mjs, но не .cjs.
Добавлен только известный текстовый suffix .cjs. Бинарный hash/все guards,
строгий INDEX/source parity и проверка смыслового drift остаются прежними.
TDD: два новых inventory/реальных Git INDEX теста RED на старом collector,
GREEN с fix в обоих направлениях LF↔CRLF; content mutation FAIL, INDEX неизменен.
Роуты/семантика288API/292bindings/678inventory entries прежние; обновлён только
fingerprints двух изменённых AUTH00 test modules; коллектор закреплён полным
PGV source fence. Нового runtime/DDL/образов для patch нет.
Подсказка auth25/files.txt не является манифестом текущей PGV-поставки: перед
повтором auth00 явно подготовить INDEX по исходному PGV manifest и отдельному
crlf_fix/files.txt. Никакого auto-staging/commit/push. Отдельный patch ZIP,
журнал и протоколы полного AUTH00/PGV CI procedure — download и crlf_fix/.

Финал CJS fix: pgv-png-overflow/pgv1314cert/auth00 PASS наNode22.23.5;
полный PGV CI procedure с исходным exact168/367 catalog, fonts18, CP1252,
288API/292bindings, typecheck и обе Next builds PASS. Реальный full-repository
INDEX с точными двумя CRLF-хешами лога тимлида PASS после fix. Inventory entries
и policies совпадают прежней поставке; hash delta в AUTH00 карте — только два
изменённых AUTH00 test modules.
Поставляется дополнительный patch поверх исходного PNG ZIP; старые evidence
сохранены, новые raw source-bound evidence упакованы отдельно.
