<!-- PA08-ADMIN-RESEARCH-20261228 -->
## Task ID: PA-08 — исследования администратора, 28.12.2026

База ca0c4c790151f8715ec39af03272108f5d505083, отдельный detached worktree.
Предыдущие незакоммиченные поставки сохранены; commit/push не выполнялись.

/admin: шесть карточек, desktop 2×3, mobile один столбец. Добавлены
«Исследования админа» (/admin/research) и «Аккаунт и команда» (/account).
Обе оболочки используют AdminGate и общий AdminResearchScreen.
На странице переиспользованы ResourceOverview и PersonalAccountRuns:
ресурсы/резервы/возможности, «Сроки доступа и сессии»,
«Исследования аккаунта», фильтры/страницы, история, продолжение,
workspace save/restore, raw restore и подтверждаемое удаление PA-07.
Добавлены новое исследование, обновление/retry, переходы к управлению и входу.
Смена контекста и ошибки снимают старый snapshot; сетевого polling нет.

Новых API/DTO/SQL/прав/ENV/зависимостей нет. AUTH00: две новые UI-page записи,
298 API / 302 bindings / 694 entries. Старые entries совпадают с базой.
Closed route gates обновлены точным набором; ARP08 pin изменён только для
двух UI entries, SQL/wire неизменны. Реальный ADMIN/MFA проверен на собственном
workspace lifecycle и отказе для другого Account без списания ресурсов.
Проекция остаётся read-only/no-touch; HTTP verifier сохраняет старую idle-семантику.

Проектирование: docs/pa08/design.md. Протоколы: scripts/pa08/protocols/.
Проверки и их границы: docs/pa08/validation.md. ZIP — только PA-08 delta.
Для VM требуется штатный согласованный релиз по docs/pa08/vm-release.md
после ручного commit и зелёного CI. VM-действия и доступ к секретам не выполнялись.
