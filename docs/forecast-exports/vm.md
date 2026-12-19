# Forecasting scientific export — VM, 19.12.2026

База поставки: 9e87498ffbc749153ca0ae78dfd6b2eec462fd48. Это не SHA исправления.
После review, явного staging, commit/push тимлида дождаться обязательных CI
именно нового approved SHA, включая `svis-sheet-native` с новым oracle Forecasting.
Локальная native-приёмка заблокирована: штатный Chromium build 1200 не загрузился
с официальных CDN (403/400). Не считать controlled PNG или SSR доказательством
физической раскладки. До зелёного native и UI-приёмки поставка — кандидат.

Меняются API, общая UI-библиотека и renderer. Требуется штатная согласованная
пересборка/переключение API/web/renderer из одного clean committed tree.
DDL, ENV, финансовые лимиты, transport и sandbox policy не меняются.
Новых миграций по этой поставке нет; существующие обязательства регламента ниже сохраняются.

## Проверка до VM

```bash
python scripts/local_gates.py --only svis-modeling,svis-sheet,svis-print,svis-freeze --skip-install
# Штатная установка Playwright Chromium 1.57.0/build 1200 в CI; затем:
export CISSTAT_TEST_CHROMIUM_PATH="$(node -e 'process.stdout.write(require("playwright-core").chromium.executablePath())')"
python scripts/forecast_exports/verify_native.py --out /tmp/forecast-native-NEW-EMPTY-DIRECTORY
```

Отсутствие браузера — FAIL. A4-книжная/альбомная обязаны пройти все 7 видов.
Компактный «Рисунок» вправе дать только штатный подтверждённый отказ по
геометрии/лимиту страниц для действительно не помещающегося документа.

## UI-приёмка после штатного live probe

1. Открыть Прогнозирование, построить/выбрать прогноз. Для графика, точности,
   сравнения и веера создать НОВЫЕ V01 в A4-книжной, A4-альбомной и «Рисунок».
   Для A4 «Веера» проверить все сохранённые комбинации, полные параметры,
   конечные значения, число шагов и постоянную оговорку усечения.
2. В «Документы → Визуализации» дождаться ready и скачать: один лист —
   image/png и `.png`; несколько листов — application/zip и `.zip`, PNG-листы,
   metadata.json и manifest.json внутри. У PNG — 300ppi, формат/номер страницы,
   подписи и данные соответствуют выбранному результату. Печать не обрезает таблицы.
3. Проверить панельный график с выбранными сущностями и полную панельную таблицу;
   CSV корректно обрамляет запятые/кавычки/переносы в именах, нули не теряются,
   отсутствующие интервалы остаются пустыми.
4. Выбрать более старый прогноз, рассчитать чувствительность и затем выбрать
   другой прогноз: PNG и его metadata должны ссылаться на показанный ответ.
   Проверить обе точки экспорта графика и их селекторы формата, CSV/JSON и audit.
5. Для D12 выбрать две разные сверки и по очереди экспортировать каждую.
   При отсутствии identity честно disabled; при смене контекста — штатный 409,
   без подстановки latest. Повтор ready не создаёт дубликат.
6. Исторические ready/failed/uncertain не переписывать и CU/holds не сбрасывать.
   Новая печатная версия требует новой попытки по штатному механизму.

Агент не выполнял VM-команды и не получал секреты. Полный процесс ниже:
последовательные блоки capture/prepare-ipc/candidate/check/apply/live и rollback.
Base-only compose recreate и `docker restart` не устанавливают эту поставку.

---

# CISStat DataTime Lab — штатный релиз на VM

Редакция: 08.12.2026. Сохраняемый путь: `regular_release_on_december_08/2026.md`.

Это обновляемый регламент для production `datasetup.ru`. Команды сверены с
`scripts/pgv13release/release.py`, `scripts/pgv13sandbox/probe.py` и
`scripts/pgv13uds/verify_vm.py` коммита
`f6cca74baa71406b1d8e767e41dd0e8a92697f9f`.

Выполнять блоки по одному в Bash на VM. Следующий блок — после проверки
результата предыдущего. При ненулевом exit code, `passed:false`, неожиданной
ревизии, образе или topology остановиться на текущем этапе. JSON и отчёты
не редактировать для получения PASS. Это регламент с проверками и откатом,
а не гарантия совместимости произвольных будущих изменений приложения.

## Дополнение ARP-04 (база241087c, 11.12.2026)

Для поставки ARP-04 есть additive0040: последовательность дополняется явной
миграцией после drain/stop publishers и до apply. Команда и проверяемые условия:
[docs/arp04_resources_vm.md](../arp04_resources_vm.md). Не активировать выдачу
новых periods до подготовки captured совместимого rollback API. Новые секреты
не нужны, три образа по-прежнему переключаются согласованно.

Preflight apply/rollback теперь выполняет read-only one-shot probe количества
personal access heads через captured ordered Compose inputs. Ошибка probe
блокирует переключение; heads>0 запрещает API без contract marker
arp.personal_access/1. Это работает при остановленном production API. Старый
baseline API допустим только до первого нового period head. Не обходить проверку
старой release.py/base-only recreate. DB/ledger/uncertain миграция не откатывает.

## 1. Зафиксированное состояние на 08 декабря

| Параметр | Значение |
| --- | --- |
| Репозиторий на VM | `/opt/cisstat/CISStat-TS-Analysis` |
| Stack project | `cisstat-stack` |
| Production renderer project | `deployment` |
| Установленный source revision | `f6cca74baa71406b1d8e767e41dd0e8a92697f9f` |
| Source tree | `75b22a14c4b164cd9158db896eadc0c15b329528` |
| Текущий release bundle | `/opt/cisstat/releases/pgv-svis-finance-f6cca74-20261208T115908Z` |
| Production IPC volume | `cisstat_renderer_ipc_5b4fa3acb4b0` |
| Candidate project | `cisstat-pgv13-5b4fa3acb4b0-candidate` |
| API image | `sha256:dd8ec42d4980ca326cb4058c7f0b586306855c8d3824ae5713ffb9079582ec44` |
| Web image | `sha256:468ce392d46ceb8618121048c6a6cdd47cfcfa1552cdfeabf13babed93b29ed9` |
| Renderer image | `sha256:145d347d1fca34799b4b388dbfb88a30ebae237f3ad8e6f5a6b738124635020f` |

У этого релиза пройдены build, capture, prepare-ipc, A/B
`CHROOT_RULE_CANDIDATE`, candidate, SIGKILL/recreate, повторный native,
preflight, apply и live API → UDS → renderer. Web/API ответили HTTP200.
UI-приёмка нового релиза по таблице типов и графикам `open`/`close`
на момент составления документа ещё ожидает подтверждения.

`pgv13_certified:false` остаётся ожидаемым: перечисленные проверки не
заменяют отдельный полный P01/P02 PNG/content/visual/OCR/job-download акт.
Пройденную цепочку f6cca74 повторно запускать для завершения текущей
UI-приёмки не требуется. Основная последовательность ниже — для следующего
нового релиза, с новым SHA и новым bundle.

## 2. Что сохраняет этот процесс

- API/web/renderer собираются из одного чистого committed source tree;
  используются immutable image IDs и маркеры revision/tree final-образов.
- API получает явный UDS endpoint, дополнительную группу10001 и RO+nocopy
  mount общего IPC volume. Renderer имеет свой RW mount того же volume.
- Renderer сохраняет `network:none`, UID/GID10001, read-only root,
  `cap_drop:ALL`, NNP, AppArmor/seccomp, 512 PID и 2GiB памяти.
- Capture сохраняет реально действующие images, ordered Compose inputs,
  topology и baseline для отката. Старые release-файлы остаются на месте.
- Переключение выполняется после drain, с остановкой publishers и
  последующей live-проверкой. `uncertain` и финансовые holds не сбрасываются.

В нашем base Compose `web` зависит от `api`. Короткая цепочка
`docker compose build web` → `docker compose up -d web` не является штатным
новым релизом: `up` может затронуть API-зависимость, а base-only recreate
удаляет release UDS env/mount. Потеря overlay уже приводила к
ConnectionRefusedError и `worker_uncertain`. `--no-deps` ограничивает
зависимости, но сам по себе не создаёт новый release manifest и rollback.

Для новых production-версий используем всю последовательность ниже,
включая изменения общей библиотеки `packages/ui`, которую использует renderer.
Отдельный быстрый web-only релиз пока не оформлен как поддерживаемая процедура.

## 3. Условия перед началом

1. Новый commit подготовлен и отправлен тимлидом, локальные гейты пройдены.
   Для SHA проверены реальные jobs обязательных CI workflows и их результаты.
   Один зелёный workflow не подтверждает запуск остальных.
2. Оператор работает в одном терминале; параллельных deploy/Compose/image
   изменений нет. Существующий `.env` остаётся на VM и не выводится в чат.
   Нужны рабочие Docker/Compose v2 (с `--wait`/`--wait-timeout`) и Python3.12,
   с которыми проверены используемые release scripts.
3. Резервное копирование БД/данных выполняется по действующему порядку.
   Этот image rollout не делает DB backup и не откатывает миграции.
4. Есть место для старых и новых образов, build cache и отчётов. При нехватке
   диска сначала устранить причину; не удалять рабочие volumes/образы baseline.
5. Если поставка меняет DDL, Compose topology, seccomp/AppArmor, transport,
   project names или CLI релиза, сначала актуализировать этот регламент и
   отдельные шаги такой поставки. Несовместимость baseline не обходить вручную.

Известное замечание к CI f6cca74: были обнаружены `failure` без jobs у
`pgv_png_fix`/`pgv_png_overflow`; в `pgv_png_fix.yml` использован
`job.services` в job-level `env`, где контекст `job` недоступен. Исправление
CI — отдельная задача. Такой статус не считать успешным выполнением тестов.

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

Health200 и три smoke-профиля не доказывают работу всего аналитического
пайплайна. Релиз принимается после функциональной проверки его изменений.
Старые uncertain-версии не использовать как подтверждение нового успешного job.

## 17. Запись результата и завершение

В `worklog/worklog14.md` записать дату/время, revision/tree, bundle, три image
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

## 20. Обычные операции между релизами

Для просмотра работающих сервисов можно использовать `docker ps` или
`docker compose ps`: они не пересоздают контейнеры. Сам список Healthy
не подтверждает наличие правильного API IPC mount и source identity.

```bash
env -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
  docker compose \
  --project-directory "$CISSTAT_REPO/deployment/cisstat-stack" \
  -p "$PGV13_STACK_PROJECT" \
  -f "$CISSTAT_REPO/deployment/cisstat-stack/docker-compose.yml" ps
```

Базовый файл здесь достаточен только для read-only просмотра `ps`;
для нового `up` действуют требования о полном наборе overlays.

Для перезапуска только уже установленного web с прежним образом/окружением:

```bash
docker restart --timeout 30 cisstat-stack-web-1
```

Затем проверить HTTP/UI. Это не установка нового кода и не применение
изменений `.env`. Перезапуск API/renderer требует учитывать активные jobs;
для новой версии используется основной релизный процесс.

Любой согласованный `up`/recreate вне основного процесса требует точного
project и полного ordered набора текущих Compose inputs с image pins.
Старые bundle/repair файлы, на которые ссылаются labels или baseline,
сохраняются. Отдельный web-only release workflow можно добавить позже с
собственными checks, pins и rollback; до этого короткую цепочку build/up
не использовать как универсальный способ обновления production.

## Источники и порядок обновления документа

- [AGENTS.md на проверенной ревизии](https://github.com/DimmDay/CISStat-TS-Analysis/blob/f6cca74baa71406b1d8e767e41dd0e8a92697f9f/AGENTS.md)
- [Контракт PGV13 release](https://github.com/DimmDay/CISStat-TS-Analysis/blob/f6cca74baa71406b1d8e767e41dd0e8a92697f9f/docs/pgv13_release.md)
- [release.py](https://github.com/DimmDay/CISStat-TS-Analysis/blob/f6cca74baa71406b1d8e767e41dd0e8a92697f9f/scripts/pgv13release/release.py)
- [A/B probe](https://github.com/DimmDay/CISStat-TS-Analysis/blob/f6cca74baa71406b1d8e767e41dd0e8a92697f9f/scripts/pgv13sandbox/probe.py)
- [UDS native verifier](https://github.com/DimmDay/CISStat-TS-Analysis/blob/f6cca74baa71406b1d8e767e41dd0e8a92697f9f/scripts/pgv13uds/verify_vm.py)
- [Docker Compose up: dependencies/recreate/no-deps](https://docs.docker.com/reference/cli/docker/compose/up/)
- [GitHub Actions: доступность контекстов](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts#context-availability)

При обновлении сохранять этот путь, дату редакции, проверенный source ref,
project names, параметры topology и фактическую таблицу принятого релиза.
Новый release ID, image IDs и volumes всегда получать из нового bundle.
Команды сверять с новой версией скриптов, а не механически менять SHA
в старых отчётах. Документ проверяется синтаксически; его создание само
по себе не выполняет команд на VM и не подтверждает новый deployment.

Проверка количества heads повторяется **после фактической остановки publishers**
и до recreate renderer/API. Это закрывает гонку: named issue мог успеть завершиться
между первым preflight и stop. При отказе services остаются остановленными,
operation journal содержит failed; продолжение — только с совместимым baseline.
