# ARP-08 — поставка и фактическая VM-приёмка

Пакет для8dc27b8f080cdb3e00d9c6931c6e6a629e00f7f1. Распаковать в корень
checkout; тимлид выполняет staging/commit/push. Все файлы — scripts/arp08/files.txt.

```powershell
git add --pathspec-from-file=scripts/arp08/files.txt
python scripts/local_gates.py --only admin-resources,auth00,auth01,auth06 --skip-install
```

Отдельно disposable native PostgreSQL, не production DSN:

```powershell
python scripts/local_gates.py --only admin-resources-postgres,auth19-postgres --skip-install
```

Полный CI/local_gates по регламенту тимлида сохраняется. На базе8dc27b8
независимо проверены50 successful push runs и jobs PG16/18/Windows ключевых
workflows. Новый commit с ARP08 должен пройти свой CI. Исходные SQL checksums,
registry/DTO/proxy проверяет обязательный scripts/arp08/verify.py --check.
Baseline не перегенерировать для подавления drift; сначала review изменения.

## Образы и техническая приёмка

Последний подтверждённый оператором production rollout —1d62a147:
API/web/renderer, live PASS, HTTP200, login/PNG/profile UI PASS, candidate stopped.
Bundle /opt/cisstat/releases/arp06-1d62a147-20261212T104957Z.
ARP07/CIFIX/ARP08 меняют tests/gates/docs, runtime и образные inputs прежние.
Для этой поставки **не требуется rebuild/recreate API/web/renderer**. Source
checkout на VM можно синхронизировать после commit/push; image revision от1d62
при этом остаётся корректным. Не менять production лишь ради совпадения SHA labels.

Выполнять по одному Bash-блоку, следующий после проверки результата. Начальный
read-only snapshot работает в установленном API, новый script в image не нужен:

```bash
docker exec -i cisstat-stack-api-1 python - <<'PY'
import json,sys
from apps.api.authentication.storage import PostgresAccessStore
from apps.api.accounts.personal_access_migrations import check_schema
try:
    with PostgresAccessStore.from_env().read_snapshot() as tx:
        c=tx.connection
        check_schema(c)
        enabled=bool(c.execute("SELECT 1 FROM auth_personal_access_runtime WHERE slot AND contract='arp.personal_access/1'").fetchone())
        heads=c.execute('SELECT count(*) AS n FROM auth_account_access_heads').fetchone()['n']
        sources=c.execute("SELECT count(*) AS n FROM auth_admin_access_funding_sources WHERE status='active'").fetchone()['n']
        uncertain=c.execute("SELECT count(*) AS n FROM auth_worker_jobs WHERE state='uncertain'").fetchone()['n']
    print(json.dumps(dict(schema_ready=True,runtime_enabled=enabled,accounts_with_new_period=heads,approved_funding_sources=sources,uncertain_retained=uncertain)))
    sys.exit(0 if enabled else 2)
except Exception as exc:
    print(json.dumps(dict(schema_ready=False,reason_type=type(exc).__name__)))
    sys.exit(2)
PY
```

Нужны schema_ready/runtime_enabled=true. Числа читаются фактически: исторические
heads0/sources0/uncertain8 не подставлять в новый акт. Read-only snapshot не
подтверждает наличие нового периода. При schema/runtime FAIL остановиться;
0040/activation повторно автоматически не выполнять. Если remediation нужна,
пользоваться docs/arp04_resources_vm.md с aware baseline, не ручными UPDATE.

Проверить текущие image IDs без Env/config dump:

```bash
docker inspect --format '{{.Name}} {{.Image}}' \
  cisstat-stack-api-1 cisstat-stack-web-1 deployment-print-renderer-1
```

Сверить с принятой таблицей ARP06 в worklog15 и bundle pins. При drift сначала
установить фактический release, не подставлять candidate как production.
Свежий live API→UDS→renderer на прежнем exact image:

```bash
cd /opt/cisstat/CISStat-TS-Analysis &&
python3 scripts/pgv13uds/verify_vm.py \
  --renderer-project deployment --api-project cisstat-stack \
  --sandbox-report /opt/cisstat/releases/arp06-1d62a147-20261212T104957Z/ab.json \
  --out /opt/cisstat/releases/arp06-1d62a147-20261212T104957Z/arp08-live.json
```

Только после совпадения images с этим bundle. Нужен passed=true/mode=live-api,
точный image, UDS volume, hardening/readonly/negative/PNG checks. Не редактировать
старые capture/pins/operation reports и не повторять build/capture ради приёмки.

```bash
curl -fsS --connect-timeout 5 --max-time 20 -o /dev/null -w 'web HTTP %{http_code}\n' https://datasetup.ru/ &&
curl -fsS --connect-timeout 5 --max-time 20 -o /dev/null -w 'api HTTP %{http_code}\n' https://api.datasetup.ru/health
```

Два HTTP200; затем Ctrl+F5, named ADMIN/MFA и profile read, обычный active login,
новый PNG/download. Проверить обе оболочки/темы на их согласованных адресах;
не выдумывать endpoint встроенной оболочки. Новые факты занести в шаблон акта
и worklog15. Техническая приёмка может завершиться отдельно от funded выдачи.

## Сквозная выдача после expired trial

Для этого этапа владелец подтверждает конкретные Account/subject (или verified
email + явный выбор), plan, total quotas, concurrency, UTC end, finite envelope,
explicit promotional credit и approved source UUID либо ёмкости/UTC окно нового
standalone sponsor. При MULTI последствия затрагивают всех участников Account.
Значения из tests/fixtures и примеров не являются production распоряжением.
Без согласованных параметров этап остаётся pending, никаких writes нет.

1. Named ADMIN с fresh MFA: диагностика expiry и target blockers, read profile.
   Снимок version/CAS, trial/grant/lot history, spent/reserved и uncertain holds
   сохраняется по действующему операторскому порядку. Target busy/locked/
   closed/revoked не исправлять выдачей policy или cleanup.
2. При отсутствии approved source доверенный оператор создаёт новый source
   по docs/arp04_resources_vm.md через существующий
   `apps.api.accounts.personal_access_ops create-source`. Обязательные аргументы:
   --starts-at, --ends-at, --analyses, --api, --cu-micro, --concurrency, --reason.
   Только согласованные значения. Source сначала approved=false. Затем
   inspect-source, отдельный source-status с точными expected versions и reason.
   Старый trial sponsor/campaign не продлевать/не расширять ради теста.
3. В UI выбранного Account: save prepared profile → reread. Это ещё не доступ.
   Выбрать exact approved source, UTC end, envelope и отдельный credit; MULTI и
   shared funding ack; preview и явное подтверждение issue. Preview не escrow.
4. Сохранить безопасный issue receipt (command_id/period_id/versions/credit),
   перечитать active profile/period и реальные остатки. Raw token/cookie/email
   proof/DSN/ключи и scientific payload в акт не помещать. Никакого browser
   доступа через trusted operator CLI.
5. Новый target login → upload → разрешённая научная операция → PNG ready и
   download с GET receipt; проверить ранее доступный документ/исследование.
   Перечитать spent (без сброса), period/funding consumption и старую историю.
   Expired lots не оживают, новый credit только по receipt, old SID не оживает,
   чужие Account и исторические uncertain/holds сохраняются.
6. Без изменения команды/key retry после потерянного ответа не удваивает period/
   CU; конфликт версий требует нового чтения/preview. Результат issue и его
   readback важнее общей зелёной шапки. Provider refund/dispute state не менять.

Акт docs/arp08/vm-acceptance-template.json заполняется фактическими выводами и
наблюдениями оператора; это не автоматический сертификат. Пока issue receipt,
readback и новая операция не подтверждены, funded_acceptance=pending.
PGV13/14 certification отдельна. Native91/CI не заменяют этот production акт.

Если будущая поставка меняет runtime: новый approved SHA и весь coherent
regular_release/08_december_2026.md (build→capture→IPC→A/B→candidate/recreate→
preflight→drain→stop→apply→live→HTTP/UI). Не использовать base-only compose up.
Откат только на captured aware baseline, DB/period/history/holds не откатываются.
