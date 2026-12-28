# PA-07 — жизненный цикл исследований

Дата: 28.12.2026. База: `178f1c3021b6ce0e7ef4ac4a1872eb43e47b106f`.

Задача: сделать продолжение существующей истории, явное сохранение рабочего
состояния и удаление доступными из кабинета, сохранив ownership/CSRF/claims.
Контракт: spec_personal_account.md §11.5; API + UI + миграция0041.

## Поведение

1. Безопасные исторические ID не отключают кнопки из-за старого RUN-XXXXXXXX
   frontend-регулярного выражения. Сервер по-прежнему проверяет владение.
   Начальное enabled-состояние проверяется тестом; конкретный дефект VM без
   её DOM/runtime/ID не объявляется воспроизведённым.
2. Открыть/Продолжить текущей сессии и raw restore сохраняют прежние пути.
   Новая кнопка «Продолжить исследование» пробует последнюю живую сессию,
   затем сохранённый workspace; потерянное состояние даёт409. Fallback на
   исходник — отдельное подтверждаемое решение пользователя.
3. «Сохранить исследование» в кабинете и «Прогресс» сохраняет полный набор
   сериализуемых полей AnalysisSession и DataFrame отдельно от TTL-сессии.
   Это явное сохранение; автоматического сохранения при смене датасета нет.
4. Удаление — закрытие рабочего контура. Payload workspace удаляется;
   tombstone/ledger/accounting/документы по своей retention/shared sources
   остаются. OWNER удаляет записи Account, MEMBER только авторские.
5. Диалоги доступны в viewport, фокус возвращается, Escape/Отмена работают;
   неизвестный результат записи не провоцирует автоматический повтор.

## Точки реализации

- `apps/api/research_workspace.py`: строгий JSON codec, типы/точность,
  актуальность context/revision, run-lock, save/restore/delete.
- `apps/api/migrations/0041_research_workspaces.sql`: JSONB/workspace/tombstone,
  запрет resurrection и изменения квитанции удаления. Старые SQL не меняются.
- `apps/api/research_runs.py`: Memory/Postgres list/get исключают tombstones;
  Postgres trigger и Memory batch/upsert запрещают восстановление записью.
- `apps/api/routers/progress.py`: три browser-only команды под ScientificRoute.
- `apps/api/ownership.py`, `workers/authority.py`: старый pointer и поздняя
  выдача/публикация worker не обходят tombstone/переключение сессии.
- `PersonalAccountRuns.tsx`, `ResearchActionDialog.tsx`, `ProgressCheckpointBar.tsx`:
  доступность, подтверждения, сохранение, точные ошибки409 и сверка после сбоя.
- AUTH00 policy/inventory, AUTH01 registry/DTOs, proxy allowlist и точные
  route-delta gates: ровно3 новых маршрута, старые семантики сохранены.
- API runtime marker + regular release guard: запрет несовместимого rollback
  после первой сохранённой/удалённой записи.

## Риски и проверки

| Риск | Решение и проверка |
| --- | --- |
| Чужой Account/tenant, подмена cookie/ID | Existing named AUTH11/object gates + native HTTP404 |
| CSRF удаления/сохранения | Existing ScientificRoute/session verifier; native HTTP403 до записи |
| Действующее задание или uncertain | Authority query под run-lock + session job hints; native409 |
| Поздняя запись после удаления | Row-lock + неизменяемый tombstone + trigger; конкурентный native тест |
| Потеря преобразований/float/dtypes | Typed strict JSON, roundtrip тест; никаких pickle/default=str |
| Устаревший snapshot | context/revision binding;409 до новых сессий/изменений |
| Новый claim/списание при продолжении | Нет billing-admission/fit; прежний run_id, ledger/outbox batch |
| Нет исходника, но есть сохранённые данные | Workspace не зависит от файлового слоя |
| Общий fingerprint | Ни один исходный файл не удаляется командой одного run |
| Ошибка после POST | Неопределённый результат → явная сверка, без автоповтора |
| Старый API после удаления | Read-only preflight до/после stop + contract marker |

Ограничения: не восстанавливаются ранее утраченные до сохранения вычисления;
исполняемые модели и внешние временные ресурсы не сериализуются; лимит64МиБ,
неподдерживаемые типы/индексы отклоняются явно. Физический purge отдельный.
VM/production/полная PNG-сертификация в локальные проверки не входят.
