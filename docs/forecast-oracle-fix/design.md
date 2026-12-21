# Forecast native oracle fix — 21.12.2026

Base: 8559648 («Forecast chart landscape reflow»); получена по прямой указанию
тимлида (sync разрешён правилами AGENTS.md, коммит/пуш запрещены).

## Симптом (GitHub CI)

`svis-sheet-native`: FAIL — `scripts/forecast_exports/verify_native.py`, exit 1:

```
forecasting.forecast.chart-figure-landscape.json -> render_content_overflow:
indivisible row/block or header
```

## Гипотеза коллеги (расследование) — ПОДТВЕРЖДЕНА полностью

Проверено нативно в Chromium 143 (Chrome for Testing, бинарник из штатного
кэша playwright-core 1.57; фикстуры пересобраны текущим кодом базы):

1. **Отказ воспроизведён** на той же фикстуре
   `forecasting.forecast.chart-figure-landscape.json` тем же кодом ошибки
   (`render_content_overflow: indivisible row/block or header`) — протокол
   `scripts/forecast_oracle_fix/protocols/red-native.txt` (exit 1 на pre-fix
   оракуле; отказ совпадает с CI байт-в-байт по форме).
2. **Новая A4 landscape прошла**: `chart-a4-landscape` — pages:1, passed (и в
   CI, и локально).
3. **Диагностика `legacyForecastOverflow=false` не была воспроизведением**:
   ветка удаляла `shared_chart`, но не восстанавливала `svg_xml` в wire-секции
   (в новой поставке wire несёт только `shared_chart`, `svg_xml` пуст).
   Renderer печатал unwired placeholder «научная геометрия не приложена… график
   не фабрикуется» (`print-chart-unwired`, svg.recharts-surface: 0), отказа не
   возникало — протокол `probe-unwired.txt`. Это ошибка прошлой поставки
   (ветка введена в 8559648).
4. **Исправленная репродукция**: точный `screen_svg` из frozen snapshot
   (`snapshot.display.sections[0].screen_svg`, 149 байт диагонального SVG из
   fixtures.py) восстанавливается в legacy wire (тот же путь, которым
   `_snapshot_section_svg` строил wire до поставки reflow). Историческая
   подпись подтверждена: **два album RED** (figure-landscape и a4-landscape
   отказывают `render_content_overflow`) **при portrait PASS** — протокол
   `probe-legacy-restore.txt` (frozen-svg-print-width 1069/1629px; запас
   отказов 370.9px на a4-landscape и ~730px на figure-landscape, запас
   прохождения portrait 1082.6px — подпись устойчива к разбросу шрифтов).

## Корневая причина отказа нового пути на compact (замер 21.12.2026)

Рамка научного листа на профиле figure-landscape (2400×1500px @300ppi) съедает
~1160px (платформ-нотис + header-мета 482px + подвал 208px + поля 283px) —
слот контента **339.5px**. Секция графика — неделимый `data-print-keep` атом
552.8px = reflow-график 420px + честные подписи 132.8px (3 строки
PRINT_TYPE_SCALE.small×1.25). Переполнение 213px → честный
`render_content_overflow`.

Контракт прошлой поставки «график проходит все три профиля» для compact
**физически недостижим**: оракул самой поставки требует полноширинный график
`height>300` (`'full width reflowed forecast'`), а слот допускает ≤~206px;
ужатие графика до влезания даёт площадь построения ~6px при текущей структуре
отступов recharts (margin.top/XAxis = 2×small) — фиктивная «читаемость»,
запрещённая принципом «неполнота не подменяется нулями».

## Решение — исправление оракула (единственная точка изменения кода)

`scripts/forecast_exports/chromium.cjs`:

1. **Честная legacy-репродукция**: берёт точный `screen_svg` из frozen
   snapshot, ТРЕБУЕТ его наличия (`assert` — отсутствие = FAIL, а не
   молчаливая заглушка), восстанавливает `legacy.sections[0].svg_xml`,
   валидирует legacy wire и утверждает историческую подпись
   `refused === (profile_id!=='a4-portrait')` — два album RED при portrait
   PASS на тех же frozen фактах.
2. **Компактный отказ — честный для любого вида**: классификация отказа
   возвращает поведение до поставки (`profile_id!=='figure-landscape'||!code`
   → throw) — `render_content_overflow` на compact легален для любого вида,
   включая график Прогноз; отказ на A4 — всегда FAIL. Прогресс поставки
   сохранён: на обоих A4-профилях график обязан проходить с ассертами
   полноширинного reflow и отсутствия screen SVG.
3. **Защита от заглушечных отказов** (зеркало найденного дефекта): компактный
   отказ графика засчитывается только при наличии на отказавшей странице
   реального полноширинного reflow-графика (единственный restore-сёрфейс,
   `svg.recharts-surface` >1900×300), без `print-chart-unwired` и без
   `frozen-svg-print-width`.

Продуктовый код (apps/, packages/ui) не меняется; Python-билдеры/wire не
меняются; лимиты/сандбокс не меняются.

## TDD и регрессия

`tests/unit/test_forecast_oracle_fix.py` (6 тестов, паттерн пиннинг-теста
test_neural_runtime_pins): RED 5/6 против pre-fix оракула
(`protocols/red-unit.txt`), GREEN 6/6 после исправления
(`protocols/green-unit.txt`). Нативная подпись legacy-репродукции и guard
защищают от повторения дефекта прошлой поставки. Тест включён в гейт
svis-modeling (scripts/local_gates.py).

## Роуты (AUTH-00/AUTH-06)

API-роуты не затронуты: AUTH-06 `{"status":"ok","actual_api":293,
"inventory_api":293,"added":[],"missing":[]}`; AUTH-00 INDEX-parity ok
(613 discovery surfaces); инвентарь обновлён `--write` (штатная процедура для
изменения reviewed-исходников), новый тест-файл добавлен в reviewed_sources
по паттерну прошлой поставки. Изменённые файлы: scripts/forecast_exports/
chromium.cjs и scripts/local_gates.py — оба уже в reviewed_sources.

## Отвергнутые альтернативы

- Ужимать график под compact (~150px) — фиктивная читаемость, противоречит
  ассерту `height>300` самого оракула прошлой поставки и честному отказу.
- Менять рамку научного листа (ScienceSheetContents) под compact — платформенное
  изменение затронет отказы всех остальных видов на compact (panel_chart,
  sensitivity и др.) и их контракты — вне скоупа, высокий риск.
- Возвращать `svg_xml` в wire продакшн-билдера — дублирование проекции,
  противоречит замыслу shared_chart forecast/1.
