> ARP-04 (база241087c): реализованы explicit0040, funded access_period,
> immutable profile/period/receipt, named preview/issue, authoritative readers и
> compatibility fence. Автоматического допуска на VM нет; deployment/activation
> описаны в docs/arp04_resources_vm.md. Полная форма профиля остаётся ARP-05.
> Ниже сохранены исходный план и исторические статусы предыдущих поставок.

# AUTH — индивидуальный доступ и квоты через администратора

> ARP-08 (база8dc27b8): добавлены обязательный сводный contract/SQL/delivery
> verifier, reviewed wire baseline и программа фактической VM-приёмки.
> Runtime/новые миграции не меняются. Техническая поставка и funded production
> приёмка учитываются раздельно; новая выдача без согласованных параметров pending.

Дата: 10.12.2026, Москва. Исследованная ревизия:
`d4de4ceca2d8d5488cca706b67bee2b8a8a074bb`.
Статус исходного исследования: план без реализации. Обновление 10.12.2026:
ARP-00 реализован и проверен на VM, причина установлена (§11).
ARP-01 реализован как ADR/строгий контракт/чистый planner (§12);
ARP-02 добавляет named ADMIN диагностику и UX (§13). Новый runtime
допуск/периоды/миграции ARP-04…08 ещё не реализованы; ARP-03 добавляет
узкие named lifecycle команды (§14), без unfunded продления срока.

## 1. Вывод

Существующий `/admin/resources` управляет числовыми ресурсами уже действующего
аккаунта. Он не является полным интерфейсом администрирования жизненного цикла
доступа. Поэтому администратор может найти пользователя, увидеть его бюджеты,
но не сможет назначить ресурсы при истёкшем/приостановленном доступе.
Для задачи «администратор задаёт индивидуальные условия работы» функционала
недостаточно: требуется согласовать доступ, возможности и ресурсное обеспечение.

Таблица «Действующие бюджеты и расход» — отчётная проекция. Ячейки таблицы
никогда не были редактируемыми. Изменения вводятся выше, в форме «Лимиты и
начисления». Изменять использованное/зарезервированное напрямую нельзя.

## 2. Что подтверждено по пользовательскому сценарию

Пользователь сообщил, что в карточке найденного аккаунта отображается:
«Аккаунт или ресурсный доступ неактивен. Выдача ресурсов не продлевает срок
доступа». В коде этот текст отображается исключительно при `can_allocate=false`.
В таком случае отключается весь fieldset формы назначения ресурсов.

Сервер вычисляет `can_allocate` как сочетание условий:

- Account.status = active;
- plan_expires_at отсутствует либо серверное время строго меньше этого срока;
- все найденные уровни ресурсной цепочки active, уже начались и ещё не истекли.

Отсюда установлен класс причины блокировки формы. Точный нарушенный срок или
статус для указанного в обращении email ещё не установлен: сведения о плане,
Account.status, plan_expires_at и конкретном scope из production не получены.
Показанное сообщение не доказывает, что пользователь заблокирован вручную.

Администраторская MFA и право управления уже проверяются при чтении карточки.
Отдельная свежесть MFA до 5 минут проверяется при записи. Истечение этого окна
может дать 403 при сохранении; само по себе оно не формирует указанный текст
и не является условием `can_allocate`.

## 3. Почему вход тоже может быть запрещён

При password/email/OIDC-входе общий available_accounts отбирает аккаунты с
активным membership и действующим Account. В email-пути, когда подходящих
аккаунтов нет, возвращается `account_access_denied`. Клиент показывает именно
сообщение из обращения: «Доступ к аккаунту запрещён. Обратитесь к владельцу
или администратору». Поэтому истёкший Account тоже может приводить к общему
отказу вместо специального текста «Срок доступа истёк».

Для уже выбранного аккаунта/существующей сессии есть отдельные проверки и
код `account_expired`. Таким образом, пользовательские сообщения различаются
между путями входа. Улучшение диагностики должно учитывать этот разрыв и
сохранять защиту от раскрытия существования чужих аккаунтов.

Истечение только ресурсного scope при действующем Account само по себе не
объясняет отказ account selection: логин фильтрует Account, вычислительный
admission отдельно проверяет ресурсную цепочку. Не следует смешивать эти причины.

## 4. Что реально настраивается сейчас

| Параметр | Текущее поведение |
|---|---|
| Поиск по email | Подтверждённый email активной person Identity; active membership; неоднозначные привязки — отказ; при нескольких Account нужен выбор |
| Строки датасета | Индивидуальный числовой предел, 1…1 000 000 000; пустое поле возвращает значение базового плана |
| API | Индивидуальный предел за календарный UTC-месяц, 0…1 000 000 000; не выдаёт само право can_use_api |
| Исследования | Итоговый предел общего числа исследований, 0…1 000 000 000; не прибавка к остатку; прошлый учтённый расход сохраняется |
| Одновременные операции | 1…32; NULL/безлимит разрешён лишь INTERNAL с единственным корневым account scope без sponsor/grant |
| CU | Дополнительное promotional начисление, не изменение баланса вручную; до 1 000 000 CU за команду, до 6 знаков после запятой; срок только нового начисления |
| Срок доступа Account | Не редактируется этой панелью |
| Статус Account, membership | Не редактируются этой панелью |
| План/набор функций | Выбираются сохранённым Account.plan, индивидуального функционального профиля в этой панели нет |
| Родительские бюджеты | Могут ограничить выдачу; минимальное увеличение общей числовой ёмкости — только по явной опции и с аудитом; сроки это не продлевает |
| Таблица бюджетов | Только просмотр total/spent/reserved/available по уровням цепочки |
| MULTI | Квоты общие для Account, следовательно затрагивают всех его участников |

Числа — не вся политика доступа. Например, увеличение API-лимита не открывает
API при запрещённом capability; выдача CU не разрешает tuning/custom-модели.
Базовые возможности определены в plans.py: STARTER допускает bounded baseline,
PROFESSIONAL/ENTERPRISE — также tuning/custom; INTERNAL — отдельный служебный
entitlement, не обычный персональный коммерческий профиль.

Числовые ресурсы уже управляются с named ADMIN/MFA, Origin/CSRF, основанием,
CAS entitlement_version и идемпотентной командой. Квоты, проводки/начисление,
receipt и обязательный audit intent коммитятся одной транзакцией.

## 5. Особенность личного демо

Самостоятельный verified-email trial создаёт MONO Account на плане STARTER.
Кодовый профиль: 14 дней, 10 исследований, 100 CU, одна одновременная операция,
50 000 строк; API-лимит STARTER — 1 000 в UTC-месяц. Фактические days/CU/analyses
при регистрации читаются из сохранённого пула. Это общая политика реализации,
а не проверенные настройки конкретного email из обращения.

Первая выдача фиксирует сразу несколько разных сроков/оснований:

- Account.plan_expires_at;
- конечный grant в цепочке sponsor → account → grant;
- expires_at promotional CU;
- неизменяемую запись факта первого trial.

Повторный подтверждённый вход не продлевает trial и не выдаёт CU повторно:
enroll при существующей записи сразу возвращает False.

Сроки/parent_id уже выданного scope неизменяемы: триггер auth12_scope_guard
разрешает обновлять только status и version, причём closed терминален.
Кроме того, действующая схема допускает только один account scope и один
kind=grant на Account. Поэтому план «просто изменить дату Account и затем
создать ещё один grant» не совместим с текущими инвариантами.
Старые trial receipts и credit lots тоже нельзя переписывать.

Срок sponsor общего пилота конечен. Его автоматическое продление или увеличение
не должно скрыто менять условия других участников. Планирование нового периода
требует явного решения о персональном основании и его источнике ресурсов.

## 6. Целевая модель интерфейса

Поток: verified email → выбор Account → диагностика → индивидуальный профиль →
предпросмотр последствий → применение с основанием → проверка нового входа и
реальной операции.

Профиль состоит из трёх раздельных блоков:

1. **Доступ:** срок, состояние, разрешённый период работы; явная выдача/продление
   административного допуска. Настройка профиля не должна сама отменять suspend,
   отзыв membership, закрытие Account или финансовую блокировку.
2. **Возможности:** базовый план; при необходимости отдельный versioned whitelist
   индивидуальных возможностей/этапов, проверяемый единым серверным resolver.
   Роль пользователя и административные полномочия от этого не меняются.
3. **Ресурсы:** строки, API, исследования, параллельность, дополнительный CU и его
   срок; текущий расход/резервы; родительские ограничения и реальные доступные остатки.

Таблица расхода остаётся отчётной. Редактируется профиль. Администратор видит,
почему пользователь не может войти и почему отдельная операция недоступна.
Для неактивного Account можно подготовить/изменить допустимый профиль; выдача
фактического доступа выполняется явно и отдельно проверяется сервером.

## 7. План реализации

| ID | Работа | Результат и критерий готовности |
|---|---|---|
| ARP-00 | Read-only разбор конкретного Account | Проверены account_id/тип/план/статус/срок, нужная Identity/membership, trial receipt, статусы/сроки scope, состояние wallet и разрешённые к показу коды отказов. Получена точная причина без DSN, токенов, секретов и научного payload. Никаких исправляющих UPDATE |
| ARP-01 | Контракт индивидуального профиля и перехода после trial | ADR разделяет edit-policy, issue-access и runtime consumption. Фиксирует моно-/мультиаккаунты, сроки/UTC, total limits, источник CU, ограничения parent и immutable history. Выбирает совместимую модель нового периода/допуска, учитывая immutable scope и один grant на Account; номер миграции — после сверки актуальной цепочки |
| ARP-02 | Администраторская диагностика и UX | Сервер возвращает структурированные причины: account expired/suspended/closed, grant expired, parent inactive и т.п.; UI показывает точный блокирующий уровень и доступное действие. Пустое/нулевое/безлимитное значение различаются. Сроки показаны с пояснением часового пояса |
| ARP-03 | Безопасное управление жизненным циклом | Новый named ADMIN/MFA orchestration для явной выдачи/продления доступа и допустимого восстановления состояния. Используется доменная логика AccountLifecycle, но trusted operator CLI не монтируется в HTTP. Актор аудита — текущий администратор, а не operator:local. Account/tenant/история сохраняются; closed/revoked/finance locks не снимаются автоматически |
| ARP-04 | Согласование периода с ресурсами | Новый административный период связан с допустимым ресурсным основанием и finite funding. Истёкшие trial scopes/receipts/lots и старые postings не переписываются; старые резервы не освобождаются. Не меняются общие sponsor/campaign сроки для всех пользователей. Недостаточная общая ёмкость объясняется до применения |
| ARP-05 | Индивидуальные квоты и, при необходимости, возможности | Числовой профиль применяется к выбранному Account; предпросмотр показывает итоговые доступные ресурсы после spent/reserved и ограничений всей цепочки. Дополнительный CU — отдельное явное начисление. Уточняется набор функций, если нужен более тонкий профиль, чем базовый план. Все consumers используют единые authoritative readers |
| ARP-06 | Понятный отказ при входе | После успешного доказательства личности истёкший доступ не выглядит необъяснимым запретом; корректные причины для отсутствующего membership/Account. Отказы для недоказанного/чужого пользователя не раскрывают наличие email/Account. Повторный email login не открывает новый trial |
| ARP-07 | TDD, security и регрессии | RED исходного expired-trial сценария; GREEN после нового допуска. Native PostgreSQL/настоящий HTTP, MFA/CSRF/CAS/replay/concurrency/audit rollback, точная граница срока; ниже перечислены обязательные сценарии |
| ARP-08 | Контракты, поставка и VM-приёмка | AUTH00 review/inventory, AUTH01 registry/DTOs и proxy allowlist по фактическим новым маршрутам; local_gates/CI; миграция без правки старых checksum; обе оболочки/builds; стандартный ZIP/worklog и coherent release с пользовательской приёмкой |

Зависимости: ARP-00 → ARP-01; после контракта ARP-02/03/04/05 → ARP-06/07 →
ARP-08. Проектирование должно закончиться до реализации команд записи.

Рекомендую первую поставку ограничить сквозным **доступ + срок + индивидуальные
числовые квоты**, используя уже существующие возможности базового плана.
Произвольные индивидуальные функции/этапы — отдельный следующий срез ARP-05,
если такой смысл «кастомного дизайна» будет выбран; модель должна это предусмотреть,
но не вводить неконтролируемые privilege overrides.

## 8. Обязательные приёмочные сценарии

- Истёкший личный trial: администратор видит точную причину, задаёт новый допуск
  и квоты, пользователь снова входит и создаёт реальное исследование.
- Account продлён, старый grant истёк: интерфейс не заявляет готовность до решения
  ресурсного основания; прямой API не обходит scope guard.
- Действующий Account с израсходованными исследованиями: увеличение total cap
  сохраняет spent, новое исследование расходуется по обычным правилам.
- Новый срок не оживляет истёкший promotional lot; новые CU выдаются только по
  явной команде. Purchased credits, refund/dispute state не изменяются.
- Родительский бюджет исчерпан/истёк/приостановлен: точная причина; изменение
  выбранного пользователя не выдаёт доступ другим участникам общего пула.
- У пользователя несколько Account/MULTI: выбран конкретный Account, явно видны
  последствия для остальных участников; связи Identity не объединяются по email.
- Отозванная membership, suspended Identity/Account, closed Account и locked
  wallet не разблокируются командой настройки квот.
- Сбой mandatory audit или любой записи откатывает все эффекты команды.
  Повтор после потери ответа не удваивает CU; параллельные администраторы получают CAS.
- Пользовательские sessions/API keys/current context/worker admission и publication
  согласованно видят новую политику. Отозванные sessions не оживают.
- Uncertain jobs/holds, 8 наблюдавшихся перед текущим релизом, не сбрасываются
  ради выдачи квот; нагрузочные/размерные лимиты, sandbox и deadlines сохраняются.
- Проверяются web-вход, загрузка, разрешённая научная операция, PNG и ранее
  доступные исследования. Успех требует HTTP receipt и перечитанного состояния.

## 9. Карта исходников и основания

Все ссылки закреплены на исследованной ревизии, а не плавающем main.

- [Форма/отчётная таблица AdminResources](https://github.com/DimmDay/CISStat-TS-Analysis/blob/d4de4ceca2d8d5488cca706b67bee2b8a8a074bb/packages/ui/components/AdminResources.tsx)
- [can_allocate, lookup и атомарное назначение ресурсов](https://github.com/DimmDay/CISStat-TS-Analysis/blob/d4de4ceca2d8d5488cca706b67bee2b8a8a074bb/apps/api/billing/resource_admin.py)
- [Numeric-only контракт](https://github.com/DimmDay/CISStat-TS-Analysis/blob/d4de4ceca2d8d5488cca706b67bee2b8a8a074bb/apps/api/billing/resource_contract.py)
- [Проверка действительности Account](https://github.com/DimmDay/CISStat-TS-Analysis/blob/d4de4ceca2d8d5488cca706b67bee2b8a8a074bb/apps/api/accounts/entitlements.py)
- [Отбор Account при входе](https://github.com/DimmDay/CISStat-TS-Analysis/blob/d4de4ceca2d8d5488cca706b67bee2b8a8a074bb/apps/api/authentication/sessions.py)
- [Общий отказ email-входа](https://github.com/DimmDay/CISStat-TS-Analysis/blob/d4de4ceca2d8d5488cca706b67bee2b8a8a074bb/apps/api/authentication/email_challenges.py)
- [Личный trial и запрет повторной выдачи](https://github.com/DimmDay/CISStat-TS-Analysis/blob/d4de4ceca2d8d5488cca706b67bee2b8a8a074bb/apps/api/authentication/personal_demo.py)
- [Неизменяемые scopes, сроки и уникальность grant](https://github.com/DimmDay/CISStat-TS-Analysis/blob/d4de4ceca2d8d5488cca706b67bee2b8a8a074bb/apps/api/migrations/0025_auth12_reservations.sql)
- [Пул личного trial и immutable receipt](https://github.com/DimmDay/CISStat-TS-Analysis/blob/d4de4ceca2d8d5488cca706b67bee2b8a8a074bb/apps/api/migrations/0036_personal_demo.sql)
- [Lifecycle сейчас доступен trusted operator](https://github.com/DimmDay/CISStat-TS-Analysis/blob/d4de4ceca2d8d5488cca706b67bee2b8a8a074bb/apps/api/accounts/lifecycle.py)
- [Действующий проект ADMIN-RESOURCES](https://github.com/DimmDay/CISStat-TS-Analysis/blob/d4de4ceca2d8d5488cca706b67bee2b8a8a074bb/docs/admin_resources.md)

## 10. Границы исходного исследования до ARP-00

Изучены исходники, контракты, ограничения схемы и существующие тестовые
сценарии. Получено пользовательское подтверждение текста о неактивном доступе.
Production БД, полная карточка аккаунта и точный reason последнего login не
читались. Новые тесты, код, API, DDL, роли и настройки пользователя не менялись.
План не является подтверждением исправления на VM.


## 11. ARP-00 — поставка read-only reader (10.12.2026)

База реализации `fa06b784ebc55ef3e37a1e6cd7a7401473676a70`.
`scripts/arp00/inspect_account.py` выдаёт allowlist JSON по email/явному
Account UUID из отдельного READ ONLY REPEATABLE READ снимка PostgreSQL:
Account/Identity/membership, trial receipt, root→leaf scopes со сроками,
wallet без истёкшего CU в доступном остатке, budgets/holds и безопасные
причины по уровням. Не скрывает revoked/expired/suspended; не объединяет
разные subject и не выбирает Account автоматически при нескольких.

HTTP, UI, запись, миграции, новый доступ и снятие holds не добавлены.
Существующие admin-resources unit/native gates расширены; детали безопасности,
контракт отчёта, ограничения и команда VM — в
[документации ARP-00](docs/arp00_account_diagnostics.md).
Production-проверка получена от тимлида: снимок10.12.2026 12:25:49.529321 UTC,
Account и grant истекли01.12.2026 13:54:58.647576 UTC, Identity/email/OWNER
membership активны. Исследования10/10; wallet active, spendable0 CU,
100 CU promotional просрочены и не свипнуты; target reservations/workers нет,
sponsor действителен. ARP-00 завершён для конкретного Account: отказ login —
account_expired, allocation — account_expired + scope_expired. Это не факт
восстановления доступа. Персональные UUID/email в спецификацию не копируются.


## 12. ARP-01 — контракт после подтверждённого expired trial

Принято [ADR ARP-01](docs/arp01/adr_individual_access.md). Реализованы
`apps/api/accounts/personal_access_contract.py`, versioned JSON schemas и
examples. Команды `edit_policy` (prepared revision) и `issue_access` (явный
новый период) разделены; чистый planner не пишет и не авторизует изменение.
Планы starter/professional/enterprise, total analyses, UTC-month API,
finite concurrency, nullable tariff inheritance; роли/feature overrides,
backdating, resume/освобождение holds и скрытое расширение parent запрещены.

Выбран новый kind=access_period с явным approved sponsor, immutable period
и одним versioned active head. Старые account/grant unique indexes и trial
bindings/history сохраняются. Новая funding path отделена от прежних
Account-wide counters; accumulated spent/claims не сбрасываются. Новый lot
только promotional по явной сумме и новому expiry; старые100 CU не оживают.
Для VM-case total20 даёт ещё10; пример новой выдачи100 CU является тестовым
проектом, а не изменением на VM. MULTI подтверждается account-bound ack.

Первый срез issue требует quiescent target без открытых reservations/workers
и ненулевых reserved; иначе отказ без снятия holds. Это учитывает реальные
start/extend/worker readers, выбирающие текущую Account chain. Before-first-
activation обязательны согласованные новые readers/writers/compatibility и
безопасная rollback цель; fallback period→legacy запрещён. После активации
старые contract-unaware образы для rollback не допускаются.

Цепочка сверена до0039; следующий плановый номер0040_admin_personal_access,
повторная сверка номера перед ARP-04 обязательна. SQL0040 не создан и не
применён. Native tests фиксируют текущие immutable/unique guards. Gates/CI
расширены; HTTP/registry/proxy/UI не изменены. Следующий этап — ARP-02;
запись/периоды/ресурсный resolver реализуются в ARP-03/04/05, сквозная
приёмка и rollout/rollback — ARP-07/08.


## 13. ARP-02 — администраторская диагностика и UX

База6f12b514482cbd3eadff3b6e1885cc9bcd3f4f74. Реализован read-only
POST /v1/admin/resources/diagnostics и общий UI обеих оболочек.
[Решение/контракт](docs/arp02_admin_diagnostics.md),
[VM-приёмка](docs/arp02_admin_diagnostics_vm.md).

Account/Identity/membership условия входа, scope lifetime/target условия
числовой выдачи и wallet/budget наблюдения разделены. Точный блокирующий
kind/UUID/status/start/end и МСК/UTC показаны без raw секретов/payload.
Поиск видит suspended/unverified/revoked/expired факты; multiple Account
выбирается явно, чужой UUID не принимается. Новые периоды, восстановление
статусов и CU автоматически не создаются. При expiry объяснён следующий
сценарий нового периода, который пока не подключён; closed не восстанавливается.

NULL inheritance/0/безлимит различаются; старые таблицы расхода read-only,
numeric форма/receipt/CAS/replay/fresh MFA сохраняются. Просроченный CU не
прибавляется к доступному. Inactive selection можно обновлять без формы;
StrictMode/запоздавший self/email ответ не подменяет выбранный Account.
Чтение требует named ADMIN/MFA/Origin/CSRF и независимый RO/RR snapshot;
writers по умолчанию сохраняют locking. DTO/registry/proxy/AUTH00/01 и
local_gates обновлены. DDL и period activation отсутствуют; для VM нужен
штатный новый coherent image release. Следующая задача — ARP-03.


## 14. ARP-03 — named lifecycle orchestration (11.12.2026)

База cd792e19e6bb75df7d176d91270624625300da87. Новый POST
/v1/admin/resources/lifecycle: suspend_account/restore_account для выбранного
Account и связанного person subject. Named ADMIN, fresh MFA, Origin/CSRF,
Account/Identity CAS, MULTI ack, operation-scoped replay и mandatory named audit
коммитятся с AccountLifecycle transaction seam и account-scoped invalidation.
Trusted operator CLI не монтируется. Closed/revoked/Identity/finance ограничения
сохранены; роли/tenant/membership/старые SID/ресурсы не восстанавливаются.

Срок при restore прежний. issue_access принимает контракт ARP-01, но возвращает
409 access_resources_not_ready до ARP-04 writer/readers. Это сознательный barrier
принятого ADR: успешная Account-only выдача нового периода запрещена. Новый
период, scope/head/credit и DDL0040 в этом срезе не активируются. Сквозной
expired-trial сценарий ещё не завершён; следующий этап — ARP-04/05.
[Дизайн и риски](docs/arp03_lifecycle.md), [VM-приёмка](docs/arp03_lifecycle_vm.md).

## 15. ARP-05 — индивидуальный профиль и интерфейс выдачи (11.12.2026)

База62f0569. Общий UI обеих оболочек даёт полный workflow prepared policy →
выбор явно одобренного funding → конечное UTC окно/finite envelope/explicit CU →
authoritative preview → confirmation → existing atomic issue → receipt/reread.
Новый read-only POST `/v1/admin/resources/access-context`: bound Account/subject,
RO/RR, active/prepared policy, bounded approved sources и точные бюджетные versions.
Возможности выбираются существующим тарифом starter/professional/enterprise;
feature/role/internal overrides не добавляются. Запись/проверки/consumers ARP-04
не дублируются в UI и не ослабляются. Старые numeric controls остаются для legacy,
для period-managed Account видны отчёты и новая форма. Unknown outcome сохраняет
точную команду/key для retry, changed inputs требуют нового preview. Дизайн/риски:
`docs/arp05/individual_profile.md`; применение и приёмка: `docs/arp05/vm.md`.
Локальные результаты/границы записаны в worklog14; VM rollout и согласованная
выдача не выполняются автоматически. ARP-06 и итоговая приёмка остаются отдельно.

## 16. ARP-06 — понятный отказ при входе (12.12.2026)

База75c9eb8. Пустой eligible Account selection после проверенного password/email/
OIDC proof теперь сохраняет причину: expiry, suspended/closed Account, revoked
own membership, отсутствие привязки либо разные ограничения собственных Accounts.
Явный foreign/missing UUID не различается; invalid/expired/replayed proof,
inactive Identity/credential и неизвестный OIDC binding сохраняют общий отказ.
Чтение причин привязано к проверенному subject и не является новым admission.
Ресурсный grant/wallet/quota отдельно от login, новый trial/credit не выдаётся.
Общий UI объясняет обращение к владельцу/администратору и необходимость нового
периода при expiry, не обещает автоматическое продление. Старый выбор Account
не остаётся при смене логина/начале заново. Дизайн/риски/матрица:
docs/arp06/login_refusals.md. Проверки/поставка: worklog/worklog15.md;
VM-команды и приёмка: docs/arp06/vm.md. Production rollout отдельный coherent
release трёх образов без миграций; локальные проверки не объявляют VM приёмкой.

## 17. ARP-07 — TDD, security и регрессии (12.12.2026)

База `1d62a1472feae806b03eff016a33b839f62297d6`. Добавлены19 native PostgreSQL
сценариев сквозного допуска и безопасности; strict admin-resources runner
требует восемь непустых suites без skips. Четыре unit-теста защищают evidence
от missing/empty/failed/skipped и ложного RED из-за setup error.
Существующий CI запускает общий корпус на PostgreSQL16/18; результаты локальной
проверки и её фактические границы фиксируются в worklog15, не подменяют CI.

До issue истёкший trial остаётся закрытым даже после edit-policy. После funded
issue проверяются HTTP login/upload/EDA, durable расход, worker completion,
PNG ready/download и прежний документ после renewal. RED-control запускает
тот же acceptance test без активации в новой disposable fixture; GREEN идёт
с активацией. PNG transport — protocol double, не renderer/PGV certificate.

Проверены named ADMIN/MFA/CSRF/Origin, API-key/owner boundary, CAS/replay,
два администратора, audit/late receipt rollback, MULTI, lifetime boundary,
session/key policy refresh, funding claim/publication guards, блокировки и
сохранение восьми uncertain workers/holds. Полная матрица §8 и риски:
`docs/arp07/design.md`, `docs/arp07/acceptance.md`.

Runtime/роуты/SQL этой поставкой не меняются. AUTH00 fingerprints и обязательные
local_gates обновлены; registry/DTO/proxy прежние. ZIP/проверки применения:
`docs/arp07/delivery.md`, manifest `scripts/arp07/files.txt`. Дополнительный VM
rollout не нужен. Выдача production периода требует отдельно согласованного
Account/profile/funding/window; дальнейшая ARP-08 приёмка не объявляется
выполненной этой тестовой поставкой.

## 18. ARP-08 — контракты, поставка и VM-приёмка (12.12.2026)

База8dc27b8f080cdb3e00d9c6931c6e6a629e00f7f1. В existing admin-resources gate
добавлен scripts/arp08/verify.py --check: actual ASGI/proxy/AUTH00,
AUTH01 registry/DTOs, ARP01 schemas/examples, exact wire семи admin/resources
маршрутов и32 referenced schemas; reviewed baseline всех40 SQL-файлов сохраняет
старые checksum. --check baseline не перегенерирует. Новый workflow/dependency,
HTTP endpoint и runtime migration не нужны. Unit guards проверяют nested
contract drift, отсутствующие refs, SQL mutation/name drift, Windows newlines
и canonical/case-safe/no-traversal/no-symlink manifest; ZIP packer использует
тот же validator и проверяет CRC/exact members/byte parity.

Поставка/gates/build/native evidence — worklog15 и scripts/arp08/protocols.
GitHub base CI проверен отдельно:50 successful push runs, ключевые PG16/18/
Windows jobs успешны; CI нового ARP08 commit остаётся отдельной проверкой.
Дизайн/риски: docs/arp08/design.md. Manifest: scripts/arp08/files.txt.

VM workflow: docs/arp08/vm.md и pending-шаблон акта. Последний принятый coherent
runtime1d62a147 сохраняется; с тех пор tests/gates/docs не меняли source inputs
образов. Rebuild/recreate ради ARP08 не нужен. Свежие schema/runtime snapshot,
image IDs/live/HTTP и UI проверяет оператор. Funded acceptance требует отдельно
согласованных target/profile/source/UTC/envelope/credit, реального issue receipt,
readback и научной операции/PNG. Исторический smoke и локальный native не
подменяют production выдачу. Старые history/uncertain/holds сохраняются;
PGV certification отдельна. Статус funded VM-приёмки пока pending.
