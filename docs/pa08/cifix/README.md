# PA-08 CIFIX — тесты без Git-истории

Дополнение к уже установленной PA-08 поставке.
GitHub: commit ff2d7fd315456cf5ee86662de1289bc26c9d2400,
run https://github.com/DimmDay/CISStat-TS-Analysis/actions/runs/52307464674.

## Причина

AUTH19 contracts на Ubuntu/Windows использует actions/checkout с fetch-depth:1.
Новый PA-08 тест вызывал git show ca0c4c7 для 45 файлов и старой карты.
В CI базового коммита не было: 46 ошибок с одним источником.
Локальная полная история это скрыла. Native PostgreSQL16/18 jobs прошли.

## Исправление и защита

Тест больше не запускает Git или другие процессы для сравнения.
docs/pa08/contracts-baseline.json хранит однажды проверенные значения базы
ca0c4c790151f8715ec39af03272108f5d505083:

- SHA256 канонической карты 692 прежних entries (ID → полный entry);
- SHA256 после CRLF→LF для 4 contract/registry/proxy файлов и 41 SQL;
- происхождение и исходное число API routes.

Сама baseline закреплена отдельным SHA256 в тесте и reviewed_sources AUTH00.
Изменение эталона не маскирует drift. Новые страницы admin/research проверяются
явно; duplicate IDs, неизвестные/удалённые/переклассифицированные entries,
изменение любого из 45 файлов и добавление/удаление миграции дают FAIL.
CRLF поддержан без ослабления byte-проверок остального содержимого.

Не добавлены skip/fallback на отсутствие Git, сетевой fetch либо вычисление
ожиданий по текущим файлам. Workflow остаётся с shallow checkout.
AUTH00 inventory обновлён по reviewed sources, entries/маршруты прежние.
Код приложения, UI, API/DTO/SQL/зависимости и release tools не менялись.

## Установка и проверки

Распаковать ZIP поверх текущей PA-08 поставки. Это отдельный delta, не полный
архив PA-08. Существующий worklog16 сохранить и дополнить:

```powershell
python scripts/pa08/cifix/append_worklog.py
python -m unittest discover -s tests/unit -p "test_auth19*.py" -v
python scripts/local_gates.py --only auth19,admin-resources,pgv-png-overflow,auth06 --skip-install
```

Новая регрессия в обычном AUTH19 проверяет исходную копию без .git,
CRLF и запрещённый subprocess.run. Дополнительно при подготовке поставки
весь AUTH19 выполнен из source export без .git и без Git в PATH.

После review явно подготовить только исправление:

```powershell
git diff --stat
git add --pathspec-from-file=scripts/pa08/cifix/files.txt
python scripts/local_gates.py --only auth00 --skip-install --staging-manifest scripts/pa08/cifix/files.txt
```

Затем обычный полный локальный регламент, ручной commit/push и повтор
GitHub AUTH19 contracts Ubuntu/Windows. После commit AUTH00 проверяют
с --auth00-target head. История не догружается тестами и не требуется им.
Не регенерировать карты/эталон ради PASS; при drift проверять названный source.

Файл paths: scripts/pa08/cifix/files.txt; checksums: PA08-CIFIX-MANIFEST.json.
Результаты: validation.md и scripts/pa08/cifix/protocols/.

## Журнал и VM

Worklog16 дополняется append-only helper, повторный запуск не дублирует запись.
Полный операторский журнал не включён в ZIP для замены.

Для этого test-only исправления rebuild/restart/migration на VM не требуются.
Сам релиз функциональности PA-08 по-прежнему выполняется по ранее выданному
docs/pa08/vm-release.md после зелёного CI. Commit/push, VM-действия и доступ
к секретам агент не выполнял.
