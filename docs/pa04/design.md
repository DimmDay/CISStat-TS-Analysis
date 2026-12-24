# PA-04 — MULTI и demo projection, 24.12.2026

База: e8998026f64b2e9df2c27f6ad6388dd364b739ee. PA-00–03 уже в базе.
GitHub plugin подтвердил commit/tree; smart Git недоступен. Существующие
Git-объекты получены через GitHub и проверены по исходным SHA. Новый commit
не создавался; работа — отдельный detached worktree, старые checkout сохранены.

## Последовательность

1. RED контракта/reader и UI: MULTI resources, OWNER/MEMBER, две demo-карточки,
   trial history, campaign window/retention, отсутствие duplicate/touch reads,
   explicit enter/resume/leave и refresh после команд.
2. Additive optional `demo` в existing personal_account.overview/1: только
   текущий Account, сохранённый trial и собственный grant. Campaign window,
   grant issued/end, retention_hours и cleanup_not_before берутся из действующей
   политики в той же READ ONLY REPEATABLE READ транзакции. Нет DDL/touch/sweep.
   Никаких campaign credentials/alias/email/IdP/чужих участников в DTO.
3. Общая ResourceOverview для MONO/MULTI/campaign и активного personal trial.
   Один account snapshot client на auth context; badge не меняет Account.
   В demo-вкладке две карточки, одна таблица текущего demo-источника. Личная
   проба не определяется по имени тарифа и не дублирует текущую новую выдачу.
4. Existing AccountScreen handlers работают в cabinet actions-режиме: один
   detail GET вместо лишнего list GET, context fence и MEMBER projection,
   owner-only финансовые действия, прежние reason/CAS/ack/idempotency/fresh MFA.
   После успешной команды один coalesced overview refresh. Одноразовый invite
   token не исчезает из-за refresh; resource refresh не размонтирует controls.
5. WalletPanel details-режим сохраняет OWNER sources/ledger без второго
   aggregate balance; MONO/internal/demo покупки не получают. Legacy ADMIN
   presentation по умолчанию прежний. Оплата по-прежнему тестовая.
6. DemoEntry cabinet-режим переиспользует prepare/enter/resume/leave. Только
   явное подтверждение смены рабочего доступа; local lock; uncertain outcome
   требует перечитать состояние, без автоматического повторного POST. Успех
   очищает client context полной загрузкой /account#demo. Default /demo не меняем.
   DemoLimits получает snapshot prop вместо запуска legacy 30-sec polling.
7. Client accepts server canonical decimal strings (включая bytes), хранит
   точность, валидирует additive demo projection и контекст. Никаких plan
   fallback или локальных балансов. Фокус — существующий AUTH refresh плюс
   один coalesced no-touch overview request; периодический polling не нужен.
8. GREEN native/UI, actual routes, AUTH00 INDEX parity, AUTH01 DTO generation,
   existing route-delta guards, обе Next builds и renderer. Browser обе оболочки,
   темы/ширины, role matrix. ZIP только PA04, manifest/worklog/VM runbook.

## Границы и риски

PA-05 list/resume/restore исследований не реализуется. Новых HTTP/Next paths,
ledger/provisioning/policy/TTL/миграций нет. DTO существующего GET расширяется
явно; generated TS/OpenAPI обновляются. ADMIN wire/routes и меню /demo прежние.

Ключевые риски: двойные счётчики (один snapshot), потеря контекста (key + fence),
потеря invite token при refresh (controls отдельно), MEMBER privacy (server
projection + UI fence), silent cookie replacement (confirm), продление grant
(read-only), retention как права чтения (раздельные подписи), повторная личная
проба (сохранённый record/историческое состояние), потеря точности bytes/CU
(canonical strings, никаких unsafe Number). Ошибки источника не равны нулю.


## Уточнения после RED

Реальная личная проба выявила int(None) в analyses_row при конечном own budget
и отсутствии plan-level ceiling. Исправлена только read projection; бюджеты,
координатор и реальные лимиты не меняются. Отдельно проверен shared-only cap.
Reader bytes — canonical decimal string, available для dataset/file — per-item
not_applicable reason; UI теперь выводит эти реальные состояния без потери
точности и без вычитания строк/байт. Native модель/reader — 5 case suite.

Chromium RED: раскрытые OWNER controls при 320 px расширяли panel 240→310 px.
Actions-only responsive frame ограничивает поля и переносит строки; legacy
ADMIN class и порядок совместной публикации choices/detail сохранены и
зафиксированы regression. Это не изменение административных flows.


После financial action completion BillingPanel/TopupPanel вызывают тот же
parent refresh, сохраняя controls/quote. Default callback отсутствует —
legacy ADMIN не получает новых запросов. Малый demo-заголовок адаптирован
для 320 px (Chromium RED: 240→249 px); scientific layout не меняется.


Реальный resume-path выявил отличие fragment navigation от document reload:
location.assign('/account#demo') на /account не перечитывает AUTH/snapshot и
не очищает AppShell. Shared helper теперь replaceState(enum fragment) + reload
для /account; RED/positive browser flow проверяют повторное чтение после POST.
Проверка слушателя следующего request вооружается до клика, без race.
