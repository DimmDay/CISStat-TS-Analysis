# ARP-00 — read-only разбор конкретного Account

База: `fa06b784ebc55ef3e37a1e6cd7a7401473676a70`. Дата: 10.12.2026 (Москва).

## Решение и границы

Операторская команда `scripts/arp00/inspect_account.py` читает действующую
PostgreSQL authority и выдаёт JSON `arp00.account_diagnosis/1`. Это ARP-00,
а не HTTP/UX ARP-02 и не выдача доступа ARP-03/04. Владелец VM запускает её
из доверенной shell с имеющимися правами; браузерные ADMIN/MFA не заменяются
новым endpoint. Команда не монтируется в HTTP. Production-данные указанного
в обращении email в среде разработки недоступны; точная причина для него
будет установлена по результату команды на VM, а не по тестовой fixture.

Вся диагностика — отдельная PostgreSQL-транзакция `READ ONLY`, isolation
`REPEATABLE READ`, UTC, connect timeout 3s, statement timeout 5s, lock timeout
3s. Независимое соединение не может переиспользовать writable-транзакцию
caller. Проверяется существующая цепочка схемы до 0039; DDL/миграции не
применяются. Не вызываются admission, `_root`, sweeper, lifecycle writers,
wallet issue/expire, аудиты, резервирование или завершение jobs. Нет
`SELECT FOR UPDATE`, UPDATE, auto-create, новых dependency/env/SQL contracts.
Новые HTTP-маршруты, proxy paths, permissions и UI не добавляются.
В AUTH00 отдельно зарегистрирован read-only operator internal_operation
`internal_operation:arp00.account_diagnosis` с угрозами T05/T14;
API registry и proxy allowlist не меняются.

## Выбор

- `--email`: точное сравнение `lower(email)` после lowercase ввода; Identity
  не объединяются. Вывод не содержит сам email, issuer или external_subject.
  Неактивная Identity, неподтверждённая привязка, revoked membership и
  неактивный Account остаются видимы. Это диагностический reader, которому
  намеренно нельзя применять фильтры активного `/admin/resources/lookup`.
- Несколько external bindings одного subject не создают неоднозначности.
  Два разных subject с этим email дают `email_ambiguous` без выбора по
  account_id, даже если одна привязка неподтверждённая. Оператор может
  отдельно исследовать известный UUID Account без email.
- Если у subject несколько Account (включая revoked/expired), ответ
  `account_selection_required` содержит безопасные поля кандидатов;
  повторить с явным `--account-id UUID`. Автовыбора первого/активного нет.
- `--account-id UUID` без email: диагностируются memberships/Identity
  выбранного Account. С email показывается именно найденная Identity,
  даже если её membership выбранного Account отсутствует/отозвана.
- Списки кандидатов ограничены 100 с явным `truncated`; Account с более
  чем 100 membership возвращает `membership_selection_too_large` вместо
  неполной диагностики. Ничего не создаётся при отсутствии результата.

## Разрешённый отчёт

| Раздел | Содержание |
|---|---|
| `observed_at`, `transaction` | Время начала снимка в UTC и реальные настройки PostgreSQL |
| `account` | UUID, mono/multi, plan, status, entitlement_version, plan_expires_at |
| `identities`, `memberships` | UUID, kind, status, role/version, роль и статус membership; verified-флаг искомой email-привязки |
| `email_lookup` | Почему данная привязка не попадает в существующий lookup ресурсов; при поиске только по UUID отсутствует |
| `account_selection` | Eligibility каждого выбранного subject именно для данного Account и причины по Identity/membership/Account |
| `trials` | Immutable trial receipt: subject/account/pool/lot UUID, issued_at, expires_at; без email_hash |
| `scopes`, `scope_state` | Цепочка root→leaf, kind, parent/account UUID, status/version, starts_at/ends_at; depth≤4, обнаружение неполной/зацикленной цепочки |
| `allocation` | Наблюдаемые target/lifetime причины недоступности назначения ресурсов; защитный отказ для inconsistent chain |
| `limits`, `numeric_policy` | Валидированные индивидуальные overrides и числовой потолок Account с учётом плана, включая неактивный Account; runtime entitlement этим не выдаётся |
| `budgets`, `api_period` | Lifetime и текущий UTC-месяц: metric, limit/spent/reserved/available/version по каждому scope; единицы — строки integer, NULL — безлимит |
| `wallet` | Status/version/UUID; доступный и зарезервированный micro-CU, просроченный доступный остаток; агрегаты по source и факту expiry, без origin/ref/payment данных |
| `reservations`, `workers` | Только counts по незавершённым состояниям, включая uncertain; без payload, run/result/job identifiers |
| `entry_lockdown` | Только boolean действующего kill-switch новых входов в окружении запуска, без значения ENV |
| `resource_observations`, `admission` | Наблюдения о budget/wallet; admission всегда `not_evaluated` |

Свободный текст audit/error/locked_reason, DSN, config ENV, credentials,
passwords/hashes, SID, challenge/MFA/recovery data, issuer/external subjects,
email_hash, научные данные и payload никогда не выбираются для вывода.
Exceptions/ошибочные аргументы печатаются только как фиксированный код,
без repr/traceback/ValidationError inputs. DSN через аргументы CLI не принимается.

## Смысл причин и ограничения

`account_expired`, `account_suspended`, `account_closed` объясняют Account
selection и доступ Account. `identity_suspended`, `identity_not_person`,
`membership_missing`, `membership_revoked` относятся к выбранной Identity.
`email_unverified` отдельно объясняет email lookup; это не утверждение о
работоспособности пароля/OIDC. `eligible=true` не подтверждает пароль,
проверку email, MFA, активную сессию, сетевой маршрут или успешный login.

`scope_expired`, `scope_not_started`, `scope_paused`, `scope_closed` содержат
точный kind/UUID блокирующего уровня. Account lifetime и scope lifetime
полуоткрыты: при `now == ends_at` доступ истёк. Истёкший grant при активном
Account не объявляется причиной отказа login. Пустая цепочка обычного
Account — `not_provisioned`: runtime создаёт root лениво, диагностический
reader этого не делает. Отсутствие grant у сохранённого trial — inconsistent.

`allocation.can_allocate` проверяет статус/срок Account, scopes, наличие
активного person-member и forum restriction. При отозванной membership
искомого subject другой активный person-member MULTI может сохранять target
для resource-панели. Истёкший Account виден в диагностике. Этот флаг не
проверяет текущего browser ADMIN, свежесть MFA или полномочия записи и
никогда не используется в качестве разрешения на mutation.

`budget_exhausted` показывает конкретный metric/period, а не запрет всех
операций. `wallet_locked`, `wallet_not_configured`,
`cu_insufficient_for_positive_quote` относятся к положительной коммерческой
CU-цене, не к самому login или числовому редактированию квот. INTERNAL/demo
не получают фиктивного коммерческого запрета. Стоимость, длительность,
capabilities/model/stage, lazy counters и доступность конкретной операции
проверяются настоящим admission; диагностический отчёт его не запускает.
Отсутствующие бюджеты не выдаются за нулевые или настроенные. Исторический
расход не пересчитывается; старые holds/CU/receipts не оживают и не снимаются.

`entry_lockdown=true` отдельно объясняет возможный `auth_lockdown` при новых
входах. Нет чтения сырого auth-аудита: отчёт выводит текущие причины по
снимку, а не выдумывает причину последней попытки login.

## VM: запуск без пересборки и переключения образов

После review, локальных гейтов и обычного commit/push тимлида доставить
поставку на VM через `git pull --ff-only`. Скрипт целиком передаётся по stdin
существующему API-контейнеру, который сам читает свой DSN. Его `/app`, psycopg
и существующие auth/billing modules достаточны. Указывать DSN, читать `.env`,
`docker inspect` environment, выводить cookies/keys не требуется.

Из корня `/opt/cisstat/CISStat-TS-Analysis` одна команда для исходного кейса:

```bash
docker compose -p cisstat-stack exec -T api python - --email dmitriy.royce@gmail.com < scripts/arp00/inspect_account.py
```

При `account_selection_required` выбрать UUID из `accounts` и повторить:

```bash
docker compose -p cisstat-stack exec -T api python - --email dmitriy.royce@gmail.com --account-id ACCOUNT_UUID < scripts/arp00/inspect_account.py
```

`ACCOUNT_UUID` заменить конкретным UUID. Допустимо исследовать известный
Account без email, оставив только `--account-id UUID`. Команда не обновляет
runtime-образ и не объявляет его ревизию равной ревизии pulled скрипта.
Прямой запуск с файла на host возможен при уже настроенной authority и
зависимостях, но копировать DSN на host ради этого не нужно.

Exit: 0 — полный снимок, даже если доступ истёк; 3 — выбор/отсутствие/неоднозначность;
2 — неверные аргументы; 1 — authority/schema/выполнение недоступны.
`auth_schema_not_ready`/`diagnostic_unavailable` — остановиться и разбирать
доставку/совместимость, не делать миграцию/UPDATE как часть диагностики.

Для этой поставки rebuild/restart, новый release bundle, миграция и drain
**не требуются**. Следующий релиз приложения выполняется штатно по
`regular_release/08_december_2026.md`, без изменения UDS/pins/sandbox.

## Проверки и риски

RED сохранён в `scripts/arp00/protocols/`: CLI поведенческие отказы и native
expired-trial кейс до реализации (в первом native прогоне также выявлены
ошибки подготовки фикстур; фикстуры исправлены с соблюдением owner/budget
инвариантов). GREEN проверяет реальный PostgreSQL и обе executable формы.

Native: expired trial, Account active/grant expired, точные UUID цепочки,
неоднозначный/неподтверждённый email, несколько Account, revoked membership/
suspended Identity, locked wallet, исчерпанный бюджет, pause, отсутствующая
схема; сравнение всех строк всех auth-таблиц до/после двух чтений. Отдельно
проверены REPEATABLE READ при конкурентном изменении и PostgreSQL-отказ от
UPDATE внутри reader. CLI через stdin запускается на отдельной disposable
БД в public schema, использует настоящий DSN только в ENV, выдаёт безопасный
код при checksum mismatch.

В существующий `admin-resources` добавлены unit ARP-00; в строгий
`admin-resources-postgres` — native ARP-00. Те же jobs существующего CI
`admin_resources.yml` выполняют их на Ubuntu/Windows (unit) и PG16/18 (native).
Новых dependencies и bypass нет. Сборочная проверка CLI — py_compile,
`--help` и реальный stdin smoke; UI/API runtime не изменены.

Риски: отчёт предназначен уполномоченному оператору, содержит account UUID,
роли и финансовые агрегаты; не публиковать его в общий лог/репозиторий.
Снимок — текущие факты, не долгоживущее разрешение. После concurrent изменений
перечитать его; никакие writes не разрешаются результатом диагностики.
