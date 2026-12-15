# Предобработка: «Скачать PNG» — job в очереди падал («Не удалось создать PNG»)

База: f5e575a12b30b4426ff1426196ad6de72663bc9c. Проектирование до кода.

## Воспроизведение и причина

Реальный multipart demo (forecast_monitor_n150) → все остановки вкладки
«Предобработка» (eager freeze каждой) → POST
/v1/documentation/runs/{run}/visuals точным запросом текущих кнопок
(view_id + profile_id; графики — с screen_svg, таблицы — без; identity из
visual-sources; дата сессии выбрана, иначе кнопка заблокирована UI): все
17 view дают 202, job в очереди. Worker payload builder
(build_print_render_payload_from_basis, тот же код, что у реального
воркера) падает ровно на двух видах:

- preprocessing.missing.overview («Пропуски»),
- preprocessing.outliers.overview («Выбросы»),

с PrintRenderPayloadIncomplete missing_section_content → терминальный
failed с error_code missing_section_content → UI «Документы
исследования/Визуализации» показывает «Не удалось создать PNG»
(PrintDocumentsPanel: state=failed, код вне render_content_overflow /
export_too_large). Остальные 15 view проходят сборку payload и
детерминированный SSR скомпилированного htmlWorker
(validateRenderPayload + renderHtmlInWorker, scripts/pgv_png_ssr/
verify_ssr.js) — включая mixed-сайты, html_heatmap и html_cards.

Причина: frozen срезы `_missing_profile_table` / `_outlier_profile_table`
не несут канонической табличной формы. Ключ `columns` в них — список
профилей-словарей (MissingProfileItemOut / OutlierProfileItemOut), ключа
`rows` нет. Поэтому prepare_shared_snapshot._table() → None
(shared_table не строится) и секционный resolver
section_content_from_visual_result → _table_content() → None →
missing_section_content (§3.6: неполнота не фабрикуется). Это тот же
класс дефекта, что у девяти таблиц «Валидации» (исправлен в 59849989,
класс ValidationCheckPrintTables), но у этих двух продюсеров экранная
таблица строится из профилей колонок, а не из items.

Сценарий без выбранной даты сессии даёт честный 409 source_unavailable
(refs не фабрикуются) — отдельный класс поведения, не входит в этот
дефект (кнопка PNG требует даты; у пользователя дата была выбрана, job
уходил в очередь).

## Решение и границы

Только apps/api/visual_producers.py — паритет с валидационным фикс
59849989:

- `_missing_profile_table`: прежние ключи среза сохранены (summary,
  row_histogram; чтение истории не меняется), список профилей колонок
  переименован `columns` → `column_profiles` (конфликт с канонической
  формой; runtime-потребителей прежнего ключа нет). Добавлена каноническая
  печатная таблица, ЗЕРКАЛЯЩАЯ показанный экран (PreprocessingMissingOverview):
  колонки Колонка/Тип/Пропусков/Статус/Рекомендация; ячейка «Пропусков» —
  «N (P%)» / «N (—)» как pctLabel экрана; статус — «Найдены проблемы» /
  «Пройдено»; рекомендация — та же карта стратегий, что на экране;
  notes — показанные сводки (колонок/строк, всего пропусков, строк с
  пропуском), None-доли — без выдуманных процентов.
- `_outlier_profile_table`: симметрично (column_profiles; колонки
  Колонка/Выбросов/Границы метода/Статус/Рекомендованный метод; границы —
  «l … h» с двумя знаками или «—»; карта методов экрана; notes — метод,
  числовых колонок, всего выбросов, затронуто колонок).
- column_specs — форме валидационного фикса (_table_spec: type/units/
  precision/na_reason), чтобы shared_table собирался и shared-печать
  несла подписи экрана.
- Пустой список профилей → каноническая форма не добавляется (честный
  отказ, как _type_profile_table при пустом type_profile).

Не меняются: HTTP/DTO/schemas/routes/SQL/guards/квоты/renderer/UI,
snapshot-контракт, дата-захват (f5e575a1), история/старые VisualResult.
Никакой науки на export; labels — детерминированные карты frozen enum,
те же строки, что рисует экран.

## Проверки и риски

- RED: новые тесты в существующем tests/unit/test_svis06_preprocessing_meta.py
  (класс PreprocessingOverviewPrintTables, входит в gate
  svis-validation-preprocessing и CI Ubuntu/Windows): зеркало экрана
  (labels/статусы/форматирование «—»/границы), сохранение прежних ключей,
  пустой профиль, и прямая регрессия потребителя — print_presenter._table
  строит shared_table, section_content_from_visual_result находит
  каноническую форму (то место, где падал render job).
- GREEN: сквозной прогон всех 17 view Предобработки через реальный
  upload → остановки → export → worker payload builder (репродукция) +
  скомпилированный htmlWorker SSR по всем дампам wire.
- Гейты: svis-validation-preprocessing, svis-print, svis-sheet,
  pgv-png-overflow, pgv-png-ssr, auth00 (fingerprints изменённых
  reviewed-источников: visual_producers.py, test_svis06), check_routes
  (AUTH-00: роуты не затронуты, 687 entries), полный jest и pgv1314cert
  (новых Jest-кейсов нет — каталог не меняется).
- Риски: переименование ключа среза (проверено — runtime-потребителей
  нет, тесты не фиксировали прежний ключ); displayed_rows science-метки
  для этих двух видов станет len(rows) (честное число строк печатной
  таблицы, паритет остальным табличным видам).

## Поставка и VM

Только changed/new пути текущего исправления, полный worklog15, manifest,
pack helper, raw RED/GREEN/SSR/gates протоколы, design/delivery. ZIP:
exact members/CRC/bytes, clean overlay на точной базе. Нужен coherent
API/web/renderer release по regular_release/08_december_2026.md после
commit/зелёного CI тимлида; команды на VM по одной, без secrets dump,
новых миграций, issue/credit, reset/requeue/refund исторических
uncertain. Приёмка: новая Предобработка → PNG «Пропуски» и «Выбросы»
открываются; старые frozen документы ретроспективно не исправляются.
