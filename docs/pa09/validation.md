# PA-09 — проверка, 28.12.2026

Исходная production/CI ревизия: 09712b7080e2599ac6aab159171323b0042558fd.
Локальная рабочая база восстановлена из ca0c4c7 и двух прежних поставок
PA-08/CIFIX. Четыре изменяемых UI/test preimage проверены по GitHub blob SHA
ревизии 09712b7; данные сверки находятся в github-preimages.json и scope.json.
Протоколы ниже: scripts/pa09/protocols/.

| Проверка | Результат | Протокол |
| --- | --- | --- |
| RED до исправления: focus/modal, DELETE completion, видимость 409 | 3 ожидаемых FAIL, 23 PASS | ui-red.txt |
| Контроль пагинации без гонки refresh | 23→20→0; 12 PASS | paging-control.txt |
| PostgreSQL 16.2, ADMIN/MFA/CSRF, реальные HTTP/SQL | 1 PASS, без skips; 23→20→0, включая текущий run | postgres-control.txt |
| Целевые UI/privacy/unknown outcome | 60 PASS | ui-green.txt |
| Полный Jest | 3848 PASS, 2 skips; 341 suite PASS, 1 skipped | jest-all.txt, jest-summary.json |
| Production build standalone + embedded | обе PASS | builds.txt |
| Настоящие страницы обеих сборок в Chromium; API-ответы синтетические | 8 PASS: 320/1440 × light/dark × 2 оболочки | browser.txt, browser.json |
| pgv-png-overflow, admin-resources, auth19, auth06 | все PASS | gates.txt |
| AUTH00, изолированный INDEX | PASS; оба настоящих INDEX не изменились | auth00-index.txt |
| AUTH00 inventory | 298 API / 302 bindings / 694 entries; route delta пуст | inventory.txt, scope.json |
| Append-only журнал и синтаксис новых runner/test | PASS | journal.txt, static.txt |

В каждом browser case удалены 23 записи с переходом со второй страницы.
На границе 20 DELETE задержан, выполнен focus/overview/auth refresh; диалог
и завершение сохранены. Затем проверен настоящий UI-отказ 409: запись остаётся,
alert виден внутри диалога, в том числе после focus. На 320 px сообщение
проверено по viewport и скриншоту. Четыре PNG рядом с протоколами показывают
заблокированную запись; это тестовые данные, не аккаунт оператора.

Сверка scope подтверждает побайтную неизменность runtime API/SQL/registry,
OpenAPI/DTO/proxy и ARP-08 baseline относительно восстановленного 09712b7.
Серверные worker/ownership/CSRF guards сохранены. Нет новых ENV, зависимостей,
маршрутов, миграций или финансовых действий.

Это локальные проверки, не результат будущего CI/VM релиза. Native PG-тест
проверяет текущую серверную семантику отдельно от browser mocks. Production
данные не удалялись агентом. Известный render/uncertain остаётся защищённым;
его recovery и окончательная VM-приёмка не входят в эти PASS.

ZIP проверяется CRC, побайтным чтением и наложением на чистый export базы
с предыдущими PA-08/CIFIX; затем выполняется inventory --check. Полный журнал
оператора в архив не включается. Контрольные суммы файлов — PA09-MANIFEST.json.
