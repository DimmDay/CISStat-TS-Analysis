# Renderer ForecastChart COPY — поставка

База: 38ccc62b067737433ffa9af35ddbf8816f2d4976.
ZIP содержит только файлы текущего исправления, полный состав —
scripts/renderer_forecast_copy/files.txt. Распаковать в чистую локальную копию
этой базы, выполнить review, явный staging, полный local_gates и commit/push
тимлида; затем дождаться обязательного CI именно нового SHA.

Runtime-правка: ровно одна строка COPY в apps/print-renderer/build/Dockerfile.
Научный код ForecastChart, print wire и native oracle не меняются.
Новый unit в tests/unit/test_forecast_print.py уже запускается существующим
svis-modeling на Linux/Windows; local_gates/workflow не меняются.
AUTH00 entries прежние, обновлены только два reviewed fingerprints.

Проверка compiler inputs: функция materialize_renderer_compiler() из unit
модуля воспроизводит compiler-stage COPY в отдельной временной директории;
зависимости предоставляются отдельно. На исходном наборе один TS2307, после
COPY tsc5.9.3 exit0 и require скомпилированного rendererCore PASS. Это
host-проверка состава/компиляции, не docker build и не native PNG сертификат.
Первоначальные логи missing playwright-core сохранены как env setup evidence;
после установки существующей зависимости1.57.0 выполнены чистые RED/GREEN.

После review/staging:

```bash
python scripts/local_gates.py --skip-install
```

Штатный Docker image build здесь не запускался: engine отсутствует. Web
production builds не повторялись: их Dockerfiles и COPY inputs не изменены.
Полный default gates/CI нового SHA остаются шагами тимлида до выпуска.

## VM

VM checkout38ccc62b оставлен чистым. Существующий неудачный bundle
/opt/cisstat/releases/regular-38ccc62b-20261221T114728Z и build-renderer.log
сохранить. Не продолжать его build/apply и не патчить VM source вручную.

После зелёного CI нового согласованного SHA — штатный coherent релиз
API/web/renderer по regular_release/08_december_2026.md, блоки по одному:
проверка clean SHA -> новый bundle/build -> capture действующего ordered
baseline -> prepare-ipc -> A/B -> candidate -> SIGKILL/recreate -> preflight
-> drain/stop publishers -> apply --quiesced -> live -> HTTP/UI.
Образы берутся из pins нового bundle. Никаких новых DDL/ENV/access/CU;
uncertain/holds, прежние образы/IPC/baseline не сбрасываются.

После подготовки функций и проверки нового SHA в §§4–5 регламента:

```bash
export PGV13_BUNDLE="/opt/cisstat/releases/regular-$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)" &&
test ! -e "$PGV13_BUNDLE" &&
pgv13_release build --bundle "$PGV13_BUNDLE"
```

Команды оператору выдаются по одной после проверки предыдущего вывода.
