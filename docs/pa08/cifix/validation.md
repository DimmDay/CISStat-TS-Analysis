# PA-08 CIFIX — проверка shallow-checkout исправления

Дата: 28.12.2026. Проблемный GitHub commit:
ff2d7fd315456cf5ee86662de1289bc26c9d2400.
Run 52307464674; contracts Ubuntu24.04/Windows2025 — failure,
native PostgreSQL16/18 — success. Роль CI/тестов не изменена.

## RED/GREEN

| Проверка | Результат | Протокол в scripts/pa08/cifix/protocols/ |
| --- | --- | --- |
| GitHub checkout | fetch-depth:1, 46 git-show ошибок | github-red.txt |
| Старая PA-08 поставка без .git | воспроизведены ровно 46 ошибок | historyless-red.txt |
| Исправленные PA-08 tests | 6 PASS | unit.txt |
| Весь AUTH19 в рабочей копии | 115 PASS | auth19.txt |
| Весь AUTH19 из source export без .git и без Git в PATH | 115 PASS, exit0 | historyless-green.txt |
| Windows parity, resource скрыт; CRLF включён тестом | 6 PASS + 50 subtests | windows-parity.txt |
| auth19/admin-resources/pgv-png-overflow/auth06 | все PASS | gates.txt |
| AUTH00, отдельный INDEX | 73 PASS + 620 discovery surfaces/full parity | auth00-index.txt |
| Baseline provenance и неизменность runtime | PASS | scope.json |
| py_compile и git diff --check | PASS | scope.json |
| Worklog append-only | PASS: prefix/BOM/CRLF/idempotence/invalid/missing | journal.txt |

AUTH00 проходит на временном GIT_INDEX_FILE; оба реальных INDEX остаются
побайтно неизменны. Коммитов и push нет. Source export собран из исходной
базы и исходного PA-08 ZIP плюс только это исправление; Git в PATH отсутствует.
Ни один новый тест не пропускается из-за отсутствия истории.

Строка pa02.evidence/1 с passed:false/tests:0 печатается существующим
отрицательным unit-тестом проверки пустого native runner. Она присутствует
и после зелёного AUTH19; итог этого unit-прогона — unittest OK и exit0.
Это не запущенная и не проваленная native PA02 проверка.

## Сохранение строгости

baseline проверена непосредственно против исходного ca0c4c7:
692 исходных entries (все поля), 4 исходных contract/registry/proxy и 41 SQL.
Файл baseline закреплён SHA256
939b66aa27bb53294e810c054f2e6d641bacb2365c0b327f80cc270d7d022b4b
и включён в reviewed_sources AUTH00. В expected не подставляются текущие файлы,
HEAD, результат динамической discovery или сетевой ответ.
Лишь CRLF нормализуется в LF, как было в исходном сравнении файлов.

Отрицательные регрессии меняют каждый из 45 файлов, добавляют/удаляют SQL,
подменяют baseline, добавляют неизвестный entry, удаляют старый или новую
admin page, меняют admission и дублируют ID. Все изменения отклоняются.
Две новые UI-page записи проверяются явно; legacy hash пиннит всю старую карту.

## Границы и поставка

Сравнение с предыдущим PA-08 ZIP подтверждает: apps/, packages/, ARP08
baseline и workflow AUTH19 идентичны; runtime/API/UI/DDL не менялись.
В inventory изменены только source fingerprints нового baseline и теста;
в policy_review добавлен только один reviewed source. Counts прежние:
298 API /302 bindings /694 entries. Нет изменений маршрутов/DTO/SQL/ENV/зависимостей.

Сборка изменённых Python выполнена через py_compile. Next/Docker/Jest/native
повторно этому test-only исправлению не приписываются; прежняя PA-08 сборка
и native jobs зафиксированы отдельно. Native PG16/18 в приведённом GitHub
run уже зелёные; новый GitHub contracts matrix требуется после ручного
commit/push. Локальная CRLF/parity проверка не заменяет настоящий Windows CI.

ZIP — отдельное дополнение к предыдущей PA-08 поставке; полный worklog16
не заменяется. Журнал дополнен отдельной записью. Проверяются manifest
SHA256, ZIP CRC, byte roundtrip и clean-base+PA08+fix overlay inventory.
Для этого исправления нет дополнительных VM-команд.
