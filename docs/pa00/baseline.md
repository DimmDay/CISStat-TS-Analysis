# PA-00 — baseline и решения, 22.12.2026

База: aeff3749815b2b48a6f998d4ed25180068645f7e.
Требование: spec_personal_account.md §14, PA-00. Эта поставка не реализует
PA-01/02/03 и не исправляет наблюдаемые AUTH расхождения.

## Наблюдения из исполнения

Источник чисел — tests/fixtures/pa00/baseline.json и strict native evidence.
PASS этого корпуса означает совпадение с зафиксированным baseline, а не
соответствие всех текущих функций будущему личному кабинету.

| Сценарий | Фактический результат | Решение |
| --- | --- | --- |
| PERSON-01 | Личная cookie: idle120m, absolute720m. Последующие touch ограничены тем же absolute | Сохранять AUTH-26; показывать реальные timestamps |
| PERSON-02 | verify(touch=False) не меняет строку сессии; ровно на idle deadline401 invalid_credential | Основа PA-01 no-touch reader; не подменять heartbeat-ом |
| WALLET-01 | С настроенной схемой и реальным синтетическим wallet активный Account читает1CU; после expiry403 account_expired, underlying lot неизменён | Не обещать post-expiry кабинет и не обходить AUTH ради wallet |
| DEMO-01, known gap | Выдача idle15m при grant60m; через1m обычный verify/touch переводит idle к концу grant (остаётся59m). No-touch и grant неизменны | Подтверждено различие issuance/touch. UI читает persisted deadline. Коррекция политики — отдельная AUTH-поставка, не PA-00 |
| DEMO-02 | На15m без touch старая cookie401; resume создаёт вход с тем же grant/absolute. На grant end403 demo_expired | Не продлевать grant/reissue trial ради входа |
| SELECT-01 | Password select успешен, старый SID401, family/absolute сохранены | Положительный контроль подготовки team schema и прежнего lifetime |
| SELECT-02/03, known gaps | После реального email/OIDC flow cookie credential_id=NULL. Team select даёт503 auth_authority_unavailable, category=TypeError; транзакция не переводит аккаунт, прежняя сессия действует | Исправить credential-agnostic switching при PA-03; сохранить проверки/атомарность. Не объявлять весь passwordless/OIDC multi-account login сломанным: их отдельный login chooser уже есть |
| ADMIN-01 | Проверенный named ADMIN имеет MFA; password требует challenge; demo participant получает403 на admin campaign read | ADMIN/MFA не менять |
| HISTORY-01 | При demo capability текущий run/detail200, raw restore402 capability_not_included, после потери pointer detail402 | Будущий list не обходит can_save_history/current-session guard |
| HISTORY-02 | Реальный исходник synthetic run удалён из временного каталога: POST restore409; run, pointer и число AnalysisSession не меняются | PA-05 показывает missing-source, не фабрикует восстановление |
| HISTORY-03 | POST restore200 mode=raw, тот же run/владелец, новая AnalysisSession, число runs прежнее | Переиспользовать raw restore и честный disclaimer |
| HISTORY-04 | Completed restore409; abandoned при доступном исходнике200 active | Не придумывать запрет всех abandoned |
| HISTORY-05 | Чужой Account и неизвестный run дают404 с тем же безопасным code | Не раскрывать наличие чужих исследований |

## ADMIN UI baseline обеих оболочек

Фикстура tests/fixtures/pa00/admin-ui.json используется реальным Jest-render
обоих Account page wrappers. Сохранены «Аккаунт и команда», «Ваши аккаунты»,
приём приглашения, gated «Включить командный доступ»; mount выполняет только
два прежних account read вызова, новых трёх tabs нет. ADMIN pivot → /account.
ProductHeader вход → /dashboard и меню «Демо» → /demo; PortalNavBar → /login.
AUTH outage не запускает ни редирект, ни account read. Гостевой pivot сейчас
→ /login?return_to=/account; его изменение на guest shell — явная PA-03 задача.

UI использует контролируемую identity/transport. Это baseline компонентов,
не production browser/IdP и не доказательство backend guards. Отдельно
проверяется прежний HTTP корпус tests/api/test_auth07_admin_sessions.py.

## Переход к следующим этапам

- PA-01: no-touch reader, явные состояния unknown/not_configured и expiry;
  prepared policy не подменяет issued resources; никакой self-activation.
- PA-02: пользовательский bounded list ещё отсутствует. Старый общий
  list_runs() не публиковать. В PA-00 новых /personal-account путей нет.
- PA-03: успешный credential-less select — отдельный target regression.
  При исправлении SELECT-02/03 characterization обновляется с решением и
  новым успешным тестом; known gap не оставлять желательным инвариантом.
- PA-05: не вызывать resume после успешного restore; не считать raw вход
  восстановлением промежуточного DataFrame, fit или всех результатов.

DEMO-01 требует отдельно согласованного изменения demo-touch политики.
Это не основание молча менять ADMIN/person IDLE/ABSOLUTE.
WALLET-01 — существующая отказная граница, не разрешение на read bypass.

## Границы доказательства

SQL/транзакции/сессии настоящие, собственные fresh схемы PostgreSQL; clock
управляемый. SMTP и IdP — существующие контролируемые doubles AUTH-19,
исходники и dataset — только synthetic. Нет реального письма/корпоративного
провайдера/production данных/VM. HISTORY-01 проверяет общий scientific gate
на Account с demo capabilities; отдельные campaign lifecycle cases покрыты
DEMO-01/02. Полный campaign→history E2E и будущие33 AC кабинета не объявлены.

Runtime23 файлов в source-baseline.json совпадают с aeff374 байт-в-байт.
Это историческая provenance, а не вечный запрет согласованных PA-изменений.
Проверки будущих этапов должны сохранять нужные инварианты поведения, а
не скрывать смысловой дрейф обновлением fingerprint.

Начальные native ошибки подготовки тестов сохранены отдельно: неверное имя
заимствованного fixture, super() при копировании setUp, недостающая ветвь team
migration, создание wallet на default demo вместо starter. Они исправлены
только в новых fixture/setup; не считаются обнаруженными runtime дефектами.
Положительный password-select и проверка category=TypeError отделяют настоящие
SELECT gaps от AuthSchemaNotReady. Финальный native evidence — без skips/errors.
