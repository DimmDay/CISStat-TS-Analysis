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

### Task ID: PGV-PNG-OVERFLOW / AUTH00 Windows CJS parity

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

---

## Task ID: PGV frozen Recharts viewport, база8675abc (30.11.2026)

VM release bundle /opt/cisstat/releases/pgv-png-overflow-8675abc-20261130T093111Z,
release490805cdd38d: candidate/recreate/live UDS PASS, 0038 ready unchanged,
external API/web200, worker credentials present/ready. Старый Nov30hold уже
terminal. UI реальный V01 job djob-ad4e0d48974d423a9a6287adc28129b3 failed,
worker failed; явный413 page2400×1500/content2400×1860. Final certification нет.

Без данных/секретов VM metadata: SVG926×354, width:100%;height:100%, Recharts,
section height null, title36/subtitle95, warnings0. Native Chromium на исходной
8675 с синтетическим рядом и ТОЧНЫМ форматом root SVG получил ровно1860;
реальный SVG box2114.5625×808.359375 вместо926×354. Предыдущие tiny plain SVG
регрессии не покрывали процентный Recharts CSS — упущение предыдущей поставки.
Дополнительно доказано: stroke var(--chart-blue) без экранной темы был none.

Исправление: embedding viewport из уже зафиксированных finite positive numeric
root width/height; исходный XML/viewBox/paths/text не переписываются, artifact
не меняется, масштаба под страницу/обрезки/уменьшения шрифтов нет. В embedding
подключена существующая light chart-variable map, scientific var strokes теперь
видимы. Нет root numeric pair — размер не фабрикуется, прежний fallback/guard.
Строгий overflow остаётся: responsive4000×354 и926×3000 честно не помещаются.
TDD Jest/Chromium RED, затем GREEN: исходный926×354 печатается как926×354 на
полной1500page, stroke RGB37/99/235, исходныеpaths/viewBox/шрифтыheader/footer
сохранены. Native PG/AUTH13 тесты теперь передают responsive CSS-var SVG;
проверяется blue ink в реально скачанном PNG и очередной export/settle/rollback.

Existing default pgv-png-overflow и native gate расширены; CI уже вызывает их.
Новых HTTP/page/DTO/schema/worker/quota изменений нет; AUTH00 fingerprint/review
обновлён для нового чистого SVG helper и .cjs oracle. Полные gates/routes/builds,
source fence, exact PGV catalogs и task-only ZIP фиксируются в viewport delivery.
VM инструкции docs/pgv_png_viewport_vm.md: новый coherent3image bundle, исходные
frozen результаты можно повторно экспортировать. No commit/push/VM secrets.

Уточнение проверки окружения: исходный full local39 прогон обнаружил ссылку
node_modules на соседний checkout и остановил PGV1314 workspace_dependencies.
Сообщение об успехе PGV до просмотра этого отчёта было преждевременным. Guard
сохранён; для чистого delivery8675abc+overlay выполнен отдельный npm ci и заново
полный PGV CI procedure. Исходный FAIL не переписывается, финальные результаты
и raw source-bound evidence приводятся в viewport delivery.json/protocols.

Финал viewport fix:38 default gates прошли в первом полном прогоне, PGV1314
отказал только на workspace symlink; после собственного npm ci на clean exact
8675abc+task overlay полный PGV CI procedure PASS (192.9s):168pytest/367Jest/
fonts18/CP1252/routes/inventory/typecheck/renderer+обе Next builds/source fence/
evidence validation. Все39 default gates имеют успешный final result; исходный
FAIL сохранён отдельно. Общий Jest3050 PASS/3052 total,2 прежних optional skipped.
Native PG22 PASS; strict native gate PASS (existing6+responsive3 Chromium cases
и4 PG cases). Native RED ровно1860, GREEN1500; XML/viewBox/paths и исходный
viewport926×354 сохранены, CSS-var stroke видим. Exact route semantics288API/
292bindings/678 entries, new routes0. Task-only ZIP поверх8675abc, исходный
Git INDEX/HEAD/refs сохранены, commit/push не выполнялись. Проверка конкретного
пользовательского PNG после новой VM поставки остаётся обязательной; полной
PGV13/14 certification и production deployment этого fix пока нет.

---

## Task ID: SVIS-PLAN - источник научной визуализации → frozen результат → PNG (30.11.2026)

База main@d5462c8413a1beb6e5757c5c3a2d53ca75872c95. По поручению тимлида
исследован контур до печати: корректность самого экранного графика/таблицы,
его метаданных и представления, затем фиксация и перенос в PNG. Реализация
улучшений в этой задаче не запрашивалась и не выполнялась.

Подготовлен корневой upgrade_science_visual.md: 17 находок/рисков с различением
CODE/синтетической пробы/PNG и 17 задач SVIS-00…15 + SVIS-CERT, зависимости,
точки изменения, RED→GREEN критерии и приёмки SOURCE/FREEZE/PRINT. Охват
проверен по реестру:92 sites,68 ordinary V01 export,16 static demo и8 passport
sites; subviews/mixed требуют дальнейшей scene-by-scene baseline в SVIS-00.

Ключевые подтверждения: у линейного экрана нет постоянных axes labels/legend;
ISO XAxis использует default category Recharts2.15.4; Legend — HTML вне SVG.
Фактические исходники закреплённой Recharts версии проверены через GitHub.
Snapshot axes не используются SSR, chart spec получает пустые axes/legend.
Синтетические прямые вызовы текущих Python functions подтверждают: NaN/NaT
удаляются без gap markers и с original_count после очистки; дубли дат остаются
одним списком; bridge допускает3headers/4cells и не переносит axes в chart
content. Это не browser/native/production сертификация всех визуализаций.

План: доверенные dataset/source/units/counts → временная и panel семантика →
общие экранные presenters → SOURCE pilot Upload → точный result-bound freeze
и shared print presenter → A4 portrait35–40%plot height → остальной охват.
Старые frozen bytes, AUTH13 proof/uncertain holds, учёт ресурсов, ACL и sandbox
сохраняются. Новые методы/научные пересчёты ради экспорта не предусматриваются.

Runtime/routes/DDL/images не менялись. Strict AUTH00 HEAD-parity PASS:
608 discovery surfaces, full inventory/source parity. Actual ASGI check_routes
попытка остановилась на отсутствующем statsmodels при импорте main, PASS ей
не приписан; baseline inventory678/API288/bindings292. Полные tests/builds/VM
для документационного плана не запускались. Ссылки/структура плана проверены.
Task-only ZIP содержит только upgrade_science_visual.md и этот worklog13.md;
отдельный план доступен в download/. Commit/push/VM secrets не выполнялись.

---

## Task ID: SVIS-PLAN-REV1 — общий колонтитул и скачивание каждого паспорта (30.11.2026)

По прямому указанию тимлида получена точная база
3f9e1c5e8a86ea0b6116a551c0a15b6199e1530e, подтверждена GitHub connector.
Для сохранения предыдущего рабочего дерева создан отдельный detached checkout;
его HEAD не менялся. Между d5462c8 и3f9e1c5 runtime прежний, изменения docs/image.
AGENTS изучен. Задача — корректировка плана, runtime не реализуется.

upgrade_science_visual.md дополнен дословным текстом верхнего колонтитула,
его обязательностью для каждого самостоятельного научного шаблона и каждой
физической страницы V01/P01/P02, включая продолжения/gaps. Он должен работать
при headerMode=none у паспортов, резервироваться до пагинации, иметь общий
канонический источник и versioned identity. Старые frozen bytes не меняются.

Углублённо исследованы четыре DatasetPassportPanel, отдельный panel workflow,
PassportDocumentsPanel/PrintDocumentsPanel, history/comparison/builders,
wire/pageSet/format publication и metadata projection. Зафиксировано:
существует путь Документы→Паспорта свойств→single/set/compare→PNG-job→ready
PNG либо ZIP страниц +JSON. На остановках прямого скачивания паспорта и
сравнения нет; UI не передаёт profileId, default figure-landscape. Set UI
требует checkpoint, хотя API поддерживает явные refs. Отдельное подтверждение
reused snapshot необходимо сохранить без фабрикации нового паспорта.
Metadata после reload требует отдельного контроля: sidecar и main-job listing
собираются разными путями. Это не заявление о выполненном live скачивании.

Добавлены §5.4/5.5, находкиF18…F22 и отдельная задачаSVIS-16 с полной
SOURCE/FREEZE/PRINT приёмкой каждого паспорта/сравнения, включая panel/history/
reused, A4portrait, все группы/дельты, PNG/ZIP/JSON и колонтитул. Ранее паспортная
регрессия заменена явной вертикалью. Всего18задач,22находки; старыеID сохранены.
PDF/DOCX/CSV дляP01/P02 не обещаются: PRINT_RENDITION_FORMATS={'png'},
ZIP/JSON формирует pipeline, одиночный паспорт может занять несколько страниц.

Прямые synthetic pure builders→wire:21PASS (15single=5stages×3profiles,
3set,3compare); контент переносится, input immutable, profile identity разная,
page_set=true. Это не HTTP/DB/Chromium/VM proof. Strict AUTH00 HEAD-parity PASS:
608discovery surfaces и full inventory/source parity. Actual ASGI check_routes
повторно BLOCKED отсутствующим statsmodels при импорте main; PASS не заявлен.
Registry292bindings перечитан; runtime/routes/DDL/images прежние. Сборки и
полные тесты не нужны для этой документной корректировки и не запускались.

Проверены точность колонтитула,18ID задач/22ID находок, сохранение17 прежних
findings, ссылки и diff whitespace. Task-only ZIP включает только план и этот
worklog13.md; отдельные файлы доступны в download/svis_revision_3f9e1c5/.
Commit/push/VM mutations/извлечение секретов не выполнялись.

---

## Task ID: SVIS-01 — Контракт научного представления и правила оформления (30.11.2026)

База main@7d027f3c (SVIS-PLAN-REV1). Синхронизация по прямому указанию
тимлида; AGENTS.md соблюдён: TDD RED→GREEN, AUTH-00, сборка, task-only ZIP,
worklog, без commit/push и без извлечения VM секретов. Изучены
upgrade_science_visual.md (полностью), действующая PGV-спецификация, контур
PGV (visual_producers/visual_exports/print_render_payload/print_schema,
registry TS+JSON, rendererCore, local_gates), хвост worklog13.

Реализован контракт pgv.scientific_presentation/1 по паттерну PGV-00/01:
канон TS packages/ui/print/scientificPresentation.ts (34 кода SP_V001…034,
валидатор, legacy-readers), JSON twin config/scientific_presentation.json
(генератор scripts/svis01/export_contract.ts), Python-зеркало
apps/api/scientific_presentation.py (чистый stdlib), общий корпус фикстур
tests/fixtures/scientific_presentation (4 валидных, 27 malformed, 2 legacy,
manifest expected.json). Обязательность по kind, строгий XOR «значение/
причина» для единиц/времени/identity с закрытым набором причин, лестница
counts, canonical IDs, панель-факты, monotone требует пояснения, точный
колонтитул platform_notice/1 (267 символов, извлечён программно из §5.4 и
сверен byte-exact во всех источниках). Malformed единицы/подписи/количества/
шкалы отвергаются точными кодами; legacy v1 читается явно (mapped/unresolved)
без фабрикации series/axes/legend/датасета/колонтитула задним числом;
subject=result_slice снимает смешение digest'а результата и датасета (F17).
SVIS-00 не выполнен: per-kind обязательность подвидов остаётся открытой и
уточняется совместимо (ADR §5).

TDD: Python RED (отсутствующий модуль) → 29 PASS; Jest RED → 47 PASS; общие
фикстуры дают идентичные наборы кодов в обоих рантаймах. typecheck:all PASS.
Обновлены PGV-спецификация (§6.1 без противоречия §4.1/§7), ADR
docs/svis01_contract_adr.md, scripts/local_gates.py/.md: новый default gate
svis-contract (unittest + Jest) + .github/workflows/svis_contract.yml
(Ubuntu/Windows), гейт локально PASS.

Роуты не затронуты: фактический ASGI check_routes PASS (actual288 =
inventory288, bindings292, entries678, added/missing пусты — впервые в этой
среде, после установки apps/api/requirements.txt), inventory.py --check PASS,
unittest auth00 63/63, pgv01 35/35, pgv10 46/46 (после средовой установки
зависимостей; прежние ошибки — отсутствующие pywt/pandera в песочнице, не
дельта). AUTH-00: новые surfaces отсутствуют; обновлены только fingerprints
и reviewed_sources (+4: контракт TS/JSON/генератор, workflow);
policy_review.json правлен точечной дельтой (+4 строки, формат indent=1
сохранён). Регрессии printSchema/registry coverage/backendPayload 69/69 PASS.

Runtime/wire/DDL/образы VM не меняются: контракт не импортируется
действующими runtime-путями, пересборка образов для этой задачи не требуется.
Первая реализационная поставка плана (SVIS-00+01) частично закрыта: 01 готов,
00 остаётся обязательным знаменателем. Task-only ZIP по
scripts/svis01/files.txt выложен в download/; commit/push/VM secrets — не
выполнялись.

### Task ID: SVIS-01 / hotfix1 — три FAIL local_gates у тимлида (30.11.2026)

Прогон scripts/local_gates.py после git add на Windows-машине тимлида:
FAIL svis-contract (0.2s), pgv1314cert (57.9s), jest (151.3s); auth00 и
остальные 36 гейтов PASS. Воспроизведено на чистом exact 7d027f3 + исходный
ZIP overlay в песочнице. Две независимые ошибки первой поставки, Runtime/
роуты/DDL/образы прежние.

Причина 1 — поставка: фикстура invalid_unsafe_source_description.json
(SP_V023_SOURCE_DESCRIPTION_UNSAFE) отсутствовала в ZIP и files.txt, хотя
expected.json её объявляет. Python-тест: FileNotFoundError по фикстуре +
assert манифеста; Jest-тест "manifest covers every fixture file" падал тем же
расхождением (declared 32 против файлов 31); в pgv1314cert это уронило
print_jest на 57.9s. Исправлено: фикстура восстановлена генератором
детерминированно (32 прежние фикстуры побайтно не изменились), files.txt
дополнен (50 строк, манифест самореферентен: files.txt и delivery.json в
списке).

Причина 2 — каталог: scripts/pgv1314cert/jest-cases.json не был дополнен
новыми SVIS-01 кейсами. При восстановленной фикстуре все 10 проверок
pgv1314cert прошли, но строгая evidence_validation поймала расхождение
(expected=367, observed=414, missing=0, unexpected=47 — все 47 из
scientificPresentation.test.ts). Каталог перегенерирован строго из observed
jest.json зелёного print_jest: прежние 367 — точное подмножество, потерь и
переименований нет. Fingerprint jest-cases.json в inventory.json обновлён
(LF-нормализация, sha256), policy_review.json не менялся (файл уже
reviewed). inventory.py --check PASS: 678 entries, counts прежние.

Ревалидация на Node22.23.5 (совпадает с машиной тимлида): svis-contract PASS
(29 unittest OK); полный jest test:ci PASS — 286 suites, 3097 tests,
2 прежних optional skipped, failures 0; полный pgv1314cert PASS — все 10
проверок (workspace_dependencies, renderer_build, pytest, print_jest 414,
typography 18, windows_parity, routes, inventory, typecheck, web_builds) и
evidence_validation; task_certification PGV-13/14 остаются false по
определению локальных прогонов. Повторный полный ZIP (50 файлов ровно по
files.txt) заменяет прежний; commit/push/VM secrets не выполнялись.

---

## Task ID: SVIS-00 — Инвентарь научных сцен и корпус приёмки (01.12.2026)

База main@1c09b5d (SVIS-01/hotfix1). Синхронизация по прямому указанию
тимлида; отдельный checkout не потребовался — работа ведётся в рабочем
дереве клона, основной INDEX/HEAD/refs не изменялись, commit/push и
извлечение VM секретов не выполнялись. AGENTS.md соблюдён: проектирование →
точки изменения → риски → TDD RED→GREEN → AUTH-00 → сборки → task-only ZIP →
worklog13.

Реализован знаменатель приёмки pgv.scientific_scene_inventory/1: канон TS
packages/ui/lib/scientificScenes.ts (самодостаточен без импортов, как
scientificPresentation.ts; реестр VISUAL_SITE_REGISTRY передаётся параметром,
view-сцены выводятся 1:1), JSON twin config/scientific_scenes.json
(генератор scripts/svis00/export_inventory.ts, версия sv00-e112bfd40f487968,
FNV-1a/64 ядра — тот же канон, что у реестра PGV-16), Python-зеркало
apps/api/scientific_scenes.py (чистый stdlib) и общий корпус мутаций
tests/fixtures/scientific_scenes (26 фикстур + expected.json, генератор
scripts/svis00/make_mutation_fixtures.py; фикстуры — патчи подлинного twin
добросовестного упаковщика: счётчики/версия пересчитываются после мутаций,
исключения — сами счётчики и версия).

Состав знаменателя: 93 сцены (92 сайта реестра 1:1 + подвид
upload.overview.preview#full «Весь датасет»), 86 секций на всех 16
mixed-сайтах (состав сверен с фактическими компонентами), state-оси
(panel_display normal/expanded ×30 ExpandableChartPanel; display
acf/pacf/table; max_lags; components декомпозиции; overview_tab;
panel_section/entities_visible/panel_contour), print_sections с
переопределениями ih_conditional/passport_record/passport_comparison.
Честные статусы: демо-сцены FREEZE/PRINT not_applicable с причиной (экспорт
демо запрещён до отдельного решения), паспортные сайты FREEZE not_applicable
(durable-слой снимков/checkpoints), PRINT pending через SVIS-16; 68 V01 —
все ступени pending. Каталог §8 sc01…sc23 с обязательным покрытием
(corpus/scene/passport_matrix/future_task), корпус 14 именованных датасетов
(existing_generator/existing_fixture/recipe; recipe без materialized),
паспортная матрица §5.5 из 18 строк pm-01…pm-18 (single×5 стадий с
panel_entry, set checkpoint/явные refs, compare checkpoint/два
refs/историческая пара, reused, unchanged tri-state, partial gaps, metadata
после reload (F21), профиль, D02≠P01). sceneClosureStatus: 111 записей
приёмки (93+18), pending блокирует full_closure_allowed. Registry coverage
PGV-00/16 не выдаётся за проверку научного качества — зафиксировано в §6.2.

TDD: RED на отсутствующих модулях сохранён в
scripts/svis00/protocols/red_evidence.txt (Python ModuleNotFoundError,
Jest TS2307), затем GREEN: unittest tests.unit.test_svis00_scenes 27 PASS,
Jest packages/ui/lib/scientificScenes.test.ts 25 PASS. 26 кодов
SC_V001…SC_V026 отвергают корпус мутаций идентично в обоих рантаймах;
DoD-сценарий выполнен: append сцены с несуществующим view_id отвергается
(SC_V004), удалённая сцена вскрывает незакрытый сайт реестра (SC_V005),
знаменатель не расширяется молча. Фикс-след TDD-цикла: regex matrix_id
допускает дефисы (pm-XX-…-…), экспортируемый фильтр исключает subview,
счётчик не растёт на невалидном статусе (SC_V006 без KeyError/NaN), append
резолвит полный путь, EXPANDABLE-ось добавляется 30 view без дублей осей.

Роуты не затронуты: фактический ASGI check_routes PASS (actual288 =
inventory288, bindings292, entries678, added/missing пусты; после установки
apps/api/requirements.txt в среде — прежняя средовая граница, не дельта).
AUTH-00: новых discovery-surfaces нет; reviewed_sources +9 (инвентарь TS/Jest,
twin, зеркало, генераторы, unittest, workflow, ADR), fingerprints обновлены
inventory.py --write, --check PASS, unittest auth00 63/63. Новый default gate
svis-scenes (unittest + Jest) зарегистрирован перед svis-contract, docstring/
local_gates.md обновлены, .github/workflows/svis_scenes.yml (Ubuntu/Windows).
Гейт локально PASS (4.2s). Смежные регрессии: svis-contract PASS, pgv16
coverage_gate PASS + test_pgv16_coverage_gate OK, Jest printSchema/registry
coverage/scientificPresentation/backendPayload 116 PASS, pytest pgv01+pgv10
81 PASS, npm run typecheck:all PASS. Twin побайтно детерминирован
(повторная генерация — тот же SHA256). Каталоги pgv1314cert не затронуты:
новый Jest-файл вне выборки print_jest, новый unittest вне pytest SELECTION.

Runtime/wire/DDL/образы VM не меняются: инвентарь не импортируется
действующими runtime-путями (модуль вне barrel index.ts), пересборка образов
не требуется. Находки SVIS-00 зафиксированы в notes сцен без правки реестра:
navigator.upload.passport.groups фактически html_cards-only,
preprocessing.regularity.gap_map — обе секции recharts_svg, notes «Bar×3»
(eda.stationarity.tests, eda.validation_strategy.windows) и KS
(eda.distribution.tests) расходятся с фактическим составом; решение о правке
реестра — за SVIS-04/10 при переносе presenters. Все статусы приёмки остаются
pending — эта поставка строит знаменатель и критерии, не приёмки; полное
закрытие — SVIS-CERT. Спецификация дополнена §6.2; ADR
docs/svis00_scenes_adr.md. Task-only ZIP по scripts/svis00/files.txt выложен
в download/; commit/push/VM secrets не выполнялись.

---

## Task ID: SVIS-02 — Происхождение датасета, единицы и lifecycle метаданных (01.12.2026)

База main@996b9e8 (SVIS-00). Синхронизация по прямому указанию тимлида;
работа в рабочем дереве клона в detached checkout 996b9e8, основной
INDEX/HEAD/refs не изменялись, commit/push и извлечение VM секретов не
выполнялись. AGENTS.md соблюдён: проектирование → точки изменения → риски
→ TDD RED→GREEN → AUTH-00/роуты → регрессии/сборки → task-only ZIP →
worklog13.

Реализован доверенный метаданные-слой pgv.scientific_dataset_meta/1
(SVIS-02, §5.1 «Датасет и происхождение»/«Единицы»): модуль
apps/api/scientific_dataset_meta.py (чистый stdlib) — normalize_source_kind
(закрытый набор file/db/demo, "" — честное legacy-неизвестно),
is_safe_source_description (паритет SP_V023 зеркала SVIS-01 + SVIS-02-
расширение: простой SQL и user/login-паттерны), safe_source_description
(канонические безопасные описания; имя файла не выдаётся за
экономический/организационный первоисточник), build_dataset_block (блок
`dataset` контракта SVIS-01 с XOR-полями; demo → synthetic=true как
платформенный факт, file/db → synthetic_reason not_declared, legacy →
legacy_unknown; небезопасное описание останавливает сборку блока),
dataset_identity_block/identity_mismatches (канонический снимок
{dataset_id, name, source_kind, fingerprint, data_revision, data_digest}),
resolve_restore_source_kind (мета файлового слоя: upload→file,
builtin_demo→demo), доверенный слой описаний колонок (set/get_column_meta,
column_meta_block, column_units, reset_column_meta: authority=analyst,
монотонная версия, CAS по expected_version — ColumnMetadataConflict при
расхождении, UnknownColumnError вне датафрейма; единицы НЕ выводятся из
значений — слой значения колонок не читает), provenance-чтение
(derived_provenance) и явная декларация единиц после преобразования
(record_derived_units_after + normalize_units_after: XOR
{value}|{reason}, причины — SP_UNIT_REASON_TOKENS).

Интеграция: DatasetInfo + source_kind/source_description (аддитивные
дефолты — старые Redis/JSON-документы читаются; HTTP-схемы не меняются —
DatasetSummaryOut сериализует явный список полей); точки регистрации:
upload_common.register_uploaded_dataframe (параметр source_kind; handle_upload
→ file, routers/upload_db.py → db; описание — каноническое безопасное),
routers/session.py::load_demo_dataset → demo, routers/progress.py restore —
из меты файлового слоя (db-restore не фабрикуется: БД-источники без файла
не имеют restore-сценария §5.3). SessionStore: поле column_metadata
(персистируется session_to_dict/from_dict с backcompat-чтением — урок F1;
set_dataset сбрасывает слой — новый датасет = новая вселенная метаданных).
column_origin.register_derived_columns — аддитивные опциональные
source_columns/method/units_after (21 существующая точка вызова без
изменений; ленивая валидация units_after без цикла модулей); правило
«история не наследует безусловно свойства текущего датасета»: units_after
не копируется из слоя описаний/свойств датасета, отсутствующее — честное
not_declared; legacy-записи {stage, source, created_at} читаются без ломки.
Freeze-цепочка (DoD «совпадение dataset identity через source→freeze→print»):
SavedVisualResponse.dataset_identity — снимок момента ответа
(best-effort, сбой → None без заглушек); freeze_saved_visual переносит
известные значения в refs durable-артефакта (dataset_fingerprint/
dataset_source_kind) через аддитивный параметр extra_refs в
freeze_visual_from_response/freeze_visual_result; payload VisualResult/1
НЕ расширяется (wire v1 заморожен SVIS-01), идемпотентность producer_key
сохранена, существующие артефакты не переписываются (§8), legacy-записи
кэша без снимка — отсутствие ключей, не фабрикация. Print-легка DoD
обеспечена общим result_ref frozen-артефакта; явное включение блока в
печатные payload'ы — SVIS-09/10.

TDD: RED на отсутствующем модуле и сигнатуре без source_kind сохранён в
scripts/svis02/protocols/red_evidence.txt/red_evidence_full.txt (50 тестов:
42 error + 1 failure + 4 skipped паритет-фикстур), затем GREEN:
unittest tests.unit.test_svis02_dataset_meta 50 PASS (плюс 4 паритет-теста
фикстур из skip), Jest packages/ui/lib/scientificDatasetMeta.test.ts 10
PASS. Паритет-корпус tests/fixtures/scientific_dataset_meta (генератор
scripts/svis02/make_fixtures.py, валидация Python-зеркалом до записи):
4 валидных презентации (file/db/demo/legacy — блоки `dataset`, построенные
слоем) + 4 мутации (DSN в описании → SP_V023, выдуманный source_type →
SP_V024, отсутствие блока → SP_V025, противоречивая синтетика → SP_V034),
одинаковые коды в обоих рантаймах (Python-зеркало SVIS-01 и TS-канон).

Роуты не затронуты: фактический ASGI check_routes PASS (actual288 =
inventory288, bindings292, entries678, added/missing пусты; сигнатуры
HTTP-обработчиков не менялись, средовая установка apps/api/requirements.txt
в среде — прежняя граница, не дельта). AUTH-00: новых discovery-surfaces
нет; reviewed_sources +5 (Jest-корпус, генератор фикстур, unittest,
workflow, ADR), fingerprints обновлены inventory.py --write, --check PASS,
unittest auth00 63/63. Новый default gate svis-dataset-meta
(unittest + Jest) зарегистрирован после svis-scenes,
.github/workflows/svis_dataset_meta.yml (Ubuntu/Windows; pip install
requirements.txt + apps/api/requirements.txt — тесты сессии импортируют
pandas/fastapi), docstring/local_gates.md обновлены. Гейт локально PASS
(4.6s). Смежные регрессии: svis-contract+svis-scenes PASS, pytest
test_session_store/test_upload/test_dataset_derived_columns(+_delete) 134
PASS, test_pgv02+test_pgv03 140 PASS, test_pgv04/12/13+doclog1+auth09 183
PASS, test_progress_audit_1a/5b/7a 75 PASS, 6a/6b/6c PASS, pgv01 print
schema 35 PASS, pgv16 coverage_gate PASS + unittest 14 OK, Jest
printSchema+registry coverage+backendPayload 59 PASS, unittest SVIS
00+01+02+auth00 146 OK, npm run typecheck:all PASS. test_doclog_pdf_full_
upload_e2e::test_health_ops_reports_render_environment падает идентично на
чистой базе 996b9e8 (среда без render-runtime песочницы) — не дельта
задачи. Каталоги pgv1314cert не затронуты: новый Jest вне выборки
print_jest (414-файловый явный список), новый unittest вне pytest
SELECTION.

Runtime-wire v1/маршруты/DDL/образы VM не меняются: аддитивные поля сессии
schemaless (Redis/JSON, refs JSONB), HTTP-схемы фиксированы явными
списками полей, пересборка образов не требуется. Совместимость: старые
документы читаются (дефолты DatasetInfo, backcompat column_metadata),
rolling back-deploy — штатный механизм Task 143 (warning + честный сброс
сессии). Существующие миграции immutable. Ограничения: UI-поверхность
ручного описания и HTTP-поле — SVIS-05; потребление блока/слоя producers —
SVIS-04/05+; полное сквозное restore-приемка — SVIS-13. Спецификация
дополнена §6.3; ADR docs/svis02_dataset_meta_adr.md. Task-only ZIP по
scripts/svis02/files.txt выложен в download/; commit/push/VM secrets не
выполнялись.

---

## Task ID: SVIS-03 — Правильная временная геометрия, пропуски и панель (01.12.2026)

База main@728cd2c (SVIS-02). Синхронизация по прямому указанию тимлида;
работа в рабочем дереве клона, основной INDEX/HEAD/refs не изменялись,
commit/push и извлечение VM секретов не выполнялись. AGENTS.md соблюдён:
проектирование → точки изменения → риски → TDD RED→GREEN → AUTH-00/роуты
→ регрессии/сборки → task-only ZIP → worklog13.

Точки изменения по плану §6 (chart_data, response DTO, session routes,
экранные time-series компоненты). Реализована честная временная геометрия
`build_timeseries_points` (apps/api/chart_data.py, прежние ключи ответа
сохранены): числовая временная ось — каждая точка несёт `t` (epoch-ms
UTC; наивные даты = UTC, tz-aware → tz_convert) при прежнем ISO `x`;
лестница наблюдений `input_count → valid_count → displayed_count` с
раздельными причинами исключений (bad_date/missing_value/non_finite —
сумма сходится с input; проба A RED→GREEN); честный `time_kind`
(year_only/date_only/datetime/tz_aware/unknown — по фактическому
паттерну валидных дат); разрывы по ЯВНОМУ правилу «интервал > 1.5 ×
медианный интервал» (константы GAP_RATIO_THRESHOLD/MIN_INTERVALS_FOR_GAP,
`gap_rule`/`median_interval_days` сообщаются; при < 2 интервалов и при
дублях дат разрывы НЕ объявляются — честное отсутствие утверждения);
`points` содержат ТОЛЬКО подлинные наблюдения — null-маркеры разрывов
живут в отрисовке, frozen visual_result получает чистые данные; дубли
дат/панель (проба B RED→GREEN): `duplicate_date_count`/
`duplicate_row_count` и `render_mode line|scatter` — при дублях точки
без соединения, среднее НЕ вычисляется, разные сущности не соединяются;
LTTB дополнительно сохраняет границы gap (как min/max/IQR), честные
`lttb_kept_count`/`forced_extra_count`; сортировка стабильная mergesort.

DTO аддитивен (schemas.py): `TimeSeriesPoint.t`, новый `TimeSeriesGap`,
16 новых полей TimeSeriesResponse с Field-описаниями; routers/session.py
прокидывает поля — путь/метод/параметры/статусы ошибок прежние.
Экранный компонент TimeSeriesLineChart.tsx: `XAxis type="number"` по `t`
с детерминированными UTC-тиками (`computeUtcTicks` — лестница шагов,
`formatUtcAxisLabel` — без toLocaleDateString/TZ-зависимости; fallback
`parseIsoAsUtcMs` для старых данных трактует ISO без суффикса как UTC
ЯВНО), разрыв линии на gaps (`buildPlotData` + connectNulls=false),
scatter-режим при дублях (точки без соединяющего stroke), честный бейдж
`describeCounts` (показано/валидные/исходные, исключения по причинам,
разрывы с правилом, дубли с честной формулировкой «агрегация и выбор
сущности не выполнялись», единицы времени). Бейдж приведён к формату
«Показано X из Y точек» — как у существующего «Распределения».

### TDD
RED сохранён: scripts/svis03/protocols/red_evidence.txt (ImportError
GAP_RATIO_THRESHOLD, unit) и red_evidence_api.txt (6 KeyError аддитивных
полей; 2 контрактных инварианта моста проходят как не-RED). GREEN:
unittest tests.unit.test_svis03_temporal_geometry 39/39 (пробы A/B,
counts-сходимость, time_kind, tz-aware epoch, gaps — включая
missing-year 731 день и честный отказ при 1 интервале, LTTB-границы
gap, первая/последняя точки, стабильность сортировки, типы payload);
tests.api.test_svis03_timeseries_api 8/8 (аддитивные поля HTTP, scatter
через HTTP, gaps через HTTP, прежние 404/422 семантики, year_only,
адаптер _timeseries_data потребляет новый payload, freeze-мост 200);
Jest TimeSeriesLineChart.test.tsx 11/11 — включая DoD-пробу x-spacing:
неравные интервалы 1:8:10 дней дают пропорциональные пиксельные
расстояния, измеренные по фактическому DOM-пути кривой (monotone
Безье-сегменты) при явных размерах в jsdom; разрыв кривой ≥ 2
подпутями; scatter — dots 4/4 без stroke; детерминизм UTC-тиков и
форматтера; честные тексты бейджа. Честная граница: реальный Chromium
в песочнице недоступен (ProcessSingleton EPERM) — x-spacing доказан
реальным рендером Recharts в jsdom, пиксельные приёмки остаются за
VM/native гейтами.

### Роуты не затронуты
Фактический ASGI check_routes PASS: actual 288 = inventory 288,
bindings 292, entries 678, added/missing пусты. AUTH-00: новых
discovery-surfaces нет; fingerprints обновлены inventory.py --write;
policy_review.json — точечная дельта +5 reviewed_sources (ADR, workflow,
unittest unit/API, Jest-корпус), формат сохранён; unittest auth00
63/63; inventory --check PASS, counts прежние.

Гейты: новый default svis-temporal (unittest unit+API + Jest) после
svis-dataset-meta, зеркальный CI .github/workflows/svis_temporal.yml
(Ubuntu/Windows; pip requirements + npm ci), docstring/local_gates.md
обновлены. Гейт локально PASS. Смежные регрессии:
test_chart_timeseries_decomposition + test_svis03 47/47 unittest;
pytest test_timeseries_decomposition + test_pgv03_producer_adapters
90 PASS; test_pgv10/11/12_visual_exports 120 PASS;
test_auth09_visual_export + test_upload 7 PASS; npm run typecheck:all
PASS (после честного фикса типа Tooltip formatter под ValueType
Recharts). Полный Jest: сериальный прогон (maxWorkers=1) — 3140
тестов, 3138 PASS + 2 предсуществующих optional skipped, реальных
failure 0; в песочнице ограниченной памяти каждый из трёх полных
прогонов терял один случайный сьют на OOM-SIGKILL воркера (прогон 1:
NavigatorValidationRanges + preprocessing-missing-manual-toggle +
upload-panel-chart-refresh; прогон 2: три других; сериальный:
EdaIhOverview) — ВСЕ затронутые сьюты индивидуально GREEN
(33+33+49+5+10 тестов), что согласуется с примечанием local_gates
«на 4 ГБ RAM OOM-killer убивает воркера; CI-раннеры 16 ГБ не
страдают». upload-panel-chart-refresh(.cert-oracles) получили честное
обновление 8 ассертов на новый формат бейджа без ослабления
инварианта (счётчик точек после ре-фетча). Каталоги pgv1314cert не
затронуты: новый Jest-файл вне print_jest-выборки
(packages/ui/print + apps/print-renderer/src), новые unittest вне
pytest SELECTION.

Runtime-wire v1/маршруты/DDL/миграции не меняются: ответ аддитивен,
старые клиенты читают прежние поля; producer-адаптер upload.chart.series
переносит points как раньше (валидатор visual_result проверяет только
envelope); существующие frozen-артефакты не переписываются. Спецификация
дополнена §6.4; ADR docs/svis03_temporal_geometry_adr.md. Task-only ZIP
по scripts/svis03/files.txt выложен в download/; пересборка образов VM
для этой задачи не требуется; commit/push/VM secrets не выполнялись.

---

## Task ID: SVIS-04 — Общие экранные primitives для научных представлений (01.12.2026)

База main@6cb9773 (SVIS-03). Синхронизация по прямому указанию тимлида;
работа в рабочем дереве клона, основной INDEX/HEAD/refs не изменялись,
commit/push и извлечение VM секретов не выполнялись. AGENTS.md соблюдён:
проектирование → точки изменения → риски → TDD RED→GREEN → AUTH-00/роуты
→ регрессии/сборки → task-only ZIP → worklog13.

Реализованы общие экранные primitives (§5.2/§5.4/§6 SVIS-04) без
миграции 92 сайтов — DoD «это ещё не миграция всех 92 сайтов» соблюдён,
действующие runtime-пути не затронуты. Чистый presenter-слой
pgv.scientific_presenters/1 (packages/ui/lib/scientificPresenters.ts):
XOR-честные единицы с человекочитаемыми подписями закрытого набора причин
SVIS-01; ru-числа (паритет printLayout.formatNumberRu общим корпусом,
precision=null — без сфабрикованного округления); явный UTC
(formatUtcInstant/formatIsoAsUtcMs — канон ISO-без-суффикса-как-UTC из
SVIS-03) и детерминированные лестницы тиков (1/2/5×10^n и канон шагов
SVIS-03); ЕДИНЫЙ набор серий/цветов/штрихов/маркеров
compact/expanded/print — hex ТОЛЬКО из светлой карты chartVars
(fail-fast хелпер), паритет printTheme/chartVars гвардится тестами,
ролевые штрихи actual/forecast/bounds/anomaly, явные hex-цвет/штрих/
маркер серии уважаются, нераспознанные — честный откат к стилю роли;
легенда только из подписанных серий (пустых легенд нет — SP_V011);
лестница counts input→valid→selected→displayed с раздельными причинами
и XOR-пропусками как «неизвестно (причина)» (сэмплинг семантически
паритетен printLayout.describeSampling — общий корпус в тесте);
view-модели chart/table/heatmap/cards — значения producer'а передаются
ОТДЕЛЬНЫМИ аргументами (identity у producers, SVIS-02/09).

Компоненты packages/ui/components/scientific/ без view-specific if-ов:
FigureFrame несёт ДОСЛОВНЫЙ колонтитул platform_notice/1 §5.4 из канона
SVIS-01 (PLATFORM_NOTICE_TEXT не дублируется) над каждым самостоятельным
представлением; FigureSection — секция составной формы БЕЗ колонтитула
(§5.4: составная форма получает один общий блок); caption/coverage/
warnings видимы на экране — Tooltip дополнительный, не единственный
источник смысла; фокус с клавиатурой (tabIndex=0), aria-имя, текстовая
альтернатива (sr-only таблица). ScientificChart: постоянные оси с
единицами, легенда из реальных серий, missing_policy=break рвёт линию
null-маркерами, connect — ТОЛЬКО по явной декларации, renderMode=points
— маркеры без соединяющей линии (stroke="none"), детерминированные
UTC-тики. ScientificTable: column-ID/порядок/заголовки с
единицами/precision/NA, число отдельно от текста (data-value + text),
row identity — th scope="row", честный NA с причиной. ScientificHeatmap:
фиксированный domain, честный зажим со счётчиком, diverging требует
center (середина не фабрикуется), палитры sequential/diverging/
categorical из той же светлой карты, NA — отдельный цвет+штриховой
паттерн (distinct) либо ячейка не рисуется (absent) — отсутствие ≠ ноль,
continuous/discrete легенда. ScientificCards: value_kind/precision,
честные единицы и отсутствие значения. Гейт: новый default
svis-primitives (Jest 62 теста) после svis-temporal + зеркальный CI
.github/workflows/svis_primitives.yml (Ubuntu/Windows), docstring/
local_gates.md обновлены. Заодно честно отремонтирован дрейф docstring
local_gates.py: строка «По умолчанию» не содержала svis-dataset-meta
(упущение SVIS-02); добавлены svis-dataset-meta и svis-primitives.

### TDD
RED сохранён: scripts/svis04/protocols/red_evidence_jest.txt (6 сьютов,
TS2307 отсутствующих модулей). GREEN: scientificPresenters.test.ts
(34) + FigureFrame (9) + ScientificChart (11) + ScientificTable (5) +
ScientificHeatmap (5) + ScientificCards (2) — итого 62/62 PASS
(protocols/green_evidence_jest.txt). Покрыты DoD-пробы: паритет
палитры/чисел/сэмплинга с печатью на общих корпусах; штриховые различия
ролей и рендер по явному hex; разрыв по missing_policy; детерминизм
UTC/тиков; long-label целиком в DOM; узкий экран — меньше тиков при
меньшем target; фокус/aria/альтернатива. Честная граница: реальный
Chromium в песочнице недоступен (ProcessSingleton EPERM) — DOM-пробы в
jsdom с явными размерами (прецедент SVIS-03), пиксельные приёмки —
VM/native гейты. strict:false jest-tsconfig не сужает положительную
ветвь boolean-дискриминанта — тесты отказов читают error явно.

### Роуты не затронуты
Фактический ASGI check_routes PASS: actual 288 = inventory 288,
bindings 292, entries 678, added/missing пусты (после установки
apps/api/requirements.txt в среде — прежняя средовая граница, не дельта).
AUTH-00: новых discovery-surfaces нет; reviewed_sources +14 (12 новых
source-файлов primitives, workflow, ADR), fingerprints обновлены
inventory.py --write, --check PASS (counts прежние), unittest auth00
63/63. Новый Jest вне выборки print_jest pgv1314cert (не
packages/ui/print и не apps/print-renderer/src) — каталоги
сертификации не затронуты; новых Python-тестов нет, pytest SELECTION
без изменений.

Смежные регрессии: svis-contract/svis-scenes/svis-dataset-meta PASS;
svis-temporal — FAIL в первом прогоне с БАЗОВЫМ воспроизведением на
чистой 6cb9773 без оверлея (7 failures): DATABASE_URL песочницы
(file:.../custom.db) парсится psycopg при импорте apps.api.main —
средовой артефакт инфраструктуры, не дельта; с env -u DATABASE_URL
гейт PASS (VM-урок «env -u» применим к песочнице). npm run
typecheck:all PASS; renderer build + обе Next production builds PASS.
Полный Jest сериально (maxWorkers=1) и его итог — ниже в финале
поставки.

Runtime-wire v1/маршруты/DDL/образы VM не меняются: новые модули не
экспортируются barrel'ом packages/ui/index.ts и не импортируются
действующими runtime-путями, пересборка образов не требуется.
Спецификация дополнена §6.5; ADR docs/svis04_presenters_adr.md.
Task-only ZIP по scripts/svis04/files.txt выложен в download/;
commit/push/VM secrets не выполнялись.

### Финал SVIS-04
Полный Jest — сериальный прогон 10 батчами (runInBand, Node22.23.5,
env -u DATABASE_URL): 3207 тестов — 3205 PASS + 2 прежних optional
skipped (p10cert RED), failures 0 (протоколы батчей в delivery.json).
Два реальных находочных среза гейтов во время полного прогона, оба
закрыты честно: (1) PGV-00 coverage-оракул — новые файлы с научными
render-паттернами обязаны быть классифицированы; в реестр добавлено
явное исключение класса placeholder_soon (прецедент ResidualDiagnosticsPanel):
primitives не смонтированы ни в один view, <table> внутри — sr-only
текстовые альтернативы доступности; JSON-twin config/visual_registry.json
перегенерирован штатным scripts/pgv00/export_registry.ts (92 sites,
12 exclusions), пины 11→12 обновлены с явными комментариями в
visualExportRegistry.coverage.test.ts и visualExportRegistry.pgv00fix.test.ts;
(2) DKT-3-инвариант «нет сырых hex в графовом коде» — ScientificHeatmap
переведён на var(--chart-border)/var(--chart-surface); цвета данных
остаются вычисляемыми из светлой карты. pgv1314cert PASS на Node22.23.5
(246.8с: точные каталоги pytest/Jest print_jest, typography, CP1252,
роуты, inventory, typecheck, renderer + обе Next builds, source fence,
evidence validation — новый Jest вне print_jest-выборки, каталоги не
затронуты). pgv16 gate PASS; svis-contract/svis-scenes/svis-dataset-meta/
svis-temporal/svis-primitives/pgv-png PASS на Node22.23.5. AUTH-00:
фактический ASGI check_routes PASS (actual 288 = inventory 288, bindings
292, entries 678, added/missing пусты), unittest auth00 63/63,
inventory --check PASS после --write, policy_review.json +14
reviewed_sources (12 новых source-файлов, workflow, ADR). Честно
зафиксированы и не переписывались: базовый FAIL svis-temporal в песочнице
(DATABASE_URL=file:... артефакт инфраструктуры — те же 7 failures на
чистой 6cb9773; с env -u PASS) и предсуществующий дрейф
scripts/pgv00/check_documents.py (358/362: пины «93 сайта»/«forecasting 8»
в §5 спецификации против реестра 92/7 — воспроизведён на чистой базе,
вне дельты задачи, не входит ни в один гейт). Пересборка образов VM не
требуется. Task-only ZIP (29 файлов ровно по files.txt, CRC побайтно)
в download/; commit/push/VM secrets не выполнялись.

---

## Task ID: SVIS-05 — Эталонный источник: «Загрузка» и демо Навигатора (02.12.2026)

База main@2d6a940 (SVIS-04). Синхронизация по прямому указанию тимлида
(git checkout 2d6a9407); работа в рабочем дереве клона, основной
INDEX/HEAD/refs не изменялись, commit/push и извлечение VM секретов не
выполнялись. AGENTS.md соблюдён: проектирование → точки изменения →
риски → TDD RED→GREEN → AUTH-00/роуты → регрессии/сборки → task-only
ZIP → worklog13.

Первый принятый SOURCE-вертикаль (план §7 этап B «Источник пилот»).
Реализовано по пунктам §6 SVIS-05:

Единицы признака — из доверенного слоя SVIS-02: аддитивные поля `units`
(XOR {value}|{reason}, модель UnitDeclaration) в TimeSeriesResponse/
DistributionChartResponse/DecompositionResponse/
DecompositionSeriesResponse; единственная точка —
scientific_dataset_meta.column_units (helper _trusted_units_out в
routers/session.py); без декларации — честное unknown, единицы НЕ
выводятся из значений колонки. Dataset/source — честный факт:
source_kind/source_description в UploadResponse (upload_common
register_uploaded_dataframe — file/db с каноническим безопасным
описанием; restore GET /session/dataset — из DatasetInfo; legacy-документы
без маркировки дают "" — экран показывает «не зафиксирован
(legacy-данные)»). Presenter-слой packages/ui/lib/scientificUploadSource.ts
(pgv.scientific_upload_source/1): SOURCE_KIND_LABELS закрытый набор
(зеркало normalize_source_kind, неизвестный токен не маскируется),
buildDatasetSourceCaption/buildUnitsSubtitle (через formatUnitsText
SVIS-01)/buildPeriodLabel (детерминированный UTC, year_only — гранулярность
года)/formatAxisNumber (точный ru round-trip ниже порога 100 тыс., суффиксы
тыс./млн/мрд выше)/describeHeadTailSkip/buildKdeMetaLine/
buildDecompositionResultLine — функции без состояния/времени/сети.

Линейный ряд: FigureFrame на остановке «График» — составная форма с ОДНИМ
колонтитулом §5.4 (FigureSection «Линейный график» + «Декомпозиция», без
дублирования над каждой секцией); title «Ряд признака «X»», subtitle
единиц из доверенного слоя, caption dataset/source; describeCounts
дополнен фактическим периодом наблюдений (UTC, year_only — год);
постоянные подписи осей (X «Время (UTC)»/«Год», Y «Значение» с
formatAxisUnitsSuffix — честная причина при отсутствии декларации).
Служебный subtitle «Меняется автоматически под активную остановку слева.»
УБРАН (научное содержание несёт форма, §5.1).

Scatter: ось X экрана — «Позиция в очищенном ряде» (name="Позиция" лишь
tooltip); печатные оси visual_exports.CHART_AXES["upload.distribution.scatter"]
переведены с второй _Y_VALUE на новую _X_POSITION («Позиция в очищенном
ряде», dimensionless) — прежняя вторая ось «Значение» устранена; EDA-сцены
(eda.descriptive.distribution.*) не тронуты — SVIS-07. Histogram: ось Y
«Число наблюдений», X «Значение» с единицами; тики fmtCompact(Math.round)
→ formatAxisNumber — малые числа диапазона 0.1..0.9 больше не сваливаются
в одинаковый «0» (проба §6 SVIS-05); интервал бина x0–x1 остаётся честным
в тултипе. KDE: build_kde_meta (chart_data.py) — метод "gaussian_kde",
bandwidth — ФАКТИЧЕСКИЙ Scott-фактор kde.factor реального расчёта,
bandwidth_rule "scott", различённые честные причины неприменимости
(мало наблюдений <2 / константный столбец / ошибка расчёта /
нет непустых значений в пустой ветке роутa); build_kde — обёртка прежней
сигнатуры (потребители не ломаются); аддитивные поля kde_method/
kde_bandwidth/kde_bandwidth_rule/kde_not_applicable_reason; экран —
строка фактов под графиком (data-testid="kde-meta-line") без наведения,
ось Y «Плотность, 1/ед.X» при известной единице (densityAxisLabel),
честная метка при неизвестной, EmptyFrame показывает причину producer'а
(legacy-фолбэк сохранён). Декомпозиция: build_decomposition_series
возвращает period_used/frequency_label (общий гейт с бейджами;
_not_applicable_series — честные None); DecompositionSeriesChart — строка
«Метод: STL · частота: … · период: …» из результата (legacy без method —
строка не фабрикуется), ось Y с единицами ряда (STL аддитивен);
DecompositionBadges — период из результата, отсутствие — «не определён»,
доли без значения — «—» вместо «null%». Head/tail-превью: FigureFrame
«Превью датасета» с caption источника и coverage describeHeadTailSkip —
явный счётчик пропущенных строк середины из фактического rows («показаны
все N строк» для малого, без счётчика при неизвестном total), исходные
имена колонок — data-testid="preview-column-name" из head[0] producer'а.

Демо Навигатора — ТЕ ЖЕ presenters, маркируются как демо: FigureFrame
получил demoLabel (отдельная видимая метка figure-demo-badge, §5.4
«Static demo сохраняет отдельную демо-маркировку»);
NavigatorChartPreview переведён на ТУТ ЖЕ TimeSeriesLineChart (числовая
UTC-ось SVIS-03, честные counts) + FigureFrame с честным demo-источником
и units-причиной producer_not_reported (закрытый набор SVIS-01 — демо-
producer единиц не передаёт); NavigatorDistributionPreview — те же
DistributionCharts + FigureFrame + демо-метка; прежний запрет бейджа
DistributionPreview («does NOT add a «статичный пример» badge») снят
ЯВНЫМ решением задачи с обоснованием в тесте; caption — честный demo-
источник закрытого набора. Демо не регистрируются результатами
исследования и не открывают demo-export: кнопок экспорта в превью нет
(новые тесты «renders no export button»), бэкенд-запреты SC_V025/
VisualExportOutOfScope и реестр static_demo не изменялись.

### TDD
RED сохранён: scripts/svis05/protocols/red_evidence.txt (unittest: 16
честных провалов — ImportError build_kde_meta, KeyError units/kde_*/source_
kind/period_used, KeyError _X_POSITION — + 2 инварианта прежнего поведения
PASS), red_evidence_jest_lib.txt (TS2307 presenter-слоя),
red_evidence_jest_components.txt (TS2353 аддитивных полей). GREEN:
tests/unit/test_svis05_upload_source.py 18/18 (KDE meta — фактор байт-равен
scipy kde.factor; units через 4 HTTP-эндпоинта с декларацией
set_column_meta и без; source_kind file/demo/legacy через upload/restore;
печатные оси scatter; прежние 404/422 семантики);
packages/ui/lib/scientificUploadSource.test.ts 29/29 + fixtures-корпус
scripts/svis05/fixtures/upload_source_fixtures.json (18 канонических
случаев) валидируется РЕАЛЬНЫМИ функциями слоя
(scientificUploadSource.fixtures.test.ts 18/18 — фикстура, разошедшаяся
с реализацией, роняет тест); DistributionCharts.test.tsx 12/12 (позиция
X, единицы осей, тики 0,25/0,75 различимы, KDE meta/причина,
SamplingBadge); DecompositionSeriesChart.test.tsx 8/8 (легенда из
фактических серий, toggle, метод/частота/период, честные состояния);
TimeSeriesLineChart.test.tsx 18/18 (период UTC/год, оси с единицами);
FigureFrame.test.tsx 11/11 (demoLabel, колонтитул при демо);
TsAnalysisUpload.test.tsx 64/64 — включая SOURCE-приёмку DoD: chart stop
FigureFrame (subtitle единиц/caption источника/секции), честное unknown
без декларации, до/после подтверждения структуры (без даты — честное
сообщение, формы нет), distribution stop один колонтитул на три секции,
превью с явным пропуском (6/996 строк) и исходными именами колонок,
restore-путь (file) и legacy (честное «не зафиксирован»), служебный
subtitle удалён; NavigatorChartPreview 21/21, NavigatorDistributionPreview
20/20, TsAnalysisNavigator 107/107 (в составе общего прогона). Честная
граница: реальный Chromium в песочнице недоступен (ProcessSingleton
EPERM) — DOM-пробы в jsdom с явными размерами (мок ResponsiveContainer
подставляет фиксированные width/height, сами оси/тики/Label — реальные;
прецедент SVIS-03/04), пиксельные приёмки — VM/native гейты SVIS-12/13.

### Роуты не затронуты
Фактический ASGI check_routes PASS: actual 288 = inventory 288, bindings
292, entries 678, added/missing пусты (после средовой установки
apps/api/requirements.txt + PyWavelets — прежняя средовая граница, не
дельта). Ни одного нового URL/метода/параметра; прежние 404/422 статусы
сохранены контрактными тестами; дельта HTTP — только аддитивные поля
ответов (units, kde_*, source_kind/source_description, period_used/
frequency_label) с дефолтами — старые клиенты читают прежние поля,
старые документы сессии читаются (дефолты DatasetInfo SVIS-02).
AUTH-00: новых discovery-surfaces нет; fingerprints обновлены
inventory.py --write, --check PASS (counts прежние); policy_review.json
+8 reviewed_sources (7 новых файлов + fixtures-JSON; ADR/workflow в
списке), формат сохранён; unittest auth00 63/63. check_committed --target
index честно FAIL на несмерженном worktree (дельта задачи не staged —
INDEX не изменялся по правилу поставки; гейт сам подсказывает staging
тимлидом: git add --pathspec-from-file=scripts/svis05/files.txt, затем
--only ...,auth00) — факт зафиксирован, не переписывался. Гейт: новый
default svis-upload-source (unittest + 9 Jest-сюит) после svis-primitives,
зеркальный CI .github/workflows/svis_upload_source.yml (Ubuntu/Windows),
docstring/local_gates.md обновлены. Гейт локально PASS (19.2 c); семья
SVIS гейтов PASS: svis-contract 3.4c + svis-scenes 6.1c +
svis-dataset-meta 5.7c + svis-temporal 9.5c + svis-primitives 7.7c +
svis-upload-source 17.6c; pgv16 gate PASS; coverage gate PASS (реестр
92/12 не менялся).

Смежные регрессии: svis02/03/05+decomposition 159 unittest PASS; svis
family 163 PASS; pgv03/10/11 150 PASS; upload+session_store 107 PASS;
derived+durable+auth09 98 PASS; pgv16 22 PASS; npm run typecheck:all
PASS (после честного фикса null-guard subtitle для selectedFeature);
renderer build + обе Next production builds PASS. Jest-регрессии
затронутых потребителей: upload-panel-chart-refresh(.cert-oracles),
upload-panel-decomposition-after-transform, upload-panel-paths-
categorical-dates — обновлены ТОЛЬКО честные ассерты футера бейджей
(период из результата добавлен в ожидаемый текст, инвариант «метод/
частота/точки из результата» сохранён и расширен), TsAnalysisUpload.test
демо-карточки — getAllByText (имя датасета легитимно видно и в caption
источника FigureFrame), Navigator-тесты volume — getAllByText; все 80+
52+16 смежных PASS.

### Оценка рисков и совместимость
Wire VisualResult/1 не расширяется (SVIS-01); freeze-мост PGV-03
получает расширенные payload (валидатор envelope допускает — проверено
pgv02/03/10/11). Печатные оси scatter — честный фикс СОДЕРЖИМОГО payload
печати; identity/builder версии не менялись (печатная композиция §5.4 —
SVIS-10/11). Существующие frozen-артефакты не переписываются; пустая
KDE-ветка distribution теперь несёт kde_not_applicable_reason —
producer-адаптер upload.distribution.kde переносит curve как раньше.
Деградация не Silent: KdeDistributionChart при legacy-ответах сохраняет
прежний клиентский фолбэк. Составная форма «Распределение» визуально —
те же карточки в grid (FigureSection-обёртки), сетка/иконки статов без
изменений; окно «Обзор» потеряло только служебный subtitle.

### Финал поставки
Спецификация дополнена §6.6 (spec_passport_graphics_visual.md); ADR
docs/svis05_upload_source_adr.md; SOURCE-акт + fixtures +
RED/GREEN-протоколы в scripts/svis05/. Пересборка образов на VM
ТРЕБУЕТСЯ: изменён runtime api (apps/api/*.py) и web-бандл
(packages/ui компоненты в standalone/embedded) — команды docker compose
build api web + up -d даны в чате (renderer/postgres/caddy не менялись).
Task-only ZIP по scripts/svis05/files.txt выложен в download/
(49 файлов, CRC побайтно, итоговый SHA256 в чате и в журнале сборки); команды VM — VM_COMMANDS_SVIS05.md (в пакете и в чате);
commit/push/VM secrets не выполнялись.

---

## Task ID: SVIS-06 — Источники «Валидация» и «Предобработка» (02.12.2026)

База main@12e0e6e (SVIS-05). Синхронизация по прямому указанию тимлида;
работа в рабочем дереве клона, основной INDEX/HEAD/refs не изменялись,
commit/push и извлечение VM секретов не выполнялись. AGENTS.md соблюдён:
проектирование → точки изменения → риски → TDD RED→GREEN → AUTH-00/роуты
→ регрессии/сборки → task-only ZIP → worklog13.

Реализованы вторая и третья SOURCE-вертикали (план §6 SVIS-06, DoD
построчно в scripts/svis06/source_act.md):

Backend-модуль apps/api/scientific_preprocessing_meta.py (чистый stdlib):
transformed_units_decl (Box–Cox/Yeo–Johnson/log/log1p/√ НЕ наследуют
исходные единицы — честная not_applicable; без преобразования — None),
scaled_units_decl (нормировка — факт dimensionless), frequency_units_decl/
period_units_decl (фактический шаг дискретизации: распознанный pandas-
алиас → «цикл/<шаг>»+родительный падеж, row_order → «цикл/наблюдение»/
«наблюдений», нераспознанный алиас — честное unknown; дизамбиг min/M
регистрозависим, якоря W-SUN/QE-DEC/YS-JAN разобраны), validate_units_decl
(XOR {value}|{reason}, закрытый набор SP_UNIT_REASON_TOKENS SVIS-01),
paired_sample_line/rolling_window_line/variance_scale_note/
scaling_scale_note. Неизвестный метод/алиас — fail-closed ValueError.

Конверты остановок (schemas.py, аддитивно): variance (units,
transformed_units из фактического selected_method), smoothing/stationarity/
spectral/scaling/feature_generation/decomposition (units; spectral+smoothing
ещё frequency_units/period_units), outlier line/histogram/density/boxplot
(units). Заполнение — доверенный слой SVIS-02 (_trusted_units_out), шаг —
frequency_axis_facts. Producer-адаптеры PGV-03 (_variance_series/rolling/
distribution, _smoothing_profile, _stationarity_overview,
_spectral_periodogram, _feature_eng_overview, _scaling_overview,
_preprocessing_decomposition_series, _outlier_series_profile_mixed)
переносят unit-факты конверта в frozen срезы через _envelope_units
(legacy-ответы без поля — отсутствие, не фабрикация) — SVIS-09/10
получают self-describing источник.

Presenter-слои pgv.scientific_preprocessing_source/1 и
pgv.scientific_validation_source/1 (зеркала backend-строк) + общий корпус
scripts/svis06/fixtures/{preprocessing,validation}_source_fixtures.json
(21+14 канонических случаев), валидируемый РЕАЛЬНЫМИ функциями; расхождение
фикстуры с реализацией роняет тест.

Экран (честные минимальные диффы): variance — подписи осей до/после с
единицами и фактом метода, строка парной выборки (пропущенные значения
ряда названы явно), строка окна скользящей σ диагностики, ось методов
«Score нестабильности (0–100)»; smoothing — оси «Значение»/«y − smooth»
с единицами (сглаживание единицы сохраняет), ось частоты спектра из факта
шага; spectral — заголовок оси частоты и подпись периода с единицей
(известное значение — единица, причина — без псевдо-единицы); scaling —
строка безразмерности; stationarity/feature_eng/decomposition — subtitle
единиц + ось Y; outlier line/histogram/density — подписи осей, boxplot —
строка единиц; ValidationCheckChart — строка источника правил/порога
(закрытый набор system/template/session/not_applicable,
needs_rule/disabled/not_required не маскируются) + ось «Нарушений»;
ValidationRangeOverview — строки источника правил и знаменателя (пропуски
не считаются нарушениями — контракт engine.py notna().sum());
PreprocessingMissingOverview — подпись примеров с явным cap («до 5
уникальных», backend head(5)); PreprocessingMissingVisualizations —
NA ≠ 0 в матрице покрытия (отсутствующий ключ бина — нейтральная рамка
и «нет данных», не 0%).

### TDD
RED сохранён: scripts/svis06/protocols/red_evidence.txt (42 провала:
ModuleNotFoundError модуля, KeyError аддитивных полей, отсутствие
unit-переноса адаптеров; 3 инварианта прежнего поведения PASS —
404-роут и честные legacy-паритеты), red_evidence_jest.txt (2 сюиты
TS2307 отсутствующих presenter-модулей). Средовая установка
apps/api/requirements.txt (+PyWavelets) и env -u DATABASE_URL — прежняя
средовая граница песочницы, не дельта (прецедент SVIS-04). GREEN:
unittest tests.unit.test_svis06_preprocessing_meta 30/30 +
tests.api.test_svis06_units_http 15/15 (45 PASS, без skips); Jest
scientificPreprocessingSource.test.ts + scientificValidationSource.test.ts
47/47 + экранная семантика svis06-source-wiring.test.tsx 9/9.

### Роуты не затронуты
Фактическая ASGI-сверка: actual 288 = inventory 288, added/missing пусты
относительно карты (4 framework-роута FastAPI docs/openapi классифицированы
kind=framework; протокол scripts/svis06/protocols/check_routes_evidence.txt).
Ни одного нового URL/метода/параметра; прежние 404/422 статусы сохранены
контрактными тестами (RoutesUnaffected). AUTH-00: новых discovery-surfaces
нет; fingerprints обновлены inventory.py --write/--check PASS (678 entries,
counts прежние: 288 API); policy_review.json +9 reviewed_sources (backend-
модуль, presenter-слои, фикстуры, workflow, ADR, тесты) точечной дельтой,
формат сохранён; unittest auth00 63/63.

Гейт: новый default svis-validation-preprocessing (unittest + 3 Jest-сюиты)
после svis-upload-source, зеркальный CI .github/workflows/
svis_validation_preprocessing.yml (Ubuntu/Windows), docstring/local_gates.md
обновлены. Гейт локально PASS (11.5 c). Смежные регрессии: pytest
pgv02/03/10/11/12+pgv16+svis00/01/02/03/05+svis06 476 PASS; session/upload/
derived/auth09 136 PASS; decomposition+eda-distribution 22 PASS; rules/
pgv-png/pgv-png-ssr/pgv16 PASS; семья SVIS гейтов svis-contract/
svis-scenes/svis-dataset-meta/svis-temporal/svis-primitives/
svis-upload-source/svis-validation-preprocessing PASS. npm run
typecheck:all PASS; renderer build + обе Next production builds PASS.
Полный Jest сериально (runInBand, Node22.23.5, env -u DATABASE_URL):
303 сюиты — 302 PASS + 1 предсуществующий optional skipped (p10cert RED),
3355 тестов PASS + 2 прежних optional skipped, failures 0.
Строгий полный pgv1314cert PASS на Node22.23.5 (239.9 c: точные каталоги
pytest/Jest print_jest — новые тесты вне SELECTION/print_jest выборки,
typography 18, CP1252, роуты, inventory, typecheck, renderer + обе Next
builds, source fence, evidence validation; task_certification PGV-13/14
остаются false по определению локальных прогонов). Честно зафиксирован и
не переписывался: первый pgv1314cert FAIL — inventory drift после двух
поздних правок типов (ComponentsChart units-параметр,
Record<string, string|null>) без промежуточного --write; обновление
fingerprints --write устранило дрейф, повторный полный прогон PASS.
check_committed --target index — консультативный FAIL на несмерженном
worktree (дельта задачи не staged — INDEX не изменялся по правилу
поставки; staging тимлида: git add --pathspec-from-file=scripts/svis06/
files.txt, затем --only ...,auth00) — факт зафиксирован, не переписывался.

Runtime-wire v1/маршруты/DDL не меняются: аддитивные поля ответов с
дефолтами — старые клиенты читают прежние поля; существующие frozen-
артефакты не переписываются. Спецификация дополнена §6.7
(spec_passport_graphics_visual.md); ADR docs/svis06_validation_
preprocessing_adr.md; SOURCE-акт scripts/svis06/source_act.md. Пересборка
образов на VM ТРЕБУЕТСЯ: изменён runtime api (apps/api/*.py) и web-бандл
(packages/ui компоненты в standalone/embedded) — команды docker compose
build api web + up -d в чате и VM_COMMANDS_SVIS06.md (в пакете и чате;
renderer и остальные контейнеры не менялись). Task-only ZIP по
scripts/svis06/files.txt выложен в download/; commit/push/VM secrets
не выполнялись.

---

## Task ID: BRND-URL-1 — Ссылка бренда/логотипа шапки на datasetup.ru (02.12.2026)

База main@91b59e0 (SVIS-06), клон-синк по прямому указанию тимлида
(«сервер на 91b59e0, синхронизируйся»); работа в рабочем дереве клона,
INDEX/HEAD/refs не изменялись, commit/push и извлечение VM секретов не
выполнялись. AGENTS.md соблюдён: проектирование → точки изменения →
риски → TDD RED→GREEN → AUTH-00/роуты → регрессии/сборка → task-only
ZIP → worklog13.

Постановка: клик на бренд CISStat DataTime Lab и логотип в шапке ведёт
на старый url платформы ts-standalone.vercel.app — заменить на
актуальный url главной страницы datasetup.ru. Точка изменения одна:
href ссылки бренда в apps/standalone/components/ProductHeader.tsx
(логотип + бренд + чип β внутри одного <a>, BRND-2), правится
точечно — абсолютный URL сохранён по постановке (не next/link, не
относительный «/»), доступное имя «CISStat DataTime Lab — на главная»,
aria-label, геометрия и поведение обычного <a> не менялись. В шапке
файла добавлен датированный блок BRND-URL-1; запись BRND-2 об прежнем
адресе оставлена исторической (паттерн UI-HOME-BRAND-1 «исторические
записи»). Пины синхронно переписаны: ProductHeader.test.tsx (2
утверждения + переименование теста standalone→platform home page),
brand-rename.test.tsx, product-header-beta-chip.test.tsx (по 1
утверждению, паттерн BRND-2 пинится).

### TDD
RED: обновлены 4 href-утверждения на https://datasetup.ru/ при прежнем
компоненте — ровно 4 падения (scripts/brand_url/protocols/
red_evidence.txt, 21 PASS/4 FAIL). GREEN: правка href + коммент-блок —
3 сюиты 25/25 (green_evidence.txt). Регрессия: все 14 сюит
apps/standalone сериально на Node22.23.5 — 83/83 PASS
(standalone_jest_full.log).

### Роуты не затронуты
ASGI-сверка pgv1314cert: actual_api 288 = inventory_api 288, bindings
292, entries 678, added/missing=[] (evidence pgv1314-local-k80gysx7/
evidence/routes.log). inventory.py --check PASS до и после правок —
fingerprints не покрывают компоненты apps/standalone, дрейфа нет;
local_gates.py и карта роутов НЕ обновлялись. unittest auth00 63/63
PASS; check_committed --target index PASS (INDEX = HEAD@91b59e0, дельта
не staged; после staging тимлида auth00 индексирует дельту без дрейфа).

Гейт: полный строгий pgv1314cert PASS на Node v22.23.5 (293.9 c:
print_jest каталоги, typography, CP1252, роуты, inventory, typecheck,
renderer + обе Next production builds, source fence, evidence
validation; task_certification PGV-13/14 = false по определению
локальных прогонов) — scripts/brand_url/protocols/pgv1314cert.log.
Смежные регрессии вне выборки гейта: 14 standalone-сюит 83/83. Честно
зафиксирован первый прогон pgv1314cert FAIL на Node v24.22.3 («Full CI
parity requires Node22») — песочница после recycle потеряла Node22;
распакован node-v22.23.5-linux-x64 (тот же, что в SVIS-06), повторный
полный прогон PASS. Средовое требование, не дельта.

Вне постановки (не UI-ссылки, НЕ тронуты, перечислены для полноты
картины): scripts/smoke/*.py и render.yaml — скрипты/конфиг прежнего
Vercel-контура; scripts/audit_scripts/cert143_oracles.py — оракул
cert143 своего времени; tests/api/test_session_store.py +
tests/api/test_auth06ops_recon_script.py — CORS/рекон-фикстуры прежнего
контура; deployment/cisstat-stack/README.md — историческое описание
контура и резерв-фронта. Компонент ProductHeader в apps/embedded не
используется (использование — только apps/standalone: layout, demo,
dashboard + комментарии packages/ui/ModuleNav.tsx).

Пересборка образов на VM ТРЕБУЕТСЯ только для web: изменён web-бандл
(apps/standalone шапка входит в production-сборку); api/renderer/
postgres/TLS-прокси не менялись — команды docker compose build web +
up -d web в чате и VM_COMMANDS_BRND_URL.md (в пакете и чате). Task-only
ZIP по scripts/brand_url/files.txt (14 файлов) выложен в download/;
commit/push/VM secrets не выполнялись.

---

## Task ID: SVIS-07 — Источники EDA/IH и задач (02.12.2026)

База main@91b59e0 (SVIS-06), клон-синк по прямому указанию тимлида;
работа в рабочем дереве клона, INDEX/HEAD/refs не изменялись, commit/
push и извлечение VM секретов не выполнялись. AGENTS.md соблюдён:
проектирование → точки изменения → риски → TDD RED→GREEN → AUTH-00/
роуты → регрессии/сборки → task-only ZIP → worklog13.

Реализована четвёртая SOURCE-вертикаль (план upgrade_science_visual.md
§6 SVIS-07, DoD построчно закрыт в scripts/svis07/source_act.md):

Backend-модуль apps/api/scientific_eda_meta.py (чистый stdlib, версия
pgv.scientific_eda_source/1) + TS-канон packages/ui/lib/
scientificEdaSource.ts; общий корпус scripts/svis07/fixtures/
eda_source_fixtures.json (47 канонических случаев) валидируется
РЕАЛЬНЫМИ функциями обоих рантаймов — фикстура, разошедшаяся с
реализацией, роняет тест. Факты движка аддитивны: correlation
acf_method=fft/pacf_method=ywm/ci_basis=statsmodels_confint (только
успех), spectral phase_ci_basis=normal_1_96_se, IH
estimator/baseline_method/fdr_method + conditional_row_counts (счётчики
строк crosstab через reindex) + conditional_missing_bins, structural
cusum.level=0.05 + p_adjust_method=holm, feature selection
granger_fdr_method=fdr_bh (Granger недоступен — честное None), tasks/
causes importance_source/aggregation/share_normalization только на
available-методе (not_computed не фабрикует facts — честный gap §9.1).
Единицы value-осей — доверенный слой SVIS-02: units XOR {value}|{reason}
на конвертах seasonality/structural-breaks/stationarity/distribution
(_trusted_units_out; без декларации — честное unknown).

Экран (честные минимальные диффы, все подписи видны без наведения —
§5.4 «Tooltip дополнительный»): correlation — захардкоженные «95%»
УБРАНЫ, уровень ДИ из фактического alpha (0.01→99%, 0.025→97,5%;
ru-запятая), строки eda-lag-line (лаг — шаг сетки/соседний шаг по
факту order_source) и eda-ci-line (метод + уровень), вкладки ACF/PACF/
Таблица — собственные identity (fireEvent-тест переключения); IH —
ih-estimator-line (MI по биннам/перестановочный baseline/FDR), условная
карта с знаменателем строк и NA-бином «Пропуски (NA)» (не категория
данных), legacy — «не передан»; сезонность — eda-seasonality-units
(доверенный слой) + eda-phase-bounds-line «±1,96·SE» (не «95% граница»),
value-метки осей спектра/фазы; структурные сдвиги — строка метода
(PELT+штраф×N/CUSUM 5%/поправка Холма при α), столбец «Статистика
Чоу» рядом с p после Холма, оси «Наблюдение (порядковый номер)», CUSUM
границы подписаны уровнем; отбор признаков — константа
ASSOCIATION_NOT_CAUSAL (ассоциация ≠ причинность; Granger —
доказательность предсказания), знаковый домен матрицы подписан, честный
VIF («∞ — показано на высоте 2×порога (N)», «не рассчитан», null-VIF
исключён из графика с явным счётчиком — прежний `vif ?? 0` подменял
нулями), p-экстремумы formatPValue («<0,0001»/«≥0,9999» — крошечный p
не превращается в «0»); распределение — eda-distribution-bins-line
(«Интервалов: 12 (запрошено 20)») + units + подписи осей гистограммы;
стационарность — eda-stationarity-units + оси рядов/сигма + p-экстремумы;
валидация — eda-validation-denominator («Не использовано наблюдений:
N · покрытие тестом: X%») + ось порядковых номеров; fold-важность —
causes-fold-method-line (MDI/усреднение/число folds/единица — доля,
сумма fold = 100%) + causes-not-causal-note; uncertainty НЕ рисуется
(разброс движком не вычисляется — честное отсутствие). Печатные оси
CHART_AXES исправлены по фактическому содержанию chart-секций:
structural X — «Наблюдение (порядковый номер)» (было «Время ряда»),
spectrum — «Частота, циклов/наблюдение»/«Спектральная величина»,
distribution.tests — оси гистограммы (было «Тест/p-значение»).
Producer-адаптеры PGV-03 переносят факты в frozen срезы (_ih_source_
facts для трёх IH-видов; ci_level/lag_unit/n/missing в _acf_pacf_data;
units через _envelope_units; пороги отбора; знаменатели валидации);
legacy-ответы без фактов — честное отсутствие (ключи не добавляются).

### TDD
RED сохранён: scripts/svis07/protocols/red_evidence.txt (18 честных
провалов — ModuleNotFoundError модуля + KeyError аддитивных полей; 6
инвариантов PASS — 404/422/not_computed-гэп), red_evidence_jest.txt
(TS2307 presenter-слоя), red_evidence_jest_wiring.txt (TS2353
аддитивных полей конвертов). GREEN: tests/unit/test_svis07_eda_meta
35/35 + tests/api/test_svis07_eda_http 23/23 (58 PASS, без skips) —
конверты через HTTP, producer-мост, honest legacy absence, факты
fold-метода; Jest scientificEdaSource.test.ts 76/76 (включая 47
fixtures-случаев it.each — паритет рантаймов) + svis07-eda-source-
wiring.test.tsx 16/16 (уровень ДИ/лаг/метод, estimator/знаменатели/NA,
фазовые границы, метод+Чоу, ассоциация/VIF/p-экстремумы, bins/units,
валидация, model-matrix ось, fold-метод+не-причинность). Регрессии
существующих 10 EDA-сюит 54/54 PASS без ослабления. Честная граница:
реальный Chromium в песочнице недоступен (ProcessSingleton EPERM) —
DOM-пробы в jsdom (прецедент SVIS-03/04/05/06), пиксельные приёмки —
VM/native гейты SVIS-12/13.

### Роуты не затронуты
Фактическая ASGI-сверка: actual 288 = inventory 288, added/missing
пусты (protocols/check_routes_evidence.txt; 4 framework-роута
FastAPI классифицированы kind=framework — прецедент SVIS-06). Ни одного
нового URL/метода/параметра; прежние 404/422 сохранены контрактными
тестами; дельта HTTP — только аддитивные поля ответов с дефолтами.
AUTH-00: новых discovery-surfaces нет; fingerprints обновлены
inventory.py --write, --check PASS (counts прежние: 288 API/678
entries); policy_review.json +10 reviewed_sources точечной дельтой
(модуль/канон/тесты/фикстуры/workflow/ADR/source-акт), формат сохранён;
unittest auth00 63/63 OK.

Гейты: новый default svis-eda (unittest + 2 Jest-сюиты) после
svis-validation-preprocessing, зеркальный CI .github/workflows/
svis_eda_sources.yml (Ubuntu/Windows), docstring/local_gates.md
обновлены. Гейт локально PASS (11.8 c); семья SVIS PASS: svis-contract
3.5c + svis-scenes 6.1c + svis-dataset-meta 5.7c + svis-temporal 11.1c
+ svis-primitives 8.1c + svis-upload-source 25.5c +
svis-validation-preprocessing 14.6c + svis-eda 11.8c; pgv-png-overflow/
pgv-png-ssr/pgv-png/pgv16 PASS.

Смежные регрессии: pytest pgv02/03/10/11/12 260 PASS; pgv16+auth09+
session_store+upload 131 PASS; eda-distribution/distribution/
session_date_column/passport_session_state 35 PASS; svis00/01/03api/
06http 79 PASS; svis02/03/05/06 137 PASS; spectral/autocorrelation/
distribution_analysis 10 PASS; structural_breaks+tasks_causes+
detail_level+adapter 29 PASS. Полный Jest test:ci (как в CI,
Node22.23.5): 304/305 suites, 3447/3449 tests, 0 failures, 2 прежних
optional pending; сериальный полный прогон 269s PASS. npm run
typecheck:all PASS; renderer build + обе Next production builds PASS.
Строгий полный pgv1314cert PASS на Node22.23.5 (246.9 c: точные
каталоги pytest/print_jest — новые тесты вне SELECTION/print_jest
выборки, каталоги не затронуты; typography 18, CP1252, роуты,
inventory, typecheck, renderer + обе Next builds, source fence,
evidence validation; task_certification PGV-13/14 остаются false по
определению локальных прогонов).

### Финал поставки
Полный default local_gates прогон: 45 гейтов PASS (полный лог в
scripts/svis07/protocols/full_local_gates.log); auth00 — честный
консультативный FAIL check_committed --target index: дельта задачи НЕ
staged (INDEX не изменялся по правилу поставки; гейт сам подсказывает
staging тимлидом: git add --pathspec-from-file=scripts/svis07/files.txt,
затем --only ...,auth00) — факт зафиксирован, не переписывался; гейт
jest — отдельным прогоном test:ci (304/305 suites, 0 failures).
Спецификация дополнена §6.8 (spec_passport_graphics_visual.md); ADR
docs/svis07_eda_sources_adr.md; SOURCE-акт scripts/svis07/source_act.md.
Пересборка образов на VM ТРЕБУЕТСЯ: изменён runtime api
(apps/api/*.py, app/eda/*, app/features/spectral.py) и web-бандл
(packages/ui компоненты + lib/tasks.ts в standalone/embedded) — команды
docker compose build api web + up -d api web в чате и
VM_COMMANDS_SVIS07.md (в пакете и чате); renderer/postgres/caddy не
менялись. Task-only ZIP по scripts/svis07/files.txt выложен в download/
(crc+побайтная сверка pack_zip.py; SHA256 в чате и pack_zip_report.json);
commit/push/VM secrets не выполнялись.

### Репак поставки (2026-12-02 12:00 UTC)
ZIP впервые лёг во внутренний download/ репозитория, недоступный
скачиванию из контейнера сессии; пакер перезапущен
(scripts/svis07/pack_zip.py) — состав и SHA256 не изменились
(2679d245392009d7d1b3b2a7af8d601dac528db09d97da32686006a2d453710a,
60 файлов, 955579 байт, CRC+побайтная сверка OK), копия выложена в
пирируемую директорию /home/z/my-project/download/. Исходники задачи с
момента валидации не менялись — пересборка гейтов не требуется.

---

## Task ID: SVIS-08 — Источники моделирования и прогнозирования (02.12.2026)

База main@a679a78 (SVIS-07), клон-синк по прямому указанию тимлида;
работа в рабочем дереве клона, INDEX/HEAD/refs не изменялись, commit/
push и извлечение VM секретов не выполнялись. AGENTS.md соблюдён:
проектирование → точки изменения → риски → TDD RED→GREEN → AUTH-00/
роуты → регрессии/сборки → task-only ZIP → worklog13.

Реализована пятая SOURCE-вертикаль (план upgrade_science_visual.md
§6 SVIS-08, DoD построчно закрыт в scripts/svis08/source_act.md):

Backend-модуль apps/api/scientific_modeling_meta.py (чистый stdlib,
версия pgv.scientific_modeling_source/1) + TS-канон packages/ui/lib/
scientificModelingSource.ts; общий корпус scripts/svis08/fixtures/
modeling_source_fixtures.json (78 канонических случаев) валидируется
РЕАЛЬНЫМИ функциями обоих рантаймов — фикстура, разошедшаяся с
реализацией, роняет тест; half-tie значения в корпусе исключены
(Python .2f half-even vs JS toFixed — паритет проверен интерпретаторами
на 0.126/-2.455/5.0, 0.125 заменён на 0.126). Факты выпуска аддитивны:
POST /v1/session/modeling/forecast несёт cutoff_label (последняя
фактическая метка истории — срез/origin) и expected_accuracy_source
(винтаж метрик Model Card: backtest_run_id/backtest_horizon/n_folds/
validation_method/card_created_at/target_column/forecast_horizon);
ForecastRunResponse расширен опциональными полями с дефолтами
(legacy-совместимость, прежние поля не тронуты — контрактным тестом).

Экран (честные минимальные диффы, все подписи видны без наведения —
§5.4): сравнение бэктестов — направление «ниже — лучше» строкой из
факта метрики, сортировка ТЕКСТОМ («Сортировка: MASE по возрастанию…
· лучшая — первая по порядку из N протестированных (цветом не
кодируется)»), зелёная Cell-подсветка «лучшей» УБРАНА (одна палитра
brand), условия сопоставимости пула строками из фактических полей
(цель/горизонт/folds+стратегия/шкала/cohort; конфликт — «условия
сопоставимости нарушены», legacy — «не заявлена»), сопроводительная
таблица с ПОЛНЫМИ названиями моделей и всеми метриками (отсутствующая
— «—» с причиной «не определена (не 0)»); OOF — строки источника
(модель (id), folds+стратегия, «Горизонт: N шагов (fixed-origin)»,
objective, границы folds) и метки вертикалей «fold N →» («fold →» без
номера — не фабрикуется), DOM-факт data-fold-boundaries; прогноз —
подпись «Модель: … · Срез (cutoff): … · дальше — прогноз · Горизонт:
N шагов», лента ЧЕСТНАЯ: уровень из ФАКТИЧЕСКОГО alpha_effective +
ru-имя метода + сырой ci_method, рендер Area только при наличии
границ, absent — «Границы интервала отсутствуют… — лента не
строится», частичные — «Границы частично отсутствуют (K из N шагов) —
лента не фабрикуется»; панель — подмена нулём `(record.point[index] ??
0)` УСТРАНЕНА (buildPanelTableRows: отсутствующая точка/граница — «—»,
ru-запятая), выбор сущностей «Показано сущностей: K из N (выбор
пользователя)», параметры веера постоянным текстом (детерминированный
порядок ключей, были только в tooltip); «Ожидаемая точность» —
винтаж «Метрики — бэктест run… · горизонт H · folds N (метод) · карта
от …» + зрелость горизонтов (совпадение / «Горизонт бэктеста 6 ≠
горизонту прогноза 12 — зрелость горизонтов различается»); отсутствие
источника — строк нет (§5.4 оговорка сохранена). Producer-мост PGV-03:
_forecast_chart +cutoff_label/model_name/interval_bounds (сводка из
ФАКТИЧЕСКИХ точек: граница = конечные числа lower И upper),
_forecast_accuracy +expected_accuracy_source/horizon/cutoff_label,
_backtest_comparison_data +objective/horizon/n_folds/cohort_id,
_backtest_oof_data +n_folds/horizon/objective/strategy,
_panel_forecast_chart/_panel_forecast_table +entity_count/method;
legacy-ответы без фактов — честное отсутствие (ключи не добавляются,
контрактным тестом).

### TDD
RED сохранён: red_evidence_python.txt (ModuleNotFoundError слоя),
red_evidence_http.txt (3 failures + 3 errors ровно на отсутствующих
аддитивных полях/фактах; полный путь до прогноза проходит),
red_evidence_jest.txt и red_evidence_jest_wiring.txt (Cannot find
module). GREEN: tests/unit/test_svis08_modeling_meta 46/46 (включая
78 fixture-случаев; фикс-след: None-фильтрация шкалы оценки, глагол
«различаются» для Folds) + tests/api/test_svis08_modeling_http 8/8
(полный путь naive+ets→compare→select→card→forecast; producer-мост;
honest legacy) — 54 PASS без skips. Jest scientificModelingSource.test.ts
61/61 (корпус 78 случаев it.each — паритет рантаймов) +
svis08-source-wiring.test.tsx 38/38 (равные столбцы/сортировка
текстом, условия/полные имена/честные «—», метки folds, срез/лента
absent+partial+полная, buildRows отрицательные и пересекающие ноль
интервалы не фабрикуются, винтаж/зрелость, панель «—», выбор
сущностей) — 99 PASS. Регрессии смежных сьют PASS (BacktestComparison/
Oof/ForecastChart/ForecastAccuracyPanel/TsAnalysisModeling и др.);
полный Jest test:ci в песочнице упирался в память (7 сьютов SIGKILL
воркеров — средовая граница), все 7 серийно PASS 115/115. Честная
граница: реальный Chromium в песочнице недоступен — DOM-пробы в jsdom
(прецедент SVIS-03…07), геометрия ленты — VM/native гейты SVIS-12/13.
Средовой ранее существовавший сбой (не дельта задачи):
tests/api/test_modeling_workflow.py::test_workflow_rejects_catalog_
only_model_instead_of_fabricating_metrics падает и на чистой базе
a679a78 (worktree-проверка) — сообщение гейта применимости в среде
«не реализован; фиктивные метрики запрещены» вместо ожидаемого текста
матрицы применимости.

### Роуты не затронуты
Фактическая ASGI-сверка PASS: actual 288 = inventory 288, bindings
292, entries 678, added/missing пусты (protocols/
check_routes_evidence.txt; exit 0; известный аддитивный набор
ADMIN-RESOURCES — прежний, existing_route_semantics_preserved). Ни
одного нового URL/метода/параметра; дельта HTTP — только опциональные
поля ответа прогноза с дефолтами. AUTH-00: новых discovery-surfaces
нет; дельта inventory.json/md — только отпечатки изменённых
источников и номера строк evidence (роуты/обработчики/политики без
изменений); fingerprints обновлены inventory.py --write, --check PASS
(288 API/678 entries); policy_review.json +16 reviewed_sources
точечной дельтой (модуль/канон/тесты/фикстуры/workflow/ADR/акт/
local_gates); unittest auth00 63/63 OK; auth00-гейт целиком — INDEX-
parity FAIL по определению (дельта задачи не staged — правило
поставки; staging тимлидом: git add --pathspec-from-file=
scripts/svis08/files.txt), зафиксировано, не переписывалось.

Гейты: новый default svis-modeling (unittest + 2 Jest-сюиты) после
svis-eda, зеркальный CI .github/workflows/svis_modeling_sources.yml
(Ubuntu/Windows), docstring/local_gates.py обновлены. Гейт локально
PASS (21.9 c); семья SVIS + pgv-png-overflow + admin-resources —
отдельным прогоном (см. protocols/gate_family.txt).

### Финал поставки
ADR docs/svis08_modeling_sources_adr.md; SOURCE-акт
scripts/svis08/source_act.md; evidence в scripts/svis08/protocols/.
Пересборка образов на VM ТРЕБУЕТСЯ: изменён runtime api
(apps/api/routers/forecasting_session.py, schemas.py,
visual_producers.py, scientific_modeling_meta.py) и web-бандл
(packages/ui компоненты + lib/forecasting.ts в standalone/embedded) —
команды docker compose build api web + up -d api web в чате и
VM_COMMANDS_SVIS08.md (в пакете и чате); renderer/postgres/caddy не
менялись. Task-only ZIP по scripts/svis08/files.txt выложен в
download/ (crc+побайтная сверка pack_zip.py; SHA256 в чате и
pack_zip_report.json); commit/push/VM secrets не выполнялись.

### Поставка (факт, 2026-12-02)
После гейтов пойман и исправлен TS-тип (mase_score допускает null в
строках таблицы; график использует отфильтрованные chartRows;
payload-каст в tooltip сужен) — npm run typecheck:all PASS; затронутые
сюиты перепрогнаны (104 PASS), инвентарь --write/--check PASS,
check_routes exit 0, гейт svis-modeling PASS (22.2 c). Финальный ZIP:
download/cisstat-svis08-modeling-sources.zip — SHA256
a8736573c32ad8fdcdd9049f0402e1aff0302b8a18c11c8726f07f6b27f210f2,
38 файлов, 431925 байт, CRC+побайтная сверка OK
(pack_zip_report.json); копия выложена в пирируемую директорию
/home/z/my-project/download/.

---

## Task ID: SVIS-09 — Freeze точного принятого источника и совместимость истории (02.12.2026)

База main@e23d90c (SVIS-08), клон-синк по прямому указанию тимлида;
работа в рабочем дереве клона, INDEX/HEAD/refs не изменялись, commit/
push и извлечение VM секретов не выполнялись. AGENTS.md соблюдён:
проектирование → точки изменения → риски → TDD RED→GREEN → AUTH-00/
роуты → регрессии/сборки → task-only ZIP → worklog13.

Реализована FREEZE-вертикаль (план upgrade_science_visual.md §6
SVIS-09, DoD построчно закрыт в scripts/svis09/source_act.md):

**Response-bound клиент (строка 1)**: identity показанного frozen
результата (result_ref/context/data_revision/digest) захватывается В
МОМЕНТ ПОКАЗА — один GET /visual-sources на остановку «Загрузка»
(TsAnalysisUpload, эффект от uploadData), карта view→identity;
кнопки (10 точек остановки) переиспользуют сохранённое через
sourceIdentity; клик не делает свежего «доказательства показа»
(wiring-тест: один запрос /visual-sources на показ, после клика — по
прежнему один). Resolved display selection (subview/series/entity/
window/sort/filter) — проп selection кнопки/ChartScope, сериализуется
в POST body.selection; chart-виды остановки передают
{selected_column}. Неудача захвата — честный legacy-поток без
result_ref (wiring-тест).

**Проверка связей ДО создания артефакта (строка 2)**:
request_visual_export валидирует selection на allowlist вида
(view_params ∪ аддитивный site.display_selection; неизвестный ключ —
422 invalid_selection unknown_selection, значения — скаляры) ДО
resolve/build; ранняя сверка expected_context_id/expected_data_revision
клиента с ЗАФИКСИРОВАННЫМ результатом (PrintContextConflict → 409
context_changed; HTTP-тест: 409 и _snapshot_count()==before — ни
одного нового артефакта, гонка старого UI не связывается с
«последним» чужого ответа); result_ref несуществующего ответа —
честный 409 source_unavailable (НЕ тихая привязка к «последнему»);
авторизация — по-прежнему первый шаг (R09).

**Версионированный print identity (строка 4)**: pgv.print_identity/2
— канонический payload из view_id/result_ref/content digest/ПОЛНОГО
sha256 экранного SVG (усечённый префикс PGV-10 убран из identity)/
profile_id/selection/digest закреплённой renderer-среды/
presentation+builder+layout versions (visual_print_snapshot/1 ·
visual_exports/2 · print_schema/1:profile); producer-key v2
pgv.print_snapshot:v2:{view}:{identity_digest}; повтор идентичного
запроса не создаёт дубль (HTTP-тест: один snapshot/revision на два
POST); identity вшита в снапшот (result.print_identity +
renderer_env.env_digest). DoD-тесты: A4 после figure → другой
снапшот (profiles == {figure-landscape, a4-portrait}); изменение
selection → другой снапшот; hidden series (иной SVG) → другой
identity; другой content digest → другой identity.

**Совместимость истории (DoD)**: payload БЕЗ print_identity даёт
прежний producer-key байт-в-байт (LegacyProducerKeyCompat:
pgv.print_snapshot:{view}:{digest}[:svg16]); historical v1 — РЕАЛЬНАЯ
сборка прежним составом (старая сигнатура builder'а) + freeze: v1-
снапшот байт-в-байт тем же после v2-экспортов, прежний ключ находим
(find_by_producer), current-session fallback отсутствует; честная
binding-метка в снапшоте: response_bound (клиент назвал result_ref) /
latest (legacy-клиент) — не притворная.

**Полнота frozen снапшота (строка 3)**: warnings — из frozen факта
ответа; counts/legend_ordering — честный lift из frozen data
(отсутствие — {}/None, не фабрикация; секция recharts — string[] по
печатному контракту, заполняется из данных); provenance —
{execution_ref, producer_origin, dataset_fingerprint} из durable-
фактов (refs результата SVIS-02 → dataset запуска → None); реальные
timestamps сохранены; computed_at unknown не заменяется временем
экспорта (контрактный тест: computed_at=None + reason, render_
requested_at отдельный факт). Клиент-контракт аддитивен:
RequestVisualExportInput += resultRef/expectedDataRevision/selection
(пустые не сериализуются — legacy-совместимость контрактным тестом);
captureVisualSourceIdentity — честное null.

### TDD
RED сохранён: red_evidence_python.txt (ImportError слоя identity),
red_evidence_http.txt (8 failures ровно на отсутствующих механизмах:
дубль профиля/selection как «тот же» снапшот, отсутствие валидации
selection, отсутствие binding/identity/warnings/provenance в
снапшоте), red_evidence_jest.txt (TS2305/TS2353 на отсутствии
captureVisualSourceIdentity/resultRef), red_evidence_jest_wiring.txt
(отсутствие captureIdentity/selection props). GREEN: tests/unit/
test_svis09_print_identity 27/27; tests/api/test_svis09_export_
binding_http 11/11 (полный HTTP-контур POST /visuals на изолированной
среде: сид run/session + freeze + клиент с session-cookie); Jest
visualExports.svis09.test.ts + svis09-export-wiring.test.tsx 9/9.
Регрессии: pgv10/11/12+auth09 122/122 (v2-identity не ломает прежние
потоки); смежные Jest-сюиты 30/30; typecheck:all PASS. В процессе
GREEN пойманы и исправлены: getattr на dict вместо .get() (provenance
dataset_fingerprint), порядок инициализации artifact_refs, try-блок
канонизации, фикстура legacy v1 (валидатор persist применяется и к
историческим payload — честная сборка прежним составом вместо
подделки). Средовой: полный test:ci/семья гейтов в песочнице — см.
protocols/ (SIGKILL воркеров при параллельном прогоне — серийный
перепрогон).

### Роуты не затронуты
Фактическая ASGI-сверка PASS: actual 288 = inventory 288, bindings
292, entries 678, added/missing пусты, exit 0 (protocols/
check_routes_evidence.txt; известный аддитивный набор ADMIN-RESOURCES
— прежний, existing_route_semantics_preserved). POST
/v1/documentation/runs/{run_id}/visuals расширен АДДИТИВНО
опциональным полем запроса selection (result_ref/expected_data_
revision существовали; новых URL/методов нет). AUTH-00: fingerprints
обновлены inventory.py --write (--check PASS, 288 API/678 entries);
policy_review.json +9 reviewed_sources точечной дельтой; unittest
auth00 — в полном прогоне семьи; INDEX-parity auth00 — по определению
при staging тимлида (git add --pathspec-from-file=scripts/svis09/
files.txt), зафиксировано, не переписывалось.

Гейты: новый default svis-freeze после svis-modeling (unittest + 2
Jest-сюиты), зеркальный CI .github/workflows/svis_freeze.yml
(Ubuntu/Windows), docstring/local_gates.py обновлены. Гейт локально
PASS (2.9 c); семья SVIS + pgv-png-overflow + admin-resources —
protocols/gate_family.txt.

### Финал поставки
ADR docs/svis09_freeze_adr.md; SOURCE-акт scripts/svis09/source_act.md;
evidence в scripts/svis09/protocols/. Пересборка образов на VM
ТРЕБУЕТСЯ: изменён runtime api (visual_exports/visual_artifacts/
routers/documentation) и web-бандл (lib/visualExports.ts,
VisualExportButton, TsAnalysisUpload) — команды docker compose build
api web + up -d api web в чате и VM_COMMANDS_SVIS09.md (в пакете и
чате); print-renderer/postgres/caddy не менялись. Task-only ZIP по
scripts/svis09/files.txt выложен в download/ (crc+побайтная сверка
pack_zip.py; SHA256 в чате и pack_zip_report.json); commit/push/VM
secrets не выполнялись.

### Поставка (факт, 2026-12-02)
Гейты: svis-freeze PASS 2.9 c; семья SVIS + pgv-png-overflow +
admin-resources 12/12 PASS (protocols/gate_family.txt). Полный Jest
test:ci параллельно: 3514 passed; 1 «отказ» DocumentationWorkspace и
6 сьютов SIGKILL — под давлением памяти песочницы; СЕРИЙНО все 7
сюит PASS (43/43; DocumentationWorkspace 19/19 — в том числе на
чистой базе e23d90c через worktree — не дельта задачи). red_evidence_
python воспроизведён на чистой базе e23d90c (worktree; ImportError
слоя identity). Финальный ZIP: download/cisstat-svis09-freeze.zip — 31 файл,
CRC+побайтная сверка OK (SHA256 в чате и pack_zip_report.json —
работлог самореферентно SHA не содержит); копия выложена в пирируемую
директорию /home/z/my-project/download/.

### CI-фикс раннера гейта (факт, 2026-12-02, повтор)
Локальный гейт был зелёным, CI (Ubuntu+Windows, svis_freeze.yml) упал
на шаге unittest. Причина ДВОЙНАЯ и обе части честно исправлены:
(1) workflow ставил только requirements.txt + apps/api/requirements.txt
-- pytest (в requirements-dev.txt) в CI отсутствовал, а pytest-версия
HTTP-сюиты импортировала pytest на верхнем уровне -> ImportError ->
unittest ERROR на обоих рантаймах (прецедент auth07.yml ставит и
requirements-dev.txt); (2) глубже: HTTP-сюита была pytest-стиля
(plain-классы с fixtures), а гейт гоняет unittest-раннер -- она
МОЛЧА НЕ СОБИРАЛАСЬ им даже локально (Ran 27, 0.02 c -- скорость и
совпадала с подозрительно быстрым CI). Конвенция SVIS-06/07/08:
HTTP-сюиты гейтов -- unittest.TestCase БЕЗ pytest. Исправление:
tests/api/test_svis09_export_binding_http.py переписана в unittest-
TestCase с полной изоляцией durable-слоя в unittest-стиле (временный
CISSTAT_DATA_DIR + save/restore env + сброс всех store'ов вокруг
каждого теста -- unittest-перенос паттерна PGV-10), те же 11
HTTP-тестов того же покрытия (DoD построчно, source_act.md без
изменений); .github/workflows/svis_freeze.yml дополнен requirements-
dev.txt (прецедент auth07.yml). Гейт svis-freeze теперь РЕАЛЬНО
собирает HTTP-сюиту: Ran 38 tests (27 unit + 11 HTTP), PASS 7.4 c
(было 2.9 c с молчаливым пропуском). Runtime api/web НЕ менялись --
пересборка образов на VM НЕ требуется; дельта -- только тесты и
workflow. Windows-гигиена: без POSIX-специфики (tempfile/os.environ
save-restore, пути через os.path.join); py-file без pytest-импорта.
Семья SVIS + pgv-png-overflow + admin-resources -- protocols/
gate_family.txt. Финальный ZIP: download/cisstat-svis09-freeze.zip
(обновлён; SHA256 в чате и pack_zip_report.json); commit/push/VM
secrets не выполнялись.
AUTH-00-дельта CI-фикса: правка .github/workflows/svis_freeze.yml
(+ requirements-dev.txt) сменила sha256 источника в корпусе
фингерпринтов inventory -- докоммиченный inventory.json дрейфовал
(check_routes pgv-png-overflow/admin-resources честно красные).
Регенерация inventory.py --write (--check PASS: 288 API/678 entries);
оба check_routes exit 0 (added/empty -- известный аддитивный набор
ADMIN-RESOURCES, existing_route_semantics_preserved). Урок: любое
изменение файла из корпуса fingerprint (workflow/скрипты/роуты)
требует inventory --write до пуша.

## Task ID: SVIS-10 - общий печатный presenter и устранение потерь моста (2026-12-02)

Синхронизация до main@89b382800ff3cf1d82fdc7b720457953bac1b819 в отдельном
checkout; прежние рабочие изменения сохранены. Изучены PGV runtime/spec,
upgrade_science_visual.md, документация SVIS-04/09 и хвост журнала.
Проектирование/риски: docs/svis10_shared_print_adr.md, проверка DoD и границ —
docs/svis10_source_act.md. AGENTS: design → RED → реализация → GREEN →
AUTH00/routes → renderer/typecheck/обе production builds → task-only ZIP.

Новая ветка pgv.print_presenter/2 и pgv.render_payload/2 передаёт точный
spec секций и frozen shared models; renderer сверяет их с snapshot до SSR.
V01 builder visual_exports/3, P01/P02 pgv.passport_documents/4; identity
учитывает presenter/notice. v1 не мигрируется; его SSR на трёх baseline
fixtures побайтно совпадает с renderer исходного89b3828. Основной Git index,
HEAD/main не изменены; commit/push не выполнялись.

Print использует реальные общие TimeSeriesLineChartBody/ScientificChart и
чистые table/heatmap VM с фиксированными dimensions, явным8.5pt и стабильными
IDs. Исправлен null gap в общей scientific VM; оси не обрезаются у границ.
Таблицы — actual column IDs, row labels, units/precision/NA без static-headings
подстановки. Preview head/tail сохраняет покрытие без дублей. Матрицы —
fixed domain/center/palette и общие screen/print color policies; NA не0.
Pearson/Spearman сохраняются из одного фактического ответа, UI передаёт
resolved method; старый Pearson-only снимок не выдаётся за Spearman.
Источник больше не заменяет неизвестные пары нулём. HTTP PNG/ZIP возвращают
правильную wire-version; readiness перечисляет обе поддержанные версии.
VM acceptance допускает v2 лишь с точным presenter/notice без ослабления
pixel/OCR gates. Recharts2.15.4 добавлен в runtime renderer; Docker копирует
общие components и проверяет require compiled renderer после production prune.

Platform notice — точный канонический текст/версия в новых снимках,
отдельный блок рамки до header, включая headerMode=none. Измеряемая пагинация
резервирует его на каждой странице; не создаёт лишний scientific unit.
В native P01:60 метрик +2 content gaps →4 страницы; P02:60 метрик →3 страницы;
каждая метрика ровно раз, notice по разу на каждой физической странице.

RED: исходный мост из git show воспроизвёл C (2 headings на4 cells) и D
(потерянный frozen domain[-1,1]); отдельные behavioral RED подтвердили
Pearson−0.2 вместо Spearman+0.6 и неверный HTTP wire header. Контракты нового
presenter отсутствовали на базе (ImportError/TS2307). Все соответствующие
GREEN сохранены в scripts/svis10/protocols/.

Проверки на Node22.23.5/Python3.12: штатный полный PGV1314 local CI —
10 checks PASS (Python168, print Jest422, typography, Windows-parity oracle,
routes, inventory, typecheck, renderer и production embedded/standalone).
Адресный Python304 PASS,257 subtests, skips0. svis-print, svis-primitives,
svis-upload-source, svis-eda, svis-freeze и svis-print-native PASS. Новый
workflow Ubuntu/Windows; Chromium явно устанавливается для native Ubuntu.
Exact PGV1314 catalog414→422: только реальные8 новых case IDs, без удаления
старых. Корпуса пересекаются; количества не суммируются.

Native: реальный Python → compiled htmlWorker → JS-off Chromium143.0.7499.0,
13 сценариев (11 форм /16 PNG страниц +2 ожидаемых overflow), детерминированные
SSR/PNG, pHYs300ppi, signed/NA/multi-series/table/mixed, A4 portrait/landscape,
unknown units, zero network, frozen input не меняется. Host browser —
отдельная тестовая установка, production pin1200 и sandbox не менялись.
DOM/PNG и физические шрифты проверены; это не production/VM сертификат.

Роуты: пути/методы не добавлены и не удалены; check_routes288 API /
292 bindings /678 inventory entries, added=[]/missing=[]. У существующих
renderer readyz/render дополнены version metadata; AUTH00 policy review и
source fingerprints обновлены. Strict INDEX проверяется в отдельном index,
без staging рабочего index. DDL/ACL/quota/holds/settlement/retention не менялись.

Известная граница rollout: полный новый timeseries template не вмещается в
малый default figure-landscape → честный413 вместо обрезки. Public rollout
нужно объединить с SVIS-11 (выбор/default A4, композиция35–40%, metadata);
A4 в проверенном корпусе проходит. Другие SOURCE-семейства остаются frozen
SVG passthrough с сохранённой metadata; их полная shared-миграция не заявлена.

Поставка: download/cisstat-svis10-shared-print.zip — только файлы текущей
задачи; полный перечень scripts/svis10/files.txt, включая этот журнал,
ADR/акт, CI/native/RED→GREEN evidence и синтетические PNG. Требуется coherent
пересборка API/web/renderer одной будущей ревизии; команды подготовки в
чате и docs/svis10_vm.md, переключение production после SVIS-11/native
acceptance. Docker/VM/PG16/18/native Windows/live datasetup.ru не выполнялись;
секреты VM не извлекались.

### 2026-12-03 — SVIS-10 hotfix01: полный Jest / DKT-3

Локальный прогон тимлида: все гейты до общего Jest PASS, затем DKT-3
отклонил EdaFeatureSelectionOverview.tsx за цитированный hex в цвете NA.
Приложенный auth00(10).log был зелёным (63 теста + INDEX parity);
фактический failing Jest summary получен отдельно. Дефект внесён мной в
SVIS-10: узкие SVIS/PGV проверки не включали общий DKT-3 invariant.

Воспроизведение на точном составе ранее выданного ZIP, Node22.23.5:
310 suites,3567 test IDs;3564PASS,1FAIL,2SKIP. Единственный FAIL совпал с
Windows-отчётом пользователя. Усилен существующий EDA-тест роли текста NA:
до исправления адресный корпус дал2FAIL/21PASS (DKT-3 и ожидаемая NA-role).

Решение: литерал заменён на существующую CHART_VARS_LIGHT["chart-axis"].
NA-ячейка имеет фиксированную светлую заливку sourceHeatmapColor, поэтому
светлая текстовая роль сохраняет контраст и в тёмной теме страницы.
Данные/выбранный Pearson-Spearman/NA/domain/freeze/print не менялись;
новых palette tokens и DKT-3 whitelist entries нет. Компонентный тест
проверяет роль NA до и после переключения метода. Existing DKT-3 suite
добавлен в svis-print; scripts/local_gates.md дополнен этой зависимостью.

GREEN: адресный корпус23/23, полный npm run test:ci —3565PASS,0FAIL,2SKIP,
309PASS suites/1SKIP suite. Сопоставлены точные3567 test IDs и набор skips:
без удаления/переименования/новых skips. Старые2SKIP — намеренно отключённые
RED cases scripts/pgv10cert/test_p10cert_red_evidence.test.ts, не менялись.
SVIS-print:51 Python +70 Jest +renderer build PASS. AUTH00 unit63/63 PASS;
check_routes288API/292bindings/678entries, added=[]/missing=[].
Typecheck обоих приложений и production embedded/standalone проверены.
Strict INDEX проверяется отдельным временным index поверх полного SVIS-10;
рабочий index/HEAD не меняются. Маршруты/DDL/ACL/квоты не затронуты;
inventory.json и policy_review.json обновлены по новым source fingerprints.
Markdown-карта inventory.md байтово не изменилась и в hotfix не включается.

Поставка: download/cisstat-svis10-hotfix01-dkt3.zip, только дельта поверх
уже применённого ZIP SVIS-10. Перечень/порядок применения:
scripts/svis10/hotfix01/files.txt и README.md. После распаковки заново
индексировать ВСЕ файлы hotfix, включая maps, затем прогнать
svis-print,auth00,jest. Основной ZIP SVIS-10 повторно поверх hotfix не
распаковывать. Commit/push/VM действия не выполнялись; согласованный
порядок остаётся SVIS-10 → SVIS-11 → coherent release трёх образов.

---

## Task ID: SVIS-11 - A4 portrait и понятные метаданные PNG/Документов (2026-12-03)

База main@e37a3227ab992061b60d8332937716ced9638deb — опубликованный SVIS-10
с DKT-3 hotfix, CI зелёный по сообщению тимлида. Работа в отдельном checkout,
старый checkout не перезаписывался; commit/push и VM-действия не выполнялись.
Проектирование/точки изменения/риски: docs/svis11_design.md, акт:
docs/svis11_acceptance.md, VM: docs/svis11_vm.md. Спецификация SVIS-11
снабжена ссылкой на реализацию и её границы.

Новые листы по умолчанию A4 portrait2480×3508 /300ppi; explicit landscape/
figure сохранены. Выбор в V01 и P01/P02 передаётся явно и сохраняется в
ревизии. TS catalog/JSON twin/API POST defaults/application revision factory
синхронизированы. Старый SQL default и legacy row fallback оставлены для
исторической семантики; новые INSERT явно передают профиль, DDL не нужна.
Версии science_sheet/1 и science_metadata/1, V01 builder4/P01-P02 builder5
и caption facts в identity исключают reuse прежнего input под новым layout.

Шапка V01: название результата, датасет/безопасный источник, исследуемый
признак и units, «Структура данных», date/entity, observed/displayed period
и лестница counts. Observed границы сохраняются у source до LTTB, не
выводятся по ограниченной выборке; неизвестное не заменяется нулём/выдумкой.
Нет producer_not_reported/context/selected_column=… в главных метаданных.
Метод/существенные параметры/ограничения и разные даты — в подвале;
полный raw metadata JSON сохранён. Источник file не выдается за доказанный
первоисточник по названию файла.

Имена V01 берутся из frozen SavedVisualResponse/durable refs. Для новых
паспортов science_facts фиксируются при capture, проходят serialization,
promotion/history/comparison; export не читает имя из будущего состояния
Session. Старые паспорта без этих фактов остаются с честным отсутствием.
Новые P01/P02 получают человекочитаемые шапки и выбор A4 portrait/landscape;
научные группы/изменения/confirmation сохраняются.

Одиночный series plot-frame с осями37.5% A4, легенда отдельно; почти вся
полезная ширина, поля12mm, ticks/notice8.5pt. Новый frame связывает светлые
chart variables — нативный просмотр выявил отсутствующий контекст цвета
у серверного common chart; цвет реальной линии и swatch теперь совпадает.
Это подключается только по новому layout marker, прежний SSR сохранён.
Таблицы делятся по целым строкам, матрицы — читаемыми полосами столбцов с
единым domain/NA и повторяемой шкалой в thead, mixed — по секциям. V01 wire2
допущен к bounded measured page sets с прежними hash/source/ref проверками.
Невместимая строка/блок/малый figure и page budget дают честный отказ без
скрытого уменьшения шрифта, обрезания или fallback профиля.

«Документы»: понятные подписи frozen profile, PNG preview того же rendition,
ZIP preview из JSON той же ревизии; несовпадение профиля metadata не
перемаркировывается. JSON доступен отдельно. Повторный export в другом
формате создаёт соответствующую ревизию, не меняет готовый документ.

TDD RED: отсутствующий новый модуль/default/profile selector, затем native
контур выявил прежнее ограничение page-set только P01/P02 и реальный compact
overflow. GREEN адресных контрактов и полный Jest сохранены в
scripts/svis11/protocols/. Полный Jest3573PASS/0FAIL/2 прежнихSKIP,312 suites
(311PASS/1SKIP). Точный case parity3567→3575:8 новых tests, один default-test
переименован, старые2SKIP неизменны;4 DKT-5 machine-path names нормализованы.
DKT-3 whitelist не расширялся. PGV1314 exact catalog422→428:6 новых cases,
одно переименование, без удаления проверок; Python denominator168 прежний.
Адресный durable/history/HTTP/новая политика106PASS; старые корпуса
пересекаются и не суммируются.

Native Python builders → compiled htmlWorker → JS-off Chromium143.0.7499.0:
16 сценариев/26 PNG страниц,12 новых архивов (24 страницы) проходят настоящий
API validator; foreign frozen revision/source refs отвергаются у каждого.
Проверены95 строк,48 ячеек/24 столбца,60 метрик, повтор headers/scales/notice,
детерминизм PNG/SSR, zero network, pHYs11811=300ppi, freeze input неизменен.
Small926×354/large1848×720 source даёт одинаковые PNG. Ожидаемые отказы:
compact figure, huge indivisible row и page cap. Сохранены примеры PNG.
Семь исторических v1/v2/P01/P02 форм побайтно совпали с отдельно compiled
базойe37a322. Прежний полный native SVIS-10 gate также PASS.

Роуты:288API/292bindings/678inventory entries/4renderer routes;
added=[]/missing=[]. URL/HTTP-методы не добавлены/удалены, контракт двух
существующих POST меняет default, timeseries DTO аддитивно получает три
поля coverage. AUTH00 review/maps обновлены; strict INDEX — в отдельном
временном index, основной index/HEAD сохранены. ACL/DDL/quotas/settlement/
uncertain holds не менялись. Добавлены default svis-sheet и отдельный
svis-sheet-native, CI Ubuntu/Windows + native Linux.

Docker/VM/PG16/18/native Windows/live datasetup.ru здесь не выполнялись.
Потребуются API/web/renderer одной будущей committed ревизии и полный
coherent release/candidate/drain/apply по docs/pgv13_release.md. Старые
готовые формы не мигрируются. Полная миграция всех source-сцен и паспортная
matrix не выдаются за результат SVIS-11; соответствующие следующие задачи
плана сохраняются. Секреты VM не извлекались.

Полный source-bound PGV1314 local CI завершён PASS:10/10 checks, Node22.23.5,
Python168 (51 subtests), print Jest428, typography18, CP1252 filesystem parity,
AUTH00 routes/inventory, typecheck и production embedded/standalone builds.
Результаты/логи/проверяемые source fingerprints — scripts/svis11/protocols/ci/.
`PGV-13/14 task_certification=false`: локальный CI не подменяет VM сертификат.

Финальный default local_gates: 51/51 PASS, включая повтор полного
Jest3573PASS/0FAIL/2 прежнихSKIP, AUTH00 63 tests + strict INDEX parity.
Чистый archive базы + наложение дельты: inventory/routes PASS. Рабочий
index сохранён (before/after SHA256 совпадают).
Поставка: download/cisstat-svis11-a4-science.zip; полный перечень
scripts/svis11/files.txt. В ZIP только дельта задачи относительноe37a322;
data/artifacts/objects и установленные зависимости не включены.

---

## Task ID: SVIS-11 - релиз46327a3 развёрнут на VM (2026-12-03)

По переданным тимлидом выводам bash-команд завершён coherent release
API/web/renderer ревизии46327a3ad9f4421f98790b74e1af28d578c7df78,
tree5c11835ee0c9428e860b36f19f9c0c034d85f35b. Bundle:
/opt/cisstat/releases/svis11-46327a3-20261203T104511Z, release12154a8956f7.
Полный акт/точные image IDs/границы: worklog/svis11_vm_2026-12-03.md.

Хостовый Python не имел pydantic: check_routes выполнили на committed
Git archive в отдельном API-image контейнере (288API/292bindings/678entries,
added=[]/missing=[]). AUTH00 HEAD-parity608 surfaces PASS. Первый capture
выявил API без IPC mount при UDS renderer. Внешний baseline-link-repair.json
сохранил текущие API/web image IDs, восстановил RO+nocopy/GID10001 связь с
прежним renderer volume32b20b8b1929. Пробный UDS HTTP200 и Compose config
прошли до применения. После разрешённого оператором перезапуска capture
с transport=uds сохранил настоящий baseline; guard не обходили.

До рестарта read-only SQL: workers queued0/running0/uncertain1;
documents queued0/rendering1. Тимлид подтвердил принадлежность исследований
и разрешил перезапуск. Ручной сброс state/удержаний не выполнялся; последнее
состояние старого uncertain отдельно не проверялось.

Собраны и проверены три immutable новых image; A/B четырёх arms дал
CHROOT_RULE_CANDIDATE. Кандидат прошёл native/API-image/UDS, SIGKILL и
force-recreate, recreate_verified=true. Дополнительно12 frozen новых форм
SVIS-11 (24 страницы) прошли реальный renderer и API page-set validator:
A4/landscape, длинные подписи, выборка, unknown units, таблица5страниц,
матрица, multi/mixed, P01/P02. Small/large-screen PNG побайтно совпали.
Evidence: bundle/svis11-candidate-i0f1fzik/report.json и сами PNG/ZIP.

Preflight и apply --quiesced PASS. Production API healthy, web running,
renderer healthy; production IPC=cisstat_renderer_ipc_12154a8956f7.
Live native readiness/readonly/cancel/deadline/request_cap/lifetime_lock
PASS;3 legacy PNG hashes совпали с candidate/recreate. PID512/peak150,
memory2GiB, OOM/kill/PID max-events0, parent hardening и TCP closed PASS.
Public web HTTP200 и api /health HTTP200. Секреты VM не извлекались.

Необходимо сохранять baseline-link-repair.json вместе с base stack и
stack.json (в указанном порядке) для дальнейших API/web recreates;
renderer — base+renderer.json с project=deployment. Base-only up повторит
потерю IPC. Bundle, rollback inputs/images/volumes сохраняются. Новых DDL
миграций SVIS-11 нет. Старые candidate-проекты не удаляли.

Это акт технического развёртывания, а не PGV13/14 visual/OCR certificate:
pgv13_certified=false остаётся корректным. User-session export и визуальный
осмотр реального PNG после обновления ожидают пользовательской проверки.
Новых изменений runtime/роутов этим журналом не вносится. Commit/push агент
не выполнял. Поставка журнала: download/cisstat-svis11-vm-worklog-46327a3.zip.

---

## Task ID: SVIS-11.1 — приёмка метаданных исходного ряда (03.12.2026)

База main@2f6b86e8f3740d0f9acd35acfd5c29f8844bc020. План/риски до
реализации: docs/svis11_1_design.md. Обнаруженные на PNG проблемы исправлены
в source→freeze→print, а не заменой unknown на догадки в шаблоне.

Четыре действующие CSV-карточки передают demo_id/demo_version через прежний
multipart upload. Серверный reviewed catalog проверяет id/version/filename/
SHA256 до мутации сессии. Обычная загрузка совпадающих байтов/имени остаётся
file. Для forecast_monitor_n150 автором каталога явно объявлены display name
«Синтетический показатель», единицы «усл. ед.» (не выведены из значений).
Генерация календарных дат явно UTC, hash parity проверяется также на DST host.

Eager и lazy freeze используют один deep-copy сохранённого ответа/метаданных.
Новый result_ref включает svis.source/2 facts (dataset identity/column values);
метаданные меняют идентичность даже при прежних числах, повтор идемпотентен.
Прямой legacy ref сохраняет старую формулу. Old artifacts не переписываются,
export не читает актуальные описания сессии. На графике/в caption/section spec
согласованы display label, техническая колонка, units, axes и legend.

Producer простого ряда фиксирует время формирования представления отдельно
от computed_at метода/capture/print request. None computed_at остаётся None.
Caption policy svis11.1/1 и print builder visual_exports/5 предотвращают alias
со старой печатью. UTC calendar ticks новых рядов приходятся на месяцы/годы,
историческая fixed-ms политика остаётся для старых frozen данных.

Session JSON сохраняет авторскую декларацию; per-run sidecar с привязкой к
fingerprint сохраняет исходное происхождение при restore. Ручная повторная
загрузка того же файла не меняет другой run. Повреждение per-run source даёт
409, а не угадывание происхождения. Legacy без sidecar читает прежние правила.
Дополнительный source sidecar находится в прежнем private uploads storage,
самостоятельных HTTP/authorization boundaries не добавляет.

TDD RED сохранён; 8 новых реальных HTTP/source проверок GREEN, UI click→
FormData/CSV, UTC/DST/catalog/caption/calendar/malformed policy проверки GREEN.
Native: реальный multipart→producer→durable result→HTTP export→compiled
htmlWorker→JS-off Chromium:147 точек/3 разрыва, имя/demo/усл.ед./раздельные
даты, календарные ticks2014…2024,2480×3508/300ppi,plot35–40%, no overflow/
network, deterministic PNG. PNG просмотрен. 15 исторических SSR v1/v2/
science sheet/P01/P02 совпадают с чистой compiled базой побайтно. Вся прежняя
native family:16 cases/26 страниц, включая ожидаемый figure-overflow отказ;
12 научных page sets приняты Python API validator с tamper rejection.

Новых URL/HTTP methods/permissions нет. Контракт internal/public POST upload
расширен optional form fields, GET timeseries — display_name/time_axis_policy.
AUTH00 existing storage:datasets review, maps/fingerprints и local_gates.md
обновлены; check_routes288API/292bindings/678entries, added=[]/missing=[].
CI Ubuntu/Windows svis-sheet и native Linux job наследуют новые регрессии.

Отдельный старый PGV03 cert corpus:10 прежних failures/17 skips воспроизведены
на чистой базе (старые48/20 adapters/data-slices); этот архивный корпус не
объявлен PASS и его coverage не ослаблена. Один затронутый ref-oracle обновлён
под явную source identity. Текущие required gates проверяются отдельно.

Поставка/полный перечень — scripts/svis11_1/files.txt и delivery.json;
код/план/акт/VM runbook/протоколы — только дельта задачи. Установленные
зависимости и data/artifacts/objects не входят. Новых DDL нет. Нужны три
coherent API/web/renderer image и штатные candidate/recreate/live checks;
старые overlays/IPC volumes сохранить, base-only compose up не использовать.
SVIS-12/13/16 и PGV13/14 VM certification задачей не закрыты. Commit/push и
VM rollout агент не выполнял, секреты VM не извлекались.

Итоговый default local_gates:51/51 PASS. Полный Jest3581PASS/0FAIL/2 прежних
SKIP,313PASS suites; renderer build/typecheck PASS. AUTH00 strict отдельного
INDEX:608 discovery surfaces, full reviewed inventory/source parity PASS;
исходный рабочий index сохранён. Локальные проверки не подменяют live
PostgreSQL/VM certificate. После последнего LF-уточнения выполняется отдельный
полный source-bound PGV1314 CI proof; результат и archive-overlay proof — ниже.

Заключительный source-bound PGV1314 proof выполнен последовательно:10/10
checks PASS, Python168/print Jest428, typography18, CP1252 parity, обе
production web builds, renderer/typecheck/routes/inventory. Полные исходные
fingerprints/протоколы — scripts/svis11_1/protocols/ci/. Дополнительная
параллельная попытка пересеклась с typecheck:clean (.next) и повторена без
параллельных сборок; её FAIL не выдаётся за product failure или PASS.

Чистый archive2f6b86e + ZIP: inventory/check_routes PASS. Финальный manifest
проверен по перечню файлов/CRC/SHA256, original INDEX byte-preserved.
Поставка: download/cisstat-svis11-1-source-metadata.zip (один архив), план,
акт, VM runbook, полный worklog13, code/tests и проверенный пример PNG внутри.

---

## Task ID: SVIS-11.1 — релиз 60d6176 развёрнут на VM (03.12.2026)

По выводам команд тимлида завершён coherent release
60d61768f8b0d588352682e7ae239cbe4e4f95f1,
treebdcb06dfcf0bf9c077eae1de7e48d7194207eacd. Bundle:
/opt/cisstat/releases/svis11-1-60d6176-20261203T152343Z, release0c22575f671c.
Полный акт/image IDs/границы: worklog/svis11_1_vm_2026-12-03.md.

AUTH00 HEAD608 surfaces PASS; три новых immutable образа собраны из одной
ревизии. Capture сохранил действительный UDS baseline без ремонта topology.
Новый image A/B дал CHROOT_RULE_CANDIDATE. Candidate native первая попытка
FAIL(api_png_roundtrip,RendererClientError) сохранена в candidate-first.json;
причина точно не установлена. После точечного /readyz200 отдельный
candidate-first-retry.json PASS. SIGKILL/force-recreate кандидата + /readyz200
и candidate-recreated.json PASS, recreate_verified=true.

Перед apply read-only SQL: workers queued0/running0/uncertain1;
documents queued0/rendering1. Детальная выборка — один исторический render
от27.11, worker7460b45f-a302-470b-8d02-8c96bf33d43d / document
djob-e574b0181b7e4c2983f9ad0259f265d2. Lease не считали stop proof;
ручного settlement/сброса удержаний не было. После apply эту запись отдельно
не перечитывали. Перезапуск в рамках согласованного rollout.

Preflight/apply PASS; затем отдельно сверены реальные production images
(APIc00f854…,webffe65eb…,renderer14d9d224…). API/renderer healthy,
web running. Live API→UDS→renderer, RO IPC/UID/GID/modes/parent hardening/
TCP closed/lifetime lock/cancel/deadline/request_cap/PNG300ppi PASS.
Production IPC=cisstat_renderer_ipc_0c22575f671c;3 PNG hashes совпали с
candidate/recreate. PID512/peak149, memory2GiB, OOM/kill/PID max-events0.
Public web HTTP200 и api /health HTTP200.

Сохранять captured ordered overlays, новый stack.json/renderer.json,
baseline/rollback inputs, images и IPC volumes; base-only up не применять.
Новых DDL нет. Секреты VM не извлекались, commit/push агент не выполнял.
Это technical rollout, pgv13_certified=false, не закрывает SVIS-12/13/16.
Следующий шаг — пользовательская приёмка НОВОГО PNG из свежей карточки демо.
Поставка журнала: download/cisstat-svis11-1-vm-worklog-60d6176.zip.

---

## Task ID: AUTH-26 — тайм-аут сессии 120 мин / потолок 12 ч, Demo без изменений (03.12.2026)

### База 91c2aedf, прямое указание тимлида. Ревизия замороженного контракта
AUTH-04 (docs/auth04/design.md: «Frozen absolute 8h / idle 15m»): скользящий
тайм-аут неактивной сессии 120 минут, абсолютный потолок 12 часов, значения
единые для всех ролей (person password/MFA/OIDC/email/team-select). Данные
лимиты на Demo-сессии не распространяются: demo сохраняет скользящие 15 минут
и грантовый абсолютный потолок (personal demo MONO = 14 дней).

Точки изменения: sessions.py:ABSOLUTE/IDLE — единственный источник констант
(выдача `_issue`/`_issue_external` + скользящий touch `_load`); demo.py ранее
импортировал общий IDLE — разъединён на собственный DEMO_IDLE=15m (путь
demo enter: min(now+DEMO_IDLE, grant.expires_at), absolute = grant.expires_at);
cookie __Host-cisstat_auth max_age — захардкоженный литерал 8*3600 в
routers/authentication.py:_authenticated, синхронизирован с ABSOLUTE = 12*3600
(иначе рост серверного лимита незаметно неэффективен: браузер снимает cookie
раньше). Существующие сессии продолжают жить по сохранённым в строке срокам
(значения per-row, миграция БД не требуется); CHECK idle≤absolute и триггер
иммутабельности 0020 выполняются для любых значений благодаря min().

### TDD
RED сохранён до правок кода: tests/integration/test_auth04_sessions.py —
переписанный test_inclusive_idle_expiry (живость на 15-й минуте — старая
граница; инклюзивное истечение ровно на 120-й минуте без промежуточного
touch), новый test_issued_limits_idle_120m_absolute_12h (idle-120m/absolute-12h
при выдаче) и Max-Age=43200 в cookie-тесте: 3 провала против старого кода
(401 на 15-й минуте, 900s≠7200s, 28800≠43200), выбор реальной cookie по
префиксу s1_ (ранее матчился delete-stub). Новый demo-guard в
tests/integration/test_auth15_demo.py: demo idle = issued+15m, absolute =
grant.expires_at — PASS до и после дельты (фиксирует неизменность Demo).
GREEN: auth04 43/43 против pglite (2 WASM-движка auth+audit по протоколу
pglite_check), auth15 20 OK (WASM-транспорт CISSTAT_AUTH15_WASM, 3 skip —
HTTP-сцены), unit auth04 20 OK + auth15 5 OK. tests/integration/
test_auth17_team.py на pglite: 17 ошибок AuthSchemaNotReady — доказано
 stash-прогоном, что падает идентично ДО дельты (ограничение pglite-транспорта
для цепочки миграций auth17, тот же класс причин, почему auth15 имеет
собственный WASM-движок); нативная приёмка auth17 — в CI (postgres 16/18);
логика select-наследования значения-агностична, константы покрыты auth04.

### Роуты не затронуты
AUTH-00: факт-сверка scripts/auth00/inventory.py — 678 entries
(api 288/page 43/…), counts и policies идентичны замороженной карте;
drift только по source-fingerprints изменённых файлов. Выполнено
inventory.py --write (fingerprints + evidence-строки), затем --check PASS;
policy_review.json +1 reviewed_sources (tests/integration/
test_auth04_sessions.py; auth15-тест и 3 app-файла уже были в списке).
Независимые контуры не тронуты: CSRF cookie 600s (GET /csrf), окна свежести
step-up (15m/5m), rate-limit логина, worker-тикеты AUTH-13, цитаты/письма
(их «15 минут» — другие TTL). Сборка: compileall чисто, import роутера OK.

Изменённые/новые файлы: apps/api/authentication/sessions.py,
apps/api/authentication/demo.py, apps/api/routers/authentication.py,
tests/integration/test_auth04_sessions.py,
tests/integration/test_auth15_demo.py, docs/auth04/design.md,
docs/auth00/inventory.json, docs/auth00/inventory.md,
docs/auth00/policy_review.json, worklog/worklog13.md,
scripts/auth26/files.txt, scripts/auth26/pack_zip.py,
VM_COMMANDS_AUTH26.md.
Финальный прогон local_gates --only auth04,auth15,auth00: PASS/PASS/PASS
(auth00 INDEX-parity — после staging поставки); live-PostgreSQL гейты
(auth04-postgres/auth15-postgres) — native CI отдельно. В VM-командах
git add --pathspec-from-file требует предварительного sed-фильтра
комментариев files.txt (git 2.47.3 трактует «#» как pathspec — команда в
VM_COMMANDS_AUTH26.md включает фильтр).
Поставка ZIP: download/cisstat-auth26-session-limits.zip. Секреты VM не
извлекались, commit/push не выполнялся. Требуется пересборка API-образа на VM
(web/renderer не затронуты) — команды в чате.

---

## Task ID: PGV-DISTRIBUTION-3 — один лист трёх графиков распределения (04.12.2026)

База main@34a041d2d7af45aab2d22df68e48295fe63e489b, по прямому указанию тимлида.
Изучены AGENTS/upgrade_science_visual/контур source→freeze→print и приложенная
визуализация: маленькая одиночная histogram SVG внутри широкой A4 рамки.
Проект/риски: docs/distribution_triptych_design.md; применение: docs/distribution_triptych_vm.md.

В «Загрузка → Распределение» оставлена одна кнопка на три графика. Новый явный
composition=distribution-triptych/1 у существующего upload.distribution.scatter
фиксирует один полный сохранённый ответ. Привязка клиента берётся прямо из
заголовков показанного HTTP-ответа, не из позднего latest. До ответа/при смене
признака кнопка disabled; отсутствие даты сохраняет точную прежнюю подсказку.
Сервер требует result_ref и совпадение признака, проверяет полные массивы/units/
counts/KDE; legacy-срез не дополняет из текущей Session. На экспорте нет науки.

Три настоящих общих Recharts body строятся с фиксированными печатными размерами:
100% полезной ширины A4 при полях 12 мм, 37,5% высоты, ticks 8,5 pt. Подписи
осей вынесены горизонтально, единицы корректны, KDE NA — третья панель с причиной.
Тики печати имеют до 4 значащих цифр (длинные — экспоненциально) без изменения точных frozen значений.
Dockerfile renderer явно копирует новый импорт DistributionCharts.tsx.
Отдельные исторические view/API/готовые PNG сохраняются; вариант входит в
print identity. Новых URL/HTTP methods/permissions/DDL нет.

TDD: UI RED (3 кнопки вместо 1); на чистой базе HTTP RED (composition отсутствует
в allowlist), compiled presenter contracts RED (unknown shared chart). GREEN
нового HTTP/валидации 8 tests, экран/print/date/coverage 100 tests. Старые coverage
проверки адаптированы к явному общему действию, знаменатель 38 не уменьшен.
Scene inventory имеет новую state-ось; 26 mutation fixtures перегенерированы
только по inventory_version, expected-коды прежние. Первый drift FAIL сохранён.

Native реальный multipart→distribution→durable→POST export без SVG→compiled
htmlWorker→Chromium 158.0.8127.0 (временный host browser, production pin не менялся):
forecast/constant/retail три PNG, 2480×3508/300ppi, общий блок 2196,53×1316px, без
переполнения/обрезанных ticks/сетевых запросов, deterministic SSR/PNG. 15
исторических SSR побайтно совпали с существующими clean-base hashes. PNG просмотрен.
Штатная загрузка Chromium была закрыта сетью; временный бинарный пакет получен
через npm только для локального native proof. Ни зависимости, ни бинарник в ZIP не входят.

ASGI check_routes: 288 API/292 bindings/678 entries, added=[]/missing=[].
AUTH00 review/fingerprints обновлены. Семейства svis-sheet/print/contract/upload-source/
scenes/pgv16/rules проверены; полные финальные результаты ниже после завершения.
Отдельный архивный pgv03/10/11/12 корпус: 186 PASS/5 FAIL, те же 5 FAILED IDs
воспроизведены на чистой 34a041d, дельта-0; старые оракулы не ослаблялись.

Рабочий INDEX/HEAD/main не менялись; source/INDEX review ведётся во временном
отдельном index. Commit/push/VM rollout/извлечение секретов не выполнялись.
Нужны coherent api/web/renderer одной committed ревизии со штатными
candidate/recreate/drain/apply/live и сохранением IPC overlays/holds.
SVIS-12/13/16 и PGV13/14 production certification этой задачей не закрываются.

Дополнительный RED→GREEN настоящего first-party proxy: старый outgoing
allowlist удалял X-Visual-Result-Ref/Context-Id/Data-Revision, из-за чего
прямой API proof не доказывал доступность кнопки через web. Передаются ровно
эти 3 безопасных response headers; forged role/subject и reserved CSRF сигнал
по-прежнему фильтруются. Оракул обеих оболочек: RED null → GREEN exact ref/ctx/0;
default svis-sheet теперь включает proxy-оракул. В старой тестовой настройке
NODE_ENV присваивание заменено Object.assign/Reflect.deleteProperty: Next
объявляет NODE_ENV readonly в merged TS typings, runtime-семантика теста прежняя.

Приёмка именно retail выявила обрезание тика «65 000»; увеличены поля числовых
осей, добавлен постоянный retail native-case с проверкой bounding boxes каждого
тика. Итоговый retail PNG содержит 730 наблюдений и все три панели без обрезки.

Отдельная upgrade-регрессия закрыла reuse старого single-result при тех же
числах/метаданных: внутренний source_presentation_version=distribution-triptych/1
в params producer'а отделяет новый полный ответ от прежнего producer key.
Он не добавлен к HTTP-параметрам и не выдаётся как пользовательский выбор.
RED same ref → GREEN разные refs; повтор нового ответа идемпотентен, старый
physical artifact после нового экспорта байтово неизменен.

Финальный source-bound PGV1314 local CI: PASS 10/10 — renderer build, 168
Python tests (51 subtests), точный print-Jest catalog 428, typography 18,
CP1252 parity, actual ASGI routes/inventory, typecheck и обе Next production
builds. Source fence/evidence validation PASS. task_certification PGV13/14=false
сохранены: локальная поставка не выдаёт VM сертификат.
Полный Jest финального UI/proxy: 3590 PASS/0 FAIL/2 прежних optional SKIP,
314 PASS suites/1 SKIP. Адресный renderer/UI/date/coverage 100 PASS, proxy seam
и HTTP upgrade дополнительно включены в default svis-sheet (PASS). AUTH00
63 unit tests PASS; strict INDEX/source parity проверяется с полным manifest.
Предварительные CI-попытки, остановленные для исправлений/ревью source, не
заявляются final proof; их raw logs сохранены отдельно. Native-попытка,
пересёкшаяся с очисткой dist в CI, повторена после renderer build; product
fail ей не приписан. Обнаруженный неполный временный INDEX (inventory.md)
исправлен полным manifest, без изменения правил source/route проверки.

Поставка: download/cisstat-distribution-triptych.zip, точный перечень
scripts/distribution_triptych/files.txt (включая карты, fixtures и этот worklog).
Raw first/final proof и 3 PNG в protocols/local-evidence.zip; отдельный retail
PNG выдан для просмотра. ZIP проверен по точному множеству файлов/CRC/байтам.
Ни зависимости, ни data/artifacts/objects, ни локальные браузеры в поставку не входят.

Финальный AUTH00 gate PASS 80,9 c: 63 tests + inventory --check + strict
INDEX parity 608 discovery surfaces, полный manifest включая inventory.md.

Чистый archive 34a041d + фактический ZIP overlay: inventory --check и ASGI
check_routes PASS. Итоговый архив 66 файлов, CRC и побайтная сверка PASS.

---

## PGV-DISTRIBUTION-3 — VM rollout 6a24061 (04.12.2026)

По прямому указанию тимлида checkout синхронизирован с main:
`6a240614c9034b4a6d25ae6192786c61597c4a5f`, tree
`ccf66b00e2ac528aa62df73ac525163f23d9b856`.
Команды выполнял оператор на VM, по одной; результаты ниже — из его вывода.
Bundle вне checkout:
`/opt/cisstat/releases/distribution-3-6a24061-20261204T095055Z`.

| Роль | Image ID нового комплекта |
|---|---|
| API | `sha256:5e9bda34c4dc07ebceced3010c9a7ffb6561865007ad7973a27f5319acc98b26` |
| web | `sha256:301782bbf10af19f8f7a7869fe93e932e7c8df3e40117cd211284c7c3514f35b` |
| print-renderer | `sha256:0a913a8a596f620f18919073af9f711e9b6b210d84d21eda99a46f5bb9ace5fa` |

### Восстановление baseline перед capture

Первый capture безопасно отказал: `API/web baseline compose input lists differ`.
API был запущен только с base Compose и без IPC mount; web сохранял четыре
ordered inputs. Production renderer project — `deployment`, не старые кандидаты;
его действующий RW-том — `cisstat_renderer_ipc_0c22575f671c`.

В bundle создан `baseline-link-repair.json`. Overlay сохранил фактические
образы API `sha256:5b67504db80a281e88872bde950140020be52c24f4fcb32eee722fce690a7d50`
и web `sha256:ffe65ebd986705c08b52e99ededeef17ab7106e75d17b81dc3a5dc6a0e114614`,
восстановил API RO/nocopy mount существующего renderer IPC, GID10001 и UDS
settings. Compose config --quiet PASS; UDS /readyz от UID/GID10001:10001 HTTP200.
После прямого разрешения оператора API/web force-recreate, оба Healthy.

Фактический ordered stack baseline:
1. `/opt/cisstat/CISStat-TS-Analysis/deployment/cisstat-stack/docker-compose.yml`
2. `/opt/cisstat/releases/svis11-46327a3-20261203T104511Z/baseline-link-repair.json`
3. `/opt/cisstat/releases/svis11-46327a3-20261203T104511Z/stack.json`
4. `/opt/cisstat/releases/svis11-1-60d6176-20261203T152343Z/stack.json`
5. `/opt/cisstat/releases/distribution-3-6a24061-20261204T095055Z/baseline-link-repair.json`

Повторный capture PASS, transport=uds. Baseline guards не обходили;
полные Env/config и секреты не выводили, в Git VM-overlay не включали.

### Новый A/B, candidate, SIGKILL/recreate, check

prepare-ipc PASS: отдельные volumes `cisstat_renderer_ipc_69f9271a327a` и
`cisstat_renderer_ipc_69f9271a327a_candidate`.
Новый source-bound A/B нового renderer при pids-limit512: `CHROOT_RULE_CANDIDATE`.
namespaces-chroot PASS; builtin/reference/namespaces — ожидаемые контрольные
отказы. Sandbox не отключали, host policy не меняли.

Candidate `cisstat-pgv13-69f9271a327a-candidate` Healthy.
Первая verifier-команда не задала обязательный CISSTAT_UDS_RENDERER_IMAGE:
FAIL на sandbox_report (`pin must match new-image A/B report`), до UDS-проверки.
Исходный `candidate-first.json` сохранён; повтор с явным immutable pin записан
в `candidate-first-accepted.json`, PASS, mode=candidate-api-image нового API.

После deliberate SIGKILL только кандидата выполнен force-recreate на том же
candidate volume. `candidate-recreated.json`: passed=true, recreate_verified=true,
lifetime_lock=true. Container ID сменился с
`908a574b7ffcda1a44cfb0e2aa532198c4043b49ca950c5b35cd6494426f35bc` на
`8449cbcdd270fd170d3afe30da1f4b23d7269595c3b5747e8fb92d0520b82b44`.
Обе приёмки: cancel/deadline/request_cap, RO mount, три PNG-профиля с CRC,
размерами и 300ppi PASS; PNG hashes до/после recreate совпали. check PASS.

### Drain, apply, live

Перед переключением read-only SQL: worker queued0/running0/uncertain2;
document queued0/rendering2. Две uncertain-записи без stop proof:
`7460b45f-a302-470b-8d02-8c96bf33d43d` (27.11) и
`8bfdb971-4fab-4f34-8b00-53838f8140f6` (03.12), связанные document jobs
`djob-e574b0181b7e4c2983f9ad0259f265d2` и
`djob-0b676ad6636f4432accd333890a01afe`.
Оператор подтвердил принадлежность задач и разрешил перезапуск.
Истечение lease/deadline не трактовали как stop proof.

Для drain остановлены API/web publishers. Повторный read-only SQL после
остановки: queued0/running0/uncertain2, documents queued0/rendering2.
Состояния, финансовые удержания и научные данные вручную не меняли.
После `apply --quiesced`: phase=started, все три immutable images совпали
с bundle; readiness_checked=false на этом шаге не выдавали за приёмку.

API и renderer затем healthy; web running без собственного healthcheck.
`live.json`: passed=true, mode=live-api, volume=`cisstat_renderer_ipc_69f9271a327a`,
renderer container=`5d9f17ef67467716b9ca6d58ffee46ccfbe5c042c2ca0f9012814d06545cc52b`.
Native API→UDS→renderer: RO mount, lifetime lock, cancel/deadline/request cap,
три PNG-профиля/CRC/размеры/300ppi PASS; hashes совпали с candidate.
Renderer10001:10001, socket0660, directory0750, TCP закрыт, parent hardening PASS;
PID512/2GiB, pids_events.max=0, oom/oom_kill=0.
recreate_verified=false у live-отчёта ожидаем: recreate доказан отдельным
candidate-recreated.json, live запускался без previous-report.
Публичные проверки: datasetup.ru HTTP200, api.datasetup.ru/health HTTP200.

Цепочка действующего docs/pgv13_release.md до live выполнена.
`pgv13_certified=false` сохранён: это transport/structural PNG acceptance;
production visual/OCR/content/job-download акт и пользовательская проверка
нового triptych через реальную загрузку/сохранение этим отчётом не заменяются.
После apply состояния старых DB jobs отдельно повторно не измерялись.
Изменён только этот журнал; source/routes/local_gates не менялись,
повторная сборка и source gates для документационного отчёта не требовались.
Commit/push не выполнялись; старые bundles/images/IPC volumes не удалялись.

---

## ADMIN-RESOURCES-2 — внутренний аккаунт без ресурсных квот (04.12.2026)

База6a24061. Оператор сообщил: два uncertain render резерва занимают
concurrency2 и блокируют запрос PNG V01; попытка назначить25 не даёт видимого
результата. Требование — собственные ресурсы администратора без квот.
Причина конкретного несохранения25 на VM без HTTP-ответа не установлена:
прежняя кнопка не меняла подпись, а ошибки/результат показывались выше формы.
Проект/риски: docs/admin_unlimited_design.md; применение: docs/admin_unlimited_vm.md.

Существующий named ADMIN/MFA allocation endpoint принимает concurrency=null
только для INTERNAL Account с единственным корневым account scope без
parent/grant. Роль не повышает plan и не обходит object access. Новый UI-выбор
«Все ресурсы без ограничений» очищает overrides строк/API/исследований до
безлимитных INTERNAL defaults и включает настоящую NULL concurrency.
Затем требуются основание и явное применение. Commercial CU INTERNAL не
нужны; новые фиктивные zero-CU budgets для него не создаются, старые сохраняются.

Новая явная0039 после неизменной0038 заменяет один CHECK и добавляет SQL guards:
CU остаются конечными; nullable concurrency возможна только у INTERNAL
корневого account scope. Перед сменой INTERNAL на другой plan требуется
конечная concurrency не ниже расхода+резерва; приостановка/закрытие Account
разрешены. Это защищает и при возврате старых образов. Admission дополнительно
проверяет текущую допустимость NULL. Request-time DDL нет. До0039 новая панель503;
миграция не меняет usage postings/reservations/jobs/stop proofs/holds.

UI показывает процесс применения и сообщения рядом с кнопкой. Успех требует
HTTP receipt и перечитанной версии Account не старше receipt; устаревший GET
не выдаётся за сохранённый результат. NULL отображается как «без ограничения»,
reserved2 остаётся видимым. Повтор после потери ответа сохраняет idempotency key.
Finite25 и возврат конечных квот поддержаны. Technical capacity, sandbox,
размеры запросов и deadlines конечны и не являются квотами Account.

TDD: UI RED — отсутствие безлимитного действия. Отдельно воспроизведён отказ
оригинального HEAD BudgetPolicy на NULL. GREEN: 26 Python unit/regression и
8 shared UI tests. Первый PostgreSQL/Unix socket запуск заблокирован средой;
полная suite затем выполнена через поддерживаемый локальный TCP, без ослабления
guards. Приёмка выявила незарегистрированный новый код ошибки (добавлен в
общий каталог) и устаревший контекст PNG-фикстур после подтверждения даты.
Фикстуры теперь связывают реальный показанный GET response; context_changed
guard не ослаблен. Ожидание исключения downgrade исправлено на штатный
RepositoryConflict, в который durable store переводит SQL constraint violation.

Строгий native PostgreSQL16.2/HTTP/MFA: 19 PASS/0 SKIP,45,287s.
Два настоящих uncertain holds → finite25/reserved2/available23; затем
NULL/reserved2/availableNULL и новый PNG job202. Старые jobs/reservations/
postings побайтно/по полям неизменны при allocation; replay/CAS, named audit
rollback, ordinary/shared-chain denial, MFA/API-key/CSRF, schema receipt и
disabled guards, finite restore/downgrade проверены. Здесь проверяется admission,
не готовность реального PNG через Chromium на production.
Дополнительно настоящий single-user PostgreSQL: вся SQL цепочка0001→0039,
upgrade существующего бюджета с двумя holds без смены version/usage, finite25,
NULL, новый posting, запреты NULL-CU/ordinary NULL/reset/history-delete/
downgrade и конечная квота перед downgrade PASS.

Node22.23.5: typecheck обеих оболочек и обе Next production builds PASS.
Первую сборку отклонил автоматический review из-за возможной Next telemetry;
штатный NEXT_TELEMETRY_DISABLED=1 проверен в установленном Next и использован
при успешном повторе. Разрешение на передачу телеметрии не запрашивали.
Default admin-resources включает новые unit/UI проверки; строгий native gate
сохраняет запрет missing DSN/нулевого/skip результата, CI PG16/18 matrix прежняя.
AUTH00 actual ASGI:288 API/292 bindings/680 entries, added=[]/missing=[].
Добавлены только0039 storage и migration CLI surfaces; URL/method/permissions
не менялись, body concurrency стал nullable с серверной проверкой Account.
Review/fingerprints и scripts/local_gates обновлены. Финальная INDEX parity и
упаковка фиксируются ниже после завершения проверки.

На VM эти изменения/0039/allocation ещё не применялись. Для них требуется
новая coherent committed ревизия с полным PGV release protocol; одиночный
base-only API up запрещён из-за потери IPC. Commit/push не выполнялись.

Финальные admin-resources/auth00/rules PASS:14,2/70,6/0,7s. AUTH00:63 tests,
inventory --check и строгая временная INDEX parity608 discovery surfaces,
полная reviewed inventory/source parity. Основной Git index/HEAD/refs прежние.
Поставка: download/cisstat-admin-unlimited.zip,24 файла по точному manifest
scripts/admin_unlimited/files.txt; raw first/final proof в вложенном
scripts/admin_unlimited/protocols/local-evidence.zip. CRC/точный состав/байты
поставки проверены. Итоговая production UI-приёмка и rollout этой версии впереди.

---

## EDA-SEED-CI-FIX — C2 синхронизация по показанному результату (04.12.2026)

База main@b0d0f5cddf941c816925bdf6681c070eae94e82b (ADMIN-RESOURCES-2).
Отказ GitHub Jest/windows-2025: cert C2 ожидал descriptive=done, получил pending.
Локальный исходный cert-файл7/7 PASS не опровергает флак: его C2 ожидал только
кнопки и wall-clock паузы300/400ms, затем уходил с descriptive/seasonality,
не убедившись, что результат показан. Кнопки существуют уже во время loading;
при задержке статистик descriptive действительно ещё не просмотрен, и pending
соответствует продуктовому контракту. Продуктовую семантику менять не требуется.

Процесс/риски: воспроизвести тот же отказ с медленным ответом, заменить только
необоснованное ожидание времени на наблюдаемые стадии, сохранить все оракулы
удержания/retry/union и проверить их чувствительность. Новых route/permission/
transport/scientific вычислений нет. Tests-only patch: один cert-файл и журнал;
manifest/raw evidence добавлены для поставки. Нет новых retries/skips и роста
таймаутов; число cert cases C1–C7 неизменно.

TDD RED: фикстура /dataset/stats с ответом через2000ms при прежних шагах C2
воспроизвела ровно Expected done / Received pending на descriptive.
GREEN: C2 ожидает видимую таблицу описательных статистик и реальный повтор seed,
затем видимый FFT для Flow и следующий seed-запрос; только после этого включает
восстановление /trace и открывает корреляцию. Ожидания отсутствия POST до seed,
ровно одного полного POST после восстановления и его трёх done + IH pending
остались прежними. Задержка2000ms сохраняется как регрессионная нагрузка.
Обе связанные cert/repo suites:12 PASS (7+5).

Контроль силы оракула: C2 отдельно убил три временных product-мутанта — потеря
локальных просмотров при успешном seed, снятие hold при seed failure, снятие
retry. Все три дали ожидаемые семантические FAIL; selectors запускали только C2,
поэтому6 невыбранных cases в mutation logs не являются новыми skips в коде.
TsAnalysisEDA.tsx восстановлен побайтно из исходного source; в поставку не входит.
Полный Jest с двумя workers, AUTH00/check_routes и Node22 typecheck/build
запущены; окончательные результаты фиксируются ниже после завершения.

Текущий test не входит в AUTH00 source_fingerprints; discovery/HTTP-контракты
не меняются. Карта роутов и scripts/local_gates не требуют редакции: oracle уже
в default полном Jest (тот же npm run test:ci, что в Linux/Windows matrix).
Для этого tests-only исправления отдельный перезапуск/изменение образов на VM
не требуется. Незавершённое применение ADMIN-RESOURCES-2 остаётся отдельной
coherent release операцией. Commit/push/извлечение секретов не выполнялись.

Финальная проверка Node22.23.5/Linux: полный npm run test:ci с2 workers —
3593 PASS/0 FAIL/2 прежних optional SKIP,314 PASS suites/1 прежний SKIP,
151,621s. Delayed C2 отдельно5/5 PASS; три semantic mutants3/3 KILLED.
AUTH00:63 tests + inventory --check + строгая INDEX/source parity608 surfaces
PASS82,3s. Actual ASGI check_routes:288 API/292 bindings/680 entries,
added=[]/missing=[]. Обе Next production builds и typecheck обеих оболочек
PASS, telemetry отключена. Сам Windows-run здесь не выполнялся: его подтвердит
следующий GitHub CI после push тимлида.
Поставка: download/cisstat-eda-seed-ci-fix.zip,4 файла по manifest
scripts/eda_seed_ci/files.txt, включая этот worklog и raw proof ZIP.
Состав/CRC/байты архива проверены; основной INDEX/HEAD/main не менялись.

---

## PGV1314-OCR-V2 — продолжение полной приёмки научного листа (04.12.2026)

База main/server7649beca65147ccd7457c51e0bf75b45fdb224c5; image tree
3cfd70b9bbce37a004d17893e5c8da69ddd41b45. API465ce2f…, webd0b6fbd…,
rendererecfcc174… работают на этой ревизии. Health/UDS/candidate-recreate/live
сами по себе не являются PNG/content/visual/OCR/job-download актом.
Выбранный успешный same-image ab-repeat.json имеет SHA256
44986cbf2c0a4d64d294dc7bcddb08829d11f41e5f2376d9dede43d3abf4b8e9;
оператор сохранил отдельный cert-inputs-ab-repeat без изменения исходного
bundle/failed ab.json. Node22.23.5 и host venv подготовлены; VM local-2 PASS.

Первая полная native-приёмка: automated=false, report SHA256
6aff7d6a881938d7c7d86a08dcd1e696d2644e66819a8bf6e6094145d7d2aaaa.
Четыре failed cases: p01-figure-landscape (число37), p01-a4-landscape
(заголовок), p01-missing/p01-corrupt (старые banner/code expectations).
Все их12 страниц скачаны и прошли per-page проверку; temporary cleanup PASS.
Это не принято как успешный акт. Оператор подготовил диагностический ZIP49
файлов/6454568байт, SHA256
6334fe6013d2fe32e9a26d956a1774ac6146ea6362c7ac66e4cf0a21d6da82a0.
Из-за недоступности SCP передал unscaled crops через base64 в выводе bash.

В просмотренных исходных пикселях правильные37 и «Паспорт свойств ряда»;
нет оснований менять runtime ради ошибочных OCR3/7 и «своиств». Read-only
probe оператора: PSM3 не устраняет3/7; PSM11 правильно распознаёт число и
заголовок обеих первых страниц. Научный gap-баннер также прочитан правильно;
scienceMode по SVIS намеренно оставляет технический status/reason в metadata.
Старый semantic oracle ожидал legacy banner и codes в PNG.

Процесс/риски: TDD, versioned pixel-only segmentation, независимая проверка
причин в hash-bound metadata, сохранение всех11 cases/чисел/групп/counts,
затем полный local/route/index/build и новая VM-приёмка. OCR не должен
исправлять слова по ожиданиям, собирать фразы из альтернатив или терять
единичные значения; gap нельзя заменить выдуманным содержимым или общим
успешным статусом. Первый RED13 tests:3 assertions FAIL/3 missing-helper ERROR.

Реализация host-only: pipeline pixel_bands_bilingual/2 применяет PSM11 к
layout bands и PSM6 к ink height<=32 исходныхpx. Политика фиксирована по
пикселям до upscale, одинакова для языков, без retries/whitelist/fuzzy merge.
Независимый real-OCR control поймал потерю мелкой отдельной7 при безусловном
PSM11; короткие полосы сохраняют этот контроль. Старые malformed/bounds/
confidence/occurrence/count и no-cross-language guards сохранены.
Gap OCR требует полный научный смысл; unpack/saved-case/issue независимо
требуют science_sheet/1, ровно present+gap, null passport и точные fixture
status/reason missing_snapshot_record либо content_key_mismatch с исходной
деталью. Подмена payload/metadata даже с согласованными новыми hashes
отвергается. Изменённый reason не считывается как собственное ожидание.

Регрессионные crops/provenance, реальные Tesseract controls, проверки выбора
режима на границе31/32/33px и metadata mutants добавлены в поставку.
PGV14/default local gate/Linux+Windows matrix включают OCR unit suite;
полный pgv1314cert local расширен с168 до182 точных pytest cases, без удаления
прежних. Fingerprints включают новые fixtures/controls. Actual check_routes
PASS:288 API/292bindings/680entries, added=[]/missing=[]. После review map
обновляет только13 source hashes; counts/entries/policies не меняются.

Реальный Tesseract5.5.0 здесь:3 controls PASS, включая полученные PNG crops и
малые числа/три БЕРЁЗА. rus/eng traineddata hashes совпадают с VM5.3.4;
саму версию5.3.4 здесь не подменяли и VM PASS не заявляем. Первоначальные
unit dependency/blank-test-fixture ошибки исправлены в среде/тесте; runtime
не менялся. Полный Node22 local и AUTH00 со временным отдельным index
выполняются; окончательные результаты и поставка фиксируются ниже.

Образы/VM/production DB не изменялись; commit/push запрещены и не выполнялись.
После review/gates/push тимлида/pull VM необходимы explicit OCR controls,
новый local-3 и полный native-2, затем human review каждой страницы и issue.
Старый FAIL и review не переписывать; существующий release candidate сохраняем.
Новые образы/A-B/apply для данного host-only исправления не требуются, если
runtime-equivalence guard подтверждает исходные image bytes. Порядок и точные
пути — docs/pgv1314_ocr_v2.md. Сертификация до нового полного акта отрицательная.

Финальные проверки PGV1314-OCR-V2: полный Node22.23.5 local PASS по всем10
стадиям;182 pytest/0 skipped,428 print Jest/0 pending,18 typography/0 skipped,
CP1252 parity, routes/inventory, typecheck обеих оболочек и обе production
builds PASS. Real Tesseract controls3/3 PASS. AUTH00:63 tests и strict
временная INDEX parity608 discovery surfaces PASS78,3s; основной INDEX/HEAD
неизменны. git diff --check PASS. Source fingerprints и immutable local
hashes повторно проверены штатным validate_local. Native VM/new review/issue
не выполнялись, флаги сертификации не выдавались.
Поставка:22 файла по scripts/pgv1314cert/ocr_v2/files.txt; полный raw proof —
scripts/pgv1314cert/ocr_v2/protocols.zip, SHA256 6611b15f2fc95a239626f37309ce2112481b024dec55649efa75ecf22adcf9a7.
ZIP только текущих новых/изменённых файлов: cisstat-pgv1314-ocr-v2.zip.
Полный список путей, exact состав и CRC/байты сверены при упаковке.

---

## PGV1314-OCR-SCALE — пиксельное правило масштаба band, выбор ряда по доказательствам (05.12.2026)

База main/server f8c3b3f523ba9a4467fd9af404f4ae5ab4ec3019 (поставка OCR-V2
уже в дереве); image 7649bec не менялся, commit/push не выполнялись,
сертификация до нового полного акта отрицательная.

VM-диагностика (read-only, tesseract5.3.4, сохранённые PNG native-2).
A/флаги по корпусу: ber_count=1 у всех p01 (3 у reused), vej=False ровно
на двух failing cases (figure-landscape, a4-landscape) — Вейвлет misread
«Вейивлет-анализ» conf48 на layout band; БЕРЁЗА присутствует везде.
B/per-band s3/s2/s1: a4-landscape page-002 band1 (top635,h664) — s3
ber=Y vej=N, s2 ber=N vej=Y («BEPE3A»), s1 ber=Y vej=Y; figure-landscape
page-005 band1 (top658,h439) — s3 ber=Y vej=N, s2/s1 ber=Y vej=Y.
C/page-level: choices=[1] на обеих ключевых страницах — ber=1 vej=True;
choices=[2,1] на a4-page-002 — ber_count=0. Вывод: ряд (3,2,1) ломает
Вейвлет на плотных band (3x), ряд (2,1) ломает БЕРЁЗА (2x на band635–1299);
единственный линейный ряд, верный на обеих ключевых band — (1,).
Корпусный сухой прогон политики (1,) тем же оракулом pages.py:80/84:
25/25 страниц, 11/11 кейсов PASS — Вейвлет, 37, БЕРЁЗА-counts и все
per-page needles сохранены. Ряд (2,1) окончательно отклонён.

Локальный TDD выявил вторую границу: при безусловном (1,) независимый
мелкошрифтовый контроль теряет «Страница» (footer10px, short band ink<=32
без увеличения не сегментируется) — ранее upscaling обеспечивал сегментацию
мелких глифов. Итоговое правило — двухуровневое, чисто пиксельное,
expected-text-слепое, по ink height до всякого масштабирования:
short bands (<=32px) сохраняют лестницу Lanczos3x/2x/1x под 24MP cap
(поведение байт-в-байт как в native-2), layout bands (>32px) — родное
разрешение 1x. Один вызов на band/language, без retries/fuzzy/whitelist.
OCR_PIPELINE остаётся pgv13.pixel_bands_bilingual/2 (разбивка band, PSM-
политика и дисциплина вызовов не менялись); политика масштаба записывается
в evidence рядом с psm_policy (scale_policy).

TDD: RED — пересчитанные проекции test_regions_include_footer... под 1x
(56,116),(56,3416) (прогон на (3,2,1) дал ровно расхождение проекций);
scale-пины short=3/layout=1 по границе 32px (31/32/33). GREEN — одна точка
выбора ряда в oracles.py:102 + константа OCR_SCALE_POLICY; мок short-band
приведён к scale-независимому боксу (8,8,10,10); unit-double приёмочных
тестов tsv() сделан scale-робастным (компактные боксы 8,8,8,8 — гарантия
кропа 17x17 из конструкции ink bbox+8px паддинг), test_ocr_outside_image
отвязан от геометрии двойника явной TSV-строкой. Real-tesseract контролы
(локально 5.5.0, rus/eng traineddata e16e5e03…/7d4322bd…): test_ocr 3/3
PASS — provenance-кропы при layout-1x читают 37/«Паспорт свойств ряда»/
gap-фразы, мелкий двуязычный контроль PASS («Страница» восстановлена
short-band 3x). Pixel-моки 10/10.

Гейты: SELECTION-pytest локального набора pgv1314cert — дельта к чистой
базе f8c3b3f5 нулевая (бит-в-бит те же 21 средовое падение тестов
скомпилированного рендерера/registry в пересозданной песочнице без node-
тулчейна; на VM local-3 проходят штатно); все OCR-тесты кандидата PASS.
routes/AUTH-00: added=[]/missing=[], entries680, status ok; inventory.json
перегенерирован (--write, ровно 3 строки хешей изменённых исходников);
windows_parity PASS. Node-стадии local (renderer/jest/typography/typecheck/
builds) выполняются на VM как local-3 по штатному порядку. git diff --check
— планируется перед поставкой; контрольные прогоны выполнены на f8c3b3f5.

Поставка: 6 файлов по scripts/pgv1314cert/ocr_scale/files.txt; raw proof —
scripts/pgv1314cert/ocr_scale/protocols.zip (VM-диагностика A/A2/B/C,
корпусный сухой прогон (1,), RED/GREEN протоколы, логи гейтов, baseline-
дельта). ZIP текущих новых/изменённых файлов: cisstat-pgv1314-ocr-scale.zip.
После review/gates/push тимлида/pull VM: explicit OCR controls (test_ocr),
свежий local-3 в новом out, полный native-3 в новом out; native-2 сохраняется
как FAIL-доказательство, старые FAIL/review не переписываются; затем human
review каждой страницы и штатный issue по docs/pgv1314_final_certification.md.
Ограничения неизменны: host-only (API/web/renderer bytes не менялись,
runtime-equivalence от image 7649bec), секреты не получались, до нового
полного акта сертификация отрицательная.
