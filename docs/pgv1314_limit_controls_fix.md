# PGV13/14: валидные frozen-входы отрицательных page-budget controls

06.12.2026, база `9a7bc4f1926028fdf50dad059651a114accc4cbc`.
Host-only исправление сертификационного harness. API/web/renderer, validators,
лимиты, sandbox, UDS, DB и научные вычисления не изменяются.

## Доказанный отказ

На VM apply/live/public health успешно завершены для bundle
`/opt/cisstat/releases/pgv13-9a7bc4f-20261206T121018Z`.
Первый live FAIL сохранён; повторная полная live UDS приёмка успешна.
Выбранный `live-repeat.json` SHA256
`54de67e72bfd8aab6fb8c042e438b277073ab35693c837d52844c845f7d029ea`.
Freeze inputs: `cert-inputs-live-repeat`, исходный bundle неизменен.
Tesseract5.3.4 rus/eng controls3/3 и полный local PASS.

`pgv1314-native/report.json`: все11 P01/P02 job/download/PNG/OCR cases
automated_passed=true, failed_cases=[], cleanup PASS. Затем дополнительный
`run_budgets` завершился `Native page limit control failed`; bindings и полный
сертификат не выданы. Успех document-подэтапа не объявляется успехом всего акта.

Pure diagnostic на действующем compiled renderer validator:
original v2:1/1 секция,0 violations; page_cap:21 renderer sections/1 frozen
section,22 invalid_payload violations (coverage + spec); oversized_atom
входную валидацию проходит. Таким образом 422 возникает до page budget.
Первая диагностическая команда ошибочно требовала64 символа container ID;
исправленная поддерживает сокращённый Docker ID. Python apport traceback
относится к этому assert, не к работе renderer.

## Исправление и оракулы

`extra_client.build_control_payload` создаёт новый synthetic frozen snapshot
штатным чистым `build_passport_print_snapshot`, затем штатный renderer payload
через `build_render_payload`. Page cap:21 полная запись, уникальные section IDs,
одинаковые snapshot coverage/spec/record в обоих представлениях. Oversized:
одна запись с длинным неделимым текстом одновременно в snapshot и renderer
section. Исходный сохранённый input не изменяется, версия wire/layout и
идентичность нового synthetic snapshot формируются product builders pinned API.
Это дополнительные transport controls, не сохранение научных данных/заданий.

Второе найденное расхождение: старый oversized control менял только renderer
record; после JSON-границы snapshot record оставался прежним. Локальные Python
алиасы могли скрыть этот дефект. Новая регрессия сначала выполняет настоящий
JSON roundtrip и проверяет одинаковый frozen record.

Условия PASS прежние и проверяются раздельно для обоих controls:
HTTP413; exact `export_too_large` / `render_content_overflow`;
body retryable=false; header X-Render-Retryable=false; PNG/ZIP вместо отказа
запрещены. Проверяется размер реально отправляемого UTF-8 body <8MiB.
20-page/atom лимиты и runtime validators не ослаблены. Нет downgrade в v1,
переписывания PNG/ожиданий, skips, retries или новых научных запусков.

При nonzero child exit отдельный immutable `page-budgets-failure.json`
сохраняет только passed=false/phase/exit code, finite control name и allowlisted
exception class. Произвольные detail/stdout/stderr не сохраняются и не печатаются.
`CURRENT_CASE` связывает отказ с конкретным control; cleanup остаётся в finally.

Tests: фактические Python builders -> фактический compiled validator, исходный
input неизменен; coverage/spec/wire mutants по-прежнему отвергаются. HTTP-double
проверяет независимые wrong-status/code/retryability/header/output mutants для
каждого control. Это local contracts, не proof реальных HTTP413/Chromium на VM.
Новый module включён в SELECTION полного pgv1314cert/default local gate и точный
pytest catalog; existing cases не удалены. AUTH00 учитывает reviewed source.

## Поставка и продолжение

Распаковать ZIP в checkout базы9a7bc4f, проверить diff; stage по
`scripts/pgv1314cert/limits_fix/files.txt`, выполнить обычные gates.
Commit/push выполняет тимлид, затем чистый pull VM. Docker images остаются
9a7bc4f, если штатный image-equivalence guard подтвердил host-only descendant.
Новый build/capture/A-B/recreate/apply не нужен; candidate сохраняем работающим.

Старые local/native/failed/bindings/review не переписывать. Изменение helper/test
fingerprints требует нового полного local и нового native в новых каталогах.
Используем тот же `cert-inputs-live-repeat`. После pull — по одной команде,
с остановкой на любом FAIL. Первый следующий шаг:

```bash
env -u CISSTAT_WORKER_KEY -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
  NEXT_TELEMETRY_DISABLED=1 \
  PATH="/opt/cisstat/toolchains/node-v22.23.5-linux-x64/bin:$PATH" \
  /opt/cisstat/venvs/pgv1314cert/bin/python scripts/pgv1314cert/verify.py local \
  --out /opt/cisstat/releases/pgv13-9a7bc4f-20261206T121018Z/pgv1314-local-limit-fix
```

Только после local PASS:

```bash
env -u CISSTAT_WORKER_KEY -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
  /opt/cisstat/venvs/pgv1314cert/bin/python scripts/pgv1314cert/verify.py run \
  --bundle /opt/cisstat/releases/pgv13-9a7bc4f-20261206T121018Z/cert-inputs-live-repeat \
  --local /opt/cisstat/releases/pgv13-9a7bc4f-20261206T121018Z/pgv1314-local-limit-fix/summary.json \
  --postgres-image "$(docker inspect --format '{{.Image}}' cisstat-stack-postgres-1)" \
  --tesseract /usr/bin/tesseract \
  --out /opt/cisstat/releases/pgv13-9a7bc4f-20261206T121018Z/pgv1314-native-limit-fix
```

Ожидаем полный native включая реальные оба HTTP413 и bindings. При FAIL
сохраняем новые artifacts; новый диагностический файл не является PASS.
Затем human review каждой страницы по пяти критериям и штатный `issue` из
`docs/pgv1314_final_certification.md`. До этого PGV-13/14 не сертифицированы;
PGV15/16 и общий PGV-CERT этим актом не охватываются.
