<!-- PA07-CIFIX-20261228 -->
## PA-07 — исправление локальных гейтов, 28.12.2026

Журнал проекта ведётся в worklog16.md. Удалена ошибочная обязательная
зависимость AUTH00 от отдельного worklog17.md: операторский журнал не является
источником runtime-политики. Остальные проверки исходников/INDEX сохранены.
Защищённые маршруты AUTH11:173 прежних +3 PA07; явно проверены browser-only,
capability и scientific_guard для новых команд. Политики доступа не ослаблены.

Все local_gates теперь сохраняют UTF-8 stdout/stderr и exit code в
logs/local_gates/<gate>.log. Для отсутствующего reviewed source диагностика
различает WORKTREE и INDEX; staging не предлагается как лечение WORKTREE.
Добавлен явный --staging-manifest для текущей поставки без автоподготовки INDEX.

PA07 runtime/API/DDL не менялись этим исправлением. AUTH00/proxy/registry и
полный PGV13/14 local CI проверяются с исправленным каталогом. Фактические
протоколы и границы проверки находятся в docs/pa07/cifix/validation.md и
scripts/pa07/cifix/protocols/. Коммитов, push, VM-действий и чтения секретов нет.
Запись добавлена append-only; предыдущий текст worklog16.md сохранён.
