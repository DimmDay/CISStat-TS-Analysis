# PGV-SVIS-FINANCE — VM act и следующий релиз

08.12.2026. База пакета: `1479ca40e52e9314a56e21446511be87add254d3`.

## Что устранено на VM

Причина таблицы «Типы данных»: API/web пересозданы plain Compose только
из базового `deployment/cisstat-stack/docker-compose.yml`. API потерял
IPC env и mount и выбрал неявный TCP localhost:8907; renderer остался
network:none/UDS. Пять новых jobs: ConnectionRefusedError,
renderer_unavailable, local child stopped=true/exit0/~1s, remote_unknown=true.
Это не ошибка таблицы, Chromium, лимита администратора или OOM.

Тимлид подготовил и применил:
`/opt/cisstat/releases/pgv-svis-transport-repair-1479ca4/stack.json`.
Перед repair worker active=[]; восемь uncertain оставлены без reset.
Короткий stop/recreate только API/web; renderer не пересоздавался.

| Роль | Сохранённый image ID |
| --- | --- |
| API | sha256:5b67504db80a281e88872bde950140020be52c24f4fcb32eee722fce690a7d50 |
| web | sha256:9f1bafb60844386b65e88ffedc52bc382e6e86922d44d9ac909906bd995627b4 |
| renderer | sha256:b945cbc555640eaccab9ff35397cf2108294e6231fd9b8376bdf9293dd85dcdd |

IPC: `cisstat_renderer_ipc_ee39100a342a`, endpoint
`/run/cisstat-renderer/render.sock`. API: GID10001, RO+nocopy mount;
renderer: существующий RW mount. Порты/secret forwarding/hardening не менялись.

После repair оператор вернул:

```json
{"transport":"uds","expected_socket":true,"parent":{"ready":true},
 "child_stop_confirmed":true,"child":{"ready":true}}
```

Новый запуск с demo_finance_ohlcv.csv → «Превью датасета / Типы данных» →
PNG: **готов и скачивается**, подтверждено тимлидом. Старые uncertain
версии не объявлены успешными; holds не освобождались по одному времени,
ConnectionRefused-классу или неподтверждённому remote outcome.

## Что содержит ZIP

Frontend связывает график с показанным timeseries HTTP-ответом и блокирует
экспорт до готовности точной identity. Backend отвергает новый print job
без явного IPC/URL до admit: 503 renderer_transport_unconfigured без
reservation/job/posting, с понятным текстом. Эта новая защита и frontend
ещё требуют установки; repair выше менял только конфигурацию действующих
образов. Готовые документы, Python D01–D12 и explicit legacy TCP совместимы.

Роуты API/page не добавлены и не удалены. Существующие print endpoints
получили именованный503 при отсутствии transport; карта AUTH-00 обновлена.

## Review и выкладка

После распаковки ZIP и staging файлов пакета локально:

```powershell
python scripts/local_gates.py --only svis-freeze,svis-upload-source,pgv-png,pgv-png-overflow,auth13,auth00 --skip-install
```

Commit/push выполняет тимлид. После зелёного CI на VM первая команда:

```bash
git pull --ff-only &&
export PGV13_BUNDLE="/opt/cisstat/releases/pgv-svis-finance-$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)" &&
env -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
  python3 scripts/pgv13release/release.py build --bundle "$PGV13_BUNDLE"
```

Далее — по одному шагу [PGV13 release](pgv13_release.md): capture реальных
API/web Compose labels (base + repair stack.json) и renderer labels
(base + 3980559 renderer.json), prepare-ipc, новый A/B, candidate/recreate,
check, drain, apply и live UDS. Все три новых image из одного committed
tree; текущий repair overlay сохраняется как baseline input. Не повторять
plain `docker compose up api web` без release overlays и не удалять repair
file/старые release inputs, нужные capture/rollback.

Приёмка нового релиза: оба PNG-сценария из постановки, новый job ready и
download; переключение признака/датасета/даты; export disabled до нового
показанного ответа; stale context/revision остаются409. Full PGV13/14
PNG/content/visual/OCR/job-download certification — отдельный акт;
эта поставка его не подменяет.

## Файлы пакета

Пути относительно корня репозитория; только текущая задача.

```text
.github/workflows/pgv_png_fix.yml
apps/api/authentication/context.py
apps/api/png_renderer_client.py
apps/api/workers/bridge.py
docs/auth00/inventory.json
docs/auth00/inventory.md
docs/auth00/policy_review.json
docs/pgv13_release.md
docs/pgv_svis_finance_export.md
docs/pgv_svis_finance_vm.md
packages/ui/components/TsAnalysisUpload.tsx
packages/ui/components/VisualExportButton.tsx
packages/ui/components/upload-panel-chart-refresh.test.tsx
packages/ui/components/upload-png-date-context.test.tsx
packages/ui/lib/exportErrors.ts
packages/ui/lib/visualExports.errors.test.ts
packages/ui/lib/visualExports.svis09.test.ts
packages/ui/lib/visualExports.ts
scripts/local_gates.md
scripts/local_gates.py
tests/integration/authcert_harness.py
tests/integration/test_pgv_png_fix.py
tests/integration/test_pgv_png_overflow.py
tests/unit/test_pgv_svis_transport.py
worklog/worklog14.md
```
