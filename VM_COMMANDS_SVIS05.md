# Команды VM — SVIS-05 «Эталонный источник: «Загрузка» и демо Навигатора», база 2d6a940

Поставка: `cisstat-svis05-upload-source-2d6a940.zip` (49 файлов;
итоговый SHA256 печатается pack_zip.py при сборке и публикуется в чате).
Роуты не затронуты (ASGI check_routes PASS: actual 288 = inventory 288,
bindings 292, entries 678, added/missing=[]); новых DDL/миграций нет —
schema apply/check не требуется.

## 1. Применить код (локальная машина тимлида)

Распакуйте ZIP в корень checkout, просмотрите изменения и выполните
локальные гейты. Commit/push выполняет тимлид (агент не коммитит).

```bash
git add --pathspec-from-file=scripts/svis05/files.txt
python scripts/local_gates.py --only svis-upload-source,svis-primitives,svis-temporal,svis-dataset-meta,svis-scenes,svis-contract,auth00 --skip-install
```

Примечание: гейт auth00 (INDEX-parity) проходит ТОЛЬКО после staging
выше — до staging он честно перечисляет дельту задачи
(«Reviewed source differs»), это ожидаемое поведение для несмерженной
поставки, не отказ.

## 2. Пересборка образов на VM (ТРЕБУЕТСЯ для этой поставки)

Изменён runtime api (apps/api: routers/session.py, chart_data.py,
schemas.py, upload_common.py, visual_exports.py, decomposition_data.py)
и web-бандл (packages/ui: TsAnalysisUpload, TimeSeriesLineChart,
DistributionCharts, Decomposition*, FigureFrame, Navigator previews,
scientificUploadSource — входят в standalone/embedded сборки).
Renderer (apps/print-renderer), postgres и TLS-прокси не менялись —
их пересборка не нужна.

После commit/push и CI, из корня checkout на VM:

```bash
set -euo pipefail
git pull --ff-only
docker compose build api web      # api ~5-10 мин; web: npm ci + next build ~3-6 мин
docker compose up -d
docker compose ps                 # все сервисы healthy/running
```

Если в сессии экспортированы переменные окружения — recreate через
`env -u` (урок 2026-11-05: shell-окружение перекрывает .env):

```bash
env -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY docker compose up -d
```

Секреты VM не извлекать; `down -v` не выполнять; старые образы/volumes
не удалять (rollback штатный).

## 3. Проверки после подъёма

```bash
curl -sS https://api.datasetup.ru/health | head -c 200
# экранная приёмка SOURCE-вертикали (SVIS-05):
#  1) «Загрузка» → upload файла: caption «Датасет «...» · источник: файл»,
#     subtitle «Признак: ... · единицы: единицы неизвестны» (без декларации),
#     на остановке «График» — колонтитул платформы §5.4 один раз над формой,
#     период наблюдений в counts-строке;
#  2) «Распределение»: ось X точечного — «Позиция в очищенном ряде»,
#     ось Y гистограммы — «Число наблюдений», KDE — строка
#     «KDE: метод gaussian_kde (scipy) · полоса scott, фактор …»
#     или честная причина («константный столбец» на константном столбце);
#  3) «Считать декомпозицию» → футер «Метод: STL · частота: … · период: …»;
#  4) «Документы»/Навигатор: демо-график с меткой «Демо-данные
#     (синтетический пример)», кнопок «Скачать PNG» в демо нет;
#  5) restore («Продолжить» с Home): caption источника сохраняется.
```

PNG-экспорт остановки «Распределение»: печатные оси scatter теперь
«Позиция в очищенном ряде» × «Значение» (проверить скачанный PNG).

## 4. Что НЕ делать

- Не применять schema-миграции (новых DDL нет).
- Не пересобирать renderer/postgres/TLS-прокси (не менялись).
- Не удалять baseline/старые образы/DB/IPC/science volumes.
- Извлечение секретов VM командами bash — ЗАПРЕЩЕНО (AGENTS.md).
