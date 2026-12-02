# SVIS-06 ADR — источники «Валидация» и «Предобработка»

Задача: `upgrade_science_visual.md` §6 SVIS-06. База: main@12e0e6e (SVIS-05).
Статус: Принято (реализовано в этой поставке). Дата: 02.12.2026.

## Контекст

Этап B «Источник пилот» закрыт SVIS-05 на остановках «Загрузка» и демо
Навигатора. Остановки «Валидация» и «Предобработка» оставались
неэталонными (находки плана §4 и DoD §6 SVIS-06):

- единицы признака на графиках остановок Предобработки не показывались
  вовсе — слой SVIS-02 не доходил до этих экранов;
- before/after (стабилизация дисперсии, масштабирование) молча меняли
  шкалу: степенные/логарифмические преобразования и нормировка НЕ
  наследуют исходные единицы, но оси не сообщали об этом; факт парной
  выборки «до/после» нигде не назывался;
- спектральные оси показывали «частота»/«Период ≈ N» без единиц, хотя
  факт шага дискретизации известен из ответа producer'а
  (pandas frequency-алиас либо порядок строк);
- окно скользящей σ вычислялось диагностикой (rolling_window), но на
  экране не сообщалось;
- «Валидация»: источник правил/порогов (rule_source/mode) жил в данных,
  но не выводился; знаменатель (пропуски не считаются нарушениями —
  контракт engine.py total_count=notna().sum()) не назывался; примеры
  (backend cap head(5) уникальных) выдавались за сам факт без честного
  cap;
- тепловая карта покрытия пропусков красила отсутствующий ключ бина как
  0% (идеальное покрытие) — «0 и NA смешаны» (DoD);
- frozen срезы остановок не несли unit-факты — печатная сторона
  SVIS-09/10 не получала self-describing источник.

## Решение

1. **Backend-модуль честных метаданных** `apps/api/scientific_preprocessing_meta.py`
   (чистый stdlib, детерминированный, без состояния):
   `transformed_units_decl` (степенные/логарифмические шкалы — честная
   `not_applicable`, исходные единицы не наследуются; без
   преобразования — None), `scaled_units_decl` (нормировка — факт
   безразмерности), `frequency_units_decl`/`period_units_decl`
   (фактический шаг дискретизации: распознанный алиас → «цикл/<шаг>» и
   родительный падеж; row_order → «цикл/наблюдение»/«наблюдений»;
   нераспознанный алиас — честное unknown), `validate_units_decl`
   (XOR {value}|{reason}, закрытый набор причин SP_UNIT_REASON_TOKENS
   контракта SVIS-01), `paired_sample_line`/`rolling_window_line`/
   `variance_scale_note`/`scaling_scale_note`. Неизвестный
   метод/алиас — fail-closed ValueError, выдуманных единиц нет.
2. **Конверты остановок** (schemas.py, аддитивные поля): variance
   (`units`, `transformed_units` из фактического selected_method),
   smoothing/stationarity/spectral/scaling/feature_generation/
   decomposition (`units`; spectral+smoothing — также
   `frequency_units`/`period_units`), outlier line/histogram/density/
   boxplot (`units`). Заполнение — доверенный слой SVIS-02
   (`_trusted_units_out`), факты шага — `frequency_axis_facts`.
3. **Producer-адаптеры** (visual_producers.py): перенос unit-фактов
   конверта в frozen срезы `_variance_series/_variance_rolling/
   _variance_distribution/_smoothing_profile/_stationarity_overview/
   _spectral_periodogram/_feature_eng_overview/_scaling_overview/
   _preprocessing_decomposition_series/_outlier_series_profile_mixed`
   через честный `_envelope_units` (legacy-ответы без поля — отсутствие,
   не фабрикация). SVIS-09/10 получают self-describing источник.
4. **Presenter-слои** (TS, чистые, детерминированные):
   `pgv.scientific_preprocessing_source/1`
   (packages/ui/lib/scientificPreprocessingSource.ts) и
   `pgv.scientific_validation_source/1`
   (packages/ui/lib/scientificValidationSource.ts) — зеркала backend-
   строк; общий корпус фикстур
   `scripts/svis06/fixtures/{preprocessing,validation}_source_fixtures.json`
   валидируется РЕАЛЬНЫМИ функциями (Jest) и
   tests/unit/test_svis06_preprocessing_meta.py (Python-сторона).
5. **Экран** (честные минимальные диффы, без миграции всех 92 сайтов):
   variance — подписи осей до/после с единицами и фактом метода,
   строка парной выборки (`variance-paired-sample`), строка окна
   скользящей σ, ось методов «Score нестабильности (0–100)»;
   smoothing — оси «Значение»/«y − smooth» с единицами, ось частоты
   спектра из факта шага; spectral — заголовок оси частоты и подпись
   периода с единицей (известное значение — единица, причина — без
   псевдо-единицы); scaling — строка безразмерности; stationarity/
   feature_eng/decomposition — subtitle единиц + ось Y; outlier
   line/histogram/density — подписи осей, boxplot — строка единиц;
   ValidationCheckChart — строка источника правил/порога и ось
   «Нарушений»; ValidationRangeOverview — строки источника правил и
   знаменателя; PreprocessingMissingOverview — подпись примеров с
   явным cap; PreprocessingMissingVisualizations — NA ≠ 0 в матрице
   покрытия (отсутствующий ключ — нейтральная рамка и «нет данных»).

## Совместимость и роуты

- Роуты НЕ затронуты: ни одного нового URL/метода/параметра; прежние
  статусы ошибок сохранены контрактными тестами (404/422). Все поля
  ответов аддитивны с дефолтами — старые клиенты читают прежние поля.
- Wire `VisualResult/1` не расширяется; freeze-мост PGV-03 получает
  расширенные payload — валидатор envelope допускает (проверено
  регрессиями pgv02/03/10/11).
- Фактическая ASGI-сверка: actual 288 = inventory 288, added/missing
  пусты относительно карты (4 framework-роута FastAPI docs/openapi
  классифицированы kind=framework).
- Пересборка образов на VM ТРЕБУЕТСЯ: изменён runtime api
  (apps/api/*.py) и web-бандл (packages/ui компоненты в
  standalone/embedded); renderer/postgres/caddy не менялись.

## Границы (честные)

- Печатная композиция (оси/легенды печатных V01 этих семейств) —
  SVIS-10/11: эта поставка делает frozen срезы self-describing, но не
  меняет printLayout.
- UI-поверхность ручного описания единиц и HTTP-поле декларации —
  отдельная поставка (слой SVIS-02 существует, маршрут не вводился).
- EDA-семейство и задачи — SVIS-07; паспорта — SVIS-16.
- Реальный Chromium в песочнице недоступен (ProcessSingleton EPERM):
  DOM-пробы в jsdom с явными размерами (прецедент SVIS-03/04/05),
  пиксельные приёмки — VM/native гейты SVIS-12/13.

## Следствия

- Требования §6 SVIS-06 закрыты построчно (SOURCE-акт
  `scripts/svis06/source_act.md`); гейт `svis-validation-preprocessing`
  держит контракты (unittest + 3 Jest-сюиты); зеркальный CI
  `.github/workflows/svis_validation_preprocessing.yml`.
- SVIS-07…08 потребляют тот же паттерн; SVIS-09/10 получают
  unit-факты в frozen срезах без повторного чтения.
