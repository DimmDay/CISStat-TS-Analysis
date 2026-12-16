# MODELING-PNG — поставка на 8c83be6 (16.12.2026)

Пакет накладывается на exact 8c83be6d0b58d55e0a02634bc441d784112ec7dd.
Содержит только changed/new этой задачи. Полный аудит и решение — design.md,
правила VM/приёмка — vm.md, результат сверки маршрутов — route-review.json,
итоговая верификация — verification.json. Рабочий журнал — worklog/worklog16.md.

## Применение в локальном репозитории тимлида

Просмотреть локальные изменения, сохранить их обычным порядком и распаковать
ZIP в корень репозитория без удаления посторонних файлов. Убедиться, что все
файлы поставки на месте (PowerShell из корня):

```powershell
Get-Content scripts/modeling_png/files.txt |
  Where-Object { $_ -and -not (Test-Path -LiteralPath $_) }
```

Вывод должен быть пустым. Проверить diff, затем ЯВНО подготовить INDEX и гейты:

```powershell
git diff --check
git diff --stat
git add -f --pathspec-from-file=scripts/modeling_png/files.txt
python scripts/local_gates.py --skip-install
```

Флаг -f нужен для явно перечисленных в манифесте hash-bound CI-протоколов
*.log, которые игнорируются общим .gitignore. Он не добавляет другие файлы.

В окружении должны быть зависимости requirements + apps/api/requirements и
npm ci (Node22). --skip-install допустим только после их установки.
После commit тимлидом — проверка существующего HEAD перед push:

```powershell
python scripts/local_gates.py --only auth00 --auth00-target head --skip-install
```

Agent не коммитил/не пушил и не изменял рабочий INDEX. Для проверки поставки
допустим изолированный временный INDEX, не заменяющий review/staging тимлида.
Карта маршрутов: API293/entries687, added/removed/semantic_changes пусты;
изменились source fingerprints/evidence lines, добавлены reviewed source files.

## Сборка и VM

Меняются API, обе web-оболочки и renderer. Требуется штатный coherent rollout
трёх образов с НОВЫМ approved SHA после commit/CI тимлида (base SHA не содержит
этого исправления). Команды regular_release/08_december_2026.md включены в
vm.md целиком. Выполнять по одному блоку с проверкой вывода. Production apply
не выполнялся. Новых DDL/миграций/секретов/ENV/Compose overrides нет.

## Честные границы

Native width-oracles для трёх print profiles и старые overflow/viewport oracle
обновлены в поставке. В этом окружении native PNG не выполнен: browser access
заблокирован, альтернативная установка Chromium отклонена automatic approval
review. HTTP/SSR/typecheck/build результаты не являются VM/P01/P02 сертификатом.
Слишком высокий неделимый рисунок должен быть честно отклонён, не обрезан.
