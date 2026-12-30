# PA-13 CIFIX — фикстура pgv-png-overflow

Применять **поверх уже распакованного PA-13** на базе 0d11c68af581b61f3b543f0ec99761a3e9762845. Не заменяет исходный PA-13 ZIP.

В пользовательском логе падает только test_exact_reviewed_additions_are_accepted: искусственный current в tests/unit/test_pgv_overflow_route_delta.py не содержит уже проверяемый POST /v1/admin/resources/accounts/{account_id}/operations/{worker_id}/hold-decision. Ошибка поставки: route validator уже требовал новый PA13 endpoint, а независимая статическая фикстура осталась на PA11.

Фикстура дополнена точным маршрутом. Новый негативный тест требует отказ при удалении или переименовании именно этого endpoint. EXPECTED_ADDITIONS и validate_changes не меняются; ожидаемый список не выводится из реализации. AUTH00 inventory пересоздаётся штатным генератором из-за reviewed fingerprint тестового файла. Entries/API/права доступа/прокси/SQL/UI не меняются. Точные исходные файлы восстановлены из сохранённого PA13 ZIP SHA256 e648f62ae87bdfd0d655b04e94790cbd3fac4cc94f4b80d21de1bc66a38ac84d поверх указанной Git-базы; main/реальные INDEX не изменяются.

После распаковки в корень локального checkout:

```powershell
python scripts/pa13/cifix/append_worklog.py
```

Это только добавление записи в worklog16, без замены прежнего журнала. После review явно подготовить исправленные файлы (первоначальный PA13 должен уже быть подготовлен в INDEX):

```powershell
git add --pathspec-from-file=scripts/pa13/cifix/files.txt
git add -- worklog/worklog16.md
python scripts/local_gates.py --only pgv-png-overflow,auth00 --skip-install --staging-manifest scripts/pa13/cifix/files.txt
```

Commit/push выполняет тимлид. После commit AUTH00 проверять с --auth00-target head. Для полного локального повторения можно использовать прежний общий регламент. Actions агент не включает.

Пути исправления: tests/unit/test_pgv_overflow_route_delta.py и docs/auth00/inventory.json; остальные файлы текущего ZIP — подтверждение проверок, эта инструкция и append helper. Итоговый точный список: scripts/pa13/cifix/files.txt. Тестовые исходники и reviewed map фиксируются до прогона и сверяются после него (protocols/source-stability.json).

Сам CIFIX не меняет образы или миграции: дополнительных VM-команд не требует. Первоначальный PA13 с новой API/web и0043 по-прежнему разворачивается штатным coherent release из docs/pa13/vm-release.md после успешных локальных гейтов. Сведения о фактически выполненных проверках: protocols/summary.json и протоколы рядом; полный набор 52 гейтов агент повторно не заявляет.
