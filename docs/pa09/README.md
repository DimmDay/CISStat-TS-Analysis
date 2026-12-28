# PA-09 — удаление исследований и обновление кабинета

База production/CI: 09712b7080e2599ac6aab159171323b0042558fd.
ZIP содержит только файлы этого исправления поверх установленной PA-08+CIFIX.

## Причина и результат

По диагностике оператора сервер уже не возвращал одно из видимых в браузере
исследований. Другое имело render/uncertain и обоснованно получало 409.
Число 20 совпало с размером страницы; отдельного лимита удаления нет.

Воспроизведены три UI-ошибки RED-тестами: обновление ресурсов/remount при
возврате фокуса или эквивалентном auth/me уничтожало подтверждение, теряло
завершение DELETE и перечитывание списка; после отказа диалог закрывался,
а причина оказывалась в отдельном feedback длинной таблицы.

Исправлено:
- В пределах того же Account/tenant/SID/version таблица и команда сохраняются
  при background refresh. Реальная смена контекста и ошибка доступа снимают
  прежние данные по прежним fail-closed правилам.
- После успешного DELETE список перечитывается, даже если в это время
  обновлялся overview. Новая копия auth/me с теми же полями не сбрасывает список.
- Удаление не делает предварительные UI-запросы рабочего датасета.
- DELETE оставляет подтверждение открытым до успеха; 409/403/unknown видны
  внутри диалога. Unknown запрещает повтор до проверки состояния.
  Старое сообщение об успехе снимается перед новой командой.

## Важная граница

Серверные AUTH11/CSRF/Account/tenant/owner-or-author и worker guards не менялись.
Исследование с queued/running/uncertain остаётся защищённым. Это исправление
не отменяет render/uncertain, не сбрасывает удержания и не возвращает CU.
Для такой записи нужен отдельный штатный recovery задания; повтор DELETE
не является recovery. Теперь пользователь видит отказ в открытом диалоге.

Новых API/DTO/SQL/ENV/зависимостей нет. API 298 / bindings 302 / entries 694.
Изменены UI-компоненты AdminResearchScreen/PersonalAccountRuns, их тесты,
добавлен native regression и browser runner; AUTH00 обновлён по источникам.
Полный список: scripts/pa09/files.txt; checksums: PA09-MANIFEST.json.

## Установка на локальной машине

Распаковать ZIP в корень репозитория и дополнить worklog16 без замены текста:

```powershell
python scripts/pa09/append_worklog.py
python scripts/local_gates.py --only auth19,auth06,admin-resources,pgv-png-overflow --skip-install
npm run build:all
```

Jest включает регрессии автоматически. Сохраняется полный обычный локальный
регламент local_gates/CI. После review явно подготовить INDEX:

```powershell
git diff --stat
git add --pathspec-from-file=scripts/pa09/files.txt
python scripts/local_gates.py --only auth00 --skip-install --staging-manifest scripts/pa09/files.txt
```

После ручного commit использовать --auth00-target head. Commit/push выполняет
тимлид. Не регенерировать карты ради PASS; проверять источник и staging.

Дополнительно на disposable Linux: python scripts/pa09/run_postgres.py
(dev-only pgserver, 1 обязательный ADMIN/MFA/CSRF сценарий 23→20→0).
Native auth19 CI16/18 автоматически подхватывает test_auth19_pa09_delete.py.
После обеих builds: CISSTAT_TEST_CHROMIUM_PATH на локальный Chromium и
node scripts/pa09/verify_ui.cjs (синтетические ответы, не production).

## Доказательства и VM

design.md — причины/риски; validation.md и scripts/pa09/protocols/ — проверки.
Полный operator-owned worklog16 в ZIP не включён, append-only helper
сохраняет его байты и не дублирует запись.

Для VM нужен новый web image. Только после зелёного CI — штатный coherent
API/web/renderer релиз по vm-release.md с новым SHA и новым bundle.
Старые production/candidate volumes и удержания не очищать этим исправлением.
Агент не выполнял commit/push, деплой и recovery production jobs.
