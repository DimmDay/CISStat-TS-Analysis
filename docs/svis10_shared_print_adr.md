# SVIS-10 — общий печатный presenter

База: main `89b382800ff3cf1d82fdc7b720457953bac1b819`. Дата: 02.12.2026.
Статус: реализация и локальная проверка; production/VM-сертификация не заявлена.

## Проектирование и границы

Python связывает frozen результат с печатным снимком. Он не загружает текущий
DataFrame, не вызывает GET научного endpoint и не пересчитывает статистику.
Compiled htmlWorker использует общие React-компоненты/чистые view models.
Chromium получает статический HTML, JavaScript выключен, сеть блокируется.
HTTP routes, worker settlement, reservations/ACL/CSRF, sandbox и лимиты не меняются.

Риски: смешение версий immutable history; несовпадение ID столбцов;
ложная шкала отрицательных матриц; зависимость ResponsiveContainer от browser
measurement; случайные SSR IDs; потеря HTML legend/notes; колонтитул, съедающий
место пагинации; обрезка крупных физических подписей у края SVG.

## Решение

1. Новый envelope имеет `print.presenter_version=pgv.print_presenter/2`,
   `platform_notice={version:platform_notice/1,text:<канонический текст>}`.
   Wire — `pgv.render_payload/2`. Схемы исторических snapshot сохраняются.
   Builder V01 — `visual_exports/3`, P01/P02 — `pgv.passport_documents/4`.
   Identity явно включает версию notice/presenter; время запроса не становится
   научным timestamp. Старые артефакты и ключи не переписываются.
2. Каждая wire-секция несёт `spec`: section_id/kind/title/axes/legend_ordering/
   units/table_headings/heatmap_scale/caption/notes из snapshot. Renderer
   сравнивает spec и shared content с frozen metadata до SSR. HTTP PNG/ZIP
   возвращают фактическую версию wire; readiness перечисляет обе поддержанные
   версии, сохраняя legacy payload_version. Native acceptance oracle принимает
   v2 только с matching presenter/notice; pixel/OCR checks не ослабляются.
   v1 остаётся на
   прежней ветке; наличие marker v2 в wire v1 отвергается.
3. `upload.chart.series` с принятыми единицами и gaps замораживает полный
   исходный DTO. Print вызывает **TimeSeriesLineChartBody** с числовыми
   dimensions, UTC scale, теми же points/gaps/scatter; ResponsiveContainer
   не участвует. Общий компонент имеет вариант внешних подписей осей для
   длинных единиц. Font 8.5 pt и отступы печати заданы явно; screen defaults
   сохранены. Фиксированный chart ID устраняет глобальный счётчик SSR.
4. Типизированная scientific chart-ветка использует ScientificChart и
   buildChartViewModel, включая реальные series styles/HTML legend. Это
   инфраструктура для SOURCE-семейств; автоматической миграции всех
   экранных Recharts на неё нет. Дубли t одной серии отвергаются, чтобы
   Map не затирал наблюдения. Upload scatter продолжает поддерживать дубли.
   Исправлена общая потеря null-маркера в scientific VM: пропуск сохраняет
   разрыв, не соединяется после нормализации. Счётчик missing сохраняется.
5. Таблицы канонизируются по фактическим columns/row IDs. Raw number, boolean,
   null отделены от оформления; units/precision/NA reason берутся из
   explicit descriptors, при отсутствии — unknown, без выдуманной единицы.
   Structured cell сохраняется как canonical JSON text. Лишние keys и
   несовпадающая ширина строки отвергаются. Square matrix получает отдельный
   столбец row label; одно поле не запрещено. Превью head/tail не дублирует
   перекрывающиеся исходные индексы и явно сообщает пропущенную середину.
6. Принятые missing coverage / feature-correlation adapters сохраняют
   соответственно [0,1] / [-1,1], center, palette, null policy и color policy.
   Экран и print используют общий sourceHeatmapColor: знак и цвета не
   инвертируются. Pearson/Spearman сохраняются из одного ответа, resolved
   method передаётся экраном и выбирается в frozen snapshot; старый
   Pearson-only результат не подставляется за выбранный Spearman. Отсутствие
   пары на экране — NA, не 0. Print использует общую heatmap VM и подписанную HTML
   матрицу; scale legend строится по заявленному domain/center, не по
   extrema наблюдаемой подвыборки. NA отличается от 0.
7. Другие frozen SVG остаются passthrough с исходными scientific paths и
   viewport; v2 передаёт их metadata/notes без пустой SSR-подстановки.
   При отсутствии реальных series styles не рисуются иллюстративные
   swatches: остаётся текст сохранённого порядка, исходные стили — в SVG.
   Преобразование этих семейств в shared charts требует их SOURCE, не
   реконструкции по DOM. Их научные шрифты данным изменением не исправлены.
8. Канонический notice — отдельный блок PrintPageFrame перед header,
   независимо от headerMode=none. Page-set clone переносит его на каждую
   физическую страницу, высота входит в измерение до fit. Он не scientific
   unit, не отдельный snapshot и не влияет на dedup паспортов.
9. Recharts закреплён в runtime dependencies renderer (2.15.4), Docker
   копирует общие source components. После prune проверяется require
   compiled renderer: случайная зависимость от web/dev packages не скрыта.

## Spike и приёмка

TDD RED: `scripts/svis10/protocols/red-python.txt`, `red-jest.txt` — новые
контракты отсутствуют на базе (ImportError/TS2307). Поведенческие GREEN:
C — четыре реальных столбца вместо несовместимых static headings;
D — signed domain/center/NA, без замены диапазоном наблюдаемых значений.
Проверены ID mismatch, ragged cells, frozen spec tamper и malformed models.

Native `scripts/svis10/run.py`: настоящий Python builder → compiled
htmlWorker в отдельном Worker → JS-off Chromium → PNG с pHYs 300 ppi.
Синтетические frozen facts, не результаты реального исследования.
Проверяются deterministic SSR и PNG bytes, кириллица, минимум 35.4167 px
у ticks/notice (8.5 pt), bounding boxes ticks внутри SVG, отрицательные
значения и NA, фактические штрихи двух серий, break на null, все table
columns, mixed, A4 portrait/landscape, unknown units, v1, настоящий overflow.
P01 с 60 метриками и двумя gaps: 4 страницы; P02 с 60 метриками: 3 страницы.
Каждая контрольная метрика встречается один раз, notice — по разу на странице.
Report: `scripts/svis10/protocols/chromium.json`. Локальный Chromium
143.0.7499.0 из отдельного test-only пакета; production pin1200 не изменён.
Host no-sandbox разрешён только тестовому launcher; VM sandbox не проверен.

## Ограничение для rollout и SVIS-11

**Новый полный шаблон не помещается в малый figure-landscape.** Нативная
проба намеренно проверяет отказ: slot405 px, content после добавления
внешних осей больше 700 px. Система не обрезает и не уменьшает научные
шрифты. A4 portrait/landscape проходят. Default profile, выбор A4 у каждой
кнопки и композиция с 35–40% графика относятся к SVIS-11 и здесь не меняются.
Поскольку существующие V01-кнопки могут выбирать figure по умолчанию,
публичный rollout новой ветки следует объединить с SVIS-11; иначе эти
экспорты получат 413. Это известное ограничение, не PASS production UX.
Старые v1 формы сохраняют прежний результат.

Не выполнены: live datasetup.ru, Docker build/prune на VM, UDS/sandbox
candidate/recreate, native Windows, PG16/18 и OCR каждого production PNG.
Снятые локальные PNG проверены визуально; это не сертификат всех семейств.

## Воспроизведение

Зависимости: Python3.12 + API/requirements-dev, Node22 + npm ci.

```bash
python scripts/local_gates.py --only svis-print,svis-primitives,svis-freeze,svis-upload-source --skip-install
# Явно выбрать установленный реальный Chromium; отсутствие — FAIL, не skip.
export CISSTAT_TEST_CHROMIUM_PATH=/absolute/path/to/chromium
python scripts/local_gates.py --only svis-print-native --skip-install
python scripts/auth06/check_routes.py
npm run typecheck:all
npm run build:all
```

GitHub Actions svis_print.yml: unit/Jest/build на Ubuntu/Windows; Chromium
на Ubuntu после явной установки. Native gate отдельный opt-in, не входит
в default без browser dependency. PGV1314 exact Jest catalog расширяется
реальными новыми case IDs, без wildcard или удаления старых.
