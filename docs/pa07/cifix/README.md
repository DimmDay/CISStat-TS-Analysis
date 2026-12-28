# PA-07 CIFIX — исправленная поставка, 28.12.2026

База исходной задачи178f1c3021b6ce0e7ef4ac4a1872eb43e47b106f.
Архив содержит полную исправленную PA07-поставку; можно наложить поверх
предыдущего PA07 ZIP на той же базе. Удалять worklog17 для PASS не требуется:
он больше не входит в обязательные reviewed sources.

## Причины

1. Ошибочная зависимость AUTH00 от worklog/worklog17.md ломала чтение карты,
   proxy check и route gates при ведении журнала в worklog16.md.
   Worklog — операторская документация, не runtime-policy source.
2. AUTH11 всё ещё ожидал173 guarded routes. Теперь проверяются173 прежних
   и ровно3 PA07, их capabilities, browser-only и scientific_guard.
3. Скрипт local_gates писал отдельный файл только для AUTH00. Теперь stdout,
   stderr, команда и исходный exit code сохраняются для каждого гейта.
4. Отсутствующий reviewed source ошибочно выдавался за проблему INDEX.
   Теперь WORKTREE и INDEX именуются явно, проверки не отключены.
5. Подсказка staging выбирала последний AUTH manifest (auth26). Добавлена
   возможность явно указать manifest текущей поставки без автоподготовки INDEX.

## Worklog16 — без перезаписи

Полный файл worklog/worklog16.md в ZIP намеренно не входит: у оператора уже
есть свои записи. Добавить только исправляющую запись безопасной командой:

```powershell
python scripts/pa07/cifix/append_worklog.py
```

Существующий текст сохраняется побайтно; повторный запуск запись не дублирует.
Если журнал отсутствует/не UTF-8, команда остановится, файл не создаст/не сотрёт.
Исходная запись PA07, уже внесённая оператором в worklog16, остаётся на месте.

## Локальный порядок PowerShell из корня репозитория

После распаковки архива и добавления записи:

```powershell
node --version
python scripts/local_gates.py --only pgv-png-overflow,admin-resources,pgv1314cert,auth11,auth06 --skip-install
```

Нужен Node22. При любой красной проверке остановиться. Отдельные журналы:
logs/local_gates/pgv1314cert.log, auth11.log, auth06.log и т.д.; PGV gate также
показывает путь к подробному evidence-каталогу вне checkout. Эти журналы
локальные, добавлять их в репозиторий не требуется.

После просмотра diff явно подготовить весь PA07-набор:

```powershell
git diff --stat
git add --pathspec-from-file=scripts/pa07/files.txt
python scripts/local_gates.py --only auth00 --skip-install --staging-manifest scripts/pa07/files.txt
```

Если worklog17 ранее был staged как новый файл, отдельно просмотреть
`git diff --cached --name-status -- worklog/worklog17.md`; при необходимости
убрать только из INDEX командой
`git rm --cached --ignore-unmatch -- worklog/worklog17.md`.
Это не удаляет файл с диска и не заменяет worklog16.

Затем полный обычный прогон:

```powershell
python scripts/local_gates.py --skip-install --staging-manifest scripts/pa07/files.txt
```

До commit AUTH00 проверяет INDEX. После commit использовать
`--auth00-target head`. Commit/push выполняет тимлид после зелёных проверок.
Не регенерировать карты на локальной машине только ради PASS: при drift сначала
проверить полный путь распаковки и фактическую ошибку в соответствующем логе.

## Маршруты и VM

CIFIX не добавляет/удаляет маршруты и не меняет runtime/DDL PA07. Сохраняются
298 API /302 bindings /692 entries. Новый coherent релиз исходной PA07
выполняется после CI по docs/pa07/vm-release.md; дополнительных VM-команд
для исправления тестов и диагностических скриптов нет.

Результаты проверки: docs/pa07/cifix/validation.md. Это не production/PNG
сертификация и не утверждение о состоянии VM.
