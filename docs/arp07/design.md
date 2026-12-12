# ARP-07 — TDD, security и регрессии

База: `1d62a1472feae806b03eff016a33b839f62297d6`, 12.12.2026.
Проектирование до реализации. Отдельное detached дерево; commit/push запрещены.

## Цель и точки изменения

Проверить §8 `spec_admin_personal_access_plan.md` на disposable PostgreSQL,
через реальный ASGI app/lifespan, HTTP auth/MFA/CSRF и перечитывание durable rows.
Новый непустой корпус `tests/integration/test_arp07_regressions.py` обязателен
в `scripts/admin_resources/verify_postgres.py`; локальный unit-гейт проверяет,
что отсутствие корпуса/DSN, skipped/failed/zero tests не превращаются в PASS.
Существующий CI запускает этот runner на PostgreSQL16/18; новый workflow не нужен.

| Риск | Новая проверка и существующая опора |
| --- | --- |
| Истёкший trial выглядит продлённым после edit-policy | HTTP отказ до issue, immutable trial/scopes/lots/history; затем новый login/upload/EDA и перечитанный расход |
| Обход named authority | issue/preview/edit: anonymous, owner, API key, MFA, Origin/CSRF, revoked admin; ARP-02/03/06 регрессии |
| Потеря ответа/два администратора | HTTP replay без дублей, changed-payload conflict, distinct named admins/CAS, повторная авторизация до receipt |
| Частичный commit | PostgreSQL fault на mandatory audit и последней записи receipt, snapshot всех бизнес-таблиц, успешный retry |
| Истечение/ограничение funding | конец полуоткрытого периода, paused/expired/exhausted source, отсутствие fallback в legacy, sibling isolation |
| Снятие чужой блокировки | Identity/membership/Account/wallet не оживают от edit; issue отвергает запреты |
| Потеря ресурсов/истории | spent сохраняется, старые lots/purchased/refund/uncertain не исправляются; ARP-04/ADMIN-RESOURCES native |
| Неодинаковые consumers | current context/session/API key/upload/worker admission/publication используют authoritative policy; revoked SID не оживает |
| Ложный PNG PASS | queued job недостаточен: worker publication, ready row и HTTP download с hash/bytes; transport double явно маркируется |

PNG protocol-double проверяет admission/worker/storage/HTTP download, не pixels,
SSR/Chromium sandbox и не PGV13/14 certification. Отдельные существующие native
renderer проверки и прошедшая VM-приёмка не подменяют новый ARP-07 evidence.
Никаких production DB, секретов, тестовых выдач на VM или обновлений старых SQL.

## Порядок

1. RED: unit-контракт требует ARP-07 suite в strict runner, запуск исходного runner.
2. Добавить native сценарии и запустить их на текущем runtime. Негативные состояния
   — часть passing security tests, не выдаются за отсутствие реализации.
3. Исправлять runtime только при воспроизводимом дефекте; сохранять RED/ GREEN.
4. Проверить обязательность native evidence, общий admin/auth19 native corpus,
   unit/UI gates, фактический ASGI `check_routes`, inventory/registry parity,
   обе оболочки и renderer build. Полные CI/PG18/VM результаты не выдумывать.
5. Worklog15 с сохранением всей истории; ZIP только changed/new файлов,
   manifest/CRC/byte parity и проверка применения на чистую базу.

При test/docs-only поставке VM образы не пересобираются. Если найдён runtime
дефект, AUTH00 fingerprints и coherent API/web/renderer release обязательны.
