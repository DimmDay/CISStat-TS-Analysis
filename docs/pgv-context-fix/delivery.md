# PGV context identity fix — поставка

Пакет накладывается на GitHub commit
`9b3872238d27f4603b0b786e324d43aa6dad8986` (ARP-08). На VM оператор подтвердил
checkout `1d62a1472feae806b03eff016a33b839f62297d6`: это прежний рабочий релиз,
не свидетельство отката ARP-08. Исправляемые runtime/test/native файлы между
этими базами идентичны; ARP-07/08 меняли tests/gates/docs. Пакет сохраняет
актуальные ARP-08 inventory, contract baseline и предыдущий worklog.

Распаковать ZIP в локальный Git checkout на `9b387223`. Все пути —
`scripts/pgv_context_fix/files.txt`; архив содержит только новые/изменённые
файлы текущего исправления и полный журнал. Staging/commit/push выполняет
тимлид. Скрипты пакета не отправляют изменения в GitHub и не меняют VM/БД.

```powershell
git add --pathspec-from-file=scripts/pgv_context_fix/files.txt
python scripts/local_gates.py --only svis-sheet,svis-freeze,svis-dataset-meta,auth00 --skip-install
python scripts/arp08/verify.py --check
```

Полный CI/local_gates по действующему регламенту сохраняется. На базе9b387223
проверены50 completed/success push workflows; это не подтверждает будущий
commit с исправлением. Native проверка требует настоящего Chromium и сборки
renderer. Linux CI `svis_sheet.yml` уже устанавливает Chromium и запускает её:

```bash
python scripts/local_gates.py --only svis-sheet-native --skip-install
```

Для локального opt-in задать `CISSTAT_TEST_CHROMIUM_PATH` на реальный browser
binary по существующему регламенту, не на отсутствующий wrapper. На стороне
агента native HTTP fixtures прошли (demo/constant/retail, после смены
контекста202), но Chromium PNG не выполнен: browser binary отсутствует,
штатный Playwright download получил403. Это BLOCKED, а не skipped/pass.
Отчёт `scripts/pgv_context_fix/delivery.json` также указывает5 прежних failures
дополнительной legacy pytest suite, одинаковых на base и fix; эта suite не
объявляется зелёной. Целевые gates и сборки приведены отдельно в protocols.

## VM после commit/push и зелёного CI нового SHA

Новый код находится в API image: нужен **штатный coherent release
API/web/renderer** по `regular_release/08_december_2026.md`, новый bundle,
build → capture → prepare → sandbox A/B → candidate native → SIGKILL/recreate
→ native → preflight → drain → apply → live native → HTTP/UI. Не применять
частичный `docker compose up` и не переиспользовать bundle от1d62a147.
Новых SQL миграций/переключения ARP runtime/создания источника/нового периода/
начисления9000CU для этого исправления нет. Уже выданный период сохраняется.
Команды оператору выдаются по одной после вывода предыдущей. Первый read-only
шаг, когда новый commit и его CI уже известны:

```bash
cd /opt/cisstat/CISStat-TS-Analysis && git status --short && git rev-parse HEAD
```

Далее в регламенте §4 установить exact новый SHA; §5 clean ff-only pull;
§6 новый release bundle/build. Не подставлять SHA базы9b387223 вместо SHA
исправления и не делать reset/clean при локальных изменениях. Runtime markers,
UDS hardening, source approval, прежние uncertain/worker holds сохраняются.

## Повторная UI-приёмка

1. Войти тем же активным пользовательским аккаунтом. Открыть тот же запуск
   `RUN-0D92378267BB468BA8650B818B0AA752`; исходная контрольная точка остаётся.
2. Обновить страницу, открыть «Распределение», дождаться свежих трёх графиков.
   Скачать PNG, дождаться ready, открыть файл: три графика, один профиль/лист,
   правильные название/признак/единицы, видимые подписи без обрезания.
3. Повторить экспорт того же вида/профиля без изменений: не должен возникать
   дублирующий snapshot/job. Проверить прежние PNG «График» и «Паспорт».
4. Отдельно проверить действительные изменения после показа: stale response
   обязан по-прежнему получать409; обновлённый результат должен экспортироваться.
5. Не повторять выдачу доступа/CU. Сверить post-issue DB count/lot/source и
   прежний расход/резервы/holds по ARP-08 runbook. Пользовательская сводка
   ресурсов и полное восстановление рабочего состояния — отдельные выявленные
   UI gaps; это исправление PNG их не закрывает.

Изменены `apps/api/visual_producers.py`, существующие HTTP tests и native
source fixture; `scripts/local_gates.md` объясняет покрытие существующими
gates. Роуты/методы/guards/public DTO/40 SQL файлов не меняются; AUTH-00
обновляет fingerprints. Результат VM PNG остаётся pending до действий оператора.
