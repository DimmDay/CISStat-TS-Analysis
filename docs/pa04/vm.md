# PA-04 — VM после commit/push и зелёного CI

Эти команды агент на VM не выполнял. Перед началом нужен полный **новый** SHA
коммита тимлида с PA04. `e899802` — база, она не содержит поставляемого кода.
Действующий регламент: `regular_release/08_december_2026.md` в этом checkout.
Изменения затрагивают API и обе web-оболочки; три образа выпускаются coherent.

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
python3 scripts/auth00/check_committed.py --target head
```

При dirty tree/другом SHA/красном gate остановиться; не reset/clean.
Далее определить wrapper из §4 и создать новый bundle (§6):

```bash
pgv13_release() (
  cd "$CISSTAT_REPO" || exit
  env -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
    python3 scripts/pgv13release/release.py "$@" \
    --stack-project "$PGV13_STACK_PROJECT"
)

python3 --version &&
docker compose version &&
df -h / /opt/cisstat &&
docker system df

export PGV13_BUNDLE="/opt/cisstat/releases/regular-$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)" &&
test ! -e "$PGV13_BUNDLE" &&
pgv13_release build --bundle "$PGV13_BUNDLE"
```

Ожидается built:true с нужными revision/tree и тремя image IDs. Это ещё не
переключение production. Дальше выполнять **все** блоки актуального регламента:

- §7: pins и baseline capture (явные project/container inputs);
- §8 и следующие: prepare-ipc, candidate и A/B проверки, включая остановку
  candidate перед активацией;
- штатные activation/acceptance и при необходимости rollback с тем же bundle.

Точные блоки брать из `regular_release/08_december_2026.md` нового SHA:
они зависят от сохранённых pins, baseline, IPC и holds. Не подменять их
`docker compose build/up`, не создавать новый bundle посередине релиза.
Значения секретов/`.env` не читать и не выводить. Тестовые PostgreSQL/выдачи
на VM не запускать. Deployment/VM acceptance этой поставкой не заявляется.
