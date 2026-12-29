# Email subject fix — дизайн и риски, 29.12.2026

База: 07f2fa7c8563e8e5b6474f6ab676fb687ea635db (main, PA-10 в базе).
Задача тимлида: письмо «Вход по email» (админ@datasetup.ru → пользователь)
носит заголовок «Подтверждение входа в CISStat TS Analysis»; требуется
«Подтверждение входа в CISStat DataTime Lab». Переименование бренда UI
(CISStat → CISStat DataTime Lab) ранее выполнялось задачей UI-HOME-BRAND-1
только на фронтенде; тема письма на стороне API осталась прежней.

## Точки изменения

Единственная строка продукта: `apps/api/authentication/email_challenges.py`,
метод `EmailChallengeService._subject_line(purpose)`, ветка `trial_login`.
Метод вызывается из `start()` перед `SmtpEmailDelivery.send()`; тема письма
для привязки email (`email_bind`, «Подтверждение email в …») задачей не
затрагивается и закрепляется тестом как неизменная. Отправитель
(admin@datasetup.ru) задаётся env `CISSTAT_AUTH_SMTP_*` и не меняется;
тело письма, код/ссылка, TTL, ограничения попыток — без изменений.

## Риски и защита

- **Случайное изменение второй темы** — отрицательный пин
  (`test_email_bind_subject_unchanged_by_this_task`) и точный assert новой
  строки; никаких replace/нормализаций.
- **Дрейф карты AUTH-00** — оба правленных reviewed-источника
  (email_challenges.py, test_auth19_challenges.py) в source_fingerprints;
  регенерация `inventory.py --write` с проверкой, что изменились ровно
  отпечатки, а counts/entries канонически неизменны (694).
- **Пин route-дельт** (уроки PA-02-HF1/HF2) — задачей не затронуты (ни одного
  маршрута/DTO/SQL/ENV), тем не менее прогнаны все четыре route-гейта
  (pgv_png_overflow, admin_resources, arp04, arp05), fixture-тест
  test_pgv_overflow_route_delta, auth01 --check и auth06 proxy --check.
- **TDD** — RED до исправления: юнит (2 FAILURE из 3) и нативный модуль
  (1 FAILURE из 52 через реальный путь start() → FakeDelivery); GREEN после
  исправления без ослабления оракулов. Интеграционный assertion проходит
  только при честной доставке письма сервисом.
- **Среда песочницы** — для полного нативного корпуса установлен
  недостающий стек (PyWavelets/pandera/scipy/pandas; fastapi==0.129.0 —
  ровно резолюция пинов apps/api/requirements.txt starlette<1.0.0).
  Установка только в песочницу, не поставка (прецедент PA-01).
- **Windows-паритет** — новые тесты не читают файлы и не зависят от локали;
  кириллица в исходниках уже была (UTF-8 исходники Python 3).

## Состав проверки

Юнит auth19 (118), юиты auth00 (73), нативный модуль email/oidc (52),
полный нативный гейт auth19-postgres (100+14+16+11, exit 0, без skips),
actual check_routes 298/302/694 added/missing [], inventory --check,
INDEX-parity во временном GIT_INDEX_FILE, импорт apps.api.main.
Гейт check_routes (AUTH-00/AUTH-06) пройден; local_gates.py не менялся:
нового гейта задача не требует — затронутые сюиты уже включены в
существующие гейты auth19/auth00/auth19-postgres discovery-паттернами.
