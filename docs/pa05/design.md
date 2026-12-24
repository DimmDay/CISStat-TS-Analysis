# PA-05 — список и возобновление

База: 7d104e6a586a660108e15b6e804c7a8b09ec2b71. Реализация по §11
spec_personal_account.md; ADMIN и существующие демо/финансовые flows сохраняются.

1. Переиспользовать account/tenant-scoped GET runs: 20 строк, status, cursor,
   сортировка store. Общая таблица в применимой MONO/MULTI/demo-панели; при
   запрете history — только текущая сессия. Не вызывать global list_runs.
2. Additive working_data в runs/1: ограниченная metadata/stat-проверка исходника
   после AUTH и scoped query, без чтения dataset bytes/trace/checkpoint по списку.
   Наличие файла — snapshot, не сертификат будущего restore; неизвестное и
   отсутствие различаются. Срок TTL run не выдумывается, observed_at явно виден.
3. Read client с runtime/context fence, AbortController и generation fence.
   Пагинация не смешивает snapshots; фильтр/обновление возвращает первую страницу.
   Просмотр истории — отдельный явный existing detail GET, только безопасные
   поля событий/контекстов, без автоматического restore завершённых исследований.
4. Open/resume проверяет текущий run через existing trace и dataset/current;
   resume только POST. Raw restore — existing restoreResearchRun POST; второй
   resume не вызывается. Смена рабочего состояния требует подтверждения,
   двойные клики блокируются; сетевой неопределённый исход не ретраится вслепую.
5. В raw restore добавить общий enforce_dataframe сразу после парсинга, до
   supersede/save/cookie/commit: фактические данные обязаны пройти текущий лимит.
   run_id/claim/event/CAS/outbox остаются существующими. После успеха явная
   навигация полной загрузкой очищает кэши; stage только из STAGE_DEFS и
   effective restricted_stage_ids, fallback /upload с пояснением. Raw note
   показывается до перехода, pipeline автоматически не запускается.
6. TDD: RED contracts/probe/restore guard/client/UI → GREEN; native PostgreSQL
   no-touch/Account/member/isolation/paging плюс handler tests, обе production
   builds и Chromium click tests; actual check_routes, AUTH00/01 parity,
   scientific table classification и local_gates. Task-only ZIP, manifest,
   worklog и VM runbook; без commit/push/deploy.

Риски: неверный текущий pointer (перепроверка при клике), смена Account при
pending (remount/generation/abort), потеря контекста (confirm/full navigation),
повтор неидемпотентного restore (lock + explicit reconciliation), source TOCTOU
(server rereads/guards), лимит новых исследований вместо existing run (не
делать общего клиентского CU/quota gate), неизвестный этап (allowlist/fallback).
Filesystem availability не атомарна с SQL и помечается observed_at; чужие
источники не проверяются. Метаданные/пути/credentials не возвращаются в DTO.
