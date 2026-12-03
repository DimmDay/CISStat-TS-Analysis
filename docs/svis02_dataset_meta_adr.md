# ADR SVIS-02 — Происхождение датасета, единицы и lifecycle метаданных

Дата: 01.12.2026. База: `main@996b9e85` (SVIS-00). Задача: SVIS-02 из
`upgrade_science_visual.md` (§5.1 «Датасет и происхождение», «Единицы»;
§6 SVIS-02). Статус: принята поставка метаданные-слоя; runtime-wire v1,
маршруты и DDL не менялись.

## 1. Контекст и решение

SVIS-01 зафиксировал контракт `pgv.scientific_presentation/1` с группой
`dataset` (name/source_type/source_description/synthetic — XOR
«значение/причина»), но в runtime не существовало слоя, который заполнял
бы эти метаданные из доверенных источников: `DatasetInfo` не различал
file/db/demo, единицы у producers были честные «неизвестно» (`_units_unknown`),
описания ручного труда не persisted. SVIS-02 закрывает этот зазор:

**Результат задачи:** метаданные доступны при построении источника, после
F5/restore и в frozen результате.

| Сущность | Решение | Источник истины |
|---|---|---|
| Происхождение датасета | `DatasetInfo.source_kind` ("file"/"db"/"demo"/"" legacy) + `source_description` | `apps/api/session_store.py`, точки регистрации |
| Слой описаний колонок | `AnalysisSession.column_metadata` (versioned, CAS, authority=analyst) | `apps/api/scientific_dataset_meta.py` |
| Блок `dataset` контракта | `build_dataset_block(session)` — XOR-поля, честные причины | тот же модуль |
| Identity-снимок | `dataset_identity_block(session)` + `identity_mismatches` | тот же модуль |
| Provenance предобработки | аддитивные `source_columns/method/units_after` в реестре PROGR-24 | `apps/api/column_origin.py` |
| Identity в frozen-артефакте | refs `dataset_fingerprint`/`dataset_source_kind` | `visual_producers.py`/`visual_artifacts.py` |
| Паритет-корпус | `tests/fixtures/scientific_dataset_meta` (4 valid + 4 invalid) | генератор `scripts/svis02/make_fixtures.py` |
| Гейт | `svis-dataset-meta` (unittest + Jest, Ubuntu/Windows) | `scripts/local_gates.py`, `.github/workflows/svis_dataset_meta.yml` |

## 2. Правила происхождения

1. **Честный закрытый набор.** `source_kind ∈ {file, db, demo, ""}`; ""
   — legacy-датасеты без поля: неизвестность НЕ угадывается по имени,
   расширению или содержимому (`normalize_source_kind`).
2. **Имя файла не доказывает первоисточник** (§5.1). Описание источника —
   каноническая безопасная формулировка (`safe_source_description`),
   не повторяющая имя файла; при отсутствии экономического/
   организационного первоисточника он не фабрикуется.
3. **Точки заполнения:** `upload_common.register_uploaded_dataframe`
   (файловая дорожка → "file", БД-дорожка `routers/upload_db.py` → "db"),
   `routers/session.py::load_demo_dataset` → "demo", restore
   (`routers/progress.py`) — из меты файлового слоя
   (`resolve_restore_source_kind`: upload→file, builtin_demo→demo,
   прочее→""). БД-источники без файла не имеют restore-сценария (§5.3
   «повторная загрузка») — db-restore не фабрикуется.
4. **Синтетика — платформенный факт.** demo → `synthetic: true`;
   file/db → `synthetic_reason: "not_declared"` (платформа не декларирует
   природу пользовательских данных); legacy → `"legacy_unknown"`.
5. **Безопасность описания.** SP_V023-паритет (DSN/схемы/локальные пути/
   credentials) + SVIS-02-расширение: простой SQL и user/login-паттерны
   отвергаются (`is_safe_source_description`); нарушающее описание
   останавливает сборку блока (честный отказ), не попадает в export.

## 3. Доверенный слой единиц и display names

`session.column_metadata` — минимальный persisted workflow ручного
описания (SVIS-02 п.2):

- **authority** — только `"analyst"`: слой принимает исключительно явные
  человеческие описания; платформа единицы не изобретает и по значениям
  колонок не выводит (слой значения не читает вовсе —
  `column_units` при отсутствии описания даёт `{"value": null,
  "reason": "unknown"}` из закрытого набора SVIS-01);
- **CAS:** `expected_version` обязан совпасть с текущей версией, иначе
  `ColumnMetadataConflict` и запись не меняется; версия монотонна с 1;
  автор (псевдоним субъекта, §9.1 DOCLOG-0) и время фиксируются;
- **персистенция:** поле сериализуется (`session_to_dict/from_dict`,
  урок F1) — слой переживает F5/Redis-цикл; run-restore начинает с
  пустого слоя (честное отсутствие: описания не фабрикуются и не
  переносятся задним числом);
- **граница датасета:** `set_dataset` сбрасывает слой — описания не
  переносятся молча на другой файл (target-switch/новая загрузка);
- **неизвестная колонка** (нет в датафрейме) — `UnknownColumnError`.

## 4. Provenance предобработки

`column_origin.register_derived_columns` дополнен аддитивными
опциональными полями записи: `source_columns` (исходные колонки), `method`,
`units_after` ({value}|{reason}, причины — SP_UNIT_REASON_TOKENS).
Все 21 существующая точка вызова работают без изменений (прежняя форма
записи). Правило «история не наследует безусловно свойства текущего
датасета»: `units_after` НЕ копируется из слоя описаний или свойств
датасета — только явная декларация операции
(`record_derived_units_after`); чтение (`derived_provenance`) честно
маркирует отсутствующее как `"not_declared"`; legacy-записи
{stage, source, created_at} читаются без ломки формы.

## 5. Dataset identity через source→freeze→print

`dataset_identity_block(session)` — канонический снимок
{dataset_id, name, source_kind, dataset_fingerprint, data_revision,
data_digest} с честными причинами (db → `source_without_file`, legacy →
`legacy_unknown`). Цепочка:

1. **source:** `save_visual_response` захватывает снимок в
   `SavedVisualResponse.dataset_identity` (best-effort, сбой → None);
2. **freeze:** `freeze_saved_visual` переносит известные значения в refs
   durable-артефакта (`dataset_fingerprint`, `dataset_source_kind`);
   payload VisualResult/1 НЕ расширяется (wire v1 заморожен SVIS-01),
   идемпотентность producer_key сохранена, существующие артефакты не
   переписываются (§8); legacy-записи кэша без снимка — отсутствие
   ключей, не заглушки;
3. **print:** печатный вход строится из того же frozen-артефакта
   (result_ref), поэтому identity источника и печати совпадают по
   построению; явное добавление блока в печатные payload'ы — задачи
   SVIS-09/10 (перенос producers на научное представление).

## 6. Совместимость, DDL, AUTH-00

- **Wire/schema/runtime-контракты v1** (`pgv.visual_result/1`,
  `pgv.visual_print_snapshot/1`, `pgv.render_payload/1`) не меняются.
- **Сессия:** аддитивные поля `DatasetInfo` с дефолтами — старые
  Redis/JSON-документы читаются; новые документы под старым кодом
  деградируют штатным механизмом Task 143 (warning + сброс сессии).
  HTTP-схемы не меняются: `DatasetSummaryOut`/`SessionStateResponse`
  сессию сериализуют явным списком полей.
- **DDL:** не требуется — сессия (Redis/JSON) и refs (JSONB) schemaless
  для аддитивных ключей; существующие миграции immutable.
- **Новые HTTP-маршруты:** не нужны — ручной workflow определён на
  уровне store; HTTP-поверхность — задача SVIS-05 (если понадобится:
  OpenAPI/registry/proxy/AUTH-00 обновления обязательны).
- **AUTH-00:** новых discovery-surfaces нет (сигнатуры HTTP-обработчиков
  не менялись); reviewed_sources +5 (Jest-корпус, генератор фикстур,
  unittest, workflow, ADR), fingerprints обновлены `inventory.py --write`.
- **CI/гейты:** новый default gate `svis-dataset-meta`
  (`.github/workflows/svis_dataset_meta.yml`, Ubuntu/Windows),
  зарегистрирован после `svis-scenes`; `local_gates.md` обновлён.
- **pgv1314cert:** новый Jest-файл вне выборки print_jest; новый unittest
  вне pytest SELECTION — каталоги сертификации не затронуты.

## 7. Ограничения и граница задачи

- Единицы/display names сейчас заполняются только через программный
  workflow слоя; UI-поверхность ручного описания — SVIS-05.
- Файловая мета без поля `source` (датасеты до PROGR-5) даёт честное
  неизвестно при restore.
- Проверка соответствия identity «после F5» покрывает session-document
  путь (roundtrip сериализации); полный сквозной сценарий restore по
  run — приёмка SVIS-13 (здесь: resolve-правило и паритет полей).
- Перенос producers на научное представление (потребление блока
  `dataset` и слоя единиц в payload'ах) — SVIS-04/09/10.


## Дополнение SVIS-11.1 (03.12.2026)

Для четырёх browser CSV-карточек происхождение подтверждается серверным
catalog id/version/filename/SHA256. `authority="demo_catalog"` — отдельная
явная авторская декларация синтетических единиц/display name; ручной workflow
по-прежнему пишет `analyst`. Неизвестные единицы других демо не угадываются.
Валидированные декларации применяются до первого сохранения/промоушена и
переживают session JSON. Per-run source sidecar отделяет происхождение от
общего файла по content hash; run-restore читает исходный снимок.

Eager и lazy freeze используют один SavedVisualResponse. Новый result_ref
с `svis.source/2` учитывает dataset identity и column description values,
старый прямой ref без source_facts сохраняет прежнюю формулу. Dataset/column
снимок копируется глубоко; export не читает актуальные описания. Изменение
метаданных создаёт новую идентичность без переписывания истории.
