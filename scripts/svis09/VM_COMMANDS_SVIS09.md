# VM_COMMANDS_SVIS09 — Freeze точного принятого источника и совместимость истории

Изменены runtime api (apps/api/visual_exports.py — identity v2/binding/
полнота снапшота; apps/api/visual_artifacts.py — producer-key v2 с
legacy-совместимостью; apps/api/routers/documentation.py — аддитивное
опциональное поле запроса selection) и web-бандл (packages/ui/lib/
visualExports.ts — response-bound identity/selection;
packages/ui/components/VisualExportButton.tsx — captureIdentity/
selection/sourceIdentity; packages/ui/components/TsAnalysisUpload.tsx —
пилотная обвязка остановки «Загрузка»). Пересборка образов api и web на
VM ТРЕБУЕТСЯ; print-renderer/postgres/caddy не менялись.

## Порядок на VM (после распаковки ZIP в корень репозитория)

1. Проверить состав поставки (SHA256 из pack_zip_report.json / чата).
2. Пересобрать и поднять только изменённые образы (прецедент SVIS-07/08):
   docker compose build api web
   docker compose up -d api web
3. Дождаться healthcheck и проверить coherent-релиз:
   docker compose ps
   docker compose logs --tail=50 api | grep -i "started\|ready"
4. Smoke-проверка SVIS-09 (сессия с открытым видом «Загрузки»):
   # Экспорт «Скачать PNG» гистограммы распределения: повтор клика
   # создаёт ТОТ ЖЕ снапшот (без дубля в frozen слое); смена профиля
   # печати (figure → A4) — ДРУГОЙ immutable print input; устаревший
   # экран после смены данных — честный 409 context_changed (в «Документах
   # исследования» ни одного нового артефакта); POST /visuals с
   # selection/{"color_scheme":...} — 422 invalid_selection; legacy-клиент
   # без новых полей работает как прежде (binding.kind=latest в снапшоте).

## Откат (если требуется)

   git checkout e23d90c -- apps/api packages/ui
   docker compose build api web && docker compose up -d api web

Секреты VM не запрашиваются и не извлекаются (AGENTS.md).
