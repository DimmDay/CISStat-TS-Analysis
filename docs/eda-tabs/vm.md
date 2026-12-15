# VM: приёмка EDA PNG — 15.12.2026

Пакет накладывается на59a6baa; commit/push делает тимлид. Для VM нужен уже НОВЫЙ
согласованный полный SHA после ZIP и зелёного CI. Меняются API/web/renderer:
штатный coherent rollout трёх образов, без DDL/миграций/новых ENV/секретов.

В одном операторском терминале выполнять **по одному блоку с проверкой
результата** из `regular_release/08_december_2026.md`, разделы4–17. Полные
bash-команды этого регламента остаются действующими; base-only Compose up/build
или отдельный web restart для этой поставки не использовать.

Начальный блок (заменить только SHA нового согласованного коммита):

```bash
cd /opt/cisstat/CISStat-TS-Analysis &&
export CISSTAT_REPO="$PWD" &&
export RELEASE_SOURCE_REVISION='REPLACE_WITH_APPROVED_FULL_40_CHAR_SHA' &&
export PGV13_STACK_PROJECT='cisstat-stack' &&
export PGV13_RENDERER_PROJECT='deployment' &&
[[ "$RELEASE_SOURCE_REVISION" =~ ^[0-9a-f]{40}$ ]]
```

Далее строго: функции `pgv13_release`/`candidate_compose` → clean checkout /
ff-only sync / exact SHA → новый bundle+build → pins → capture реального
ordered baseline → prepare-ipc → A/B → candidate-first → SIGKILL **только
candidate** → recreate/candidate-recreated → check → read-only drain → stop
publishers → apply --quiesced → live API→UDS→renderer → HTTP200 → UI приёмка.
При active jobs или blocked не применять релиз. Не читать/печатать `.env`.
Исторические uncertain и финансовые holds сохранить; reset/requeue/refund нет.

После штатного apply, отдельным блоком:

```bash
python3 scripts/pgv13uds/verify_vm.py \
  --renderer-project "$PGV13_RENDERER_PROJECT" \
  --api-project "$PGV13_STACK_PROJECT" \
  --sandbox-report "$PGV13_BUNDLE/ab.json" \
  --out "$PGV13_BUNDLE/live.json"
```

Затем отдельно:

```bash
curl -fsS --connect-timeout 5 --max-time 20 \
  -o /dev/null -w 'web HTTP %{http_code}\n' https://datasetup.ru/ &&
curl -fsS --connect-timeout 5 --max-time 20 \
  -o /dev/null -w 'api HTTP %{http_code}\n' https://api.datasetup.ru/health
```

## Приёмка изменения

Ctrl+F5, новый запуск: дата подтверждена, target и несколько X, достаточно
наблюдений для научных методов. Неприменимость остаётся честным состоянием.
Полный знаменатель — `docs/eda-tabs/scene-map.md`:10 остановок/43 вкладки.

1. Каждая вкладка → Скачать PNG → новый job ready в «Документах исследования /
   Визуализации» → скачать. Заголовок, источник/признак/единицы/параметры,
   N/период и фактическое изображение соответствуют активной вкладке.
2. Описательная: отдельно таблица, histogram, KDE, scatter. Переключить target
   пока грузится distribution: экспорт disabled до нового ответа; старый
   ответ не должен подменить новый. Проверить загрузку/upload PNG регрессией.
3. Распределение: histogram И normal_expected_count, density И normal,
   Q–Q точки И reference, ступенчатая ECDF И normal CDF; tests — таблица.
4. ACF/PACF: столбцы И обе доверительные границы с фактическим alpha. Таблица
   относится к сохранённым лагам. Стационарность: μ/σ/p-values/полные тесты.
5. Сезонность: FFT/periodogram/phase (обе границы)/кандидаты. Structural:
   regimes/CUSUM expanded и collapse; sensitivity может быть честно пустой.
6. IH: рейтинг/4 метрики/синергия/условная карта/таблица. Проверить числа,
   N строк, NA-бины, отрицательные значения, baseline/FDR. В feature matrix
   переключить Pearson/Spearman после queued; отдельный PNG каждого метода.
   VIF∞ ограничен только для рисунка, подписан ∞; NA не подменяется нулём.
7. Folds: все train/gap/test интервалы и размеры; model matrix — все модели,
   критерии/значки/легенда, семейства, shortlist и детали. Проверить page-set,
   повтор заголовков, отсутствие обрезанных строк и микро-SVG на A4.
8. Переключение любой вкладки после queued снова включает действие. Повтор
   одного и того же входа идемпотентен; старые готовые документы прежние.
   Проверить46 вкладок Предобработки и базовые upload PNG регрессией.

Локальный compiled SSR не доказывает native PNG. Сохранить SHA/tree, bundle,
три image IDs, проекты/volumes, A/B/candidate/recreate/live/HTTP/UI43 в
`worklog/worklog15.md`. При ошибке сохранить новый job ID/error_code; старые
jobs не менять. Откат — aware rollback раздела19 с тем же bundle.
