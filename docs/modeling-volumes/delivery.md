# Modeling volumes / PDF — поставка поверх 3abc380

Архив содержит только текущие changed/new пути, перечисленные в
scripts/modeling_volumes/files.txt. Распаковать в корень репозитория с заменой.
Предыдущий worklog15 сохранён целиком; рабочие записи продолжаются в нём.
Agent commit/push и операций на VM не выполнял, секреты VM не получал.

| Выбор | Результат |
| --- | --- |
| PNG, ≤20 страниц | Прежний PNG одной страницы / ZIP страниц |
| PNG, >20 страниц | ZIP с volume-NNN/page-NNN.png |
| PDF, ≤20 страниц | Один PDF, metadata sidecar того же job |
| PDF, >20 страниц | ZIP с volume-NNN.pdf |
| CSV/JSON | Прежняя полная выгрузка frozen ответа |

Тома по20 страниц, максимум5 томов/100 страниц. Общий renderer deadline60s,
request8MiB, output50MiB, прежние sandbox/memory/PID/admission/CAS сохранены.
Новые URL/DTO/DDL/ENV/dependencies не вводились; расширен format существующего
POST /visuals и scoped print rendition. PDF только structured Modeling reports,
OOF сохраняет PNG/data. Повтор возвращает прежний job/байты; другой формат —
новая immutable revision, история не переписывается. Все тома публикуются вместе.

PowerShell (штатный Node22 и .venv проекта):

```powershell
git add -f --pathspec-from-file=scripts/modeling_volumes/files.txt
python scripts/local_gates.py --only svis-modeling,svis-freeze,svis-print,svis-sheet,pgv-png-overflow,admin-resources,auth00,pgv1314cert --skip-install
python scripts/local_gates.py --skip-install
```

Перед production обязательны полный зелёный CI и native pgV overflow gate с
реальными >20 страницами обеих A4, PNG/PDF и production API validation.
Исходный worktree здесь использовал минимальную установку зависимостей из-за
заполненного диска среды. Renderer/typechecks и контролируемые проверки не
выдаются за готовый production/native акт. Точные итоги и ограничения —
scripts/modeling_volumes/verification.json и protocols/.

AUTH00: 293 API /297 bindings /687 entries, URL/method/admission прежние.
Три line-based worker IDs обновлены730→734,767→771,789→793 с прежними операциями.
Полный semantic review — route-review.json; ARP08 wire7/32schemas/40SQL сохранён.
PGV1314 Jest inventory434→437, все прежние имена сохранены. Builder8→9: старые
пины двух сохранённых SVIS tests обновлены явно; формат включён в print identity.

VM: меняются API/web/renderer — только полный coherent rollout по vm.md
(build/capture/prepare-ipc/A-B/candidate/SIGKILL-recreate/check/drain/stop/apply/
live/HTTP/UI). Новых миграций/доступа/CU нет. Не подставлять SHA базы вместо
нового approved full SHA исправления; его выдаёт тимлид после commit/push/CI.
Старые uncertain/holds, aware rollback и ordered Compose inputs сохраняются.
Не выполнять base-only docker compose up. Команды — по одному блоку.
