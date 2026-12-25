# PA-06 — матрица приёмки

База `e07750cd85a8c222dfaff5768e16ce79e6ef70fb`. Машинные связи и исходные критерии:
`scripts/pa06/acceptance.json`. Итоговый статус и фактические counts:
`scripts/pa06/verification.json`; verifier завершается ошибкой при неполной
матрице, неисполненном proof или красном итоговом прогоне.

| AC | Сценарий | Исполняемые доказательства |
| --- | --- | --- |
| AC-01 | Нажать «Вход» без сессии в обеих оболочках | `packages/ui/components/pa00-account-baseline.test.tsx`; `packages/ui/components/pa03-personal-account.test.tsx`; browser `pa04` |
| AC-02 | Внешний и внутренний MONO | `packages/ui/components/pa03-personal-account.test.tsx`; `auth19:test_overview_wire_no_touch_and_real_numbers`; browser `pa04`; `native-internal` |
| AC-03 | Активный MULTI | `packages/ui/components/pa04-projection.test.tsx`; browser `pa04` |
| AC-04 | Авторизованный ADMIN и прямые admin/login/MFA-потоки | `packages/ui/components/pa00-account-baseline.test.tsx`; `auth19:test_named_admin_mfa_and_participant_refusal`; browser `pa04` |
| AC-05 | Главное меню «Демо» | `packages/ui/components/pa00-account-baseline.test.tsx`; browser `pa04` |
| AC-06 | Кликать бейджи, reload, Back/Forward | `packages/ui/components/pa03-personal-account.test.tsx`; browser `pa04` |
| AC-07 | Явно выбрать Account | `packages/ui/components/pa03-personal-account.test.tsx`; `auth19:test_password_selection_preserves_absolute`; browser `pa04` |
| AC-08 | Выбор с password, email/passwordless, OIDC | `auth19:test_email_rotation_preserves_mfa_and_family`; `auth19:test_oidc_rotation_preserves_family`; `auth19:test_password_rotation_preserves_family` |
| AC-09 | OWNER/MEMBER одной команды | `packages/ui/components/pa04-projection.test.tsx`; `packages/ui/components/pa04-wallet.test.tsx`; `auth19:test_owner_member_share_resources_without_owner_detail`; `auth24:test_owner_read_full_member_usage_only`; browser `pa04` |
| AC-10 | Parent budget меньше собственного | `auth12:test_common_sponsor_across_accounts_and_grant_atomic` |
| AC-11 | Есть reserved/uncertain/expired/refund_pending | `auth12:test_running_release_forbidden_and_no_lease_refund`; `auth24:test_refund_hold_is_visible_in_projection` |
| AC-12 | Повторный login и новый период | `packages/ui/components/pa04-projection.test.tsx`; `auth19:test_new_access_period_keeps_old_trial_historical`; `auth24:test_relogin_never_creates_a_second_wallet` |
| AC-13 | Ноль, unlimited, отсутствующий provisioning, 503 | `packages/ui/components/pa03-personal-account.test.tsx`; `packages/ui/lib/personalAccount.test.ts`; browser `pa04` |
| AC-14 | Большое micro-CU и 0.000001 CU | `packages/ui/components/pa04-wallet.test.tsx`; `packages/ui/lib/personalAccount.test.ts`; `auth19:test_overview_precision_beyond_js_safe_integer`; browser `pa04` |
| AC-15 | Лимит строк, file bytes и DB source | `packages/ui/lib/personalAccount.test.ts` |
| AC-16 | API месяц сменился по UTC | `auth12:test_utc_month_rollover_keeps_old_postings_and_retry` |
| AC-17 | Личная проба и campaign demo | `packages/ui/components/pa04-projection.test.tsx`; `auth19:test_trial_is_record_bound_and_preserves_no_touch`; `auth19:test_campaign_window_grant_retention_are_own_and_no_touch`; browser `pa04` |
| AC-18 | Enter/resume/leave кампании | `packages/ui/components/pa04-projection.test.tsx`; `auth19:test_demo_resume_preserves_grant_and_absolute_end`; browser `pa04` |
| AC-19 | Оставить кабинет открытым | `packages/ui/components/pa03-personal-account.test.tsx`; `packages/ui/components/pa04-projection.test.tsx`; `auth19:test_repeated_reads_leave_no_side_effects_or_ddl`; browser `pa04` |
| AC-20 | Неверные часы клиента и background tab | `packages/ui/components/pa03-personal-account.test.tsx`; `packages/ui/lib/personalAccount.test.ts`; `auth19:test_no_touch_and_inclusive_idle_expiry`; browser `pa04` |
| AC-21 | Истекли idle/absolute/account/grant | `packages/ui/components/pa03-personal-account.test.tsx`; `packages/ui/lib/personalAccount.test.ts`; `auth19:test_overview_denies_expired_account_with_reason`; `auth16:test_resume_does_not_extend_expiry_or_bypass_expiration` |
| AC-22 | Демо issuance и touch | `packages/ui/components/pa04-projection.test.tsx`; `auth19:test_demo_issue_then_touch_gap`; browser `pa04` |
| AC-23 | История другого Account/tenant и подмена cursor/run_id | `packages/ui/components/pa05-runs.test.tsx`; `packages/ui/lib/personalAccountRuns.test.ts`; `auth19:test_runs_cursor_is_bound_to_account_tenant_and_filter`; browser `pa05` |
| AC-24 | Большая история | `packages/ui/components/pa05-runs.test.tsx`; `auth19:test_runs_keyset_pagination_20_then_rest`; browser `pa05` |
| AC-25 | Paused run в текущей сессии | `packages/ui/components/pa05-runs.test.tsx`; `packages/ui/lib/personalAccountRuns.test.ts`; `auth12:test_restore_cannot_claim_new_analysis`; browser `pa05` |
| AC-26 | Run после утраты сессии, history разрешена | `packages/ui/components/pa05-runs.test.tsx`; `packages/ui/lib/personalAccountRuns.test.ts`; `auth19:test_raw_restore_preserves_run_and_ownership`; `auth19:test_real_raw_restore_keeps_run_and_never_issues_analysis_claim`; browser `pa05` |
| AC-27 | Последний analysis уже потрачен этим run | `auth12:test_last_analysis_race_and_same_run_once`; `auth12:test_same_run_concurrency_claim_charged_once` |
| AC-28 | Source пропал / completed / abandoned | `packages/ui/components/pa05-runs.test.tsx`; `packages/ui/lib/personalAccountRuns.test.ts`; `auth19:test_missing_source_preserves_run_and_pointer`; `auth19:test_completed_and_abandoned_restore`; browser `pa05` |
| AC-29 | Демо без can_save_history | `packages/ui/components/pa05-runs.test.tsx`; `auth19:test_demo_current_session_rows_block_cross_session_restore`; browser `pa05` |
| AC-30 | Двойной клик, потерян ответ POST, stale Account response | `packages/ui/components/pa05-runs.test.tsx`; `packages/ui/components/pa03-personal-account.test.tsx`; `packages/ui/lib/personalAccountRuns.test.ts`; browser `pa05` |
| AC-31 | Очистка после demo expiry | `packages/ui/components/pa04-projection.test.tsx`; `auth16:test_cleanup_hold_and_uncertain_keep_data` |
| AC-32 | Light/dark, 320/768/1440, клавиатура | `packages/ui/components/ProgressDrawer.test.tsx`; `packages/ui/components/ModuleNav.test.tsx`; browser `pa04` |
| AC-33 | Gates и сборки | `full-gates-and-builds` |

## Как читать доказательства

- Jest проверяет семантику UI/DTO, точность CU, запреты и обработку отказов.
- Native suites используют настоящую PostgreSQL и существующие authority handlers:
  scope/privacy, limits/holds, no-touch/expiry, pagination, resume/raw restore.
  Новый internal MONO case также имеет отдельный `native-internal.txt`.
- Browser запускает настоящие production pages обеих оболочек, Chromium,
  light/dark, 320/768/1440, keyboard/history/reload. API-ответы здесь
  синтетические; это не end-to-end доказательство SQL или production IdP.
  PA05 перехватывает конечную страницу исследования после штатного POST.
- AC32 проверяет ширину всего document; overflow-x:hidden на body не добавлялся.
  Скрытая ProgressDrawer исключена из layout/tab order при сохранённом DOM.
- AC33: полный default local_gates с дополнительным PA06 browser, actual routes,
  AUTH00 INDEX parity, AUTH01, полный Node22 PGV1314 CI procedure, renderer,
  typecheck, обе Next production builds. Scope PGV13/14 production certification
  остаётся false; локальная процедура не заменяет VM IPC/PNG/OCR acceptance.

AC22 сохраняет известное различие DEMO-01 issuance/touch и показывает реальный
deadline. Исторический GitHub CI базового e07750c сохранён отдельно; CI нового
коммита и штатная VM приёмка выполняются тимлидом после review/commit/push.
Протоколы RED и промежуточных отказов сохранены под явными именами; они не
подменяют итоговые GREEN. VM, секреты и production deploy не использовались.
