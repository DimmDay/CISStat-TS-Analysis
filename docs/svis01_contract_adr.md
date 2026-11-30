# ADR SVIS-01 — Контракт научного представления и правила оформления

Дата: 30.11.2026. База: `main@7d027f3c…`. Задача: SVIS-01 из
`upgrade_science_visual.md` (§5.1, §5.4, §6, §8). Статус: принята
контрактная поставка; runtime, wire-форматы v1, маршруты и DDL не менялись.

## 1. Контекст и решение

`upgrade_science_visual.md` §5.1 требует единое версионированное типизированное
описание научного представления (рабочее имя `ScientificPresentation/1`),
§5.4 — дословный обязательный колонтитул платформы с versioned identity.
SVIS-01 фиксирует **окончательные имена, размещение и правила совместимости**;
это контрактная задача — интеграция presenters и перевод producers выполняются
в SVIS-04/09/10, без изменения поведения текущих поставок.

**Принятые имена и размещение:**

| Сущность | Значение | Источник истины |
|---|---|---|
| Схема контракта | `pgv.scientific_presentation/1` (convention `pgv.<name>/<int>`) | `packages/ui/print/scientificPresentation.ts` |
| Версия контракта | `contract_version: "1"` | тот же модуль |
| Колонтитул | `platform_notice/1`, текст 267 символов дословно из §5.4 | константы `PLATFORM_NOTICE_*` |
| JSON twin | `config/scientific_presentation.json` | генератор `scripts/svis01/export_contract.ts` |
| Python зеркало | `apps/api/scientific_presentation.py` (чистый stdlib) | — |
| Общий корпус фикстур | `tests/fixtures/scientific_presentation/*.json` + manifest `expected.json` | — |
| Тесты | Jest `packages/ui/print/scientificPresentation.test.ts` (47), unittest `tests/unit/test_svis01_contract.py` (29) | гейт `svis-contract` |

Паттерн повторяет действующие `pgv.visual_registry/1` и `pgv.print_schema/1`:
TS-модуль — источник истины → генерируемый JSON twin → Python-зеркало →
двойной паритет-оракул на общем корпусе фикстур. Никаких схемных библиотек
(zod/ajv/pydantic) не вводится — hand-rolled валидаторы со стабильными кодами,
как в PGV-01.

## 2. Правила обязательности (сводка)

Полный перечень — в валидаторах; здесь — решения, требовавшие выбора:

1. **Обязательность по kind.** `chart` → непустые `series` и `axes`, `legend`
   либо с непустым `ordering`, либо с явной причиной (одиночная подписанная
   линия — прямая подпись вместо легенды, §5.3); `table` → ≥1 колонка;
   `heatmap` → домен/центр/палитра/NA-политика/размерности; `cards` → ≥1
   карточка. Чужие kind-секции запрещены (`SP_V004`). `displayed_points`
   обязателен для всех kinds (значение или причина).
2. **XOR «значение/причина».** Строгий для единиц (`SP_V005`, причины —
   закрытый набор `dimensionless/unknown/not_applicable/legacy_unknown/
   producer_not_reported`, `SP_V006`), временных отметок (`SP_V017` + формат
   ISO-8601 `SP_V016`) и identity-refs. Generic-XOR (`SP_V034`) для
   датасет/признак/политики/диапазонов: неизвестность обязана быть объяснена,
   а не промолчана. Геометрические декларации (`domain`, `scale`,
   `precision`) — опциональны: отсутствие декларации отличается от
   неизвестности и не требует выдуманной причины.
3. **Лестница counts.** `input_rows ≥ valid_pairs ≥ selected_rows ≥
   displayed_points` по известным соседям (`SP_V014`); отрицательные —
   `SP_V030`; отрицательные значения из лестницы исключаются (их ловит
   `SP_V030`). Знаменатели долей таблицы — явные ссылки на колонки
   (`SP_V032`).
4. **Canonical IDs.** `^[a-z][a-z0-9_-]*$` для серий/осей/колонок/карточек
   (`SP_V028`), уникальность (`SP_V009`), `view_id` — каноническая форма
   реестра. `legend.ordering` ссылается только на существующие series id
   (`SP_V010`).
5. **Отличия по §6 SVIS-01.** Цель исследования (`research_object.goal`)
   отделена от показанного признака (`feature_column`); структура
   (`univariate/panel/unknown`) отделена от scope экспорта
   (`demo/research/passport/comparison`); панель требует entity-колонку и
   выбранные сущности (`SP_V033`); интерполяция линии отделена от
   статистического сглаживания — `interpolation: monotone` требует явного
   пояснения (`SP_V031`); прогнозные роли (`forecast/interval_lower/
   interval_upper`) — отдельные роли серий, observed/selected диапазоны —
   разные поля.
6. **Колонтитул §5.4.** `platform_notice` — обязательный блок; версия и
   текст сверяются посимвольно с каноном (`SP_V007`). Один источник текста:
   TS-константа → twin → фикстуры; Python сверяется с twin (паритет-тест).
7. **Безопасность описания источника.** DSN/SQL/локальные пути в
   `source_description` отвергаются (`SP_V023`) — прообраз правила SVIS-02
   «в export нет DSN/локальных путей».
8. **Strict fields.** Неизвестные поля на любом уровне отвергаются
   (`SP_V027`) — malformed payloads не проходят молча; расширение контракта —
   только новая версия схемы.

## 3. Совместимость legacy v1

`read_legacy_visual_result_v1` и `read_legacy_print_snapshot_v1` читают
действующие `pgv.visual_result/1` / `pgv.visual_print_snapshot/1` явно:
возвращают `mapped` (только факты источника) и `unresolved` (пути, которые
legacy не записывает, с причинами). Гарантии, проверенные тестами:

- ничего не фабрикуется: нет синтетических series/axes/legend, имён датасета,
  context/revision, структуры, counts, колонтитула;
- `identity.data_digest.subject = "result_slice"` — снимок честно маркирует,
  что хеширован срез результата, а не байты датасета (фикс F17 на уровне
  контракта);
- технический `subtitle` сайта реестра не подменяет имя датасета;
- колонтитул legacy-документам не добавляется задним числом (§5.4 п.3);
- `mixed` renderer-kind остаётся unresolved до решения SVIS-04/10 о разбиении
  составных форм.

Обратная совместимость: существующие v1 payload'ы не переписываются и не
валидируются новым контрактом в runtime; новая валидация включается только
там, где SVIS-02+ начнёт переносить producers на научное представление.

## 4. Wire/schema/version, DDL, AUTH-00

- **Wire/schema/runtime:** не меняются. Новые файлы не импортируются
  действующими runtime-путями API/web/renderer; поведение обеих оболочек и
  print-конвейера идентично.
- **DDL:** не требуется — контракт не вводит таблиц.
- **Новые HTTP маршруты:** не требуются (§6 SVIS-01: «новые HTTP routes
  только при доказанной необходимости» — такой необходимости нет).
- **AUTH-00:** новых discovery-surfaces нет — inventory перечитан, счётчики
  прежние (678 entries, 288 API, 292 bindings реестра). Обновлены только
  source fingerprints (новые файлы, `scripts/local_gates.py`) и
  `reviewed_sources` (+3 контрактных файла); `inventory.py --check` PASS,
  unittest `test_auth00_*` 63/63.
- **CI/гейты:** новый default gate `svis-contract` (+ `.github/workflows/
  svis_contract.yml`, Ubuntu/Windows), зарегистрирован первым в `GATES`,
  docstring/`local_gates.md` обновлены.

## 5. Ограничения и зависимость от SVIS-00

SVIS-00 (полная матрица 92 сайтов и подвидов) этой поставкой не выполнен.
Контракт не зависит от конкретной сцены на уровне схемы, но **полная
обязательность по подвидам** (ACF/PACF-вкладки, mixed-секции, паспортные
состояния) остаётся открытой до SVIS-00 и будет уточняться совместимо
(generic-XOR и закрытые наборы позволяют добавлять требования только новой
версией `pgv.scientific_presentation/2`). Фикстуры покрывают четыре kind и
правила §8 (units/counts/шcales/selection/notice), а не все сцены реестра.

## 6. Проверки поставки

- RED→GREEN: Python 29 PASS (после RED на отсутствующем модуле), Jest 47 PASS
  (после RED на отсутствующем модуле); общие фикстуры, идентичные коды.
- Согласованность источников: текст колонтитула извлечён программно из §5.4
  и сверен byte-exact между спецификацией, TS, Python и twin (267 символов,
  один ASCII-дефис, без точки в конце).
- `npm run typecheck:all` PASS; смежные регрессии: `printSchema.test.ts`,
  `visualExportRegistry.coverage.test.ts`, `backendPayload.test.tsx` (69 PASS),
  `tests/api/test_pgv01_print_schema.py` (35 PASS), `test_auth00_*` (63 PASS),
  `inventory.py --check` PASS.
- Новый гейт локально: `python scripts/local_gates.py --only svis-contract
  --skip-install` PASS.
