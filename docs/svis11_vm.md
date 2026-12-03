# SVIS-11 — применение и VM

База ZIP: main@e37a3227ab992061b60d8332937716ced9638deb (SVIS-10 + DKT-3
hotfix). Распаковать только этот пакет поверх базы, проверить files.txt,
проиндексировать всю дельту, включая AUTH00 maps, выполнить default
`scripts/local_gates.py`, review → commit/push тимлидом → зелёный CI.
Исходные fixtures/протоколы — синтетические. VM rollout этим пакетом не выполнен.

Меняются API/web/renderer; собрать **все три образа одной новой ревизии**.
DDL нет. Книжный A4 устраняет прежний default figure-overflow. Явный compact
figure может отказать для полного научного листа; профиль автоматически не
меняется. Старые snapshots/renditions и uncertain holds не мигрировать.

Из корня VM checkout после review/commit и зелёного CI:

```bash
set -euo pipefail
git pull --ff-only
python3 scripts/auth06/check_routes.py
export PGV13_BUNDLE="/opt/cisstat/releases/svis11-$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)"
pgv13_release() {
  env -u CISSTAT_WORKER_KEY -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
    python3 scripts/pgv13release/release.py "$@"
}
pgv13_release build --bundle "$PGV13_BUNDLE"
```

Далее действующий полный протокол `docs/pgv13_release.md`: capture реального
production project → prepare-ipc → новый image A/B → candidate UDS/native →
recreate → preflight → drain/quiesced apply → live proof. Не заменять на
произвольный compose up и не использовать старые sandbox/candidate отчёты.
Secrets не извлекать, scientific/IPC volumes не удалять. Не force-release holds.

До production проверить новый V01 layout/wire2 (по умолчанию A4), P01 single/
set, P02 portrait/landscape, ZIP нескольких страниц с JSON, восстановление
после reload, старый v1/v2 и отказ слишком большой неделимой строки. Notice —
ровно один на каждой странице. Релизный sandbox/UDS certificate не заменяет
проверку научного содержания и публичной страницы datasetup.ru.
