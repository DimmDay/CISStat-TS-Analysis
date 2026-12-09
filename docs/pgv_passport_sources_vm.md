# PGV-SVIS-PASSPORT-SOURCES — установка и приёмка

База поставки: 79c9e95994b6510921133601b4d6a45614c3b42a.

## На локальной машине тимлида

Распаковать task ZIP в корень репозитория. Подготовить INDEX по files.txt
(это делает тимлид, агент не выполняет commit/push):

```powershell
Get-Content scripts/pgv_passport_sources/files.txt -Encoding UTF8 | Where-Object { $_ -and -not $_.StartsWith('#') } | ForEach-Object { git add -- $_ }
python scripts/local_gates.py --only pgv-png,auth01,auth06,auth00,pgv-png-overflow,admin-resources,pgv1314cert --skip-install
```

Полный обычный прогон local_gates остаётся штатным. PostgreSQL-регрессия
включена в pgv-png-postgres (CI PG16/18); новый настоящий P01/Chromium case
входит в прежний pgv-png-overflow-native. Они требуют disposable test DSN;
не направлять тесты в production. Никаких миграций/новых env-переменных нет.

## На VM — только штатный согласованный релиз

После review/gates/commit/push тимлида:

```bash
cd /opt/cisstat/CISStat-TS-Analysis
git pull --ff-only
git rev-parse HEAD
git status --short
```

Нужен чистый checkout опубликованного SHA. Выполнить целиком
`regular_release/08_december_2026.md`, разделы 4–17, с НОВЫМ полным SHA.
Это build трёх образов → capture → IPC → новый A/B → candidate →
SIGKILL/recreate → check → drain → apply --quiesced → live → HTTP/UI.
Базовый build/up API или web не заменяет этот порядок: он теряет UDS overlays.
Новые API и web обязательны: добавлен POST-маршрут, compiled proxy allowlist
и интерфейс. Renderer собирается в том же coherent bundle. БД/holds не сбрасывать.

Начальный штатный Bash-блок (затем продолжать по регламенту):

```bash
export CISSTAT_REPO="$PWD"
export RELEASE_SOURCE_REVISION="$(git rev-parse HEAD)"
export PGV13_STACK_PROJECT='cisstat-stack'
export PGV13_RENDERER_PROJECT='deployment'
pgv13_release() (
  cd "$CISSTAT_REPO" || exit
  env -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
    python3 scripts/pgv13release/release.py "$@" --stack-project "$PGV13_STACK_PROJECT"
)
export PGV13_BUNDLE="/opt/cisstat/releases/passport-sources-$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)"
pgv13_release build --bundle "$PGV13_BUNDLE"
```

Не переходить к apply без всех промежуточных проверок регламента.
Агент не выполнял команды на VM и не извлекал её секреты.

## Пользовательская приёмка после live

1. Ctrl+F5. Новое исследование → карточка демо → остановки «Загрузка» →
   выбор признака/даты → «Рассчитать паспорт на загрузке».
2. Документы → Паспорта свойств: источник этапа «старт» виден; автоматически
   выбран «Один паспорт». Выбрать A4 и «Создать печатное представление».
3. Дождаться ready; скачать PNG или ZIP всех страниц, открыть каждую страницу.
   Это явное действие: capture не создаёт печатную P01 автоматически.
4. Старое исследование с уже рассчитанным паспортом: нажать «Найти сохранённые
   паспорта». Выбрать найденный снимок и создать P01 без повторного расчёта.
   Если исходный artifact отсутствует/повреждён, список не подменяется данными
   активной сессии; отчёт сообщает о недоступном содержимом.
5. Перезайти в Документы, проверить сохранённую P01 и доступ к ранее готовым
   файлам. Повтор восстановления не создаёт дубли; EDA-подтверждение не требуется.

Это приёмка конкретного дефекта, не полная SVIS-16 или PGV13/14 certification.
