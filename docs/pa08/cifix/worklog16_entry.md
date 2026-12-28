<!-- PA08-CIFIX-HISTORYLESS-20261228 -->
## PA-08 CIFIX: shallow checkout AUTH19 (28.12.2026)

GitHub ff2d7fd315456cf5ee86662de1289bc26c9d2400, run 52307464674:
contracts Ubuntu/Windows упали с 46 ошибками; native PostgreSQL16/18 прошли.
Причина — новые тесты выполняли git show ca0c4c7, недоступный при fetch-depth:1.

Вместо runtime Git lookup добавлена reviewed baseline исходной базы:
692 прежних inventory entries и 45 файлов (4 contract/registry/proxy + 41 SQL).
Тест проверяет её integrity pin и текущие хэши с прежней нормализацией CRLF→LF.
Нет skip/fallback/fetch или вычисления ожидаемых значений по текущим файлам.

Добавлены отрицательные проверки route drift, duplicate IDs, каждого
зафиксированного файла, добавления/удаления миграции и подмены baseline.
Положительная регрессия работает без .git/Git и на CRLF-копии.
Весь AUTH19 — 115 PASS в рабочей и исходной копии без Git; дополнительные
проверки/протоколы — docs/pa08/cifix/validation.md и scripts/pa08/cifix/protocols/.

AUTH00 fingerprints обновлены; entries/API/DTO/SQL/UI и runtime PA-08 неизменны.
Журнал сохранён append-only. Исправление test-only, новых VM-команд не требует.
Коммит, push и действия на VM не выполнялись.
