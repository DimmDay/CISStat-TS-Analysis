# ARP-04 — VM, additive0040 и совместимый rollback

Изменены API и общая UI-библиотека. Нужен **штатный coherent release трёх
образов**, explicit0040, новые секреты не нужны. VM в этой поставке не изменялась.
База установленного релиза241087c; новый SHA определяет тимлид после commit/push
и зелёных CI. Поставку распаковать, stage manifest, проверить gates и commit;
пакет сам ничего не коммитит/пушит. Подготовить DB backup штатным способом.

## Первый rollout, до первого нового периода

Использовать regular_release/08_december_2026.md §§4–10: новый SHA/контекст,
функции, disk/build, save context, capture baseline, prepare-ipc, A/B sandbox,
candidate native, SIGKILL/recreate/native, preflight. Проверка CLI preflight теперь
дополнительно читает heads через captured baseline API one-shot, не печатая DSN.
Это не изменяет данные. Любой FAIL требует остановиться.

Далее штатный drain, сохраняя uncertain, остановить **web и api** (§11). После
остановки publishers, **до apply**, выполнить один явный блок:

```bash
env -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY python3 scripts/arp04/migrate_vm.py --bundle "$PGV13_BUNDLE" --publishers-stopped
```

Скрипт проверяет stopped API/web, чистый source и contract-aware candidate API;
берёт ordered stack files из capture и новый stack.json, запускает только
one-shot API с `--no-deps --pull never --entrypoint python`, без ports.
Модуль migration выполняет additive0040 и check в одной транзакции. Ожидается
schema=0040_admin_personal_access, ready=true. При ошибке не продолжать apply.
Исправление/rollback не удаляет миграцию и не меняет старые checksum.

Продолжить штатные apply → live native → HTTP → UI/MFA/diagnostics → candidate
stop. До activation источники не одобрены, periods отсутствуют, issue_access
возвращает access_resources_not_ready. Старый baseline API ещё допустим для
rollback только пока heads=0. Additive0040 сама не продлевает никого.

## Подготовить совместимый rollback и активировать writer

Первый baseline241087c не понимает новые periods. Поэтому **не активировать
writer с этим baseline**. Сохранив исходный bundle/context для аудита, создать
следующий отдельный bundle из **того же approved SHA** и capture уже работающих
новых aware images штатными build/capture командами. Этот successor bundle
содержит проверенный aware baseline; переключать на него production для одной
лишь подготовки rollback не требуется. Не редактировать baseline.json вручную.
Сохранить его пути/images и исходные ordered Compose inputs для отката.

Когда новый `$PGV13_BUNDLE` указывает на successor bundle с captured aware API:

```bash
env -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY python3 scripts/arp04/enable_runtime.py --bundle "$PGV13_BUNDLE" --reason 'ARP-04 coherent runtime and compatible rollback prepared'
```

Этот host-only инструмент проверяет immutable API image markers текущего
production API и captured rollback API. Только после этого фиксирует
immutable runtime readiness certificate и обязательный audit. Не принимает
browser `approved_for_admin`/декларацию клиента вместо этих проверок.
Ожидается enabled=true. Если enabled=false — не обходить проверку ручным SQL.

После первого head apply/rollback на unaware API отвергается новым preflight.
Не запускать старую копию release.py или base-only Compose recreate. Откат —
только на captured aware baseline через штатный rollback сохранённого successor
bundle, с теми же drain/stopped-publishers/live проверками. Этот процесс не
откатывает DB/history и не освобождает holds. Ошибка read-only probe блокирует
переключение. Удалять baseline bundles/образы/IPC volumes нельзя.

## Funding source и целевая приёмка

Одобрение источника — отдельное доверенное операционное решение. Не продлевать
общий pilot/campaign sponsor, не оживлять старые trial grants/lots. Можно создать
**новый standalone root sponsor** с явно согласованными finite analysis/API/CU/
concurrency и конечным UTC окном через модуль
`apps.api.accounts.personal_access_ops create-source`. Он возвращает безопасные
scope_id/version и approved=false. Затем `inspect-source` (read-only) и
`source-status --expected-version ... --expected-approval-version 0 --status active
--reason ...` для явно выбранного источника. Значения ёмкостей/окна задаёт владелец;
поставка не придумывает production лимиты. Каждую операцию выполнять одной Bash
командой через **текущий api** `docker exec`, без вывода env/config/секретов.
Closed approval терминален. CLI не доступен через HTTP.

Named ADMIN с fresh MFA: подготовить edit_policy, проверить access-preview,
затем issue_access на конкретном Account с правильными версиями и явным credit.
JSON формы команд см. docs/arp01/examples; expected versions/funding budget
versions взять из текущей диагностики/inspect-source, не из fixture. ARP-05
добавляет полноценную пользовательскую форму; эта поставка не выдаёт период
через старую таблицу numeric allocation.

Приёмка: новый login без повторного trial, capabilities выбранного profile,
реальный upload, spent сохраняет10 и становится11; новый source/period расходуется,
старый trial/grant/lot неизменен; old SID отозван. Preview недостаточной общей
ёмкости отказывает до записи. Сохраняются purchased/refund state и8 исторических
uncertain глобально. Реальная target busy/finance блокировка требует отдельного
расследования, а не cleanup/reset. Затем записать результаты в worklog14.

Проверка количества heads повторяется **после фактической остановки publishers**
и до recreate renderer/API. Это закрывает гонку: named issue мог успеть завершиться
между первым preflight и stop. При отказе services остаются остановленными,
operation journal содержит failed; продолжение — только с совместимым baseline.
