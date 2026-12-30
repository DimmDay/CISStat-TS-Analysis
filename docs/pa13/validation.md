# PA-13 · фактическая валидация

База **0d11c68af581b61f3b543f0ec99761a3e9762845**, tree `54561eacad4014cab610390faf895a7d20f377db`; тимлид подтвердил VM на PA-12. Агент VM/секреты не трогал, commit/push/Actions не выполнял.

| Проверка | Результат | Протокол scripts/pa13/protocols/ |
| --- | --- | --- |
| PostgreSQL: полный административный контур | 115/115 PASS, без skips | native-full.txt |
| PostgreSQL: финальные решения по удержаниям | 13/13 PASS, без skips | native-green.txt |
| PostgreSQL: финальная выборка и история за пределами 50 удалений | 1/1 PASS, 51 реальная операция | native-history.txt |
| Release orchestration/probe | 21/21 PASS | release-green.txt |
| Контракт обязательного native gate | 10/10 PASS | native-gate-contracts.txt |
| UI AdminHoldDecision, AdminOperationList, AdminResources | 30/30 PASS | ui-green.txt, полный Jest |
| Сборки embedded/standalone | обе PASS | builds.txt |
| Настоящие собранные оболочки: 320/1440, light/dark | 8/8 PASS | browser.json, browser.txt |
| Полный Jest | 3867 PASS, 343 suites, 0 failures; 2 baseline pending | jest.txt |
| Renderer build и typecheck обеих оболочек | PASS | typecheck-renderer.txt |
| Восемь выбранных гейтов | все PASS | summary.json, gates.txt, gates/*.txt |

Профиль: pgv-png-overflow, admin-resources, auth19, auth11, auth06, auth01, auth00, personal-account. Admin-resources/auth19/AUTH00 перепроверены после исправления количества обязательных native suites в unit fixture (9→10) и финализации источников. После обновления pin43 отдельно повторены inventory --check и INDEX parity: auth00-final.txt. Гейты не ослаблены: отсутствие нового hold-decision suite отдельно запрещено тестом. Финальный отчёт гейтов составной, не заявляется единый полный local_gates. Native full повторён на финальных источниках после явного резервирования номера0043; все115 сценариев обязательны, без skips. Привязка tenant/subject и порядок истории дополнительно проверены отдельными native прогонами. Source-only auth06/auth19 не подменяют их отдельный live PostgreSQL; здесь native доказательства относятся к административному контуру.

TDD RED сохранён: native-red — 8 ошибок отсутствующего модуля; ui-red — 1 новый failing case при 9 прежних PASS; release-red — старый probe ошибочно допускает готовность только 0042. GREEN подтверждает закрытие слота CU0 после удаления исследования, возврат/полный расход/сохранение accrued CU, source-aware postings без повторного освобождения, обязательный риск/причину/CSRF, CAS/replay/concurrent commands, audit rollback, immutable receipt, отказ late result и отсутствие повторного расхода при late stop. Проверена привязка legacy tenant и 0043 readiness/probe без DDL в HTTP.

Browser использует fixture HTTP, настоящий backend подтверждается PostgreSQL отдельно. Проверены отключённое действие до 0043, zero-CU и явный финансовый выбор, сохранение квитанции при failed refresh, 409 в диалоге, unknown POST→только GET, история и отсутствие overflow. Это не production acceptance datasetup.ru. Docker switching проверен doubles; настоящий VM apply не выполнялся.

AUTH00/actual API/proxy/registry: один новый POST, одна новая storage boundary, всего 301 API / 305 bindings / 699 entries. Старые API semantics сохранены; отдельный PA13 review фиксирует новую authority и расширение существующего release boundary. 42 старых SQL-файла и frozen PA08/PA11/PA12 побайтно сохранены. Реальные INDEX четырёх worktree не менялись (AUTH00 — отдельный временный INDEX); worklog16 только дополнен; git diff --check PASS.

Для приёмки на VM обязательны новый coherent bundle, автоматическая аддитивная0043 до up, ready обоих уровней, HTTP и ручная проверка конкретного ненужного удержания. Выполненные здесь тесты не объявляют production-изменения применёнными.
