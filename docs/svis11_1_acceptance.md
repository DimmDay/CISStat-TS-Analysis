# SVIS-11.1 — акт приёмочных исправлений

База: main@2f6b86e8f3740d0f9acd35acfd5c29f8844bc020, 03.12.2026.
План/риски: `docs/svis11_1_design.md`; применение: `docs/svis11_1_vm.md`.

## Изменения

- Четыре действующие CSV-карточки подтверждают id/version/filename/SHA256
  на сервере. Невалидная маркировка — 422 до изменения исследования. Ручной
  файл, даже с теми же байтами/именем, остаётся file. Проверяется реальный
  UI click → FormData и паритет всех генераторов с серверным manifest в UTC,
  Europe/Moscow и America/New_York (DST). CSV fixtures закреплены LF.
- Автор каталога явно объявляет для forecast-monitor «Синтетический
  показатель», «усл. ед.»; физические единицы из значений не выводятся.
  Session JSON и per-run исходные описания поддерживают reload/restore.
  Per-run provenance защищает исследования от перезаписи origin общего файла.
- Eager/lazy берут один deep-copy SavedVisualResponse. `svis.source/2` facts
  входят в result_ref; metadata-only изменение создаёт новый immutable result.
  Прямой legacy ref без source_facts сохраняет прежнюю формулу. Текущее
  состояние сессии не дописывается в историю при печати.
- Представление простых наблюдений получает producer-time формирования;
  computed_at научных методов остаётся отдельным фактом (None не заменяется
  часами notify/export). Повтор одного результата сохраняет первое время.
- Новый caption policy `svis11.1/1`, print builder `visual_exports/5`;
  wire/layout версии совместимы. Новые временные графики используют
  `utc-calendar/1`; старые frozen графики сохраняют fixed-ms политику.

## Доказательства

RED, адресные GREEN, native report/PNG, route/inventory/build/gate logs —
`scripts/svis11_1/protocols/`. Итоговый default local_gates:51/51 PASS. Полный Jest:3581 PASS,0 FAIL,
2 прежних SKIP,313 PASS suites. Source HTTP regression:8/8 PASS;
новые Jest UI/contract проверки:8/8 PASS. Native probe: настоящий multipart → session → producer →
eager artifact → HTTP export → snapshot → compiled htmlWorker → JS-off
Chromium. Научная геометрия рендерится из реальных frozen 147 точек, а не
транспортного SVG. 3 разрыва, календарные ticks 2014-01-01…2024-01-01,
2480×3508/300ppi, plot-frame35–40%, no overflow/network, повторные bytes равны.
PNG просмотрен. 15 исторических v1/v2/science-sheet/P01/P02 входов сравниваются
с SSR чистой базы2f6b86e; oracle закреплён в `legacy-ssr.json`.

## Роуты и границы

Новых URL/HTTP methods/permissions нет. Контракт двух существующих POST
`/v1/internal/upload` и `/v1/public/upload` аддитивно расширен optional form
`demo_id`/`demo_version`; GET timeseries — display_name/time_axis_policy.
Guard/CSRF/owner/object admission сохраняются. AUTH00 существующий
storage:datasets охватывает per-run sidecars; map/fingerprints обновлены.
288 API /292 registry bindings /678 inventory entries, added=[]/missing=[].

SVIS-12/13/16 этой задачей не закрыты. Есть отдельный исторический PGV03 cert
корпус с 10 прежними failures/17 skips (ожидания 48/20 adapters, старые data
slices): сравнен с чистой базой, новые ошибки не добавлены. Оракул ref одного
затронутого случая обновлён под versioned source facts; остальные старые
expectations не ослаблены. Этот архивный корпус не выдаётся за PASS.

Нет DDL, миграции старых объектов, commit/push или VM rollout. Native host
проверка не является PGV13/14 sandbox/UDS/production certificate. Для релиза
требуются три новых coherent image и штатные candidate/recreate/live проверки.


## Итоговая поставка

Полный source-bound PGV1314 CI proof повторён последовательно после LF
уточнения:10/10 checks PASS, включая обе production web builds и renderer.
Полные логи/source fingerprints — protocols/ci; предыдущая дополнительная
параллельная попытка пересеклась с очисткой .next и сохранена отдельно.
Чистый archive2f6b86e + task ZIP: inventory/check_routes PASS. Рабочий INDEX
сохранён (SHA256 before/after равны). ZIP проверен по точному files.txt, CRC
и всем хешам delivery.json. Никаких data/artifacts/objects/зависимостей в ZIP.
