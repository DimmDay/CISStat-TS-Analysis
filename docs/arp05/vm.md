# ARP-05 — поставка, штатный релиз и приёмка

База пакета: main@62f0569b909ec93c79733cd9f0c273aca1b74b14.
Пакет распаковать в корень локального checkout. Commit/push выполняет тимлид.

## Локальная подготовка (PowerShell)

```powershell
git add --pathspec-from-file=scripts/arp05/files.txt
python scripts/local_gates.py --only pgv-png-overflow,admin-resources,auth01,auth06,auth00 --skip-install
# Затем полный штатный local_gates и CI по принятому процессу тимлида.
```

Нужен Node22.23.5/npm10.9.9 или согласованная Node22 среда проекта.
`admin-resources-postgres` — отдельный строгий native runner с disposable DSN;
отсутствие DSN/пустая suite/skip не являются PASS. CI admin_resources.yml
выполняет его на PG16/18. Не передавать DSN production в тесты.

## Что меняется на VM

Новые API и web; общая библиотека UI входит также в renderer workspace.
Требуется штатный coherent release **трёх образов**. Новых DDL/миграций,
ENV/secrets, automatic runtime activation и funding approval нет. Уже применённую
0040 не удалять/переписывать. Состояние ARP-04 по журналу: schema/runtime готовы,
совместимый captured rollback reference сохранён, periods0, sources0, uncertain8.
Это исходный акт, а не новый read-only срез VM этой сессии.

Выполнить regular_release/08_december_2026.md §§4–17 с новым согласованным SHA.
Каждый Bash-блок отдельно, следующий только после проверки результата.
Ниже — начальный блок **после commit/push и зелёного CI**. Заменить placeholder
полным SHA нового ARP-05 commit (не SHA базы62f0569).

```bash
cd /opt/cisstat/CISStat-TS-Analysis &&
export CISSTAT_REPO="$PWD" &&
export RELEASE_SOURCE_REVISION='REPLACE_WITH_APPROVED_FULL_40_CHAR_SHA' &&
export PGV13_STACK_PROJECT='cisstat-stack' &&
export PGV13_RENDERER_PROJECT='deployment' &&
[[ "$RELEASE_SOURCE_REVISION" =~ ^[0-9a-f]{40}$ ]] &&
test -z "$(git status --porcelain --untracked-files=normal)" &&
git pull --ff-only &&
test "$(git rev-parse HEAD)" = "$RELEASE_SOURCE_REVISION" &&
python3 --version && docker compose version && df -h / /opt/cisstat && docker system df
```

После проверки диска/контекста — новый bundle и build (production ещё не меняет):

```bash
export PGV13_BUNDLE="/opt/cisstat/releases/arp05-$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)" &&
test ! -e "$PGV13_BUNDLE" &&
env -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
  python3 scripts/pgv13release/release.py build --bundle "$PGV13_BUNDLE" \
  --stack-project "$PGV13_STACK_PROJECT"
```

Далее **весь** регламент: pins/context → capture реального aware baseline и ordered
inputs → prepare-ipc → A/B → candidate/native → SIGKILL/recreate/native →
preflight → drain (сохранить uncertain) → stop web/api → apply --quiesced →
live API→UDS→renderer → HTTP200 → UI приёмка → stop candidate.
0040/enable_runtime/create-source повторно автоматически не запускать.
Ошибку любого этапа не обходить. Первый исходный baseline241087c не понимает
новые periods; для rollback сохраняется ARP-04 aware reference. После первого
head apply/rollback на unaware API блокируется. DB/history/holds images не откатывают.

Непосредственные apply/live команды после успешных предыдущих этапов:

```bash
env -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
  python3 scripts/pgv13release/release.py apply --quiesced --bundle "$PGV13_BUNDLE" \
  --stack-project "$PGV13_STACK_PROJECT" \
  --ab-report "$PGV13_BUNDLE/ab.json" \
  --native-report "$PGV13_BUNDLE/candidate-recreated.json"
```

```bash
python3 scripts/pgv13uds/verify_vm.py \
  --renderer-project "$PGV13_RENDERER_PROJECT" --api-project "$PGV13_STACK_PROJECT" \
  --sandbox-report "$PGV13_BUNDLE/ab.json" --out "$PGV13_BUNDLE/live.json"
```

```bash
curl -fsS --connect-timeout 5 --max-time 20 -o /dev/null -w 'web HTTP %{http_code}\n' https://datasetup.ru/ &&
curl -fsS --connect-timeout 5 --max-time 20 -o /dev/null -w 'api HTTP %{http_code}\n' https://api.datasetup.ru/health
```

## UI приёмка

1. Named ADMIN, свежая MFA. /admin/resources → поиск согласованного email →
   конкретный Account → «Загрузить индивидуальный профиль».
2. Точные active/prepared versions и тарифные возможности. Nullable/zero,
   total analyses и история показаны отдельно. Save prepared policy не меняет
   срок/действующий план/кошелёк; профиль доступен после повторного чтения.
3. При sources0 виден честный отказ: нет одобренных источников. Это ожидаемо;
   приёмка read/prepare не является приёмкой выдачи нового периода.
4. Для сквозного issue владелец отдельно согласует finite source capacities,
   UTC окно, target policy/envelope и явный CU credit. Создание/одобрение источника
   доверенным оператором — по docs/arp04_resources_vm.md, без выдуманных чисел.
   Общие pilot/campaign бюджеты для теста не увеличивать.
5. Выбрать источник (при truncated — точный UUID), конец в UTC, finite envelope,
   CU credit отдельно. MULTI и shared funding подтверждаются раздельно.
6. Preview: остатки после spent/reserved и ограничений источника/политики;
   UTC-месяцы, конец, непросроченный wallet+new credit. Preview не escrow.
   Изменение любого input/source требует нового preview. Применить по confirmation.
7. Receipt+authoritative reread; новый вход target и реальный upload/операция;
   прежний spent сохраняется, старые trial/grant/lots/postings и uncertain не меняются.
   Старые SID не оживают. Для period-managed Account старая numeric форма скрыта,
   отчётные budgets остаются видимы; suspend/restore остаются отдельным действием.
8. Недостаток ёмкости/CAS/busy/locked — понятный отказ без автоматического cleanup.
   Потеря ответа — поля заморожены, retry повторяет ту же команду/key; доменный
   отказ требует исправления/нового snapshot, не бесполезного MFA.
9. Светлая/тёмная тема обеих оболочек; обычные INTERNAL numeric controls и прежний
   PNG smoke. Зафиксировать результаты в worklog14. PGV13/14 certification отдельна.

Числа CAS и большие числовые preview-проекции, не представимые точно в JavaScript,
блокируются формой до issue. Денежные input вычисляются через BigInt, не float.
Raw secrets/DSN/env/config dump никогда не выводить.
