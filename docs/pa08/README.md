# PA-08 — исследования администратора

База: ca0c4c790151f8715ec39af03272108f5d505083.
ZIP содержит только новые/изменённые файлы этой задачи, относительно этой базы.
Реализация общая для standalone и embedded.

## Что изменилось

- /admin: шесть карточек, на desktop 2×3; на узком экране один столбец.
  Прежние четыре карточки сохранены. Добавлены «Исследования админа» и
  «Аккаунт и команда» (существующий менеджер /account).
- /admin/research: ресурсы/резервы/возможности, «Сроки доступа и сессии»,
  «Исследования аккаунта». Источник — текущий выбранный Account.
- Общие компоненты внешнего кабинета дают фильтр, страницы, историю,
  продолжение, workspace save/restore, raw restore и удаление PA-07
  с теми же подтверждениями и серверными ограничениями.
- Добавлены новое исследование, ручное обновление, повтор при ошибке,
  переходы к аккаунту, администрированию и входу/безопасности.
- При смене Account/сессии старые ответы отбрасываются; ошибка обновления
  снимает прежние данные. Сетевого polling таймером нет.

## Карта и границы

Новых API, DTO, SQL, ENV и зависимостей нет. Ровно две UI-page записи в AUTH00.
298 API / 302 registry bindings / 694 inventory entries. Старые entries
сохранены без изменений. ARP08 entries pin обновлён на проверенный additive delta;
его SQL/wire части неизменны. Closed route gates перечисляют два новых page ID
явно и продолжают отклонять неизвестные изменения.

Раздел не является глобальным списком запусков платформы: для этого существует
/admin/progress. Read/commands требуют прежний named ADMIN/MFA и текущие
Account/tenant/ownership/capabilities. Удаление логическое, без возврата квот/CU.

Проектирование: design.md. Результаты и ограничения проверок: validation.md.
Точный список файлов — scripts/pa08/files.txt, SHA256 — PA08-MANIFEST.json.

## Установка на локальной машине

1. Убедиться, что локальная база соответствует указанному SHA, просмотреть
   свои незакоммиченные изменения; сохранить их обычным способом.
2. Распаковать ZIP в корень репозитория.
3. Дополнить действующий worklog16 без замены прежнего содержимого:

```powershell
python scripts/pa08/append_worklog.py
```

Helper сохраняет исходный префикс побайтно (включая BOM/CRLF), не дублирует запись,
отказывается создавать отсутствующий журнал или менять не-UTF-8 файл.
Сам полный операторский worklog16 в ZIP не включён.

4. Проверить Node22/Python3.12 и выполнить проверки:

```powershell
node --version
python scripts/local_gates.py --only auth19,admin-resources,pgv-png-overflow,auth06,auth07,personal-account --skip-install
npm run build:all
```

Полный обычный local_gates/CI по регламенту сохраняется.
Дополнительный Linux native runner с необязательным pgserver:
`python scripts/pa08/run_postgres.py`; он всегда создаёт свежий loopback PG,
не принимает production DSN. Те же тесты автоматически входят в существующий
auth19-postgres CI16/18. Native проверки не считать пройденными без их запуска.

Браузерный runner после обеих builds: задать CISSTAT_TEST_CHROMIUM_PATH на
локальный Chromium и выполнить `node scripts/pa08/verify_ui.cjs`.
Только синтетические first-party ответы; не подключает production и не входит
в native доказательство AuthN/SQL.

5. После review явно подготовить INDEX и проверить AUTH00:

```powershell
git diff --stat
git add --pathspec-from-file=scripts/pa08/files.txt
python scripts/local_gates.py --only auth00 --skip-install --staging-manifest scripts/pa08/files.txt
```

Не регенерировать карты автоматически ради PASS. При drift проверить названный
источник/путь распаковки и полноту ручного staging. После commit AUTH00 проверяют
с `--auth00-target head`. Commit/push выполняет тимлид.

## VM

Нужен новый web image. По действующему регламенту применяется согласованный
API/web/renderer bundle, сохраняющий UDS, hardening, quotas и compatibility guards.
Полные bash-блоки: vm-release.md. Сначала зелёный CI для точного нового SHA,
затем pull на VM, build/capture/candidate/check, drain/stop/apply и live проверки.
Нового DDL в PA-08 нет; предусмотренная runbook идемпотентная проверка
существующей PA-07 schema0041 сохраняется для согласованности релиза.
Самостоятельный base-only compose recreate не заменяет штатный pipeline.

Агент не выполнял commit/push, VM-действия и не читал секреты.
