# PA-06 — регрессия и поставка

База **e07750cd85a8c222dfaff5768e16ce79e6ef70fb**. В ней PA00–05 и CI fix;
все 50 baseline GitHub workflows success (исторический SHA, не новый CI).

## Реализация

- Матрица scripts/pa06/acceptance.json связывает AC01–33 с конкретными Jest
  модулями, native методами и built-browser suites. Verifier отклоняет
  отсутствующие/неизвестные/partial evidence, не превращает mocks в SQL proof.
- Новый light AUTH19 evidence regression автоматически включается в existing
  Linux/Windows contract discovery; scientific imports не добавлены. Native
  INTERNAL MONO case автоматически входит в existing AUTH19 native discovery.
- Browser PA04/05 переиспользуются с отдельным output/base и строгим контролем
  ширины всего document. Первые PA04 mocks дополнены уже существующим PA05 GET
  runs: пустой приватный список своего Account, без лишних таблиц/мутаций.
  Проверяются 138 сценариев обеих реальных production оболочек; API ответы
  контролируемые first-party, destination PA05 перехвачен. Истинный raw restore,
  scope/claims/wallet/expiry проверяются отдельно настоящим PostgreSQL.
- Подтверждён и исправлен AC32: шапки и меню модулей переносятся в узкой
  компоновке, доступ к ссылкам сохранён; desktop classes/links/команды прежние.
  Закрытая ProgressDrawer сохраняется в DOM/state, но display:none/aria-hidden
  убирают её из layout/focus. Нет маскирующего overflow:hidden на body.
- Старый preprocessing R1 oracle стабилизирован: вместо фиксированных 50ms
  ожидается фактический второй POST через bounded waitFor. Assertions/число
  POST и production preprocessing не менялись. Header desktop margin pin
  проверяет точный base class, не запрещая mobile variant подстрокой.
- Native runner создаёт отдельные fresh loopback clusters для official AUTH19,
  AUTH12, AUTH21, AUTH24, AUTH16. Production DSN не принимает; skips не PASS.
  Дополнительный INTERNAL case проверяет явный Account/root policy и отсутствие
  side effects чтения, не выводит unlimited из роли или отсутствия provisioning.
- Default local_gates содержит personal-account source/evidence tests; explicit
  --with-pa06-browser повторно строит обе оболочки после очищающего .next
  typecheck:all и запускает Chromium. Full default gates
  выполняются на Node22, как CI, включая полный внутренний PGV1314 pipeline.

## Контракты и пределы

Новых HTTP/Next paths и операций нет: 295 API / 299 bindings / 689 entries.
AUTH00 reviewed source/fingerprints обновлены, entries равны базе. AUTH01
DTO/proxy паритет сохраняется. API runtime/лимиты/counters/DDL не менялись.
ADMIN wire/guards и меню Демо не изменены. DEMO-01 touch discrepancy остаётся
известным свойством authority; UI показывает настоящий deadline, не константу.

Итоговые отчёты/числа — scripts/pa06/verification.json и protocols. Source-only
проверка не является приёмкой: обязательны final verifier и реальные результаты
native/full gates/builds/browser. Новые внешние CI и production VM acceptance
агент не заявляет; после teamlead commit/push они обязательны. Здесь нет
сертификации production IdP/SMTP/payment providers либо отдельной PGV13/14 VM
геометрии/IPC: соответствующий штатный release-runbook остаётся обязательным.

## Локальный review

ZIP — task-only overlay. Пути scripts/pa06/files.txt, SHA-256 manifest в
 docs/pa06/MANIFEST.json. Перед распаковкой проверить базу/локальные изменения;
не скрывать их reset/clean. Установить реальные dev/workspace dependencies.
Node22 обязателен для parity PGV1314. После review:

```bash
set -o pipefail
git diff --check &&
git add --pathspec-from-file=scripts/pa06/files.txt &&
python scripts/local_gates.py --skip-install --with-pa06-browser 2>&1 |
  tee scripts/pa06/protocols/local-gates.txt
```

CISSTAT_TEST_CHROMIUM_PATH указывает на локальный Chromium. Итоговый verifier
читает именно этот новый полный протокол, не прежний поставленный отчёт.
Отдельно native
(dev-only pgserver, disposable loopback PG, никогда production):

```bash
python scripts/pa06/run_native.py
python scripts/pa06/verify.py --check
```

После успешной проверки — commit/push тимлидом, CI нового SHA, VM pull и
coherent API/web/renderer по VM_REGULAR_RELEASE.md (полная копия действующего
регламента с дополнительной PA06 приёмкой). Коммиты/push/deploy агент не делал.

## Результат приёмки

Final verifier PASS: 33 AC, 53 gates, 3824 Jest PASS / 2 baseline SKIP,
138 browser PASS, native 230+1 PASS без skips, minimal AUTH19 93 PASS.
Обе Next production builds, renderer и typecheck PASS. Полный default набор
завершён с явно документированным возобновлением последнего browser gate
после offline: первые 52 PASS сохранены, все source fingerprints перепроверены
без drift, затем последний gate PASS. Подробности recovery.json/worklog20.
AUTH00 actual 295 API / 299 bindings / 689 entries; route delta=[] к базе.
