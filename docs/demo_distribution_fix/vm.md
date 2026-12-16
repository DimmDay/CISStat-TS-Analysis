# VM: первичный рендер «Распределения» на demo_finance_ohlcv — 16.12.2026

Пакет накладывается на 16d8078cb7ba16ae7fe75a1c18d93504366646e3 (DEMO-UNITS);
commit/push делает тимлид. Для VM нужен уже НОВЫЙ согласованный полный SHA
после ZIP и зелёного CI.

Меняется содержимое ТОЛЬКО **web** (packages/ui/components/TsAnalysisUpload.tsx).
**API источниками задачи не затронут** (ни кода, ни данных) — образ API можно
не пересобирать; print-renderer также не затронут. Если регламент требует
coherent тройки — API/renderer соберутся без изменений содержимого (тот же код).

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

1. Карточка «Котировки инструмента (OHLCV)»: ПЕРВИЧНАЯ загрузка → остановка
   «Распределение» строит три графика (точечный/гистограмма/KDE) по признаку
   `open` сразу, заголовок «Распределение признака «open»» (не «—»),
   subtitle «единицы: усл. ден. ед.», секции не «Нет данных», блок
   «Тип распределения» и метрики заполнены (регрессия тимлида устранена).
2. Пометка под селектором честно называет ОБЕ остановки: «её ряд и
   распределение показаны на остановках „График“ и „Распределение“».
3. Явный выбор в селекторе (например `close`) фиксирует признак и
   переключает распределение (запрос column=close, заголовок обновился);
   пометка рекомендации исчезает; для `volume` единицы — «шт.».
4. Экспорт PNG триптиха распределения при незафиксированном признаке:
   disabled до привязки ответа (прежний гейт), после — работает и несёт
   показанное распределение (selection selected_column=open).
5. Регрессии авто-фиксации: forecast_monitor/retail/energy — распределение
   по-прежнему по зафиксированной единственной числовой; «График»
   (исправление 16d8078) работает; паспорт/EDA без изменений; AUTH-00
   counts/entries прежние (API 293 / entries 687).
