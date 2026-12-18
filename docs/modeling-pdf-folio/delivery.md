# MODELING-PDF-FOLIO — поставка и применение

База: dff31c3fe581b64ba86882670ea0a4d75d7f4d83 (main). Пакет содержит только
новые/изменённые файлы текущей задачи; применение — поверх чистого checkout
dff31c3 с заменой файлов. Commit/push выполняет тимлид; агент не commit/push,
не staging основного INDEX и не выполняет команды на VM.

## Состав (scripts/modeling_pdf_folio/files.txt)

Runtime (исправление):
- apps/print-renderer/src/modelingCollection.ts — preparePdfVolume: масштаб
  клона PDF перенесён из paint-only `transform: scale(0.32)` в layout
  `zoom: 0.32` (комментарии обновлены, механика и коэффициент задокументированы).

Тесты:
- apps/print-renderer/src/modelingCollection.test.ts — новый контракт-тест
  layout-масштаба; два прежних утверждения того же DOM-факта обновлены на
  новую механику (одно переименование кейса).

Инвентарь/гейты:
- scripts/pgv1314cert/jest-cases.json — строгий знаменатель print Jest
  439 → 440: переименование одного кейса + один новый; ни один старый кейс
  кроме переименованного не удалён; verifier не менялся.
- docs/auth00/inventory.json — ровно три обновлённых source fingerprints
  (modelingCollection.ts, modelingCollection.test.ts, jest-cases.json);
  counts/entries прежние: API 293, bindings 297, entries 687, added/missing [].

Документация задачи:
- docs/modeling-pdf-folio/design.md — диагностика, корень, решение, TDD, риски.
- docs/modeling-pdf-folio/delivery.md — этот файл.
- docs/modeling-pdf-folio/vm.md — команды VM (coherent release).

Протоколы и упаковка:
- scripts/modeling_pdf_folio/chromium_probe.cjs, chromium_probe_extract.py,
  chromium_probe_variants.cjs — изолированный эксперимент фрагментации.
- scripts/modeling_pdf_folio/protocols/* — RED native/jest, probe, GREEN
  native/jest, gates, inventory/routes, verification-статусы, полный лог
  нативного гейта.
- scripts/modeling_pdf_folio/files.txt, checksums.sha256, pack_zip.py, verification.json.
- worklog/worklog15.md — полный файл с новой записью MODELING-PDF-FOLIO
  (прежний префикс сохранён побайтно).

## Проверка пакета

```bash
python3 scripts/modeling_pdf_folio/pack_zip.py --out /tmp/modeling-pdf-folio.zip
# exact members == files.txt, CRC и побайтное совпадение источников,
# manifest validated через scripts/arp08/verify.py validate_manifest
```

Поверх чистого `git archive dff31c3` + финальный ZIP (overlay): inventory
--check (293/687), actual ASGI check_routes (293/297/687, added/missing []),
unittest tests.unit.test_modeling_collections 7/7, сверка checksums.sha256
(30 строк). Jest/renderer build/pgv1314cert/нативный гейт выполнены в рабочем
checkout на тех же байтах источников — pack_zip проверяет побайтное
совпадение ZIP с checkout для всех 31 файлов, отдельная сборка overlay без
node_modules не даёт дополнительной информации. Статусы в verification.json.

## Что НЕ входит

- Изменений маршрутов/HTTP/DTO/SQL/guards/ENV/миграций нет; отдельных images
  для api/web не требуется, но релиз — штатный coherent API/web/renderer по
  vm.md (image pin обновляется только у print-renderer; capture/apply — по
  регламенту, без base-only up).
- Нативная приёмка production PDF из UI остаётся pending: выполняется на VM
  после commit/push/CI нового SHA (vm.md §3, шаги 1–7 регламента
  regular_release/17_december_2026.md).
- PGV13/14 certification этой задачей не заявляется.
