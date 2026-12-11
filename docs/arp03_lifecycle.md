# ARP-03 — named ADMIN lifecycle

Дата: 11.12.2026, Москва. База: cd792e19e6bb75df7d176d91270624625300da87.

## Решение и граница этапа

POST `/v1/admin/resources/lifecycle` — узкая HTTP-команда, не универсальный
AccountChange и не trusted operator CLI. Действуют `suspend_account` и
`restore_account`. Восстановление меняет только suspended → active, приостановка
только active → suspended; deadline/plan/tenant/Identity/membership сохраняются.
Обе операции отзывают все ещё живые SID и login challenges **этого Account**.
Старые SID не оживают при восстановлении; новый вход требует обычного proof/MFA.
Истёкший Account после восстановления статуса остаётся истёкшим.

`issue_access` принимает контракт ARP-01, но отвечает 409
`access_resources_not_ready` после проверки authority/target/CAS/lifecycle.
Account deadline, scope, profile/head, CU и successful receipt не записываются.
Это обязательный барьер ADR ARP-01: нельзя открыть Account-only доступ, пока
ARP-04 не реализовал атомарный period/funding writer и согласованные consumers.
Не вводятся fake period, legacy fallback, скрытый feature flag или SQL 0040.
ARP-03 не является сквозным восстановлением expired trial. ARP-04/05 должны
подключить ресурсную выдачу; ARP-06…08 — отказ при входе и сквозную приёмку.

## Контракт и authority

`arp.lifecycle/1`: operation, Account UUID, выбранный subject UUID,
expected_account_version, expected_subject_version, expected_account_type,
acknowledge_multi_account_id (обязателен для MULTI, null для MONO), основание
1…256 символов и idempotency_key 16…128 символов. Bool/string вместо версий,
unknown fields, duplicate JSON keys, NaN/Infinity и body >16KiB отвергаются.
Actor, role, arbitrary patch, plan, срок, CU, tenant, seats или membership
в body не принимаются. UUID выбирает связанную membership, не доказывает личность.
Диагностика ARP-02 дополнена authoritative subject_version для CAS.

Нужны текущая person ADMIN auth_session, разрешение platform.resources.manage,
MFA не старше 5 минут (будущее время отвергается), Origin и CSRF. OWNER,
API/service keys и подставленный browser actor не получают полномочий.
Текущий Account администратора нельзя приостановить/восстановить этой командой.
Поддержаны только starter/professional/enterprise, не internal/demo/forum.
Closed Account, suspended/service Identity, revoked/missing membership не чинятся.
Restore и issue отвергают locked wallet; suspend не снимает финансовую блокировку
и остаётся доступен как ограничивающая операция. Ресурсные paused/closed scopes,
trial receipts, expired lots, purchased/refund/dispute и uncertain holds не меняются.

## Транзакция, гонки и аудит

Предварительный admin read без touch/locks не выдаёт полномочий на запись.
Далее Account актёра и target блокируются в сортированном UUID-порядке,
Identity — также в сортированном порядке; named authority/MFA проверяется
повторно с locks. Actor/target membership удерживаются до commit. При
конкурентном изменении actor role/session/MFA прежний proof недостаточен.
Остальные существующие writers могут брать locks иначе; PostgreSQL deadlock /
serialization abort превращается в безопасный 409, без частичного применения.
Время берётся из server clock после ожидания locks, не из preview.

Account lock сериализует изменения и replay. Ключ в существующей immutable
0038 auth_resource_commands имеет namespace digest
`[arp.lifecycle.command/1, operation, raw_key]`; уникальность actor/account/key
даёт отдельный operation namespace без смешивания с numeric allocation.
Raw key не сохраняется. Digest нормализованного body связан с receipt.
Authority и target visibility проверяются до replay; идентичный receipt
возвращается до CAS, другое содержимое того же key —409. Current versions и
состояния перечитываются для новой команды. Replay — исторический receipt;
UI затем обновляет authoritative диагностику, а не принимает receipt за admission.

AccountLifecycle.apply_locked — transaction seam с обязательным audit callback.
Исходные change/membership trusted CLI не монтируются и сохраняют operator audit.
HTTP аудит — auth_account_changed с текущим subject, actor_via=auth_session,
reason, before/after versions и command UUID. Account change, account-scoped
credential invalidation, outbox audit и immutable receipt — одна UoW.
Ошибка audit/receipt/DB откатывает всё. Ни ledger, ни budgets, ни seats не пишутся.
Внешний audit sink не коммитится внутри транзакции.

## UX и проверка

В существующем /admin/resources обеих оболочек появился отдельный блок состояния
для найденного пользователя. Перед отправкой нужны основание и явное подтверждение,
для MULTI — второе подтверждение воздействия на всех участников с UUID Account.
Locked wallet/closed/inactive Identity/member отключают восстановление; self
текущий Account скрывает форму. Квоты остаются отдельной командой.
При потере ответа key сохраняется для повторной отправки того же body.
Новая цель/версия remount формы очищает старый черновик; старый async response
не вызывает reload другого Account. На время команды переключение target блокировано.
После receipt перечитываются диагностика и ресурсный view, а не заявляется
готовность вычислений. Domain refusals не предлагают MFA как исправление срока. UI не отправляет
CAS-версии вне Number.isSafeInteger: округление bigint не должно превратить
устаревший snapshot в допустимую команду.
Новый период пока недоступен и явно подписан ARP-04.

В admin-resources добавлены unit/UI/proxy tests, строгий native gate требует
пятую непустую suite test_arp03_lifecycle.py без skips. CI admin_resources.yml
использует тот же gate на Ubuntu/Windows и PostgreSQL16/18. PGV historical
allowlists расширены ровно новым reviewed route, запреты drift сохранены.
Новый UI блок не содержит научных таблиц/рендеров; PGV coverage запускается
в профильном gate. AUTH00 review/inventory и AUTH01 DTO/binding/proxy обновлены.

Локальные команды после staging manifest:

```powershell
git add --pathspec-from-file=scripts/arp03/files.txt
python scripts/local_gates.py --only "admin-resources,pgv-png-overflow,auth00,auth01,jest" --skip-install
```

Native CI использует explicit disposable CISSTAT_AUTH_TEST_DSN, никогда production.
Опциональный локальный helper scripts/arp03/run_native.py требует pgserver,
создаёт throwaway TCP-only PG и не печатает DSN; это не изменение production UDS.
OpenAPI сравнение учитывает только известное округление PostgreSQL int8 MAX
в FastAPI Schema.maximum float; в опубликованную схему возвращается точное
целое Pydantic. Regression проверяет MAX принимается, MAX+1 отвергается,
итоговая схема содержит точный integer MAX; остальные collision guards прежние.
Фактические результаты поставки — scripts/arp03/protocols и worklog14.
