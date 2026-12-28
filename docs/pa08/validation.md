# PA-08 — результаты проверки

Дата: 28.12.2026. База ca0c4c790151f8715ec39af03272108f5d505083.
GitHub metadata подтверждает все 50 push workflows базы как success.
Исходный checkout с предыдущими незакоммиченными поставками сохранён;
PA-08 реализован в отдельном detached worktree.

## Проверки

| Проверка | Результат | Протокол в scripts/pa08/protocols/ |
| --- | --- | --- |
| TDD до реализации UI | RED: нового компонента нет | ui-red.txt |
| TDD карты | RED: отсутствуют две новые UI-page записи | routes-red.txt |
| UI targeted и внешний кабинет | 49 PASS в 5 suites, из них 11 новых PA-08 | ui-green.txt |
| Полный Jest | 3842 PASS, 2 skips, 341 passed suites и 1 skipped | jest-all.txt, jest-summary.json |
| Native PostgreSQL 16.2, named ADMIN + MFA | 2 PASS, без skips | postgres.txt |
| auth19 / auth06 / auth07 / personal-account | PASS | gates.txt, gates-initial.txt |
| pgv-png-overflow / admin-resources | PASS на финальной карте | gates-recheck.txt |
| AUTH00, отдельный INDEX | 73 PASS + 620 discovery surfaces/full parity | auth00-index.txt |
| Next production build standalone и embedded | PASS, оба содержат /admin/research | builds.txt |
| Built-page browser | 16 PASS: 12 layout/theme + 4 role-denial | browser.txt, browser.json |
| Точный delta inventory/API/DDL | PASS: 2 UI pages, старые entries идентичны | route-review.json, scope.json |
| Append-only worklog16 | PASS: BOM/CRLF/prefix/idempotence/invalid/missing | journal.txt |

Полный default local_gates со всеми несвязанными научными гейтами повторно
не запускался. Перечисленные targeted gates выполнены, общий Jest полный.
Native PG18 и новые GitHub CI jobs выполняются после ручного commit/push;
результаты базы не выдаются за результат новой поставки.

В первом targeted прогоне два route checks заметили fingerprint drift:
ARP08 entries pin был обновлён после генерации inventory. После завершения
review и регенерации карты оба полных гейта прошли; другие четыре прошли
изначально. Исходный протокол сохранён как gates-initial.txt, актуальная
сводка — gates.txt. Unknown route-drift checks не отключались.

## Что проверяет реальная PostgreSQL

Первый сценарий создаёт настоящий named ADMIN с MFA, загружает CSV, читает
overview/runs INTERNAL Account. Чужой Account отсутствует в списке,
его workspace save/restore получают 404. Чтение не создаёт analysis claims,
budget spend либо reservations; непосредственный projection service
не трогает auth_sessions. Общая HTTP-проверка сессии сохраняет прежнюю
семантику idle-touch.

Второй сценарий проводит собственный run через workspace save → continue
с тем же run_id → DELETE. DELETE без CSRF получает 403; с CSRF — 200.
После удаления список пуст, повторное продолжение получает 404,
quota_refunded=false. Используется реальный required-mode API и PostgreSQL,
а не подмена авторизации. Старые PA-07 сценарии ownership/member/worker
остаются общими и не менялись.

## Браузер и визуальный review

Chromium158; настоящие production Next pages, только синтетические
first-party API ответы. По шесть комбинаций 320/768/1440 × light/dark
на оболочку. На desktop вычисленные позиции подтверждают 2 ряда по 3
карточки; 15 исследований (14 active и 1 paused), кнопки доступны,
панель не добавляет горизонтальный overflow. Таймер не опрашивает API.
Диалог continuation помещается в viewport, захватывает фокус и закрывается
Escape; подтверждение проходит CSRF challenge/retry adapter, после него
диалог готовности закрывается перед отдельным удалением. Два неадминских
типа в каждой оболочке получают «Доступ закрыт» без personal-account reads.

Четыре screenshot главной сетки (обе темы/оболочки) и две screenshot страницы
исследований находятся рядом с протоколами. Сетка dark standalone визуально
проверена; автоматические layout/role/action assertions выполнены для всех
комбинаций. Это не копия production аккаунта и не VM/PNG-сертификация.

## Сохранение контракта и поставка

Сравнены 326 файлов: весь API Python runtime и 41 SQL migration, registry,
OpenAPI, DTO/proxy и переиспользованные account компоненты/библиотеки
побайтно совпадают с базой. Меняются новая UI-композиция/навигация, tests,
policy/source review, docs и closed lists. ARP08 wire/SQL части идентичны;
только entries SHA pin обновлён для двух явно проверенных UI страниц.

Python helpers/tests компилируются, browser runner проходит node --check,
git diff --check чистый. AUTH00 использует временный GIT_INDEX_FILE;
оба реальных INDEX остаются побайтно неизменны. Journal prefix сохранён.

ZIP содержит только PA-08 delta, операторский worklog16 не заменяет.
Проверяются CRC, SHA256, соответствие распакованных bytes и overlay на
чистую базу с inventory --check. Release bundle и VM здесь не создавались.
Commit/push, изменение production и чтение секретов не выполнялись.
