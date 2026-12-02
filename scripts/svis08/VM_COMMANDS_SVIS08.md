# VM_COMMANDS_SVIS08 — Источники моделирования и прогнозирования

Изменены runtime api (apps/api/routers/forecasting_session.py,
apps/api/schemas.py, apps/api/visual_producers.py,
apps/api/scientific_modeling_meta.py — НОВЫЙ модуль) и web-бандл
(packages/ui/components/{BacktestComparisonChart,BacktestOofChart,
ForecastChart,ForecastAccuracyPanel,TsAnalysisForecasting}.tsx,
packages/ui/lib/{scientificModelingSource.ts — НОВЫЙ, forecasting.ts},
тесты) в coherent-бандле standalone/embedded. Пересборка образов api и
web на VM ТРЕБУЕТСЯ; print-renderer/postgres/caddy не менялись.

## Порядок на VM (после распаковки ZIP в корень репозитория)

1. Проверить состав поставки (SHA256 из pack_zip_report.json / чата):
   sha256sum -c SHA256SUMS_sv08.txt   # если снабжаем чек-суммой файлов
2. Пересобрать и поднять только изменённые образы (прецедент SVIS-07):
   docker compose build api web
   docker compose up -d api web
3. Дождаться healthcheck и проверить coherent-релиз:
   docker compose ps
   docker compose logs --tail=50 api | grep -i "started\|ready"
4. Smoke-проверка новых фактов (сессия с прогнозом):
   # В «Прогнозировании» построить прогноз — ответ /v1/session/modeling/forecast
   # должен содержать cutoff_label и expected_accuracy_source (аддитивно);
   # график прогноза — строка «Срез (cutoff): …»; панель — «—» вместо 0
   # у отсутствующих точек; «Ожидаемая точность» — строка винтажа метрик.

## Откат (если требуется)

   git checkout a679a78 -- apps/api packages/ui
   docker compose build api web && docker compose up -d api web

Секреты VM не запрашиваются и не извлекаются (AGENTS.md).
