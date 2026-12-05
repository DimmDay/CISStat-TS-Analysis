# PGV13/14: OCR научного листа, версия 2

04.12.2026, база main@7649beca65147ccd7457c51e0bf75b45fdb224c5.
Host-only исправление приёмки: API/web/renderer, печатные компоненты,
научные данные/формулы, SQL, HTTP/UDS и hardening не меняются.

## Доказанный отказ

VM report SHA-256:
`6aff7d6a881938d7c7d86a08dcd1e696d2644e66819a8bf6e6094145d7d2aaaa`.
Страницы четырёх failed cases скачаны и прошли PNG/per-page проверки.
Итоговый OCR не нашёл 37 в figure-landscape, заголовок в a4-landscape,
прежний баннер/коды в missing/corrupt. Unscaled PNG crops показывают правильные
37 и «Паспорт свойств ряда». PSM6 читал 3/7 и «своиств». Read-only VM probe:
PSM3 не устраняет 3/7, PSM11 распознаёт оба значения на обеих первых страницах.
Это не приёмка всего корпуса.

Научный `PrintPassportPage(scienceMode=true)` уже печатает «Содержимое
сохранённого паспорта недоступно. Значения не подменены текущими данными;
точная причина сохранена в метаданных документа». Прежние ожидаемые баннер
и machine codes относятся к старому представлению. По
`upgrade_science_visual.md` внутренние reason codes остаются в metadata.

## Оракулы и границы

`pgv13.pixel_bands_bilingual/2` сохраняет неперекрывающиеся pixel bands.
Масштаб выбирается по пикселям каждого band до всякого увеличения:
layout bands распознаются в родном разрешении (1x, Lanczos-увеличение не
применяется); для ink height <=32 исходных px сохраняется лестница
Lanczos3x/2x/1x под 24MP cap — мелким footer-цифрам и одиночным глифам
увеличение необходимо для сегментации. Для layout bands — PSM11; для
коротких — PSM6. Высота измеряется до масштабирования, выбор одинаков
для rus+eng/eng и не зависит от expected text, профиля или результата
проверки; политика масштаба записывается в evidence рядом с psm_policy.
Доказательство (VM, 05.12.2026, tesseract 5.3.4, read-only сухой прогон
на сохранённых PNG native-2): при едином ряде (1,) — 25/25 страниц,
11/11 кейсов, Вейвлет+37+БЕРЁЗА-counts и все per-page needles сохранены;
при (3,2,1)/(2,1) плотные layout bands теряли «Вейвлет» (3x) либо
«БЕРЁЗА» (2x на band 635–1299); мелкий 10px footer-контроль «Страница»
не распознаётся при 1x и проходит при short-band 3x.
PSM11 терял отдельную мелкую цифру 7 в существующем synthetic control;
режим коротких полос сохраняет этот независимый контроль. На band/language
ровно один вызов: retries, fuzzy spelling, whitelist и объединения альтернатив
нет. Версия, политика, ink heights, масштаб и выбранные PSM записываются
в evidence.

Exact number tokens/фразы, confidence>=20 и БЕРЁЗА counts сохранены.
«3/7» не принимается как 37, «своиств» не превращается в «свойств».
Языки по-прежнему разделены; HTML/SSR не заменяют распознавание пикселей.
Для missing/corrupt PNG обязан содержать фактическое объяснение, запрет подмены
текущими данными и указание на причину в metadata. Все группы, число37 и
БЕРЁЗА:1 сохранены. Новый независимый metadata oracle требует ровно present+gap,
science_sheet/1, null passport у gap, точный status/reason deliberate fixture:

* `missing_artifact` / `missing_snapshot_record`;
* `corrupt` / `content_key_mismatch: Байты объекта расходятся с content-key -- чтение отклонено (T8, целостность)`.

Metadata.source_payload равен frozen payload; ZIP metadata/JSON sidecar и все
hashes проверяются прежним валидатором. При `issue` через saved-case validator
причина проверяется заново даже при согласованной подмене payload/metadata
hashes. Ожидаемая причина не берётся из самого report. 11 native cases/fixtures
не исключены и не изменены. PNG crops с provenance — regression fixtures,
не замена полноэкранной VM-приёмки.

## Продолжение на VM

Локально распаковать ZIP той же базы, проверить diff, stage по
`scripts/pgv1314cert/ocr_v2/files.txt`, выполнить gates; commit/push делает
тимлид. На VM — `git pull --ff-only` чистого checkout. Runtime bytes должны
оставаться эквивалентны image revision7649bec; посторонний runtime diff требует
новых images. Для этого набора build/capture/prepare-ipc/A-B/apply и перезапуски
не нужны. Candidate оставляем running/healthy; identity проверит runner.

Сохраняем inputs
`/opt/cisstat/releases/pgv13-7649bec-20261204T135349Z/cert-inputs-ab-repeat`:
там выбран hash-bound успешный ab-repeat. Оригинальные failed ab.json, первая
приёмка, старые local/review не переписываются и не превращаются в PASS.

Сначала explicit OCR controls на VM (rus/eng обязательны):

```bash
/opt/cisstat/venvs/pgv1314cert/bin/python -m unittest scripts.pgv13accept.test_ocr -v
```

При PASS — свежий полный local (local-2 имеет старые fingerprints):

```bash
env -u CISSTAT_WORKER_KEY -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
  NEXT_TELEMETRY_DISABLED=1 \
  PATH="/opt/cisstat/toolchains/node-v22.23.5-linux-x64/bin:$PATH" \
  /opt/cisstat/venvs/pgv1314cert/bin/python scripts/pgv1314cert/verify.py local \
  --out /opt/cisstat/releases/pgv13-7649bec-20261204T135349Z/pgv1314-local-3
```

При PASS — новый полный native, не переоценка прежнего FAIL:

```bash
env -u CISSTAT_WORKER_KEY -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY \
  NEXT_TELEMETRY_DISABLED=1 \
  PATH="/opt/cisstat/toolchains/node-v22.23.5-linux-x64/bin:$PATH" \
  /opt/cisstat/venvs/pgv1314cert/bin/python scripts/pgv1314cert/verify.py run \
  --bundle /opt/cisstat/releases/pgv13-7649bec-20261204T135349Z/cert-inputs-ab-repeat \
  --local /opt/cisstat/releases/pgv13-7649bec-20261204T135349Z/pgv1314-local-3/summary.json \
  --postgres-image sha256:5db6dac2ef5dcff512f4f00a009c3c332b9f2f28f24277175bf3e4a3d02ef83a \
  --tesseract /usr/bin/tesseract \
  --out /opt/cisstat/releases/pgv13-7649bec-20261204T135349Z/pgv1314-native-2
```

Затем только при automated PASS: review каждой страницы, все пять критериев
с PNG/report hashes, затем штатный `issue` по
`docs/pgv1314_final_certification.md` с новыми local/report/review. Нельзя
автоматически проставлять review=true или переносить старый review.
Поставка сама не выдаёт PGV-13/14 либо общий PGV-CERT: полный акт на VM впереди.
