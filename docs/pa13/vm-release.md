# PA-13 — штатный релиз на VM, 30.12.2026

База поставки **0d11c68af581b61f3b543f0ec99761a3e9762845**. На VM уже применён PA-12 и работает удаление операций. PA-13 добавляет отдельные решения по сохранённым удержаниям. Новая миграция 0043 обязательна; прежняя 0042 сохраняется.

ZIP → локальная распаковка поверх 0d11c68 → `python scripts/pa13/append_worklog.py` → review/локальные гейты/сборки → явный staging и commit/push тимлида → согласованный SHA → VM. Actions по последним указаниям отключены: зелёный GitHub CI не заявляется, не включать его автоматически. Агент коммитов/push/deploy не выполнял.

Нужны новые API/web images и штатный coherent bundle. Прежняя SQL 0042 не меняется; 0043 — новая аддитивная миграция. На `check` новая API image делает read-only проверку: отсутствующая миграция обозначается `operation_schema.code=migration_not_applied` и будет применена при apply. После stop publishers `apply --quiesced` сам применяет 0042/0043, повторно проверяет и лишь затем поднимает renderer/API/web. Если ready не подтверждено, переключение останавливается. Rollback не применяет DDL.

На VM выполнить блоки последовательно в одном Bash-терминале. При ненулевом
выходе/failed/несовпадении SHA/образов остановиться. Сначала штатный backup
БД/данных. Build/capture не переключают production. Новые рабочие действия
на время drain запрещены организационно; uncertain не сбрасываются.

Команды ниже взяты из regular_release/08_december_2026.md, разделы4–16,
с обязательной автоматической проверкой/миграцией0042/0043 внутри apply. Старые image IDs не подставлять.

## 4. Параметры нового релиза и функции

В первом блоке заменить только SHA на полный SHA согласованного нового
коммита. Project names меняются только при отдельно согласованной миграции.
После каждого изменения ревизии создаётся новый bundle, старый не переиспользуется.

```bash
cd /opt/cisstat/CISStat-TS-Analysis &&
export CISSTAT_REPO="$PWD" &&
export RELEASE_SOURCE_REVISION='REPLACE_WITH_APPROVED_FULL_40_CHAR_SHA' &&
export PGV13_STACK_PROJECT='cisstat-stack' &&
export PGV13_RENDERER_PROJECT='deployment' &&
[[ "$RELEASE_SOURCE_REVISION" =~ ^[0-9a-f]{40}$ ]]
```

Пока стоит placeholder, блок завершится ошибкой. Далее определить функции;
их также нужно повторно определить после открытия нового терминала:

```bash
pgv13_release() (
  cd "$CISSTAT_REPO" || exit
  env -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
    python3 scripts/pgv13release/release.py "$@" \
    --stack-project "$PGV13_STACK_PROJECT"
)

candidate_compose() {
  [[ "$PGV13_CANDIDATE_PROJECT" == cisstat-pgv13-*-candidate ]] || return 2
  env -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
    docker compose \
    --project-directory "$CISSTAT_REPO/apps/print-renderer/build/deployment" \
    -p "$PGV13_CANDIDATE_PROJECT" \
    -f "$CISSTAT_REPO/apps/print-renderer/build/deployment/docker-compose.yml" \
    -f "$PGV13_BUNDLE/candidate.json" "$@"
}
```

Wrapper удаляет только две MFA-переменные из окружения дочерней команды,
чтобы устаревшие shell-значения не перекрывали действующий Compose `.env`.
Значения секретов не читаются и не печатаются. `pins.env` ниже содержит
операционные pins, а не ключи доступа.

## 5. Проверить checkout и получить согласованный commit

```bash
git status --short &&
test -z "$(git status --porcelain --untracked-files=normal)" &&
git pull --ff-only &&
test "$(git rev-parse HEAD)" = "$RELEASE_SOURCE_REVISION" &&
git rev-parse HEAD
```

Нужны чистый checkout и точный SHA. При локальных изменениях или более
новом HEAD остановиться, а не выполнять `reset --hard`/`clean -fd`.
Если `pull` изменил действующие Compose/security inputs и capture далее
не может подтвердить baseline, требуется отдельная подготовка совместимых
inputs. Автоматически переписывать baseline под новую конфигурацию нельзя.

Проверить место и общую Docker-занятость:

```bash
python3 --version &&
docker compose version &&
df -h / /opt/cisstat &&
docker system df
```

## 6. Создать новый bundle и собрать три образа

```bash
export PGV13_BUNDLE="/opt/cisstat/releases/regular-$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)" &&
test ! -e "$PGV13_BUNDLE" &&
pgv13_release build --bundle "$PGV13_BUNDLE"
```

Ожидается `built:true`, нужные revision/tree и три разных `sha256:` image IDs.
Build проверяет AUTH-00 HEAD и final image markers. Если действующие build
overrides меняют build args, их ordered `--stack-file` список передаётся
в build по условиям конкретной поставки. Для обычной текущей конфигурации
достаточен показанный вызов. Build не является переключением production.

При ошибке не продолжать: BUILDING — незавершённый bundle. После устранения
причины повторить build с новым путём; старый оставить для диагностики.

Загрузить новые pins и сохранить несекретный контекст терминала:

```bash
source "$PGV13_BUNDLE/pins.env" &&
test "$PGV13_SOURCE_REVISION" = "$RELEASE_SOURCE_REVISION" &&
{
  printf 'export CISSTAT_REPO=%q\n' "$CISSTAT_REPO"
  printf 'export RELEASE_SOURCE_REVISION=%q\n' "$RELEASE_SOURCE_REVISION"
  printf 'export PGV13_STACK_PROJECT=%q\n' "$PGV13_STACK_PROJECT"
  printf 'export PGV13_RENDERER_PROJECT=%q\n' "$PGV13_RENDERER_PROJECT"
  printf 'export PGV13_BUNDLE=%q\n' "$PGV13_BUNDLE"
} > "$PGV13_BUNDLE/operator-context.env" &&
chmod 600 "$PGV13_BUNDLE/operator-context.env"
```

Записать полный путь bundle в рабочие записи. Image IDs далее берутся из
его pins, а не из старого терминала или произвольного Docker tag.

## 7. Сохранить действующий baseline

При необходимости проверить project names без Env/config dump:

```bash
docker ps --filter label=com.docker.compose.service=print-renderer \
  --format '{{.Names}}  project={{.Label "com.docker.compose.project"}}'
```

Production project в текущей конфигурации — `deployment`; контейнеры
`cisstat-pgv13-…-candidate` — отдельные тестовые окружения.

```bash
pgv13_release capture --bundle "$PGV13_BUNDLE" \
  --renderer-project "$PGV13_RENDERER_PROJECT"
```

Ожидается `captured:true`, `transport:uds` и реальные старые image IDs.
Capture берёт ordered Compose inputs из labels работающих API/web/renderer,
включая прежние release/repair overlays. API/web должны иметь одинаковый
ordered список входов. Эти файлы и `.env` остаются на VM.

При baseline mismatch, отсутствующих inputs, legacy transport или
расхождении API/web остановиться и восстановить проверенную конфигурацию.
Не подставлять текущий candidate как production и не менять baseline.json.

## 8. Подготовить новые IPC volumes

```bash
pgv13_release prepare-ipc --bundle "$PGV13_BUNDLE"
```

Ожидается `prepared:true`: отдельные production и candidate volumes
этого release ID. Действующий production volume продолжает работать.

## 9. A/B нового renderer-образа

```bash
python3 scripts/pgv13sandbox/probe.py \
  --with-chroot --pids-limit 512 \
  --image "$CISSTAT_UDS_RENDERER_IMAGE" \
  --expected-revision "$PGV13_SOURCE_REVISION" \
  --expected-tree "$PGV13_SOURCE_TREE" \
  --out "$PGV13_BUNDLE/ab.json" &&
python3 - "$PGV13_BUNDLE/ab.json" <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
assert r['conclusion'] == 'CHROOT_RULE_CANDIDATE'
print('A/B: CHROOT_RULE_CANDIDATE')
PY
```

На текущем сервере ожидается успешный `namespaces-chroot`; отказы других
arms — часть контролируемого сравнения. Не расширять sandbox и не включать
`--no-sandbox` в production для получения PASS. Иной conclusion требует review.

## 10. Candidate: запуск и первая native-проверка

```bash
candidate_compose up -d --no-deps --no-build --pull never \
  --wait --wait-timeout 120 print-renderer
```

Нужен успешный выход и готовый candidate. Теперь новый API image запускается
как отдельный ограниченный клиент, подключённый только к candidate IPC:

```bash
python3 scripts/pgv13uds/verify_vm.py \
  --renderer-project "$PGV13_CANDIDATE_PROJECT" \
  --sandbox-report "$PGV13_BUNDLE/ab.json" \
  --api-image "$PGV13_API_IMAGE" \
  --out "$PGV13_BUNDLE/candidate-first.json"
```

Ожидается `passed:true`, `mode:candidate-api-image`, правильные API/renderer
image IDs и candidate volume; readiness, readonly, lifetime_lock, hardening,
TCP closed и negative checks — true. Все PNG checks должны пройти.
`recreate_verified:false` здесь ожидаем: recreate ещё не проверялся.

## 11. Candidate: SIGKILL, recreate и повторная проверка

Только candidate:

```bash
candidate_compose kill -s SIGKILL print-renderer
```

После подтверждённого kill:

```bash
candidate_compose up -d --force-recreate --no-deps --no-build --pull never \
  --wait --wait-timeout 120 print-renderer
```

Затем:

```bash
python3 scripts/pgv13uds/verify_vm.py \
  --renderer-project "$PGV13_CANDIDATE_PROJECT" \
  --sandbox-report "$PGV13_BUNDLE/ab.json" \
  --api-image "$PGV13_API_IMAGE" \
  --previous-report "$PGV13_BUNDLE/candidate-first.json" \
  --out "$PGV13_BUNDLE/candidate-recreated.json"
```

Ожидается `passed:true`, `recreate_verified:true`, новый container ID при
том же candidate volume и тех же проверяемых image IDs. Старые отчёты
другой ревизии/образа не подходят. При слишком ранней проверке сохранить
FAIL и повторить после readiness, не редактируя файл отчёта.

## 12. Общий preflight

```bash
pgv13_release check --bundle "$PGV13_BUNDLE" \
  --ab-report "$PGV13_BUNDLE/ab.json" \
  --native-report "$PGV13_BUNDLE/candidate-recreated.json"
```

Ожидается `passed:true`, `rollback:false` и ровно три новых image IDs.
Проверяются source, manifests, unchanged baseline inputs, candidate/recreate,
generated overlays, volume labels и hardening. До этого этапа production
не переключался. Если после check изменились checkout, inputs, images
или конфигурация, перед apply повторить проверку; неизвестный drift не обходить.

## 13. Операционное окно и drain

На время переключения не запускать новые экспорты/моделирование; при наличии
других пользователей или API-клиентов согласовать паузу в новых заданиях.
Один оператор выполняет следующие шаги подряд.

```bash
docker exec -i "${PGV13_STACK_PROJECT}-api-1" python - <<'PY'
import json, sys
from apps.api.authentication.storage import PostgresAccessStore
try:
    with PostgresAccessStore.from_env().transaction(readonly=True) as tx:
        active = tx.connection.execute("""
            SELECT kind, state, count(*) AS count FROM auth_worker_jobs
            WHERE state IN ('queued','running')
            GROUP BY kind,state ORDER BY kind,state
        """).fetchall()
        uncertain = tx.connection.execute("""
            SELECT count(*) AS count FROM auth_worker_jobs WHERE state='uncertain'
        """).fetchone()['count']
        documents = tx.connection.execute("""
            SELECT d.state, w.state AS worker_state, count(*) AS count
            FROM document_jobs d LEFT JOIN auth_worker_jobs w
              ON w.external_id=d.job_id AND w.kind='render'
            WHERE d.state IN ('queued','rendering')
            GROUP BY d.state,w.state
        """).fetchall()
    blocked = bool(active) or any(r['worker_state'] != 'uncertain' for r in documents)
    print(json.dumps({'active': active, 'uncertain_retained': uncertain,
                      'open_documents': documents, 'blocked': blocked}, indent=2))
    sys.exit(2 if blocked else 0)
except Exception as exc:
    print(json.dumps({'error_type': type(exc).__name__}))
    sys.exit(2)
PY
```

Продолжать при `active:[]`, `blocked:false`. Если есть активные задания —
дождаться их штатного завершения и повторить запрос. Неизвестные/осиротевшие
open documents требуют сверки; их не объявлять остановленными по одному lease.

На 08.12 перед f6cca74 было 8 `uncertain` и 8 связанных `rendering`
documents. Это исторические удержания, а не разрешение сбросить их для drain.
Каждый новый релиз использует фактический текущий результат запроса,
а не зафиксированное число8. `uncertain` остаются held до отдельного
доказательного recovery; массовых reset/requeue/refund здесь нет.

## 14. Остановить publishers и немедленно применить релиз

После успешного drain:

```bash
docker stop --timeout 30 \
  "${PGV13_STACK_PROJECT}-web-1" "${PGV13_STACK_PROJECT}-api-1"
```

Нужны подтверждения остановки обоих контейнеров. Затем, без смены checkout
или параметров:

0042/0043 теперь применяется автоматически следующим штатным `apply` после остановки publishers, до запуска сервисов. Старый ручной шаг `scripts/pa11/migrate_vm.py` больше не обязателен. На предшествующем этапе штатный `check` может показать `operation_schema.ready=false,code=migration_not_applied`: только эта неготовность допускается как запланированная миграция. Любой иной код неготовности означает остановку процедуры.

Ручное изменение checksum/guard или сброс резервов запрещены. После apply отдельная обязательная проверка приведена в конце регламента; она должна подтвердить ready=true.

```bash
pgv13_release apply --quiesced --bundle "$PGV13_BUNDLE" \
  --ab-report "$PGV13_BUNDLE/ab.json" \
  --native-report "$PGV13_BUNDLE/candidate-recreated.json"
```

`--quiesced` — утверждение оператора о выполненном drain, не команда отмены
заданий. Script повторяет preflight, использует сохранённые stack inputs
плюс новый stack.json, переключает renderer, затем API/web. Это единственный
штатный шаг переключения новых образов; plain base-only `up` его не заменяет.

Ожидается `action:apply`, `mutation_started:true`, `phase:started`, нужные
image IDs. `readiness_checked:false` — промежуточный статус: следующие
проверки обязательны. При partial failure смотреть operation.json и
переходить к разделу отката/восстановления, не запускать произвольный Compose up.

## 15. Live API → UDS → renderer

```bash
python3 scripts/pgv13uds/verify_vm.py \
  --renderer-project "$PGV13_RENDERER_PROJECT" \
  --api-project "$PGV13_STACK_PROJECT" \
  --sandbox-report "$PGV13_BUNDLE/ab.json" \
  --out "$PGV13_BUNDLE/live.json"
```

Ожидается `passed:true`, `mode:live-api`, новый production renderer image,
production volume этого bundle, readiness/readonly/lifetime_lock и все
negative/PNG checks=true. `recreate_verified:false` здесь нормально:
пересоздание отдельно подтверждено candidate-recreated.json.
Этот вызов не выполняет деплой из base Compose: он проверяет работающий API.

## 16. HTTP и функциональная приёмка

```bash
curl -fsS --connect-timeout 5 --max-time 20 \
  -o /dev/null -w 'web HTTP %{http_code}\n' https://datasetup.ru/ &&
curl -fsS --connect-timeout 5 --max-time 20 \
  -o /dev/null -w 'api HTTP %{http_code}\n' https://api.datasetup.ru/health
```

Нужны обе строки HTTP200. Затем в браузере Ctrl+F5 и новый тестовый запуск:

1. Admin/MFA: вход и действующие ресурсные настройки.
2. Загрузка `demo_finance_ohlcv.csv` → «Превью / Типы данных» → PNG:
   новый job ready, файл скачивается в «Документах → Визуализации».
3. «График», признак `open` → PNG: ready и download.
4. Смена признака на `close`, ожидание нового графика → PNG: ready и download.
5. После смены источника экспорт доступен только для готового показанного
   ответа; старые context/revision не подменяются свежим latest на клике.
6. Проверить изменённый функционал конкретной поставки и доступ к ранее
   готовым документам. По составу релиза — паспорта, сравнения и другие формы.

Health200 и три smoke-профиля не доказывают работу всего аналитического
пайплайна. Релиз принимается после функциональной проверки его изменений.
Старые uncertain-версии не использовать как подтверждение нового успешного job.


## Регрессии исследований после HTTP200

1. Ctrl+F5, новый ADMIN/MFA вход, /admin/research; сверить Account и список.
2. На ненужном тестовом run подтвердить DELETE. Дождаться в диалоге
   «Исследование удалено. Список обновлён.», сверить run_id и число строк;
   закрыть диалог явно. При возврате фокуса результат не теряется.
3. Проверить страницу с 20 строками и переходы по списку с >20 тестовых run.
   После удаления последней строки второй страницы отображается первая.
   До исчерпания следующих страниц число строк может оставаться20: это
   заполнение страницы, а не неуспех DELETE. Проверять конкретный run_id.
4. Если сервер отвечает409 (например render/uncertain), подтверждение остаётся
   открытым, причина видна в нём. Не ожидать удаления защищённой записи и
   не сбрасывать её worker/hold для приёмки. Recovery — отдельная операция.
5. При сбое/задержке перечитывания результат остаётся в диалоге.
   «Проверить список» выполняет только GET. После принятого DELETE кнопки
   повторного удаления нет. При old/stale ответе показано явное расхождение.
6. Проверить Отмена/Escape, busy и unknown outcome: повтор записи заблокирован
   до «Проверить состояние», без автоматического DELETE retry.
7. Смена реального Account/сессии снимает прежние данные и диалоги. Внешний
   кабинет сохраняет действия общего PersonalAccountRuns.
8. Выполнить прежние upload/PNG/live UDS checks из раздела16. Приёмку PA10
   не подменять одними HTTP200 или unit/browser fixtures.

## Завершение и откат

Сохранить bundle path и результаты PA-13, выполнить раздел17 штатного
регламента (включая остановку только candidate). При partial failure —
раздел19. Использовать текущую release.py, не обходить compatibility guard.
После workspace/tombstone старые несовместимые API-образы отклоняются даже
при --quiesced; нужен совместимый исправленный image с тем же contract marker.

Далее обычные операции — раздел20 штатного регламента. Base-only Compose
recreate или одиночное `docker compose up -d web` этот процесс не заменяют.


## Приёмка PA-13

Свежий именованный вход администратора с MFA. В «Исследования админа» выбрать блокированное исследование; из сообщения перейти к операциям этого run в ресурсах. Для каждой ненужной расчётной операции выполнить «Удалить операцию», указать основание, подтвердить. Квитанция должна остаться в диалоге; running/uncertain появляются в истории с сохранёнными удержаниями. Операции delivery сохраняются и исследование не блокируют. После удаления всех расчётных блокировок повторить обычное удаление исследования. Другие исследования и аккаунты не затрагиваются.

Само удаление операции не увеличивает свободные слоты при неподтверждённой остановке. В PA-13 удержание можно закрыть отдельным административным решением с основанием и принятием риска либо дождаться штатного подтверждения остановки. Ручной сброс резервов SQL-командами не применяется. Миграция 0042/0043 не откатывается удалением таблицы: аудит и квитанции сохраняются. Откат образов на 0d11c68 сохраняет 0042/0043 и сведения об административном снятии; описание операций возвращается к прежнему виду. API до PA-11 может вновь строго блокировать исследования. Миграционный журнал и аудит не откатываются.


## Проверка готовности удаления после релиза

```bash
python3 scripts/pa13/migrate_vm.py --check --bundle "$PGV13_BUNDLE"
```

Обязательно `ready:true,code:ready`, exit 0. Без этого функциональная приёмка удаления не завершена даже при HTTP 200.

В ресурсах админа проверить название датасета, целевую колонку, назначение документа/модели, этап, версию/профиль и время. Внутренние ID доступны в «Технические идентификаторы». Выбрать ненужную операцию, подтвердить её контекст и основание. После удаления она исчезает из рабочего списка и остаётся в истории; неизвестные удержания running/uncertain сохраняются. После снятия всех её блокировок исследование удаляется обычной кнопкой. Проверить один нужный соседний run: он сохраняется. Delivery аудит не удалять.

## Приёмка решений по удержаниям PA-13

После check обязательно оба уровня ready: operation_schema.ready=true и operation_schema.hold_schema.ready=true (или hold_schema.ready=true в отдельной проверке). HTTP200 без готовности 0043 недостаточен. Если схема повреждена, не переписывать checksum и не отключать guard: сохранить диагностику и остановиться.

1. ADMIN + свежий MFA, Ctrl+F5, /admin/resources → выбрать текущий аккаунт.
2. В «Удержания, требующие решения» найти ненужный PNG по датасету/колонке/назначению/UTC времени. Для примера 08.12 (1 слот, CU0) выбрать «Закрыть удержание»; убедиться: освобождается 1 слот, расход CU0.
3. Указать основание, явно принять риск неподтверждённой остановки. Подтвердить только действительно ненужное удержание. Принятая квитанция остаётся в диалоге. Проверить уменьшение reserved concurrency на1 и отсутствие записи в текущих удержаниях после refresh.
4. Решение остаётся в неизменяемой истории и аудите; физическая остановка не объявляется доказанной. Исследование может уже быть удалено — это не препятствие решению.
5. Для ненулевого CU сначала сверить reserved/accrued: «Вернуть неиспользованный резерв» сохраняет accrued как расход; «Учесть весь резерв как расход» расходует весь текущий резерв. Выбор требует нового явного принятия риска. Просроченный остаток не возвращается в spendable balance.
6. «Закрыть» без подтверждения оставляет удержание. При 409 перечитать состояние. При неизвестном ответе — только «Проверить решение по удержанию» (GET), не повторять финансовую команду.
7. Другую нужную операцию не закрывать: её удержание и доступность должны остаться. Delivery audit не трогать. Физически работающий executor при административном освобождении слота может ещё потреблять ресурсы: это принятый риск, а не stop proof.

Rollback на 0d11c68 оставляет 0043 и финансовую историю. Терминальные workers и уже выполненные postings не откатываются. Новый API/web нужны совместно; одиночный frontend recreate не заменяет штатный релиз.
