# VM: точечная правка демо-датасетов — 16.12.2026

Пакет накладывается на 1b5d989c1…; commit/push делает тимлид. Для VM нужен
уже НОВЫЙ согласованный полный SHA после ZIP и зелёного CI.

Меняются содержимое **API** (apps/api/data/demo_catalog.json) и **web**
(packages/ui/lib/demoDatasets.ts, TsAnalysisUpload.tsx). Print-renderer
источниками этой задачи не затронут — его образ пересобирать не требуется;
если регламент требует coherent тройки, renderer соберётся без изменений
содержимого (тот же код).

В одном операторском терминале выполнять **по одному блоку с проверкой
результата** из `regular_release/08_december_2026.md`, разделы 4–17. Полные
bash-команды регламента остаются действующими; base-only Compose up/build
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
Новых миграций/ENV/секретов/DDL нет.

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

Ctrl+F5 на datasetup.ru, вкладка «Загрузка» (детали — delivery.md §Приёмка):

1. Карточка «Котировки инструмента (OHLCV)»: остановка «График» строит ряд
   `open` сразу после первичной загрузки (регрессия тимлида устранена);
   пометка рекомендации честная, явный выбор переключает ряд.
2. Единицы: subtitle ряда для `open` — «единицы: усл. ден. ед.»,
   display_name «Цена открытия»; для retail/energy/forecast — `руб.`,
   `МВт·ч`, `усл. ед.`; ось X — «Время (UTC)» без изменений.
3. Экспорт PNG линейного графика при незафиксированном признаке:
   disabled до привязки ответа (прежний гейт), после — работает и несёт
   показанный ряд.
4. «Распределение», декомпозиция, паспорт, EDA — без регрессий; AUTH-00
   counts/entries прежние (API 293 / entries 687).
