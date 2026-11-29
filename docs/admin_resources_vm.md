# VM: ADMIN-RESOURCES поверх af3c3d9, с сохранением PGV/UDS

После review/гейтов/commit/push тимлида. Из корня репозитория на VM, один
оператор. Добавлены API, обе страницы /admin/resources и additive миграция0038. Штатный coherent release собирает три образа с
одинаковой ревизией и новыми immutable pins. Нужен **новый** bundle, прежний
bundle и его evidence сохраняются как история. Нужна миграция0038: отдельные таблицы; auth_accounts не расширяется. Выполнять только после проверки review/гейтов и доставки тимлидом данной поставки поверх af3c3d9.
Никакие команды ниже не извлекают значения `.env`/DSN/MFA/worker keys.
Нельзя считать новую версию развёрнутой после одного `git pull`/build.

## 1. Подготовить новые образы

```bash
set -euo pipefail
git pull --ff-only
export PGV13_BUNDLE="/opt/cisstat/releases/admin-resources-$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)"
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
docker stop --time 30 cisstat-stack-web-1 cisstat-stack-api-1 "$PGV13_OLD_RENDERER"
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
docker exec -i cisstat-stack-api-1 python -m apps.api.billing.resource_migrations --apply
docker exec -i cisstat-stack-api-1 python -m apps.api.billing.resource_migrations --check
python3 scripts/pgv13uds/verify_vm.py --renderer-project "$PGV13_RENDERER_PROJECT" \
  --api-project cisstat-stack --sandbox-report "$PGV13_BUNDLE/ab.json" \
  --out "$PGV13_BUNDLE/live.json"
curl -fsS https://api.datasetup.ru/health
```

После live PASS и выдачи свободного слота ниже: в UI загрузить новый датасет, подтвердить дату/цель,
проверить первый экспорт Обзора, графика и EDA, ready в «Документах исследования»
и реальные скачанные PNG. Исторические результаты не надо пересоздавать
научными расчётами. Полная PGV-CERT остаётся отдельной приёмкой обеих оболочек.
Перезапуски используют сохранённые base inputs + generated overlays текущего
bundle; rollback — по его baseline. Старые образы/IPC/science volumes сохраняются.


## 4. Управление в UI

1. Войти личным администратором и подтвердить MFA. Открыть
   https://datasetup.ru/admin → «Ресурсы исследований» (/admin/resources).
2. «Мой аккаунт» выбирает текущий аккаунт администратора. Для другого человека
   ввести подтверждённый email → «Найти пользователя». При нескольких аккаунтах
   явно выбрать нужный. MULTI ресурсы общие для участников выбранного аккаунта.
   Неизвестный/неподтверждённый email не создаёт пользователя/письмо/приглашение.
3. Посмотреть расход/резерв/доступный остаток, сроки и незавершённые операции.
   Указать итоговые лимиты строк, API в месяц, исследований за всё время,
   одновременных операций1..32. Например spent10 → лимит20 даёт ещё10.
   С concurrency2/reserved1 доступен ещё1 слот; лимит3 даёт2.
4. «Добавить CU» — дополнительная выдача, с точностью до6 десятичных знаков.
   Это promotional lot, а не подмена купленных средств. Срок — необязательный,
   будущий. INTERNAL-аккаунту коммерческие CU не нужны; поле отключено.
5. Если ограничивает общий parent/sponsor, изучить его бюджеты и явно разрешить
   минимально необходимое увеличение checkbox. Без разрешения изменение атомарно
   отклоняется. Остальные пользователи могут расходовать общий parent бюджет.
6. Вписать основание → «Применить ресурсы». Состояние перечитывается сервером.
   При требовании свежего MFA выйти/войти с MFA и повторить в пределах5 минут.
   При потере ответа повтор неизменённого запроса не начислит CU второй раз.
7. Создать новое исследование / повторить PNG и проверить реальное скачивание.
   Старое uncertain не объявляется завершённым, reserved не обнуляется.

Пустые три числовых поля возвращают соответствующий тарифный потолок; собственный
grant может продолжать ограничивать. Для повышения персонального trial заполнить
нужные итоговые значения: меняются одновременно Account и его grant, включая
будущие уже выделенные месяцы API. Срок trial/Account не продлевается, план,
функции, места и финансовые блокировки не меняются. Форумная общая identity
по-прежнему управляется через демо-кампании. Исторические неучтённые исследования
обычного аккаунта не списываются задним числом; счёт начинается с первой выдачи.

## Схема и возврат версии

0038 — явная аддитивная миграция с checksum и immutable receipt. При повторе
--apply возвращает changed=false. До неё обычные маршруты работают с прежними
тарифами; новая панель503. Миграция требует штатной роли миграций в API-контейнере;
при отказе не ослаблять SQL-права и не выводить DSN/секреты.

Rollback образов — через baseline нового release bundle по docs/pgv13_release.md.
Старый код игнорирует дополнительные таблицы; начисленные lot, изменённые бюджеты,
расход, hold и аудиты остаются. Откат приложения не отменяет финансовые операции.
Не удалять 0038 таблицы/ledger/reservations ради возврата версии.

После pull без пересборки и переключения образов новой панели не будет. Локальные
тесты поставки не являются подтверждением применения схемы и UI на вашей VM.
