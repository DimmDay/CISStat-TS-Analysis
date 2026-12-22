# Documentation preview frame — VM, 22.12.2026

База ZIP: `dbe680f2fac8bf260ea9a6959c9b529348be5432` (main, HEAD).
После распаковки/review/staging тимлидом: полный default local_gates,
commit/push тимлида, полный обязательный CI нового SHA.

## Что меняется на VM

Содержимое ТОЛЬКО web-образа: `packages/ui/server/firstPartyProxy.ts`
компилируется в web-контейнер (общий обработчик `/api/v1/*` standalone и
embedded). API и print-renderer пересобираются БЕЗ изменений содержимого.
Отдельного быстрого web-only релиза нет (см. штатный регламент: изменения
общей библиотеки `packages/ui` выпускаются полной coherent
последовательностью из одного clean committed SHA).

- Новых DDL/ENV/access/CU нет; миграций нет.
- Старые jobs/uncertain/holds, release-файлы, baseline/IPC volumes
  сохраняются; rollback — captured baseline штатного регламента.
- Секреты не требуются; извлечение секретов запрещено.

## Последовательность

Команды — штатный регламент
`regular_release/08_december_2026.md` (build → capture → prepare-ipc →
A/B → candidate → SIGKILL/recreate → preflight → drain → apply
`--quiesced` → live → HTTP → UI), все блоки по одному, `RELEASE_SOURCE_REVISION`
= полный НОВЫЙ SHA с зелёным обязательным CI. Base-only `up`/`restart`
старого образа запрещены (потеря release UDS env/mount уже давала
ConnectionRefusedError и worker_uncertain).

Сущность поставки для review: CSP прокси становится маршрут-зависимым —
`GET /v1/documentation/revisions/{revision_id}/preview` с upstream
`content-type: text/html` получает
`default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'self'; sandbox`,
все прочие ответы — прежний строгий
`default-src 'none'; frame-ancestors 'none'; sandbox`.

## Приёмка (после live)

1. `Ctrl+F5` → `https://datasetup.ru/documentation` → левая колонка
   «Документы» → правая панель «Предпросмотр»: HTML-рендер версии
   отображается внутри панели (нет «Сайт datasetup.ru не позволяет
   установить соединение / ERR_BLOCKED_BY_RESPONSE»), статическая стилизация
   листа применена; переключатели «Кратко / Методическое приложение /
   Основания» работают, новых запросов «Кратко» не требует.
2. Скачивание документов (PNG/ZIP/PDF/JSON) — как прежде, attachment,
   содержимое и имена не изменились.
3. Регресс-контроль периметра: авторизация/логин/MFA без изменений;
   чужой/несуществующий документ — uniform 404 (не раскрывается);
   прямой доступ к `api.datasetup.ru` не задействован UI.
4. Исторические документы (старые версии) — предпросмотр по тому же
   маршруту, ретроспективных переписываний нет.

Скачивание/печать печатных документов (PrintDocumentsPanel, blob-URL) не
затронуты и проверяются по прежним сценариям при необходимости.
