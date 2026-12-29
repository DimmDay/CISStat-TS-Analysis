# PA-10 — результаты проверки, 29.12.2026

Точная база: a936b7fd2438f6352787fffad7a64a9ab5afc407.
Протоколы находятся в scripts/pa10/protocols/.

| Проверка | Результат | Протокол |
| --- | --- | --- |
| RED: задержка, отказ и stale GET после ACK DELETE | три новые регрессии FAIL до исправления | ui-red.txt |
| Targeted UI: общий кабинет, admin, privacy и unknown outcome | 63 PASS | ui-green.txt |
| Полный Jest на итоговом коде | 3851 PASS, 2 skips; 341 suite PASS, 1 skipped | jest-all.txt, jest-summary.json |
| PostgreSQL ADMIN/MFA/CSRF, реальные HTTP/SQL | 1 PASS, без skips; 23→20→0 | postgres-baseline.txt |
| Native workspace/ownership/worker guards | 20 PASS, без skips | postgres-guards.txt |
| Обе production Next builds | PASS | builds.txt, build-source.json |
| Production pages в локальном Chromium, синтетические first-party ответы | 8 PASS: две оболочки × 320/1440 × light/dark | browser.txt, browser.json |
| auth19, auth06, admin-resources, pgv-png-overflow | все PASS | gates.txt |
| AUTH00, включая73 tests и INDEX parity | PASS; все3 реальных INDEX не изменились | auth00-index.txt |
| Карта маршрутов | 298 API / 302 bindings / 694 entries, delta пуст | inventory.txt, scope.json |
| Журнал / синтаксис / whitespace | PASS | journal.txt, static.txt |

В исходном RED-прогоне также сработал прежний5-секундный timeout сценария
из23 удалений. При адаптации сценария к ручному закрытию каждого результата
ему дан30-секундный бюджет. Полный исходный вывод сохранён; GREEN и полный
Jest проходят с проверкой каждой команды и обновлённого списка.

В каждом browser case удалены23 исходных run, в том числе со второй страницы.
На границе20 DELETE задержан, выполнен focus/overview/auth refresh. После
ACK результат виден в том же диалоге, в нём нет повторного DELETE. На странице
после первых удалений остаётся20 строк за счёт следующих записей; это отражено
в результате. Дополнительно выполнены два удаления с failed/stale перечитыванием:
диалог показывает проблему, GET retry исправляет список без повторной записи.
Итого25 успешных DELETE и один защищённый409 на каждый browser case.
Четыре PNG показывают видимый отказ409 в тестовых данных на обеих оболочках.

VM read-only диагностика оператора отдельно подтвердила три200/tombstone,
19 оставшихся исследований и409 одной записи с render/uncertain. Локальные
browser mocks не выданы за воспроизведение приватных production данных.
Полный auth19 native CI и будущая VM-приёмка здесь не объявляются пройденными:
PostgreSQL проверки выше —21 конкретный сценарий, а не все optional CI suites.

Scope проверяет побайтную неизменность runtime API/SQL/guards, generated DTO,
proxy routes и ARP08 baseline. Права, worker holds, CU и квоты не менялись.
Новых ENV, зависимостей, миграций, маршрутов, polling и автоматических повторов
записи нет. Старые PA07/08/09 browser runners адаптированы к явному закрытию
итога; их синтаксис проверен, поведение удаления покрыто новым runner.

Cloud browser на production получил ChunkLoadError, после одного reload HTTP500
nginx; это сохраняется как ограничение живой проверки, не как исправленный
результат. До приёмки на VM нужны рабочая страница после Ctrl+F5, новый SHA/образ,
проверка конкретного ID и явный итог операции. Защищённое uncertain-задание
требует отдельного recovery; все оставшиеся19 run не объявляются удаляемыми.

ZIP проверяется CRC, побайтным чтением, SHA256 файлов и наложением на чистый
git export a936b7f с inventory --check. Worklog16 не заменяется; append-only
helper проверен на UTF-8/BOM/CRLF, отсутствие final newline и идемпотентность.
