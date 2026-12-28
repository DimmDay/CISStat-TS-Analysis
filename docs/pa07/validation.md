# PA-07 — проверка поставки

Дата28.12.2026. База178f1c3021b6ce0e7ef4ac4a1872eb43e47b106f.
Локальная контролируемая среда; production/VM не изменялась.

| Проверка | Фактический результат | Протокол |
| --- | --- | --- |
| TDD полного сохранения в «Прогресс» | RED по отсутствию кнопки, затем GREEN | scripts/pa07/protocols/bar-red.txt; jest-node22.txt |
| Lifecycle/codec/guard/rollback/compatibility unit |10 PASS | workspace-unit.txt |
| Native PostgreSQL/HTTP/workers новой логики |20 PASS, без skips | postgres.txt |
| Прежняя AUTH19 + PA00 + PA01 + PA02 native цепочка |92 +14 +16 +11 PASS, без skips | auth19-postgres.txt |
| UI/transport targeted на Node22.24.0 |37 PASS | jest-node22.txt |
| Полный Jest на Node24.24.0 |3831 PASS,2 skipped;340 suites PASS,1 skipped | jest-all.txt |
| Реальные built account pages, Chromium, Node22 |84 сценария PASS:2 shells ×3 ширины ×2 темы ×7 режимов | browser.json; browser.txt |
| Прежний research/progress API regression |60 PASS | research-regression.txt |
| Обе Next production builds на Node22 |PASS, включая проверку типов | standalone-node22-build.txt; embedded-node22-build.txt |
| Renderer TypeScript build |PASS | renderer-build.txt |
| Actual ASGI / AUTH00 / registry / proxy parity |298 API,302 bindings,692 entries; расхождений нет | routes.txt |
| AUTH00 + release unit |56 PASS | auth00-unit.txt |
| AUTH00 INDEX parity |618 discovery surfaces PASS; основной INDEX не изменён | auth00-index.txt |
| Named local gates |7 PASS: pgv-png-overflow, admin-resources, auth19, auth13, auth09, auth06, auth01 | gates-final.txt |
| ARP08 wire/DDL/route pin |PASS; прежние SQL неизменны, добавлена0041 | arp08.txt |

Все имена протоколов без префикса находятся в scripts/pa07/protocols/.
Итоговые named gates и AUTH00 INDEX записываются отдельно в gates-final.txt,
auth00-unit.txt и auth00-index.txt; они являются финальным результатом,
ранний local-gates.txt содержит обнаруженный и устранённый drift карты во
время регенерации. pgv-gate-final.txt подтверждает отдельный повтор после
исправления. Исходные неуспешные прогоны не удалены и не выданы за PASS.

Native20 включают cookie/CSRF, другой Account, роль MEMBER, истёкшую сессию,
неизменяемость tombstone, rollback при отказе session store, реальные queued
worker jobs, отказ позднего worker после переключения/удаления без нового
резерва бюджета. Browser84 используют синтетические first-party ответы:
они не являются проверкой реального тестового Account или production AUTH.
Полный default local_gates/все CI workflows и отдельная PNG-сертификация
в эту локальную проверку не входят; их выполняет тимлид для нового SHA.

Маршруты: ровно3 добавления, без удаления/смены семантики старых API/pages;
подробно docs/pa07/route-review.json. Изменён reviewed storage boundary.
Основной Git index не менялся, commit/push не выполнялись.
