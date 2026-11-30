# VM: PGV PNG OVERFLOW поверх98e8018

Поставка требует review/commit/push тимлида и pull на VM. Агент ничего не
коммитит и не пушит. Исходная база98e80182159a6816b79ae1f09248089ddc8e92ef.
Нужны новые API, web и print-renderer images одной ревизии: один pull не
меняет работающие контейнеры. Новых SQL-миграций нет;0038 уже применена.
Не выводить env, DSN, credentials, stop_proof, payload и сырые логи.
Не включать bash xtrace. Сохранять старые images/volumes/bundles/evidence.

## 0. Исходный зависший экспорт — ДО замены контейнеров

После доставки файлов этой поставки в репозиторий, пока прежние98e8018
API и renderer всё ещё запущены, выполнить **первую команду отдельно**:

```bash
python3 scripts/pgv_png_overflow/recover_refusal.py check --job djob-46b0acc504db45ad9588d5ff972446b1
```

Ожидается ready=true, changed=false, local_proof_verified=true. Это read-only
проверка конкретной исходной попытки: HMAC локального joined-child proof,
исходные immutable image IDs, shared read-only IPC, ровно один terminal
render_content_overflow исходного request_id и время внутри attempt.
Диагностический повторный рендер с другим request_id не подходит.
Любой ready=false — остановка восстановления; прислать только безопасный JSON.
Не удалять контейнеры или повышать лимит как способ скрыть зависание.

Только после успешного check выполнить:

```bash
python3 scripts/pgv_png_overflow/recover_refusal.py repair --job djob-46b0acc504db45ad9588d5ff972446b1
```

Ожидается ready=true, changed=true. Повтор repair идемпотентен: changed=false,
already_terminal=true. Слот этой попытки освобождается одновременно с переводом
job/document в failed/render_content_overflow и обязательным аудитом.
Оригинальный proof-файл сохраняется. Старое неопределённое задание27 ноября
этой командой не завершается; его резерв остаётся до отдельного доказательства.
Если контейнеры уже заменены либо исходный лог отсутствует, эта строго
ограниченная процедура откажет; подменять pins/время/proof запрещено.
При concurrency2 после освобождения только новой попытки остаётся один свободный
слот. Панель ресурсов показывает фактические резервы.

## 1. Подготовить новые образы

```bash
set -euo pipefail
git pull --ff-only
export PGV13_BUNDLE="/opt/cisstat/releases/pgv-png-overflow-$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)"
pgv13_release() {
  env -u CISSTAT_WORKER_KEY -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
    python3 scripts/pgv13release/release.py "$@"
}
pgv13_release build --bundle "$PGV13_BUNDLE"
docker ps --filter label=com.docker.compose.service=print-renderer \
  --format '{{.Names}}  {{.Label "com.docker.compose.project"}}'
```

В последнем подтверждённом акте production renderer project — `deployment`,
stack — `cisstat-stack`. Сверить именно production в выводе, не старый candidate.
Далее используется этот project; при иной фактической topology остановиться
и выбрать её реальные ordered inputs по `docs/pgv13_release.md`.

```bash
export PGV13_RENDERER_PROJECT='deployment'
pgv13_release capture --bundle "$PGV13_BUNDLE" --renderer-project "$PGV13_RENDERER_PROJECT"
source "$PGV13_BUNDLE/pins.env"
pgv13_release prepare-ipc --bundle "$PGV13_BUNDLE"
```

## 2. Проверить новый candidate, сохранив production

```bash
python3 scripts/pgv13sandbox/probe.py --with-chroot --pids-limit 512 \
  --image "$CISSTAT_UDS_RENDERER_IMAGE" \
  --expected-revision "$PGV13_SOURCE_REVISION" --expected-tree "$PGV13_SOURCE_TREE" \
  --out "$PGV13_BUNDLE/ab.json"
python3 -c 'import json,sys; assert json.load(open(sys.argv[1]))["conclusion"]=="CHROOT_RULE_CANDIDATE"' "$PGV13_BUNDLE/ab.json"
docker compose -p "$PGV13_CANDIDATE_PROJECT" \
  -f apps/print-renderer/build/deployment/docker-compose.yml -f "$PGV13_BUNDLE/candidate.json" \
  up -d --no-deps --no-build --pull never print-renderer
python3 scripts/pgv13uds/verify_vm.py --renderer-project "$PGV13_CANDIDATE_PROJECT" \
  --sandbox-report "$PGV13_BUNDLE/ab.json" --api-image "$PGV13_API_IMAGE" \
  --out "$PGV13_BUNDLE/candidate-first.json"
docker compose -p "$PGV13_CANDIDATE_PROJECT" \
  -f apps/print-renderer/build/deployment/docker-compose.yml -f "$PGV13_BUNDLE/candidate.json" \
  kill -s SIGKILL print-renderer
docker compose -p "$PGV13_CANDIDATE_PROJECT" \
  -f apps/print-renderer/build/deployment/docker-compose.yml -f "$PGV13_BUNDLE/candidate.json" \
  up -d --force-recreate --no-deps --no-build --pull never print-renderer
python3 scripts/pgv13uds/verify_vm.py --renderer-project "$PGV13_CANDIDATE_PROJECT" \
  --sandbox-report "$PGV13_BUNDLE/ab.json" --api-image "$PGV13_API_IMAGE" \
  --previous-report "$PGV13_BUNDLE/candidate-first.json" \
  --out "$PGV13_BUNDLE/candidate-recreated.json"
pgv13_release check --bundle "$PGV13_BUNDLE" \
  --ab-report "$PGV13_BUNDLE/ab.json" --native-report "$PGV13_BUNDLE/candidate-recreated.json"
```

Любой отказ — остановка, исходный FAIL сохраняется. Повторный verifier пишет
новый output, а не перезаписывает evidence. Повтор после отказа readiness не
является заменой успешного candidate/recreate/check. Полный норматив —
`docs/pgv13_release.md`.

## 3. Переключить после операционного drain и проверить

В данном инциденте старый render остаётся uncertain. Нулевой claimed и здоровый
health не доказывают отсутствие исполнителей. В окно обслуживания прекратить
новые действия пользователей и **физически остановить старые publishers и
renderer**, сохраняя все контейнеры, volumes, image IDs и резервы. Это даёт
реальное quiescence для переключения; БД job не объявляется завершённым.
Команды ниже остановят web/API/renderer до apply, сайт временно недоступен.
Сначала candidate/recreate/check выше должны пройти.

```bash
PGV13_OLD_RENDERER=$(docker ps -aq \
  --filter "label=com.docker.compose.project=$PGV13_RENDERER_PROJECT" \
  --filter 'label=com.docker.compose.service=print-renderer')
test -n "$PGV13_OLD_RENDERER"
test "$(printf '%s\n' "$PGV13_OLD_RENDERER" | wc -l)" -eq 1
docker stop --timeout 30 cisstat-stack-web-1 cisstat-stack-api-1 "$PGV13_OLD_RENDERER"
docker inspect --format '{{.Name}} running={{.State.Running}} pid={{.State.Pid}}' \
  cisstat-stack-web-1 cisstat-stack-api-1 "$PGV13_OLD_RENDERER"
```

Для всех трёх обязательны running=false и pid=0; иначе не утверждать quiescence.
Если есть другие API/modeling/delivery publishers, их тоже надо штатно
остановить/дождаться в этом окне. При нестандартных именах не подставлять чужой
контейнер. Не удалять контейнеры, IPC/scientific volumes, reservations/proofs.
После этой проверки `--quiesced` означает физическую остановку, а не обнуление
SQL-счётчиков. `release.py` читает baseline images у остановленных контейнеров
через compose ps -a и сохраняет ordered inputs; запускает новые pinned images.

```bash
pgv13_release apply --quiesced --bundle "$PGV13_BUNDLE" \
  --ab-report "$PGV13_BUNDLE/ab.json" --native-report "$PGV13_BUNDLE/candidate-recreated.json"
docker exec -i cisstat-stack-api-1 python -m apps.api.billing.resource_migrations --check
python3 scripts/pgv13uds/verify_vm.py --renderer-project "$PGV13_RENDERER_PROJECT" \
  --api-project cisstat-stack --sandbox-report "$PGV13_BUNDLE/ab.json" \
  --out "$PGV13_BUNDLE/live.json"
curl -fsS https://api.datasetup.ru/health
```

После live PASS: в UI загрузить новый датасет, подтвердить дату/цель,
проверить первый экспорт Обзора, графика и EDA, ready в «Документах исследования»
и реальные скачанные PNG. Исторические результаты не надо пересоздавать
научными расчётами. Полная PGV-CERT остаётся отдельной приёмкой обеих оболочек.
Перезапуски используют сохранённые base inputs + generated overlays текущего
bundle; rollback — по его baseline. Старые образы/IPC/science volumes сохраняются.


## 4. Проверка worker и реальная приёмка UI

```bash
python3 scripts/pgv_png_ops/worker_ops.py check
```

Ожидается ready=true, credential_state=present, renderer_ok=true, worker_ok=true.
При ином результате остановиться и разобрать безопасный код; не генерировать
новые worker secrets, не сбрасывать резервы и не запускать прежний repair вслепую.

В админ-панели /admin/resources выбрать «Мой аккаунт» и проверить свободный слот.
Затем новый датасет → Загрузка → График → «Скачать PNG» → Документы исследования
→ **семейство «Визуализации»**. В исходном семействе «Документы» находятся D01–D12.
После перехода теперь видна сохранённая задача и её очередь/рендер/готовность/
отказ/неопределённость. Дождаться ready, скачать и открыть фактический PNG.
Повторить «Распределение», таблицу, одну визуализацию Валидации. Проверить
идентичность данных, полные заголовок/подвал, отсутствие обрезки, освобождение
слота; перезагрузка/повторное открытие не создаёт расчёт заново.

Настоящая неумещающаяся геометрия остаётся явным отказом413, теперь с корректным
failed/error_code и освобождением слота только после подтверждённой остановки.
Transport loss/timeout/cancel без положительного доказательства остаются
uncertain с резервом и видимым пояснением. Это не повод обнулять reserved.

Нативные локальные Chromium/PG тесты проверили продуктовый HTTP/SSR/AUTH13;
полная Docker/UDS/sandbox приёмка новой ревизии выполняется командами выше на VM.
Нормативная PGV-CERT обеих оболочек остаётся отдельным этапом.
Rollback — штатный baseline этого нового bundle по docs/pgv13_release.md;
settled holds/audit/ресурсные начисления не откатываются вместе с образом.
