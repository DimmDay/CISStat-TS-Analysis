# CISStat TS Analysis — Worklog

---

## ARP-05 — штатный релиз ca7d410 на VM и UI-приёмка чтения (11.12.2026)

Основание записи — возвращённые оператором результаты Bash-команд и UI-наблюдения
в этой сессии. Тимлид сообщил: commit/push и CI зелёные, VM на
ca7d410efad6967d3564ccf43198aeef4dea9d8a. Агент не подключался к VM;
команды выдавались по одному блоку с проверкой возвращённого результата.
Секреты/DSN/env/config dump не получались. Новых миграций не требовалось.

### Контекст и комплект образов

Репозиторий VM: /opt/cisstat/CISStat-TS-Analysis.
Revision: ca7d410efad6967d3564ccf43198aeef4dea9d8a.
Source tree: 72945925f6ac957eec85b86e4f4507e56ad72f15.
Bundle: /opt/cisstat/releases/arp05-ca7d410e-20261211T171658Z.
Stack project: cisstat-stack; production renderer project: deployment.
Candidate project: cisstat-pgv13-bf260ff19c9b-candidate.

| Роль | Новый production image ID | Captured baseline ARP-04 |
|---|---|---|
| api | sha256:db908e3d781ca993c55552ab01ed6b16c2f0f76d06505f75d0c73b19ef5f7d70 | sha256:fd5223ee6e2f72c1cef369982ec3d1680c318e7db1c6fa00f469d7e2b0dff864 |
| web | sha256:44e85eeeab613078f6b363eea1c39247d3e5dbdda2fbb4aa7e2bf6d4cc9a7c89 | sha256:801e40ddf59e38bdef6edfda637bf701e39caeb36eb4e56bbfee61cebadf5003 |
| print-renderer | sha256:30b9afd027dd854d68f4aef28a1f5a4cfe6eab015c63b49e6c45e12a93d17c8f | sha256:8725a310ec1b6cc4363b01ea07c6ff58279581d7ef90e9f5ad29347097fc9bf9 |

Build: built=true, revision/tree совпадают. Pins загружены и сверены с точными
revision/tree, operator-context.env сохранён с mode0600; ответ
RELEASE_CONTEXT_SAVED. Capture: captured=true, transport=uds, реальные baseline
images из таблицы. Сохранены ordered Compose inputs и прежний aware runtime.
Новые IPC volumes: cisstat_renderer_ipc_bf260ff19c9b и
cisstat_renderer_ipc_bf260ff19c9b_candidate. Prepare: prepared=true.
Старые release bundles/images/inputs/volumes не удалялись.

### A/B, candidate и recreate

A/B нового renderer завершился CHROOT_RULE_CANDIDATE. Builtin/reference:
exit1/no usable sandbox, isolation_ok=true; namespaces: namespace_status0,
контролируемый sys_chroot refusal, isolation_ok=true. Namespaces-chroot:
exit0, namespace_status0, smoke_verdict=passed, isolation_ok=true.
Отчёт: <bundle>/ab.json. Sandbox не отключали и не расширяли.

Candidate поднят Healthy с точным новым image. candidate-first.json:
passed=true, phase=complete, mode=candidate-api-image; совпадают новый API
и renderer image IDs, общий candidate volume. Первый CID:
dc1130d1ed78a569a1d5d3e3cd30308a9fed27b5bf4516d30628a9cf393a00d2;
socket inode6332628. Hardening/TCP closed/lifetime_lock, API readiness/readonly,
cancel/deadline/request_cap и три PNG профиля PASS.

Далее только candidate получил SIGKILL; force-recreate --wait дал Healthy.
Повторный candidate-recreated.json: passed=true, recreate_verified=true;
новый CID9b66551464f9631fe77dc2a5572027c8a89947136ef591689a1b1466901e91e7,
inode6332616. Image IDs и volume сохранены. Negative/PNG checks снова PASS.
Новые API/renderer не проверялись подменой host-only клиента: оба candidate
акта имеют mode=candidate-api-image и правильный api_image_id.

### Preflight, drain и apply

Общий check: passed=true, rollback=false, три точных новых image IDs.
Перед остановкой production: active=[], blocked=false, uncertain_retained=8;
open_documents — rendering/worker_state=uncertain/count8. Эти восемь не
объявлялись завершёнными; команды reset/requeue/release/refund не выполнялись.

Оператор остановил cisstat-stack-web-1 и cisstat-stack-api-1; оба имени
подтверждены выводом docker stop --timeout30. Новых DDL/миграций/runtime activation/
source approval команд в релизе ARP-05 не было. Прежняя0040 сохранена.
Штатный apply --quiesced: action=apply, mutation_started=true, phase=started,
точные новые images. Readiness_checked=false у этого промежуточного ответа
сохранён честно; завершение подтверждалось отдельным live.

### Live и внешний HTTP

Live API→UDS→renderer: passed=true, phase=complete, mode=live-api.
Production renderer CID:
b2f95161ca1da5091d6ac4cd344ad0e9584150ec91368522cb9d2112f93e3d95.
Volume cisstat_renderer_ipc_bf260ff19c9b, socket inode6294262 до/после тот же.
Parent hardening/TCP closed/lifetime_lock=true; UID/GID10001,
socket0660/directory0750; PIDs limit512/peak148, memory2GiB.
PIDs max и memory max/OOM/OOM-kill events0. API readiness/readonly=true;
client_source_sha256=ab78459f25b1e8052a888d0416b6044225fa1b560cb91cda71cc2f6ce6a6be4f.
Cancel/deadline/request_cap PASS. Client uid0/groups0,10001 — штатный
ограниченный API-клиент, renderer по-прежнему uid10001.

PNG smoke figure-landscape/a4-landscape/a4-portrait: все signature/CRC/dimensions/
pHYs300ppi/IDAT/IEND checks PASS; bytes244388/320733/205445. SHA256 каждого
профиля совпадает между candidate-first, candidate-recreated и live.
Live recreate_verified=false ожидаем: фактическое пересоздание доказано
отдельным candidate report, на production SIGKILL не выполнялся.
Внешние проверки: web HTTP200 и api HTTP200.

### UI и границы приёмки

Оператор открыл /admin/resources под личным ADMIN/MFA и подтвердил блок
«Индивидуальный профиль». После нажатия «Загрузить индивидуальный профиль»
прочитан серверный snapshot 2026-12-11T17:39:42.406Z
(11.12.2026 20:39:42 МСК): prepared version0, действующая версия — нет
административного периода; показаны starter, политика выбранного Account,
nullable/zero пояснение и поля «Строк профиля», «API в месяц профиля».
Это подтверждает загрузку формы/read context, не только статического заголовка.

Дополнительно оператор подтвердил: под активным аккаунтом PNG скачивается.
Job ID, HTTP receipt/GET и отдельная полная проверка всех научных экранов
в чат не передавались; такие проверки выполненными не объявляются.
Под истёкшим аккаунтом вход по-прежнему показывает «Доступ к аккаунту запрещён.
Обратитесь к владельцу или администратору». Новый период ему не выдавался,
чтение/подготовка профиля не продлевают доступ. Улучшение этого сообщения
относится к ARP-06; приёмка выдачи после expiry этим отказом не подтверждается.

После UI-проверки остановлен только candidate:
cisstat-pgv13-bf260ff19c9b-candidate-print-renderer-1 — Stopped.
Контейнер/volume сохранены. Production этим stop не останавливался.

Финальный read-only срез из действующего API:

```json
{
  "schema_ready": true,
  "runtime_enabled": true,
  "accounts_with_new_period": 0,
  "approved_funding_sources": 0,
  "uncertain_retained": 8
}
```

Итог: технический coherent rollout ARP-05 завершён; UI-чтение профиля и PNG
под активным аккаунтом подтверждены оператором. Финальное число uncertain8
совпадает с drain; поимённый повторный снимок старых jobs/holds не снимался.
Новых административных periods и approved sources на VM пока нет.
Подготовка/сохранение policy, preview и issue конкретного production периода
с finite funding/credit этой UI-приёмкой не заявляются. Следующая фактическая
выдача требует явно согласованных ёмкостей/UTC окна источника и выбранного
профиля; произвольные тестовые лимиты из fixtures в production не переносить.

Дальнейшие релизы/откат — текущим release.py с captured ordered Compose inputs,
UDS и aware baseline. Откат images не откатывает DB/history/holds. Сохранять
этот bundle, контекст, baseline images/volumes и прежние ARP-04 references.
pgv13_certified=false остаётся ожидаемым: technical smoke и UI-наблюдения не
заменяют отдельный полный content/visual/OCR/job-download акт.

Для записи прочитан полный worklog14 с точного GitHub refca7d410,
исходный Git blob SHA07808dc39f55e4ebeabb65dc7bf32a52a5ec0c12 проверен.
Предыдущая committed история сохранена побайтно; добавлена только эта секция.
Код/роуты/SQL/local_gates не менялись, сборки для самой записи не нужны.
Поставка — ZIP с одним worklog/worklog14.md и полным журналом; состав/CRC/
byte parity проверены. Дополнительных VM-команд для записи не требуется.
Commit/push агентом не выполнялись.

Проверка документационной поставки: git diff --check PASS; actual ASGI/AUTH00
parity PASS — API293/inventory293, bindings297, entries687, added/missing[].
Runtime source fence и основной Git index неизменны.

---

## ARP-06 — понятный отказ при входе (12.12.2026)

Синхронизация по прямому заданию тимлида: точный main ref
75c9eb83700ed5a56d9d7870aaa2665e10949363. Создан отдельный detached worktree;
старый checkout с результатами ARP05 сохранён. Commit/push агентом не выполнялись.
В этой ревизии текущий журнал перенесён в worklog15; продолжена именно эта
история, весь исходный префикс журнала сохранён побайтно. Прочитаны AGENTS.md,
план, текущая auth/session/external-entry цепочка и регламент штатного релиза.
Проект/точки изменения/риски составлены до кода в docs/arp06/login_refusals.md.

Проблема: available_accounts правильно отсекает expired/suspended/closed Account,
но пустой результат терял причину и выдавал общий account_access_denied.
Общий private login_denial_code теперь на уже принятом решении об отказе
читает только own subject→membership→Account: expiry, suspended/closed, revoked
membership, отсутствие привязки либо mixed blockers. Явный чужой/несуществующий
UUID одинаково запрещён. SQL параметризован, DISTINCT выдаёт только ограниченные
CASE-категории; названия/UUID/ресурсные факты в ответ не добавляются.

Чтение применяется после live password/Identity проверки либо корректного email
proof/OIDC claims+binding, а также после origin/TTL/subject-bound selection.
Неверный proof/неактивная Identity/неизвестный OIDC binding не раскрывает Account.
MFA, CSRF, rate limits, valid-account selection, cookies/session issuance и
ошибочные UoW rollback сохранены. Reader никогда не выдаёт admission. Ошибка
failed email consume по-прежнему откатывает consume в транзакции; успешные
consume/selection одноразовы. Повторный корректный expired email proof получает
отказ и не создаёт trial/период/credit. Изменять consumption-on-refusal контракт
вне этой задачи не стали.

Общий authClient объясняет причины и для expiry — необходимость нового периода
через владельца/администратора, без обещания автоматического продления.
LoginScreen не выполняет navigate/refresh на refusal; смена логина сбрасывает
предыдущие own account choices/UUID, внешний selection имеет «Начать заново».
Raw server messages и секреты не отображаются. Обе оболочки используют этот UI.
Активный Account с expired grant продолжает входить; научная операция отдельно
проверяет scope. Не изменены CU/trial receipt/lots/postings/claims/reservations,
старые uncertain/holds, квоты и выпуск административного периода.

TDD и локальные результаты (протоколы scripts/arp06/protocols):
- Исходные RED: UI 8 fail/1 pass; native PostgreSQL 6 fail/3 pass; unit выявил
  отсутствие reader и недопустимое принятие пустого нового native-корпуса.
  Дополнительные RED выявили stale Account choices и отсутствие restart.
- Итоговый strict AUTH19 runner: 62 tests OK, 0 skips; из них 10 новых native
  ARP06. Реальные PostgreSQL16.2 TCP loopback и ASGI; mail/IdP HTTP transport
  controlled, RS256 signatures/issuer/audience/nonce validation реальные.
  Проверены inclusive expiry boundary, password/email/OIDC/selection, foreign
  vs random UUID, неправильный/expired/replayed proof, CSRF/Origin, inactive
  Identity, несколько Accounts, отсутствие SID/renewal, repeated trial history.
- Strict admin_resources native: 72 tests OK, 0 skips; ARP00–05 и named ADMIN/MFA
  регрессии зелёные. Production DB/секреты/учётные данные не использовались.
- Полный Jest: 322 passed suites / 3687 passed tests, 0 failures; прежние
  1 skipped suite / 2 skipped tests не выдаются за новую native-проверку.
- Scoped local_gates: auth04 (22 unit), auth05 (4), auth19 (19), auth06
  (52 UI +3 unit), auth01 (26 unit × default/CP1251/CP1252 и generated parity),
  admin-resources (61 unit+62 UI), pgv-png-overflow и rules PASS. Сам scoped
  запуск без live DSN корректно пишет, что native не проверен; отдельные два
  strict native запуска выше являются фактическим PostgreSQL evidence.
- Node22.23.5: renderer build, typecheck обеих оболочек, embedded и standalone
  production build PASS. Полный CI/Windows runners/PG18 здесь не запускались;
  будущий зелёный GitHub CI и VM приёмка отдельно.

Роуты проверены фактически: API293/inventory293, registry bindings297, entries687,
added/missing[]. Все687 существующих entries равны базе; новые URL/method/DTO/
proxy allowlist/guards не вводились. Изменён контракт объяснения существующего
отказа после proof. AUTH00 observed review для auth.entry/auth.external уточнён,
добавлены reviewed sources и обновлены inventory fingerprints/Markdown карта.
AUTH01 generated registry/TS и proxy parity PASS. Local_gates включает новый
UI-корпус; существующий CI AUTH19 PG16/18 вызывает обе обязательные непустые
suites, skip или пустая suite не считаются PASS.

Новых DDL/миграций/ENV/secrets нет. На VM нужны новые API/web и по регламенту
полный coherent release API/web/renderer; команды и UI-приёмка docs/arp06/vm.md,
полная последовательность regular_release/08_december_2026.md §§4–17. Base-only
Compose recreate запрещён регламентом, baseline/IPC/исторические8 uncertain
сохраняются. Задача не выдаёт новый период и не снимает финансовые блокировки.
До commit/push тимлида и зелёного CI VM не изменялась. PGV13/14 certification
не заявляется. Поставка — только текущие changed/new пути из scripts/arp06/files.txt,
включая полный worklog15, дизайн, проверки, README VM, pack helper и delivery.json.

Финальный AUTH00: 69 unit tests OK; pre/post INDEX parity OK (613 discovery
surfaces). Для снимка использован отдельный временный GIT_INDEX_FILE; основной
index совпадает с HEAD, refs не изменялись. Полная reviewed inventory/source
parity и inventory --check PASS; git diff --check PASS.

Проверка поставки: чистый git archive базы75c9eb8 + фактически созданный ZIP;
все members/source bytes совпадают, inventory --check, actual ASGI check_routes
(API293/bindings297/entries687, added/missing[]) и AUTH01 generated parity PASS.
После этой проверки изменены только delivery evidence и эта запись журнала;
проверенный runtime source не менялся. Финальный ZIP собирается helper-ом с
каноническим manifest, проверкой CRC/exact members/source byte parity.

---

## ARP-06 — штатный релиз 1d62a147 на VM (12.12.2026)

Источник — переданные оператором выводы в этом диалоге. Commit/push и зелёный
CI сообщил тимлид; независимый просмотр GitHub CI в этой записи не заявляется.
Агент не подключался к VM, команды выдавались по одному блоку с проверкой
результата. Секреты не запрашивались. Новых миграций нет.

Revision: 1d62a1472feae806b03eff016a33b839f62297d6.
Tree: 9e4952a4394725d2a7c7aa928bd4a1120453a322.
Bundle: /opt/cisstat/releases/arp06-1d62a147-20261212T104957Z.
Stack project: cisstat-stack; production renderer project: deployment.
Candidate project: cisstat-pgv13-8406614f3f9d-candidate.

| Роль | Новый image ID | Captured baseline ARP-05 |
| --- | --- | --- |
| api | sha256:4b72f66acb26dd3d7df4e9f8820eacdefb3338ff6e825dda69bf595b57da8935 | sha256:db908e3d781ca993c55552ab01ed6b16c2f0f76d06505f75d0c73b19ef5f7d70 |
| web | sha256:d691459c68e45927908648f01de0e435c07db5587e6c3c9bf05b7a8e5d3794d9 | sha256:44e85eeeab613078f6b363eea1c39247d3e5dbdda2fbb4aa7e2bf6d4cc9a7c89 |
| print-renderer | sha256:7cbadb77b419e3c6479843d71ef1c6ba5139560225a224cc2369c950673a8448 | sha256:30b9afd027dd854d68f4aef28a1f5a4cfe6eab015c63b49e6c45e12a93d17c8f |

Build built=true; revision/tree сверены после загрузки pins, получен
RELEASE_CONTEXT_SAVED. Capture captured=true, transport=uds. Prepare prepared=true:
production volume cisstat_renderer_ipc_8406614f3f9d и отдельный
cisstat_renderer_ipc_8406614f3f9d_candidate.

A/B: CHROOT_RULE_CANDIDATE. Во всех четырёх arms isolation_ok=true;
namespaces-chroot exit=0, namespace_status=0, smoke_verdict=passed.
Builtin/reference отказали no usable sandbox; namespaces — sys_chroot;
это ожидаемые отрицательные arms. Sandbox не отключался.

Candidate-first: passed=true, mode=candidate-api-image, точные новые API/renderer
images; CID619cce5b71cfbf5f14580a113b1af696a15572673fdb9801dc9037df86a7c75d,
inode6292616. SIGKILL затронул только candidate. После force-recreate Healthy,
candidate-recreated: passed=true, recreate_verified=true; новый
CID509eb6fec892d0a1818e0a5b960479e98e44e8baf4c39ca64b39422dbc474121,
inode6292612, те же images/volume. Hardening, readiness/readonly, lifetime_lock,
cancel/deadline/request_cap и три PNG профиля PASS в обеих проверках.

Preflight: passed=true, rollback=false, три точных новых images.
Drain: active=[], blocked=false, uncertain_retained=8; восемь open documents
rendering связаны с worker_state=uncertain. Reset/requeue/refund не выполнялись.
Оператор подтвердил остановку cisstat-stack-web-1 и cisstat-stack-api-1.
Apply --quiesced: action=apply, mutation_started=true, phase=started,
readiness_checked=false; исходный operation report не редактировался.

Live: passed=true, phase=complete, mode=live-api, нужный renderer image.
Production CID15d2916ea4eb83e790edcc600d71fd343826d0e909e8a45e4d717e70e5c6b1fe;
volume cisstat_renderer_ipc_8406614f3f9d; socket inode6292631 до/после.
UID/GID10001, socket0660/directory0750, PID limit512/peak278, memory2GiB;
pids max и memory max/OOM/OOM-kill events0. Hardening/TCP closed/lifetime_lock,
API readiness/readonly и cancel/deadline/request_cap PASS.
Client source SHA256:
ab78459f25b1e8052a888d0416b6044225fa1b560cb91cda71cc2f6ce6a6be4f.

Три PNG figure-landscape/a4-landscape/a4-portrait прошли signature/CRC/dimensions/
pHYs300ppi/IDAT/IEND; bytes244388/320733/205445, hashes совпадают между обеими
candidate и live проверками. Live recreate_verified=false ожидаем:
восстановление проверено отдельно на candidate, production не подвергался SIGKILL.
Внешние ответы: web HTTP200, api HTTP200.

### UI-приёмка и завершение

После Ctrl+F5 оператор передал сообщение входа истёкшего Account:
«Срок доступа аккаунта истёк. Для продления нужен новый период доступа.
Обратитесь к владельцу или администратору. Повторный вход не продлевает срок.»
Понятный текст ARP-06 подтверждён в production. Отдельная проверка отсутствия
SID/cookie либо повторный DB-срез периодов в этой UI-приёмке не выполнялись.

Оператор подтвердил, что в активном аккаунте рабочая область открывается.
Новый V01 v1: «Лист A4 (альбомная)», создана по отображению UI
12.12.2026, 15:29:52; готов PNG383,6КБ, hash prefix d9b70fe6db33…;
rendition drend-c83079e4041c47c69747b65d69dc0fc0, путь
/api/v1/documentation/renditions/drend-c83079e4041c47c69747b65d69dc0fc0/content.
После просьбы скачать и открыть PNG оператор подтвердил «Файл ок».
Полный hash, document job ID и отдельный HTTP GET receipt не передавались.
После проверки загрузки индивидуального профиля в /admin/resources оператор
ответил «Все работает. Отключаем кандидата»; отдельный snapshot профиля не снимался.

Остановлен только candidate штатным compose stop --timeout30 print-renderer:
cisstat-pgv13-8406614f3f9d-candidate-print-renderer-1 — Stopped.
Контейнер/volume не удалялись, production этой командой не останавливался.
Техническое переключение API/web/renderer, live, HTTP и перечисленные
UI-проверки завершены. Другие production login-сценарии (SSO/selection,
suspended/closed/revoked), все научные экраны и полный PGV-акт этими
наблюдениями не сертифицируются.

Финальный повторный срез uncertain после apply не запрашивался; число8
подтверждено на drain. PGV13/14 certification не заявляется,
pgv13_certified=false сохранён. Baseline/bundle/inputs/images/volumes
сохраняются для штатного отката; миграции и финансовые действия не выполнялись.

Для документальной поставки прочитан полный worklog15 точного ref1d62a147,
Git blob ea41b8cc8c999d2d098ab5bb75976d7e8b1a9645. Исходная история сохранена
побайтно, добавлена только эта запись. Код/роуты/SQL/local_gates не менялись;
новые тесты, сборки и повторные runtime-гейты для записи не требуются.
ZIP содержит только worklog/worklog15.md. Commit/push агентом не выполнялись.

---

## ARP-07 — TDD, security и регрессии (12.12.2026)

По прямому заданию тимлида выполнен Git fetch точного
1d62a1472feae806b03eff016a33b839f62297d6 и создан отдельный detached worktree
CISStat-TS-Analysis-arp07. GitHub connector подтвердил commit ARP-06.
Старые деревья/результаты сохранены. AGENTS.md и весь план изучены;
проект, точки изменения, риски и порядок до реализации: docs/arp07/design.md.
Commit/push агентом не выполнялись; main и основной Git index не менялись.
Секреты/production DB не запрашивались. Эта запись продолжает полный worklog15
с принятой в этом диалоге VM-приёмкой ARP-06, её история сохранена побайтно.

Добавлены19 native tests в tests/integration/test_arp07_regressions.py и четыре
unit evidence guards в tests/unit/test_arp07_gate.py. Матрица всех обязательных
сценариев §8: docs/arp07/acceptance.md. Существующие ARP-00…06 не вырезаны.
Strict admin runner требует восемь непустых suites, skips/zero/failure/missing
DSN не PASS. При первой пустой suite завершает discovery; старые missing-suite
проверки сохраняются. Один старый skipped-evidence mock обновлён7→8 suites.
ARP-04 fixture принимает runtime_enabled=False только для RED-control;
production writer/readers/schema/runtime authority не менялись.

TDD: red-gate.txt фиксирует отсутствие обязательного ARP-07 в исходном runner.
После включения suite четыре новых unit GREEN. Red-missing-access запускает
тот же сквозной test на fresh PG без fixture activation: expected assertion
failure на access_resources_not_ready. Setup/import errors, skips, unrelated
failure и неожиданный PASS не принимаются runner-ом (отдельный unit guard).
Это контролируемый RED отсутствующего допуска, не найденный production дефект.
Первые построительные прогоны корпуса исправляли только подготовку fixtures:
форму /auth/me, ownership deferred constraints, подтверждение date_column,
имя content_sha256 и прямой Origin request. Их ошибки не выдаются за ошибки
runtime и не подменяют финальное GREEN evidence.

Сквозной GREEN: expired trial до/после edit-only отвечает account_expired,
диагностика видит недопуск, preview не пишет; funded issue/replay даёт один
результат. Новый login/upload/validate/stats проходит real ASGI app/lifespan
с durable PostgreSQL. Перечитаны analysis claim и spent10→11 без сброса
истории. V01 worker доводит job до ready; HTTP download проверяет exact
content hash. После следующей period/login прежние документ/claim доступны.
PNG loopback transport выдаёт protocol-double page set: admission, worker,
validators, storage, publication и HTTP download настоящие, SSR/pixels/UDS/
sandbox/PGV13/14 certification этим тестом не заявляются.

Security: Origin/CSRF/MFA, anonymous/owner/API-key refusal; replay после потери
ответа, changed-payload conflict, revoked ADMIN replay; два разных named ADMIN
с реальным MFA и concurrent transactions получают200/409, period/credit/audit
не дублируются. PostgreSQL faults на mandatory audit и последнем receipt INSERT
дают503 без приватной ошибки и откат всех сравниваемых бизнес-строк/outbox;
retry выдаёт один период. Проверены active Account/expired grant, funding
capacity/pause/coverage, MULTI bound acknowledgment/выбор/sibling isolation,
Identity/membership/Account/wallet blockers и полуоткрытый ends_at.

Renewal: prepared policy не меняет caps; issue инвалидирует старый SID,
сохраняет sibling SID; новая сессия и ранее выданный API key видят новый
row limit и запрещают oversized upload. Worker claim и publication после
funding pause запрещены, callback не вызван, holds/jobs/documents неизменны.
Созданы восемь реальных admitted/claimed/uncertain render workers: reserved8,
renewal409 access_transition_busy, весь снимок сохранён. Истёкший promotional,
обычный purchased и два purchased lots с реальными refund/dispute wallet holds
не изменяются при period без нового CU; pending25000000 сохранены. Полная
provider refund/dispute saga этим корпусом не создавалась; её tables также
перечитаны без изменений. Terminal closed/old quota/scope/receipt guards
дополнительно выполняются в сохранённых существующих suites.

Финальная проверка:
- Strict admin PostgreSQL16.2 TCP loopback: 91 tests OK, 0 skips (72 прежних +19
  ARP-07); последняя версия включает pending refund/dispute holds.
- Strict auth19 PostgreSQL16.2: 62 tests OK, 0 skips, включая ARP-06 login.
- Scoped local_gates: admin-resources, auth19, auth06, auth07, auth05, auth04,
  auth01, auth00, rules — все PASS. Admin contracts65 unit +62 UI, AUTH00 69 unit;
  INDEX parity613 discovery surfaces. Использовался отдельный GIT_INDEX_FILE;
  основной index побайтно прежний. Scoped run без DSN честно пишет, что native
  не проверен им; реальное evidence — два строгих native запуска выше.
- Полный Jest: 322 passed suites, 3687 passed tests, 0 failures; прежние
  1 skipped suite /2 skipped tests не считаются новым native PASS.
- Node22.23.5: renderer build, обе shell typechecks и embedded/standalone
  production builds PASS. Docker images и production переключение не выполнялись.
- Actual ASGI check_routes: API293/inventory293, registry bindings297, entries687,
  added/missing[]. Все687 entries и policy semantics совпадают с exact base.
  AUTH01 generated OpenAPI/TS parity PASS; proxy/DTO/routes не менялись.

AUTH00 reviewed_sources дополнен новым native corpus, unit guards и optional
local runner; обновлены fingerprints пяти изменённых проверочных источников
и трёх новых. Маршрутная Markdown-карта побайтно прежняя; JSON/review updated
без ослабления drift checks. Scripts/local_gates.py/.md включают новый unit
и описывают native. Существующий CI admin_resources.yml PG16/18 вызывает тот
же strict runner, новый workflow не нужен. Сам GitHub CI/Windows/PG18 этим
локальным запуском не заявляются — выполняются после commit/push тимлида.

Новых runtime исходников/миграций/ENV/secrets нет. Docker COPY inputs приложений,
научный код и sandbox/deadline/size limits прежние. Для этой tests/gates/docs
поставки пересборка и coherent apply на VM не нужны; принятый ARP-06 bundle,
baseline/images/IPC volumes сохраняются. Новые production periods/credit,
financial recovery и ARP-08 приёмка не выполняются автоматически.

Поставка: scripts/arp07/files.txt, pack_zip.py, delivery.json, docs/arp07,
финальные протоколы, обновлённый план и полный worklog15. ZIP только changed/new
пути текущей задачи. Проверяются manifest/exact members/CRC/source byte parity,
сохранённый worklog prefix, отсутствие runtime diff и применение ZIP на чистую
git archive базы1d62a147 с inventory/check_routes/AUTH01 parity. Git diff --check
PASS. После сборки пакета runtime/test sources больше не меняются.

---

## ARP-07 CIFIX01 — скрытая pytest-зависимость native fixture (12.12.2026)

Тимлид сообщил: локальные гейты зелёные, GitHub PostgreSQL16/18 jobs упали
на ModuleNotFoundError: pytest в единственном сквозном ARP-07 тесте.
GitHub connector подтвердил commit d1d01702eda67df6741628b4e8b1cb4e6b6e6af9
и run48979232445: postgres16/18 failure, contracts Ubuntu/Windows success.
https://github.com/DimmDay/CISStat-TS-Analysis/actions/runs/48979232445
Все35 файлов опубликованной ARP-07 поставки сверены по Git blob SHA с GitHub;
текущий журнал взят из точного committed ref, SHA4e656a1c79f5df8bb69300b24989a1e0e052f1b4.
Его полный префикс сохранён побайтно. Основной Git checkout/index/refs не
переключались; работа продолжена в отдельном существующем ARP-07 дереве.
Commit/push, повторный запуск GitHub CI и VM действия агентом не выполнялись.

Причина — protocol_renderer импортировал package из pytest-test module
scripts/pgv14/test_page_sets.py, который на уровне модуля импортирует pytest
и scripts/pgv13cert/test_contracts. CI native устанавливает apps/api requirements
и scripts/authcert requirements (pgserver/psycopg), без pytest. Локальный dev
venv уже содержал pytest и скрывал эту зависимость. Это пропуск предыдущей
проверки соответствия CI dependencies, не поломка runtime допуска или renderer.
Дизайн до исправления, риски и применение: docs/arp07/cifix01.md.

TDD RED: fresh subprocess с запретом pytest/_pytest воспроизводит точно
ModuleNotFoundError: pytest на исходном committed protocol_renderer.
Новый unit также запрещает импорт прежних чужих fixture suites и на исходном
коде падает. Оба отрицательных протокола сохранены, не выдаются за PASS.

Исправление: scripts/arp07/page_set_fixture.py — одноцелевой V01 one-page
protocol builder (stdlib + существующий API print schema). Native HTTP fixture
импортирует его; прежняя привязка V01 refs/pages/metadata перенесена в helper.
Старые pytest suites, CI dependencies/workflows и production validator/worker
не менялись. Новый unit из существующей test_arp07_gate запускается в fresh
Python subprocess без доступных pytest imports: loopback HTTP, три профиля,
реальный page-set/PNG/hash/300ppi validator, frozen payload binding и foreign
result_ref refusal. Пропуска PNG-шага и weakening asserts нет.

GREEN проверки:
- Полный strict native admin runner на PostgreSQL16.2 TCP loopback, с imports
  pytest/_pytest и прежних fixture suites намеренно заблокированными:91 tests
  OK,0 skips (233.921s). Установка pytest в dev venv не удалялась: это импортная
  изоляция, не заявление о fresh pip environment или о повторном GitHub PASS.
- Все19 native test names сохранены; unit evidence guards4→5, без удаления.
  Пять targeted unit tests OK; admin contracts66 unit +62 UI, AUTH00 69 unit.
- admin-resources и auth00 local gates PASS; INDEX parity613 surfaces, полный
  reviewed inventory/source parity. Отдельный GIT_INDEX_FILE; основной index
  побайтно прежний. Missing/empty/skip/failure native guards сохранены.
- Actual ASGI check_routes: API293/inventory293, bindings297, entries687,
  added/missing[]. Все687 entries и policy semantics совпадают с d1d01702.
  AUTH01 generated OpenAPI/TS parity PASS. API/DTO/proxy routes не менялись.
- Renderer build, обе shell typechecks и embedded/standalone production builds
  PASS на Node22.23.5. Полный Jest/Windows/PG18 повторно здесь не запускались;
  свежий GitHub PG16/18 будет проверяться после commit/push тимлида.

AUTH00 reviewed_sources добавлен helper; обновлены fingerprints трёх изменённых
проверочных источников: local_gates.md, native corpus и unit guard. Маршрутная
Markdown-карта не меняется; JSON/review обновлены без изменения policy semantics.
Local_gates.py уже вызывает unit module, дополнительная регистрация не нужна;
local_gates.md описывает CI dependency guard и hotfix staging manifest.

Runtime/научный код/Docker COPY inputs/SQL/ENV/credentials прежние. Новых
миграций, funding/credit/access periods, recovery/refund/requeue и VM build/apply
не требуется. PNG protocol bytes не объявляются SSR/pixel/sandbox сертификацией.

Пакет CIFIX01 содержит только новые/изменённые в этой поправке файлы поверх
опубликованного d1d01702; предыдущая полная35-file поставка повторно не выдаётся.
Состав: scripts/arp07/cifix01/files.txt, metadata delivery.json, протоколы,
обновлённые тесты/helper/карта и полный worklog15. Проверяются manifest/exact
members/CRC/byte parity и применение ZIP на проверенную GitHub baseline;
inventory/check_routes/AUTH01 и no-pytest unit повторяются на overlay.
Git diff --check PASS; test/runtime sources после верификации не изменяются.

---

## ARP-08 — контракты, поставка и программа VM-приёмки (12.12.2026)

По прямому заданию тимлида выполнены fetch точного
8dc27b8f080cdb3e00d9c6931c6e6a629e00f7f1 и отдельный detached worktree
CISStat-TS-Analysis-arp08. Прежние dirty trees/поставки сохранены. Изучены
AGENTS.md, полный план и ARP-04/05/06/07/CI/release контуры. Проектирование,
точки изменения и риски до реализации: docs/arp08/design.md. Main/index не
переключались; commit/push агентом не выполнялись. Полная предыдущая committed
история worklog15 сохранена побайтно.

GitHub connector проверил base8dc27b8:50 successful completed push workflows.
Для admin-resources, AUTH19, AUTH06 отдельно прочитаны jobs PG16/18 и Ubuntu/
Windows contracts; AUTH00/AUTH01/Jest OS jobs успешны. Сохранены IDs/результаты
в protocols/github-base-ci.json. Это CI только исходной базы, не будущего
ARP08 commit, который должен пройти свой CI после commit/push тимлида.

Добавлен scripts/arp08/verify.py --check в обязательный admin-resources gate:
actual ASGI/proxy/AUTH00; AUTH01 generated DTO/registry; ARP01 schemas/examples;
reviewed wire snapshot7 admin/resources paths со всеми32 referenced schemas;
SHA256 normal-LF всех40 существующих SQL. Baseline закреплён на exact8dc27b8,
--check ничего не генерирует. Новый endpoint/DTO/guard и новая миграция не
потребовались. Проверка не подключается к DB/Docker, не читает credentials.
Её PASS явно содержит vm_accepted=false и не является production актом.

TDD: четыре новых unit tests сначала RED (verifier отсутствует), затем отдельный
RED unsafe/case-alias manifest paths, после реализации GREEN. Проверяются nested
schema drift/transitive refs, unresolved references, изменение/добавление/
удаление SQL, CRLF/LF parity, duplicate/drive/traversal/noncanonical/missing/
symlink paths и case collisions для Windows. Реальный pack_zip.py вызывает тот
же validator, затем проверяет exact members/CRC/source byte parity. Старые
native/CI guards не удалены и не ослаблены; native denominator остаётся91.

Проверки:
- Admin native PostgreSQL16.2 TCP loopback91 OK/0 skips; auth19 native62 OK/0 skips.
- local_gates admin-resources/auth06/auth01/auth00 PASS. Admin contracts70 unit
  (66 прежних +4 ARP08),62 UI; AUTH00 69 unit; INDEX/source parity613 surfaces.
  Использовался отдельный GIT_INDEX_FILE; основной index побайтно прежний.
  Scoped run без DSN не выдаётся за native; фактическое native evidence отдельно.
- Renderer build, обе shell typechecks и embedded/standalone production builds
  PASS на Node22.23.5. Полный Jest/Windows/PG18 повторно локально не запускались;
  их успешный base CI выше не подменяет проверку будущего commit.
- Фактический ASGI API293/inventory293, registry bindings297, entries687.
  Все687 entries и policy semantics совпадают с base8dc27b8; added/missing[].
  AUTH01 schemas/DTO/TS и proxy allowlist не менялись. SQL файлы не менялись.

AUTH00 reviewed_sources добавлены verifier, unit и wire/SQL baseline; обновлены
fingerprints local_gates.py/.md. Markdown карта маршрутов прежняя, JSON/review
обновлены без policy reclassification. CI admin_resources.yml уже вызывает этот
gate на Ubuntu/Windows; новый workflow/dependency не нужен. Staging по manifest
scripts/arp08/files.txt, команды проверки/поставки — docs/arp08/vm.md.

VM-приёмка: подготовлен пошаговый read-only schema/runtime snapshot (RO/RR),
сверка actual images, повторный live API→UDS→renderer на прежнем exact bundle,
HTTP и UI обеих оболочек/тем. Отдельно описан funded workflow с согласованными
Account/profile/source/UTC/envelope/explicit CU, issue receipt, authoritative
reread, новый login/upload/операция/PNG и проверка прежней истории/holds.
Шаблон акта — docs/arp08/vm-acceptance-template.json, статус awaiting_operator.

Исторически в этом диалоге принят coherent runtime1d62a147 и stopped candidate.
Read-only source comparison приложений/config/dependencies/deployment/shipped
scripts с1d62a147 показывает отсутствие изменений с тех пор, включая ARP08.
Поэтому для этой поставки VM image build/recreate/apply не требуются. Labels
image revision1d62 при source checkout8dc/следующем docs-only SHA не ошибка.
Новые production schema/runtime/live snapshots здесь не получены. Текущие
heads/sources/uncertain нельзя выводить из исторических0/0/8. Actual VM probe
и funded issuance не выполнены, новый credit/period/source не созданы.

Для согласования объёма фактической VM выдачи задан отдельный вопрос тимлиду;
без Account, источника и утверждённых лимитов/окна финансовые/доступные writes
не делаются. Технический пакет завершён; технический VM акт и funded VM акт
остаются pending до фактических выводов оператора. Это не объявление полного
производственного завершения ARP-00…08. Прежние uncertain/holds/old trials/lots,
0040 и aware rollback baseline сохраняются. PGV13/14 certification отдельна.

Поставка — только текущие changed/new пути, полный worklog15, reviewed baseline,
TDD/native/gates/build/CI protocols, VM runbook/template и manifest/pack helper.
ZIP проверяется по exact members/CRC/source bytes и поверх clean git archive
base8dc27b8 (inventory/actual ASGI/AUTH01/verifier/unit). Git diff --check PASS.
Runtime/test sources после завершающей проверки не меняются.

---

## ARP-08: UI acceptance / PGV context identity fix (in progress) (14.12.2026)

Фактическая VM выдача: root sponsor ee6963f3-5ce2-4202-a0ed-a88e050a6e0a
создан и отдельно approved active (source version1, approval version1).
Согласованные параметры account ab708e12-1975-4b5a-9165-2d889dc9191a:
конец2027-12-14T00:00:00Z, analyses1000000, API999999/UTC-month,
concurrency32, envelope9000CU, дополнительное начисление9000CU.
Первоначальный preview API50000/concurrency1 соответствовал реально
сохранённому prepared profile v4 (API null, concurrency1). После корректного
сохранения и authoritative reload preview показал согласованные значения.
Чтение до выдачи после MFA redirect: periods_issued0, credited0, head null.
Повторный ввод в пределах5-minute MFA window завершился сообщением UI:
«Новый период выдан, состояние перечитано». Это observed UI receipt;
post-issue DB count/lot/source и сохранность прежних holds ещё не сверены.
Повторная выдача/начисление не разрешались и для исправления PNG не нужны.
После нового пользовательского входа workspace открыт без expired message.

В пользовательском UI обнаружен отдельный gap: нет общей сводки текущего
периода/analyses/API/concurrency; WalletPanel в AccountScreen ошибочно
вложен в multi ветку, несмотря на комментарий про mono. Исправление этого
экрана в текущий PNG patch не входит. Полное «сохранить исследование» также
не следует обещать: сейчас journal/checkpoint, raw restore не применяет
промежуточные data snapshots. Контрольная точка «UI-приёмка: загрузка
завершена» сохранена пользователем, snapshot context ctx-1a9544d871e6513d,
ledger position40, revision0. Run RUN-0D92378267BB468BA8650B818B0AA752.
PNG «График» и «Паспорт» скачаны; distribution после refresh повторно409.
Ответ req-12f397db840a: expected screen context differs from frozen result.

Локальная HTTP репродукция: реальный multipart CSV → distribution → выбор
целевого/date столбцов → тот же численный distribution → POST visuals с
точными headers свежего ответа. Ref не менялся при изменённом context_id;
неизменяемый artifact старого контекста переиспользовался. Получен ровно
тот же409/message. Защита корректна; дефект в response identity.

Новый isolated detached worktree CISStat-TS-Analysis-png-context на последней
явно согласованной базе8dc27b8. Для итоговой поставки запрошен текущий VM SHA;
не синхронизировали main без нового явного указания, не commit/push.
Design docs/pgv-context-fix/design.md. Три meaningful HTTP TDD tests RED
(3 assertion failures) до runtime edit; после GREEN. Shared source facts
svis.source/3 включают захваченный context_id/data_revision. Один снимок
используется и в ref, и в cache, затем eager/lazy freeze. Старые v2/legacy
артефакты не переписываются; stale UI по-прежнему409 без новых artifacts;
повтор того же fresh export даёт тот же snapshot/job.

Проверки текущей базы: svis-sheet PASS (38 Python,181 Jest/13 suites);
svis-freeze и svis-dataset-meta PASS. Отдельная HTTP suite26 PASS.
AUTH00 inventory check PASS,687 entries и policy/evidence побайтно равны
base entries; обновлены4 source fingerprints (runtime, existing test,
existing native fixture, local_gates.md). Markdown карта маршрутов без
изменений; endpoints/methods/auth/SQL/public schemas не менялись.
Существующий svis-sheet собирает расширенную test class на Linux/Windows;
workflow/local_gates.py менять не требуется. Native source fixture теперь
включает тот же context-only transition и exact response-bound expectations.
Renderer build и embedded/standalone production builds PASS.

Дополнительная legacy pytest PGV03/10/11/12/auth09 suite:188 PASS,5 FAIL.
Тот же набор5 FAIL/188 PASS воспроизведён на неизменённом runtime8dc27b8;
это существующие fake renderer/profile assumptions, не новый regression.
Не выдаём эту дополнительную suite за зелёную и не меняем её в PNG fix.
Native HTTP fixture генерирует demo/constant/retail payloads после context
transition (202). Реальный Chromium PNG здесь пока BLOCKED: /usr/bin/chromium
есть лишь wrapper, /usr/lib/chromium/chromium отсутствует. Попытка штатного
Playwright install получила403 от download host. No bypass/skip/certificate;
native acceptance требует доступного Chromium в CI/локально или на VM.

Итоговый ZIP, merge актуального worklog/inventory и VM команды пока pending
текущего SHA. Только API runtime изменён; требуется штатный coherent release
API/web/renderer, новых миграций/новой выдачи периода/CU нет. После deployment
повторить PNG distribution в том же run, открыть файл и проверить повторный
экспорт; затем завершить DB и UI acceptance. На VM patch ещё не применён.


PGV context fix — финальная база поставки: оператор подтвердил VM checkout
1d62a147. Read-only GitHub main показал9b3872238d27f4603b0b786e324d43aa6dad8986
(ARP-08, parent8dc27b8). Получен exact commit в отдельный detached worktree;
ветка main/старые dirty worktrees не менялись. Source comparison подтверждает
полное совпадение исходных runtime/test/native файлов на1d62/8dc/9b387223.
ZIP строится на9b387223: сохранены ARP08 review/verifier/baseline и committed
worklog prefix (в исходной поставке отличалась одна пустая строка).
Проверены50 completed/success push workflows9b387223; будущий fix CI pending.
Pack helper использует уже покрытый ARP08 validate_manifest; AUTH00 review
добавляет только этот delivery script, не новую authority/route surface.
Текущая инструкция поставки — docs/pgv-context-fix/delivery.md; не применять
старое «ARP08 rebuild не нужен» к этому новому runtime patch. На VM теперь
нужен штатный coherent image release после нового commit/CI, без миграций
и без повторного issue/credit. Native Chromium всё ещё BLOCKED текущей средой.

Финальная проверка9b387223 overlay: AUTH00 полный gate PASS (69 unit,
inventory/worktree/index parity; temporary GIT_INDEX_FILE), основной index
SHA-256 до/после совпадает. ARP08 verifier PASS: actual ASGI293/inventory293,
registry297, все687 entries прежние,7 admin paths/32 schemas/40 SQL без drift;
4 ARP08 delivery units PASS. Основные gates/HTTP/build evidence перенесены
из isolated8dc worktree после source parity review. Новых semantic runtime
изменений после зелёных тестов нет (только уточнены docstrings v3).

ZIP clean-overlay на exact git archive9b387223 PASS: members/CRC/source bytes,
AUTH00 inventory, ARP08 wire/SQL,11 HTTP/unit tests и3 real HTTP source fixtures
после context-only transition. В финальном архиве меняются затем только
результаты проверки/журнал; код/guards/тесты совпадают с проверенным overlay.
ZIP текущего исправления —34 files, manifest scripts/pgv_context_fix/files.txt,
полный worklog15 включён. Production rollout и actual PNG UI acceptance pending.

---

## SVIS print defects — декомпозиция и таблицы «Валидации» (14.12.2026)

По прямому заданию тимлида исправлены два дефекта печати SVIS-контура из
UI-приёмки 14.12.2026. База f8008f96 (ARP-08/PGV context identity fix);
отдельный worktree не создавался — работа в существующем checkout, main/index
до финального staging не переключались. Commit/push агентом не выполнялись.
AGENTS.md и план upgrade_science_visual.md изучены; проект/точки изменения/
риски до реализации: docs/svis-print-defects/design.md. Секреты/production
DB не использовались. Полный префикс журнала сохранён побайтно
(/tmp/worklog15_prefix.md, md5 0a228a1b5f94473f8c6dd281653b9841).

### Дефект 1 — «Загрузка» → «График» → декомпозиция → «Скачать PNG»

Шаблон листа соблюдён, но график компонент занимал экранную ширину (~926 px)
посреди печатной формы (скриншот оператора, A4-альбомная). Корень: frozen
срез upload.chart.decomposition_series не нёс shared_chart — секция уходила
в legacy-ветку rendererCore (frozenSvgViewport экранного SVG), science-рамка
при этом полная. Растяжение SVG запрещено планом §5.2. Решение (паттерн
SVIS-10, не растяжение): экстрактор строит shared_chart kind=scientific из
ПОКАЗАННЫХ точек — 4 серии (Тренд/Сезонность/Цикличность/Остаток, role
component, hex светлой карты #2563EB/#16A34A/#D97706/#9CA3AF — паритет
экрана, units XOR из доверенного слоя, fallback unknown), axes x=time/y=
linear, series_data {t: epoch-ms UTC (наивные даты — UTC, паритет
build_timeseries_points), y}. Форма wire — каноническая contract-shaped
{kind, presentation, series_data} на верхнем уровне (RED нашёл: валидатор
rendererCore читает source.presentation, не .data). Любая неканоничная
точка (non-finite/непарсируемая дата) — отказ от модели ЦЕЛИКОМ, честный
откат к legacy-ветке; старые артефакты без shared_chart не переписываются.
prepare_shared_snapshot получил ветку scientific (axes/legend_ordering/units
из presentation — паритет timeseries); build_science_metadata —
source/coverage из series_data: показанный диапазон/число точек честные,
observed НЕ фабрикуется; input/valid/selected = original_count (очищенный
выровненный ряд STL). Renderer/scienceSheet/UI не менялись: ScientificChart
уже рендерит scientific на полную ширину и 37.5% высоты (layout.single,
§5.3 plot-frame) — Jest SSR-оракул геометрии зелёный уже на базе (это
гвард контракта, RED-свидетельство — только Python-канал).

### Дефект 2 — «Валидация» → «Типы данных» → «Скачать PNG» → «Не удалось создать PNG»

PNG навсегда в очереди; в «Документах» отказ. Корень: _validation_check_data
морозила {check_id, status, ..., items} БЕЗ канонической табличной формы →
prepare_shared_snapshot._table()=None (снапшот без shared_table) и
_table_content()=None → PrintRenderPayloadIncomplete «missing_section_content
… без frozen rows» → render job падает. Дефект затрагивает ВСЕ 9
html_table-видов «Валидации» (data_types.matrix + 8 *.overview), один
адаптер. Решение (response-bound freeze — печать = показанный экран):
срез дополнен {columns, rows, row_count, column_specs} + notes сводки:
data_types — из type_profile (экранная матрица ValidationTypeMatrix:
Колонка/dtype/Ожидаемый тип/Статус/Нарушения; статус локализован той же
картой: matched→Соответствует, mismatch→Несоответствие, profile→Профиль;
violations — number/dimensionless), пустой profile — честный откат к
items; обзоры — rows из items [{label,count}] (Показатель/Число нарушений);
notes — статус (done/warning/skipped+status_reason/pending)/Нарушений N/
область/правило/режим/ошибка — печатаются списком под таблицей
(rendererCore spec.notes). Прежние ключи среза сохранены (чтение истории
не меняется); TABLE_HEADINGS не тронуты (legacy-метаданные); старые
снапшоты продолжают печататься прежним путём без ретро-починки.
shared_table строится существующим _table() (column_specs: русские метки/
типы/units/na_reason) и печатается ScientificTable на всю ширину листа.

### TDD и проверки

- RED до реализации (протоколы — вывод unittest в этой сессии):
  DecompositionPrintSharedChart 2 (HTTP: frozen срез без shared_chart;
  адаптер: неканоничные точки), ValidationCheckPrintTables 3 (нет
  columns/rows/column_specs/notes), SharedPrintBridgeTests +2 (KeyError
  shared_chart/shared_table), ScienceSheetTests +2 (KeyError presentation
  в metadata scientific). Дополнительный RED-факт: первое предположение о
  форме wire ({...} в .data) отклонено валидатором rendererCore — форма
  канонизирована по контракту TS.
- GREEN: 78 тестов модулей svis05/svis06/svis10_bridge/svis11_sheet OK;
  pgv03 producer adapters + distribution triptych 78 passed; Jest
  sharedPresenter 8/8 (включая новый SSR-оракул полной ширины/высоты).
- Гейты: svis-print PASS (bridge/identity/binding + Jest + renderer tsc
  build), svis-sheet PASS (unit+HTTP+13 Jest suites), svis-upload-source
  PASS, svis-validation-preprocessing PASS, svis-dataset-meta PASS,
  pgv-png-ssr PASS, pgv-png-overflow PASS (после inventory --write).
  AUTH-00: дрейф только source_fingerprints ровно 8 изменённых
  reviewed-источников (inventory.py --write); counts/entries не менялись:
  API 293 / bindings 297 / entries 687, added/missing [] — РОУТЫ НЕ
  ЗАТРОНУТЫ (новых URL/методов/DTO/guards нет; policy_review.json не
  менялся).
- Средовые границы песочницы (честно, дельта-0): DATABASE_URL file: —
  артефакт песочницы, лечится env -u (урок worklog13); 3 предсуществующих
  FAIL корпуса pgv10/11 (fake_renderer/new_revision/post_visuals_202)
  байт-идентичны на чистой базе f8008f96 (git stash — те же FAILED-ID) —
  не регрессии этой поставки; тестовый мусор data/artifacts восстанавливал
  git checkout (tracked fixtures не тронуты, финальный статус — ровно
  файлы поставки). Chromium/native PNG в песочнице недоступен —
  svis-sheet-native остаётся за CI/VM, локально не заявляется. Node в
  песочнице v24.23.0 (не pinned v22) — Jest/tsc прошли, production builds
  оболочек повторить на Node22 у тимлида.
- scripts/local_gates.md дополнен разделом «SVIS print defects» (покрытие
  по существующим гейтам, состав шагов GATES не менялся); local_gates.py
  не менялся.

### Поставка и VM

Поставка — scripts/svis-print-defects/files.txt (15 файлов: 3 runtime,
1 renderer test, 4 test-модуля, inventory fingerprints, design, gates.md,
delivery/pack/manifest, worklog15); ZIP собирается pack_zip.py с
validate_manifest (exact members/CRC/source byte parity, canonical paths)
и выкладывается в открытый контейнер сессии (download/). Commit/push и
staging — тимлид; после распаковки:
  git add --pathspec-from-file=scripts/svis-print-defects/files.txt
  python scripts/local_gates.py --only svis-print,svis-sheet,svis-upload-source,svis-validation-preprocessing,pgv-png-overflow,auth00 --skip-install
Полный CI — по регламенту тимлида.

Изменён ТОЛЬКО API runtime (visual_producers/print_presenter/
science_sheet) — новый код в API image; web/renderer inputs прежние, но
штатный релиз coherent API/web/renderer по regular_release/
08_december_2026.md обязателен регламентом (base-only up запрещён; bundle/
baseline/IPC/8 uncertain/aware rollback сохраняются). Новых миграций/ENV/
секретов/выдачи доступа/CU нет; выданный период ARP-08 сохраняется.
VM-команды выдаются оператору по одному блоку после зелёного CI нового SHA
— от read-only git status до live/HTTP/UI и повторной UI-приёмки обоих
дефектов: PNG декомпозиции на всю ширину шаблона (plot-frame, легенда
компонент) и PNG «Типы данных» создан/открывается (матрица колонок +
сводка проверки), без повторной выдачи доступа/CU. PGV13/14 certification
не заявляется; старые frozen-документы остаются как есть (история не
переписывается).

### 14.12.2026 — hotfix2 поставки svis-print-defects: каталог jest-cases.json

Триггер: local_gates тимлида поверх первой поставки — FAIL pgv1314cert
144.9 c, остальные 50 гейтов PASS. Все 10 проверок pgv1314cert прошли,
упала строгая evidence_validation: новый Jest-кейс
sharedPresenter.test.tsx «decomposition scientific chart renders full
sheet width and page height fraction» (дефект 1) не был внесён в каталог
scripts/pgv1314cert/jest-cases.json — validate_jest: expected=428,
total=429, passed=429, missing=0, unexpected=1. Точный повтор инцидента
SVIS-01/hotfix1 (worklog13: каталог обязан пополняться новыми кейсами);
упущение возникло потому, что локальный зелёный протокол поставки
(green-gates.txt) прогонял только подмножество гейтов без pgv1314cert.

Исправление (RED→GREEN, протоколы red-/green-pgv1314cert.txt):
каталог дополнен ровно одним отсортированным входом (428→429, прежний —
точное подмножество, переименований нет); sha256(LF) jest-cases.json в
docs/auth00/inventory.json обновлён 16dee39f…→4d674333…; files.txt
поставки 19→21 строк. Ревалидация в песочнице (Node24, финальный Node22
прогон — за тимлидом): print_jest 429/429; pytest SELECTION pgv13/14
exit=0 (validate_junit 188 cases, backend=memory); validate_jest PASS
429/429; typography 18/18; CP1252 parity PASS; routes ok 293/297/687
added=[]/missing=[]; inventory --check ok; typecheck:all exit=0;
renderer_build exit=0; build:all exit=0. task_certification PGV-13/14
не заявляется (по определению локальных проб). Повторный ZIP (22 файла
ровно по files.txt) заменяет прежний; тимлиду — распаковать поверх,
git add по files.txt и прогнать pgv1314cert.

---

## SVIS validation PNG source — date_column терялся до рендера (14.12.2026)

По прямому заданию тимлида исследован повторный отказ «Зафиксированный
результат недоступен — откройте представление заново и повторите» после
SVIS print defects. Работа на exact main59849989f8926f083c520440ef9c07b54cfd241d,
без новой синхронизации/commit/push. AGENTS.md выполнен; план/точки изменения/
риски ДО runtime edit: docs/validation-png-source/design.md. Предыдущий полный
префикс worklog15 сохранён побайтно. Production/секреты не читались и не менялись.

Репродукция настоящим HTTP: multipart CSV → GET /session/dataset/validate200
→ POST /documentation/runs/{run}/visuals (точный запрос текущих кнопок без
явного date_column) →409 source_unavailable. VisualResult УЖЕ существует;
message: «обязательный ref снапшота недоступен: date_column». Тот же запрос
с date_column=date даёт202. Session.date_column=None после неперсистированной
«Структуры», хотя существующий validation.profile_sufficiency уже разрешил
дату. Это другой блокер перед renderer; прошлый фикс canonical rows работал,
но тесты подготовленных срезов не ловили потерю refs на реальном пути.

Исправление — три API source: routers/session.py захватывает session.date_column
или дату УЖЕ рассчитанного current_sufficiency, только если это строка из
канонического scope_df. Передаёт её в trusted params freeze. visual_producers
переносит этот факт в новые validation payload.data.date_column; params уже
включены в result_ref, поэтому смена только даты с прежним JSON ответа
создаёт новую immutable identity. visual_exports берёт frozen дату до
session fallback. Явная дата запроса и legacy fallback прежние. Никакого
нового детектора/науки при export, скрытого POST/подтверждения структуры или
выдуманного date ref; отсутствующая/несуществующая дата по-прежнему отказ.
Public DTO/routes/SQL/guards/квоты/renderer/UI не менялись. История не
переписывается; после deploy нужно выполнить валидацию заново.

TDD: шесть новых unittest HTTP tests в существующем
ValidationPrintAcceptanceTests (tests/api/test_svis11_1_source_acceptance.py).
RED на исходном runtime:12 assertion failures (9 table subtests + lazy/
frozen-date/ref-version), два защитных сценария уже проходили. После реализации
6 tests OK. Проверены все9 html_table kinds через real upload/validate/export
без явной даты и без подтверждения «Структуры», содержимое shared_table,
настоящий worker payload builder; lazy transfer с точными response headers;
дата frozen без _session_date_column; новый ref при одинаковом response JSON
и иной date selection с неизменными старыми bytes/refs; отсутствие даты и
ошибочное правило; stale context409 без новых print artifacts. Science
functions/detector на export запрещены test doubles. Отдельный реальный
finance CSV (demo_finance_ohlcv, выбран close) — все9 export202 с date=date,
session.date_column осталасьNone. Это HTTP/renderer inputs, не скачанный PNG.

Компилированный настоящий htmlWorker:9/9 новых HTTP payloads прошли реальный
validateRenderPayload и детерминированный SSR (два вызова, полная таблица,
без scripts). Python-модули предыдущего исправления78/78 OK. Семь адресных
гейтов svis-sheet/svis-print/svis-freeze/svis-validation-preprocessing/
svis-dataset-meta/svis-upload-source/pgv-png-ssr PASS на Node22.23.5.
pgv-png-overflow PASS отдельно. Новые tests уже собираются default svis-sheet
и CI Ubuntu/Windows; GATES/workflows/Jest cases не менялись.

AUTH00 полный gate PASS (69 unit + inventory + temporary INDEX parity), основной
Git index SHA256 до/после одинаков. Actual ASGI293/inventory293, bindings297,
entries687; added/missing[]. Все entry semantics равны базе; сдвиги source
line evidence после вставки кода отражены в inventory.json/Markdown карте.
Обновлены fingerprints5 прежних reviewed источников + новый pack helper;
policy_review только добавляет helper в reviewed_sources, политики прежние.

Полный pgv1314cert PASS (314.1с): все10 checks,188 pytest/429 print Jest,
18 typography, CP1252, routes/inventory, renderer build, typecheck и production
build обеих оболочек. Node22.23.5; новый Jest-каталог не требовался.
Первый запуск честно FAILED на missing pytest в новой среде; установлены
штатные requirements-dev, затем запущен весь тот же gate (не пропуск шага).
Chromium недоступен: /usr/bin/chromium — wrapper без binary; штатная загрузка
pinned Playwright Chromium1200 завершилась400 GatewayExceptionResponse.
Пиксельная/native PNG/UDS и PGV13/14 production certification не заявляются.

Поставка: scripts/validation_png_source/files.txt, pack_zip.py, delivery.json,
RED/GREEN/route/SSR/gate протоколы, design/delivery и полный worklog15.
ZIP проходит exact members/CRC/source bytes и clean overlay на git archive
5984998 с повторным inventory/actual ASGI и HTTP tests. Тестовые data/artifacts
убираются перед поставкой с восстановлением исходных tracked fixtures.

На VM требуется coherent API/web/renderer release по regular_release/
08_december_2026.md после commit/зелёного CI тимлида; команды по одной от
read-only статуса. Новых migrations/ENV/issue_access/credit нет. Старые
uncertain/holds/bundles/images/IPC и aware rollback baseline сохранять.
UI приёмка: новое выполнение validation, новый V01/PNG типов и остальных
доступных таблиц, открыть файл, проверить реквизиты. Старые frozen документы
ретроспективно не исправляются. Инструкция: docs/validation-png-source/delivery.md.

Финальная проверка поставки: ZIP29 файлов применён к чистому git archive5984998;
инвентарь/actual ASGI PASS,14 source HTTP tests OK (8 прежних+6 новых). После
этого менялись только delivery.json, transcript overlay и эта запись журнала;
проверенные runtime/tests/helper/inventory байты прежние. Исходный префикс
журнала70814 байт сохранён; основной index чистый. Из checkout вынесены82
тестовых untracked objects, tracked data/fixtures не изменены. Полный CI/VM
rollout/UI download нового SHA выполняются тимлидом; здесь не заявляются.

---

## Validation PNG source — ARP-08 pin hotfix (14.12.2026)

Тимлид выполнил полный local_gates поверх cisstat-validation-png-source-5984998:
50 PASS, единственный FAIL admin-resources на последнем шаге
scripts/arp08/verify.py --check. Пропуск предыдущей поставки: адресный список
не включал этот gate, хотя вставка в session.py сдвинула source evidence.
База59849989f8926f083c520440ef9c07b54cfd241d + ранее выданный PNG overlay;
нового sync/commit/push не выполнялось. AGENTS.md соблюдён, проект/риски до
изменения pin: docs/validation-png-source/arp08-pin-hotfix.md. Предыдущий
полный worklog15 сохранён побайтно. VM/секреты не использовались.

Полный настоящий verifier воспроизвёл RED: actual ASGI/proxy/AUTH01/ARP01,
HTTP wire и SQL проверены успешно, затем ValueError: Reviewed route entries
 drift; review required. Ожидаемый inventory_entries_sha256 0ef5f17a… остался
от старой карты. Документированный review (protocols/review.json):687 тех же
entries, порядок/ID/семантические поля неизменны; у67 записей изменился только
line evidence в apps/api/routers/session.py, ровно +6. Source/symbol прежние.
Hash HEAD5984998 inventory в точности совпадает со старым pin.

Исправление данных — одна строка inventory_entries_sha256 в
 docs/arp08/contract-baseline.json:0ef5f17a…→ec667cc7…. Весь wire/SQL baseline,
его исходный base8dc27b8 и сам scripts/arp08/verify.py побайтно прежние.
Полный hash с evidence продолжает проверяться строго; старый pin по-прежнему
отклоняется. Код PNG/API/renderer/tests из предыдущего ZIP не менялся.
В AUTH00 inventory.entries относительно выданного PNG ZIP вообще нет изменений;
обновлены ровно2 fingerprints: baseline.json и scripts/local_gates.md.
Endpoints/methods/policy/DTO/SQL не менялись:293 API/297 bindings/687 entries.

Адресная инструкция теперь включает admin-resources; полный files.txt
validation PNG source включает исправленный baseline и hotfix evidence.
Новый delta manifest — scripts/validation_png_source/arp08_hotfix/files.txt,
применять ПОВЕРХ первой поставки. Обновлены delivery metadata/инструкция,
полный журнал. Новых mirrored-тестов для single-pin data change не писали:
TDD проведён реальным существующим verifier (RED→GREEN) и полным gate.

Standalone verifier GREEN:7 admin paths/32 schemas/40 SQL/687 entries,
vm_accepted=false. Полный admin-resources PASS:70 unit/62 UI, actual route
checks и тот же ARP08 verifier. AUTH00 PASS:69 unit,613 discovery surfaces, pre/post temporary INDEX parity;
основной index SHA256 до/после одинаков. Admin62.7с, AUTH00106.0с.
Node22.23.5. Native PostgreSQL/production VM этим локальным прогоном не
заявляются. Новых runtime/build inputs нет: повторные production builds для
этого hotfix не нужны, сборки и остальные50 gates основной поставки уже
подтверждены текущим полным прогоном тимлида.

Этот hotfix сам не требует VM build/apply/миграций/issue_access/CU. После
commit/push и зелёного CI ОСНОВНОЙ runtime PNG patch всё ещё требуется выпустить
штатным coherent API/web/renderer release, как описано ранее. Никаких reset/
requeue/refund старых uncertain/holds; aware baseline/IPC/bundles сохраняются.

Финальная поставка:15-file hotfix ZIP проверен поверх чистого git archive5984998
+ исходного29-file PNG ZIP. ARP08 verifier PASS,4 прежних delivery tests OK,
обновлённый полный pack helper собирает38 файлов с exact members/CRC/byte parity.
После overlay изменены только metadata hotfix, transcript и этот журнал;
проверенные baseline/inventory/verifier/runtime/helper байты прежние. Основной
index не изменён; новых untracked data/artifacts нет. Hotfix выдаётся отдельным
ZIP поверх предыдущего, исходный ZIP с воспроизводимым отказом не подменяется.

---

## Предобработка: «Скачать PNG» — job в очереди падал (15.12.2026)

По заданию тимлида (sync f5e575a) исследован отказ вкладки
«Предобработка»: все остановки, сервис «Скачать PNG», любая печатная
форма — PNG в очереди, в «Документах исследования/Визуализации» —
«Не удалось создать PNG». База f5e575a1; план/точки/риски до кода —
docs/svis-preprocessing-png/design.md; AGENTS.md соблюдён (TDD, без
commit/push, без VM-секретов). Предыдущий полный префикс worklog15
сохранён побайтно.

Репродукция настоящим ASGI (изоляция store'ов, demo
forecast_monitor_n150, eager freeze всех остановок, экспорт точными
запросами кнопок: session date выбрана, screen_svg у графиков, identity
из visual-sources): все 17 view -> 202, job в очереди; worker payload
builder (код реального воркера) падает ровно на
preprocessing.missing.overview и preprocessing.outliers.overview —
missing_section_content -> терминальный failed -> «Не удалось создать
PNG» (PrintDocumentsPanel: state=failed, код вне overflow/too_large).
Остальные 15 view — payload OK + SSR ok (скомпилированный htmlWorker,
verify_ssr.js). Причина: срезы _missing_profile_table/
_outlier_profile_table несли `columns` как список профилей-словарей без
канонических `rows` — тот же класс, что у девяти таблиц «Валидации»
(59849989), но экранная таблица строится из профилей колонок. Сценарий
без даты сессии даёт честный 409 source_unavailable (refs не
фабрикуются) — отдельное поведение, в дефект не входит.

Исправление — только apps/api/visual_producers.py, паритет
валидационного фикса: прежние ключи среза сохранены (summary,
row_histogram; чтение истории не меняется), список профилей переименован
`columns` -> `column_profiles` (конфликт с канонической формой;
runtime-потребителей прежнего ключа нет), добавлена каноническая
печатная таблица, ЗЕРКАЛЯЩАЯ показанный экран (Колонка/Тип/Пропусков/
Статус/Рекомендация и Колонка/Выбросов/Границы метода/Статус/
Рекомендованный метод), метки — карты экрана (STRATEGY_LABEL/
METHOD_LABEL), «N (P%)»/«N (—)» как pctLabel, границы «l … h»/«—»,
статусы «Найдены проблемы»/«Пройдено», notes — показанные сводки,
column_specs — форме _table_spec. Пустой профиль -> каноническая форма
не добавляется (честный отказ). Никаких DTO/routes/SQL/renderer/UI;
никакой науки на export; история не переписывается.

TDD: четыре новых теста в существующем
tests/unit/test_svis06_preprocessing_meta.py (класс
PreprocessingOverviewPrintTables, входит в gate
svis-validation-preprocessing и CI Ubuntu/Windows). RED на базе:
KeyError column_profiles/notes + _table(slice) is None (точное место
падения render job); после реализации 37/37 OK. Сквозной GREEN: 17/17
экспорт 202, 17/17 payload OK (у обоих видов секция собрана
shared_table), 17/17 SSR ok скомпилированным htmlWorker (Node22.13.0).

Гейты: svis-validation-preprocessing/svis-print/svis-sheet/
pgv-png-overflow/pgv-png-ssr PASS (env -u DATABASE_URL — без него
psycopg ProgrammingError на file:-DSN, урок worklog13); AUTH00: 69 unit
OK, inventory --check ok (687), check_routes ok 293/297/687
added=[]/missing=[] — РОУТЫ НЕ ЗАТРОНУТЫ; check_committed --target
index ok (613 discovery surfaces) с временным staging и восстановлением
(дерево индекса 4a3fcb58 == HEAD^{tree}). Fingerprints обновлены ровно
у двух изменённых reviewed-источников (visual_producers.py,
test_svis06). Полный jest: 3688 passed/0 failed (два штатных прогона
test:ci падали SIGKILL случайного воркера — OOM песочницы; оба сьюта
проходят отдельно; зелёный полный прогон одним воркером). renderer
build + typecheck:all exit 0. Полный pgv1314cert на Node v22.13.0 —
PASS: все 10 проверок (print_jest 429/429 — каталог Jest-кейсов не
менялся, Python-only изменение; pytest SELECTION; typography 18/18;
CP1252; routes/inventory; typecheck; production builds обеих оболочек),
task_certification PGV-13/14 false по определению локальных проб.

Тестовые артефакты из checkout вынесены (untracked-объекты
data/artifacts от локальных прогонов удалены; tracked fixtures прежние),
репродукция и дампы wire — вне checkout (task-evidence), поставка —
только файлы манифеста. На VM нужен
coherent API/web/renderer release по regular_release/08_december_2026.md
после commit/зелёного CI; команды по одной от read-only статуса; без
миграций/ENV/issue_access/CU и reset/requeue/refund исторических
uncertain. UI-приёмка: новая Предобработка -> PNG «Пропуски» и «Выбросы»
открываются, реквизиты/легенда/notes на месте; старые frozen документы
ретроспективно не исправляются.

---

## SVIS — PNG активной вкладки всех остановок Предобработки (15.12.2026)

Задание тимлида: синхронизироваться до exact main
4ab1d304ebf3f15c57ea9f84265bc2fc37a5cec4; PNG выбранной вкладки одной
остановки, со всеми её подграфиками и метаданными. Работа велась в отдельном
worktree, прежний dirty checkout сохранён; предыдущий полный префикс журнала
проверен побайтно (90618 bytes). AGENTS.md: план/точки/риски до кода,
TDD RED→GREEN, route/build gates, ZIP changed/new, VM регламент. Commit/push
и production/VM-действия не выполнялись; секреты не запрашивались.

### Исследование и репродукция

Инвентаризированы 10 остановок и46 вкладок: Пропуски4, Выбросы5,
Регулярность3, Декомпозиция4, Стабилизация дисперсии5, Сглаживание5,
Стационарность5, Спектральный анализ5, Генерация признаков5, Масштабирование5.
Полный знаменатель/сопоставление endpoint/view_id —
config/preprocessing_print_scenes.json и docs/preprocessing-tabs/scene-map.md.
Показанный в задании документ — EDA histogram; отдельно исправление EDA
этой задачей не заявляется.

На4ab1d30 UI экспортировал overview view_id и первый SVG контейнера,
не называл вкладку; у методов/диагностики графического SVG могло не быть,
у составных вкладок захватывался лишь первый график. Состояние queued кнопки
переживало переключение. Пять отдельных raw endpoints (missing-distribution,
outlier histogram/density/boxplot, regularity-intervals) не freeze'ились;
profile adapters теряли кандидатов, спектры, ACF и прочие поля подвидов.
RED HTTP и UI зафиксированы в scripts/preprocessing_tabs/protocols/: сервер
не принимает preprocessing_tab, raw response без frozen identity, клики вкладок
не создают требуемый запрос и не имеют честного disabled состояния.
Предыдущий фикс двух overview-таблиц не закрывал этот контур46 вкладок.

### Решение

* Версионированный каталог pgv.preprocessing_scene/1 использует существующие
  view IDs/URL/DTO и scoped selection preprocessing_tab. Версия композиции
  и точный состав секций валидируются Python, TS и compiled renderer.
* В момент фактического response захватывается полный frozen
  pgv.preprocessing_source/1: response, source_id, параметры, доверенные units,
  date/counts/observed coverage. Версия/source входят в params/result_ref ДО
  eager/lazy freeze: immutable старые артефакты не конфликтуют и не меняются.
  Пропущенные notifications добавлены на прежние raw routes.
* UI атомарно сохраняет identity из заголовков ТОГО ЖЕ ответа. Одна общая
  кнопка отправляет активную вкладку и точные result_ref/context/revision;
  загрузка/ошибка без актуального identity — disabled с причиной. Late raw
  response не подменяет текущий tab. Expanded response хранится вместе с
  identity в существующем detail cache; collapse возвращает compact binding.
  Новый tab/response снова доступен после queued. Никакого GET науки на клик.
* Чистый presenter проецирует сохранённые факты в fixed-size SVG, таблицы,
  матрицы: линии/столбцы/scatter, готовые boxplot-квантили и N, CWT с
  edge-affected opacity, правые шкалы для преобразований, p-value/ACF/interval
  references. Нет повторного сглаживания/FFT/KDE/расчёта статистик. Печать
  больше не использует маленький screen SVG. Остаток+ACF, FFT+periodogram,
  Welch+полосы, stationarity series/rolling, distribution before/after —
  обе панели. Null остаётся gap/NA, ноль остаётся нулём; отсутствующие
  размерности мощности/плотности честно unknown. Метод/настройки, выбранный
  признак, date/counts/ranges получаются из frozen фактов.
* Старые snapshot/wire/presenter paths остаются прежними. Несовпадающий
  source либо legacy без полного source →409 source_unavailable; неизвестный
  tab →422. Запрос с повторными входами идемпотентен, разные tabs независимы.
* API и web Dockerfile явно копируют каталог, API build guard проверяет46 сцен;
  renderer уже COPY config/. Для этой границы отдельный RED (два отсутствующих
  COPY) и GREEN (три asset теста). Без этого локальная сборка не доказывала бы
  работоспособность образов на VM.

### Проверки и reviewed metadata

Существующий svis-validation-preprocessing/CI Ubuntu+Windows расширен:
60 Python тестов (включая5 новых настоящих HTTP тестов и3 image-assets),
60 Jest проверок в4 suites, build renderer, новый verify.py --check:
actual HTTP upload →19 источников →46 export/snapshot → реальный worker
payload builder → compiled renderer SSR. Проверены все46 вкладок и84
negative controls (неизвестная версия, потерянная companion panel,
нечисловой факт), empty states. Отдельно UI corpus15 suites/217 tests;
последний binding corpus4 tests включает expanded/collapse и late raw response.
Точные значения residual/ACF, rolling normalized fields, FFT frequency/power и
coverage проверяются напрямую против показанного response. Все эти scoped
проверки прошли; история/identity/CAS проходят существующие SVIS gates.

AUTH00:293 API routes /297 registry bindings /687 entries, added/missing=[];
policy/admission/resource/path/method/dependencies прежние. В route-review.json
54 line-evidence shifts и один новый AST direct_guard_mentions:
_trusted_units_out(session,value_column).model_dump — сериализация units DTO,
не новая авторизация. После явного review обновлён ARP08 entries pin;
wire7 маршрутов/32 схемы/40 SQL и сам verifier не менялись. Перегенерирован
AUTH00 fingerprint ПОСЛЕ pin (иначе возникал Inventory drift). Предварительные
красные metadata-gates устранены, протокол финального прогона приложен.
Visual registry twin (включая вычисляемый PGV16 registry_version) пересоздан штатным
export_registry.ts; Scientific scenes twin и24 mutation-version fixtures пересозданы штатными
генераторами, denominator/ожидаемые negative codes прежние. PGV1314 Jest
каталог не расширялся: новых tests в print selection нет.

Заключительный Node22 CI-parity прогон — протокол scripts/preprocessing_tabs/protocols/sealed-ci/summary.json;
итог PASS: все10 checks exit0,188 pytest +81 subtests,429 print Jest,18
typography checks, CP1252/parity, routes/inventory/typecheck и обе production
сборки. Полный набор команд и границы подтверждения внесены в delivery protocol. Первая production-сборка поймала неверный порядок use client в
изменённом хуке; исправлено. Финальная сборка выполняется для обеих оболочек.
AUTH00 Git snapshot проверяется на INDEX отдельного worktree; staging здесь
только для проверки поставки, commit/ref/main не создавались и не менялись.

Нативный PNG/Chromium здесь НЕ подтверждён: системный chromium — wrapper без
исполняемого /usr/lib/chromium/chromium; pinned Chromium1200 download завершился
HTTP400. SSR/геометрия/контроль моделей не выдаются за native PNG или VM/Windows
сертификат. Нужна функциональная native-приёмка46 вкладок на VM; PGV13/14
production task_certification остаётся false, исторические holds не изменены.

### Поставка и VM

ZIP только changed/new текущей задачи, полный журнал, scripts/preprocessing_tabs/
files.txt и протоколы. До выдачи: manifest safety/CRC/byte parity и clean
archive4ab1d30 + ZIP overlay. Пути всех файлов — files.txt.
Дизайн/инвентарь/review/поставка/VM — docs/preprocessing-tabs/.
Необходим coherent rebuild API/web/renderer по regular_release/08_december_2026.md
после нового commit тимлида и полного зелёного CI. Команды/критерии по одному
блоку — docs/preprocessing-tabs/vm.md. Новый bundle, сохранённый ordered baseline,
IPC, A/B, candidate kill/recreate, preflight, drain, stop publishers, apply,
live/HTTP/UI46. DDL/миграций/новых ENV/секретов нет; aware rollback, uncertain и
финансовые holds сохраняются, reset/requeue/refund не выполнять.

Финальная выдача: `docs/preprocessing-tabs/verification.json`; metadata gates
PGV16/SVIS-scenes/admin-resources/AUTH00 — PASS. Итоговый manifest и clean
overlay/CRC/byte parity проверены перед публикацией ZIP.

---

## SVIS — PNG активной вкладки всех остановок Разведочного EDA (15.12.2026)

Задание тимлида: exact sync59a6baa63449ea3e1327280f481a821caba26a88,
аналогичный класс PNG-дефектов в EDA, все вкладки остановок, актуальные данные
и метаданные. GitHub commit прочитан через подключение, fetch/main использован
только для синхронизации, новый detached worktree. Прежние dirty worktrees
сохранены. AGENTS.md изучен и соблюдён: дизайн/инвентарь до кода, TDD RED/GREEN,
route/build gates, ZIP changed/new, VM регламент. Commit/push и VM-действия
не выполнялись, секреты с VM не читались. Префикс этого журнала сохранён побайтно.

### Инвентарь и воспроизведение

10 аналитических остановок /43 вкладки /11 источников /16 research view IDs:
описательная4, распределение5, корреляционная структура3, стационарность4,
сезонность4, структурные сдвиги5, IH5, отбор признаков5, стратегия валидации4,
матрица моделей4. Два EDA passport site остаются в прежнем паспортном контуре.
Полная карта: docs/eda-tabs/scene-map.md, config/eda_print_scenes.json.

На59a6baa кнопки большинства остановок экспортируют общий view и первый SVG,
без идентификатора вкладки и response-bound identity. Строки/диагностика/
таблицы не соответствуют активному представлению, IH table не имеет своей
кнопки, queued сохраняется при переключении. Descriptive stats и distribution
загружаются разными запросами; structural regimes/CUSUM имеют expanded cache;
Pearson/Spearman — отдельный выбор. Срезы producer не сохраняют все готовые
поля для отображения этих подвидов. RED:47 HTTP subtest/assertion failures
(unknown eda_tab / неверная композиция) и2 UI failures (нет выбора/identity,
нечестный enabled без показанного результата). Исходные протоколы приложены.
Показанный в предыдущей задаче пустой EDA histogram теперь входит в этот контур.

### Реализация

* Каталог pgv.eda_scene/1 фиксирует tab/source/existing view/composition и
  точные series_keys каждого графика. Новые URL/DTO/SQL/authority не вводятся.
* Freeze pgv.eda_source/1 содержит полный ФАКТИЧЕСКИЙ ответ, параметры и
  доверенные единицы, колонку/дату/N/охват. Версия/source участвуют в params/
  result_ref до eager/lazy freeze, старые immutable artifacts не меняются.
  Общий /distribution по-прежнему даёт один opaque response ref upload и EDA;
  новая версия capture добавляет полный source только в EDA artifacts.
  Upload payload/presenters сохранены; его отдельная регрессия пройдена.
* readVisualResponse сохраняет body и identity тех же заголовков атомарно.
  Одна EdaTabExport на активной вкладке; key включает tab/selection/полный
  identity, поэтому queued сбрасывается при новом показе. Без результата
  disabled с причиной; export не читает свежий latest и не запускает науку.
  В descriptive разные identities stats/distribution, отмена late ответа
  старого признака; structural expanded/collapse хранит свой identity в cache.
  Matrix method передаётся явно. Научные параметры нельзя подменить через
  display selection; stats column выбирается только из полного frozen ответа.
* Чистый presenter проецирует готовые факты в fixed-size SVG, таблицы и карты.
  Histogram+normal, KDE+normal, Q–Q+reference, ступенчатая ECDF+normal,
  ACF/PACF+обе границы, μ/σ/p-values/tests, FFT/periodogram/phase/candidates,
  regimes/CUSUM/sensitivity/segments/candidates, IH baseline/метрики/synergy/
  conditional/table, Pearson/Spearman/VIF/Granger/decision, train-gap-test
  folds, family counts/criteria/shortlist/details. Статистики и модели не
  переоцениваются. Display-only преобразования повторяют экран (−log10 q,
  VIF∞ display clamp, нормировка цвета IH); исходные числа сохраняются.
* Null — gap/NA,0 —0; NA annotation не заменяется нормированным цветовым
  значением. Условные NA-бины названы, N строк показан. Отрицательные
  коэффициенты/синергия сохранены. Единицы осей и статистик не выдумываются;
  entropy/MI — bit по фактическому Shannon base2; unknown сохранён явно.
  Coverage строк/матриц/показанных точек, доступные даты и настройки — из
  producer facts; для stats дополнительно captured per-column coverage/units.
* Python/TS snapshot validators и renderer проверяют точный состав секций И
  рядов: пропавшая нормальная кривая/CI companion — отказ, не тихая потеря.
  Новые eda-cartesian/1, eda-intervals/1, eda-matrix/1 разрешены только внутри
  версионированного EDA snapshot. Legacy/preprocessing/passport paths прежние.
* API и обе web Docker stages копируют новый JSON, API build guard проверяет43;
  renderer уже COPY config/. Контракт включён в3 asset tests.

### Проверки

Новый корпус:9 API tests (реальный multipart synthetic CSV150 с X и датой,
все43 export/worker payload без SVG; точные histogram/normal/Q–Q/PACF/CUSUM
значения; matrix method; repeat/idempotence; unknown source/version/tab,
stale context, запрет подмены научных параметров, потеря companion series),
3 image-asset tests,4 pure model tests,15 UI tests (все43 вкладки в10 компонентах, отдельный
raw source/late response, method switch после queued, expanded/collapse,
честный disabled), compiled SSR43 с отрицательными контролями каждой модели.
Более ранний контроль пустой sensitivity ошибочно пытался повредить
несуществующую точку; исправлен именно test-control: теперь он вносит реальную
нечисловую точку и проверяет отказ. Пустое состояние по-прежнему валидно.

Дополнительно зафиксированы метаданные edge cases: IH с категориальным Y
считает валидные пары по непустым значениям, а не через numeric coercion;
model matrix берёт N из фактического вложенного profile; выбранная колонка
stats получает display_name из frozen column metadata. P-value underflow
печатается существующим bound-форматтером, плотные raw matrices используют
полосы колонок общего presenter с сохранением всех ячеек.

Существующий svis-eda/Ubuntu+Windows расширен этим корпусом и renderer build /
verify.py --check; native не подменяется SSR. Отдельно13 regression UI suites /
119 tests включая TsAnalysisEDA/detail cache и preprocessing binding прошли.
Upload и46 preprocessing-tab presenters также прошли свои гейты. SVIS sheet /
print/contract/scenes/freeze, PGV16 и admin-resources — PASS. Итоговые точные
счётчики и команды — scripts/eda_tabs/protocols/ и verification.json.

AUTH00:293 API routes /297 bindings /687 entries, added/missing=[]; ВСЕ entries
включая evidence точь-в-точь прежние. Обновлены reviewed source fingerprints.
ARP08 entries pin, HTTP7/32 schema baseline,40 SQL и сам verifier не менялись.
Registry/scientific-scenes twins и mutation versions пересозданы штатными
генераторами,92 sites /93 scenes прежние. Новых print Jest cases нет, точный
каталог PGV1314 не расширялся. INDEX-паритет проверяется в isolated worktree;
staging только для review/доказательства комплектности, commit/ref не создаёт.

Заключительный Node22 CI-parity: PASS, все10 checks exit0;188 pytest +81 subtests,
429 print Jest/23 suites,18 typography checks, CP1252/parity, routes/inventory,
обе typecheck и обе production-сборки. Полный sealed отчёт и ВСЕ hash-bound
logs/XML/JSON приложены; source-fence совпал с точными исходниками поставки.
Последний EDA-gate также проверяет p-value display bounds, NA и dense-matrix
bands; условные карты имеют полные raw annotations. Native PNG=false.

Нативный PNG/VM/реальная Windows здесь не сертифицированы. Системный chromium
является wrapper без /usr/lib/chromium/chromium; native probe отказал. Границы
compiled SSR и CP1252/parity указаны отдельно, task_certification PGV13/14 false.
До приёмки нужны actual image build, native PNG/страницы/шапки/легенды/таблицы
на VM, с сохранением новых job IDs и проверкой старых готовых документов.

### Поставка и VM

ZIP — только changed/new этой задачи, полный worklog15 и безопасный manifest
scripts/eda_tabs/files.txt. CI protocol включает ВСЕ файлы hash manifest отчёта
(в том числе .log, явно перечисленные и stage -f только по manifest); иначе
summary без логов не был бы переносимым доказательством. Перед выдачей ZIP
проверяется CRC/точные bytes, source/report hashes и clean59a6baa + ZIP overlay.
Команды тимлида и список путей — docs/eda-tabs/delivery.md; VM — vm.md.

Coherent API/web/renderer rebuild по regular_release/08_december_2026.md после
нового commit тимлида и зелёного CI, по одному блоку. Новый bundle, сохранённый
ordered baseline, IPC/A-B/candidate kill-recreate/check/drain/stop publishers/
apply/live/HTTP/UI43. Без новых secret/ENV/DDL/access/CU/reset/requeue/refund;
uncertain/финансовые holds и aware rollback сохраняются. VM не менялась.

Пакет EDA: manifest/CRC/byte parity и clean overlay на59a6baa проверены;
полный CI hash manifest переносим. Перечень файлов — scripts/eda_tabs/files.txt.

---

## DEMO-UNITS — точечная правка демо-датасетов: единицы осей X/Y всех четырёх демо и остановка «График» на demo_finance_ohlcv (16.12.2026)

Задача тимлида: (1) назначить каждому из четырёх демо-датасетов семантически
верные единицы измерения по осям X и Y; (2) воспроизвести и исправить дефект —
на вкладке «Загрузка» с исследуемым признаком `open` при первичной загрузке
demo_finance_ohlcv.csv не воспроизводится график датасета на остановке
«График». Проверить затронутость роутов; при необходимости local_gates и карта
роутов. ZIP новых/обновлённых файлов в открытый контейнер; команды VM — в чат.
База exact 1b5d989c1 (main); commit/push не выполнялись.

### Воспроизведение

* HTTP-контур (TestClient, изолированный durable-слой,
  scripts/repro_finance_open_chart.py, репликация точной
  последовательности UI standalone): POST /v1/internal/upload с
  demo_id=finance_ohlcv → GET /dataset → GET /dataset/structure-detection
  (date, confidence=100) → GET /target-column → POST /target-column open →
  GET /dataset/timeseries?column=open&date_column=date — 200, 500 точек.
  Бэкенд НЕ дефектен: ряд `open` и остальных числовых колонок строится.
* Корень на фронте: у demo_finance_ohlcv.csv ПЯТЬ числовых кандидатов —
  по ПРОГР-25-A бэкенд честно НЕ фиксирует признак (target_column=null,
  suggested_column=open), селектор «Исследуемый признак» отображает
  РЕКОМЕНДАЦИЮ open (ПРОГР-25-B: отображение не персистится), а эффект
  остановки «График» фетчил ряд только зафиксированного selectedFeature →
  при видимом «open» — «Нет данных для построения графика». У остальных
  трёх демо ровно одна числовая колонка: авто-фиксация скрывала дефект.
* RED (TDD): новый корпус Jest «Демо demo_finance_ohlcv: остановка „График“
  при первичной загрузке» в TsAnalysisUpload.test.tsx — 2 падения (ряд open
  не запрашивался; честной пометки не было), регрессия авто-фиксации
  (forecast_monitor) — зелёный; Python-тест единиц — падения по каталогу.

### Реализация

* packages/ui/components/TsAnalysisUpload.tsx: displayedFeature =
  selectedFeature ?? suggestedColumn ?? numericCols[0] — зеркало значения
  селектора. Основа: запрос ряда /dataset/timeseries (GET-only),
  timeseriesRequestKey, декомпозиция (вторая секция ТОЙ ЖЕ остановки:
  fetchDecomposition + сброс), заголовок/subtitle FigureFrame, disabled-гейт
  и selection экспорта upload.chart.series/decomposition_series. Честная
  пометка data-testid=suggested-feature-hint у селектора («Признак не
  зафиксирован: «open» — рекомендация платформы, её ряд показан на остановке
  «График». Явный выбор в списке зафиксирует признак»); при авто-фиксации —
  прежняя auto-selected-hint. Фиксация осталась исключительным правом явного
  выбора (POST /target-column, source=user) — ПРОГР-25-B не нарушена,
  авто-POST не введён. Остановка «Распределение» сознательно не тронута
  (вне объёма задачи; сценарий с незафиксированным признаком — отдельная
  задача, отмечена тимлиду).
* Единицы осей (доверенный слой SVIS-02, authority=demo_catalog; единицы НЕ
  выводятся из значений): forecast_monitor_n150 — date «Дата, месяц (UTC)»,
  value «Синтетический показатель, усл. ед.» (сохранено); retail_revenue —
  date «Дата, день (UTC)», revenue «Дневная выручка, руб.»;
  energy_consumption — month «Дата, месяц (UTC)», consumption_mwh
  «Потребление электроэнергии, МВт·ч» (region — ось сущностей панели, единиц
  не имеет, не декларируется); finance_ohlcv — date «Дата, торговый день
  (UTC)», open/high/low/close «Цена открытия/Максимум дня/Минимум дня/Цена
  закрытия, усл. ден. ед.» (синтетический витринный инструмент сознательно
  не привязан к реальной валюте), volume «Объём торгов, шт.».
  Декларации в packages/ui/lib/demoDatasets.ts; каталог и фикстуры
  перегенерированы ШТАТНЫМ генератором scripts/svis11_1/demo_catalog.cjs —
  sha256/байты CSV и тест-фикстур не изменились, в каталоге только columns.
  Единицы всплывают на ответах ряда/распределения/декомпозиции (units XOR,
  display_name) и в captured per-column metadata freeze-источников
  (column_meta_block, ось X тоже описана).
* GREEN: DemoCatalogUnitsTests (2 теста × 4 демо: каталог↔декларации,
  units/display_name на ответе ряда, metadata в source_facts); новый Jest
  корпус 3 теста (ряд open воспроизводится, пометка+фиксация переключают
  ряд, регрессия авто-фиксации value). Повторный прогон репродукции:
  timeseries open → units {value: усл. ден. ед.}, display_name «Цена
  открытия».

### Проверки

svis-sheet PASS (demo_catalog.cjs --check по трём TZ-сценариям корпуса,
unittest 16 OK, Jest 13 suites/184), svis-upload-source PASS,
svis-dataset-meta PASS, svis-temporal PASS, auth00 PASS (INDEX после явного
git add поставки; --auth00-target index). Смежные: demoDatasets/demo-cert/
svis11_1/svis11_1-demo-upload/dashboard-pivot — 5 suites/38 PASS;
test_eda_scene_models + test_svis02_dataset_meta — 54 OK. TypeScript:
tsc --noEmit standalone — чисто; next build standalone — успешно. Полный
протокол — scripts/demo_units/protocols/gates.txt.

РОУТЫ НЕ ЗАТРОНУТЫ: AUTH-00 до штатного inventory.py --write — дрейф только
source_fingerprints ровно 4 изменённых reviewed-источников
(demo_catalog.json, TsAnalysisUpload.tsx, demoDatasets.ts,
test_svis11_1_source_acceptance.py); counts/baseline/policies/scope SAME,
API 293 / entries 687, added/missing=[] — новых URL/методов/DTO/guards нет,
карта роутов прежняя. scripts/local_gates.py НЕ менялся (состав шагов GATES
прежний: новые тесты уже входят в списки svis-sheet и svis-upload-source);
scripts/local_gates.md дополнен разделом задачи. docs/auth00/inventory.json
обновлён штатным генератором.

Средовые границы (честно, дельта-0): DATABASE_URL file:-DSN — артефакт
песочницы, лечится env -u (урок worklog13/15); тестовый мусор
data/artifacts/objects удалён (git clean, tracked не тронуты). Node
v24.23.0 (не pinned v22) — Jest/tsc/next build прошли; production-сборки
обеих оболочек и Windows-паритет — у тимлида в CI. Локальные отчёты не
являются VM/native PNG-сертификатом.

### Поставка и VM

ZIP — только changed/new задачи (scripts/demo_units/files.txt): демо-каталог,
demoDatasets.ts, TsAnalysisUpload.tsx (+тесты), units-тесты HTTP, inventory
(штатные fingerprints), local_gates.md, docs/demo_units/{delivery,vm}.md,
протокол, полный worklog15. Контур: витрина «Загрузки»; новые URL/DTO/SQL/
guards/ENV/DDL/секреты не вводились; uncertain/финансовые holds не трогались.

VM: меняются содержимое API и web; print-renderer источниками задачи не
затронут (его образ пересобирать не требуется; при coherent-тройке
пересоберётся без изменений содержимого). Штатный coherent rollout по
regular_release/08_december_2026.md (разделы 4–17) с новым согласованным
SHA тимлида: команды — docs/demo_units/vm.md, выдаются в чат по одному
блоку. Приёмка: Ctrl+F5 «Загрузка» → карточка OHLCV → «График» строит ряд
open сразу; пометка рекомендации; явный выбор переключает ряд; единицы
усл. ден. ед./руб./МВт·ч/усл. ед. на subtitle; AUTH-00 counts прежние.

---

## DEMO-DISTRIBUTION — первичный рендер остановки «Распределение» на demo_finance_ohlcv после релиза 16d8078 (16.12.2026)

Задача тимлида: после релиза DEMO-UNITS на demo_finance_ohlcv.csv сломался
первичный рендер остановки «Распределение» вкладки «Загрузка»; воспроизвести,
спроектировать и исправить; проверить роуты; при необходимости local_gates и
карта роутов; ZIP в открытый контейнер; команды VM -- в чат. База exact
16d8078cb7ba16ae7fe75a1c18d93504366646e3 (main; песочница перезапускалась --
репозиторий переклонирован и сверен). commit/push не выполнялись.

### Воспроизведение

* Диагноз: правка DEMO-UNITS перевела остановку «График» на displayedFeature,
  а «Распределение» осталась на зафиксированном selectedFeature.
  demo_finance_ohlcv -- единственное демо с ПЯТЬЮ числовыми кандидатами: по
  ПРОГР-25-A первичная загрузка честно НЕ фиксирует признак
  (target_column=null, suggested_column=open) -- selectedFeature=null, эффект
  распределения молча выходил (setDistribution(null)), запрос
  GET /dataset/distribution не уходил вовсе; остановка рендерила «Распределение
  признака «—»», «Нет данных» во всех трёх секциях и «Статистика недоступна
  для этой колонки». Класс дефекта тот же, что у «Графика» до 16d8078;
  сценарий с незафиксированным признаком тогда был сознательно вне объёма
  (отмечен тимлиду) -- настоящий пункт закрывает его.
* HTTP-контур (TestClient, изолированный durable-слой,
  scripts/repro_finance_distribution.py, точная последовательность UI
  standalone БЕЗ явной фиксации): upload → dataset → structure-detection
  (date, confidence=100) → target-column GET (target=null, suggested=open) →
  distribution?column=open -- 200, 500 точек, histogram=30, kde=yes, units
  «усл. ден. ед.»; high/low/close -- 200, volume -- 200 «шт.». Бэкенд НЕ
  дефектен: распределение строится по ВСЕМ числовым колонкам с единицами
  доверенного слоя SVIS-02 -- дефект ТОЛЬКО фронтовый.
* RED (TDD): новый Jest корпус «Демо demo_finance_ohlcv: остановка
  „Распределение“ при первичной загрузке» в TsAnalysisUpload.test.tsx -- 2
  падения (запрос column=open не уходил; пометка не называла остановку),
  регрессия авто-фиксации (forecast_monitor) -- зелёный.

### Реализация

* packages/ui/components/TsAnalysisUpload.tsx, зеркально 16d8078: эффект
  распределения -- гейт и запрос по displayedFeature (GET-only, фиксации/POST
  нет -- ПРОГР-25-B не нарушена, фиксация осталась исключительным правом
  явного выбора); гонка -- прежний cancelled-гвайрд + экспортный гейт
  distribution?.column !== displayedFeature; заголовок/subtitle FigureFrame,
  key/selection/disabled VisualExportButton -- по отображаемому признаку
  (экспорт привязан к показанному ответу, PGV identity-заголовки);
  selectedStats -- по displayedFeature (блок «Тип распределения»/метрики и
  аннотация «Зачем это здесь» работают при незафиксированной рекомендации);
  честная пометка у селектора называет ОБЕ остановки («График» и
  «Распределение»). DatasetPassportPanel сознательно НЕ тронут -- привязка
  паспортов к зафиксированному target_column (PGV-контур) не менялась.
* GREEN: корпус 3/3; полный TsAnalysisUpload.test.tsx 71/71; смежные
  upload-* / useTargetColumn / database -- 7 suites/38; полный Jest 322
  suites/3696 (два suite-флака песочницы scientificModeling/Preprocessing-
  Source перепрогоном сняты -- вне правки); демо-наборы demoDatasets/
  svis11_1/svis11_1-demo-upload -- 3 suites/29.

### Проверки

svis-upload-source PASS (18.3s), svis-sheet PASS (20.3s), svis-dataset-meta
PASS, svis-temporal PASS; scripts/local_gates.py НЕ менялся (TsAnalysisUpload.test.tsx
уже в списках svis-sheet:125 и svis-upload-source:163); scripts/local_gates.md
дополнен разделом задачи. TypeScript: tsc --noEmit standalone и embedded --
чисто; next build standalone -- успешно. Полный протокол --
scripts/demo_distribution_fix/protocols/gates.txt.

РОУТЫ НЕ ЗАТРОНУТЫ: AUTH-00 -- дрейф-аудит
(scripts/demo_distribution_fix/auth00_drift_audit.py): counts/entries/
baseline/policies SAME, added/missing=[], изменены ровно ДВА fingerprints
изменённых reviewed-источников (TsAnalysisUpload.tsx и local_gates.md --
второй выявлен контрольным перепрогоном после дополнения раздела задачи);
штатный inventory.py --write: api 293 / entries 687 -- как в 16d8078;
карта роутов прежняя содержательно; финальный контроль: fingerprints
changed=[] (inventory == worktree), check_committed INDEX-parity ok
(613 discovery surfaces), unittest test_auth00* -- 69 OK, inventory
--check ok, docs/auth00/inventory.json обновлён штатным генератором.

Средовые границы (честно): Node v24.23.0 (не pinned v22) -- Jest/tsc/next
build прошли; DATABASE_URL file:-DSN -- артефакт песочницы, лечится env -u
(урок worklog13/15); тестовый мусор data/artifacts/objects удалён (git
clean); песочница перезапускалась между задачами -- репозиторий переклонирован
на exact 16d8078. Production-сборки обеих оболочек и Windows-паритет -- у
тимлида в CI; локальные отчёты не являются VM/native PNG-сертификатом.

### Поставка и VM

ZIP -- только changed/new задачи (scripts/demo_distribution_fix/files.txt):
TsAnalysisUpload.tsx (+тест-корпус), inventory (штатный fingerprint),
репродуктор, drift-аудит, files.txt, протокол, docs/demo_distribution_fix/
{delivery,vm}.md, local_gates.md, полный worklog15. Контур: витрина
«Загрузки»; новые URL/DTO/SQL/guards/ENV/DDL/секреты не вводились;
uncertain/финансовые holds не трогались; бэкенд и print-renderer не затронуты.

VM: меняется содержимое ТОЛЬКО web (TsAnalysisUpload.tsx); API/print-renderer
источниками не затронуты (при coherent-тройке пересоберутся без изменений
содержимого). Штатный coherent rollout по regular_release/08_december_2026.md
(разделы 4–17) с новым согласованным SHA тимлида: команды --
docs/demo_distribution_fix/vm.md, выдаются в чат по одному блоку. Приёмка:
Ctrl+F5 «Загрузка» → карточка OHLCV → первичная загрузка → «Распределение»
строит три графика по open сразу (заголовок «open», units усл. ден. ед.,
статистика заполнена); пометка называет обе остановки; явный выбор close
переключает распределение (volume -- шт.); экспорт триптиха привязан к
показанному ответу; «График» 16d8078 и авто-фиксация остальных демо -- без
регрессий; AUTH-00 counts прежние.

---

## MODELING-PNG: активное представление моделирования и ширина печати

Синхронизация по прямому указанию тимлида: exact 8c83be6d0b58d55e0a02634bc441d784112ec7dd,
отдельный worktree. Ни commit, ни push не выполняются.

Аудит всех 11 остановок и panel выполнен: docs/modeling-png/design.md. Подтверждена
ветка дефекта ширины: экранный SVG остаётся шириной 926px внутри широкой формы
печати. RED-тест сохранён. Реализован векторный viewport на полную доступную ширину
с сохранением исходной SVG-геометрии и пропорций; высокая неделимая фигура остаётся
под native overflow guard.

Исправлены экспорт всех групп вместо активной группы трассируемости, отсутствие
model_id OOF и подмена результата остановки workflow общей таблицей статусов.
Кандидаты, завершённый tuning, диагностика, comparison, selection, card и panel
привязаны к сохранённому показанному ответу; научного пересчёта при PNG нет.
Рейтинг/матрица/метрики/основания выбора сохраняют реальные числа и NA.
Registry, versioned scenes и print builder /6 согласованы; новых URL/DTO/DDL/ENV нет.

Тесты TDD, HTTP и SSR; итоговые протоколы — scripts/modeling_png/protocols/.
Роуты проверяются AUTH-00 и actual OpenAPI/proxy parity; меняются fingerprints и
номера evidence, не семантика маршрутов. Состав local_gates дополнен новыми проверками.

Native PNG/VM не объявляются принятыми: Chromium недоступен, альтернативная установка
отклонена automatic approval review как обход browser-блокировки локального стенда.
Native width-oracles и VM acceptance включены в поставку. Полный процесс coherent
API/web/renderer rollout — docs/modeling-png/vm.md (штатный регламент 08.12.2026).

Средовой сбой расширенного прогона: ENOSPC при Next build/параллельных тестах.
Удалены только воспроизводимые `.next` старых рабочих копий; исходники и
прошлые ZIP/отчёты сохранены. Затронутые прогоны повторяются после освобождения
места. Неуспешный протокол сохраняется отдельно, в PASS не переименовывается.

Общий Jest: 326 suites / 3717 tests PASS, два исторических RED-контроля
в scripts/pgv10cert/test_p10cert_red_evidence.test.ts остаются skipped.
Дополнительный backend-набор: 58 PASS, один baseline-сбой DeepAR (текст 422
не совпадает с ожиданием); подтверждён на чистом git archive 8c83be6.
В финальной итерации дополнены метаданные/легенда OOF и replay-identity tuning;
source_fence корректно отверг прогон во время правок. Приёмочный прогон
выполняется повторно на неизменяемых исходниках (accepted-gates.txt).

Финальная приёмка на неизменяемом коде: svis-print, svis-contract,
svis-scenes, svis-modeling, svis-freeze, pgv-png-overflow, pgv16 и
pgv1314cert PASS. Полная PGV CI-процедура включает renderer build,
pytest, print Jest, typography, CP1252 filesystem parity, routes,
inventory, typecheck обеих оболочек и обе production web builds.
Полный sealed CI со всеми hash-bound evidence: protocols/pgv-ci/.
Реальный INDEX сохраняется; parity проверяется в отдельном временном INDEX.
Файловый манифест и SHA-256-проверка ZIP входят в поставку.

Окончательный пакет: после проверки queued-state при смене фильтров
добавлен отдельный UI regression. Восемь гейтов повторно PASS на последнем
коде (accepted-gates-current.txt); полный Jest повторно 3718 PASS,
два исторических RED-контроля skipped. Смена фильтров каталога/рейтинга
сбрасывает состояние PNG. Последний полный CI hash-bound report — pgv-ci/.

---

## MODELING-PNG: ARP08 baseline correction, 16.12.2026

По локальному прогону тимлида упал admin-resources на scripts/arp08/verify.py
--check; приложенный AUTH00 log зелёный. Воспроизведён Reviewed route entries
drift: при прошлой поставке обновлён inventory с evidence.line для modeling,
но пропущен ARP08 inventory_entries_sha256. Ошибка комплектации предыдущего
пакета. Сравнение ВСЕХ 687 записей с 8c83be6: только 30 изменений evidence.line,
остальные поля, источники evidence и политики совпали. Реальные HTTP wire со
всеми referenced schemas и SQL migration hashes прежние. Полный review:
docs/modeling-png-arp08/review.json.

В baseline изменён только inventory_entries_sha256; base/wire/migrations
сохранены. verifier не ослаблен. Добавлен unit regression на согласованность
baseline с inventory в существующий test_arp08_delivery (admin-resources).
RED зафиксирован до исправления. Обновлены два source fingerprints AUTH00.
Runtime, DTO, SQL, guards и Compose не меняются, отдельные images не нужны.
Поставка дополняет прежний ZIP, регламент основной VM-поставки сохраняется.
Commit/push/автоматический staging рабочего INDEX не выполняются.

Финальная проверка hotfix: admin-resources PASS (54.6s), ARP08 unit 5/5,
AUTH00 unit 69/69. Все runtime-файлы прошлого ZIP проверены побайтно — прежние.
Inventory.entries прежние; изменились ровно fingerprints ARP08 baseline и
unit test. Source/index parity проверена в изолированном INDEX; рабочий INDEX
сохранён. Поставка — scripts/modeling_png_arp08/files.txt, SHA256/CRC/byte parity.

---

## MODELING-PNG: native CI compatibility, 16.12.2026

Прочитаны GitHub jobs для 272daf5: svis10 и svis11 падают на legacy vertical
 overflow (511/1116 px), pgv overflow — на upload.chart.series fit false/true.
Browser installation успешна. Ошибка предыдущего renderer: full-width scaling
распространился на исторические frames /1 и /2 без science_sheet/1. Совпадение
remote исходников с предыдущим пакетом подтверждено Git blob SHA, без git sync.

TDD compatibility RED 2 / scientific GREEN 3; после ограничения scaling маркером
science_sheet/1 — GREEN 5. Legacy intrinsic size и native rejection wide/tall
восстановлены. Новые Modeling sheets сохраняют full-width SVG, ratio, metadata,
legend и честный overflow отказ. Добавлен реальный synthetic HTTP-frozen OOF
fixture и scientific native width oracle в pgv-png-overflow-native; negative
height control и network abort. Существующие svis10/11 native oracle не ослаблены.
Маршруты/SQL/guards/transport/deps прежние; inventory fingerprints обновлены.
Рабочий INDEX, commit/push и VM не тронуты. Native приёмка ожидает нового CI;
локальный browser недоступен, альтернативные установки не предпринимаются.
Пакет и протоколы: scripts/modeling_png_native/files.txt; VM: docs/modeling-png/vm.md.

Итог native hotfix: четыре затронутых non-native gates PASS; renderer build PASS;
print Jest 19 suites / 309 tests PASS, AUTH00 69/69 PASS, ARP08 verify PASS.
Все 687 inventory entries неизменны, изменены fingerprints семи исходников.
Временный INDEX parity PASS; реальный INDEX сохранён. Локальный native не
запускался; требуется повторная CI-приёмка. Начальная дополнительная unit-команда
содержала неверное имя модуля; исправленный полный набор прошёл 69/69.

---

## Modeling structured reports / CSV-JSON — 16.12.2026, база85dec67

Согласованная фаза1: структурированные отчёты всех 11 остановок Modeling
и panel metrics, полосы широких таблиц и lossless строки-продолжения,
полная CSV/JSON выгрузка из того же frozen ответа. Новый marker
pgv.modeling_report/1, builder visual_exports/7; исторические версии сохранены.
Tuning не разворачивает promoted OOF; Model Card явно выносит массивы и
технические подписи в полный data ZIP. Все trials/tests/metrics/matrix cells
сохраняются. Прежний full-width SVG OOF не меняется.
Одна кнопка, селектор PNG/CSV-JSON. Existing POST /visuals дополнен 200 ZIP
для format=data, PNG остаётся 202. Authorization, selection, frozen binding,
CAS до/после сборки, запрет lazy artifacts, no-store/nosniff и audit download.
CSV UTF-8 BOM / formula escaping; JSON точный; source-values.csv с JSON Pointer
и типами; manifest hashes. PNG лимиты20страниц/50MiB/60s не повышены.
Data bundle имеет самостоятельный лимит50MiB без частичной выдачи.
Routes293 / inventory687 прежние, только3сдвига evidence.line. ARP08 pin
обновлён после сравнения admin wire и SQL. Runtime review и протоколы:
docs/modeling-reports/. TDD unit/API/UI/table, real HTTP->compiled SSR корпус;
native tests добавлены в CI, локальный Chromium недоступен. Другие браузеры
не устанавливались. Рабочий INDEX сохраняется, никаких commit/push/VM.
Поставка: scripts/modeling_reports/files.txt; full VM: docs/modeling-reports/vm.md.


Финальная приёмка Modeling reports: связанные 11 local gates + полная
pgv1314cert процедура PASS. Последняя sealed CI-процедура: renderer build,
188 Python tests / 81 subtests, 433 print Jest, typography, CP1252 parity,
routes, inventory, typecheck обеих оболочек и обе web production builds.
Строгий Jest case inventory429->433: добавлены ровно4 новых имени, старые
не удалены, verifier неизменен. Общий Jest повторно3728PASS,2исторических
skipped,328suitesPASS. AUTH00unit69/69PASS, source/index parityPASS в отдельном
временном INDEX, реальный INDEX сохранён. Протоколы приёмки — verification.json;
sealed CI вложен как pgv-ci-evidence.zip без переименования/изменения его файлов.

Финальное ревью таблиц: table-layout fixed распределяет ширину без суммы
content-box widths+padding; НД заменяет повтор длинной null-причины в каждой
ячейке с явной расшифровкой; номер записи добавляется только там, где нужно
связывать продолжения. Полный source ref повторяется на страницах отчёта.
Корреляция содержит n_points/неопределимые пары и активные фильтры; baseline
и fold stability переданы скалярами, все9метрик сохранены. Формулы CSV
экранируются и в значениях, и в заголовках. Последний код повторно проверен.

Новый native oracle на крупных HTTP frozen fixtures передан CI. Локально
нет настроенного Chromium и стандартного runtime; альтернативные установки
не предпринимались. Native/VM/P01-P02 certification не заявляются. Требуется
новый согласованный full SHA после commit/push тимлида, затем coherent
API/web/renderer rollout по полному VM runbook. Agent commit/push/VM не делал.

---

## Modeling PNG acceptance — 17.12.2026, база db205d8

UI «Не удалось создать PNG», CSV/JSON работает. Найден детерминированный
разрыв renderer/API: общий report article выдавал section_index0 для всех
страниц, API требовал coverage всех logical sections. Старый layout oracle
не вызывал API validator. Воспроизведён renderer_bad_output: section coverage.
Новый page_set/2 и page_metadata/2 только для modeling_report/1 сохраняют
logical section:ordinal и section_indices. API проверяет полный состав,
source/role, порядок/gaps/duplicates, metadata, hashes/CRC/geometry/ppi/limits.
V1/P01/P02 не ослаблены. Общий production assembler использован в worker и
native oracle. Builder/8 создаёт новый input вместо failed истории /7.
Все12представлений прошли actual HTTP -> production TS assembler(controlled
PNG) -> DocumentRenderWorker -> ready -> HTTP download -> same job replay;
missing-section пакет failed без partial ready. Native corpus12×2A4 дополнен
всеми screenshots и ТОЙ ЖЕ Python приемкой ZIP. Локальный Chromium отсутствует.
Live cloud UI без активного исследования; конкретный job/error_code запрошен.
Рабочий INDEX не stage, commit/push/VM не выполнялись. Поставка и full VM:
scripts/modeling_render/files.txt, docs/modeling-render/vm.md.

Финальная проверка текущей поставки: RED 4 tests (ожидаемая ошибка v2 до
исправления), GREEN 4/4; lifecycle+boundary 6/6 с 12 вариантами; SSR 24/24
без native claim. Шесть профильных local gates PASS. Полная PGV CI procedure
PASS: 188 Python tests + 81 subtests, 434 print Jest, 18 typography, CP1252,
routes/inventory, оба typecheck и обе production web builds, renderer build.
Общий Jest: 3729 PASS, 2 штатных skipped, 0 FAIL; AUTH00 unit 69/69.
Пользователь не располагает job_id/error_code; конкретный job не исследован.
Протоколы сохранены, sealed PGV evidence и полный Jest JSON вложены без
изменения исходных bytes. Native Chromium и VM acceptance не заявлены.
AUTH00 INDEX-parity PASS: 613 discovery surfaces, полный reviewed source/inventory
в отдельном GIT_INDEX_FILE. SHA256 рабочего INDEX до/после совпадает.
Пакет содержит только текущие изменения относительно db205d8, список файлов
и SHA256; runtime data, node_modules, .next, секреты и чужие изменения исключены.

---

## Modeling CI unittest dependency — 17.12.2026, hotfix к 06ddad6

GitHub run 50004900698: ubuntu job 154139855356 и windows job 154139855719
ошиблись на ModuleNotFoundError pytest. Ошибка предыдущей поставки: unittest
импортировал PNG helper из pytest test module; dev runtime скрывал зависимость.
Исходные unit/inventory blobs сверены с 06ddad6 без нового checkout/sync.
Helper заменён локальным стандартным struct/zlib PNG fixture. Добавлен
регрессионный fresh-interpreter тест с запретом pytest/_pytest, валидирующий
архив v2 через API. RED поймал точный импорт, GREEN 5/5. Полнота, CRC,
geometry/ppi/hashes остаются обязательными; runtime и workflow не меняются.
AUTH00 обновляет только fingerprint изменённого unittest; маршруты прежние.
VM rebuild не нужен. Commit/push/рабочий INDEX/VM агент не изменяет.

Финальная проверка hotfix: svis-modeling целиком PASS (63.3s), включая
92 Python tests упавшего шага, 113 Jest, renderer build, HTTP SSR corpus
и worker/download/replay, с запретом импорта pytest/_pytest во всех Python
subprocess. check_routes PASS: 293 API / 687 entries, added/missing пусты.
Inventory PASS; AUTH00 временный INDEX parity PASS (613 discovery surfaces),
SHA256 рабочего INDEX не изменён. Windows matrix требует нового CI-коммита
тимлида; локально выполнен Linux. В ZIP только данный hotfix поверх 06ddad6.
Старые пакеты/протоколы сохранены, runtime images не требуют пересборки.

---

## MODELING-VOLUMES / PDF — 17.12.2026, база 3abc380

После восстановления среды клонирован main, exact HEAD
3abc38077e2dfcaaaa65af6ba7e9e379a4ab68c2. AGENTS.md, summary3/worklog15 и
контур Modeling изучены; проект/риски до runtime edits —
docs/modeling-volumes/design.md. Commit/push и VM-действия не выполнялись,
секреты/production DB не запрашивались. Исходный префикс worklog15 сохранён
побайтно. Из-за заполненного диска использован sparse checkout без старых
protocols/reports/assets; все reviewed sources присутствуют, нужный старый
PGV07 RED protocol восстановлен из Git. Это особенность локальной среды,
состав поставки ограничен текущей задачей.

Реализация: pgv.modeling_collection/1, только новые structured Modeling
reports. PNG до20 страниц сохраняет прежний PNG/page-set путь, более20 — ZIP
volume-NNN/page-NNN.png. PDF создаётся Chromium из того же измеренного DOM
(300ppi pixels→physical scale0.32), до20 страниц — один PDF, больше — ZIP
volume-NNN.pdf. Тома по20, конечный потолок5томов/100страниц. Все тома одного
renderer request разделяют прежние 60s/8MiB request/50MiB output и существующие
memory/PID/sandbox caps; timeout не обновляется на каждом томе. Это не обещание
вместить любой100-страничный документ в60s: over-budget/indivisible content
честно отклоняется без уменьшения шрифтов/обрезки, CSV/JSON остаётся доступен.

Одна admitted job, прежние worker authority/lease/cancel/fencing и atomic
publication. Контракт проверяет порядок/диапазоны томов и страниц, global
section:ordinal coverage, source refs, exact input/metadata/hash/CRC/geometry,
bounded ZIP и пассивный PDF (count/physical page size, encryption/active actions
отвергаются). Независимые cell IDs section/row/column сравниваются с ожидаемыми
ячейками frozen таблиц, поэтому потеря последней строки не скрывается
поддельными непрерывными ordinal/counts. Нет ready до проверки всех томов.

Builder visual_exports/8→/9: output_format включён в immutable identity и
snapshot. PNG/PDF имеют отдельные revisions/sidecars; готовый повтор возвращает
прежний job и сохранённые bytes. Отдельные повторные Chromium PDF renders не
объявляются побайтно детерминированными по volatile PDF metadata. Это обычный
text/vector PDF, не PDF/A/юридическая подпись. OOF сохраняет PNG/data path.
UI: PDF в селекторе, сброс неподдержанного PDF при переходе в OOF, скачивание
PDF/ZIP и состав томов в «Документах», корректный PDF refusal. История не
переписывается; новая версия builder не переиспользует failed /8 input.

TDD: red-boundary — отсутствие нового модуля; red-source-coverage — настоящий
assertion FAIL «CollectionInvalid not raised» при удалении последней source
cell, затем GREEN. Latest collection corpus11/11 OK:6 unit +5 HTTP/lifecycle,
реальный production TS assembler с controlled PNG/PDF→DocumentRenderWorker→
ready→authorized download/hash/replay, отдельный single-PDF Content-Type,
late-volume failure без partial ready и format/sidecar isolation. Controlled
pixels/PDF не считаются native layout. Прежний Modeling backend35/35 OK,
PGV14/P01-P02 regression56/56 PASS. Print Jest25suites/437tests PASS; старые434
имени сохранены и добавлены3. UI22PASS; renderer build и обе web typechecks PASS.

Default svis-modeling расширен новыми unittest/HTTP/UI проверками; CI Ubuntu/
Windows вызывает тот же gate, новой скрытой pytest зависимости нет.
Native pgV overflow gate расширен четырьмя реальными500-trial frozen fixtures
(обе A4×PNG/PDF), exact DOM cell fragments, томами/foliо, PDF searchable Cyrillic/
embedded fonts и ТЕМ ЖЕ Python validator. Реальный запуск здесь завершился на
отсутствующем Chromium binary за /usr/bin/chromium wrapper; native PASS не
заявляется. Альтернативные browser установки не предпринимались.

Фактические scoped gates: svis-modeling, pgv-png-overflow PASS; svis-sheet/
svis-print сначала RED из-за старых трёх builder /8 assertions, после явного
pin update к /9 и нового format-identity теста все svis-sheet/svis-print/
svis-freeze PASS. Первый admin-resources прошёл unit/UI, но поймал reviewed
inventory drift во время завершения metadata; повтор выполняется после final
inventory. Точные final статусы — scripts/modeling_volumes/verification.json.
Ни первоначальные FAIL, ни средовые ошибки не подменены в протоколах.

Routes: actual ASGI293/inventory293, bindings297, entries687, added/missing[].
Новых URL/HTTP methods/DTO/SQL/guards нет; существующий format contract расширен
scoped PDF. Три прежних worker line IDs730→734,767→771,789→793 сопоставлены по
тем же операциям; остальное — evidence.line и reviewed fingerprints. Review:
route-review.json. ARP08 entries pin обновлён после semantic review; wire7admin
paths/32schemas/40SQL сохранён, verifier PASS с vm_accepted=false. AUTH00 source/
Git snapshot parity и clean overlay проверяются перед выдачей (final evidence
отдельно). Основной INDEX/refs не используются для commit/staging поставки.

Честные ограничения среды: исходно свободно менее700MiB из20GiB; npm ci и
production Next build embedded остановились на ENOSPC. Удалялся только свой
воспроизводимый install/cache/.next, исходники/старые пользовательские данные
не удалялись. Минимальный task runtime использует lock-compatible TS6/Jest30 и
Node24; полный pgv1314cert driver корректно отказал: требуется Node22.
Успешные renderer build/typechecks/437 print Jest не выдаются за полный зелёный
PGV CI или production web build. На машине тимлида/в CI обязательны штатный
npm ci, Node22, полный default local_gates и native corpus до production.

Поставка: scripts/modeling_volumes/files.txt, pack_zip.py, verification.json,
protocols, docs/modeling-volumes/{design,delivery,route-review,vm}, полный
worklog15; ZIP только changed/new текущей задачи, exact members/CRC/byte parity.
VM нужен новый approved full SHA после commit/push и полного зелёного CI;
coherent API/web/renderer build→capture→prepare-ipc→A/B→candidate→SIGKILL/recreate
→check→drain→stop→apply→live→HTTP→UI по vm.md. Никаких новых миграций/ENV/access/
CU/credit/reset/requeue/refund. Aware rollback, ordered inputs, старые bundles/
images/IPC и фактические uncertain/holds сохраняются. PGV13/14 certification
этой задачей не заявляется. Команды выполняет оператор по одному блоку.

Финальная проверка поставки: admin-resources повторно PASS (71 unit/62 UI +
actual routes/ARP08), AUTH00 69/69 OK; temporary INDEX parity PASS613 surfaces.
SHA256 основного INDEX до/после8554293ba5f58007e7c7c8db7f7e7a142b0c0553a29171d6a1d71d3de3475281.
Обе финальные typechecks exit0, Bash syntax всех29 VM blocks PASS, сами VM
команды не исполнялись. Clean git archive HEAD3abc380 + фактический ZIP overlay:
inventory/actual ASGI/ARP08 PASS,34 boundary/identity tests OK; runtime/test
source byte parity PASS. После overlay изменены только итоговые metadata,
протокол и эта запись; проверенный runtime/tests не менялись. Финальный ZIP
повторно проверен exact members/CRC/source bytes; исходный префикс152034байта
worklog15 сохранён. Полная production приёмка остаётся pending Node22 CI,
web image builds, native PNG/PDF и VM/UI; их PASS не заявляется.

---

## MODELING-VOLUMES — pypdf7 fixture hotfix (17.12.2026)

Тимлид сообщил единственный FAIL svis-modeling, остальные local gates PASS,
включая полный pgv1314cert и общий Jest. Первый приложенный auth00 лог зелёный
(69 tests/INDEX/source parity), traceback отсутствовал. Тот же98-test шаг на
Linux task runtime pypdf6.21.4 повторно прошёл98/98; это не опровергало отказ.
После получения svis-modeling-failure.log установлен точный корень: единственный
ERROR test_active_pdf_is_rejected, PdfWriter.add_js удалён в pypdf7 и бросает
DeprecationError ДО вызова validate_collection. Разница связана с версией
зависимости, а не с доказанным дефектом Windows/runtime PDF.

Без новой синхронизации, staging основного INDEX, commit/push и VM-действий.
База — прежний75-file ZIP поверх3abc380. Прежний полный префикс worklog15
сохранён побайтно. Проект/риски до правки — docs/modeling-volumes/pypdf7/design.md.

TDD RED воспроизведён НА РЕАЛЬНОМ pypdf7.0.0 в отдельном task install (исходный
тест неизменён, точный DeprecationError). Negative fixture теперь использует
public PdfReader/PdfWriter.add_page и generic PDF objects: записывает page
/AA /O JavaScript action без removed/version-specific writer shortcut.
Перед validator проверяются сохранённые /S=/JavaScript и /JS=app.alert(1),
а отказ теперь обязан содержать PDF active content. Контроль не стал слабее;
никаких skips, exception swallowing, dependency downgrade/pin не вводилось.

GREEN pypdf6.21.4: все6 collection boundary tests OK. GREEN pypdf7.0.0:11
unit+real HTTP/production TS assembler/worker/ready/download/replay tests OK,
включая single PDF и incomplete-volume refusal без partial ready. Exact98-test
первый шаг svis-modeling повторён с pypdf7; final evidence — protocols/.
Реальный Windows rerun и GitHub CI после commit выполняются тимлидом;
успешный Linux не выдаётся за Windows PASS.

Изменён только tests/unit/test_modeling_collections.py и документация поставки.
По сравнению с прежним ZIP все runtime/renderer/UI файлы побайтно прежние.
Routes293/bindings297/entries687, added/missing[], все entries/policies unchanged.
Inventory обновляет ровно2 fingerprints (unit fixture + local_gates.md).
ARP08 baseline/wire7/32schemas/40SQL, versioned schemas, GATES/CI dependencies,
437 print Jest denominator, Dockerfiles/SQL/ENV и guards не менялись.
Actual ASGI/ARP08 и exact fixture refusal PASS; временный INDEX/source parity
проверяется перед выдачей, итоговые статусы — verification.json. Source/runtime сборки повторно
не требуются: они не изменены, полный PGV/Jest тимлида был зелёным.

Поставка — delta поверх основного ZIP: scripts/modeling_volumes/pypdf7_hotfix/
files.txt, protocols, verification.json; docs/modeling-volumes/pypdf7 и полный
worklog15. Exact members/CRC/source bytes и original ZIP+hotfix overlay
проверяются перед выдачей. Для hotfix нет VM build/apply/миграций/access/CU/
credit/reset/requeue/refund. Основной runtime томов/PDF сохраняет требование
штатного coherent API/web/renderer релиза нового approved SHA после полного
зелёного CI/native. Предыдущий архив и его FAIL-свидетельство сохранены.

Итог перед выдачей: exact failed step98/98 на pypdf7.0.0, boundary6/6 на
pypdf6.21.4, boundary+lifecycle11/11 на pypdf7.0.0; AUTH00 unit69/69,
временный INDEX613 surfaces PASS (основной INDEX сохранён). Чистая база
3abc380 + исходный75-file ZIP + реальный hotfix ZIP: inventory/check_routes
и6 collection tests PASS. ZIP exact members/CRC/source bytes проверены;
полный исходный префикс журнала161632 bytes и runtime побайтно сохранены.

---

## MODELING-VOLUMES — native CLI imports hotfix (17.12.2026)

Тимлид подтвердил полный локальный GREEN; GitHub PG16/18 упал в
scripts/modeling_volumes/verify_native.py с ModuleNotFoundError: apps.
Новая рабочая среда не сохранила прежний checkout; восстановлен свежий
main9246b7189e1af7459935dbc831ef52eab048ce39. Исходный журнал из этого
commit сохранён побайтно (166339 bytes; SHA256
ffc60371ba1e9d8f0d6188a0ca6e1165a5919893aae4610962a0814aab5e6b32).
Изучены AGENTS.md, структура/gates/workflow/production validator.
Проект/риски до правки: docs/modeling-volumes/native-import/design.md.

GitHub run50062985636, job154338345704 postgres18: реальный native.cjs
успешно построил PNG/PDF A4 landscape94pages/5volumes и portrait66/4;
последующий импорт production Python validator упал. ROOT был вычислен,
но не вставлен в sys.path; cwd=ROOT исправляет только дочерние процессы.
CI excerpt сохранён, предыдущие evidence не переписаны.

TDD RED: новый isolated-process regression на исходном verifier воспроизвёл
именно ModuleNotFoundError: apps. Исправление следует CLI-конвенции проекта:
sys.path.insert(0,str(ROOT)); validator/PdfReader импортируются перед
дорогим рендером, чтобы зависимость падала сразу. Нет PYTHONPATH workaround,
catch/skip/downgrade и ослабления validators/fonts/Cyrillic/check=True.

Новый tests/unit/test_modeling_volumes_native.py: отдельный Python -I без
ambient PYTHONPATH и cwd repo, script-directory sys.path[0], реальный apps
validator; только export/browser subprocesses controlled. Позитив PNG21,
повреждённый ZIP, child nonzero exit и прямой CLI browser guard. Это
регрессия import boundary, не native rendering certification. Включена
в существующий pgv-png-overflow contracts (Linux/Windows workflow прежний).

GREEN Python3.12.16: regression4 + collection6 на pypdf6.21.4; точный
обновлённый Python-шаг pgv-png-overflow16/16 на pypdf7.0.0; AUTH00 unit69/69.
Actual check_routes PASS: API293/bindings297/entries687, added/missing[].
Временный INDEX/source parity PASS613 discovery surfaces; основной INDEX
не staging и сохранён (cad1b58fc0118f43b07989a66efcabadc291eaf784d250948265429c5a33c7df).
Python compilation PASS. Остальные итоговые проверки/ограничения отражены
в verification.json и protocols/ перед выдачей.

Review: entries/policies/counts inventory неизменны; обновлены3 fingerprints
(verifier, local_gates.py/.md), добавлен reviewed fingerprint нового теста.
Policy review дополнен только reviewed_sources новым тестом. apps/packages/
renderer/Docker inputs/SQL/guards/limits/API DTO не менялись. Пересборка JS/
образов для Python CLI-only hotfix не требуется. Нативный browser binary
в этой среде недоступен; strict Chromium+PG16/18 повторит GitHub на новом
SHA тимлида. Contract PASS не выдаётся за новый native/production PASS.

Поставка — отдельный delta ZIP поверх9246b71: canonical files.txt, design/
delivery, verification/protocols и полный worklog15; exact members/CRC/source
bytes и сохранение исходного префикса проверяются при упаковке. Re-run
старого SHA не меняет исходники: нужен новый commit тимлида. Дополнительных
VM build/apply/миграций для hotfix нет; основной runtime томов/PDF выпускается
штатным coherent API/web/renderer релизом после approved SHA/full CI/native.
Агент не commit/push и не выполняет VM/secret/access/CU/reset/requeue/refund.

Итог поставки: также collection6/6 на pypdf7.0.0, ARP08 wire7/32schemas/40SQL
PASS (vm_accepted=false). Чистый9246b71 + actual ZIP: inventory, actual
check_routes и4 isolated import regression PASS. ZIP exact members/CRC/
source bytes и исходный префикс журнала проверены. Product runtime прежний.

---

## Modeling PDF page count CI — 17.12.2026, база 0670a99

Синхронизация в отдельный detached worktree. Через GitHub получен traceback
run50074350051: native DOM план94/66 страниц сформирован, production PDF
validator отказал на encryption/page count. Общая production/native функция
preparePdfVolume получила overflow:hidden, border-box и break-inside:avoid
на physical sheet: transform300ppi не должен раздувать printable overflow.
API validator и его лимиты не ослаблены; PDF страницы не удаляются/не
фильтруются, PNG layout и scientific source не менялись. RED/5-case GREEN,
Python exact-page negative, native one-sheet A4 и каждый folio добавлены.
Native пока не подтверждён: бинарник отсутствует, загрузка штатного
Chromium была отклонена automatic approval review. Запрошено разрешение,
обход не выполняется. Рабочий INDEX/commit/push/VM не меняются.

Пользователь разрешил установку штатного Chromium143.0.7499.4. Повторная
официальная установка Playwright1200 завершилась сетевым шлюзом400; браузер
не установлен, native PDF reproduction/PASS не заявляется. Обхода нет.
439 strict print Jest, 188 Python+81 subtests, CP1252 и pypdf7.4.0 boundary
11 tests PASS. svis-modeling PASS99 initial Python/113 source Jest и весь
collection lifecycle. Первый overflow gate поймал мой лишний appendix в
reviewed local_gates.md; appendix убран, карта source fingerprints снова
совпадает. Финальная отдельная проверка overflow gate сохранена без правки
первоначального лога. API/runtime validator и лимиты не ослаблялись.

Финал локального PGV CI procedure: PASS, 188 Python tests +81 subtests,
439 strict print Jest, 18 typography, CP1252, оба typecheck, renderer и обе
web production builds. Последний pgv-png-overflow PASS39.1s, svis-modeling
PASS202.1s. ARP08/293API/687entries PASS без новых/пропавших routes.
AUTH00 INDEX parity PASS613 surfaces в отдельном INDEX; рабочий INDEX
не изменён. Все source fingerprints sealed CI совпадают с поставкой.
ZIP — кандидат поверх0670a99, native НЕ пройден локально: user approval
получен, но официальный CDN вернул GatewayExceptionResponse400. Нельзя
считать исходный native PDF-дефект локально воспроизведённым/устранённым
до успешного CI с реальным Chromium. До native PASS на VM не применять.
Поставка download/upload; commit/push/VM не выполнялись.

---

## MODELING-PDF-FOLIO: native PDF folio fix — 18.12.2026, база dff31c3

Задача тимлида: pgv-png-overflow-native упал в GitHub Actions после dff31c3
(«wrong PDF folio Том 1/5» в scripts/modeling_volumes/verify_native.py).
Среда восстановлена: клон main, exact dff31c3, дерево чистое; AGENTS.md,
хвост worklog15 и контур Modeling изучены. Commit/push и VM-действия не
выполнялись, секреты не запрашивались, исходный префикс журнала сохранён
побайтно (174201 bytes). Штатный Chromium в этот раз установлен официально
(playwright-core 1.57.0, chromium-1200 = Chromium 143.0.7499.4, тот же build,
что ставит CI) — native corpus воспроизведён локально на точной базе:
a4-landscape-pdf.json: wrong PDF folio Том 1/5, байт-в-байт как в CI.
RED-протокол — scripts/modeling_pdf_folio/protocols/red-native.txt.

Диагностика по страницам: в каждом томе страницы 1–19 содержат только
колонтитул платформы (658 chars), таблица и футер с «Том N из 5 · Стр. k из
20 · Всего p из 94» отсутствуют; страница 20 (последний лист,
break-after:auto) — полная (1789 chars). Счёт страниц 20/20 корректен
(validate_pdf проходит): низ каждого НЕ последнего листа не напечатан вовсе,
а не перенесён. Изолированный минимальный эксперимент с помеченными полосами
(scripts/modeling_pdf_folio/chromium_probe*.cjs, протоколы/) локализовал
класс дефекта: Chromium print-фрагментация теряет НИЗ full-height листа с
paint-only transform:scale на каждой странице, за которой следует ещё один
лист; последний лист печатается целиком. Без overflow:hidden дефект счёта
страниц возвращается — правка dff31c3 сохраняется полностью.

Решение: preparePdfVolume масштабирует клон в LAYOUT — page.style.zoom='0.32'
вместо transform/transformOrigin (коэффициент прежний 96/300; все профили
300ppi). zoom не наследуется (проверено в Chromium build 1200: computed zoom
потомка =1, масштаб одинарный); layout клона 1122.56×793.6 CSS px внутри
листа 1122.52×793.70: запас снизу 0.1px, справа 0.04px поглощает прежний
overflow:hidden листа; физический размер страницы и @page не меняются
(mediabox 841.92×594.96pt, отклонение 0.32pt < допуска 0.75pt). PNG-путь,
SSR байт-паритет, лимиты, валидатор, routes/SQL/ENV не затронуты.

TDD: новый Jest-контракт «PDF print scale participates in layout as zoom so a
following sheet cannot drop the bottom» RED на неизменённом коде (zoom пуст,
transform установлен; protocols/red-jest.txt), затем GREEN 6/6. Два прежних
утверждения того же DOM-факта обновлены на новую механику; кейс
«…transformed overflow…» переименован в «…layout-scaled overflow…» — strict
jest-cases.json 439→440 (одно переименование + одно добавление, verifier не
менялся). GREEN нативного корпуса: полный pgv-png-overflow-native локально
(owned disposable PostgreSQL 16.2 TCP, реальный Chromium): renderer build,
три chromium.cjs корректуры, modeling_reports --native, modeling_volumes
verify_native.py («single PDF sheet and every volume/page folio PASS» обоих
A4 PDF-фикстур), pgv_png_overflow verify_postgres 7/7 — PASS 314.8c
(protocols/green-native.txt, native-gate-full.log). HTTPS-строки datasetup.ru
в логе — base_url in-process TestClient (ASGITransport), реальных обращений
к production нет.

Финальные проверки: svis-modeling, pgv-png-overflow, admin-resources,
auth00 (временный GIT_INDEX_FILE; основной INDEX не staging), pgv1314cert
полная процедура на Node22.23.5 (renderer build, pytest, print Jest
знаменатель 440, typography, CP1252, routes, inventory, оба typecheck, обе
web production builds), общий Jest — точные статусы в
scripts/modeling_pdf_folio/verification.json и protocols/. Inventory
обновлён ровно тремя fingerprints (modelingCollection.ts/.test.ts,
jest-cases.json); counts/entries прежние: API 293 / bindings 297 / entries
687, added/missing []. bash -n всех 28 VM-блоков PASS.

Поставка: scripts/modeling_pdf_folio/{files.txt,pack_zip.py,verification.json,
chromium_probe*.cjs,chromium_probe_extract.py,protocols/},
docs/modeling-pdf-folio/{design,delivery,vm}.md, полный worklog15; ZIP только
changed/new текущей задачи поверх чистого dff31c3, exact members/CRC/source
byte parity, manifest через arp08 validate_manifest. VM: renderer runtime
изменён — штатный coherent API/web/renderer релиз нового approved SHA после
commit/push и зелёного полного CI по docs/modeling-pdf-folio/vm.md; новых
миграций/ENV/выдачи периода нет; uncertain/holds/baseline сохраняются.
Native приёмка UI (PDF из живого моделирования) — по §приёмки vm.md после
релиза. PGV13/14 certification этой задачей не заявляется. Агент не commit/
push и не выполняет VM/secret/access/CU/reset/requeue/refund.

---

## Modeling PDF bridge — 18.12.2026, база da9a4ea

README коллеги из вложения проверен. Protected AUTH13 render adapter
отправлял коллекцию PDF/PNG в обычный validate_page_set; legacy dispatcher
уже существовал. RED exact page_set member path + worker_stopped, 6/8 failures.
Общий dispatcher используется обеими ветками; после полученного/joined
ответа validation failure отмечается renderer_bad_output и учитывается как
failed только после authoritative projection. Cancel/fence/remote_unknown
не маскируются. Дополнительный malformed manifest-list RED/green закрывает
AttributeError в bounded discriminator. Итоговый protected-path green9/9.
Real Execution/run_bounded/validators/publication/HTTP hash+replay, SQL
authority — test double, байты synthetic, не PG/Chromium certificate.
Новый тест включён в svis-modeling. Публикация остаётся work.publish guarded,
без ослабления validation/лимитов. README restart-совет заменён полным
coherent VM release: простой restart прежнего image не разворачивает код.
Рабочий INDEX/commit/push/VM/секреты не затрагивались.

113 смежных pytest-тестов (P9/PGV09/DOCLOG5) и15 unittest (AUTH13 execution/
collection boundary) PASS. Первый интегральный прогон выявил перенос трёх
worker thread source locations; AUTH00 policy/map и ARP08 entries SHA pin
обновлены с доказательством normalized entries == base687. Новых HTTP
routes/политик/SQL нет, final check_routes и ARP08 PASS.

Финальная проверка поставки: full PGV CI procedure PASS —188 Python tests
+81 subtests,440 strict print Jest,18 typography,CP1252,renderer build,
оба typecheck и обе production web builds. svis-modeling PASS108.8s,
pgv-png-overflow PASS30.0s,admin-resources PASS60.2s. AUTH00613 discovery
surfaces source/INDEX parity PASS во временном INDEX; SHA рабочего INDEX
до/после совпадает. Sealed CI evidence сохранено без правки bytes.
По результатам: гипотеза подтверждена точным воспроизведением защищённого
пути, исправление и9 регрессий готовы. Authority SQL в новом тесте — double;
native PostgreSQL/production VM приёмка не заявляются. Runtime renderer/UI
не менялись, CI базы da9a4ea через GitHub проверен (50 success). Поставка
ZIP только этой задачи с checksum/manifest, full VM runbook; commit/push
и VM агент не выполнял, исторические jobs/uncertain/holds не трогал.
