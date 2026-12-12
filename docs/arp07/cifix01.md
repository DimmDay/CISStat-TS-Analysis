# ARP-07 CIFIX01 — unittest fixture без pytest-зависимости

База поставки: `d1d01702eda67df6741628b4e8b1cb4e6b6e6af9`.
Причина: новый unittest-корпус импортировал `package` из
`scripts/pgv14/test_page_sets.py`, который импортирует pytest и чужие pytest
fixtures. Локальный dev environment с pytest маскировал отсутствующий dependency
в GitHub `admin_resources.yml` PostgreSQL16/18 job. По переданным тимлидом
выводам91 тест завершился одной ошибкой импорта в обоих jobs.

Проектирование до исправления: отделить одноцелевой V01 protocol fixture от
pytest-test modules. Новый `scripts/arp07/page_set_fixture.py` использует
stdlib и существующий API print schema; не меняет production validators,
workflow/dependencies, admission, test denominator или PGV certification.
Native HTTP server вызывает эту функцию; готовый package остаётся проверяемым
production page-set validator и настоящим worker/download сценарием.

TDD: новый unit запускает fresh Python subprocess, где imports pytest/_pytest
и прежних чужих fixture suites запрещены. Он должен поднять loopback HTTP,
создать/проверить V01 page set трёх профилей, проверить PNG/hash/frozen input
и отвергнуть foreign result_ref. С исходным импортом — тот же RED
ModuleNotFoundError; после выделения fixture — GREEN. Весь native91 runner
дополнительно запускается с такой же блокировкой pytest imports. Проверка
блокирует импорт в dev environment, не выдаётся за свежую pip-установку.

Риски: смена fixture bytes/manifest/source binding, скрытый пропуск PNG stage,
новая сторонняя dependency. Контроль — настоящий page-set validator, три
геометрии/300ppi и прежние native worker ready/download asserts. Не выключать
тест и не принимать skips. Старые pytest suites не переписываются.

После ZIP overlay:

```powershell
git add --pathspec-from-file=scripts/arp07/cifix01/files.txt
python scripts/local_gates.py --only admin-resources,auth00 --skip-install
```

На disposable PostgreSQL отдельно:

```powershell
python scripts/local_gates.py --only admin-resources-postgres --skip-install
```

CI PG16/18 повторяется после commit/push тимлида. Роуты/DTO/proxy/runtime/DDL
не меняются; AUTH00 reviewed fingerprints обновляются после review. Пересборка
и переключение VM образов не нужны. Commit/push агентом не выполняются.
