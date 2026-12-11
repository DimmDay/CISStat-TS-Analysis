# ARP-05 — индивидуальный профиль и явная выдача периода

База: main@62f0569b909ec93c79733cd9f0c273aca1b74b14. Проект составлен до реализации; окончательные проверки — в worklog14.

## Поток и точки изменения

Общая форма AdminResources обеих оболочек: выбранный email/Account → загрузить
профиль → изменить starter/professional/enterprise, nullable числовые total
limits и finite concurrency → сохранить prepared revision → выбрать одобренный
источник, конечное UTC окно, finite envelope и отдельное promotional CU →
серверный preview → подтверждение → issue_access → receipt и повторное чтение.
Подготовленная политика не меняет действующие возможности. Возможности берутся
из существующего тарифа; индивидуальные feature/stage/role overrides не нужны
для согласованного ARP-01 v1 и не вводятся.

Новый POST /v1/admin/resources/access-context читает только allowlist DTO в
независимом READ ONLY REPEATABLE READ snapshot с named ADMIN/MFA/Origin/CSRF.
Account/subject проверяются через membership до чтения политики/источников.
Источники — только явно approved active root sponsor: первые100, truncated,
либо точный выбранный UUID. Бюджеты выбранного источника ограничены128 строками;
переполнение даёт явный отказ. Никакого provisioning, approval, sweep или DDL.
Запись использует прежние lifecycle/edit_policy, access-preview и issue_access.

## Риски и проверки

- Подмена target, OWNER/API-key, CSRF/Origin, stale MFA: повторно проверяются
  сервером; context не является авторизацией issue. Несуществующий/чужой binding404.
- Версии Account/Identity/profile/access/source/budget: берутся из snapshot,
  unsafe JS integers блокируются. Устаревший preview не обходит writer CAS.
- NULL наследует тариф,0 явно запрещает расход; число исследований — lifetime
  total, envelope — новый период. Spent/reserved/history не сбрасываются.
- CU вводятся десятичной строкой до6 знаков, без float conversion; expired CU
  отдельно, новое credit явно, expiry=конец периода, купленные CU не меняются.
- Source capacity/shared availability, все UTC-месяцы и366d проверяет сервер.
  Preview не резервирует общую ёмкость. При переходе месяца нужен новый snapshot.
- Каждое изменение inputs/source/context сбрасывает preview и confirmation.
  После сетевого/5xx/неверного receipt controls заморожены; retry повторяет
  ровно сохранённую команду и key. Уход с target отбрасывает late UI responses.
- Suspended/closed/revoked/locked/busy/uncertain не исправляются формой.
  MULTI требует отдельного account-bound подтверждения, source — shared ack.
- Новая HTML таблица не нужна: profile/funding/preview используют definition
  lists; неизвестные scientific table guards не ослабляются.

## Поставка и эксплуатация

TDD UI/client/native до runtime изменений; strict native runner с обязательным
ARP-05, отсутствие DSN/empty/skip не PASS. Exact route delta и AUTH00/01/proxy,
исторические allowlists, local_gates/CI обновляются без расширения wildcard.
Обе Next production builds и renderer build. ZIP task-only по files.txt,
полный worklog14, CRC/byte parity/SHA256. Commit/push выполняет тимлид.

Новые DDL/секреты/автоактивация/автофинансирование не нужны. Нужен coherent
release3 images по regular_release/08_december_2026.md, preserving ordered inputs,
UDS, compatible ARP-04 baseline и8 uncertain. Реальная выдача требует отдельного
операционного согласования ёмкостей/UTC окна источника; тестовые лимиты на VM
не переносятся. PGV13/14 certification этим этапом не объявляется.

Контракт DTO вынесен в profile_context_contract.py: AUTH01 contract-only
requirements не включают runtime credentials/argon2/scientific stack. Изолированная
проверка сначала воспроизвела ModuleNotFoundError argon2 через импорт service;
после разделения generate/check,26 unit и Windows locale parity проходят в
чистом минимальном venv без расширения requirements.
