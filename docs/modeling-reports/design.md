# Modeling reports, 85dec67

Задача: читаемые научные отчёты всех остановок Modeling, переносы таблиц и
полные CSV/JSON из того же frozen ответа без повторного расчёта.

## Архитектура

* Единая versioned проекция отчёта: трассируемость (3 группы), кандидаты,
  baseline/backtest (OOF и сравнение), tuning, diagnostics, comparison,
  selection, model card, panel metrics. Табличные секции имеют стабильные ID.
* Tuning: сводка, параметры победителя, ВСЕ trials по одному на строку,
  folds и условия. Promoted backtest не разворачивается в пары field/value.
* Diagnostics: контекст/alpha, все тесты, пояснения отдельно. Comparison:
  компактные числовые колонки рейтинга, условия и полная матрица ошибок.
* Modern Modeling tables: колоночные полосы с повтором row identity;
  длинный текст — строки-продолжения без усечения; затем существующая
  measured pagination режет по целым строкам и повторяет thead. Другие
  научные и исторические форматы сохраняют старую ветку. Шрифты не уменьшаются.
* Одна кнопка экспорта, селектор результата PNG или «Полные данные CSV/JSON».
  Существующий POST /visuals получает format=data и отвечает ZIP (200).
  PNG сохраняет 202. Data mode не требует SVG, не создаёт job/artifact,
  использует те же authorization, selection allowlist и CAS проверки.
* ZIP: report tables CSV (все выбранные строки), source.json (полный frozen
  аналитический ответ, включая данные других моделей в этом ответе),
  metadata.json (view/selection/source/context/units), manifest с hashes.
  Структура source JSON сохраняется без изменения чисел/NA. CSV UTF-8 BOM,
  RFC-style quoting, потенциальные spreadsheet formulas экранируются; правило
  задокументировано, JSON сохраняет точный исходный текст.
* Старые immutable print inputs и версии сохраняются. Новый builder version
  гарантирует новые print keys; обе версии валидируются в Python и TS.

## Границы и риски

Не увеличивать лимиты 20 страниц/50 MiB/60s, не обрезать строки/модели,
не подменять отсутствующие значения нулями. Print report не является dump API:
опущенные технические массивы явно доступны в полном JSON. Все selected trials,
tests, metrics/matrix cells представлены без скрытого top-N.
Действительно большой отчёт по-прежнему может требовать фильтр/CSV/JSON;
экспорт данных ограничен отдельным бюджетом 50 MiB без частичной выдачи.
CSV формулы, чужой run, stale identity, фильтры, pagination coverage и legacy
совместимость — обязательные негативные проверки. Native Chromium в этой
сессии ранее заблокирован; новые native проверки передаются CI без заявления PASS.

## Проверка и поставка

TDD (unit projection, real HTTP archive, JS table bands/continuations, UI mode),
HTTP->compiled SSR corpus, native table coverage на разрешённом CI, renderer
build, web typecheck/build, source/index parity во временном INDEX, route map
semantic review и ARP08 parity. Не менять рабочий INDEX и не commit/push.
ZIP только изменённых/новых файлов, worklog и полный VM runbook: coherent
API/web/renderer build->capture->A/B->candidate->drain/apply->live.
