# ARP-06 — понятный отказ после подтверждения личности

База75c9eb83700ed5a56d9d7870aaa2665e10949363; проект до реализации12.12.2026.

## Причина и решение

available_accounts возвращает только active membership + active Account с
неистёкшим сроком. Пустой результат до ARP06 терял причину: password/email/OIDC
отвечали account_access_denied. С явным own Account expiry уже распознавался.
Новые URL/методы/DTO не нужны: общий login_denial_code вызывается лишь на
существующем отказе, после проверки proof/активной person Identity и binding.
Он никогда не выдаёт разрешение/SID/выбор аккаунтов и не меняет available_accounts.

| Проверенный случай | Код |
|---|---|
| Active membership, Account active и deadline<=server-now | account_expired |
| Active membership, Account suspended / closed | account_suspended / account_closed |
| Собственная revoked membership | login_membership_revoked |
| Неявный выбор: нет ни одной membership | login_account_missing |
| Неявный выбор: разные причины по собственным аккаунтам | login_accounts_unavailable |
| Явный foreign/missing UUID | прежний единый account_access_denied |
| Неверный/отозванный пароль, email proof, OIDC claims/binding, stale selection | прежний invalid_credential |

Разбор читает только DISTINCT reason categories через JOIN membership→Account
с subject_id уже проверенного пользователя и, при явном выборе, account_id.
Результат ограничен числом CASE-категорий; UUID/названия/сроки/other subjects/
resource scopes/wallet/budgets не возвращаются. Неизвестный persisted status —
generic refusal. Активный пригодный Account по-прежнему выбирается; истёкшие
не добавляются в choices. Несколько разных blockers не объявляются одной
выдуманной причиной. Сам reader не является API/authority.

Password: только после Argon2 и повторной проверки live credential/Identity.
Email: после HMAC/OTP, origin/TTL/attempt checks и verified mailbox resolution.
OIDC: после state, PKCE exchange, signature/issuer/audience/nonce/time checks и
existing issuer+subject binding; email claims не объединяют identities.
Selection: только после current origin-bound subject-bound одноразового state.
MFA/lockdown/rate/CSRF gates, session issuance и cookie writes сохраняются.
Информация о Account не открывается до proof. Специфика MFA/OIDC-admin остаётся
прежней: внешнему admin требуется отдельный поддерживаемый password+MFA вход.

Scope expiry, quota/CU exhaustion и wallet lock не становятся причиной login
refusal при действующем Account. Runtime consumption продолжает проверять их
отдельно. Новые периоды, trial/credit/grant/lot/receipt/postings не создаются,
старые expiry не продлеваются, uncertain/holds не освобождаются.

Существующая транзакционная семантика отказов сохраняется: failed email consume
или selection откатывает свою UoW; проверенный proof сам по себе не становится
SID. Повторный email proof не создаёт повторный trial благодаря immutable
trial receipt. Успешные consume/selection по-прежнему одноразовые; invalid/
expired/used proof не получает lifecycle categories.

## UI и проверка

Общий authClient даёт безопасные инструкции для expiry/suspended/closed/missing/
revoked/mixed. Причина — состояние доступа, без выдуманного сбоя пароля и без
обещания нового trial. LoginScreen использует существующий alert, не navigate
или refresh после refusal. Секреты и raw server message не отображаются.

TDD: native PostgreSQL+ASGI password/email/real signed OIDC proofs и selection;
expiry boundary, foreign/random uniform, wrong proof/CSRF/Origin, multiple,
resource-vs-login separation и repeated expired trial с неизменностью history.
Фиктивны только mail transport и IdP HTTP transport, а RS256 validation реальна.
Unit guard требует обе непустые native suites/no skips; текущий CI auth19 PG16/18
уже имеет apps/api dependencies. Auth04 unit discovery подхватывает новые unit;
auth06 UI gate включает новую suite и прежние auth19-login regressions.

Финал: AUTH00 reviewed source fingerprints, actual ASGI и полное сравнение старых
entries, точные registry/proxy contracts, scoped gates, общий Jest и обе сборки.
ZIP только текущей задачи, полный worklog15, CRC/byte parity. На VM — coherent
3-image release по regular_release/08_december_2026.md, без DDL/секретов и без
ресурсных исправлений. Production UI приёмку выполняет оператор после release.
