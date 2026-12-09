# Научные визуализации и паспорта: архитектура PNG-экспорта

**Редакция 1.0. Дата проектирования: 27 октября 2026 года, Москва.** Проверенная при проектировании база: `2f16f71558e1197da8b2253cd04e34830f2066e0`. **Статус: проект; runtime не реализован этой поставкой.** Родительский контракт — `spec_documentation_logging.md`, особенно §7, §9–12, §15–20.

**Примечание повторной выдачи:** файл восстановлен по содержанию этого диалога после утраты прежнего временного файла. Это повторная документная поставка, не новая синхронизация или сертификация кода. Ниже сохранены архитектурные решения, 18 задач и 24 приёмочных сценария. Исходный ZIP с историческими worklog/протоколами не восстановлен побайтно; новый архив содержит спецификацию и пояснение состава.

## 1. Требования и граница

**Путь A:** аналитик на любой остановке с реальной научной визуализацией выбирает «Скачать PNG», получает светлое печатное представление с заголовком, датами, осями и единицами, легендой, пояснениями и идентификаторами источника. Включаются графики, тепловые карты, научные матрицы и диаграммы, уже отображаемые таблицами HTML. Предварительное создание итогового отчёта не требуется.

**Путь B:** в «Документах исследования» аналитик восстанавливает сохранённые паспорта свойств ряда и их сравнение, выбирает исторические версии, просматривает печатный макет и скачивает PNG либо комплект PNG в ZIP. Путь работает без активного DataFrame и без живой исследовательской cookie-сессии, если сохранены durable-источники и действует объектный доступ.

**PNG-only:** новые пользовательские экспорты изображений — PNG. SVG как скачиваемый формат не проектируется; внутренний SVG Recharts допустим. PDF/CSV/JSON/MD действующих документов не удаляются. Старые SVG rendition/ссылки сохраняют прежнюю политику чтения, но не предлагаются как новый scientific export. ZIP — контейнер PNG и метаданных.

Декоративные волны, иконки, иллюстрации навигации, placeholder/soon и интерфейсы без научных данных исключаются. Реальные научные preview Навигатора входят в охват; статическое демо маркируется и не становится результатом исследования. Новые научные алгоритмы, полноценное совместное редактирование и новый сервис идентификации не входят в задачу.

## 2. Состояние исходников при проектировании

Fetch, HEAD и AGENTS.md проверены в первоначальном исследовании, включая GitHub-read точного ref. Разница с fe790c5 касалась document_renditions, Dockerfile/requirements, startup/health и тестов PDF dependency/environment; новых научных PNG-путей она не добавляла. Production deployment и browser-E2E этой спецификацией не сертифицированы.

| Исходник | Установленный факт и точка расширения |
|---|---|
| packages/ui/components/ForecastExportMenu.tsx | PNG из первого SVG контейнера; отдельный forecast path, не универсальный export |
| packages/ui/components/DistributionCharts.tsx | Scatter/histogram/KDE — три самостоятельных изображения и опциональный лист распределения |
| packages/ui/components/EdaIhOverview.tsx | IH «Условная карта» — HTML table; SVG-only сериализация не подходит |
| packages/ui/components/ExpandableChartPanel.tsx | Раскрытие панели, не print renderer; визуализации существуют и вне этой обёртки |
| packages/ui/components/DatasetPassportPanel.tsx | Четыре точки; при открытии загружается status, а не полное историческое содержимое; сравнение HTML |
| packages/ui/components/DocumentationWorkspace.tsx | Каталог D01–D12, общий селектор без PNG/SVG; необходимы новые типы представлений и picker источников |
| packages/ui/components/TasksCauses.tsx | Реально вычисленная XAI-визуализация входит в покрытие |
| packages/ui/components/BacktestOofChart.tsx | Modeling OOF требует явных result refs/folds и сопоставимости |
| packages/ui/components/ForecastChart.tsx | Origin/horizon/intervals и историческое окно должны попасть в подпись |
| packages/ui/lib/chartVars.ts | Уже есть светлая палитра; расширить общим print contract |
| apps/api/routers/session.py | Capture/compare паспортов зависят от текущей session; новый reader не вызывает capture |
| apps/api/session_store.py | Snapshot history и modeling_entry checkpoint; TTL не архив |
| app/core/passport.py | _compare_ts_props — общая семантика сравнения без пересчёта паспорта из ряда |
| apps/api/artifact_promotion.py | Паспорт переносится в durable payload; modeling_entry может ссылаться на предыдущий stage snapshot |
| apps/api/promotion_integration.py | Единая producer→artifact интеграция; расширять её |
| apps/api/artifact_store.py | Нужны versioned kinds/schema научных render inputs и checkpoint |
| apps/api/report_snapshot.py | Frozen document basis; D01–D12 не переименовывать |
| apps/api/snapshot_builder.py | D02 не полный паспортный комплект; D05 не полный каталог EDA chart bytes |
| apps/api/document_renditions.py | build_chart_spec рисует «Утверждения по секциям документа», а не научный график |
| apps/api/document_jobs.py | Jobs, cancel/CAS, staged bytes→ready; переиспользовать |
| apps/api/document_render_worker.py | Python worker документов; нового browser renderer ещё нет |
| apps/api/identity.py | SubjectRef, authorize_run_access, uniform 404 и legacy policy сохраняются |
| apps/api/Dockerfile | Python runtime и PDF/PNG fonts не обеспечивают Chromium/Node renderer |

Одного passport payload недостаточно для восстановления точного EDA handoff. Нужен durable **passport_checkpoint**: факт подтверждения, snapshot_id, previous_snapshot_id, source_stage, created_snapshot, confirmed_at и точный набор версий траектории. Время промоушена нельзя подставлять вместо времени подтверждения; повторное подтверждение не является новым физическим паспортом.

## 3. Инварианты

1. Export/render/read не запускают научный расчёт, capture или preprocessing и не меняют scientific ledger. Document/render jobs, pins и delivery audit — отдельные допустимые записи документного слоя.
2. Renderer получает frozen typed payload и закреплённые result refs. Источником не служат текущий DOM аналитика, cookie-relative GET с расчётами или произвольный HTML клиента.
3. На страницах видимы тип представления, target/entity, контекст и версия данных, время результата/фиксации, версия документа. Stale относительно текущих данных не уничтожает историческую действительность.
4. Всегда light-print: непрозрачный белый фон, читаемые текст/цвета/научные признаки независимо от экранной темы.
5. Metadata/preview/job/content/ZIP проходят одну object authorization. ID/hash/подписанная ссылка не заменяют право доступа. Raw данные не вкладываются автоматически.
6. Отсутствие, усечение, агрегация, panel и reused checkpoint маркируются; неполнота не подменяется нулями.
7. «Все визуализации» подтверждается полным инвентарём render sites, а не числом файлов Recharts/ExpandableChartPanel.

## 4. Общая архитектура

Логический микросервис «Документы» остаётся внутри текущего API. Добавляются registry научных представлений, durable print inputs и изолированный PNG renderer worker. Lifecycle/jobs/download/audit не дублируются.

```mermaid
flowchart TD
  Results["Закреплённые научные результаты"] --> Input["VisualResult / паспорта / checkpoint"]
  Input --> Freeze["Print snapshot + source manifest"]
  UI["Остановка или Документы исследования"] --> Gate["Object access и выбор версии"]
  Gate --> Freeze
  Freeze --> Job["Document job: PNG / комплект"]
  Job --> Print["Изолированный print renderer"]
  Print --> Store["Staging → verified bytes → rendition"]
  Store --> Delivery["Preview и защищённое скачивание"]
```

Проектируемые модули:

- `apps/api/visual_exports.py` — orchestration/registry adapter;
- `apps/api/passport_documents.py` — durable reader/trajectory resolver;
- `packages/ui/print/` — общие pure renderers/print layout;
- `apps/print-renderer/` — Node/Playwright worker adapter;
- adapters результатов — рядом с действующими producer modules.

Эти пути — проектные, не заявление об их реализации. Python jobs остаются authority. Новый worker получает разрешённую PNG job через service interface/lease; только backend завершает staged object/CAS→ready. Для v1 рекомендуется отдельный print-renderer container с фиксированным build/readiness и ресурсными ограничениями, а не установка Chromium в scientific API image. Альтернативный локальный subprocess допустим лишь при сохранении тех же isolation/kill/lease гарантий.

### 4.1 Browser renderer

Общий print bundle рендерит Recharts/SVG, HTML IH, матрицы, паспорта и сравнения. Playwright снимает специально построенную print page, а не текущий экран пользователя. Fetch/state/animation отделяются от pure presentation, чтобы screen и print переиспользовали научную геометрию без второй реализации на Python.

Фиксируются Chromium/Playwright, шрифты, locale/timezone, device scale, renderer_version. Ожидание fonts.ready и явного render-ready после layout обязательно. Анимации, hover/tooltips, «сейчас», transitions и случайные IDs выключены. Timeout не является признаком готовности. Публичный Next route с cookie аналитика не используется как источник renderer.

Worker не получает пользовательские credentials, исходящую сеть, произвольный filesystem и user JS. Только локальные bundled templates/assets и typed escaped JSON. Non-root/sandbox, лимиты процессов/памяти, закрытый renderer interface. Первичные источники выбора технологии: https://playwright.dev/docs/screenshots и https://playwright.dev/docs/docker . Новая browser dependency не считается установленной из-за ранее исправленного PDF deployment.

### 4.1.1 Версионированный shared print presenter (SVIS-10)

Для новых снимков ветки `pgv.print_presenter/2` Python строит wire
`pgv.render_payload/2` с точным `sections[].spec` и frozen shared models.
Renderer сверяет их с snapshot до SSR. Общие source components получают
фиксированные печатные dimensions; screen SVG других семейств остаётся
passthrough с сохранённым viewport, без перестройки научной геометрии.
У исторического v1 сохраняются прежний wire и отсутствие нового notice.

Platform notice `platform_notice/1` замораживается с точным каноническим
текстом и версией identity. Он выводится отдельным элементом рамки на
каждой физической странице V01/P01/P02, включая headerMode=none; его
высота резервируется измеряемой пагинацией. Table IDs, NA и declared
heatmap domain/center/palette не заменяются статическими заголовками
или observed extrema. Реализация/границы: [SVIS-10 ADR](docs/svis10_shared_print_adr.md).

Это дополнение допускает новый presenter после успешного SSR/Chromium
spike; оно не объявляет миграцию всех SOURCE-семейств и не меняет default
профиль. Малый figure-landscape с полными новыми метаданными может дать
честный 413; публичное включение следует совместить с композицией SVIS-11.
Старые frozen bytes и финансовые/ACL/sandbox инварианты не изменяются.

## 5. Инвентарь всех остановок

PGV-00 создаёт machine-readable registry: view_id, module_id, stop_id, render_site, renderer_kind, source_adapter, required refs, view params, applicability, caption schema, export status и tests. Один reusable chart может иметь несколько sites; регистрация файла не означает покрытия всех мест.

| Область | Обязательный охват | Особенности |
|---|---|---|
| Загрузка/реальные preview Навигатора | Ряд, scatter, histogram, KDE, реальные научные схемы/матрицы структуры, distribution sheet | Target, sampling, пропуски/частоты; отдельные графики и лист |
| Валидация | Все реальные charts/heatmaps data types, regularity, uniqueness, range, inclusion, text quality, consistency, referential, sufficiency | Counts/rates/знаменатели, различать проверку и preview коррекции |
| Предобработка | Missing, outliers, regularity, smoothing, scaling, variance, stationarity, spectral, decomposition, feature engineering | Before/after, preview/applied, метод/параметры, входная/выходная версия |
| EDA | Descriptive, distribution, stationarity, seasonality, correlation, structural breaks, IH, feature selection, validation strategy, model matrix | Каждый selectable subview, HTML-карты, лаги/тесты/ограничения |
| Моделирование | Реальные workflow/traceability научные виды, OOF, backtest comparisons, diagnostics, tuning, panel | Model/card/execution/folds/cohort, uncertainty; не controls/spinner |
| Прогнозирование | Все реальные single/panel forecast charts, intervals, comparisons | Frozen origin/as-of, alpha/метод, inverse transform, horizon/entity |
| Задачи | XAI «Причины» и другие обнаруженные реальные sites | not_computed остаётся unavailable; будущие методы не фабрикуются |
| Паспорта | start/validation/exit/modeling_entry, отдельно panel_entry, таблицы/сравнение | Version picker и печатные страницы без обрезки |

JSX render branches, stop/method registry и динамические panel/entity переключения обходятся явно. Поиск recharts/svg/canvas/HTML table/CSS heatmap — вспомогательный oracle. Decoration exclusions имеют причины. Unknown/unmapped scientific site блокирует CERT и остаётся в denominator coverage.

## 6. Данные и метаданные визуализаций

**VisualResult/1** — immutable artifact с нормализованными данными уже вычисленного результата: series/tables/matrix/ordering, units/null reasons, selections, parameters, sampling/aggregation, uncertainty, warnings, execution/result ref и digest. Не только PNG/screen SVG. Новый kind `visual_result` расширяет schema/migrations/pins/tests.

Producer adapter фиксирует print input при фиксации результата либо первом explicit export ещё доступного проверенного результата. Для lazy GET результат переносится из фактического response в durable слой идемпотентно; renderer не вызывает GET для повторной науки. Клиент передаёт ref и allowlisted display selection, а не authoritative series/caption. Response содержит result_ref/context/version token. CAS freeze проверяет соответствие изображённой версии; при изменении данных — 409 context_changed с выбором обновления или сохранённой версии.

**VisualPrintSnapshot/1** содержит:

- run_id, tenant/ownership ref, context_id, data_revision, data artifact id и source_hash; для БД hash извлечённого результата вместо выдуманного source-file hash;
- view_id, result/artifact ref/version/hash, stop/module, target/date/entity, before/after input/output revisions;
- computed_at/captured_at/checkpoint confirmed_at при наличии; render_requested_at отдельно; timezone/locale;
- title/subtitle, axes names/units/scales/limits, legend/category ordering/series styles, heatmap scale/domain;
- method/parameters, time window/scope, counts/denominators, sampling/point cap/truncation, interval/test semantics, annotation revision;
- print profile, renderer/font/theme/schema versions, pinned dependencies и policy чувствительных полей.

У таблицы/схемы axes_applicability=not_applicable: нужны row/column headings, единицы и легенда обозначений/цвета. Не выдумывать единицы и timestamps. Analyst annotation — отдельный versioned текст, не silent edit canonical result.

### 6.1 Научный контракт представления pgv.scientific_presentation/1 (SVIS-01)

SVIS-01 (`upgrade_science_visual.md` §5.1/§5.4/§6, ADR `docs/svis01_contract_adr.md`)
фиксирует версионированный контракт научного представления — развитие
VisualResult/1 и VisualPrintSnapshot/1, а не параллельная система результатов:

- источники истины: TS `packages/ui/print/scientificPresentation.ts` (типы,
  закрытые наборы, 34 кода `SP_V001…SP_V034`, валидатор, legacy-readers),
  JSON twin `config/scientific_presentation.json` (генератор
  `scripts/svis01/export_contract.ts`), Python-зеркало
  `apps/api/scientific_presentation.py`;
- паритет держится общим корпусом фикстур `tests/fixtures/scientific_presentation`
  (manifest `expected.json`), прогоняемым одинаково Jest- и unittest-корпусами,
  default gate `svis-contract`;
- обязательность: kind-секции (chart→series/axes/legend с причиной пустой
  легенды, table→колонки с column-IDs и знаменателями, heatmap→домен/центр/
  палитра/NA-политика/размерности, cards→карточки), XOR «значение/причина»
  для единиц/времени/identity, лестница counts без возрастания, canonical IDs,
  панель требует entity-факты, `monotone`-интерполяция требует пояснения;
- колонтитул платформы §5.4 закреплён как обязательное поле
  `platform_notice{version:"platform_notice/1", text}` с посимвольной сверкой;
- malformed/противоречивые единицы, подписи, количества и шкалы отвергаются;
  legacy v1 читается явно (mapped/unresolved) без фабрикации значений и без
  колонтитула задним числом.

Runtime v1, wire-форматы, маршруты и DDL этим контрактом не меняются;
интеграция presenters и перевод producers — SVIS-04/09/10. Требования §4.1/§7
о переиспользовании screen/print геометрии сохраняются: контракт описывает
научное содержание представления, перенос в общий печатный presenter остаётся
задачей SVIS-10.

### 6.2 Инвентарь научных сцен и корпус приёмки pgv.scientific_scene_inventory/1 (SVIS-00)

SVIS-00 (`upgrade_science_visual.md` §6/§8, ADR `docs/svis00_scenes_adr.md`)
строит полный знаменатель приёмки SOURCE/FREEZE/PRINT для всего контура:

- источники истины: TS `packages/ui/lib/scientificScenes.ts` (самодостаточный
  модуль; действующий реестр `pgv.visual_registry/1` передаётся параметром),
  JSON twin `config/scientific_scenes.json` (генератор
  `scripts/svis00/export_inventory.ts`), Python-зеркало
  `apps/api/scientific_scenes.py` (чистый stdlib);
- знаменатель: 92 сайта реестра покрыты сценами 1:1 (scene_id = view_id) плюс
  подвид `upload.overview.preview#full` («Весь датасет»); 16 mixed-сайтов
  перечисляют все 86 секций с kind/title; переключаемые состояния зафиксированы
  state-осями (ACF/PACF/table, decomposition-компоненты, expanded ×30
  ExpandableChartPanel, панельные секции/entities);
- статусы: у каждой сцены и каждой строки паспортной матрицы —
  SOURCE/FREEZE/PRINT ∈ {pending, accepted, not_applicable} с честными
  причинами. Демо-сцены Навигатора: FREEZE/PRINT not_applicable (демо-экспорт
  запрещён до отдельного решения). Паспортные сайты: V01-freeze не применяется
  (durable-слой снимков/checkpoints), печать — через паспортную вертикаль
  SVIS-16. Экспортируемые 68 видов V01 — все ступени pending;
- каталог §8: 23 сценария sc01…sc23 с явным покрытием
  (corpus/scene/passport_matrix/future_task); каждый сценарий обязан иметь
  хотя бы одну ссылку покрытия;
- корпус приёмки: 14 именованных синтетических датасетов с честными
  источниками (existing_generator / existing_fixture / recipe);
- паспортная матрица §5.5: 18 строк «объект/стадия/confirmation → rs-ref →
  P01/P02 → профиль/ревизия → PNG/ZIP/JSON», включая reused/unchanged tri-state,
  partial gaps, metadata после reload (F21), выбор профиля и D02≠P01;
- знаменатель закрытия: `sceneClosureStatus` — pending любой ступени у любой
  записи (93 сцены + 18 строк = 111) блокирует полное закрытие (SVIS-CERT);
- паритет: общий корпус мутаций `tests/fixtures/scientific_scenes`
  (26 фикстур + manifest `expected.json`) отвергается обоими рантаймами
  одними кодами SC_V001…SC_V026; default gate `svis-scenes`
  (`.github/workflows/svis_scenes.yml`).

Registry coverage (PGV-00/PGV-16) остаётся гейтом классификации маунтов и не
выдаётся за проверку научного качества. Runtime v1, wire-форматы, маршруты и
DDL этим инвентарём не меняются; новые HTTP-маршруты не вводятся.

### 6.3 Происхождение датасета, единицы и lifecycle метаданных pgv.scientific_dataset_meta/1 (SVIS-02)

SVIS-02 (`upgrade_science_visual.md` §5.1/§6, ADR `docs/svis02_dataset_meta_adr.md`)
строит доверенный метаданные-слой между источниками фактов и потребителями
(producers SVIS-05+, presenters SVIS-04/10); результат — метаданные доступны
при построении источника, после F5/restore и в frozen результате:

- происхождение: `DatasetInfo.source_kind` ("file"/"db"/"demo"/"" — честное
  legacy-неизвестно) и `source_description` заполняются в точках регистрации
  (`upload_common` file/db, `routers/session.py` demo, restore — из меты
  файлового слоя `resolve_restore_source_kind`); имя файла не подменяет
  экономический/организационный первоисточник; синтетика — платформенный
  факт (demo → true, file/db → `not_declared`);
- безопасность: описания источников проходят SP_V023-паритет плюс
  SVIS-02-расширение (SQL/credentials) — DSN/SQL/локальные пути не попадают
  в export; нарушающее описание останавливает сборку блока;
- единицы и display names: `session.column_metadata` — ручной persisted
  workflow с authority=analyst, монотонной версией и CAS по
  `expected_version` (`ColumnMetadataConflict`); единицы не выводятся из
  значений колонок; неизвестное маркируется закрытыми токенами SVIS-01;
  слой персистируется (урок F1) и сбрасывается `set_dataset` (новый датасет
  = новая вселенная метаданных);
- блок `dataset` контракта SVIS-01: `build_dataset_block(session)` строит
  XOR-поля с честными причинами (`legacy_unknown`, `not_declared`,
  `unspecified`) и отклоняется при небезопасном описании;
- provenance предобработки: реестр происхождения колонок (PROGR-24)
  дополнен аддитивными `source_columns`/`method`/`units_after`; правило
  «история не наследует безусловно свойства текущего датасета» — единицы
  после преобразования только явная декларация операции
  (`record_derived_units_after`), отсутствующая — честное `not_declared`;
- dataset identity: `dataset_identity_block` — канонический снимок
  {dataset_id, name, source_kind, fingerprint, data_revision,
  data_digest}; снимок момента ответа (`SavedVisualResponse.
  dataset_identity`) переносится в refs durable-артефакта
  (`dataset_fingerprint`/`dataset_source_kind`) при freeze — DoD
  «совпадение dataset identity через source→freeze→print»; payload
  VisualResult/1 не расширяется (wire v1 заморожен SVIS-01), идемпотентность
  и §8 «старые артефакты не переписываются» сохранены;
- паритет: общий корпус `tests/fixtures/scientific_dataset_meta`
  (4 валидных сценария file/db/demo/legacy + 4 мутации с кодами
  SP_V023/SP_V024/SP_V025/SP_V034) прогоняется Python-зеркалом
  (`apps/api/scientific_dataset_meta.py`, `tests/unit/
  test_svis02_dataset_meta.py`) и TS-каноном SVIS-01
  (`packages/ui/lib/scientificDatasetMeta.test.ts`); default gate
  `svis-dataset-meta` (`.github/workflows/svis_dataset_meta.yml`).

Сессия — аддитивные поля с дефолтами (старые Redis/JSON-документы читаются);
HTTP-схемы не меняются (`DatasetSummaryOut` сериализует явный список полей).
DDL не требуется (сессия и refs schemaless для аддитивных ключей), новые
HTTP-маршруты не вводятся; UI-поверхность ручного описания — SVIS-05,
перенос producers на научное представление — SVIS-04/09/10.

### 6.4 Правильная временная геометрия, пропуски и панель (SVIS-03)

Линейный график признака (`GET /v1/session/dataset/timeseries`, остановка
«График») получает честную временную геометрию (§6 SVIS-03, пробы A/B §4).
Числовая временная ось: каждая точка несёт `t` (epoch-миллисекунды UTC)
при прежнем ISO `x`; date-only/годовые метки интерпретируются как UTC —
никакого сдвига из-за таймзоны браузера/машины; экранный рендер обязан
строить `XAxis type="number"` по `t` (категориальная ось Recharts рисовала
неравные интервалы равными). Единицы времени маркируются честно
(`time_kind`: year_only/date_only/datetime/tz_aware/unknown — по
фактическому паттерну валидных дат, без фабрикации).

Лестница наблюдений не скрывает отброшенные строки (проба A): `input_count`
(исходные строки) → `valid_count` (валидные пары) → `displayed_count`
(точки ответа); причины исключений раздельны и сходятся —
`excluded_bad_date` (дата не парсится), `excluded_missing_value` (значение
null/NaN), `excluded_non_finite_value` (±inf). Разрывы — отдельный факт,
не точки: правило ЯВНО («интервал > 1.5 × медианный интервал», сообщается
`gap_rule`/`median_interval_days`); `points` содержат ТОЛЬКО подлинные
наблюдения — служебные null-маркеры живут в отрисовке (`connectNulls=false`),
frozen-слой получает чистые данные. При < 2 интервалов разрывы не
объявляются (честное отсутствие утверждения); при дублях дат разрывы не
объявляются тоже (частота панельных данных не подтверждена без
entity-семантики).

Дубли дат и панельные данные (проба B): `duplicate_date_count` /
`duplicate_row_count` и честный `render_mode` — `line` при уникальных
датах, `scatter` при дублях: точки рисуются БЕЗ соединения, среднее не
вычисляется, разные сущности не соединяются; выбор записи/подтверждённая
агрегация — отдельные подтверждённые решения последующих задач (SVIS-05/08).
LTTB при сэмплинге сохраняет границы gap (последняя точка до разрыва и
первая после — разрыв не «зарастает»), глобальные экстремумы, IQR-выбросы
и первую/последнюю точки ряда; `lttb_kept_count`/`forced_extra_count`
сообщаются фактически. Сортировка стабильная (mergesort) —
детерминированный порядок строк одной даты; `was_resorted` сохраняет
семантику. Старые научные kernels не переписываются (presentation-слой
chart_data); HTTP-роуты не менялись (actual 288 = inventory 288, bindings
292, entries 678, added/missing=[]), ответ аддитивен.

### 6.5 Общие экранные primitives для научных представлений (SVIS-04)

Экранная основа семейств SVIS — чистый presenter-слой
`pgv.scientific_presenters/1` (`packages/ui/lib/scientificPresenters.ts`,
ADR `docs/svis04_presenters_adr.md`) и компоненты
`packages/ui/components/scientific/` (FigureFrame/FigureSection,
ScientificChart, ScientificTable, ScientificHeatmap, ScientificCards),
применяемые к графику/таблице/матрице/карточкам БЕЗ view-specific if-ов:
поведение определяется view-моделью из секций контракта
`pgv.scientific_presentation/1` + данных producer'а (значения передаются
отдельными аргументами — identity у producers, SVIS-02/09).

Единство оформления: колонтитул `platform_notice/1` выводится
FigureFrame ДОСЛОВНО из канона SVIS-01 над каждым самостоятельным
научным представлением; составная форма получает один общий блок —
FigureSection (секции/subplot/ряды) его не дублирует (§5.4). Один набор
серий/цветов/штрихов/маркеров для compact/expanded/print: hex ТОЛЬКО из
светлой карты chartVars (паритет printTheme гвардится тестами), ролевые
штрихи actual/forecast/bounds/anomaly; детерминированные UTC-инстанты и
ru-числа без зависимости от таймзоны машины (паритет
printLayout.formatNumberRu/describeSampling общим корпусом). Смысл виден
БЕЗ наведения: постоянные оси с единицами, легенда из реальных серий
(пустых легенд нет), caption/coverage (лестница counts с раздельными
причинами)/warnings; Tooltip — дополнительный слой. Доступность: фокус
с клавиатуры, aria-имя, текстовая альтернатива (sr-only) со значениями
и честными недоборами.

Таблицы: column-ID/порядок/заголовки с единицами/precision/NA; числовые
значения сохраняются отдельно от formatted text (`data-value` + текст);
row identity — `th scope="row"`; NA — честная причина, не ноль и не
пустая ячейка. Теплокарты: фиксированный meaningful domain из контракта,
вне диапазона — честный зажим со счётчиком; diverging требует center —
середина не фабрикуется; sequential/diverging/categorical палитры из той
же светлой карты; NA — отдельный цвет и штриховой паттерн
(null_policy=distinct) либо ячейка не рисуется (absent) — отсутствие ≠
ноль; легенда continuous (min/центр/max) или discrete (цвет+подпись).
Карточки: value_kind/precision/честные единицы и отсутствие значения.

Границы: модули НЕ экспортируются barrel'ом `packages/ui/index.ts` и не
импортируются действующими runtime-путями — миграция 92 сайтов остаётся
за SVIS-05+ (SOURCE-приёмки семейств), печатный presenter (SVIS-10)
потребляет те же view-модели и палитру. Роуты не затронуты (actual 288 =
inventory 288, bindings 292, entries 678); wire v1/DDL не меняются.
Гейт `svis-primitives` (Jest 62 теста, `svis_primitives.yml`) +
AUTH-00 fingerprints. Честная граница среды: DOM-пробы в jsdom с явными
размерами; реальные браузерные размеры/пиксели — VM/native гейты.

### 6.6 Эталонный источник «Загрузка» и демо Навигатора (SVIS-05)

Экран «Загрузка» — первая принятая SOURCE-вертикаль (план
upgrade_science_visual.md §6 SVIS-05, этап B; ADR
`docs/svis05_upload_source_adr.md`, presenter-слой
`pgv.scientific_upload_source/1` — `packages/ui/lib/scientificUploadSource.ts`).

Единицы признака поступают на экран ТОЛЬКО из доверенного слоя SVIS-02:
аддитивное поле `units` (XOR `{value}|{reason}`, модель `UnitDeclaration`)
в ответах `/dataset/timeseries`, `/dataset/distribution`,
`/dataset/decomposition`, `/dataset/decomposition-series`; без декларации
— честное `unknown`, единицы не выводятся из значений. Dataset/source —
честный факт: аддитивные `source_kind`/`source_description` в
`UploadResponse` (upload file/db из `register_uploaded_dataframe`,
restore из `GET /session/dataset`, demo — `source_kind="demo"`;
legacy `""` — экран показывает «не зафиксирован (legacy-данные)»,
закрытый набор `SOURCE_KIND_LABELS`, имя файла не выдаётся за
первоисточник). Caption каждой научной формы строит
`buildDatasetSourceCaption`.

KDE: метод/bandwidth — из фактического расчёта (`build_kde_meta`: scipy
gaussian_kde, фактический Scott-фактор, правило scott); различённая
честная неприменимость (`kde_not_applicable_reason`: мало наблюдений /
константный столбец / ошибка расчёта / нет непустых значений); ось Y —
«Плотность» с обратной единицей «1/ед.X» при известной единице и честной
меткой при неизвестной; строка фактов расчёта видна без наведения.
Scatter: ось X — «Позиция в очищенном ряде» (экран и печатные оси
`CHART_AXES` — прежняя вторая ось «Значение» устранена; EDA-сцены —
SVIS-07). Гистограмма: ось Y «Число наблюдений», интервал бина честен в
тултипе, тики — `formatAxisNumber` (точный ru round-trip; прежний
`Math.round` сваливал малые числа в одинаковый «0»).

Декомпозиция: метод/частота/период — ИЗ РЕЗУЛЬТАТА
(`period_used`/`frequency_label` в decomposition-series, общий гейт с
бейджами); отсутствие — «не определён/не определена», доли без значения
— «—». Head/tail-превью: ЯВНЫЙ пропуск середины (счётчик из фактического
rows; малый датасет — «показаны все N строк») с исходными именами колонок
(`head[0]` producer'а). Служебный subtitle навигации окна «Обзор» убран —
научное содержание несёт форма.

FigureFrame SVIS-04 подключён к существующим сценам: остановки «График»
и «Распределение» — составные формы с ОДНИМ колонтитулом §5.4 на форму
(FigureSection без дублирования), превью — FigureFrame с caption
источника и coverage пропуска. Демо Навигатора (Chart/Distribution
previews) используют ТЕ ЖЕ presenters (TimeSeriesLineChart /
DistributionCharts + FigureFrame) с ОТДЕЛЬНОЙ демо-меткой `demoLabel`
(§5.4 «Static demo сохраняет отдельную демо-маркировку») и честным
demo-источником; единицы демо-producer'а — честная причина
`producer_not_reported`; прежний запрет бейджа DistributionPreview снят
явным решением задачи; demo-export остаётся закрытым (SC_V025,
`VisualExportOutOfScope`, реестр `static_demo`).

Роуты не затронуты (аддитивные поля, прежние пути/методы/статусы; actual
288 = inventory 288, bindings 292, entries 678); wire `VisualResult/1` не
расширяется; DDL нет. Гейт `svis-upload-source` (unittest + 9 Jest-сюит,
`svis_upload_source.yml`) + AUTH-00 fingerprints. Честные границы:
UI-поверхность ручного описания единиц и HTTP-поле декларации —
отдельная поставка (слой SVIS-02 уже persisted, проверяется фикстурами
через прямой вызов); EDA-сцены distribution — SVIS-07; печатная
композиция колонтитула — SVIS-10/11; DOM-пробы в jsdom с явными
размерами, пиксельные приёмки — VM/native гейты.

### 6.7 Источники «Валидация» и «Предобработка» (SVIS-06)

Остановки «Валидация» и «Предобработка» — вторая и третья принятые
SOURCE-вертикали (план upgrade_science_visual.md §6 SVIS-06; ADR
`docs/svis06_validation_preprocessing_adr.md`; presenter-слои
`pgv.scientific_preprocessing_source/1` —
`packages/ui/lib/scientificPreprocessingSource.ts` и
`pgv.scientific_validation_source/1` —
`packages/ui/lib/scientificValidationSource.ts`; backend-модуль
`apps/api/scientific_preprocessing_meta.py`).

Единицы признака на конвертах остановок Предобработки — ТОЛЬКО из
доверенного слоя SVIS-02: аддитивные `units` (XOR `{value}|{reason}`)
в variance/smoothing/stationarity/spectral/scaling/feature_generation/
decomposition профилях и ответах графиков остановки «Выбросы»
(line/histogram/density/boxplot); без декларации — честное `unknown`,
единицы не выводятся из значений. Ось «после преобразования» — факт
метода: степенные/логарифмические шкалы (Box–Cox, Yeo–Johnson, log,
log1p, √) НЕ наследуют исходные единицы (честная `not_applicable`),
нормировка (z-score/MinMax/Robust/MaxAbs/Quantile) — честная
`dimensionless`; `transformed_units` в variance/scaling конвертах.
Спектральные оси — факты шага дискретизации
(`frequency_units`/`period_units`): распознанный pandas-алиас →
«цикл/<шаг>» и родительный падеж; порядок строк →
«цикл/наблюдение»/«наблюдений»; нераспознанный алиас — честное
unknown; неизвестный метод — fail-closed ValueError.

Факты выборки и диагностики на экране: парная выборка «до/после» —
одна и та же серия наблюдений, пропущенные значения ряда названы явно
(`variance-paired-sample`); окно скользящей σ — фактический параметр
диагностики (`diagnostics_before.rolling_window`,
`variance-rolling-window`); ось методов стабилизации подписана
«Score нестабильности (0–100)» (шкала экрана подписана, DoD).
«Валидация»: источник правил/порогов и режим остановки — явная строка
(`validation-check-rule-line`, закрытый набор system/template/session/
not_applicable; needs_rule/disabled/not_required не маскируются);
знаменатель назван явно — пропуски не считаются нарушениями
(контракт `engine.py` total_count=notna().sum()); примеры нарушений
подписаны cap'ом «до 5 уникальных, не полный список» (backend
head(5)). Матрица покрытия пропусков различает NA и 0: отсутствующий
ключ колонки в бине — нейтральная рамка и «нет данных», не 0%
(DoD «матрицы не смешивают 0 и NA»); корреляция индикаторов уже
различала null/0 — сохранена.

Producer-адаптеры PGV-03 переносят unit-факты конверта в frozen срезы
(`_envelope_units`, legacy-ответы без поля — отсутствие, не
фабрикация) — печатная сторона SVIS-09/10 получает self-describing
источник без повторного чтения. Presenter-строки — зеркала backend:
общий корпус `scripts/svis06/fixtures/{preprocessing,validation}_source_fixtures.json`
валидируется реальными функциями обоих слоёв; расхождение фикстуры с
реализацией роняет тест.

Роуты не затронуты (аддитивные поля с дефолтами, прежние пути/методы/
статусы ошибок 404/422 контрактными тестами; фактическая ASGI-сверка:
actual 288 = inventory 288, added/missing пусты относительно карты,
entries 678); wire `VisualResult/1` не расширяется; DDL нет. Гейт
`svis-validation-preprocessing` (unittest + 3 Jest-сюиты,
`svis_validation_preprocessing.yml`) + AUTH-00 fingerprints/policy_review.
Честные границы: печатная композиция осей/легенд этих семейств —
SVIS-10/11; EDA-семейство и задачи — SVIS-07; паспорта — SVIS-16;
UI-поверхность ручного описания единиц — отдельная поставка; DOM-пробы
в jsdom с явными размерами (прецедент SVIS-03/04/05), пиксельные
приёмки — VM/native гейты SVIS-12/13.

### 6.8 Источники EDA/IH и задач (SVIS-07)

Остановки EDA и задача «Причины» — четвёртая принятая SOURCE-вертикаль
(план upgrade_science_visual.md §6 SVIS-07; ADR
`docs/svis07_eda_sources_adr.md`; presenter-слой
`pgv.scientific_eda_source/1` — `packages/ui/lib/scientificEdaSource.ts`
+ backend-зеркало `apps/api/scientific_eda_meta.py`, чистый stdlib;
общий корпус фикстур `scripts/svis07/fixtures/eda_source_fixtures.json`
валидируется РЕАЛЬНЫМИ функциями обоих рантаймов).

- **ACF/PACF**: захардкоженные «95%» убраны — уровень ДИ из
  фактического alpha ответа (0.01→99%, 0.025→97,5%, ru-запятая);
  факты метода движка (acf_method/pacf_method/ci_basis) аддитивны;
  строка метода и единица лага (шаг сетки/соседний шаг по факту
  order_source) видны без наведения; вкладки ACF/PACF/Таблица —
  собственные identity.
- **IH**: факты оценщика/перестановочного baseline/FDR
  (estimator/baseline_method/fdr_method) строкой в шапке; условная
  карта несёт знаменатели строк (conditional_row_counts) и называет
  NaN-бины «Пропуски (NA)» (conditional_missing_bins); таблицы
  сверяются с числовым результатом (значения из одного ответа).
- **Сезонность**: фазовые границы — из факта базиса движка
  (±1,96·SE, ~95% нормальная аппроксимация), не «95% граница»;
  value-единицы осей (амплитуда/мощность/фаза) — доверенный слой
  SVIS-02; ось частоты «Частота, циклов/наблюдение».
- **Структурные сдвиги**: строка метода (PELT + штраф, CUSUM 5%,
  поправка Холма при α); статистика Чоу рядом с p после Холма;
  ось — порядковый номер наблюдения (даты — метки точек);
  value-единица оси ряда — доверенный слой.
- **Стационарность/Распределение**: value-единицы осей из доверенного
  слоя; p-экстремумы — явные границы («<0,0001»/«≥0,9999»), не «0»;
  факт подстройки бинов («Интервалов: 12 (запрошено 20)»); таблицы
  тестов — p-value рядом со statistic, калибровка и KPSS-клэмп
  сохранены.
- **Отбор признаков**: ассоциация ≠ причинность (константа слоя);
  знаковый домен матрицы подписан; честный VIF («∞ — показано на
  высоте 2×порога», «не рассчитан», null-VIF исключён с явным
  счётчиком — не 0); факт поправки Granger (fdr_bh).
- **Fold-важность**: метод/усреднение/число folds/единица из фактов
  ответа (MDI, mean_of_within_fold_shares, доля fold = 100%);
  важность — вклад в предсказание, не причинность; uncertainty не
  рисуется (разброс не вычисляется — честное отсутствие);
  not_computed не фабрикует facts.
- **Печатные оси** (CHART_AXES): структурные сдвиги —
  «Наблюдение (порядковый номер)»; спектр — «Частота, циклов/
  наблюдение» / «Спектральная величина»; распределение — оси
  гистограммы (chart-секции). Producer-адаптеры переносят факты в
  frozen срезы (SVIS-09/10 получают self-describing источник);
  legacy-ответы — честное отсутствие.

Гейт: `svis-eda` (unittest tests.unit.test_svis07_eda_meta +
tests.api.test_svis07_eda_http + Jest scientificEdaSource.test.ts +
svis07-eda-source-wiring.test.tsx; зеркало
`svis_eda_sources.yml`) + AUTH-00 fingerprints/policy_review.
Честные границы: печатная композиция (сборка листа) — SVIS-10/11;
FREEZE-мост и result_ref — SVIS-09; паспортные сцены EDA — SVIS-16;
DOM-пробы в jsdom с явными размерами (прецедент SVIS-03/04/05/06),
пиксельные приёмки — VM/native гейты SVIS-12/13. Полная статистическая
сертификация алгоритмов не заявляется (DoD §6 SVIS-07).

## 7. PNG и печатная композиция

Профили: figure-landscape и A4 portrait/landscape. A4 при 300 ppi — 2480×3508 либо 3508×2480 px. Это физический профиль, не увеличение информативности выборки. Manifest хранит intended size и pixels; PNG содержит pHYs density. UI предлагает «Рисунок»/«Лист A4», не произвольный HTML viewport.

Верх — заголовок/номер, источник/target/entity, даты. Центр — рисунок/таблица, читаемые axes/ticks и полная legend. Низ — методы/параметры/пояснения/ограничения, версия данных, короткие IDs, page number; полные refs в metadata. SamplingBadge/легенда не теряются при раскрытии. Цвета/штриховки/линии устойчивы, красный/зелёный не единственный носитель смысла.

Длинные таблицы/подписи пагинируются до rasterization: повторять headers/footers, не разрезать строки/оси/legend. Широкие матрицы — labelled column bands с row headers и одной color scale. Нельзя уменьшать до нечитаемого шрифта. Неделимый график требует другого профиля/размера либо явного отказа. Безразмерный fullPage PNG не используется.

Начальные потолки: 12 MP/page, 20 страниц, 50 MiB output/job, timeout 60 s, concurrency tenant=1/global=2 для отдельного worker. Нужен benchmark целевого deployment до заявления SLA. Превышение — 413 export_too_large, без скрытого усечения. Полный паспортный комплект полностью проходит preflight либо завершается явным отказом. Partial доступен только явно с gaps.

Одна страница → PNG и отдельно metadata JSON. Несколько/«Все паспорта» → ZIP PNG+manifest.json+metadata.json, без DataFrame по умолчанию. Manifest: порядок, filenames, page roles, dependencies, pixel/physical profile, render_version и PNG hashes. Hash PNG нельзя помещать внутрь тех же bytes; хранить отдельно, исключить циклическую зависимость. Изображение не числовой первоисточник.

## 8. Durable паспорта и точная история

`PassportHistoryReader` читает registry/ObjectStore, а не SessionStore. Snapshot включает полные groups/metrics/categories/lists/reasons/warnings, schema/calculation version, target/date/entity, snapshot_id, fingerprint/context/data_revision, captured/created time и data_ref. source_hash и fingerprint — разные поля с определением алгоритмов.

Новый artifact kind **passport_checkpoint** фиксирует каждый EDA handoff, включая reused snapshot: checkpoint_id, stage=modeling_entry, confirmed_at, snapshot/previous refs, created/reused/unchanged flags, точные start/validation/exit refs на момент подтверждения и context. Идемпотентность по checkpoint_id; passport producer_key остаётся по snapshot_id. Unchanged EDA не создаёт четвёртый физический паспорт: печатаются подтверждение и ссылка на исходный снимок.

Capture фиксирует scientific результат, promotion_integration переносит его с receipt/retry без повторной науки. Promotion failure виден UI; durable документ не обещается до commit. Старые snapshots не переписываются. Backfill получает недостающую metadata только из доказуемых session/ledger/artifact records, сохраняет provenance. Утраченные refs/date → legacy_unknown, не догадка.

Version picker: run/context/target/entity/time, IDs, stage, fingerprint/data version и актуальность. Default — «Траектория на выбранное подтверждение EDA», не latest каждой стадии. Иная цель/ветка/context — отдельная trajectory. panel_entry отдельно от single-series.

Печатный паспорт выводит все группы существующей схемы, units, unavailable reasons/warnings/schema/calculation version и provenance. Не сокращается до rows/columns/claim counts. Неизвестная schema — unsupported_schema/missing fields, не пустая «готовая» картинка.

## 9. Сравнение паспортов

Общий pure comparison engine выделяется из session orchestration: существующая `_compare_ts_props` через versioned adapter, без дублирования формул в TypeScript. Вход — immutable refs. Frozen **PassportComparisonSnapshot/1**: ordered refs/path, checkpoint metadata, numeric deltas/category/list/qualitative changes, method/schema versions, gaps/context.

Default resolver использует trajectory checkpoint. При произвольном выборе UI показывает IDs. Несовместимые target/entity/units/schema → 409 comparison_incompatible. Cross-context historical comparison — только явный режим с проверкой сопоставимости и маркировкой. Panel entities не смешиваются.

Unchanged modeling_entry не добавляет нулевую дублирующую колонку; отдельная строка подтверждения содержит confirmed_at и reused ref. Missing validation — gap, не ноль. Complete требует всех применимых сохранённых точек; partial явно перечисляет пропуски.

Печатаются значения по этапам, absolute/relative changes с определением и zero-denominator reason, categories/lists/qualitative explanations. Цвет delta не означает статистическую значимость. Пагинация повторяет этапы/колонки, source refs и номера страниц.

## 10. Пользовательские пути

### 10.1 PNG на каждой научной остановке

В action bar — «Скачать PNG» с accessible названием вида. У трёх distribution charts — кнопки отдельно и опциональный общий лист. Не смешивать с «Развернуть». Current view фиксирует filters/entity/series/window/zoom; «Полный диапазон» только при сохранённых полных данных. detail_level=expanded/sampling не заменяются новым расчётом молча.

Нажатие → print preview/profile/metadata → подтверждение → async job → attachment download. Переход между модулями не теряет job: V01 доступен в «Документах исследования → Визуализации». Unavailable/loading имеет причину; meaningful empty result может экспортироваться с подписью, отсутствующий расчёт — нет. Stale/invalid warnings сохраняются.

ForecastExportMenu PNG переводится на общий pipeline с сохранением CSV/JSON и audit. До переключения browser PNG остаётся legacy download, не архивным воспроизводимым export.

### 10.2 Паспорта в «Документах исследования»

Фильтры «Визуализации»/«Паспорта свойств». Аддитивные типы: **V01** scientific visual, **P01** saved passport/комплект, **P02** comparison. D01–D12 и D02 source passport сохраняют смысл. Требуются versioned catalog/validators/API/UI/SQL changes, не переименование D02.

«Восстановить паспорта» → context/trajectory/checkpoint → сохранённые точки/gaps → один/все → «Создать печатное представление». Создаётся revision с frozen refs/pins без capture и перерасчёта. «Сравнить паспорта» создаёт P02 тем же lifecycle. Producer автоматически сохраняет basis artifacts, но не плодит документы на каждый capture.

Preview соответствует скачиваемой версии/профилю. Одна страница — «Скачать PNG», несколько — «Скачать все страницы PNG (ZIP)». Общий PNG для D01–D12 допустим лишь при реальном page renderer, не claims chart. Старый claims chart явно подписывается «Структура документа: число утверждений».

## 11. API, lifecycle и безопасность

Предлагаемые, ещё не реализованные контракты:

| Операция | Назначение |
|---|---|
| GET /v1/documentation/runs/{run_id}/visual-sources | Доступные frozen inputs/views/applicability/metadata, без запуска науки |
| POST /v1/documentation/runs/{run_id}/visuals | view_id/result_ref/selection/expected context/profile → V01 revision/job |
| GET /v1/documentation/runs/{run_id}/passport-sources | Durable versions/checkpoints/trajectories/gaps без session DataFrame |
| POST /v1/documentation/runs/{run_id}/passport-sources/recover | Явное идемпотентное восстановление адресуемых источников из проверенных durable passport artifacts; write ACL, без capture/пересчёта/рендеринга |
| POST /v1/documentation/runs/{run_id}/passport-documents | refs/checkpoint, single/set/compare, complete/partial → P01/P02 |
| Existing revision/rendition/jobs/content | PNG/page-set options, текущие polling/cancel/retry/delivery; один job store |

POST создаёт freeze/document/render, GET не меняет scientific state. Idempotency scoped по subject/tenant/run/action+payload digest; иной payload с прежним key → 409. Cache key: snapshot hash+view/selection+profile+theme/font/renderer versions+page index. Retry возвращает existing ready bytes/job, не science.

Уточнение PGV-SVIS-PASSPORT-SOURCES (09.12.2026): каждый физический capture
start/validation/exit/modeling_entry/panel_entry регистрирует источник для
печати сразу после promotion, независимо от EDA-checkpoint. P01 создаётся
отдельной явной командой. POST recovery восстанавливает только отсутствующие
адресуемые записи по исходным snapshot_id/времени/context/revision и не создаёт
freeze/document/render. Идемпотентность — прежний pgv-passport:<snapshot_id>;
существующая история неизменна. GET остаётся read-only. При одиночных снимках
без checkpoint пикер выбирает «Один паспорт», при checkpoint — прежний комплект.

Порядок: AuthN → tenant/run/object access → documentation.write/export и artifact.data.read для чувствительного содержимого → version policy → refs. Read не даёт data export автоматически. Uniform 404 для чужих объектов. Captions не содержат credentials/SQL/DSN/локальные пути; плановые watermark/retention сохраняются. Worker использует service capability, не admin cookie. Revoke после queue закрывает delivery; доступ проверяется заново.

Ошибки: 409 context_changed/source_unavailable/comparison_incompatible; 413 export_too_large; 422 invalid_selection/profile; 429 quota/concurrency; 503 renderer/store unavailable. Hash mismatch — failed integrity_error, не новый расчёт. render_dependency_unavailable — deterministic terminal failure, без бесполезного retry.

Reuse queued/rendering/ready/failed/cancel, staging/ObjectStore/pins. CAS перед ready предотвращает late publication после cancel. Timeout убивает browser process/context, не оставляет неограниченный thread; temp cleanup обязателен. Mandatory audit до защищённой выдачи. Stream start не равен факту полной загрузки; audit без сырого series payload.

## 12. Эксплуатация и совместимость

Readiness отдельно проверяет browser/fonts/print bundle и smoke PNG кириллицы+IH+passport. Safe /health/ops классифицирует PNG отдельно от PDF, без DSN/секретов. Пакет/browser версии совместимы и pinned; Chrome хоста не prerequisite. No-network/non-root sandbox; user HTML/SVG запрещён.

Immutable bytes/hash не рендерятся заново при download. Новый renderer создаёт новую rendition revision, не меняет старую. Byte determinism только в pinned runtime; между builds — semantic/visual tolerance. Font/line clipping/кириллица проверяются в final container. Cleanup не ломает pins/holds/retention; источники и PNG могут иметь разные сроки.

Родительская spec уточняется: §7 PNG-only для новых paths; §9 ChartArtifact→VisualResult+PrintSnapshot вместо claims count; §12 V01/P01/P02/source picker; §19 DOCLOG-5 scientific coverage gate. Обновление родительских контрактов — PGV-00/02. Текущий SubjectRef/object gate используется без ожидания нового AuthN сервиса.

## 13. Пошаговые задачи

Каждая будущая итерация: дизайн/риски → RED → код → GREEN → затронутый регресс/build → worklog/ZIP. Таблица — план, не выполненные работы.

| ID | Зависимости | Результат | Точки изменения | Критерий готовности |
|---|---|---|---|---|
| PGV-00 | — | Полный render-site inventory/parent spec | UI stops/methods/branches, spec_documentation_logging | HTML/panel/real navigator включены, exclusions явны, unknown site блокирует CERT |
| PGV-01 | PGV-00 | Print schema/metadata/profile | shared schemas, registry | Result/version/date/units/sampling обязательны по applicability, параметры trusted |
| PGV-02 | PGV-01 | Durable inputs/V01/P01/P02 | artifact_store/report_snapshot/SQL/validators | Versioned migrations и legacy D01–12/readers работают |
| PGV-03 | PGV-02 | Producer adapters | upload/validation/preprocessing/EDA/modeling/forecast/tasks | Freeze сохранённого реального response, CAS версии, export не пересчитывает science |
| PGV-04 | PGV-02 | Durable checkpoint/backfill | promotion_integration/artifact_promotion/capture | Reused handoff хранит confirmed_at/trajectory отдельно, retry без capture |
| PGV-05 | PGV-04 | PassportHistoryReader | passport_documents/ObjectStore/refs | Чтение без Redis/DataFrame, schema gaps/legacy_unknown честны |
| PGV-06 | PGV-05 | Pure comparison resolver | app/core/passport/session adapter | Прежняя семантика refs, cutoff/reuse/incompatible contexts проверены |
| PGV-07 | PGV-01 | Shared pure print layout | packages/ui/print/chartVars/screen charts | Light фон, labels/legend/HTML IH/полные паспорта, без fetch/animation |
| PGV-08 | PGV-07 | Sandboxed renderer container | apps/print-renderer/build/deployment | Final image smoke кириллица/IH/A4, no-network/non-root/hard timeout |
| PGV-09 | PGV-02, PGV-08 | Jobs/PNG renderer integration | document_jobs/render_worker/renditions | Lease/staging/CAS/cancel/missing dependency не дают broken ready |
| PGV-10 | PGV-03, PGV-09 | Export upload/validation/preprocessing | Все render sites этих stops | Верный PNG каждого view, before/after/sampling, не первый SVG |
| PGV-11 | PGV-03, PGV-09 | Export EDA/IH/tasks | Eda*/TasksCauses/chart groups | Полные читаемые карты/матрицы, стабильная scale, unavailable не фабрикуется |
| PGV-12 | PGV-03, PGV-09 | Export modeling/forecast/panel | Backtest/Diagnostics/ForecastExportMenu/panel | Entity/folds/origin/interval metadata верны, CSV/JSON/audit сохранены |
| PGV-13 | PGV-05, PGV-06, PGV-09 | P01/P02 builders | passport_documents/snapshot_builder/lifecycle | Полные паспорта/сравнение из refs, без DataFrame, reused checkpoint работает |
| PGV-14 | PGV-09, PGV-13 | Pagination/page-set/ZIP | Print layout/manifests/download | Нет crop, порядок/hash страниц верны, лимиты не скрыты |
| PGV-15 | PGV-13, PGV-14 | Documents picker/preview/PNG UI | DocumentationWorkspace/lib/documentation/обе apps | Один/все/сравнение по версии, D02 не P01, ZIP страниц доступен |
| PGV-16 | PGV-10, PGV-11, PGV-12, PGV-15 | Security/retention/ops/coverage | identity/audit/pins/health/registry | Foreign refs/SSRF denied, permission/holds/TTL/dependency failure честны |
| PGV-CERT | PGV-16 | Сквозная независимая приёмка | API/browser/container/visual/concurrency suites | Все применимые sites и AC01…24, обе оболочки/final image проверены |

Релиз A — основа 00…09 + 10/11/12 для всех изображений. Релиз B — паспорта 13…15. Общий production release — только 16/CERT. Pilot явно ограничен; «все визуализации» требует полной coverage. Новые scientific sites будущих soon-модулей регистрируют export при добавлении.

## 14. Приёмочные сценарии

| ID | Ожидание |
|---|---|
| PGV-AC01 | Scatter/histogram/KDE отдельно и sheet содержат верный target/units/sampling, не другой subplot |
| PGV-AC02 | IH HTML matrix полностью печатается с bins/процентами/знаменателем/color legend |
| PGV-AC03 | Каждый применимый site каждой остановки имеет PNG action и frozen-data oracle |
| PGV-AC04 | Dark/light экран дают одинаковый light-print в pinned runtime |
| PGV-AC05 | Labels/units/legend/method/date/context/data_revision не теряются compact/expanded |
| PGV-AC06 | Export не вызывает scientific endpoint/capture/apply, не меняет scientific DataFrame/history |
| PGV-AC07 | Смена target/data/entity при freeze → 409 или явный historical ref, не смешанный PNG |
| PGV-AC08 | Sampling/aggregation/zoom/full-range различаются, без скрытого detail upgrade/recompute |
| PGV-AC09 | P01 читает все группы после утраты session/Redis из durable refs |
| PGV-AC10 | Комплект использует выбранную trajectory/исторические версии, не latest каждого stage |
| PGV-AC11 | Reused modeling_entry показывает подтверждение/source snapshot без ложной четвёртой копии |
| PGV-AC12 | Missing/corrupt legacy checkpoint даёт gaps/integrity failure без выдуманной даты |
| PGV-AC13 | P02 numeric/category/list/qualitative, zero denominator reason, несовместимость закрыта |
| PGV-AC14 | Panel_entry/entities не смешиваются с single-series стадиями/другими entities |
| PGV-AC15 | Long table/heatmap paginate без crop/пропавших строк, с повтором labels |
| PGV-AC16 | A4 pixel/300 ppi metadata согласованы, intended proportions сохранены |
| PGV-AC17 | Missing browser/font/bundle → render_dependency_unavailable, не ложный ready |
| PGV-AC18 | Foreign refs/jobs/content/ZIP закрыты uniform 404, изображение не обходит data permissions |
| PGV-AC19 | Script/remote image/SSRF/file URL не исполняются, worker без browser secrets |
| PGV-AC20 | Cancel/timeout/crash/late completion/retry не публикуют canceled output и не повторяют science |
| PGV-AC21 | ZIP содержит согласованные страницы/manifest/hash/metadata без raw DataFrame/чужих artifacts |
| PGV-AC22 | D01–D12/PDF/legacy reads и forecast CSV/JSON сохранены, claims chart не scientific export |
| PGV-AC23 | Final container visual/OCR/semantic checks ловят кириллицу/clipping/transparent фон/нечитаемость |
| PGV-AC24 | PNG/полный комплект работают в обеих оболочках после navigation/worker restart/revoke |

Oracle data: собственный небольшой ряд с пропусками/выбросами и известными counts/rates/bins, IH matrix с известными суммами, checkpoint new/reused/changed/missing, длинные русские подписи/широкая таблица. PNG/screen сверяются с данными, не только snapshot реализации. Мутанты wrong ref, removed legend, forced dark, crop-last-row, drop checkpoint, duplicate unchanged column, ignore permission/cancel, missing font должны убиваться oracle. Mock browser не заменяет image/container E2E.

## 15. Риски и проверка

Риски: неполный registry, скрытый научный перерасчёт, неверная версия данных, потеря checkpoint, crop видимой области, data leak, тяжёлый browser runtime, fonts mismatch, claims chart вместо scientific figure. Меры/критерии заданы выше. До launch измеряются memory/throughput, historical backfill completeness и retention. Отсутствующий historical source не заменяется текущим.

При первоначальной выдаче doc-contract RED→GREEN проверял base/status, 23 source paths, инварианты/DAG/24 AC и Markdown; сообщённый результат 6/6 относится к той проверке, не к runtime. В повторном архиве исходные протоколы и worklog отсутствуют: они не воссоздаются как будто выполнены заново. Для восстановленного файла отдельно проверяются структура 18 задач/24 AC, Markdown и целостность ZIP. Runtime код/build/научные вычисления повторной выдачей не затрагиваются.
