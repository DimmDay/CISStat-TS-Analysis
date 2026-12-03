# SVIS-11.1 — поставка и VM

База ZIP: main@2f6b86e8f3740d0f9acd35acfd5c29f8844bc020. Пакет — только
дельта задачи. Применить в локальном checkout, проверить files.txt/хеши,
проиндексировать ВСЮ дельту, включая новые CSV fixtures и AUTH00 maps,
выполнить `python scripts/local_gates.py --skip-install` (при уже установленных
зависимостях). После ревью тимлид делает commit/push; дождаться зелёного CI.
Агент commit/push и VM rollout не выполняет.

## Что обновляется

Пересобрать **api, web, print-renderer одной committed ревизии** штатным
`release.py build`. Backend проверяет demo manifest, web передаёт demo identity,
renderer показывает новый caption и calendar axis. Смешанный релиз не подходит.
Новых DDL/миграций нет. Старые artifacts/documents/renditions не переписывать.
Декларация единиц не добавляется к прежним файлам по совпадению имени.
После обновления для UI-приёмки загрузить forecast-monitor **из карточки демо**
как новое исследование, открыть график и создать новый PNG/документ.

## Пошаговое выполнение

Команды даём оператору по одной, проверяя вывод каждой. Ниже подготовительные
команды; полный обязательный candidate/recreate/apply протокол —
`docs/pgv13_release.md`. При ошибке остановиться и исследовать её.

Первая команда на VM, только после зелёного CI:

```bash
git pull --ff-only
```

Хостовый Python на этой VM не имеет pydantic/venv. Не устанавливать зависимости
в system Python ради check_routes: проверку уже выполняют локальные/CI гейты;
на VM при необходимости выполнять её на committed archive в изолированном
контейнере существующего API image (как при SVIS-11), без forwarding secrets.
`AUTH00 HEAD` использует stdlib, его можно запускать хостовым Python:

```bash
python3 scripts/auth00/check_committed.py --target head
```

Задать новый bundle (вне checkout), не переиспользовать прежний:

```bash
export PGV13_BUNDLE="/opt/cisstat/releases/svis11-1-$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)"
```

Определить штатный wrapper без forwarding ключей:

```bash
pgv13_release() { env -u CISSTAT_WORKER_KEY -u CISSTAT_AUTH_MFA_KEYS -u CISSTAT_AUTH_MFA_ACTIVE_KEY python3 scripts/pgv13release/release.py "$@"; }
```

Собрать три образа:

```bash
pgv13_release build --bundle "$PGV13_BUNDLE"
```

Затем **capture фактического production baseline → prepare-ipc → новый image
A/B → candidate UDS/native → SIGKILL/recreate → повтор native → preflight →
drain/quiesced apply → live proof**, по `docs/pgv13_release.md`. Не использовать
старые ab.json/native reports для новых образов. Перед apply согласовать
завершение активных исследований; не сбрасывать uncertain/financial holds.

## Известная topology этой VM

После SVIS-11 production project: API/web `cisstat-stack`, renderer `deployment`.
Действующий bundle: `/opt/cisstat/releases/svis11-46327a3-20261203T104511Z`;
production IPC volume: `cisstat_renderer_ipc_12154a8956f7`.

У текущего API ordered Compose inputs содержат base stack + внешний
`baseline-link-repair.json` + `stack.json` именно в таком порядке. Renderer:
base renderer compose + renderer.json. Capture должен проверить реально
действующие labels/mounts/images, а не угадывать topology по этому документу.
Все исходные overlay-файлы/старые images/volumes сохранить для rollback.
**Base-only compose up запрещён:** на этой VM он уже приводил к потере IPC.
Штатный apply сам использует pinned overlays из нового bundle.

Не выполнять `down -v`, prune volumes, force-release holds, отключение sandbox,
просмотр `.env`, полных Env/inspect/config или получение секретов. При rollback
использовать штатные сохранённые pins; новые сессии с дополнительными demo
полями могут потребовать повторного открытия/загрузки под старым кодом.
Durable история остаётся на месте.

## UI-приёмка после live proof

1. Карточка forecast-monitor → имя CSV и demo source в источнике/PNG.
2. Признак «Синтетический показатель», техническая колонка value, «усл. ед.».
3. 150/147/147/147, 3 пропуска и 3 разрыва; UTC ticks 2014/2016/.../2024.
4. A4 portrait, настоящая легенда; время представления/capture/печати раздельны.
5. Повтор PNG и открытие в «Документах» принадлежат выбранной frozen revision.
6. Обычная загрузка того же CSV — source=file, единицы неизвестны; не demo.
7. Перезагрузка страницы и restore того же run сохраняют исходную декларацию;
   старый PNG остаётся прежним. Это UI-приёмка SVIS-11.1, не закрытие SVIS-13.
