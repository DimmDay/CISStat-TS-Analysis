# Главная — «Безопасность данных»

База: c78f939c5491d8d2a5d332268d30c78d29374baa. Синхронизация через GitHub
с проверкой исходных Git object SHA; отдельный detached worktree, прежние
рабочие деревья сохранены. Новых commit/push/deploy нет.

## Итоговый текст

Заголовок: **Безопасность данных**

```text
HTTPS шифрует обмен между браузером и сайтом.
Сервер проверяет права доступа к вашим данным.
HttpOnly блокирует чтение cookie из JavaScript.
```

Описание — 140 Unicode-символов, включая два разделителя строк; строки
45/46/47 символов. При замене переносов одиночными пробелами тоже 140.
Заголовок в этот лимит не входит (уточнение пользователя). В параграфе
используется whitespace-pre-line: три явные строки; на узких экранах
естественный перенос слов сохраняет весь текст без обрезания или уменьшения
кегля. Полная ширина штатного макета 1600px даёт три визуальные строки;
при более узкой карточке отдельная строка может переноситься дополнительно.
Остальные описания не имеют явных переносов, их текст сохранён.

## Обоснование по реализованному коду

| Тезис | Реализация на c78f939 |
| --- | --- |
| Шифрование обмена браузер ↔ сайт | deployment/cisstat-stack/Caddyfile: домен datasetup.ru, автоматический TLS Caddy; docker-compose.yml: публичные 80/443, public origin https://datasetup.ru |
| Проверка прав на сервере | apps/api/identity.py: authorize_run_access, проверка Account/tenant/ownership и отказ неизвестным комбинациям; объектные server guards |
| HttpOnly и чтение cookie | apps/api/routers/authentication.py: _authenticated выставляет httponly=True; packages/ui/server/firstPartyProxy.ts: responseCookies проверяет auth cookies и добавляет HttpOnly к указателю научной сессии |

Текст описывает конкретные меры защиты. HttpOnly ограничивает чтение cookie
из JavaScript, а не выполнение запросов при XSS. TLS относится к обмену
браузера с сайтом; обещание шифрования БД/резервных копий или полной
неуязвимости не делается. Live VM, сертификаты и конфигурация окружения
агентом не проверялись: основание — версия кода/штатной deployment-конфигурации.
PostgreSQL durability и LTTB являются свойствами хранения/отрисовки и не
используются как доказательство защищённости данных.

## Проектирование и проверка

1. Найти общую карточку и проверить механизмы в сервере/proxy/deployment.
2. Ограничить формулировку проверенными фактами и длиной; сохранить три строки.
3. RED на прежнем тексте/лимите, затем GREEN на точном тексте и DOM-переносах.
4. Проверить главную/общие карточки/proxy и существующие security unit tests,
   actual routes/AUTH00, renderer и обе Next production builds; built-browser
   проверить строки на широком экране и отсутствие обрезки на узком.
5. Task-only ZIP, files/manifest/worklog17, полный coherent VM runbook.

Код карточки — packages/ui/lib/capabilities.ts и HomeCapabilities.tsx.
Существующие home-capabilities-security-card.test.tsx и HomeCapabilities.test.tsx
обновлены; Jest workflow уже собирает их, новый workflow/gate не нужен.
AUTH00 не включает эти презентационные исходники в reviewed auth sources;
обновление карты не требуется, проверяется реальный check_routes и HEAD parity.
Полные broad local gates/CI не заявляются вместо целевых результатов: итоговые
протоколы и числа находятся в protocols/summary.json и worklog17.

Для review/staging — files.txt этого каталога. После review полный обычный
локальный прогон, commit/push тимлида и CI нового SHA. На VM — вся процедура
VM_REGULAR_RELEASE.md: web/shared UI меняется, выпуск API/web/renderer
согласованный, без base-only compose recreate и без новых DDL/env.
