# MODELING-PDF-FOLIO — дизайн исправления

Задача: pgv-png-overflow-native (GitHub Actions, шаг
`python scripts/modeling_volumes/verify_native.py`) падает после dff31c3:

```
AssertionError: a4-landscape-pdf.json: wrong PDF folio Том 1/5
FAILED STEP (exit 1): ... python scripts/modeling_volumes/verify_native.py
```

## 1. Воспроизведение и диагностика

Локальное воспроизведение на точной базе dff31c3 штатным Chromium
playwright-core 1.57.0 / chromium-1200 (Chromium 143.0.7499.4) — тот же build,
что ставит CI (`node node_modules/playwright-core/cli.js install --with-deps
chromium`): протокол `scripts/modeling_pdf_folio/protocols/red-native.txt`.

Клиника (pypdf extract_text по volume-001/volume-002):
- страницы 1–19 каждого тома: ровно 658 символов — ТОЛЬКО колонтитул платформы
  (platform notice) и шапка отчёта; таблица и футер с колонтитулом
  «Том N из 5 · Стр. k из 20 · Всего p из 94» в тексте PDF отсутствуют;
- страница 20 каждого тома (последний лист, `break-after:auto`) — 1789
  символов, полный контент с точным колонтитулом;
- число страниц тома = 20 (`validate_pdf` проходит): контент НЕ фрагментирован
  в лишние страницы — низ каждого НЕ последнего листа просто не напечатан.

## 2. Корень: paint-only transform против print-фрагментации Chromium

`preparePdfVolume` (apps/print-renderer/src/modelingCollection.ts) масштабирует
клон печатной поверхности 300ppi через `transform: scale(0.32)` — масштаб
только отрисовки. Изолированный минимальный эксперимент
(`scripts/modeling_pdf_folio/chromium_probe.cjs`, помеченные полосы каждые
118 print px, протокол `protocols/chromium-fragmentation-probe.txt`):

| Вариант | Страницы | Полосы на стр. 1..N-1 | Последний лист |
|---|---|---|---|
| transform + overflow:hidden + avoid + break-after:page | 5 (3 листа + 2 пустых) | только Y 0..708 | все 0..2460 |
| то же без break-after:page | 4 | только Y 0..708 | все |
| то же без break-inside:avoid | 4 | только Y 0..708 | все |
| то же без overflow:hidden | 6 (фрагментация = исходный дефект счёта страниц) | частично | все |
| **zoom:0.32 вместо transform** (layout-масштаб) | **3, ровно по листу** | **все 0..2460** | все |
| zoom + лист в px | 3 | все | все |

Вывод: у Chromium print-фрагментации теряется НИЗ трансформированного
full-height листа на каждой странице, ЗА которой следует ещё один
фрагментатор; последний лист (`break-after:auto`) печатается целиком —
поэтому single-PDF probe и страница 20 оставались полными, а страницы 1–19
теряли таблицу и колонтитул. Дополнительные пустые страницы в probe —
следствие того же дефекта на последних 0.1px overflow (в production лист
контейнером overflow:hidden, поэтому лишних страниц не появлялось — счёт
оставался 20/20 и `validate_pdf` проходил).

Правка счётчика страниц dff31c3 (overflow:hidden + border-box +
break-inside:avoid) корректна и сохраняется: без `overflow:hidden` дефект
«раздувания счёта страниц» возвращается (строка no_overflow таблицы).

## 3. Исправление

`preparePdfVolume`: масштаб клона переносится из paint в layout —
`page.style.zoom = '0.32'` вместо `transform: scale(0.32)`/`transformOrigin`.
Коэффициент прежний (96 CSS px/in ÷ 300ppi; все три print-профиля 300ppi).

Свойства решения:
- zoom НЕ наследуется (проверено в Chromium build 1200: computed zoom потомка
  = 1, layout масштабируется ровно один раз) — двойного масштабирования нет;
- layout клона становится 3508×0.32 = 1122.56 × 2480×0.32 = 793.6 CSS px и
  помещается в лист 297×210 мм = 1122.52×793.70 CSS px: снизу запас 0.1px,
  справа избыток 0.04px поглощается прежним `overflow:hidden` листа (та же
  роль, что и в dff31c3 — subpixel mm/px разница);
- физический размер страницы PDF не меняется (@page 297×210mm +
  preferCSSPageSize:true; mediabox 841.92×594.96pt, отклонение от A4 landscape
  0.32pt < допуска `validate_pdf` 0.75pt);
- PNG-путь не затронут (preparePdfVolume — только PDF: renderWorker.ts:410 и
  native.cjs:28,34); SSR байт-паритет не меняется; лимиты/валидатор/контракты
  не ослаблялись; новых URL/DTO/SQL/ENV нет.

## 4. TDD

1. RED (реальный дефект): полный прогон verify_native.py на dff31c3 —
   `wrong PDF folio Том 1/5` (protocols/red-native.txt).
2. RED (юнит): новый Jest-тест «PDF print scale participates in layout as
   zoom so a following sheet cannot drop the bottom» — на неизменённом коде
   `zoom` пуст, `transform` установлен (protocols/red-jest.txt).
3. GREEN: фикс; обновлены два прежних утверждения того же DOM-факта
   (`transform==='scale(0.32)'` → `zoom==='0.32'`; переименование кейса
   «transformed overflow» → «layout-scaled overflow» — правки отражены в
   strict jest-cases.json 439→440); прогон юнита 6/6 (protocols/green-jest.txt).
4. GREEN (нативный корпус): полный pgv-png-overflow-native локально на
   owned disposable PostgreSQL 16.2 — PASS 314.8с, включая
   «every volume/page folio PASS» обоих PDF-фикстур
   (protocols/green-native.txt, native-gate-full.log).

## 5. Риски и границы

- Перенос строк текста: zoom и transform дают одинаковый физический размер
  текста; layout считается в масштабированных единицах (дробный zoom,
  Chromium ≥128), расхождения переноса носят субпиксельный характер
  (<0.01px). Нативный корпус (500-строчные таблицы с переносами, band
  continuation, обе ориентации A4) проходит полное покрытие ячеек
  (`cells==expected_cells`) и колонтитулы — рискованный класс закрыт
  доказательством, не предположением.
- Chromium в CI (ubuntu-24.04, playwright-core 1.57.0) — тот же build 1200,
  что и в локальном воспроизведении; Windows-раннер print-Jest/native-PDF не
  участвует (native job только ubuntu).
- Честная граница: VM/production PDF приёмка (реальный export из UI) —
  pending штатного coherent релиза нового approved SHA.
