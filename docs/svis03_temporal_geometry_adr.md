# ADR SVIS-03 — Правильная временная геометрия, пропуски и панель

Дата: 01.12.2026. База: `main@728cd2c1` (SVIS-02). Задача: SVIS-03 из
`upgrade_science_visual.md` (§6 SVIS-03; пробы A/B §4; §5.1 «Время»,
«Подготовка и полнота»). Статус: принята поставка честной временной
геометрии входа временных графиков; маршруты HTTP не менялись.

## 1. Контекст и решение

До SVIS-03 `build_timeseries_points` (apps/api/chart_data.py) молча
отбрасывал строки с непарсимой датой/NaN-значением (`проба A`: 4 строки →
2 точки без сведений об исключённых), не различал дубли дат (`проба B`:
4 точки одной линии при двух сущностях на дату), а экранный компонент
строил категориальную ось Recharts по ISO-строкам — неравные интервалы
времени рисовались равными. Разрывы не обнаруживались вовсе.

**Решение — точки изменения по плану (chart_data, DTO, session route,
экранный компонент):**

| Сущность | Решение | Файл |
|---|---|---|
| Числовая ось | `points[].t` = epoch-ms UTC при прежнем `x` (ISO); наивные даты = UTC, tz-aware → tz_convert("UTC") | `chart_data.py::_epoch_ms_utc` |
| Лестница counts | `input_count` → `valid_count` → `displayed_count`; причины исключений `excluded_bad_date` / `excluded_missing_value` / `excluded_non_finite_value` — сумма сходится с input | `chart_data.py`, `schemas.py`, `routers/session.py` |
| Единицы времени | `time_kind ∈ {year_only, date_only, datetime, tz_aware, unknown}` — детекция по фактическому паттерну валидных дат, без фабрикации | `chart_data.py::_detect_time_kind` |
| Разрывы | ЯВНОЕ правило `интервал > 1.5 × медианный интервал` (`GAP_RATIO_THRESHOLD`, `MIN_INTERVALS_FOR_GAP=2`); `gaps[]` отдельны от `points` — frozen-слой получает только подлинные наблюдения; правило сообщается (`gap_rule`, `median_interval_days`) | `chart_data.py::_detect_gaps` |
| Дубли/панель | `duplicate_date_count` / `duplicate_row_count`; `render_mode: "line"|"scatter"` — при дублях точки без соединения, среднее НЕ вычисляется, разрывы НЕ объявляются (частота не подтверждена без entity-семантики) | `chart_data.py`, `TimeSeriesLineChart.tsx` |
| LTTB | границы gap (последняя до разрыва / первая после) в forced extras наряду с min/max/IQR; честные `lttb_kept_count` / `forced_extra_count` | `chart_data.py` |
| Сортировка | стабильная mergesort — детерминированный порядок строк одной даты | `chart_data.py` |
| Экранный рендер | `XAxis type="number"` по `t`, детерминированные UTC-тики (`computeUtcTicks` + `formatUtcAxisLabel`, без `toLocaleDateString`); разрыв линии через null-маркер отрисовки (`buildPlotData`, `connectNulls=false`); scatter-режим (`dot` без stroke); честный бейдж `describeCounts` | `TimeSeriesLineChart.tsx` |
| Гейт | `svis-temporal` (unittest unit+API, Jest; Ubuntu/Windows) | `scripts/local_gates.py`, `.github/workflows/svis_temporal.yml` |

## 2. Ключевые проектные решения и их основания

1. **t остаётся рядом с x, не вместо.** Прежняя форма ответа
   (ISO-строка `x`) сохранена — фронты/frozen-слои не ломаются; числовая
   ось оптичивается на фронте. Fallback `parseIsoAsUtcMs` для старых
   данных трактует ISO без суффикса как UTC ЯВНО (Date.parse без Z парсит
   локально — недопустимый TZ-сдвиг).
2. **points без служебных null.** Null-маркеры разрывов вставляются
   только в отрисовке (`buildPlotData`), потому что `points` попадают в
   frozen `visual_result` через `_timeseries_data` — подлинные наблюдения
   не смешиваются с артефактами рендера (§8 «frozen не дополняется»).
3. **Разрывы — отдельный факт, не точки.** Границы gap — подлинные
   соседние наблюдения с честным интервалом и отношением к медиане;
   при < 2 интервалов правило не определено → `gaps=[]`,
   `gap_rule=null` (честное отсутствие утверждения, не ноль и не
   выдумка). При дублях дат разрывы не объявляются: медиана интервалов
   панельных данных не имеет частотной семантики.
4. **Scatter при дублях — отказ от единой линии, не выбор за аналитика.**
   План запрещает неявную среднюю и соединение разных сущностей; выбор
   записи/подтверждённая агрегация требуют entity-семантики и принимаются
   в последующих задачах (SVIS-05/08). Сырые точки остаются сырыми.
5. **UTC-тики — собственная лестница шагов** (`computeUtcTicks`):
   детерминированно, независимо от TZ машины; `scale="linear"` по ms
   надёжен в Recharts 2.15.4 (scale="time" тянет локальное время d3).
6. **Старые научные kernels не тронуты** — изменился только
   presentation-слой (`chart_data` докстринг «presentation-логика»
   соблюдён); decomposition/EDA/forecast данные не затрагивались.

## 3. Несовместимости и границы

- **DTO аддитивен**: `TimeSeriesPoint.t`, `TimeSeriesGap`, новые поля
  `TimeSeriesResponse`. Прежние ключи (`original_count` = валидные после
  очистки — прежняя семантика) сохранены. `response_model` теперь
  сериализует `t` — старые клиенты, читающие только `x`, совместимы.
- **Бейдж UI изменил текст** («8 точек» → «Показано 8 из 8 точек») —
  выровнен с существующим форматом «Распределения» (SamplingBadge); два
  теста UPLOAD-RECOMP-2-FIX обновлены на regex без ослабления инварианта
  (счётчик точек после ре-фетча).
- **Честная граница**: «браузерный тест x-spacing» — реальный DOM-рендер
  Recharts в jsdom с явными размерами (Chromium в песочнице недоступен,
  ProcessSingleton EPERM); пиксельные приёмки остаются за VM/native
  гейтами. Это не production-certification и не полная PGV-CERT.
- **Decoder правил**: gap-детекция предполагает, что между соседними
  точками данных «ничего нет» — для нерегулярных рядов каждый большой
  интервал честно помечается разрывом (данных действительно нет).

## 4. Проверки

- TDD RED: `scripts/svis03/protocols/red_evidence.txt` (ImportError
  GAP_RATIO_THRESHOLD), `red_evidence_api.txt` (6 KeyError аддитивных
  полей). GREEN: unit 39/39, API 8/8, Jest 11/11
  (включая x-spacing 1:8:10), `green_evidence_*.txt`.
- Регрессии: test_chart_timeseries_decomposition, test_timeseries_
  decomposition (90), test_pgv03_producer_adapters, test_pgv10/11/12
  (120), test_auth09_visual_export + test_upload (7), typecheck:all,
  полный Jest (3075: 3069+2 suite-рестартов средовых SIGKILL →
  индивидуально 33/33; 2 ассерта честно обновлены). Роуты: actual 288 =
  inventory 288, bindings 292, entries 678, added/missing=[].
- AUTH-00: fingerprints обновлены `inventory.py --write`; counts не
  изменились (новых discovery-surfaces нет).
