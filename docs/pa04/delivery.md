# PA-04 — MULTI и demo projection

База поставки: **e8998026f64b2e9df2c27f6ad6388dd364b739ee**. Только новые/
изменённые файлы PA04, пути от корня checkout. Старые незавершённые работы
в других worktree сохранены; новый commit/push агентом не выполнялись.

## Что реализовано

- MULTI использует ту же авторитетную таблицу/возможности/часы, что MONO.
  Показаны общие ресурсы Account и места; личный бюджет участнику не создаётся.
- Existing team controls доступны отдельно: приглашения, заявки/отмена мест,
  передача OWNER, удаление/выход, смена типа. Reason, expected_version,
  idempotency, shared-access ack и требования свежего входа/MFA сохранены.
  Actions-mode читает текущий detail без лишнего account list, проверяет
  auth context и дополнительно сокращает MEMBER view. ADMIN default прежний.
- Коммерческий OWNER MULTI сохраняет sandbox billing/top-up и wallet sources/
  ledger. MEMBER, internal/demo и MONO не получают покупок. Нет второго
  агрегатного wallet balance. Новый режим сохраняет точные micro-CU, unsafe
  числа legacy финансового API честно обозначает недоступными.
- После team/financial action обновляется общий snapshot; controls остаются
  смонтированы и одноразовый код приглашения/quote не теряется при обновлении
  ресурсов. При смене auth context кэши/формы штатно сбрасываются.
- Во вкладке demo две карточки. Сохранённая личная проба использует тот же
  Account/budget; новый период помечает прежний trial историческим. Кампания
  показывает только собственный grant, окно кампании, ресурсы, возможности,
  реальные сроки и нижнюю границу cleanup, без обещания точного удаления.
- Только явные confirmed prepare/enter/resume/leave. Исход команды при сетевой
  неопределённости не повторяется автоматически. Успех возвращает /account#demo
  полной загрузкой документа; старый analysis pointer очищается прежним API.
- Один overview reader на context, coalesced focus/manual/action refresh;
  polling не добавлен. DemoLimits получает тот же snapshot и не монтирует
  свой legacy цикл. `/demo` и его меню/default flows остаются прежними.
- Обнаруженные на реальных данных read/UI-дефекты исправлены: finite trial
  budget при plan ceiling=None; canonical string bytes; per-file/per-dataset
  ceiling вместо вычитания. Ресурсные policy/counters/DDL не менялись.

PA05 (история и resume/restore исследований) остаётся отдельной задачей.

## Маршруты и контракт

Новых HTTP/Next paths и операций нет: actual API **295**, inventory **689**.
Entries совпадают с базой; proxy allowlist/admission/registry, ADMIN wire и
ARP08 entries pin прежние. Existing GET `/v1/personal-account/overview` имеет
явно reviewed additive optional `demo` в overview/1; AUTH01 generated TS/
OpenAPI обновлены. Блок включает только текущий Account trial или собственный
campaign/grant/retention, без aliases/credentials/email/других участников.
Источник — та же READ ONLY REPEATABLE READ no-touch транзакция.

См. `route-review.json`, `design.md`, `scripts/pa04/verification.json`.

## Локальная приёмка тимлида

Проверить текущий SHA/чистоту checkout, распаковать ZIP с сохранением путей,
сверить diff и SHA-256 по manifest. При иной базе сначала проверить совместимость;
не скрывать локальные изменения через reset/clean.

```bash
git diff --check &&
git add --pathspec-from-file=scripts/pa04/files.txt &&
python scripts/local_gates.py --skip-install
```

Зависимости устанавливаются штатным npm ci с dev/workspaces и Python requirements
гейтов. Native запускать только на disposable PostgreSQL (не production):

```bash
python scripts/local_gates.py --only auth19-postgres --with-auth19-postgres --skip-install
npm run build:all
npm run build --workspace=@cisstat/print-renderer
```

`CISSTAT_AUTH_TEST_DSN` должен указывать на disposable БД. Existing AUTH19 CI
включает PA04 через test_auth19*.py; пропуски не считаются PASS. Dev helper
`python scripts/pa04/run_local_postgres.py` сам создаёт свежий loopback cluster
(требует dev-only pgserver). Browser: `CISSTAT_TEST_CHROMIUM_PATH` и
`node scripts/pa04/verify_ui.cjs` после обеих сборок; runner сам запускает
loopback Next servers и использует синтетические first-party ответы.

Полный список поставки — `scripts/pa04/files.txt`, hashes —
`docs/pa04/PA-04-MANIFEST.json`. После review/full gates — commit/push тимлидом,
обязательные CI нового SHA, затем pull/release на VM.

## VM

Нужны новые API/web образы. По регламенту выпускаются coherent API/web/renderer
из одного clean committed tree. Команды подготовки — `vm.md`; capture,
prepare-ipc, A/B, drain, apply/acceptance и rollback — все обязательные блоки
актуального `regular_release/08_december_2026.md`. База e899802 не является
новым release SHA. Новых миграций/переменных/выдач ресурсов эта поставка
не требует. Секреты/.env не читать и не выводить. VM acceptance не заявляется.
