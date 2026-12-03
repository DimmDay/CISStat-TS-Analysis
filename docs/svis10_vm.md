# SVIS-10 — подготовка VM-релиза

Меняются API builder, общие web components и runtime зависимости renderer.
Нужны **все три образа** одной новой ревизии (API/web/renderer). DDL нет.
Не применять смешанный API-v2/старый renderer. Commit/push выполняет тимлид.

Известный блокер публичного rollout: малый default figure-landscape
отвергает полный новый шаблон ряда (реальный overflow). Сначала объединить
со SVIS-11 (выбор/default A4 и композиция); сборка candidate сама по себе
не означает разрешение переключать production. Сохранённые v1 не мигрировать.

После review, локальных gates, commit/push и включения SVIS-11:

```bash
set -euo pipefail
git pull --ff-only
python3 scripts/auth06/check_routes.py
export PGV13_BUNDLE="/opt/cisstat/releases/svis-print-$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)"
pgv13_release() {
  env -u CISSTAT_WORKER_KEY -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
    python3 scripts/pgv13release/release.py "$@"
}
pgv13_release build --bundle "$PGV13_BUNDLE"
```

Далее полный coherent release по `docs/pgv13_release.md`: capture реальной
production topology → prepare-ipc → новый-image A/B sandbox → candidate
UDS/native → recreate → check → quiesced drain/apply → live proof. Не
подставлять старый sandbox-report, не выполнять произвольный compose
up вместо протокола. Не извлекать environment/VM credentials и не сбрасывать
старые uncertain holds. Candidate обязан проверить новый v2 payload,
исторический v1 и реальную многостраничную P01/P02 пагинацию с notice.
