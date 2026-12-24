# PA05 CI fix — поверх acc003c

База: **acc003cf20a08d5e8e1889af79092f3d9450baec**.
Причина/дизайн — design.md, GitHub evidence — scripts/pa05cifix/ci_failure.json.

## Изменения

- Unit PA05 больше не импортирует routers.progress и его scientific graph.
  Четыре лёгких проверки contracts/source probe остаются в unit.
- RawRestoreGuardTests перенесён в integration/test_auth19_pa05_runs.py,
  где уже объявлены полные API dependencies. Тело класса/все assertions
  идентичны исходным (AST parity): реальный отказ 402 до supersede,
  commit_event_batch, SessionStore и Set-Cookie.
- Native load_tests явно включает новый класс; PA05 helper требует ровно
  5 tests / 0 skips. Full AUTH19 native discovery подхватывает его автоматически.
- Новый unit test_auth19_contract_imports.py проверяет полную discovery AUTH19
  в fresh subprocess, где научные пакеты недоступны. Он ловит такую ошибку
  даже в локальном полном Python. Нет package stubs, skip или заглушки guard;
  import fence только моделирует отсутствие необязательных scientific deps.
- Описания local_gates и AUTH00 reviewed source fingerprints обновлены.
  Requirements, CI matrices, apps/packages, migrations и API wire не меняются.

## Проверка

Точный Linux CI minimal install (Python 3.12.16, fresh venv, user site отключён):
RED 86 tests / 1 import error scipy; после исправления GREEN 90 tests / 0 skips.
Scipy/sklearn/statsmodels/torch/tensorflow/matplotlib фактически не установлены.
В полном локальном Python новый import-boundary test тоже проходит.
Native PA05: 5 tests PASS, без skips. Компиляция изменённых Python PASS.
AUTH19/AUTH01/AUTH00 и actual routes — итог в verification.json.

CI acc003c: contracts Ubuntu/Windows упали, native PG16/18 прошли. Новые CI
после поставки агент не запускал; Windows/PG18 повтор локально не заявляется.
UI/renderer builds не повторяются для test-only diff. Production код и
зависимости идентичны базе; образам на VM это исправление не требуется.

## Локальный review и push

ZIP содержит только файлы текущего CI fix. Пути — scripts/pa05cifix/files.txt,
SHA-256 — docs/pa05cifix/MANIFEST.json. Перед распаковкой проверить базу/dirty
changes; не использовать reset/clean для скрытия локальных правок.

```bash
git diff --check &&
git add --pathspec-from-file=scripts/pa05cifix/files.txt &&
python scripts/local_gates.py --only auth19,auth01,auth00 --skip-install
```

Дополнительно — штатные полные local gates по процессу тимлида. Native только
на disposable PostgreSQL с полными API requirements. Dev helper PA05 создаёт
собственный свежий loopback cluster (dev-only pgserver):

```bash
python scripts/pa05/run_local_postgres.py
```

Для точного чистого воспроизведения CI используйте НОВЫЙ venv без
--system-site-packages, установите только scripts/auth19/requirements.txt:

```bash
python -m pip install -r scripts/auth19/requirements.txt
python -m unittest discover -s tests/unit -p 'test_auth19*.py' -v
```

Здесь `python` должен принадлежать этому fresh venv; существующий полный
API venv не доказывает минимальность (новый import-boundary test её отдельно
контролирует). Команды pip/unittest одинаковы для PowerShell/Linux.

После review/gates — commit/push тимлидом, дождаться contracts Linux/Windows
и native PG16/18 на НОВОМ SHA. Агент commit/push не выполнял. VM rebuild,
apply и чтение secrets/.env для test-only исправления не нужны.
