# PA-00 — проект до реализации, 22.12.2026

База aeff3749815b2b48a6f998d4ed25180068645f7e, spec_personal_account.md §14.
Объём: воспроизводимый baseline и отказные сценарии; runtime/API/UI/DDL не
меняются. Никаких PA-01/02 endpoints, фиксов expiry/select или нового кабинета.

1. Версионированный каталог наблюдений: id, тест, expected observation,
   invariant/known_gap и решение следующего этапа. Числа/статусы из реального
   исполнения, без токенов, UUID пользователей, DSN и production значений.
2. Реальный disposable PostgreSQL: reuse AUTH04/15/19 и ownership fixtures.
   No-touch/touch/expiry; demo issue/touch/resume; password/email/OIDC select;
   named ADMIN+MFA; current-session-only history, missing source, raw restore.
   Контролируемые SMTP/IdP и синтетические данные; claims/SQL не подменяются.
3. UI baseline обеих оболочек: текущие entry links, ADMIN AccountScreen и
   отсутствие новых tabs; PRIVATE read не считается реальным backend proof.
4. Strict native runner отвергает missing DSN, пустую/неполную/дублированную
   коллекцию, skips, failures/errors и несовпадение каталога/наблюдений.
   Его unit contracts сначала RED на отсутствующем модуле/каталоге.
5. Включить units в существующий auth19 (Linux/Windows), native suite в его
   существующий strict PostgreSQL16/18 runner. Jest подхватывает UI автоматически.
   Отдельный workflow и дублирование общих AUTH suites не требуются.
6. AUTH00 source review/fingerprints, actual check_routes, ARP08, builds,
   task-only ZIP с manifest, решениями и worklog. Изолированный Git INDEX;
   никаких commit/push, VM credentials/mutations или live user data.

Ключевой риск: назвать известное расхождение «исправленным», потому что
characterization тест зелёный. Каталог явно разделяет observed и target;
known_gap — отдельный отчёт и обязательное решение, не желаемый инвариант.
Если последующий согласованный fix меняет наблюдение, обновляются каталог,
решение и тест одновременно, запрет/проверка не удаляются ради PASS.
Новые будущие readers должны быть no-touch; текущий touch документируется.
