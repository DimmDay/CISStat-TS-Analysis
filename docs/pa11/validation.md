# PA-11 · проверка поставки

База **024c26d47038325e4256810009863e825cd2a820**, tree **83f1e9bc580911e28625f1a02e026288a688a7e2**. Протоколы — `scripts/pa11/protocols/`.

| Проверка | Фактический результат | Протокол |
|---|---|---|
| TDD до реализации | Два PostgreSQL HTTP-теста: ожидаемые 404 на отсутствующей команде; UI-компонент отсутствовал | native-red.txt, ui-red.txt |
| Актуальная приёмка операций | 7/7 PASS, без skips | acceptance.txt |
| Общая native-регрессия | Первый полный запуск: 96/97 PASS; единственный старый pin последней миграции ожидал 0041. После review 0042 оба теста этой проверки повторно прошли | native-full.txt, native-schema.txt |
| Последние результаты native-кейсов | 98 уникальных кейсов проверены; ошибок по последним результатам нет. Это сводка повторов, а не утверждение о едином чистом полном запуске | native-results.json |
| Административные контракты и UI | Повторный gate PASS: 73 Python-теста, 69 Jest-тестов, actual OpenAPI/proxy/registry, ARP01/04/05/08 | gates-rerun.txt |
| AUTH-00 | PASS: 73 теста, WORKTREE/изолированный INDEX parity. Реальный INDEX пользователя не подготавливался | gates-rerun.txt, gates.txt |
| Дополнительные контрактные тесты | 31/31 PASS; source export без Git, CRLF, точный новый route delta и сохранение старых pins | contracts.txt |
| Обе Next-сборки | PASS: embedded и standalone, включая TypeScript | builds.txt |
| Реальный Chromium, готовые страницы | 8/8 PASS: две оболочки × 320/1440 × light/dark. Переход от исследования к его операциям, видимый 409, квитанция при ошибке обновления, потерянный ответ и проверка через GET, queued/uncertain, сохранение delivery, отсутствие document overflow | browser.json, browser.txt |
| Общий набор local_gates | 52/52 PASS по последним результатам; исходный admin-resources исправлен и повторён. Общий Jest: 3858 PASS, 0 FAIL, 2 прежних skips; renderer build и обе typecheck PASS | gates.txt, gates-rerun.txt, gates-results.json, jest-summary.json |
| Происхождение и сохранность | Все 41 прежняя SQL-миграция и frozen baseline PA-08 неизменны; исходные байты worklog16 сохранены | source-pin.json |

Приёмка PostgreSQL сравнивает финансовые строки до/после снятия running/uncertain, проверяет release queued, immutable tombstone, CSRF, stale fence, идемпотентность и конфликт повторного payload, другой действующий аккаунт, лишние и повторные JSON-поля, отказ при отключённом trigger, гонку claim/delete и полный rollback при недоступном обязательном именованном аудите. Поздняя публикация отклоняется; настоящее подписанное подтверждение остановки принимается даже после удаления исследования.

Общий native runner расширен обязательной suite `test_admin_operations.py`: пустая коллекция, отсутствующий disposable DSN и skips не считаются PASS. Новые API: 2; API всего 300, registry bindings 304, inventory entries 697. Исторический PA-08 baseline не перезаписывался: расширение PA-11 хранится отдельно и закреплено SHA256; ARP08 wire/migration snapshot обновлён по явному review.

В исходном общем прогоне обнаружена также фикстура административного gate, имитировавшая 8 наборов вместо 9 после добавления обязательной native-suite. После исправления повторный `admin-resources,auth00` завершился с кодом 0. Исходные и повторные журналы сохранены отдельно. Отрицательные тесты runner намеренно печатают JSON с `passed:false` при пустой коллекции; их результат определяется проверенным отказом и общим итогом unittest.

Browser HTTP responses синтетические; серверная бизнес-логика проверена отдельно на настоящем disposable PostgreSQL с named ADMIN/MFA и production stores. Приватный аккаунт production в этой сессии не изменялся. Команды на VM и чтение секретов не выполнялись. Коммитов и push агент не делал. GitHub Actions остаются отключены тимлидом; зелёный CI и VM acceptance не заявляются.
