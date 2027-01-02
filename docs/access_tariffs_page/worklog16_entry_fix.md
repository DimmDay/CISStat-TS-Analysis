<!-- ACCESS-TARIFFS-PAGE-20270102-FIX -->
## Task ID: ACCESS-TARIFFS-PAGE-FIX — доводка обозреваемых базлайнов после локальных гейтов, 02.01.2027

Прогон local_gates на машине оператора дал 5 красных шагов (pgv-png-overflow,
admin-resources, pgv16, auth19, personal-account) при 45 PASS. Первопричина одна:
реализация ACCESS-TARIFFS-PAGE добавила обозреваемую запись page:standalone:/pricing
в AUTH-00-инвентарь и исключение в реестр PGV-00, но пинненные «reviewed»-базлайны
дельты не были доведены. Ни один красный шаг не связан с логикой страницы; весь код
страницы, бейдж главной, роуты и Chromium-верификация из impl-записи не менялись.

Исправления по шагам (все — доведение базлайнов, код не тронут):
1) pgv-png-overflow: scripts/pgv_png_overflow/check_routes.py — в EXPECTED_ADDITIONS
   добавлен "page:standalone:/pricing" (статическая страница без API, policy ui.page,
   effects [navigation]; комментарий с датой ревью). validate_changes на реальных
   константах модуля: added ровно 16 обозреваемых маршрутов, удалений нет,
   семантические поля сохранены. ASGI-часть (auth06 actual) — 301==301,
   registry_bindings 305 — подтверждена оператором в логе до упавшего assert.
2) admin-resources (ARP08): docs/arp08/contract-baseline.json —
   inventory_entries_sha256 обновлён b8e33937… → 1295ded2… (канонический sha256 по
   scripts/arp08/verify.canonical инвентаря с +1 записью страницы). Значение совпало
   с фактически вычисленным в логе оператора — перекрёстная сверка машин сошлась.
   test_arp08_delivery: 6 ok.
3) pgv16: причина — reason_class "info_content" исключения PricingPage не входит в
   закрытый каталог KNOWN_REASON_CLASSES гейта. Каталог НЕ расширялся (сознательно:
   расширение закрытого каталога — отдельное ревью); исключение переведено на
   обозреваемый класс "controls" (контентные таблицы/блоки интерфейса — семантически
   точный существующий класс) в config/visual_registry.json, TS-твине
   visualExportRegistry.ts и комментариях двух оракулов; причина exclusion'а
   сохранена честной. registry_version не менялся: FNV-хеш считается только по
   sites, exclusions в версию не входят. coverage_gate.py — PASS;
   unittest test_pgv16_coverage_gate — 14 ok (в т.ч. pristine-зелёность и
   тампер-оракулы). «total_sites: 97 != 92» в логе — намеренный тампер
   test_main_exits_nonzero_on_violations (шаг пройден), к репозиторию отношения
   не имеет.
4) auth19: test_auth19_pa02_http.py — пин 699 → 700 с комментарием (PA-13 +
   ACCESS-TARIFFS-PAGE). docs/pa08/contracts-baseline.json — legacy_entries_count
   692 → 693, legacy_entries_sha256 43790c43… → c465216b… (legacy включает новую
   страницу; вычисление воспроизведено 1:1 по логике теста, replaced_entries
   PA-12/PA-13 сверены). BASELINE_SHA256 в test_auth19_pa08_admin.py обновлён
   939b66aa… → d3216e29… — повторное ревью зафиксировано комментарием в тесте
   (ревьюируемое изменение одобрено: страница входит в утверждённую постановку).
   auth19-discovery: 118 ok; test_auth19_pa08_admin: 5 ok.
5) personal-account: scripts/pa06/windows_locale_check.py — зелёный транзитивно
   (auth19 под cp1251/cp1252: 118 ok × 2, exit 0).

AUTH-00: source_fingerprints 7 изменившихся пинненных файлов перевязаны штатно
inventory.py --write (ровно 7 замен, counts без изменений: api 301, page 46,
700 записей), --check зелёный, unittest test_auth00* — 73 ok. Jest по изменённым
оракулам (visualExportRegistry.coverage/pgv00fix, heading-indigo-calibration):
3 suites, 35 passed. Гигиена: в рабочем клоне разработки случайно оказались удалены
два unstaged-файла app/upload/page.tsx (не входят в поставку, files.txt impl-ZIP
это подтверждает) — восстановлены из git; в поставку fix не включены.

Поставка: CISStat-ACCESS-TARIFFS-PAGE-FIX.zip поверх impl-ZIP (13 payload-файлов +
files.txt + package-manifest.json, побайтная сверка read-back). ВМ: пересборка
только образа web (API не менялся). Секреты ВМ не читались; commit/push/Actions
не выполнялись. Границы: закрытый каталог reason_class не расширялся; личный
кабинет, API и миграции не затронуты.
