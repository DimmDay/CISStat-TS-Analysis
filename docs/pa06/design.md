# PA-06 — регрессия и поставка

База e07750cd85a8c222dfaff5768e16ce79e6ef70fb, spec_personal_account.md §15–18.
Все 50 baseline GitHub workflows завершились success (отдельная историческая
проверка SHA, не подмена новых локальных evidence). PA00–05 и CI fix в базе.

1. Матрица AC-01…AC-33: явные ссылки на исполняемые unit/native/browser proofs,
   без объявления UI mocks доказательством wallet/claims/expiry authority.
2. TDD дополнений: whole-document overflow на 320/768/1440, реальные обе темы,
   keyboard/Back/Forward/reload, no-mutation badges, no-touch/clock skew,
   stale response/POST uncertainty, existing roles/Account/select/demo/history.
3. AC32 закрывает предыдущее ограничение PA05: responsive headers/module menu,
   закрытая ProgressDrawer исключена из layout/focus при сохранении DOM/state.
   Десктопные классы/ссылки/команды и legacy ADMIN guards сохраняются. Нельзя
   маскировать проблему overflow-x:hidden на body или ослабить browser assertion.
4. Один строгий PA06 verifier проверяет completeness matrix/proof IDs и
   фактические report statuses. Native — fresh loopback PostgreSQL, existing
   AUTH19+PA00–05, ресурсы/claims/wallet/expiry в собственных suites без skips.
5. Source freeze перед full default local_gates. Node22 как CI (PGV1314 требует
   full internal pipeline с renderer/typecheck/обеими Next builds), отдельный
   AUTH00 INDEX, actual routes и AUTH01. Проверить clean AUTH19 dependency
   boundary, не тянуть scientific runtime в light unit jobs.
6. Task-only ZIP, paths/manifest/source hashes, worklog и подробный VM runbook
   coherent API/web/renderer: новый SHA после teamlead commit/CI, capture/IPC/
   candidate/A-B/drain/apply/acceptance/rollback. VM/secret access не выполняется.

Риски: смешать старый CI с новым PASS; выдать panel-only layout за document;
потерять native test collection/очистку; source drift во время gates; истолковать
snapshot как admission; скрыть skips/ошибки fake PASS. Evidence содержит scope,
версию инструментов и границы среды. Изменения authority/лимитов/DDL не нужны.
