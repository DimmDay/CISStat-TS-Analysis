# PA-03 — поставка

База ZIP: **8d18ea5d84560fa743f253febbce0ca4bf77f695**. Поставка — overlay
только новых/изменённых файлов PA-03 с сохранением путей от корня репозитория.
Commit/push агентом не выполнялись; исходный checkout с другой работой сохранён.

## Результат и границы

Общий `/account` shell в standalone/embedded: три pill-вкладки с клавиатурой
и hash/history, гостевая оболочка, legacy ADMIN branch. Личный MONO показывает
авторитетную таблицу с пятью колонками, состояния ресурса, точные micro-CU,
резервы/ограничители, возможности и сроки по серверному времени. Нет polling
для часов или ресурса. Legacy DemoLimits в пользовательском кабинете отключён;
на `/demo`, других страницах и для ADMIN его прежнее поведение сохранено.

Выбор другого Account — явное подтверждение и один POST, refresh AUTH,
полная загрузка `/account#<tab>` с очисткой кэшей аналитического интерфейса.
Existing select уже удаляет analysis pointer cookie через `_clear`, научные
данные не удаляются. Неопределённый исход POST не повторяется автоматически.
Account другого типа не показывается под неверным заголовком. Выбор другого
Account того же типа доступен в раскрываемом списке. Действия принятия
приглашений, MONO→MULTI с причиной/ack и прежние team/billing controls
переиспользованы через `AccountScreen presentation="actions"`.

Credential-less email/OIDC select исправлен через существующий issuance seam;
сохраняются family, absolute deadline, auth_time, MFA, epoch и scope fences.
Новые login-механизмы, HTTP/Next paths и DTO не добавлены. `route-review.json`
содержит фактический review: 295 API / 689 entries, added/removed пусты,
entries идентичны базе. Политики и fingerprint map AUTH00 обновлены;
OpenAPI/generated TS/proxy allowlist и ARP08 entries pin не менялись.

Это завершение PA-03, а не PA-04/05/06: отдельные MULTI/demo projections,
две demo-карточки, список сохранённых исследований и resume/restore UI ещё
относятся к следующим этапам спецификации. Старые рабочие команды доступны.

## Применение на локальной машине тимлида

1. Проверить `git status --short` и текущий SHA. ZIP рассчитан на указанную
   базу; при иной базе сначала проверить совместимость, не делать reset/clean.
2. Распаковать ZIP в корень checkout, сохранив пути. Сверить manifest и diff.
3. Установить зависимости проекта штатным способом (`npm ci --include=dev
   --workspaces --include-workspace-root` и Python requirements гейтов).
4. Подготовить INDEX и выполнить полные local gates:

```bash
git diff --check &&
git add --pathspec-from-file=scripts/pa03/files.txt &&
python scripts/local_gates.py --skip-install
```

Native `auth19-postgres` запускается только с **disposable** PostgreSQL DSN
в `CISSTAT_AUTH_TEST_DSN` (не production) после установки положенных requirements:

```bash
python scripts/local_gates.py --only auth19-postgres --with-auth19-postgres --skip-install
npm run build:all
npm run build --workspace=@cisstat/print-renderer
```

Строгий AUTH19 runner включает PA03, PA00, PA01 и PA02; пропуски не считаются
PASS. Dev helper `python scripts/pa03/run_local_postgres.py` сам создаёт свежий
loopback PostgreSQL, требует дополнительный dev-only пакет pgserver.
Для реального browser UI: обе Next сборки, установленный Chromium и
`CISSTAT_TEST_CHROMIUM_PATH`; `node scripts/pa03/verify_ui.cjs` сам запускает
loopback Next servers. В browser runner используются синтетические first-party
ответы; native suite отдельно проверяет настоящую SQL authority.

После review/full gates — commit/push тимлидом, обязательные CI нового SHA,
затем VM. ZIP не содержит ресурсов/fixtures для provisioning production.

## VM

Изменены API и UI; нужен coherent релиз API/web/renderer из одного clean
committed tree. Команды подготовки — `vm.md`; дальнейшие обязательные шаги
capture, prepare-ipc, A/B, activation и acceptance — по действующему
`regular_release/08_december_2026.md`, без сокращённого compose up.
Базовый SHA ZIP нельзя использовать как новый release SHA.

Результаты проверок: `scripts/pa03/verification.json` и `protocols/`.
Список всех путей: `scripts/pa03/files.txt`; hashes: `docs/pa03/PA-03-MANIFEST.json`.
