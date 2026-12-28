# PA-08 — исследования администратора

База ca0c4c790151f8715ec39af03272108f5d505083, синхронизирована в отдельный
detached worktree. Старые незакоммиченные поставки сохранены. Новых API,
миграций, прав, ENV или зависимостей нет.

## Поведение и структура

/admin: шесть карточек, на ширине от 768px — два ряда по три столбца;
на узком экране — один столбец. Первые четыре адреса и их порядок сохранены.
Пятая — «Исследования админа» (/admin/research), шестая — «Аккаунт и команда»
(/account, существующее управление). Единый стиль светлой/тёмной темы.

/admin/research в standalone и embedded: AdminGate с точным return_to;
общий AdminResearchScreen. Показаны текущий Account, план, membership,
источник и состояние доступа, серверное время снимка. ResourceOverview
переиспользован из внешнего кабинета целиком: ресурсы/резервы, «Сроки доступа
и сессии», возможности. PersonalAccountRuns переиспользован без копирования
командной логики: статусы, фильтр, cursor pages, история, open/resume,
workspace save/continue, raw restore, подтверждаемое логическое удаление,
uncertain reconciliation и конфликты активных jobs.

Дополнительные необходимые действия: новое исследование через /upload,
ручное обновление, повтор после ошибки, возврат к администрированию,
переход к выбору Account/команде и входу/безопасности. /account для ADMIN
остаётся действующим менеджером аккаунта и приглашений.

## Данные и права

Администратор здесь — исследователь текущего выбранного Account. Список
может включать исследования участников этого же Account; это тот же паттерн,
что у внешнего пользователя. Платформенный мониторинг всех запусков остаётся
в /admin/progress. Новый экран читает существующие /v1/personal-account
overview/runs и использует существующие защищённые команды PA-07.

Backend требует личную cookie-сессию, живую membership, Account/tenant,
MFA для ADMIN, capabilities и ownership. Серверный допуск не выводится из
названия карточки. Удаление разрешено по прежнему owner/author правилу,
только в текущем Account. Нет возврата CU/квот, физического purge или обхода
блокировки queued/running/uncertain.

Проекция PersonalAccountReadService — no-touch/read-only; HTTP entry проходит
существующий общий verifier личной сессии и может обновить idle как обычный
аутентифицированный запрос. Нового polling нет. Локальный отсчёт по серверным
timestamps/монотонным часам не отправляет запросов и не продлевает сессию.
Ручное обновление/возврат фокуса перечитывают серверный снимок.

## Риски и защита

| Риск | Решение и проверка |
| --- | --- |
| Чужие данные через роль ADMIN | Существующий Account/tenant scope; native HTTP тест другого Account |
| Старый ответ после смены Account/входа | Context-key remount, generation fence, AbortController; UI race test |
| Старые цифры при сбое | Снимок и дочерний список снимаются перед чтением; ошибка и явный retry |
| Повтор команды при потере ответа | Общий PersonalAccountRuns и диалоги PA-07; существующие regressions |
| Скрытое продление сессии таймером | Таймер только рисует часы; нет сетевого interval |
| Изменение маршрутов без review | Ровно две UI-page записи; 298 API и 302 bindings неизменны |
| Ослабление старых route gates | Только два явных page ID в closed lists; negative drift tests сохранены |

AUTH00 policy, source fingerprints, inventory и ARP08 entries pin обновлены
с точным review. SQL hashes, wire schemas, API registry/proxy/DTO неизменны.
Все старые entries inventory совпадают с базой; доказательство в
scripts/pa08/protocols/route-review.json.

## Проверка и поставка

TDD: новый экран отсутствовал (UI RED), две страницы не были в inventory
(route RED). Затем UI/unit/native tests, route gates, AUTH00 отдельным INDEX,
обе Next production builds и браузерные проверки built pages.
Native auth19 автоматически подхватывает test_auth19_pa08_admin.py;
общий Jest — pa08-admin-research.test.tsx. Результаты: validation.md.

ZIP — только файлы PA-08, без node_modules/.next/.venv. worklog16 обновляется
append-only helper, прежнее содержимое не заменяется. Полный coherent
release после зелёного CI — vm-release.md. Commit/push выполняет тимлид.
