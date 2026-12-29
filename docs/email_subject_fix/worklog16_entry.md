<!-- EMAILSUBJECT-BRAND-20261229 -->

## Task ID: Email subject fix — тема письма входа по email, 29.12.2026

База 07f2fa7c8563e8e5b6474f6ab676fb687ea635db (main, PA-10 в базе), ветка
main склонирована по прямому указанию тимлида; commit/push и VM-действия
не выполнялись. AGENTS.md соблюдён. worklog16 дополнен append-only helper'ом
(`scripts/email_subject_fix/append_worklog.py`, маркер
EMAILSUBJECT-BRAND-20261229), содержимое не заменялось.

### Результат

Письмо «Вход по email» (Личный кабинет → Войти → Вход по email, отправитель
admin@datasetup.ru из CISSTAT_AUTH_SMTP_FROM) несло заголовок
«Подтверждение входа в CISStat TS Analysis». Единственная точка изменения —
`apps/api/authentication/email_challenges.py::_subject_line`, ветка
`trial_login`: заголовок теперь «Подтверждение входа в CISStat
DataTime Lab». Тема письма привязки email (`email_bind`) задачей не
затрагивается («Подтверждение email в CISStat TS Analysis») и закреплена
отдельным пином. Тело письма, код/ссылка, TTL 15 минут, лимиты попыток,
digest-контракты, роуты, SQL, ENV и зависимости не менялись.

### TDD и проверки

RED зафиксирован протоколами до исправления: юнит 2 FAILURE из 3
(test_auth19_challenges.EmailSubjectLineTests: точный заголовок и отсутствие
старого бренда; пин email_bind прошёл), нативный модуль email/oidc на
disposable PostgreSQL 1 FAILURE из 52 — assertion заголовка через реальный
путь start() → FakeDelivery (остальные 51 PASS). GREEN: юнит auth19 118 OK;
нативный модуль 52 OK без skips; полный нативный гейт auth19-postgres exit 0
(AUTH19/ARP06 100 + PA-00 14 + PA-01 16 + PA-02 11, без skips). Юиты
auth00 73 OK. Разрыв среды песочницы (pywt/pandera/scipy/pandas; fastapi
0.129.0 — резолюция пинов apps/api/requirements.txt) устранён установкой
в песочницу, не поставка (класс известного пробела PA-01).

### Проверка маршрутов

Actual check_routes: 298 API / 302 bindings / 694 entries, added/missing
пусто — роуты не затронуты (новых маршрутов/DTO/SQL/ENV нет). Route-delta
пины pgv_png_overflow, admin_resources, arp04, arp05 — PASS; fixture-тест
test_pgv_overflow_route_delta OK; auth01 --check (generated TS/OpenAPI) и
auth06 proxy --check (298) PASS. inventory.py --write: изменились ровно два
отпечатка правленных reviewed-источников (email_challenges.py,
test_auth19_challenges.py), counts/entries канонически неизменны (694),
--check PASS. INDEX-parity — во временном GIT_INDEX_FILE, реальный INDEX
сохранён. local_gates.py не требовал изменений: затронутые сюиты уже
входят в существующие гейты auth19/auth00/auth19-postgres.

### Выдача / VM

ZIP только файлы текущей задачи (`scripts/email_subject_fix/files.txt`,
28 файлов + EMAILSUBJECT-MANIFEST.json); CRC и побайтная сверка каждого
члена при упаковке (pack_zip.py, validate_manifest). Дизайн/риски —
docs/email_subject_fix/design.md; протоколы — scripts/email_subject_fix/
protocols/. Порядок: review overlay на чистой базе → explicit staging
(git add --pathspec-from-file=scripts/email_subject_fix/files.txt) →
полный local_gates → commit/push тимлидом → обязательные CI нового SHA →
coherent-релиз API/web/renderer по regular_release/08_december_2026.md
(меняется только API-образ из нового clean committed tree; web/renderer
код поставка не касается, но релиз — из одного SHA). Пересборка API-образа
на VM требуется, новых миграций/ENV нет. Секреты VM не читались;
production письма/DSN не использовались; uncertain/holds/документы
сохраняются.
