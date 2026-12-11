# ADR ARP-01 — индивидуальный профиль и период после trial

Дата: 10.12.2026 (Москва). Решение принято для реализации ARP-02…08.
Известная исходная база: `fa06b784ebc55ef3e37a1e6cd7a7401473676a70` + поставка
ARP-00 `ad5fdd2c86152e139295e3eeca4e84f097b3b6c987bf9079efa8df384e7746af`.
Новая синхронизация Git не запрашивалась и не выполнялась.

## 1. Основание и результат ARP-00 на VM

Снимок `2026-12-10T12:25:49.529321Z`: personal MONO / STARTER; person,
verified email и OWNER membership активны; Account.status=active, но
plan_expires_at=`2026-12-01T13:54:58.647576Z` (16:54:58 МСК). Trial выдан
17.11, срок ровно14 дней. Grant истёк в тот же момент. Account selection
отказан по account_expired; allocation — account_expired + scope_expired.

Исследования: grant total10/spent10/reserved0. Общий Account counter уже
содержит spent10 при тарифном NULL cap. Wallet.status=active, доступно0 CU;
100 CU promotional не потрачены, но просрочены и не свипнуты. Старый budget
cu=100 CU и available в lot projection не являются доступными средствами.
Sponsor действителен до30.12.2026 11:50:37.165836 UTC, analysis available990,
CU10000, concurrency2. Открытых reservations/workers этого Account нет;
entry_lockdown=false. Признаков suspend/revoke в показанных объектах нет.
Полный JSON/PII/UUID пользователя не копируются в репозиторий.

Это подтверждение read-only ARP-00, не факт выдачи нового доступа.
[Безопасная fixture](../../tests/fixtures/arp01/expired_trial.json) заменяет
UUID. Prepared profile v1 и одобренный административный источник в ней —
**гипотетические** факты будущего теста; они не получены с VM и не созданы.
Суммы/даты доступа, расход и нулевой spendable wallet взяты из снимка.

## 2. Три разных действия

| Действие | Изменяет | Необходимые границы |
|---|---|---|
| `edit_policy` | Только новую immutable revision подготовленного профиля, его head, command receipt и audit | Named ADMIN + personal current session, fresh MFA≤5min, Origin/CSRF; account/subject/profile CAS. Срок/статус/действующий entitlement/ресурсы при этом не меняются |
| `issue_access` | Новый период, resource scope/budgets, active binding, активацию выбранной revision, Account plan/deadline mirror, отдельный promotional lot при явной сумме | Отдельная явная команда; fresh MFA≤5min; transaction locks/CAS/replay/audit; проверка жизненного цикла, funding и quiescence |
| Runtime consumption | Реальный reserve/start/extend/publication/settle, usage/lot postings | Current Identity/Account/membership, channel/capabilities/objects, новый binding и все бюджеты; wallet FEFO; AUTH12/13/PGV guards |

`apps/api/accounts/personal_access_contract.py` реализует DTO, строгий parser,
канонический digest и **чистое планирование** `build_transition_plan`.
Ни функция, ни успешная валидация не дают полномочий. Snapshot-модели
внутренние: будущий сервис строит их из собственных authoritative readers
в транзакции. Принимать snapshot/approved_for_admin/spent/available от
браузера запрещено. Auth actor всегда серверный; operator:local не
подставляется в HTTP. В ARP-01 нет writers, API, UI или runtime import wiring.
`TransitionPlan.runtime_effect` всегда `none`.

Edit prepared policy разрешён для истёкшего/приостановленного Account, но
не закрытого terminal Account; writer должен проверить существующую связь
выбранного subject, а не создавать/сливать её по email. Редактирование не
снимает suspend/revoke/finance locks и не меняет runtime capabilities.
Issue затем отдельно требует активные person/membership/Account status.

## 3. Семантика профиля и времени

Профиль привязан к **Account**, не к email и не к отдельному участнику.
MONO сохраняет Account/tenant/subject/историю. MULTI затрагивает весь Account:
нужен acknowledgment с его UUID; ложный client mono проверяется по persisted
Account и версии. Seats/OWNER/Identity role/membership не редактируются.

Планы первого контракта: starter/professional/enterprise, с их существующими
capabilities. internal/demo/forum не переводятся этим контрактом. Произвольные
feature/model/stage overrides исключены; их отдельный срез возможен в ARP-05.
ADMIN permission не получается из plan или числового ресурса.

Каждая revision — полный replacement: все три numeric поля обязательны.
`null` — наследовать значение плана (оно может оказаться безлимитным);
пропуск поля — ошибка; 0 допустим для total analyses/API, не для rows.
Самостоятельного «unlimited» override нет. Concurrency — обязательный finite
integer1…32. Max rows1…1e9; API/total analyses0…1e9. Boolean/string/float
вместо integer отвергаются. Числа не обнуляют spent/reserved и не дают
прав на запрещённые функции. Основание1…256 символов с непробельным текстом.

Total analyses — накопительный Account total через все периоды, не прибавка
и не reset. В кейсе VM total20/spent10 даёт ещё10; period envelope20 не
отменит оставшийся Account потолок10. API — календарный UTC-месяц, а не
30 дней/срок периода. Каждый затронутый месяц требует finite source budget;
если end ровно01.01 00:00 UTC, январь уже не входит. Concurrency учитывает
все незавершённые работы Account и общий parent; числа total/reserved/available
показываются раздельно. Сам snapshot расхода не заменяет runtime reservation.

`issue_access` v1 начинается только немедленно: start устанавливает серверное
transaction time. Client starts_at/backdating/scheduling не принимаются.
End — timezone-aware instant, приводится к UTC; `start < end ≤ start+366days`.
Период `[start,end)`: при равенстве end доступ истёк. UI показывает UTC instant
и локальное представление с пояснением TZ. Пока preview открыт, commit time
и calendar month могут измениться: сервис перечитывает и отклоняет stale
funding/API period, а не применяет вчерашний preview.

## 4. Выбранная модель периода и ресурсов

**Новый immutable administrative period + новый scope kind=`access_period`
+ один versioned active head на Account. Старый trial остаётся целым.**

Существующий0039 имеет `auth12_account_scope`/`auth12_grant_scope`: по одному
account/grant на Account. `auth12_scope_guard` запрещает менять сроки/parent
и terminal closed;0036 запрещает править trial receipt;0033 сохраняет срок
и source lot. Эти ограничения подтверждены реальным PostgreSQL-тестом.

Новый scope kind добавляется будущей миграцией; это не второй kind=grant и
не фиктивный sponsor. Его account_id указывает прежний Account, scope_id —
новый серверный UUID, parent_id — явно одобренный **root sponsor** нового
основания. Старые unique indexes account/grant остаются. Старые checks и
scope guard расширяются только для нового kind, сохраняя инварианты всех
старых kinds и неизменяемость сроков/bindings.

Две составляющие admission в period mode:

```mermaid
flowchart TD
  H["Active head Account"] --> P["Immutable period и revision"]
  P --> N["Новый access_period scope"]
  N --> F["Одобренный sponsor"]
  P --> C["Глобальные counters прежнего Account"]
  C --> L["Старые postings и analysis claims"]
```

- **Funding path:** новый access_period→выбранный sponsor; новые finite
  budgets CU/analysis/concurrency и API по UTC-месяцам. Legacy grant и его
  parent funding больше не выбираются для новых admission этого binding.
  Их даты, бюджеты и проводки остаются историческими и видны как legacy.
- **Counter leg:** прежний account scope используется для Account-wide
  analysis/API/concurrency counters. Сохраняются accumulated spent/claims/
  reservations; один run не считается повторно. Его старый parent относится
  к старому funding path, а не к новому. Это **явная новая семантика resolver**,
  не обход `_scope_lifetime` старой цепочки. Старые account CU budgets не
  служат деньгами/новым funding: новые CU контролируют period+source+wallet.
- Account scope для counter leg должен иметь id=account_id, kind=account,
  бессрочный ends_at и допустимый status/start. Обычный отсутствующий root
  можно явно создать в транзакции выдачи без grant. Несовместимую или
  повреждённую legacy цепочку переход не чинит: counter_scope_incompatible.
- В первом срезе переход допускается лишь при quiescent **целевом Account**:
  нет pending/running reservations, queued/running/uncertain workers и
  ненулевых reserved по его global counters/wallet. Иначе access_transition_busy.
  Операции других пользователей общего sponsor не останавливаются; их
  резервы уменьшают доступную source capacity. Указанный VM Account quiescent.

Quiescence — сознательное ограничение v1: нынешние start/extend и worker
publication перечитывают `_chain(account)`, а не только pinned allocations.
Менять funding под незавершённой работой сейчас небезопасно. Переход не
выполняет cancel/kill/release/resubmit, не объявляет uncertain завершённым.
Поддержка переключения при работающих jobs потребует отдельного контракта
пинования периода для **всех** этих путей. Edit prepared policy при этом
доступен; действующая политика остаётся прежней до issue.

Существующий active period можно заменить новым при quiescence и явном
expected_current_period_id. Исторические окна могут пересекаться, но active
head для **новых admission** всегда один. Старые period rows/heads events
не переписываются и не переиспользуются; простой возврат указателя на старый
период запрещён. Renewal — ещё один новый период с новой явной командой.

При наличии head `mode=period` отсутствие/expiry/неактивность выбранного
периода/профиля/scope даёт отказ, **без fallback** на legacy root/grant,
ENV principal или browser state. Отсутствие head — прежний legacy resolver.
Пока все readers не готовы, никакой head активировать нельзя.

## 5. Funding и CU

Указываются sponsor UUID, scope version и версии необходимых budget rows.
Источник должен быть root sponsor, отдельно одобренным для admin access;
его row/status/version читаются из будущего authoritative allowlist.
Миграция не одобряет пилотный pool автоматически. Срок источника покрывает
весь период; каждый бюджет finite и имеет необходимый available после
spent/reserved. В запросе нет expand_parent_budgets, смены parent status
или продления общего sponsor. При нехватке — отказ до каких-либо эффектов.

Envelope явный и конечный: analyses, API/month, concurrency, CU micro.
Это потолки периода; эффективный остаток — minimum ограничений Account,
period и parent. В момент issue source capacity проверяется под блокировкой,
но весь envelope **не резервируется заранее**. Это shared runtime ceiling,
не финансовый escrow и не гарантия эксклюзивного остатка на весь срок.
Другие участники могут расходовать source между командами; каждый runtime
reserve атомарно проверяет его снова. Требуется явный shared-funding ack.
Тихое увеличение общего лимита или его освобождение не допускается.

`credit.micro_cu` — отдельная явная дополнительная выдача0…1e12 micro-CU,
1 CU=1e6 micro-CU; она не больше CU envelope. Новая выдача только promotional,
origin_ref=`arp-access:<server command UUID>`, срок lot=period.end.
При credit0 lot не создаётся. Source/purchased/refund/paid flag и ручной
wallet balance не являются client inputs. Wallet may be explicitly created
при положительной выдаче в той же транзакции; locked wallet даёт отказ.

Доступный wallet **после** выдачи должен покрывать CU envelope. В расчёт
входит только текущий spendable balance; старые expired_available исключены.
Покупные unexpired credits сохраняют свои правила и могут покрывать envelope
при credit0. Истёкшие promotional100 CU VM не оживают: для нового envelope
100 CU при wallet0 нужна новая явная выдача100 CU и подходящий источник.
Исходный lot/receipt/postings не меняются и не повторяются по email login.

## 6. Команды, версии и атомарность будущего writer

JSON command schemas/examples: рядом с ADR. Версия `arp.personal_access/1`;
unknown fields, duplicate JSON keys, NaN/Infinity и типовые подмены запрещены.
Даты нормализуются до digest; порядок полей/другой offset того же instant не
меняют hash. Parser/validation возвращают фиксированный ContractError code,
без raw body/validation inputs/serializer warnings. UUID/email не AuthN.

Preconditions: Account entitlement_version, выбранный subject_version,
account_type, prepared profile version; для issue ещё access head version
(0=legacy), previous period UUID (NULL=legacy), sponsor и budget versions.
Фактические target/member/account/root/source статусы читаются сервером.
Login proof/MFA/actor/channel невозможно прислать как поля command.

Idempotency namespace: `(actor_id,account_id,operation,key_digest)`.
Payload digest включает весь нормализованный контракт. Повтор того же
key/body возвращает сохранённый receipt даже после смены версий; другое
содержимое —409 idempotency_conflict. Версии не перечитываются до возврата
совпавшего receipt, но текущая named ADMIN authority и target visibility
проверяются заново. Key raw не хранится в command/audit.

Будущий порядок issue, одна UoW:

1. Проверить session/Origin/CSRF, named platform ADMIN и MFA≤5min; не
   принимать OWNER/API-key/service key как admin user. Получить actor на сервере.
2. Lock Account→head/profile→Identity/membership; проверить replay receipt.
   Re-read все expected versions/статусы/тип; closed/suspended Account,
   suspended/service Identity, revoked/missing membership, forum, finance
   lock и явный paused/closed/not-started/inconsistent resource не лечатся.
   Истёкшие **временные** trial Account/grant разрешают новый явный период.
3. Проверить target quiescence, active binding, shared source approval,
   source lifetime и budgets. Sponsor/budget rows lock в общем стабильном
   порядке, согласованном с reserve. Re-read clock/month. Нельзя доверять
   snapshot чистого planner или browser preview. Сверить новое numeric policy
   с accumulated spent/reserved. Не сбрасывать существующие counters.
4. Создать новый period/scope/envelope, lot при credit>0, активировать выбранную
   profile revision через новый access head, обновить Account plan/deadline
   mirror с entitlement_version+1, сохранить binding event и immutable receipt.
   Account.status/membership/Identity/seats/tenant не меняются. Existing SID
   не продлевается/не восстанавливается; новый login проходит обычный proof.
5. Mandatory audit с named actor, reason, before/after versions, UUID периода,
   source и aggregate изменения; никаких научных данных. Сбой любой записи
   или audit откатывает всё, включая CU/head/Account mirrors.

Lock порядок Account-first уже принят reserve/start/extend. Детальный общий
порядок profile/head/source locks и конкурентные edit/issue/reserve/close/
wallet-refund тесты обязательны в ARP-03/04 до подключения writers.

## 7. Миграция: выбран следующий номер и additive структура

Проверенная локальная цепочка0019…0039 (она же применена тестовым мигратором).
**Следующая плановая миграция: `0040_admin_personal_access`.** Здесь нет
0040 SQL/мигратора и применения. Перед ARP-04 повторно сверить актуальную
Git/VM цепочку: если0040 уже занят, выбрать следующий номер и обновить ADR,
не переписывать доставленный SQL/checksum. Native gate сейчас фиксирует
максимум0039 как основание этого решения и потребует явного review при смене.

План таблиц/ключей0040:

| Таблица | Факт и инварианты |
|---|---|
| `auth_personal_profile_revisions` | Immutable `(account_id,version)` + validated policy, actor/time/command; не текущий runtime профиль сам по себе |
| `auth_personal_profile_heads` | Один latest prepared version на Account; CAS; ссылка на ту же account revision |
| `auth_account_access_periods` | Immutable period UUID, Account, profile version, new scope, funding source, window/envelope, previous period, command, optional unique credit_lot_id |
| `auth_account_access_heads` | Один Account PK, mode=period, monotonically versioned active period; composite FK `(account_id,period_id)` исключает чужой период |
| `auth_account_access_events` | Append-only binding transitions: before/after period/head versions; нельзя восстановить старый period простым UPDATE head |
| `auth_admin_access_funding_sources` | Пустой по умолчанию authoritative allowlist root sponsors, status/version, actor/reason; trusted provisioning, не client flag |
| `auth_personal_access_commands` | Immutable receipt + actor/account/operation/key_digest unique, payload_digest; command↔period↔lot one-to-one для positive credit |

Profile→period FK также composite по Account, period→scope/funding взаимные
bindings проверяются триггером. New access_period scope: fresh UUID !=Account,
account_id=Account, parent.kind=sponsor/root, strict finite ends; uniqueness
period.scope_id. Старые kind checks обновляются адресно по introspection;
нельзя слепо удалять все CHECK/trigger. Старые `auth12_*` semantics и
`auth39_*` finite concurrency/CU safeguards для старых kinds сохраняются.
New period CU/concurrency всегда finite. Старые source/grant bindings,
receipts, lots, postings, allocations и analysis_claims не переносятся,
не удаляются и не пересчитываются. Их FK остаются валидны.

## 8. Обязательное runtime подключение и rollback

До первой активации новой модели ARP-03/04/05/08 должны совместно обновить:
Account effective caps/auth selection/current context/API-key readers;
reserve/start/extend и settlement allocation readers; worker authority /
publication / restore / positive remote completion; resource admin view и
writers; wallet diagnostics/ARP00. Для старых reservations источники settlement
по-прежнему pinned allocations; новая binding не оправдывает их перепривязку.
Global analysis/API/concurrency charging — union distinct budget IDs counter
leg + funding path; нельзя дважды списать одинаковый budget.

Legacy `/admin/resources/allocations` должен **отказывать** period-managed
Account до записи (например personal_profile_managed), а не менять отдельные
legacy overrides за спиной active profile. Это fence ARP-03/05, не реализован
в этой поставке. Period-mode diagnostics честно помечают legacy rows, чтобы
старый grant10/CU100 не выдавался за действующий остаток.

Активация допускается только после coherent release всех читателей и
consumer parity tests. Deploy/readiness compatibility marker и release
preflight обязаны проверять поддержку `arp.personal_access/1`.
**После первого issue rollback допускается только на contract-aware images.**
Старый образ на обычном Account без legacy grant способен пропустить period
ceiling: старый renderer/API baseline не является безопасным rollback сам по
себе. ARP-08 должен блокировать такой rollback при наличии period heads;
аварийный режим — fail-closed через согласованное обслуживание, не удаление
heads/данных и не fallback на legacy. Если безопасная совместимая rollback
цель не подготовлена, первую активацию делать нельзя. До активации0040/heads
нынешний штатный release/rollback остаётся прежним.

## 9. Отклонённые альтернативы

| Вариант | Причина отказа |
|---|---|
| Продлить только Account | Старый grant просрочен, analyses10/10, wallet0 |
| UPDATE срока/parent старого grant/root | Нарушает immutable binding и историческое основание |
| Второй legacy grant | Нарушает действующий unique index; снятие unique сломает старый `_chain` с fetchone |
| Новый Account/tenant для того же email | Теряет continuity истории/владения/claims; объединение Identity по email недопустимо |
| New period как kind=sponsor | Скрывает его принадлежность Account и семантику budget hierarchy |
| Просто игнорировать grant во всех guards | Убирает funding/lifetime ceilings и создаёт обход для остальных пользователей |
| Пересоздать старые CU/обнулить spent/holds | Нарушает финансовую историю/uncertain semantics и даёт повторную выдачу |
| Переключать period при работающих jobs | Current start/extend/publication выбирают изменяемый Account chain; нужен отдельный reservation-pinning контракт |
| Изменение общего pilot sponsor автоматически | Меняет условия/ёмкость для других участников, не является персональным продлением |

## 10. Готовность ARP-01 и последующие работы

ARP-01 реализует договорённости в Pydantic DTO/parser/pure planner, JSON Schema
и воспроизводимых examples; TDD RED/GREEN; native proof текущих DB инвариантов.
Нет runtime writers/HTTP guards/DDL0040/feature flag или исправления пользователя.
Доказательство личности, свежесть MFA, transactional locking/replay/mandatory
audit остаются обязанностью будущего сервиса, не чистой функции.

ARP-02 использует reason/counter/funding модель для UX; ARP-03 реализует named
commands и lifecycle, ARP-04 —0040/period resolver/финансирование; ARP-05 —
профиль и consumer guards; ARP-06 — login reasons; ARP-07/08 — сквозные
HTTP/native/rollback/release приёмки. Quiescence, новые CU и источник должны
быть явно видны в UI до применения. Положительный итог для VM проверяется
только после этих этапов новым login и реальной научной операцией.

Для ARP-01 не нужны команды VM, rebuild/restart, миграция или новый bundle:
контракт не импортирован runtime. Проверяется Python compile/schema generation
и существующие auth/resource gates. Пакет накладывается поверх ARP-00;
полный worklog14 включён, неизменённые ARP-00 файлы повторно не поставляются.

### ARP-04 реализация (база241087c)

Выбранный additive номер подтверждён:0040_admin_personal_access. Writer и единый
reader реализованы; activation отдельно требует current+captured rollback API с
contract marker. Полная схема/ограничения: ../arp04_resources.md. Уточнение bounds:
366 дней в полуоткрытом UTC окне могут пересечь14 месяцев, поэтому FundingSnapshot
разрешает17 записей (3 lifetime+14 API), а не16. Окно доступа не расширено.
