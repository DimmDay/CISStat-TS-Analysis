# Приёмка PNG вкладок Предобработки — 15.12.2026

Пакет накладывается на exact main `4ab1d304ebf3f15c57ea9f84265bc2fc37a5cec4`.
Commit/push выполняет тимлид. На VM нужен уже НОВЫЙ согласованный SHA после
накладывания ZIP и зелёного CI, а не SHA исходной базы.

Меняются API, общая UI-библиотека и renderer. Нужен **coherent rollout трёх
образов**. DDL, миграций, новых секретов и ENV нет. Не читать `.env`, не
использовать base-only Compose up/build или отдельный web restart.

В одном операторском терминале выполнять команды **по одному блоку**, с
проверкой результата каждого. Полный регламент и точные bash-команды:
[`regular_release/08_december_2026.md`](../../regular_release/08_december_2026.md),
разделы 4–17. Он входит в базу и не изменён этой поставкой.

Начальный блок (заменить только SHA нового согласованного коммита):

```bash
cd /opt/cisstat/CISStat-TS-Analysis &&
export CISSTAT_REPO="$PWD" &&
export RELEASE_SOURCE_REVISION='REPLACE_WITH_APPROVED_FULL_40_CHAR_SHA' &&
export PGV13_STACK_PROJECT='cisstat-stack' &&
export PGV13_RENDERER_PROJECT='deployment' &&
[[ "$RELEASE_SOURCE_REVISION" =~ ^[0-9a-f]{40}$ ]]
```

Далее последовательно по указанному регламенту: функции `pgv13_release` и
`candidate_compose` → clean checkout / ff-only sync / exact SHA → новый bundle
и build → pins → capture реального baseline (ordered Compose inputs) →
prepare-ipc → A/B sandbox → candidate-first → SIGKILL **только candidate** →
recreate / candidate-recreated → check → read-only drain → stop publishers →
apply --quiesced → live API→UDS→renderer → HTTP200 → функциональная приёмка.
При `active != []` или blocked не применять релиз. Исторические uncertain и
финансовые holds сохранить; reset/requeue/refund не выполнять.

Точная заключительная live-команда, **только после штатного apply**:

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

## Функциональная приёмка именно этой поставки

Ctrl+F5, новый запуск с датой, target без пропусков и минимум одним пригодным X.
Старые уже готовые документы должны открываться прежними байтами. Для старого
экрана без нового frozen source требуется заново открыть представление.

* Все 46 вкладок из [scene-map.md](scene-map.md): PNG → новый job ready → скачать
  из «Документы исследования → Визуализации». Проверить название вкладки,
  исследуемый признак, единицы, метод/параметры, диапазон и счётчики.
* Сглаживание: Ряд → Остаток / ACF → Методы → Спектр → Диагностика, без
  перезагрузки. Каждый PNG соответствует вкладке, кнопка после смены вкладки
  снова доступна. В residual два графика; Методы — столбцы, Диагностика — таблица.
* Стационарность: оба графика ряда и rolling; p-value с α и ACF с границами.
  Спектральный анализ: FFT + периодограмма; Welch PSD + полосы; CWT с бледными
  edge-affected клетками; фазовые границы. Не должно быть пустого микро-SVG.
* Пропуски/выбросы/регулярность: переключать отдельные запросы и параметры,
  во время загрузки PNG недоступен. Поздний ответ другой вкладки не должен
  включать экспорт. Boxplot показывает сохранённые квантили и N.
* Раскрыть Компоненты / CWT → дождаться expanded → свернуть: экспорт всегда
  связан с реально показанным ответом, включая refresh/apply и новую ревизию.
* Проверить NA/неприменимость, реальные нули, отсутствие дат/данных, повтор
  одного экспорта и смену вкладки. Не подставлять нули или свежий latest.
* Нативно проверить страницы/оси/легенды/таблицы и отсутствие overflow на A4.
  Локальный compiled SSR не является подтверждением нативного PNG.

Зафиксировать SHA/tree, bundle, три image IDs, volumes/projects, A/B,
candidate/recreate/live, HTTP и результаты 46 вкладок в `worklog/worklog15.md`.
При отказе — сохранить error_code и новый job ID; не менять historical jobs.
Откат — только aware rollback из раздела 19 регламента, с тем же bundle.
