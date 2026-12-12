# ARP-07 — матрица проверки

База `1d62a1472feae806b03eff016a33b839f62297d6`. Результаты команды и native
протоколы находятся в `scripts/arp07/protocols/`; итог — в worklog15.
Существующие suites ARP-00…05 сохранены, добавлены 19 native tests и четыре
unit-теста доказательности гейта. Все нижеуказанные native сценарии используют
новую disposable БД, migrations и production ASGI app/lifespan; HTTP auth,
CSRF, MFA и доменные writers не подменены. Это ASGI HTTP transport, а не
внешний production сервер. PostgreSQL и PNG protocol-server работают через TCP
loopback. Случайные UUID/ключи/почта — только тестовые.

## Обязательные сценарии §8

Имена без пути относятся к `tests/integration/test_arp07_regressions.py`.

| Требование | Фактический oracle |
| --- | --- |
| Истёкший trial → диагноз → профиль → новый допуск → исследование | `test_expired_trial_red_then_funded_access_research_png_and_reread`: два HTTP403 до issue (включая edit-only), read-only preview, receipt/replay, новый login, HTTP upload/validate/stats, durable claim и spent10→11 |
| Account active, прежний grant expired | `test_active_account_expired_legacy_grant_is_not_repaired_by_policy_edit`: login200, upload403 budget_scope_inactive, нет head/изменения ресурсов |
| Total cap не обнуляет прежний расход | Сценарий выше и прежний `test_admin_resources.py::test_exhausted_personal_trial_10_to_20_and_future_api`: новая ёмкость и spent сохраняются, HTTP workload расходует обычный budget |
| Старые lots не оживают, кредит выдаётся явно | `test_zero_new_credit_keeps_expired_and_purchased_lots_unchanged`: expired promotional, spendable purchased, реальные refund/dispute wallet holds, прежние postings; новый период без credit не меняет ни одну строку; refund/dispute saga tables перечитываются, но новый provider refund/dispute order этим тестом не создаётся |
| Parent недостаточен/paused/не покрывает срок | `test_parent_capacity_pause_and_expiry_refuse_preview_and_issue_without_sibling_effects`: HTTP409 и неизменный снимок для preview и issue, sibling без нового head; прежний ARP-04 проверяет approval/calendar budgets |
| MULTI/несколько Account | `test_multi_requires_bound_ack_and_does_not_change_other_account`: missing/foreign ack422, explicit bound issue, eligible account list, selected login, sibling row unchanged |
| Membership/Identity/Account/wallet не разблокируются профилем | Новые `test_revoked_membership_refuses_policy_and_issue_without_repair`, `test_inactive_identity_refuses_policy_and_issue_without_repair`, оба `test_prepared_profile_cannot_unlock_*`; прежний ARP-03 отдельно проверяет closed terminal/foreign target и restore |
| Audit/любая поздняя запись атомарны | `test_mandatory_audit_fault_rolls_back_all_period_effects`, `test_last_receipt_write_fault_rolls_back_all_period_effects`: PostgreSQL trigger fault, HTTP503 без приватного текста, полный бизнес-снимок + outbox/key rows равен прежнему; retry/replay200 |
| Replay/CAS/конкурентные администраторы | `test_lost_response_replay_payload_conflict_and_revoked_admin`, `test_distinct_named_administrators_compete_on_period_cas`: 200/409, одна period/credit/audit; прежний ARP-04 проверяет simultaneous same-key replay |
| Sessions/keys/контекст согласованы | `test_renewal_updates_session_and_existing_api_key_policy_without_reviving_old_sid`: prepared policy не применяется, renewal меняет me/caps, старый SID401, sibling SID200, новая сессия и прежний API-key одинаково запрещают oversized upload |
| Worker admission/publication повторно проверяют источник | `test_source_pause_after_admission_blocks_worker_claim_without_publication` и `test_source_pause_after_claim_blocks_publication_and_keeps_hold`: funding_not_approved, callback publication не выполняется, holds/jobs/documents не меняются |
| Точная граница времени | `test_new_period_exact_end_refuses_session_login_and_upload_without_fallback`: me за1µs до ends_at200; в точности ends_at нет входа/upload, даты immutable, fallback в expired legacy отсутствует |
| Старые uncertain/holds сохраняются | `test_eight_uncertain_workers_and_holds_block_renewal_without_release`: восемь реально admitted/claimed/uncertain render workers, concurrency reserved8; renewal409 access_transition_busy, весь снимок неизменен; прежний ADMIN-RESOURCES проверяет безопасное увеличение slots |
| PNG и ранее доступные исследования | Первый сквозной тест требует worker completion, durable document ready, HTTP download с exact content hash; после второй period новый login скачивает прежний документ, прежняя scientific claim сохранена |

PNG bytes выдаёт ограниченный protocol double существующего V01 page-set
контракта. Production admission, worker authority/publication, validators,
durable stores и HTTP download настоящие. SSR/Chromium/pixels/UDS sandbox
этим тестом не сертифицируются; PGV13/14 certification отдельна.

## TDD и гейты

`red-gate.txt`: исходный strict runner не требует ARP-07, новый unit падает.
После включения suite — GREEN. Ранний выход при первой пустой suite сохраняет
прежние guards и не маскирует отсутствующие ARP-00…05. Старый mock skipped-test
обновлён на восемь suites; skipped/zero/failed по-прежнему FAIL.

`red-missing-access.txt`: **тот же** сквозной тест на fresh PG с
`runtime_enabled=False` в trusted fixture. Истёкший trial остаётся закрытым,
edit ничего не продлевает; GREEN-oracle закономерно падает на
access_resources_not_ready. Runner принимает только одну конкретную assertion
failure, не import/setup error, skip или unrelated failure. Это контролируемый
RED отсутствующего допуска, не сообщение о найденном production дефекте.
С runtime activation этот же сценарий входит в строгий GREEN native corpus.

`scripts/arp07/run_local_postgres.py` — опциональный Linux/macOS dev runner с
pgserver, всегда создаёт новый TCP-only cluster и останавливает его в finally.
CI использует штатный сервис PostgreSQL16/18 и не требует pgserver. Windows
использует обычный strict runner с disposable CISSTAT_AUTH_TEST_DSN.

Новых/удалённых URL нет; все687 entries и policy semantics совпадают с базой.
AUTH00 reviewed source fingerprints включают новые тесты/runner; AUTH01 DTO/TS
и proxy allowlist не меняются. Маршруты проверяются фактическим ASGI OpenAPI.

Runtime sources, migrations и Docker COPY inputs этой поставкой не меняются.
Новый image rollout на VM для ARP-07 не нужен; действующий ARP-06 bundle,
baseline и volumes сохраняются. Новые production periods/credit/approval,
DDL и recovery старых holds автоматически не выполняются.
