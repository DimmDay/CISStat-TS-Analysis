# ARP-02 — администраторская диагностика и UX

База: `6f12b514482cbd3eadff3b6e1885cc9bcd3f4f74`, после ARP-00/01.
Дата: 10.12.2026 (Москва). Только диагностика; writers нового периода,
миграция0040 и подключение ARP-01 к runtime не входят в эту поставку.

## Сценарий и решение

Обе оболочки `/admin/resources` показывают одну общую диагностику. Для
подтверждённого VM-кейса администратор увидит отдельно: Account expired,
grant expired, analyses10/10 и100 просроченных CU при spendable0. Прежняя
общая надпись не требует угадывать блокирующий уровень.

Добавлен **один** маршрут: `POST /v1/admin/resources/diagnostics`, read-only.
Старые lookup/show/allocations и их write guards сохранены. Новая UI сначала
получает диагностический snapshot, затем при допустимом target читает старый
GET resource view для существующей формы квот/расхода. Report и resource view
имеют разные моменты чтения; перед записью всё равно действуют authoritative
проверки старой команды, CAS, clock/month и fresh MFA.

## Контракт и выбор Account

Запрос: ровно `{"self":true}` либо `{"email":"person@example.test"}`;
опциональный `account_id` выбирает **связанное** с этим subject членство.
DTO DiagnosticLookup наследует existing email normalization/extra=forbid.
Actor/subject_id/permission/status/лимиты от браузера не принимаются.
Self выбирает текущий Account авторизованного администратора; UUID другого
членства того же subject разрешён лишь после явного выбора.

Диагностический поиск намеренно видит inactive Identity, неподтверждённые
email bindings, revoked memberships и expired/suspended/closed Account.
Он не объединяет subjects: разные subjects одного email дают409
resource_email_ambiguous, даже при смешанных verified flags. Несколько
bindings одного subject не создают неоднозначности. Unknown email —404,
без provisioning/уведомлений/trial выдачи. До named ADMIN AuthN/MFA нет
email existence oracle.

Выбор из нескольких Account явный; автоматически первый не берётся.
Список ограничен100 (чтение101 для флага truncated), UI сообщает неполноту.
Явный UUID дополнительно проверяется по membership даже вне первых100:
чужой UUID даёт404. Revoked membership остаётся фактом связи для диагностики,
но не становится действующей. В UI выбранный inactive Account сохраняется
в select и может быть обновлён даже без resource view/формы.

Ответ `arp.diagnostics/1`: label (только введённый email или «мой текущий»),
identity safe UUID/kind/status/verified, accounts metadata+membership status,
selected_account_id и nullable typed report, truncated. В report:

| Поле | Смысл |
|---|---|
| `account_eligible`, `account_issues` | Только условия Identity/membership/Account для выбранного пользователя; не обещание успешного password/email/MFA login |
| `allocation_eligible`, `resource_issues` | Account lifetime, scopes и прежние resource target/forum условия; это не browser authority или разрешение обойти writer |
| `observations` | Wallet locked/not configured, отсутствующий CU для positive quote, исчерпанный metric/period, unverified email |
| `scopes`, `scope_state` | Bounded4 root→leaf, safe UUID/parent/kind/status/start/end и derived state; not_provisioned отдельно от damaged chain |
| `trial` | Только issued_at/expires_at, без receipt hash/lot/payment reference |
| `wallet` | Status, enabled, spendable/reserved/expired-available micro-CU strings; без locked_reason и lots/issuer/order data |
| `configured_limits`, `policy_limits` | Валидированные overrides и значения по плану даже для истёкшего Account; это политика, не runtime admission |
| `observed_at`, snapshot flags | UTC transaction time, реальные READ ONLY/REPEATABLE READ настройки |
| `entry_lockdown`, `admission_evaluated` | Только boolean kill-switch; admission_evaluated всегда false |

Pydantic response whitelist не содержит DSN/env/credentials/password/SID/MFA,
external subject/issuer, raw audit/error/locked_reason, email_hash или
scientific payload. Arbitrary driver text не возвращается: existing safe
boundary выдаёт только503 code/category. Report не читает историю login
и не заявляет причину конкретной прошлой попытки, лишь текущие условия.

## Безопасность read-only снимка

Маршрут использует existing `named_resource_admin`: только auth_session и
platform.resources.manage, не OWNER/API-key/service key. POST имеет Origin и
CSRF proof, MFA требуется и повторно проверяется внутри snapshot. Свежесть
≤5min по-прежнему проверяется **при записи**, а не превращается в false
причину блокировки inactive target. Existing writer path/permissions не расширены.

PostgresAccessStore.read_snapshot открывает независимую connection с
READ ONLY REPEATABLE READ до первого SELECT; она не заимствует writable
transaction из bind_connection. Connect/statement/lock timeouts и UTC прежние.
Checks schema0039 не применяют DDL. Не вызываются lazy root, enroll, wallet
issue/sweep, lifecycle, admission, worker recovery или audit mutation.

SessionService._identity/_load и DemoService._admin получили закрытый
параметр `lock` с прежним default=True. Новый reader вызывает lock=False
только внутри RO snapshot, повторяя весь существующий session/epoch/
credential/current Account/membership/MFA/origin/role verifier без FOR UPDATE.
Session touch без lock и admin mutation без lock явно запрещены. Существующие
writers, Session.verify, login/select/OIDC/email по умолчанию сохраняют locks,
revocation checks и поведение. Решение read-only соответствует состоянию
на момент снимка; revoke, случившийся до его начала, уже запрещает чтение.
Параллельное изменение после начала не создаёт смешанный report.

## UX и допустимые действия

- Разделены «Доступ выбранного пользователя» и «Назначение квот»; scope,
  wallet и budget ограничения не объявляются ошибкой пароля/MFA.
- Status=active при истёкшем сроке не выглядит действующим допуском:
  server-derived state отдельно показывает expired, start/end и точный UUID.
  Указаны МСК и UTC; browser/host timezone не влияет на формат или решение.
  Existing datetime-local для нового CU начисления явно подписан как местное
  время браузера; перед отправкой он, как раньше, переводится в UTC.
- Account/grant expired объясняет необходимость нового периода; страница
  честно сообщает, что его выдача пока не подключена. Fake кнопки renewal
  нет. Closed/suspended/revoked/finance ограничения не предлагается снимать
  выдачей ресурсов; для closed Account явно указан terminal смысл.
- При разрешённой числовой выдаче «Перейти к настройке квот» фокусирует
  существующую форму. Форумный доступ ведёт в existing demo-campaigns.
  «Обновить состояние» работает и для diagnostic-only selection.
- MULTI имеет явное предупреждение об общем действии ресурсов. Отозванное
  участие выбранного subject может сосуществовать с active другим member:
  Account-wide numeric target по прежнему контракту доступен, но membership
  найденного пользователя от этого не восстанавливается.
- NULL override показан как «По плану»,0 как «Задано:0», базовый NULL как
  «без ограничения». Missing budgets не объявляются нулевыми. Старые
  total/spent/reserved/available таблицы остаются read-only.
- Просроченный остаток100 CU не прибавляется к spendable0; объяснено отличие
  projection от активных средств. Locked wallet блокирует CU inputs, но
  не обычные numeric edits при действующем Account. Кошелёк не разблокируется.
- Domain403 (`budget_scope_inactive`, resource wallet/account guards) не
  предлагает бесполезный повторный admin login; MFA/credential ошибки
  сохраняют return_to link. Потеря ответа/идемпотентность CU не изменены.
- Monotonic request generation защищает от устаревших React StrictMode/self
  и email/selection ответов. Resource view обязан вернуть выбранный Account
  UUID; старый/некорректный диагностический протокол не открывает форму.
  После mutation подтверждается перечитанная entitlement_version как раньше.

## Маршруты, тесты, поставка

AUTH00: новый route entry с отдельной admin.resources.diagnostics policy,
read effects, T01/T05/T14; остальные route semantics прежние. AUTH01 binding
на existing external account.resources.admin, programmatic_api=false.
Typed DiagnosticLookup/DiagnosticsResponse добавлены в contract OpenAPI;
TS DTO генерируются AUTH01, proxy allowlist — существующим AUTH06
`generate_proxy_routes.py` из reviewed inventory. Отдельный proxy test
подтверждает новый POST в обеих оболочках и405 для GET.
Новых pages/permissions/DDL/env нет. Итого API290, bindings294, inventory683.

TDD RED UI/native до реализации сохранён. GREEN: API VM-case с настоящими
историческими immutable reservations/claims/postings10 анализов (не UPDATE
spent), expiry/locked wallet/parent paused, revoked/suspended membership,
multiple/foreign UUID, unverified/ambiguous/unknown email; named MFA/Origin/
CSRF/owner/API-key refusal; no target changes; PG write refusal и concurrent
snapshot; revoked MFA и безопасная503. Новые unit проверяют UTC boundaries,
DTO allowlist, locked writer defaults и strict suite coverage.

Общий admin-resources gate и strict PostgreSQL runner включают новые проверки
без skip/empty-suite PASS. Расширены прежние unit gate fixtures под четвёртую
обязательную suite. CI admin_resources.yml остаётся прежним. Дополнительно
проверены session и email/OIDC native regressions, обе Next.js production
сборки и AUTH00/01/proxy/actual OpenAPI parity. Протоколы — scripts/arp02/.
VM UI-приёмка и новые revision/image IDs не подменяются локальными тестами.
См. [VM-порядок](arp02_admin_diagnostics_vm.md).
