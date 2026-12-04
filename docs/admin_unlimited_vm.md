# ADMIN-RESOURCES-2 — применение на VM

Поставка накладывается на6a24061. На VM текущая PGV distribution live-приёмка
успешна, но аккаунт администратора удерживает два uncertain render slots.
Их state/резервы/доказательства остановки не менять.

1. Распаковать ZIP в локальный checkout. Прогнать `admin-resources`, AUTH00,
   typecheck/build и строгий `admin-resources-postgres` на одноразовой БД.
   Для native нужны API + scripts/authcert requirements и
   CISSTAT_AUTH_TEST_DSN. Это тестовая БД, не production.
2. Commit/push выполняет тимлид. VM pull, новый coherent api/web/renderer
   release одной ревизии по `docs/pgv13_release.md`: фактические ordered
   overlays → capture → prepare-ipc → новый A/B → candidate UDS →
   SIGKILL/recreate → повторная приёмка → check → drain → apply --quiesced → live.
   Не повторять base-only compose up: он удаляет API IPC-связь.
3. Новый API включает0039 CLI/SQL (Dockerfile уже копирует всё apps/api).
   После переключения образов выполнить ОДНУ явную миграцию:

```bash
docker exec cisstat-stack-api-1 python -m apps.api.billing.unlimited_migrations --apply
```

Ожидается schema=0039_resource_unlimited, ready=true. Повтор идемпотентен.
Секреты/DSN не выводятся. 0039 — новая версия после неизменной0038:
заменяет один CHECK и добавляет guards, usage/holds/jobs не переписывает.
До0039 новая панель отдаёт503; обычные прежние операции используют прежние
квоты. Автоматического DDL на запросе нет. Не подделывать migration receipt.

4. Личный admin с MFA → /admin/resources → «Мой аккаунт».
   Для `c8ec43be-bd1a-407d-bbaa-93e1ca05524e` проверить INTERNAL/active,
   корневой account scope без parent/grant. «Все ресурсы без ограничений» →
   заполнить основание → «Применить ресурсы». Кнопка показывает применение,
   результат находится рядом; требуется свежий MFA-вход не старше5 минут.
   Кнопка выбора режима сама по себе ещё не сохраняет изменения.
5. После server reread: concurrency «без ограничения», reserved2 остаётся;
   available «без ограничения». Строки/API/число исследований — без квот;
   commercial CU INTERNAL не требуются. Новая версия Account видна серверу.
   При сетевой ошибке повтор неизменённого запроса использует тот же key,
   при устаревшем GET панель не заявляет успех и требует обновить состояние.
6. Повторить запрос PNG V01 и реальное скачивание. Если новый job не завершается,
   диагностировать отдельно worker/render failure: отсутствие квоты не является
   подтверждением готовности PNG. Затем UI/визуальная приёмка триптиха.

Безлимит — ресурсная политика INTERNAL Account, не назначение роли/плана и не
обход object access/MFA. Нельзя применить к обычному plan или общей бюджетной
цепочке. Finite25 по-прежнему можно задать отдельно и сохранить.
Technical capacity renderer/worker, deadlines, request size, sandbox остаются
конечными; исчерпание технической мощности сообщает о занятости сервера.

Схему при rollback образов не откатывать, таблицы/ledger/volumes не удалять.
0039 plan guard требует сначала назначить конечную concurrency не ниже
spent+reserved, если INTERNAL меняют на другой plan. Блокировку/закрытие
аккаунта guard не запрещает. Старые pending/uncertain holds сохраняются.

Локальная сессия может запрещать sockets: в этом случае полную native
PostgreSQL/HTTP/MFA suite необходимо подтвердить на машине тимлида до push.
Single-user SQL proof является дополнением, а не заменой native gate.
