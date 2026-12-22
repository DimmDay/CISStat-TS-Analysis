# Documentation preview frame — проект решения (22.12.2026)

## Дефект (оператор, datasetup.ru)

Вкладка `https://datasetup.ru/documentation`, левая колонка, остановка
«Документы», правая панель «Предпросмотр»: визуализация документа
недоступна — Chrome показывает внутри панели собственную страницу ошибки
«Сайт datasetup.ru не позволяет установить соединение» с
`net::ERR_BLOCKED_BY_RESPONSE`. Скачивание файлов при этом работает.

## Контур и корневая причина

- `packages/ui/components/DocumentPreview.tsx` (DOCLOG-4, §12.3/AC16):
  предпросмотр версии документа — `<iframe sandbox="" src=…>` (БЕЗ
  allow-scripts/allow-same-origin), `src` =
  `GET /v1/documentation/revisions/{id}/preview` (§17, авторизованный
  серверный HTML-рендер `render_snapshot_html`: статический inline CSS,
  экранированный текст, НЕТ script/link/img/iframe/внешних URL).
- В проде адреса `getApiBase()` = относительный `/api` → запрос идёт через
  first-party прокси оболочки
  (`apps/standalone/app/api/v1/[...path]/route.ts` →
  `packages/ui/server/firstPartyProxy.ts`, общий для standalone и
  embedded).
- Корень: прокси с задачи AUTH-06 (11/2026) ставит на КАЖДЫЙ
  проксированный ответ заголовок
  `content-security-policy: default-src 'none'; frame-ancestors 'none'; sandbox`.
  `frame-ancestors 'none'` запрещает встраивание ЛЮБОМУ предку — в том
  числе легитимному same-origin потребителю, — и Chrome отказывает фрейм
  с `net::ERR_BLOCKED_BY_RESPONSE`. API (`apps/api/routers/
  documentation.py`) и Caddy (`deployment/cisstat-stack/Caddyfile`)
  блокирующих заголовков не ставят. Дефект существует на проде с AUTH-06;
  dev-среды (прямой NEXT_PUBLIC_API_URL, без прокси) не задеты.
  Дополнительно `default-src 'none'` блокирует и inline `<style>` —
  после снятия только блокировки фрейма предпросмотр оставался бы
  нестилизованным.

## Точки изменения (одна)

`packages/ui/server/firstPartyProxy.ts` — конструирование ответа:

- маршрут помечается в скомпилированном списке
  `proxy-routes.generated.json`:
  `GET /v1/documentation/revisions/{revision_id}/preview`
  → `frameableHtml`;
- CSP ответа: `frameableHtml` И upstream `content-type: text/html…`
  → `default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'self'; sandbox`;
  иначе (всё остальное, включая не-HTML ответы того же маршрута —
  uniform 404/503) — прежний строгий
  `default-src 'none'; frame-ancestors 'none'; sandbox`.

Продуктовый код API/renderer/роуты/SQL/ENV/политики не меняются; маршруты
не трогаются (заголовок не входит в route-контракт).

## Оценка рисков и их снятие

- Ослабление периметра: разрешение только `frame-ancestors 'self'`
  (встраивание исключительно собственным origin оболочки; cross-site
  остаётся запрещён) + `sandbox` (без скриптов, opaque origin) +
  `default-src 'none'` (никаких внешних/скриптовых источников) +
  `style-src 'unsafe-inline'` — только для статического экранированного
  CSS серверного рендера (§12.3/AC16), контролируемого сервером.
  Релаксация сужена двумя условиями одновременно: маршрутом из
  generated-карты (GET) и фактическим `content-type: text/html` upstream —
  JSON-ответы и ошибки маршрута остаются строгими.
- Регрессия прочих поверхностей: контрастный тест фиксирует строгий CSP
  на JSON-маршруте и на не-HTML ответе preview-маршрута; гейты auth06
  (прокси/CSRF/логин) и check_routes (293/297/687) не должны изменить
  вердикт.
- CSRF/cookie-гварды прокси не затрагивались (изменена только сборка
  выходных заголовков).

## TDD

- Нативный оракул `scripts/documentation_preview_frame/chromium.cjs`
  (Chromium 143.0.7499.4 / build 1200, playwright-core 1.57.0 — та же
  сборка, что и CI): компилирует РЕАЛЬНЫЙ исходник прокси, поднимает
  upstream-stub + прокси-сервер, страница оболочки с
  `<iframe sandbox="" src="/api/v1/documentation/revisions/rev-1/preview">`;
  `--expect-blocked` — репродукция (RED-свидетельство), `--expect-allowed`
  — GREEN (фрейм 200, текст виден, CSS применён, CSP точечный; JSON-ветка
  остаётся строгой). Отсутствие браузера — честный FAIL.
- Юнит RED в `packages/ui/server/firstPartyProxy.test.ts` (входит в
  гейт auth06): CSP предпросмотра допускает встраивание своим origin и
  inline CSS; строгий CSP сохраняется везде остальном. GREEN после фикса.

## Границы

Host-проверки, не VM/production-акт: full Docker-сборка, живой Chromium на
VM и UI-приёмка оператора остаются за штатным релизом. Node24 песочницы —
production-сборки/Windows-паритет у тимлида/CI. Секреты/commit/push/VM —
не выполнялись (AGENTS.md).
