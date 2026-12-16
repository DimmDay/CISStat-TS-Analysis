# Поставка: точечная правка демо-датасетов (единицы осей X/Y + остановка «График» на demo_finance_ohlcv)

База exact `1b5d989c1…` (main, последний коммит «SVIS - PNG of the active tab
of all stops of the Exploration EDA», 15.12.2026). Изменения в рабочем дереве
поверх чистой базы; commit/push и refs не тронуты (только явный `git add`
перечня поставки для AUTH-00 INDEX-паритета).

## Состав

ZIP: только changed/new этой задачи (см. `scripts/demo_units/files.txt`), пути
от корня репозитория, полный `worklog/worklog15.md`, протокол
`scripts/demo_units/protocols/gates.txt`.

Два изменения, оба витринные, без новых URL/DTO/SQL/guards:

1. **Единицы осей X/Y всех четырёх демо-датасетов** — декларации
   `columnDescriptions` в `packages/ui/lib/demoDatasets.ts`, штатная
   перегенерация `apps/api/data/demo_catalog.json`
   (`node scripts/svis11_1/demo_catalog.cjs`; sha256/байты CSV и фикстур
   не менялись — только `columns`). Единицы — доверенный слой SVIS-02
   (authority=demo_catalog): ось X — календарный шаг (день/месяц/торговый
   день, UTC), ось Y — значения (`руб.`, `МВт·ч`, `усл. ден. ед.`, `шт.`,
   `усл. ед.`). Регион панели (energy) — ось сущностей, единиц не имеет
   и не декларируется. Единицы не выводятся из значений.

2. **Остановка «График» строит ряд отображаемого признака** —
   `packages/ui/components/TsAnalysisUpload.tsx`: `displayedFeature =
   selectedFeature ?? suggestedColumn ?? numericCols[0]` (зеркало значения
   селектора) стало основой запроса ряда, requestKey, декомпозиции (вторая
   секция той же остановки), заголовка/subtitle и disabled-гейта экспорта.
   Корень дефекта: у demo_finance_ohlcv.csv ПЯТЬ числовых кандидатов — по
   ПРОГР-25-A честная нефиксация (target_column=null), селектор показывает
   рекомендацию `open` (ПРОГР-25-B), а фетч шёл только по
   зафиксированному признаку → «Нет данных для построения графика» при
   видимом «Исследуемый признак: open». У остальных трёх демо одна числовая
   — авто-фиксация маскировала дефект. Чтения GET-only, фиксация — только
   явный выбор (ПРОГР-25-B не нарушена); добавлена честная пометка
   `suggested-feature-hint` («Признак не зафиксирован: … — рекомендация
   платформы»). Остановка «Распределение» не тронута (вне объёма задачи).

## Review / роуты

AUTH-00: все 687 entries / counts / policies / baseline / scope прежние
(API 293), дрейф до штатного `inventory.py --write` — только
source_fingerprints ровно 4 изменённых reviewed-источников
(apps/api/data/demo_catalog.json, packages/ui/components/TsAnalysisUpload.tsx,
packages/ui/lib/demoDatasets.ts, tests/api/test_svis11_1_source_acceptance.py).
**РОУТЫ НЕ ЗАТРОНУТЫ.** scripts/local_gates.py не менялся (состав шагов
GATES прежний — новые тесты уже входят в списки svis-sheet и
svis-upload-source); scripts/local_gates.md дополнен разделом задачи.

После наложения ZIP проверить diff, затем:

```bash
git add -f --pathspec-from-file=scripts/demo_units/files.txt
env -u DATABASE_URL python scripts/local_gates.py --only svis-sheet,svis-upload-source,svis-dataset-meta,svis-temporal,auth00 --skip-install
```

`env -u DATABASE_URL` — артефакт песочницы (`file:`-DSN), на VM/CI не нужен.
`--auth00-target index` действует по умолчанию; после commit тимлида —
`--auth00-target head`. Перед push — полный default и обязательные CI нового
SHA. Локальные отчёты не являются VM/Windows-сертификатом.

## Приёмка изменения на datasetup.ru (после rebuild API+web)

Ctrl+F5 на вкладке «Загрузка»:

1. Карточка «Котировки инструмента (OHLCV)» → остановка «График»: ряд
   `open` построен автоматически (было «Нет данных…»), под селектором
   пометка «Признак не зафиксирован: «open» — рекомендация платформы…».
2. Заголовок формы «Ряд признака «Цена открытия»», subtitle с единицами
   «усл. ден. ед.»; caption «Датасет «demo_finance_ohlcv.csv» · источник:
   демо».
3. Явный выбор `close` в селекторе: ряд переключается, пометка исчезает;
   экспорт PNG привязан к показанному ряду.
4. Остальные три демо — без изменений поведения: график строится по
   авто-фиксированному признаку, пометка «Выбрано автоматически — можно
   изменить» сохраняется.
5. Единицы на остановках: «Распределение»/декомпозиция — units/display_name
   из каталога; на графиках ось Y подписана с единицами, ось X — «Время
   (UTC)» (константа SVIS-05, шаг дискретизации декларирован в каталоге).
