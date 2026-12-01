# SVIS-04 ADR — общие экранные primitives для научных представлений

Задача: `upgrade_science_visual.md` §6 SVIS-04. База: main@6cb9773 (SVIS-03).
Статус: Принято (реализовано в этой поставке). Дата: 01.12.2026.

## Контекст

План SVIS требует «общие presenters и FigureFrame» — экранную основу, которую
далее потребляют все семейства (SVIS-05…08) и печатный presenter (SVIS-10).
Контракт научного представления `pgv.scientific_presentation/1` (SVIS-01),
метаданные происхождения/единиц (SVIS-02) и временная геометрия (SVIS-03)
уже зафиксированы; экранных primitives, применяемых к графику/таблице/
матрице/карточкам без view-specific if-ов, до этой задачи не существовало.

## Решение

1. **Чистый presenter-слой** — `packages/ui/lib/scientificPresenters.ts`
   (версия `pgv.scientific_presenters/1`). Единственный канон:
   - единицы — XOR значение/причина, закрытый набор причин SVIS-01,
     человекочитаемые подписи причин (`UNIT_REASON_LABELS`);
   - числа — ru-формат, паритет `printLayout.formatNumberRu` гвардится
     общим корпусом в тесте; `precision=null` — без сфабрикованного
     округления; честное «—»/«значение неизвестно» вместо нуля;
   - время — явный UTC (`formatUtcInstant`/`formatIsoAsUtcMs`, канон
     SVIS-03: ISO без суффикса трактуется UTC ЯВНО), детерминированные
     лестницы тиков (`computeNumericTicks` 1/2/5×10^n,
     `computeTimeTicksMs` — канон шагов SVIS-03);
   - серии — один набор цветов/штрихов/маркеров для compact/expanded/
     print: hex ТОЛЬКО из светлой карты `chartVars` (fail-fast хелпер),
     паритет с `printTheme` гвардится тестом; ролевые штрихи
     actual/forecast/bounds/anomaly; явные hex-цвет/штрих/маркер серии
     уважаются, нераспознанные — честный откат к стилю роли;
   - лестница counts (`describeCountsLadder`) —
     input→valid→selected→displayed с раздельными причинами, XOR-пропуски
     как «неизвестно (причина)», сэмплинг семантически паритетен
     `printLayout.describeSampling`;
   - view-модели chart/table/heatmap/cards: значения producer'а
     передаются ОТДЕЛЬНЫМИ аргументами (значения не входят в
     presentation-контракт — identity у producers, SVIS-02/09).
2. **Компоненты** — `packages/ui/components/scientific/`:
   - `FigureFrame` — дословный колонтитул `platform_notice/1` (§5.4) из
     канона SVIS-01 (`PLATFORM_NOTICE_TEXT`; текст не дублируется) над
     КАЖДЫМ самостоятельным представлением; `FigureSection` — секция
     составной формы БЕЗ колонтитула (правило §5.4: составная форма
     получает один общий блок); caption/coverage/warnings видимы на
     экране (Tooltip — дополнительный источник); фокус с клавиатуры
     (tabIndex=0), aria-имя, текстовая альтернатива (sr-only таблица);
   - `ScientificChart` — общий линейный/точечный chart по view-модели:
     постоянные оси с единицами, легенда из реальных серий,
     `missing_policy=break` рвёт линию null-маркерами, `connect`
     соединяет ТОЛЬКО по явной декларации, `renderMode=points` — маркеры
     без соединяющей линии (`stroke="none"`), детерминированные UTC-тики;
   - `ScientificTable` — семантическая таблица: column-ID/порядок/
     заголовки с единицами/precision/NA; число сохраняется отдельно от
     текста (`data-value` + text); row identity — `th scope="row"`;
     NA — честный текст с причиной;
   - `ScientificHeatmap` — fixed domain, честный зажим со счётчиком,
     diverging требует center (без фабрикации середины), palette
     sequential/diverging/categorical, отдельный цвет+штрих NA,
     `null_policy=absent` не рисует ячейку, continuous/discrete legend;
   - `ScientificCards` — карточки с честными единицами/отсутствием.
3. **Гейт** — default `svis-primitives` (Jest, 62 теста) +
   `.github/workflows/svis_primitives.yml` (Ubuntu/Windows). Заодно
   честно отремонтирован дрейф docstring `local_gates.py`: строка
   «По умолчанию» не содержала `svis-dataset-meta` (упущение SVIS-02),
   добавлены `svis-dataset-meta` и `svis-primitives`.

## Альтернативы

- Миграция существующих экранов на primitives в этой задаче — отклонена:
  DoD прямо говорит «это ещё не миграция всех 92 сайтов», а трогать
  работающие экраны без SOURCE-приёмок семейств преждевременно (SVIS-05+).
- Python-зеркало presenter-слоя — отклонено: presenters живут в
  TS-рантайме и экрана, и печати (rendererCore/apps/print-renderer — TS);
  Python-потребителей нет. Паритет форматов экран/печать держится
  общим корпусом против `printLayout` в TS.
- Дублирование канонов форматирования — отклонено: время/числа канонизируются
  в presenters; `TimeSeriesLineChart` сохраняет поведение SVIS-03
  байт-в-байт до миграции SVIS-05 (переключение на presenters — явный шаг
  той задачи, тесты SVIS-03 не ослабляются).

## Последствия

- Новые модули НЕ экспортируются barrel'ом `packages/ui/index.ts` и не
  импортируются действующими runtime-путями → роуты/DTO/wire v1/DDL
  не меняются, пересборка образов VM не требуется.
- Новый Jest вне выборки print_jest pgv1314cert (не `packages/ui/print`
  и не `apps/print-renderer/src`) — каталоги сертификации не затронуты.
- Печатный presenter (SVIS-10) потребляет ТЕ ЖЕ view-модели и палитру —
  «один набор серий … для compact/expanded/print» выполняется структурно.
- Честные границы: DOM-пробы в jsdom с явными размерами (реальный
  Chromium в песочнице недоступен, ProcessSingleton EPERM); контраст
  первичного текста и штриховые различия проверяются на уровне
  фиксированных значений палитры; пиксельные приёмки — VM/native гейты.
- В `jest.tsconfig` strict:false: положительная ветвь boolean-дискриминанта
  не сужается (отрицательная сужается) — тесты отказов читают `error`
  через явное чтение поля, компоненты не полагаются на сужение.
