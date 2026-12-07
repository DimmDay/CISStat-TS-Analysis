# ADMIN-RESOURCES-4: применение квот со штатным хранилищем из окружения

07.12.2026. База main `bae9c6d400c815bf5016995192c6528de9b01c13`.

## Исследование и план

Сценарий оператора: named ADMIN + MFA → /admin/resources → «Без ограничения
числа операций» → основание «Admin ресурсы» → «Применить ресурсы» →
«Управление ресурсами временно недоступно».

В штатном router.service отсутствует app.state.auth_access_store:
ResourceAdminService получает store=None. SessionService._tx разрешает
PostgresAccessStore.from_env локально, не записывая его в self.store.
Lookup/show работают. Allocate создаёт BudgetPolicy, который также разрешает
хранилище из окружения, затем bind_connection(c, self.store) читает _dsn у None.
Boundary скрывает AttributeError за HTTP503 auth_authority_unavailable; UI
показывает точную фразу оператора. Прежний AUTH-CERT harness инжектирует store
в app.state, поэтому native tests не пересекали эту границу конфигурации.
Это отдельный механизм от неготовой схемы и истёкшего окна MFA.

План TDD: добавить HTTP/PG воспроизведение без injected store/service,
включая точный checkbox payload, повтор команды, конечные квоты/начисление,
сохранение uncertain holds и rollback при отказе mandatory audit. Зафиксировать
RED на базе. Привязать уже разрешённое хранилище BudgetPolicy к существующей
транзакции; не менять общий SessionService или middleware. Проверить GREEN,
native gate, UI, AUTH00/роуты, typecheck и обе production сборки.

## Риски и границы

BudgetPolicy обязан использовать текущую транзакцию: новая независимая запись
может заблокироваться на account lock либо нарушить атомарность. Нельзя
снимать holds, обходить MFA, превращать ADMIN в INTERNAL, ослаблять NULL guard
0039, mandatory audit или idempotency. Проверки сохраняют exact scopes и
usage/worker rows; audit failure обязан откатить бюджет/overrides/receipt.
UI не должен объявлять успех до HTTP receipt и свежего GET.

Изменение только runtime API и регрессий. Новых URL/method/permissions/DDL
нет. Новые тесты добавляются в существующие AdminResources suites:
native verify_postgres discovery и default UI gate должны подхватить их
автоматически; необходимость изменения local_gates проверяется по факту.
Результаты RED/GREEN и выпуск — ниже.

## Реализация и проверка

ResourceAdminService.allocate привязывает c к policy.store вместо self.store.
BudgetPolicy уже разрешает authority из окружения либо сохраняет явную
инъекцию. Вложенные policy/wallet операции используют тот же PostgreSQL
connection; guards PostgresAccessStore сохраняют отказ другой authority.
Общий SessionService, permissions, MFA-окно и транзакционный boundary прежние.

RED на исходном API: три ENV-native теста получают HTTP503; log
category=AttributeError. GREEN: полный строгий
scripts/admin_resources/verify_postgres.py — 23/23 PASS, ноль skips,
PostgreSQL16.2 через локальный TCP (AF_UNIX средой запрещён). Основные три
сценария: свежий named MFA → lookup/show/apply без injected store/service;
два uncertain holds → NULL → finite25 → новый PNG admission; promotional
credit → настоящий SQL trigger отказа named audit → полный rollback →
успешный повтор с одним credit lot/receipt. Регрессия пересекает HTTP/SQL,
authority/body builders не замоканы. PNG admission не является проверкой
готовых пикселей Chromium или production VM.

UI: 11/11 PASS, включая отдельную галочку и буквальное «Admin ресурсы»
без изменения остальных лимитов. Unit/contracts: 11/11 PASS.
Default local_gates admin-resources/rules PASS. Полный auth00 gate PASS:
63 tests, inventory --check, два строгих INDEX fences на временном отдельном
index; 608 discovery surfaces. Основной INDEX/HEAD/refs не менялись.
Фактические ASGI/proxy/registry check_routes PASS: 288 API, 292 bindings,
680 entries; дельта к bae9c6d — ноль routes/policies/counts и ровно три source
hash. inventory.md и proxy allowlist совпадают с исходными, менять их не надо.
Новые тесты автоматически входят в прежние UI/native gates и CI.

Node22.23.5: typecheck обеих оболочек и обе Next production builds PASS,
NEXT_TELEMETRY_DISABLED=1. Python3.12.16, psycopg3.3.9, Pydantic2.14.1;
окончательный native suite выполнен с пином Pydantic из API requirements.
Промежуточные FAIL/уточнения audit-оракула и первоначальный AUTH00 drift во
время редактирования сохраняются в protocols.zip, не заменяются PASS-логами.

## Поставка

10 файлов ровно по scripts/admin_resources_env/files.txt, raw evidence в
scripts/admin_resources_env/protocols.zip. Worklog продолжается в
worklog/worklog14.md. ZIP проверяется по CRC, точному списку и исходным байтам.
Новые миграции не нужны. На VM необходим новый API image через coherent
release API/web/renderer: [инструкция](admin_resources_environment_store_vm.md).
Commit/push/VM изменения не выполнялись; production-приёмка остаётся за
оператором после выпуска. Сертификация PGV13/14 не выполнялась.
