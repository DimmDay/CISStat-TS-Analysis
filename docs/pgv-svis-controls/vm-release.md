# PGV-SVIS — команды штатного релиза на VM, 21.12.2026

База поставки: bd302f05c2110a3933daae10b0031be6dd2f695e.
После распаковки ZIP, review/staging, полного local_gates и commit/push тимлида
дождаться всех обязательных зелёных CI именно нового SHA. В RELEASE_SOURCE_REVISION
ниже указать этот новый 40-символьный SHA, а не базу bd302f0.

Изменён общий UI обеих оболочек; по действующему регламенту выполнить coherent
API/web/renderer release. Никаких новых DDL/ENV/migrations. Старые документы,
uncertain/holds, baseline/volumes/images сохраняются.

Источник команд: regular_release/08_december_2026.md из указанной базы,
§§4–19; команды не изменены. Дополнена UI-приёмка и путь текущего worklog.
Предусловия §§1–3 исходного регламента сохраняются: один оператор, backup по
штатному порядку, рабочие Docker/Compose/Python и достаточно места.
Это подготовленные команды оператору, в рамках разработки на VM не выполнялись.

**Блоки выполнять по одному.** Следующий — после проверки вывода предыдущего;
при FAIL остановиться. Первый build не переключает production. До apply нужны
capture → IPC → A/B → candidate → kill/recreate → повторная проверка → preflight
→ drain/stop publishers. Base-only compose up не использовать.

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

Дополнительно принять текущую поставку PGV-SVIS:

- В обеих темах на всех остановках/вкладках и в отдельном прогнозном экспорте:
  подпись → select → кнопка PNG находятся в одном горизонтальном ряду.
- В меню ровно «Лист A4 (книжная)» и «Лист A4 (альбомная)», default книжная.
- В тёмной теме подпись светло-серая; select и выбранный текст читаемы.
- Узкая панель/телефон: print row не переносится, доступна горизонтальная
  прокрутка внутри ряда; страница не расширяется из-за print controls.
- Новый PNG с каждой A4 ориентацией готов/скачивается; modeling PDF/data
  и прогнозные CSV/JSON действуют. Старые документы с профилем «Рисунок»
  открываются с прежней сохранённой геометрией.

Health200 и три smoke-профиля не доказывают работу всего аналитического
пайплайна. Релиз принимается после функциональной проверки его изменений.
Старые uncertain-версии не использовать как подтверждение нового успешного job.

## 17. Запись результата и завершение

В `worklog/worklog16.md` записать дату/время, revision/tree, bundle, три image
IDs, projects/volumes, A/B, candidate/recreate/live, HTTP, UI-приёмку,
выявленные отклонения и состояние retained holds. Сохранять отчёты,
pins, baseline, исходные Compose files и старые images для rollback.

`operation.json` автоматически не превращается в readiness/UI-сертификат;
его `readiness_checked:false` не редактировать вручную. Полный PGV13/14 акт
сертификации выполняется отдельно, если он предусмотрен задачей.

После приёмки можно остановить только candidate, сохранив контейнер/volume:

```bash
candidate_compose stop --timeout 30 print-renderer
```

Массовая очистка Docker/volumes не является частью штатного релиза.

## 18. Продолжение после перезапуска терминала

Не запускать новый build/capture для продолжения уже подготовленного bundle.
Восстановить контекст из того bundle, на котором остановилась работа:

```bash
source /opt/cisstat/releases/REPLACE_WITH_EXISTING_BUNDLE/operator-context.env &&
source "$PGV13_BUNDLE/pins.env" &&
cd "$CISSTAT_REPO" &&
test "$(git rev-parse HEAD)" = "$PGV13_SOURCE_REVISION"
```

Указать реальный путь вместо placeholder и заново определить две функции
раздела4. Проверить последний успешный отчёт и при наличии operation.json
его фазу. Продолжать с ближайшего невыполненного этапа, а не повторять
mutation-команды наугад. Если старый bundle создан до появления
operator-context.env, вручную восстановить пять переменных раздела4/6
по его manifest/baseline и реальному пути; затем загрузить его pins.env.

`Incomplete release manifest`, отсутствие pins.env или state=BUILDING
означают незавершённый/не тот bundle, а не достаточное основание для apply.

## 19. Откат не принятого релиза

Используется bundle неудавшегося НОВОГО релиза: его baseline описывает
состояние ДО переключения. Код выполняется из того же checkout, исходные
inputs и bundle не изменены. Rollback переключает images/topology, но не
откатывает БД/миграции/научные данные и не снимает uncertain holds.

Если production уже запущен, сначала согласовать паузу и повторить drain
раздела13, затем остановку publishers раздела14. Если сервис отсутствует
после partial apply, не создавать его вручную: штатный rollback использует
operation journal и проверяет допустимые missing-service состояния.

```bash
pgv13_release rollback --quiesced --bundle "$PGV13_BUNDLE"
```

Ожидается `action:rollback`, `phase:started`, image IDs baseline. При
nonzero остановиться и сохранить operation.json; автоматического повторного
apply/rollback или ручной правки journal нет.

Сверить реально запущенные images с baseline без Env/config dump:

```bash
python3 - "$PGV13_BUNDLE" <<'PY'
import json, subprocess, sys
from pathlib import Path
b = Path(sys.argv[1])
old = json.loads((b/'baseline.json').read_text())
rows = {}
for role in ('api', 'web', 'print-renderer'):
    project = old['renderer_project'] if role == 'print-renderer' else old['stack_project']
    ids = subprocess.check_output(['docker','ps','-q',
        '--filter','label=com.docker.compose.project='+project,
        '--filter','label=com.docker.compose.service='+role], text=True).split()
    assert len(ids) == 1, 'Expected one running container: '+role
    actual = subprocess.check_output(['docker','inspect','--format','{{.Image}}',ids[0]], text=True).strip()
    assert actual == old['images'][role], 'Image mismatch: '+role
    rows[role] = actual
print(json.dumps({'baseline_images_restored': True, 'images': rows}, indent=2))
PY
```

После UDS-baseline rollback проверить readiness из самого восстановленного
API и его bounded child, затем HTTP и функциональную проверку прежней версии:

```bash
docker exec -i "${PGV13_STACK_PROJECT}-api-1" python - <<'PY'
import json
from apps.api.png_renderer_client import PngRendererClient
from apps.api.workers.process import run_bounded
c = PngRendererClient(timeout_s=3)
assert c.ipc_socket == '/run/cisstat-renderer/render.sock'
parent = c.readiness()
child, proof = run_bounded(c.readiness, timeout=6, memory_mb=1024)
assert parent.get('status') == child.get('status') == 'ready'
assert proof.stopped and proof.exit_code == 0
print(json.dumps({'transport':'uds','parent_ready':True,
                  'child_ready':True,'child_stop_confirmed':True}))
PY
```

Повторить HTTP-блок раздела16 и UI-проверку. Новый ab.json привязан к НОВОМУ
renderer image; он не доказывает пригодность старого образа. Текущий новый
verifier также сравнивает API client fingerprint с текущим исходником:
его нельзя выдавать за успешную полную проверку старого API после rollback.
Для расширенной native-проверки baseline нужны согласованные старые
source/verifier/A/B evidence. Readiness-блок выше — ограниченная проверка
восстановленной связи, не её замена. Возвращаются и прежние функциональные
ограничения старой версии; это фиксируется в акте отката.

