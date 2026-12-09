# PGV-SVIS-PASSPORT-SOURCES — паспорт загрузки доступен для печати

База: main@79c9e95994b6510921133601b4d6a45614c3b42a, 09.12.2026.

## Причина и ожидаемое поведение

Capture сохраняет session snapshot и kind=passport в durable artifact registry.
Пикер P01/P02 читает ReportSnapshot с idempotency_key=pgv-passport:<snapshot_id>.
До исправления такие записи создавал только handoff modeling_entry/panel_entry.
Один start без моделирования поэтому невидим. Отсутствие готовой P01 до явной
команды сборки нормально; отсутствие её сохранённого источника — дефект.

## План до реализации

1. RED: реальный demo multipart → target/date → start → GET passport-sources
   без modeling_entry; отдельно старый паспортный artifact без rs-записи.
2. После успешного promotion каждого физического паспорта регистрировать его
   адресуемый rs-факт существующим ensure_passport_snapshot_record. Источник —
   проверенные immutable artifact bytes и их context/revision, не latest session.
3. Для уже рассчитанных паспортов добавить явную POST-команду восстановления
   источников и кнопку в пикере. Только durable artifacts, без active session,
   capture, DataFrame, научного пересчёта и печатных jobs. GET остаётся read-only.
4. Когда снимки есть, а EDA-checkpoint ещё нет, автоматически выбрать режим
   «Один паспорт». Существующий default комплекта для checkpoint сохраняется.
5. Проверить integrity/ACL/replay/сбой восстановления, P01→worker→download,
   старую траекторию и обе оболочки. Обновить AUTH00/registry/proxy/gates.

## Риски и ограничения

- История не переписывается: прежние rs, artifacts и готовые PNG неизменны.
  Ключ pgv-passport:<id> сохраняется. Повтор восстановления идемпотентен.
- Восстановление требует write-доступ к run до чтения artifacts; foreign/missing
  отвечают одинаково. Браузерная команда проходит существующий Origin/CSRF proxy.
- Отсутствующие/битые payload не заменяются current session или пустыми метриками.
  Для них отчёт skipped с причиной. Недоступное хранилище — явная ошибка.
- Не создаются EDA-confirmation/trajectory и не объявляется полная SVIS-16/CERT.
- Capture сохраняет прежний best-effort контракт promotion: сбой индексирования
  имеет durable failure receipt; явное восстановление позволяет повторить доставку.
- Квоты, holds/uncertain, AUTH13, sandbox и UDS не изменяются. DDL не нужна.
- Runtime API и web требуют нового coherent API/web/renderer bundle, по действующему
  regular_release/08_december_2026.md; base-only compose up не использовать.
