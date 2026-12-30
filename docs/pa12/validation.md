# PA-12 · валидация

База **be41261c9e9db19e0b37776808ad669c51dc9ed1**, tree `e74e574034be1e6f2dec846624599a89b70a224d`. На VM подтверждены только безопасные признаки: записи 0042 и таблицы нет, guard отсутствует. Агент VM не изменял, секреты не читал, commit/push/Actions не выполнял.

TDD RED: `native-red.txt` — 7 прежних кейсов PASS, 2 новых падают из-за отсутствия точной диагностики схемы. `ui-red.txt` — 7 прежних PASS, 2 новых падают на отсутствии контекста/конкретной причины. `release-red.txt` — два новых теста показывают запуск сервисов без обязательной готовности 0042. Это намеренно сохранённые протоколы до исправления.

| Проверка | Фактический результат | Протокол в scripts/pa12/protocols/ |
| --- | --- | --- |
| PostgreSQL: полный административный контур | 102/102 PASS, без skips | native-full.txt |
| PostgreSQL: операции, включая точный image-probe | 11/11 PASS, без skips | native-green.txt |
| Release, ARP04, PA08 export contracts | 36/36 PASS | contracts-green.txt |
| UI: AdminOperationList + AdminResources | 23/23 PASS | ui-green.txt |
| Сборки embedded и standalone | PASS | builds.txt |
| Browser: обе оболочки, 320/1440, light/dark | 8/8 PASS | browser.json, browser.txt |
| Профиль гейтов | 8/8 PASS | gates.txt |
| Полный Jest, renderer build и typecheck обеих оболочек | PASS: 3860 тестов, 342 suites, 0 failures; 2 baseline pending | jest.txt |

Профиль гейтов: `pgv-png-overflow`, `admin-resources`, `pgv14`, `auth19`, `auth06`, `auth01`, `auth00`, `personal-account`. Вместе с отдельным полным `jest` пройдены 9 выбранных гейтов. Полный набор всех гейтов в этой задаче не запускался. AUTH00 проверен через отдельный временный INDEX, реальные INDEX четырёх рабочих деревьев не изменены. Source-only отчёты auth06/auth19 не подменяют live PostgreSQL для этих модулей; отдельный native-прогон выше относится к административному контуру.

Проверены контекст до миграции и удаление после неё, named MFA/CSRF/CAS/idempotency/audit rollback, сохранение неизвестных удержаний и отказ поздней публикации, настоящий stop после удаления run, приватность foreign-account/descriptor, различение отсутствия миграции/disabled guard/checksum mismatch. Release-тесты проверяют порядок stop→0042→ready→up, отказ до любого up при неисправной схеме, неизменность rollback и отказ на некорректном probe-result. Точный PROBE, предназначенный для новой API image, выполнен против PostgreSQL: missing→apply→ready→повторный idempotent apply. Docker orchestration проверена doubles, реальная production VM не переключалась.

Browser использует настоящие собранные оболочки и fixture HTTP; доказательство backend — отдельные native PostgreSQL протоколы. Проверены контекст при отсутствующей 0042, обновление готовности, ссылка исследования, 409, неизвестный результат DELETE без повторного удаления, сохранение квитанции при ошибке чтения, queued/uncertain и retained delivery, отсутствие горизонтального переполнения. Эти сценарии не являются приёмкой production datasetup.ru.

Новых HTTP API, SQL и ENV нет. 42 SQL-файла, замороженные PA08/PA11 контракты и четыре сгенерированных API/proxy контракта побайтно совпадают с базой. Исходный префикс worklog16 сохранён. `git diff --check` PASS.

Изменён существующий внутренний operator release boundary: разрешена строго проверенная аддитивная 0042 до старта сервисов, без финансового/credential writer. Это отдельный PA12 review; frozen PA08/PA11 и SQL не перезаписываются. Native Docker/production acceptance и GitHub CI в этой сессии не заявляются. Actions остаются в заданном пользователем состоянии.
