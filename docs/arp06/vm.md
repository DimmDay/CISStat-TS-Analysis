# ARP-06 — установка и приёмка на VM

База пакета75c9eb83700ed5a56d9d7870aaa2665e10949363. Распаковать ZIP в корень
локального checkout; git add/commit/push выполняет тимлид после review/gates.

```powershell
git add --pathspec-from-file=scripts/arp06/files.txt
python scripts/local_gates.py --only auth04,auth05,auth19,auth06,auth01,admin-resources,pgv-png-overflow,auth00 --skip-install
```

Затем полный штатный local_gates/CI по регламенту тимлида. Native auth19 PG16/18
исполняется существующим CI; новый корпус обязателен, skip/empty не PASS.

## Развёртывание

Меняются API и общий UI обеих оболочек. Нужен **coherent API/web/renderer release**
по regular_release/08_december_2026.md §§4–17. Новых DDL/миграций/ENV/secrets нет;
0040/activation/approval повторно не выполнять. Старые bundles/aware baseline/IPC
volumes и исторические8 uncertain сохраняются. Релиз сам не продлевает Account,
не выпускает период, не пополняет CU и не снимает suspend/revoke/finance locks.

После вашего commit/push и зелёного CI заменить placeholder полным approved SHA
нового ARP06 commit (не SHA базы75c9eb8). Блоки выполнять отдельно, следующий —
после проверки предыдущего результата. Эта первая команда сверяет checkout:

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

После проверки диска/контекста собрать три образа в новом bundle:

```bash
export PGV13_BUNDLE="/opt/cisstat/releases/arp06-$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)" &&
test ! -e "$PGV13_BUNDLE" &&
env -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
  python3 scripts/pgv13release/release.py build --bundle "$PGV13_BUNDLE" \
  --stack-project "$PGV13_STACK_PROJECT"
```

Далее полный регламент: pins/context → capture реального ordered aware baseline →
IPC → A/B → candidate/native → SIGKILL/recreate/native → preflight → drain →
stop web/api → apply → live → HTTP → UI → stop candidate. Любой FAIL требует
остановиться. Не заменять последовательность base-only compose up.

После успешных preflight/drain и подтверждённой остановки обоих publishers:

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

1. Ctrl+F5 /login. Истёкший Account с правильным password либо новым корректным
   email proof: «Срок доступа аккаунта истёк… нужен новый период доступа…».
   Нет authenticated/redirect, автоматического trial/credit/периода не появляется.
2. Неверный пароль/email proof, stale/used token — прежний безопасный отказ.
   Не пытаться проверять чужие production credentials/UUID; negative enumeration
   tests выполняются на disposable данных, не поиском посторонних пользователей.
3. Если есть согласованный собственный тестовый Account с revoked/suspended/closed
   состоянием — проверить соответствующий текст. Для приёмки не менять реальные
   чужие состояния и не снимать финансовые/ресурсные блокировки.
4. Активный Account по-прежнему входит. При active Account/expired grant login
   может быть успешен, а научная операция отдельно отклоняется scope guard;
   текст про пароль или Account expiry не подставляется вместо ресурсного отказа.
5. При нескольких действующих Accounts показать прежний eligible список.
   Смена логина и «Начать заново» очищают старые choices/selection; возврат к
   входу не переносит UUID прежнего пользователя. Никаких секретов в URL/log.
6. Для внешнего SSO проверка только если он настроен в этой организации:
   real callback/selection UI; отсутствие живого корпоративного IdP не считать
   доказательством завершённой production SSO приёмки. Локальный native IdP —
   controlled HTTP transport с реальной RS256 проверкой.
7. /admin/resources read profile, активный исследователь и PNG/download;
   сохранить результат в worklog15 и остановить candidate по полному регламенту.

Улучшение текста не восстанавливает истёкший доступ. Для его выдачи нужен отдельный
согласованный ARP05 profile/source/period workflow. Новых production ёмкостей
или финансовых действий эта поставка не задаёт. PGV13/14 certification отдельна.
