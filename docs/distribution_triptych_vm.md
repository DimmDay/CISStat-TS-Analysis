# PGV-DISTRIBUTION-3 — применение

ZIP поверх main@34a041d. Перечень — scripts/distribution_triptych/files.txt.
Сначала распаковать на локальной машине и индексировать полный список файлов:

```powershell
git add --pathspec-from-file=scripts/distribution_triptych/files.txt
python scripts/local_gates.py --only svis-sheet,svis-scenes,svis-print,pgv16,pgv1314cert,auth00,jest --skip-install
```

После успешных гейтов и ревью commit/push выполняет тимлид. Для native-gate нужен
CISSTAT_TEST_CHROMIUM_PATH; в CI Linux это обеспечивает svis_sheet.yml.

## VM

Нужны **три coherent образа api/web/renderer одной committed ревизии**.
API сохраняет полный frozen ответ; web передаёт response-bound ref и новый
composition; renderer печатает три Recharts-графика в физических размерах.
Dockerfile renderer теперь явно копирует DistributionCharts.tsx. DDL нет.

Из корня репозитория после зелёного CI:

```bash
git pull --ff-only
python3 scripts/auth00/check_committed.py --target head
export PGV13_BUNDLE="/opt/cisstat/releases/distribution-3-$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)"
pgv13_release() {
  env -u CISSTAT_WORKER_KEY -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
    python3 scripts/pgv13release/release.py "$@"
}
pgv13_release build --bundle "$PGV13_BUNDLE"
```

Далее полный действующий протокол **docs/pgv13_release.md**:
capture фактических ordered overlays → prepare-ipc → новый A/B → candidate UDS
→ SIGKILL/recreate → повторная приёмка → check → drain → apply --quiesced → live.
Каждый этап выполнять последовательно и остановиться при ошибке. Не заменять
его base-only compose up: это потеряет IPC mount. Не использовать старые proofs
для нового образа. Сохранить rollback inputs/images/volumes. Quiesced assert
возможен только после реальной остановки publishers; uncertain holds не сбрасывать.

Последний записанный release: 60d6176, bundle
/opt/cisstat/releases/svis11-1-60d6176-20261203T152343Z,
IPC cisstat_renderer_ipc_0c22575f671c. Capture проверяет действующую конфигурацию,
а не полагается на эту историческую запись. AUTH-26 мог быть выложен позднее.

## Пользовательская приёмка

1. Открыть новое исследование, загрузить датасет; «Загрузка → Распределение».
2. На экране три графика и одна кнопка «Скачать PNG»; выбрать A4 portrait.
3. Один клик — один V01/job, один лист PNG с тремя графиками слева направо.
4. Общий блок: вся полезная ширина, высота 37,5% A4; шрифт ticks 8,5 pt,
   оси/единицы читаются, KDE использует обратную единицу и фактическую полосу.
5. Константный столбец: третья панель содержит честную причину отсутствия KDE.
6. Смена признака — новый ref; до ответа кнопка недоступна. При missing frozen
   source — объяснимый отказ без пересчёта текущей науки.
7. Повтор и «Документы» сохраняют выбранную ревизию/профиль. Старые одиночные
   PNG не меняются; новый общий лист требует нового ответа распределения.

Локальные/native проверки не являются production/PGV13/14 сертификатом.
