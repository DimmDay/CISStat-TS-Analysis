# ARP-04 — новый ресурсный период после trial

База 241087c2111663d05cbcb093437afc2d45ab9262. Решение продолжает ADR ARP-01;
наблюдение ARP-00 на VM: Identity/membership активны, Account и trial grant истекли,
10/10 исследований, 100 promotional CU уже истекли. Продление одной даты Account
не исправляет ресурсную цепочку. История trial и ledger остаётся неизменной.

## Модель и границы

Явная additive0040 вводит immutable personal profile revisions, подготовленный
head, immutable access periods/events/command receipts и монотонный access head.
Новый `access_period` — отдельный scope; legacy unique grant сохраняется.
Одноразовые разрешения на funding source и runtime readiness по умолчанию пусты.
DDL из HTTP нет. Предыдущие SQL/checksum не изменяются.

Две ветви расхода:

| Проверка | Источники |
|---|---|
| Исторические totals analysis/API, общая параллельность Account | Сохранённый account scope, spent/reserved не сбрасываются |
| Новый finite envelope, срок, CU | Новый access_period и явно одобренный root sponsor |
| Денежная платёжеспособность | Wallet: только ещё действующие доступные lots + явно запрошенные новые promotional CU |

Legacy Account CU ceiling исключается только из новой денежной ветви. Для
legacy Accounts поведение прежнее. Родительские окна/статусы/ёмкости не расширяются;
предоставленный envelope не является escrow всей общей ёмкости. Каждый runtime
admission повторно проверяет фактические shared остатки. Preview честно описывает
это ограничение. Отсутствующий/повреждённый новый head не даёт fallback на grant.

`edit_policy` на существующем named lifecycle endpoint подготавливает revision и
не меняет действующие capabilities/Account. `POST /v1/admin/resources/access-preview`
принимает issue_access и под теми же locks/CAS проверяет окно, profile, counters,
wallet, funding versions и бюджеты каждого UTC-месяца; не пишет receipt/audit/credit.
`issue_access` атомарно создаёт scope, finite budgets, period/funding snapshot,
explicit promotional lot (только credit>0, expires_at=new end), event/head, зеркала
Account/limits, audit и receipt. Account entitlement_version всегда увеличивается;
целевые sessions/challenges терминально инвалидируются. Повтор возвращает тот же
receipt; изменённый payload с тем же ключом отклоняется. Actor берётся из текущей
named ADMIN session с fresh MFA, Origin/CSRF. Trusted CLI не смонтирован в HTTP.

Только подготовленная revision может быть источником нового периода; действующий
reader читает policy из revision именно current period. Старый numeric allocation
endpoint для таких Accounts возвращает personal_profile_managed. Suspend/restore
остаются отдельными командами и не оживляют истёкший период. Closed/revoked/finance
locks не снимаются. Выдача/продление требует quiescent target: pending/running
reservation, queued/running/uncertain worker или monetary/resource hold блокирует
переход без освобождения удержаний. Глобальные 8 uncertain VM не затрагиваются.

## Authoritative readers и защита

Entitlements, admission coordinator, diagnostics, resource admin, worker delivery
и ARP-00 inspection используют один reader. Login отражает Account-допуск, а
ресурсная lifetime/approval проверяется отдельно при consumption/delivery. Terminal
settle/release использует прежние immutable allocations, включая после expiry.
Account блокируется перед Identity; scopes — sponsor/campaign/account/period,
затем budgets/wallet. Clock и spendable повторно читаются после ожидания funding
locks; смена UTC-месяца требует повторить команду. Исторический счётчик ниже
claims/grant spent не восстанавливается догадкой: отказ inconsistent.

SQL сохраняет legacy auth12 guards и добавляет immutable policy/period/event/
receipt, head CAS/no-rewind, scope/profile/account binding, finite ceilings,
Account mirror и allocation checks. New funding budgets обязаны быть finite,
включая все месяцы полуоткрытого [start,end). Максимальные 366 дней могут задеть
14 UTC-месяцев: лимит FundingSnapshot уточнён с16 до17 (14API+3lifetime).

## Совместимость и доставка

У API есть неизменяемый image marker `arp.personal_access/1`. Release preflight
читает количество heads через one-shot baseline API с captured ordered compose
inputs (работает и при остановленных publisher). Ошибка probe — отказ. Если
heads>0, apply/rollback на API без marker запрещён. До первого периода старая
версия может работать с additive schema. Runtime activation требует отдельно
проверенного текущего API и captured совместимого rollback API. Подробный порядок
в arp04_resources_vm.md; migration/activation не выполняются автоматически.

UI диагностики показывает active/prepared versions, новый ресурсный источник и
legacy history. Полная форма редактирования индивидуального профиля относится к
ARP-05; ARP-04 предоставляет named commands/preview и не объявляет её готовой.
Произвольные feature overrides не добавляются.

## Проверки и риски

RED сохранён до writer/migration. Native PostgreSQL проверяет expired trial →
edit → preview → issue → fresh login → реальный upload с 10→11 spent, immutable
history, capacity/approval refusals, audit rollback, CAS/replay, renewal и busy
uncertain jobs. Gates проверяют actual routes, OpenAPI/TS/proxy, UI и build обеих
оболочек. Фактические результаты записываются в worklog14 и protocols поставки.
VM-приёмка и Docker final-image smoke выполняются после пользовательского release.

Проверка количества heads повторяется **после фактической остановки publishers**
и до recreate renderer/API. Это закрывает гонку: named issue мог успеть завершиться
между первым preflight и stop. При отказе services остаются остановленными,
operation journal содержит failed; продолжение — только с совместимым baseline.
