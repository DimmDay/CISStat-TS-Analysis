<!-- PA07-PG-CIFIX-20261228 -->
## PA-07: исправление native PostgreSQL CI (28.12.2026)

GitHub run 52271209051, commit 0569a2afd931e950efff757a4f65f967edf21874:
PostgreSQL 16/18 — 91 тест, одно падение в ARP-01: 41 != 40.
После добавления PA-07 миграции 0041 глобальный pin в
tests/integration/test_arp01_schema_constraints.py остался на 40.

Pin обновлён на 41 с проверкой единственного имени 0041_research_workspaces.sql.
Legacy проверки реальных индексов, trigger и неизменяемости trial/grant/lot
сохранены. Код приложения, SQL, HTTP-контракты и frontend не изменены.
AUTH00 inventory обновлён только по fingerprint исправленного теста.

Результаты повторной проверки и границы приведены в
docs/pa07/pg_cifix/validation.md; протоколы — scripts/pa07/pg_cifix/protocols/.
Поставка — отдельное дополнение к предыдущему PA-07 CIFIX, без перезаписи
операторского worklog16. Commit/push и VM-действия не выполнялись.
Для этого исправления пересборка и миграция на VM не требуются.

