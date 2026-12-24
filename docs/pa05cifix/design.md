# PA05 CI fix — разделение contract и native тестов

База: acc003cf20a08d5e8e1889af79092f3d9450baec.

Причина: tests/unit/test_auth19_pa05_runs.py импортировал progress ради одной
проверки handler raw restore. Цепочка progress → admin_analytics → node_status
→ pipeline_graph → routers.session → chart_data требует scipy. Контрактные
jobs AUTH19 устанавливают только scripts/auth19/requirements.txt; native jobs
дополнительно устанавливают apps/api/requirements.txt. Поэтому contracts
Linux/Windows красные, PostgreSQL 16/18 зелёные. Полное локальное окружение
скрыло неверное размещение теста.

Решение:

1. Воспроизвести точную CI-команду в fresh venv только с AUTH19 requirements.
2. Добавить проверку discovery в свежем Python-процессе при недоступном научном
   стеке; проверка должна падать и в полном окружении на исходной ошибке.
3. Перенести существующий RawRestoreGuardTests без потери assertions в native
   test_auth19_pa05_runs: он продолжает проверять реальный handler/guard,
   отказ 402 до supersede/commit/session/cookie writes. Не добавлять scientific
   packages в contracts, не skip/заглушать guard и не менять production imports.
4. Явно включить перенесённый класс в native load_tests; fresh helper требует
   5 PA05 cases вместо 4. Existing AUTH19 CI discovery/PG16/18 сохраняется.
5. Проверить clean minimal contracts, import-boundary regression, PA05 native,
   AUTH00 parity/actual routes, AUTH01 и сборочную целостность Python. UI/API
   runtime, зависимости, DDL, routes и wire остаются прежними. ZIP + worklog;
   commit/push — тимлид. Для test-only поправки VM rebuild не требуется.

Риски: потеря test collection при переносе (явный class list + строгий count),
ложный PASS от установленного scipy (fresh venv + fresh child import fence),
Windows encoding/cwd (UTF-8 subprocess, sys.executable, абсолютный repo root).
