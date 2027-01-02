# CISStat TS Analysis — Worklog

---  

## Task ID: Forecasting scientific export audit, 19.12.2026

База: `9e87498ffbc749153ca0ae78dfd6b2eec462fd48`, отдельный detached worktree.
Старые checkout/main и реальный INDEX сохранены. Commit/push и VM-действий нет.

### Результат

Проверены все 7 научных видов модуля «Прогнозирование» в 3 профилях.
Найдены неограниченные по ширине карточки и разрыв label/value при пагинации;
кнопки также теряли identity показанного ответа и могли экспортировать latest.

- Веер чувствительности печатается новой версионированной структурированной
  таблицей: вся комбинация, полные параметры, конечное значение, число шагов.
  Длинные ячейки продолжаются по строкам/листам штатным ReportTable, без
  уменьшения шрифта, clipping, пропуска данных или повышения лимитов.
  Усечение самого расчёта явно подписано. Единица конечного значения остаётся
  unknown, если не объявлена в срезе; безразмерность служебных счётчиков не
  переносится на прогноз. Python/TS/renderer проверяют точный
  состав новой формы. Старые снимки не получают новую табличную проекцию.
- Legacy-карточки ограничены шириной поля, длинный текст переносится,
  label/value пагинируются вместе. Все остальные правила платформы сохранены.
- Все 7 кнопок используют показанный ответ, historical detail восстанавливает
  identity без пересчёта науки. Идентификаторы sensitivity и chart/accuracy
  разделены. Панельные виды и выбранная D12-сверка используют свои артефакты.
  Без matching identity печать disabled; штатные CAS/права не обходятся.
- В обеих точках экспорта графика действует стандартный селектор профиля.
  PNG одного листа остаётся `.png` / image/png; несколько листов — `.zip` /
  application/zip с metadata/manifest, без ложного расширения PNG.
  Сообщение Forecasting поясняет ZIP с листами. PDF не рекламируется.
- CSV/JSON выпуска и audit сохранены; панельный CSV экранирует имена с
  запятыми/кавычками/переводами строк и сохраняет 0/отсутствие интервалов.
- Print identity builder поднят до visual_exports/10, чтобы новая форма не
  переиспользовала старый immutable print input. Старые jobs/holds/CU не менялись.

### Проверки

RED сохранён для отсутствующей геометрии/атомарности карточек, отсутствующего
табличного presenter и отсутствующего response identity контракта; затем GREEN.
В `svis-modeling` включены 24 HTTP/lifecycle теста и unit/SSR/UI проверки.
21 комбинация проходит freeze → V01 → job → controlled archive → worker →
скачивание → MIME/расширение/signature/sidecar → идемпотентный повтор.
Отдельно проверены ZIP нескольких листов и protected AUTH13 child/publication.
Фикстура сравнения охватывает 3 выпуска (верхняя граница UI).
Итоговый verify: 26 unittest, 21 SSR, 9 отрицательных контролей; pytest —
24 теста и 3 subtests. Вспомогательные функции сборки кейсов не собираются
pytest как отдельные тесты с несуществующей фикстурой self.
Controlled PNG пустые, не являются свидетельством визуального качества.

21 wire проходит compiled SSR + TS schema, ячейки веера собираются обратно
без потерь, 9 отрицательных проверок композиции отвергаются. D12: 63 pytest PASS.
AUTH00: те же 687 IDs, guards/policies/effects/dependencies без семантического
изменения; сдвинулись только две evidence-строки D12 (route-review.json).
check_routes и ARP08 прошли. Temp INDEX parity прошёл, реальный INDEX не изменён.

Итоговые отчёты гейтов/сборки и точные количества приложены в protocols.
Общий Jest: 332 suites / 3746 tests PASS; 1 suite / 2 исторических p10cert
RED-evidence tests остаются skipped (новых skip нет). Обе проверки TypeScript
и обе production web-сборки прошли. После финальных правок backend/фикстур
PGV source-fenced проверка повторно прошла на итоговых картах (все 10
проверок: зависимости, renderer, pytest, print-Jest, typography, CP1252,
routes, inventory, оба typecheck и обе production web-сборки).
Полный sealed отчёт и исходные evidence приложены в protocols; это host
CI-проверка, не native/VM-сертификат.
В строгий print-Jest inventory добавлен один тест, ожидаемый denominator 441.
Каталог новой формы явно копируется в API/web образы; renderer уже копирует
весь config/. Это проверено отдельным RED/GREEN тестом Dockerfile-контракта.

### Ограничения, обнаруженные при проверке

**Конкретный failed PNG пользователя в UI не воспроизведён настоящим Chromium.**
Кодовые отклонения воспроизведены и исправлены, но без error_code/job evidence
и native-render нельзя доказать причину именно того задания.
Штатного Chromium 143.0.7499.4 (Playwright 1.57.0/build 1200) нет; разрешённая
установка с официальных CDN завершилась HTTP 403/400. Native gate возвращает
FAIL при отсутствии браузера. Подмена браузера/успешный skip не использовались.

В svis-sheet-native добавлен native oracle всех 7 видов × 3 профилей:
реальная геометрия, 300ppi, полнота ячеек после пагинации, production PNG/ZIP
validator. A4-отказы не допускаются; для компактного профиля возможен только
штатный явный отказ по реальному лимиту. До зелёного native CI нового SHA и
UI-приёмки поставка остаётся кандидатом. VM не принималась.

Исследовательский запуск старого tests/api/test_pgv12_visual_exports.py выявил
устаревшие fake PNG (одна сигнатура и нули вместо renderer archive); этот тест
не пройден и не изменён поставкой. Новые 7-view download/lifecycle тесты
используют production assembler и валидируемые PNG/ZIP. При пробном обновлении
старой фикстуры также виден независимый отказ modeling.panel.metrics;
изменений Моделирования по этому поводу не внесено. В D12 route-test заменена
неустойчивая плоская интроспекция app.routes на зарегистрированный OpenAPI,
и добавлена проверка identity → export выбранной сверки.

### Выдача / VM

ZIP содержит только файлы текущей задачи относительно базы. Полный список:
`scripts/forecast_exports/files.txt`; дизайн, аудит и VM-runbook — в
`docs/forecast-exports/`. Пакет находится в download и upload с одинаковыми
байтами; CRC и каждый член проверены, отдельный manifest содержит SHA/размеры.

Оператор сначала review/staging/commit/push/обязательный CI и native, затем
штатный coherent API/web/renderer rollout по VM-runbook. Новых DDL/ENV нет.
Не применять base-only compose recreate или restart старого образа.

---

## Task ID: Neural runtime deployment pins

Дата: 19.12.2026 (Europe/Moscow).
База: accd34ab3e7566cf204e224160e10d9399cc152f.
Локальная ветка тимлида: fix/neural-runtime-pins-accd34a.

### Дефект и проект решения

В переданном логе сборки API нативная проверка LSTM/GRU дошла до StepLR
со step_size=100000000.0 и завершилась ValueError. Неудачная сборка получила
NeuralForecast 3.4.1 / Torch 2.16.0+cpu / pytorch-lightning 2.6.6; в действующем
API тимлид проверил NeuralForecast 3.4.0 / Torch 2.15.0+cpu /
pytorch-lightning 2.6.6. Вклад отдельного пакета не изолировался; исправление
возвращает весь проверенный работающий набор вместо разрешённых диапазонов.

В requirements-neural.txt закреплены torch==2.15.0, neuralforecast==3.4.0,
pytorch-lightning==2.6.6. В Dockerfile закреплён точный CPU-wheel
`torch==2.15.0+cpu` из официального CPU-index. Установленная локальная версия
+cpu удовлетворяет базовому требованию ==2.15.0 (проверено packaging).
Алгоритмы, параметры обучения и проверки моделей не изменены.

### Реализация и проверки

- Подготовлена отдельная чистая копия точной базы accd34a; прежние рабочие
  деревья и их изменения сохранены.
- TDD воспроизведён локально: RED — четыре ожидаемых нарушения пинов,
  GREEN — два теста прошли. Тест подключён к существующему svis-modeling
  и тем самым к его Linux/Windows CI.
- Нейроконтракт, capacity guard и пины: 97 passed.
- Python-команда svis-modeling: 103 tests, OK; полный протокол — modeling-python.txt.
- AUTH-00 check_routes: 293 фактических API-маршрута, 297 registry bindings,
  687 inventory entries; added=[], missing=[].
- ARP-08: passed=true; 7 admin HTTP routes, 32 schemas, 40 SQL-файлов.
- Все 687 полных записей inventory равны базе; политики не менялись.
  Добавлен reviewed source теста и обновлены отпечатки. ARP-08 baseline
  менять не потребовалось.
- INDEX-parity проверяется через отдельный временный Git INDEX;
  настоящий INDEX и HEAD остаются без изменений. Протокол — auth00-index.txt.
- Python-синтаксис изменённых файлов и git diff --check проверены.

### Ограничения и дальнейший пайплайн

Полный локальный набор гейтов и CI нового коммита ещё предстоят. Docker здесь
отсутствует: сборка образа, разрешение точных wheels и нативное обучение всех
пяти нейромоделей в новом образе не выполнялись. Они остаются обязательными
проверками штатной сборки; регрессионный тест пинов их не заменяет.
Закреплены три пакета, а не все транзитивные зависимости.

По решению тимлида коммиты с VM отменены после ошибки Git identity.
Поставка выдаётся ZIP только с новыми/изменёнными файлами задачи:
распаковка в локальную копию accd34a → review → явный staging → полный прогон
локальных гейтов → локальный коммит тимлида → зелёный GitHub CI → pull на VM →
штатная сборка API/web/renderer из одного clean committed tree → сертификация
и переключение по регламенту. После коммита AUTH-00 проверяется с target=head.

Исходный VM worktree и неудачный bundle сохраняются для диагностики и не
используются как источник релиза. Работающие контейнеры не переключались.
Коммитов и push при подготовке ZIP не выполнялось.

Состав: scripts/neural_runtime_pins/files.txt.
Проект решения, инструкция и протоколы: docs/neural-runtime-pins/.

---

## Task ID: Forecast chart landscape reflow — 21.12.2026

База: 93fabf47a73a022e0a0cb6d15c970f4758be7152, чистый клон main по
прямому указанию тимлида. Commit/push и VM-действия не выполнялись.

Причина по коду/SSR: frozen SVG экранного Прогноза высотой 468px
увеличивался до полной ширины печати с сохранением отношения сторон.
При ширине экрана 926px это около 1629px в A4 landscape и 1069px в figure,
без учёта метаданных/легенды/колонтитулов. Предыдущий native fixture был
плоским OOF-подобным SVG и не представлял геометрию ForecastChart.
Конкретное пользовательское задание в Chromium здесь не воспроизведено.

Решение: новые снимки forecasting.forecast.chart получают shared_chart
forecast/1 из frozen среза. Общий ForecastChart используется экраном и
печатью: print задаёт ширину, высоту plot frame и шрифт 300ppi явно,
без увеличения экранного SVG, повторного fit науки, обрезки или уменьшения
шрифтов. buildRows, история/мост/прогноз/интервал/аномалии общие.
View-scoped builder identity visual_exports/10:forecast/1 создаёт новый input;
остальные виды сохраняют /10. Исторические snapshots не переписываются.

TDD: два Python RED, затем GREEN. Renderer RED: три профильных assertion
FAIL на исходном presenter, затем четыре Jest PASS. Compiled SSR трёх
профилей PASS: сохранность source, детерминизм, фиксированный шрифт,
две отрицательные проверки. Renderer TypeScript build PASS.
Новые тесты включены в существующий svis-modeling. Native oracle использует
screen aspect 926x468, диагностирует старую SVG-ветку и требует успешную
новую форму во всех трёх профилях, включая figure.

AUTH00: все 687 entries побайтно равны базе; новые URL/guards/SQL отсутствуют.
Actual check_routes PASS: 293 API / 297 bindings / 687 entries, added/missing[].
Полные итоговые статусы HTTP/ARP08/INDEX — verification.json и protocols.

Ограничения: штатный Chromium143/build1200 не загрузился (ECONNRESET),
native/VM/content acceptance не заявлены. Обе production web builds
остановились на отсутствующем next в неполном task runtime; полный Jest,
Node22 default local_gates и GitHub CI нового SHA не заявлены.
До полного GREEN и native UI-приёмки поставка является кандидатом.

ZIP только changed/new данной задачи; состав scripts/forecast_chart_fit/files.txt.
Полный регламент/команды VM: docs/forecast-chart-fit/vm.md. Нужен coherent
rebuild API/web/renderer из одного нового clean committed SHA после CI.
Новых DDL/ENV/access/CU нет; старые jobs/uncertain/holds и rollback baseline
сохраняются. Начисления/выдачи/сбросы и извлечение секретов не выполнялись.

Финал: 32 Python, 24 real HTTP lifecycle и 4 Jest SSR теста PASS;
compiled SSR трёх профилей PASS. AUTH00 temporary INDEX PASS 613 surfaces,
основной INDEX сохранён; ARP08 PASS 7 routes/32 schemas/40 SQL.
Bash-синтаксис 28 VM-блоков PASS, сами блоки не выполнялись.
Все 687 entries inventory равны базе. Native и полные web builds остаются
неподтверждёнными по указанным ограничениям; ZIP не является VM-сертификатом.

---

## Task ID: Forecast native oracle fix (синхронизация до 8559648) 21.12.2026

Синхронизация до 8559648 («Forecast chart landscape reflow») по прямой
указанию тимлида; коммит/пуш не выполнялись (AGENTS.md). CI svis-sheet-native
FAIL: verify_native.py exit 1, forecasting.forecast.chart-figure-landscape.json
-> render_content_overflow: indivisible row/block or header.

Гипотеза коллеги проверена нативно (Chromium 143 из штатного кэша playwright,
фикстуры пересобраны) и ПОДТВЕРЖДЕНА полностью: (1) отказ воспроизведён на той
же фикстуре тем же кодом; (2) новая A4 landscape прошла; (3) диагностическая
ветка legacyForecastOverflow=false прошлой поставки не была воспроизведением —
после удаления shared_chart svg_xml не восстанавливался, renderer печатал
unwired placeholder («график не фабрикуется»), отказа не было; (4) исправленная
репродукция с точным screen_svg из frozen snapshot даёт историческую подпись:
два album RED (figure-landscape, a4-landscape) при portrait PASS.

Корневая причина (замер): слот компакт-страницы после рамки научного листа
339.5px против неделимого атома секции графика 552.8px (reflow-график 420 +
честные подписи 132.8) — переполнение 213px; контракт прошлой поставки «все
три профиля» для compact физически недостижим (сам оракул требует height>300,
слот допускает ≤~206px; ужатие даёт plot ~6px — фиктивная читаемость).

Решение (TDD RED→GREEN): tests/unit/test_forecast_oracle_fix.py (6 тестов,
RED 5/6 против pre-fix оракула) + исправление оракула
scripts/forecast_exports/chromium.cjs — единственная точка изменения кода:
честная legacy-репродукция (точный screen_svg, наличие обязательна, валидация
legacy wire, подпись два album RED при portrait PASS); компактный отказ —
честный для любого вида (возврат условия классификации к
profile_id!=='figure-landscape'), отказ на A4 — всегда FAIL; guard компактного
отказа графика (реальный полноширинный reflow-график на отказавшей странице,
не unwired, не screen SVG). Продуктовый код apps//packages/ui, wire, лимиты и
сандбокс не менялись. Тест включён в гейт svis-modeling.

Гейты (штатная среда после env-уроков): auth00 PASS, svis-sheet PASS,
svis-modeling PASS (111 unittest + 117 jest + renderer build + verify.py
21/9), svis-sheet-native PASS (21/21, compact refusals 3 с guard'ом),
svis-print PASS, svis-print-native PASS, svis-contract PASS. AUTH-06
check_routes 3/3 ok: 293 API, added/missing[] — роуты не затронуты. AUTH-00
INDEX-parity ok, инвентарь обновлён --write ( reviewed-исходники: chromium.cjs,
local_gates.py уже в списке; новый тест-файл добавлен по паттерну прошлой
поставки). GREEN-native подпись: chart legacyForecastOverflow true/false/true
(a4-landscape/a4-portrait/figure-landscape).

Env-уроки (protocols/env-parity.txt): statsmodels 0.14.5 в песочнице →
штатный 0.15.0 (пол requirements.txt); fastapi 0.128.0 → коллизия
DiagnosticsResponse на чистой базе (известный артефакт, not_a_delivery_defect),
паритет CI fastapi==0.168.1; DATABASE_URL песочницы исключён из прогонов
(env -u, значение не читалось); Chromium из кэша playwright 143.

Ограничения: standalone/embedded web builds не запускались (диф не трогает
apps/*); GitHub CI нового SHA и VM-приёмка не заявлены (коммит/пуш запрещены).
ZIP только changed/new данной задачи: scripts/forecast_oracle_fix/files.txt.
Изменения образов на VM НЕ требуются. Начисления/выдачи/сбросы и извлечение
секретов не выполнялись; rollback baseline сохраняется.

---

## Task ID: Renderer ForecastChart COPY — 21.12.2026

База38ccc62b067737433ffa9af35ddbf8816f2d4976. Гипотеза коллеги подтверждена
по фактическому логу VM bundle regular-38ccc62b-20261221T114728Z:
compiler tsc TS2307 в sharedPrintPresenter.tsx(1,29), не найден
../components/ForecastChart. Оператор подтвердил чистый main...origin/main.
Файл есть в репозитории, но отсутствует среди compiler COPY Dockerfile.
Прямые lib-импорты уже покрывает COPY packages/ui/lib/, Recharts — existing
npm dependency. Директива use client к причине TS2307 не относится.

Решение: одна COPY ForecastChart.tsx в compiler stage рядом с общими
графическими компонентами. Pin Node24, runtime, browser, prune/load guard,
научный код, transport, limits/guards/SQL/ENV не менялись.

TDD: новый динамический asset-regression в существующем test_forecast_print
проверяет реальные импорты shared presenter в реконструированном compiler
filesystem. RED точно на отсутствии ForecastChart, затем GREEN3/3 tests.
Реальный tsc5.9.3 на исходном COPY-наборе даёт ровно один TS2307, как VM;
после одной COPY exit0, загрузка compiled rendererCore PASS. Полный Docker
image build не заявлен: Docker engine здесь отсутствует. Первые host probes
без playwright-core сохранены отдельно; после установки штатной1.57.0
получены чистые RED/GREEN. Проверяемый runtime код после этого не менялся.

Роуты/политики: все687 entries равны базе; reviewed fingerprints обновлены
только у Dockerfile и расширенного unit. Actual check_routes/ARP08/AUTH00
и INDEX-паритет — точные итоги в scripts/renderer_forecast_copy/protocols.
Основной INDEX/refs не меняются, для snapshot-проверки отдельный INDEX.
Новый unit уже входит в существующий svis-modeling Linux/Windows.

Поставка только текущая дельта, files.txt, дизайн/инструкция и полный журнал;
ZIP проходит exact members/CRC/source byte parity. Локальный review/staging,
полные гейты, commit/push тимлида, новый зелёный CI, затем новый bundle и
штатный coherent API/web/renderer rollout по одной команде. Неудачный bundle
38ccc62b не переиспользуется; source на VM не патчился. Секреты не читались,
VM mutations/commit/push/миграции/начисления/сбросы не выполнялись.

Финал данной поставки: full AUTH00 PASS193.3s,69 unit tests,613 discovery
surfaces с временным INDEX; основной INDEX сохранён. Actual check_routes
293/297/687 added/missing[] и ARP08 7 routes/32 schemas/40 SQL PASS.
Все687 entries равны базе; ровно2 reviewed fingerprints изменены.
Новые/изменённые исходники после GREEN не менялись. Полная Docker-сборка,
полный default local_gates/CI нового SHA и VM rollout выполняются далее
тимлидом/оператором и этой host-проверкой не подменяются.

---

## Task ID: PGV-SVIS — панель скачивания PNG — 21.12.2026

Синхронизация: bd302f05c2110a3933daae10b0031be6dd2f695e, detached checkout.
Исследован общий контур VisualExportButton/ChartScope/tab wrappers и отдельный
ForecastExportMenu. Изменения выполнены за один проход; дизайн до реализации:
docs/pgv-svis-controls/design.md.

На всех потребителях общий print selector и действие PNG теперь в одном
непереносимом ряду: подпись → select → кнопка. Статусы/ошибки/hints отдельны;
в узкой панели ряд имеет собственную горизонтальную прокрутку. Forecast
сохраняет CSV/JSON отдельной строкой. Modeling сохраняет выбор PNG/PDF/data.
Во всех PrintProfileSelect ровно A4 portrait/landscape, default portrait.
Убран ставший избыточным documentsOnly. Внутренний figure-landscape остаётся
в каталоге/API/renderer для immutable history, старые документы не переписаны.

Причина тёмной подписи: palette уже инвертирует neutral-* через CSS variables,
но dark:text-neutral-300 выбирал #3B3E47. Удалены двойные theme overrides:
text-neutral-600 теперь #B5B8C1 на #16171C (contrast9.03:1); светлая тема
#525252 на white (7.81:1). Select использует те же штатные surface/text роли.
Новые цвета/глобальные CSS overrides не вводились.

TDD existing svis11-profile: RED9fail/1pass, GREEN10/10; он уже входит в
svis-sheet Linux/Windows и общий Jest. Настоящий Chromium/CSS RED воспроизвёл
options/row/dark contrast, GREEN84 measurements (3widths×2themes×2A4×7variants),
без переноса/overflow страницы. CSS/SSR fixtures не подменяют live app/PNG
certification. Native script требует явный рабочий Chromium, зависимости
репозитория/lockfile не менялись, setup tools находятся за пределами checkout.

Полный Jest:333 passed suites,1 skipped;3759 passed tests,2 штатных skipped,
167.601s, exit0. Production npm run build:all: embedded+standalone PASS;
print-renderer tsc build PASS. Python science-sheet10/10 PASS.
AUTH00 полный gate PASS108.8s:69 unit tests,613 discovery surfaces,
временный отдельный INDEX; исходный INDEX и refs сохранены. Routes actual
293 API/297bindings/687entries, added/missing[]; все entries/policies равны
базе. Добавлены reviewed ForecastExportMenu и browser verifier, fingerprints
только затронутых reviewed файлов. ARP08 7routes/32schemas/40SQL PASS.
Команды gates/workflows прежние, scripts/local_gates.md дополнен инструкцией.

Поставка: scripts/pgv_svis_controls/files.txt, verification.json, protocols/,
design/delivery/vm-release и текущий worklog. ZIP только текущая дельта,
CRC/exact member list/source byte parity проверяются при упаковке. 26 Bash
блоков VM-регламента прошли bash -n, на VM не выполнялись.

Далее тимлид: review overlay на чистой базе → explicit manifest staging →
полный default local_gates → commit/push → все обязательные CI нового SHA →
новый coherent API/web/renderer bundle и полный штатный rollout. Команды:
docs/pgv-svis-controls/vm-release.md (regular_release/08_december_2026.md).
Изменения DDL/ENV/access/CU/guard/transport отсутствуют. Docker images и VM
не запускались, секреты с VM не получались, commit/push не выполнялись;
uncertain/holds/production volumes и старые immutable документы сохраняются.

---

## Task ID: Documentation preview frame CSP — 22.12.2026

База: dbe680f2fac8bf260ea9a6959c9b529348be5432 (main, синхронизация по
прямой указанию тимлида). Commit/push и VM-действия не выполнялись.

Дефект оператора: datasetup.ru/documentation, левая колонка «Документы»,
правая панель «Предпросмотр» — внутри панели страница Chrome «Сайт
datasetup.ru не позволяет установить соединение. ERR_BLOCKED_BY_RESPONSE»;
скачивание файлов работает. Предпросмотр — DocumentPreview (DOCLOG-4):
iframe sandbox="" → GET /v1/documentation/revisions/{id}/preview (§17,
авторизованный серверный HTML: статический inline CSS, экранированный
текст, НЕТ script/img/iframe), в проде — через first-party прокси
оболочки (общий standalone/embedded обработчик).

Корневая причина: прокси с AUTH-06 вешает на КАЖДЫЙ ответ CSP
`default-src 'none'; frame-ancestors 'none'; sandbox`; frame-ancestors
'none' запрещает встраивание любому предку, включая легитимный same-origin
iframe — Chrome отказывает фрейм с ERR_BLOCKED_BY_RESPONSE; дополнительно
default-src 'none' блокирует и inline <style> рендера. API и Caddy
блокирующих заголовков не ставят. Дефект живёт в проде с AUTH-06 (11.2026);
dev (прямой API, без прокси) не задет.

Решение — одна точка: packages/ui/server/firstPartyProxy.ts. Маршрут
GET /v1/documentation/revisions/{revision_id}/preview из
proxy-routes.generated.json с upstream content-type text/html получает
CSP `default-src 'none'; style-src 'unsafe-inline'; frame-ancestors
'self'; sandbox` — встраивание только собственным origin оболочки,
статический CSS §12.3/AC16, скрипты запрещены sandbox'ом. Все прочие
ответы (включая не-HTML того же маршрута — uniform 404/503) сохраняют
строгий CSP AUTH-06 без изменений. Роуты/SQL/ENV/политики/renderer/
CSRF-гварды не тронуты; embedded получает фикс тем же общим обработчиком.

TDD: нативный оракул scripts/documentation_preview_frame/chromium.cjs
(playwright-core 1.57.0, Chromium 143.0.7499.4/build 1200 — та же сборка,
что и CI; компилирует РЕАЛЬНЫЙ исходник прокси, upstream-stub + страница
оболочки с sandboxed iframe) — --expect-blocked честно воспроизвёл отказ
(net::ERR_BLOCKED_BY_RESPONSE при HTTP 200 и прод-CSP, текст документа
невидим), --expect-allowed GREEN (200, текст виден, CSS применён
rgb(29,78,216), CSP точечный, JSON-маршрут остаётся строгим). Юниты
RED→GREEN в firstPartyProxy.test.ts (2 новых теста: CSP предпросмотра
self+style-src+sandbox и сохранение строгого CSP везде остальному);
RED снят на HEAD-исходнике прокси до фикса (протоколы scripts/
documentation_preview_frame/protocols/: red-jest, red-native,
green-jest, green-native).

Гейты: check_routes exit0 — actual 293 / bindings 297 / entries 687,
added/missing[] (второй статус-блок — информационный дрейф против
старого frozen baseline: маршруты, добавленные последующими релизами,
existing_route_semantics_preserved=true; из-за поставки добавленных/
удалённых нет). Inventory --write: fingerprints ровно 2 обновлённых
reviewed-источников + 2 добавленных (design.md, chromium.cjs); counts/
entries/policies прежние, --check ok. test_auth00* 69 OK. Гейт auth06
целиком: test_auth06* 3 OK, generate_proxy_routes --check ok (293),
Jest-набор auth06 54/54. check_committed --target index во временном
GIT_INDEX_FILE: ok, 613 discovery surfaces; sha256 реального INDEX
до/после совпадает. typecheck:all exit0.

Средовые уроки: fastapi песочницы 0.128.0 давал коллизию DiagnosticsResponse
на OpenAPI (известный артефакт worklog16) — паритет CI fastapi==0.168.1;
npm ci/requirements.txt/requirements-dev.txt + штатная установка
Chromium 143.0.7499.4 выполнены по указанию тимлида.

Ограничения: нативный host-оракул — не VM/production-акт; Docker-сборка,
живой Chromium и UI-приёмка datasetup.ru — за штатным coherent release
после commit/CI тимлида (содержимое меняется только в web; регламент
VM: docs/documentation-preview-frame/vm.md). Поставка: ZIP только
changed/new, files.txt scripts/documentation_preview_frame/files.txt,
pack через arp08 validate_manifest + CRC/byte parity. Секреты не
читались, commit/push не выполнялись; uncertain/holds/исторические
документы сохраняются.

---

## Task ID: PA-00 — baseline и отказные сценарии кабинета — 22.12.2026

База aeff3749815b2b48a6f998d4ed25180068645f7e. Изучены AGENTS.md и
spec_personal_account.md §14; PA-00 реализован как tests/fixtures/tooling,
без PA-01/02 endpoints и без runtime/SQL/ENV/ADMIN UI изменений.
Проект до реализации: docs/pa00/design.md; наблюдения/решения — baseline.md.

Каталог tests/fixtures/pa00/baseline.json содержит14 обязательных native
характеризаций person/demo/select/admin/history/wallet. Они работают на
настоящем disposable PostgreSQL16.2, synthetic данных и существующих
AUTH04/15/19/ownership fixtures. SMTP/IdP контролируемые, не production.
No-touch не меняет сессию; person120m/720m, expiry inclusive; demo issue15m,
grant60m, обычный touch через1m сдвигает idle к grant end (остаётся59m).
Resume не переписывает grant/absolute. Named ADMIN имеет MFA, password
требует challenge, demo participant не получает ADMIN права.

Password select сохраняет family/absolute и отзывает SID. Реальные
email/OIDC flows создают credential-less cookie; последующий TeamService
select даёт503 auth_authority_unavailable с TypeError. Положительный
password case исключает отсутствующую team schema. Для доказательства
rollback время перед ошибочным select сдвинуто на1m: touch должен менять
строку, но rollback сохраняет её, прежний Account и сессию. Это два known
gaps, а не исправления; успешный credential-agnostic switching — PA-03.
Третий known gap — demo-touch; отдельное согласованное AUTH исправление.

Существующий wallet: активный starter читает1CU; на Account expiry403,
underlying lot прежний. History: demo capabilities позволяют current detail,
но межсессионный detail и restore получают402 capability_not_included.
Физическое отсутствие synthetic исходника даёт409 без нового Session,
смены pointer/run. Raw restore200 сохраняет run/ownership, создаёт новую
AnalysisSession, не добавляет run; completed409, abandoned200active.
Чужой Account и неизвестный run дают одинаковую404 границу.
Новые future resources/list/CU claims/read-after-expiry не реализованы.

UI baseline:6 Jest tests двух настоящих Account page wrappers/ADMIN,
/dashboard pivot, guest/outage, ProductHeader и PortalNavBar entry links.
Фикстура admin-ui.json фиксирует прежнюю оболочку; три новых tabs не добавлены,
меню «Демо» не менялось. Отдельно старый ADMIN HTTP корпус11/11 PASS.

TDD strict runner/catalog contracts: первоначальный RED на отсутствии
реализации/каталога; GREEN. Empty/partial/duplicate collection, skips,
failures/errors, несоответствующие observations и stale output не PASS.
Новый JSON evidence требует новый путь. Unit также исполняет оркестрацию
существующего AUTH19 runner с0/1/2 PA00 results: parent PASS возможен только
при PA00 exit0. Все14 direct cases обязательны без наследованных дублей.

Интеграция: существующий auth19 unit Linux/Windows автоматически включает
7 новых contracts (всего26). Его native runner сохранил прежний обязательный
AUTH19/ARP06 корпус62tests PASS и добавил14PA00 PASS без skips. CI workflow
PostgreSQL16/18 прежний, новый workflow не нужен. Локально реально проверен
PostgreSQL16.2; будущий GitHub CI нового SHA не заявлен. Gate descriptions и
scripts/local_gates.md дополнены, команды/флаги прежние.

Проверки: полный Jest334passed suites,1skipped;3767passed tests,2штатных
skipped,0failed. Обе Next production builds и print-renderer tsc build PASS.
AUTH19 contracts26 PASS; AUTH00 gate69tests и613 discovery surfaces INDEX
parity PASS. Actual route check293API/297bindings/687entries, added/missing[];
entries/policies карты равны базе. ARP08 7routes/32schemas/40SQL PASS.
Изменения AUTH00 — reviewed test/tool sources, включая изменённый AUTH19
native runner. В source-baseline.json23 runtime источника равны базе.

Snapshot/staging использует отдельный GIT_INDEX_FILE. Содержимое исходного
INDEX проверено по6488 staged entries: равно HEAD, ничего не staged.
Бинарный INDEX stat cache обновлялся обычным git status/diff; байтовая
неизменность INDEX не заявляется. HEAD/refs не перемещались, commit/push нет.
Начальные ошибки подготовки новых fixtures (имя класса, super, migration
branch и wallet plan) сохранены отдельно; это не runtime RED-дефекты.

Поставка: scripts/pa00/files.txt, verification.json, protocols/, docs/pa00/,
новые tests/fixtures и текущий worklog. ZIP только текущая дельта с exact
manifest/CRC/byte parity проверкой. Тимлид: review → explicit staging → полный
local_gates → commit/push → обязательные CI нового SHA. Полный default gate
run не подменяется выбранными host проверками. Known gaps остаются явно
отмеченными. Новый кабинет и33AC всей спецификации не объявлены готовыми.

VM: для tests/docs-only PA-00 пересборка образов/release apply не требуется;
опциональная clean pull/exact SHA/AUTH00 HEAD команда в docs/pa00/delivery.md.
Никаких production DSN/писем/IdP/VM mutations, provisioning на VM или чтения
её секретов. Runtime, issued ресурсы, uncertain/holds и документы прежние.

---

## Task ID: PA-01 — Контракты пользовательского чтения — 23.12.2026

База 89006f60c3ec0f7cd5c0c4ae29673b180e70cf89 (синхронизация выполнена,
демо-спека aeff3749 изучена). Реализована строка PA-01 из §14
spec_personal_account.md: DTO overview/runs, семантика чисел, каталог причин,
privacy OWNER/MEMBER, no-touch readers, ограниченный account-scoped store
query. Это сервисный слой: PA-02 (HTTP routes/proxy/TS) и PA-03+ (UI) не
выполнялись и не объявлены.

Новый пакет apps/api/personal_account: contracts.py — версии
personal_account.overview/1 и personal_account.runs/1, закрытый каталог из 20
причин с безопасными русскими подписями, пять состояний чисел, micro-CU
только целыми (в wire — десятичные строки; 1 CU = 1 000 000 micro-CU; helpers
decimal_string/parse/cu_display, 6 знаков, положительный остаток не
округляется в ноль), allowlist источников §6.3 (плюс план из ACCOUNT_PLANS),
keyset-курсор pa01.cursor/1 с привязкой к Account/tenant/фильтру, wire-модели
pydantic extra=forbid. readers.py — PersonalAccountReadService: авторизация
_load(touch=False, lock=False) + origin check (identity/credential/epoch/
membership/account/demo-grant/MFA проверки сохранены; PA-00 PERSON-02 как
основа), затем один read_snapshot() READ ONLY REPEATABLE READ с серверным
временем; никаких FOR UPDATE/UPDATE/INSERT/DDL, coordinator-методы не
вызываются; отсутствующие источники — честные not_configured/unavailable с
причинами, не ноль и не «безлимит». access_origin: campaign_demo /
personal_access_period / personal_trial / standard; capabilities резолвятся
тем же вызовом account_capabilities + restrict_capabilities, что RequestContext.
runs: history_mode saved_history/current_session_only из can_save_history,
honest availability (allowed/blocked/unknown с причинами; completed→restore
blocked, demo→межсессионный blocked, указатель сессии/исходник — unknown для
PA-05), пагинация 20/50, подмена курсора — 404 invalid_request.

research_runs.py: ADD list_runs_scoped (контракт + Memory + Postgres):
фильтр owner_account_id/tenant_id и keyset (last_active_at DESC, run_id DESC)
внутри самого запроса, limit+1 probe, legacy runs без owner не присваиваются.
Общий list_runs() кабинетом не используется (требование §11.1).

TDD: RED зафиксирован протоколом (отсутствие модуля), unit-контракты
35 PASS (wire/точность за 2^53/каталог/privacy/курсор/page 20/50/runner
контракты/unit-guard без HTTP-поверхности). Native disposable PostgreSQL
(pgserver loopback): PA-01 strict 16 PASS без skips — свои/чужие Accounts,
MEMBER не видит shared чисел/lot/order/sponsor, no-touch байт-в-байт до idle
deadline (401 invalid_credential), точность 9.5e15 micro-CU decimal string,
keyset 20→9→50, подмена курсора/фильтра 404, demo current-session-only и
честные блокировки restore, отсутствие side effects и DDL при повторных
чтениях. Полная обязательная цепочка auth19-postgres: AUTH19/ARP06 62 PASS +
PA-00 14 PASS + PA-01 16 PASS, exit 0. Начальная среда песочницы дала 8
ошибок существующего корпуса из-за отсутствия pywt (apps/api requirements);
после установки зависимостей корпус зелёный — это среда, не код.

Изменение tests/unit/test_auth19_pa00_baseline.py: оркестрационный контракт
расширен до PA-00+PA-01 required suites (patch обоих strict runners, parent
green только при обоих exit 0) — рецензируемое изменение PA-01, fingerprints
обновлены. Локальная среда: pip-установка pgserver/psycopg/PyWavelets и
apps/api requirements — только песочница, не поставка.

Проверки: auth19 unit 61 PASS (Linux), auth00 suite 69 PASS, inventory
--check OK. Actual route check: discovered 613 surfaces, counts
293 API/687 entries IDENTICHNY базе; дельта entries added=[] removed=[]
пустая; policies равны — роуты не затронуты (PA-01 не добавляет ни одного
роутера; unit-guard закрепляет). check_committed HEAD корректно ругается на
незап-commit-нутые sources; precommit --target index после staging тимлидом.

Обновлены: scripts/local_gates.py (описания auth19/auth19-postgres),
scripts/local_gates.md (раздел PA-01), docs/auth00/policy_review.json +
inventory.json (--write, только fingerprints), docs/pa01/design.md,
docs/pa01/delivery.md, scripts/pa01/{verify_postgres,run_local_postgres}.py,
scripts/pa01/protocols/ (RED/GREEN/native/chain evidence), worklog. Jest и
UI-сборки не запускались: UI-файлы не изменялись; сборка API проверена
импортом apps.api.main (app assembled OK).

VM: вызываемых поведенческих изменений существующих endpoints нет, но
runtime-модули API изменены (новый пакет + additive store-метод), поэтому
после зелёного CI — штатный coherent-релиз по
regular_release/08_december_2026.md; синхронизация checkout — по блоку в
docs/pa01/delivery.md. Секреты VM не читались; production DSN/письма/IdP не
использовались; resources/grants/uncertain/holds/документы не менялись.
Commit/push не выполнялись. PA-01 не объявляет готовыми PA-02–PA-06 и 33 AC
кабинета; DEMO-01/SELECT-02/03 остаются известными gaps PA-00.

---

## Task ID: PA-02 — API и маршруты — 23.12.2026

База f3ef8169d5f9947166967cca8c9a841f78f84a39 (PA-01 в базе). Изучены
AGENTS.md, spec_personal_account.md (§12–§14, §4.1–4.2, §18), worklog16,
код PA-00/PA-01 и контур AUTH-00/01/06/ARP-08. Реализована строка PA-02 §14:
два новых GET, first-party proxy registration, AUTH00/01 и generated TS;
no-store, read isolation, pagination. PA-03+ (UI shell, MULTI/demo projection,
список и возобновление) не выполнялись и не объявлены.

### Результат

- NEW apps/api/routers/personal_account.py (router SafeAuthRoute):
  GET /v1/personal-account/overview (response_model personal_account.overview/1)
  и GET /v1/personal-account/runs (personal_account.runs/1). Единый источник
  DTO — PA-01 contracts; HTTP-дублей нет. Query-параметры status/cursor/limit
  без FastAPI-ограничений: валидация только в сервисе PA-01, отказы uniform
  404 invalid_request (limit 1..50/default 20, RUN_STATUSES, cursor ≤512),
  никогда 422-расщепление. current_session_id — сырое чтение cookie
  cisstat_session_id без session_pointer/get_or_create (GET не провиженит
  научную сессию; отсутствие cookie — честный notice PA-01). service() —
  паттерн accounts/billing: override app.state.personal_account_read_service →
  PersonalAccountReadService(auth_access_store, run_store=get_research_run_store()).
  include_router добавлен в самый конец apps/api/main.py: line_shifts=[]
  для всех существующих entries (проверено каноническим сравнением с HEAD).
- Карты: access_registry.v1.json — operation account.personal.read
  (service/platform, authority external, семейство account.team) + ровно
  2 bindings programmatic_api=false (§12.1: не публичный programmatic API).
  policy_review.json — policy account.personal.read (observed/target,
  follow_up AUTH-CERT, threats T01/T02/T06/T11) + 2 reviewed bindings
  (effects ["read"]) + reviewed_sources дельты. PA-01 wire-модели
  (PersonalAccountOverview/Runs) добавлены в contract_openapi() — DTO parity
  AUTH-01. Регенерированы inventory --write (api 295, entries 689,
  discovery surfaces 615), proxy allowlist --write (295), auth01 generate
  --write (generated TS + openapi.json: PersonalAccount*DTO, OperationId).
- ARP-08: pin inventory_entries_sha256 обновлён документированным review —
  дельта entries ровно 2 новых id, removed=[], общие entries канонически
  неизменны, line shifts=[]; wire 7/32/40 прежний, verify --check PASS
  (route_entries 689, vm_accepted=false).

### Проверки

TDD: RED-протокол unit (19 тестов: 12 ошибок отсутствующего роутера/раннера +
7 отказов отсутствующих bindings/карт) → GREEN без ослабления оракулов.
Новые unit-контракты (test_auth19_pa02_http.py, 19): поверхность (ровно 2 GET,
response_model = PA-01 wire, SafeAuthRoute, отсутствие FastAPI-ограничений
ge/le/min/max), wiring (override/дефолт c run-store factory; AST-отрицание
session_pointer/get_or_create и обязательного сырого чтения cookie), no API-key
bypass до любого lookup (401 invalid_credential без БД, no-store/pragma/
nosniff), карты AUTH-00/01/proxy/TS, runner-контракты strict runner'а.
Native PostgreSQL + TestClient (test_pa02_http.py, 11 случаев, классы
Pa02HttpTests/Pa02DemoHttpTests): HTTP-паритет wire с сервисом (body ==
reader.overview), no-touch/no-side-effects (упорядоченные снимки auth_sessions
— единственный законный touch даёт fixture-clock service, как в SessionHTTPTests),
отсутствие DDL (pg_class), uniform 401 authentication_required / 401
invalid_credential (x-api-key/authorization) / 403 csrf_invalid (чужой Origin),
ограниченная пагинация 20/50/51 + 404 для limit=0/-3/abc/пусто, cursor=junk,
status=bogus, account/tenant scoping (чужой run невидим, MEMBER читает общую
историю), MEMBER-privacy по HTTP (нет lot_id/origin_ref/sponsor/wallet_id/
limit_units), cookie-указатель read-only (get_session_store запрещён патчем;
paid: availability open=allowed по указателю; demo: current_session_only —
cookie выбирает строки своей сессии, без cookie — честный notice
history_not_included+session_pointer_unknown), no-store на каждом ответе
включая 404, дефолтный wiring через get_research_run_store (patch).

Гейты: check_routes actual 295/295/299/689 added/missing[]; AUTH-00 --check;
auth01 --check; proxy --check 295; ARP-08 --check PASS; auth19 unit 80 PASS
(61 базовых + 19 PA-02); auth00 69 PASS; auth01 26 PASS; auth06 3 PASS;
auth02–05 71 PASS; arp08 unit 5 PASS; полная цепочка auth19-postgres exit 0:
AUTH19/ARP06 62 + PA-00 14 + PA-01 16 + PA-02 11, без skips (pgserver
loopback, disposable cluster, protocols/). Env-уроки: CISSTAT_AUTH_ALLOWED_
ORIGINS/CSRF_KEY обязательны для HTTP-пругов (SessionHTTPTests-паттерн);
fixture-clock app.state.auth_session_service обязателен для демо-цепочки
(ADV-часы self.now vs DB-clock touch ломают триггер auth04_session_immutable
— RED-протокол сохранён); снимки auth_sessions обязаны быть упорядоченными
(UPDATE touch меняет физический порядок строк).

### Ограничения

Полный Jest (включая auth06 54) и обе production web-сборки не запускались:
нет штатного npm ci/Node22 runtime задачи; прямых пинов счётчика роутов в
затронутых Jest-файлах нет (allowlist читается динамически), но обязательные
Jest/build-гейты остаются за тимлидом/CI нового SHA. tsc-паритет generated TS
проверен auth01 --check. Native host-прогоны — не VM-сертификат; Docker/VM/
commit/push/секреты не затрагивались. ARP-08 vm_accepted=false сохранён;
production приёмка — после commit/push и зелёного CI.

### Выдача / VM

ZIP только changed/new текущей задачи: scripts/pa02/files.txt (28 файлов),
manifest PA-02-MANIFEST.json (exact members/sha256_normalized), pack с CRC и
побайтной сверкой (scripts/pa02/pack_zip.py, arp08 validate_manifest);
дизайн/риски — docs/pa02/design.md, регламент/команды — docs/pa02/delivery.md,
фактическая дельта роутов — docs/pa02/route-review.json, сводные статусы —
scripts/pa02/verification.json. Тимлид: review → explicit staging (git add
--pathspec-from-file=scripts/pa02/files.txt) → полный local_gates → commit/
push → обязательные CI нового SHA.

VM: runtime-модули API изменены (новый router-модуль), поэтому после зелёного
CI — штатный coherent-релиз API/web/renderer по regular_release/
08_december_2026.md (web/renderer-кода поставка не касается; релиз из одного
clean committed tree). Синхронизация checkout — по блоку в docs/pa02/
delivery.md (PA02_APPROVED_SHA, check_committed --target head). Секреты VM не
читались; production DSN/письма/IdP не использовались; resources/grants/
uncertain/holds/документы не менялись. Commit/push не выполнялись. PA-02 не
объявляет готовыми PA-03–PA-06 и 33 AC кабинета; DEMO-01/SELECT-02/03
остаются известными gaps PA-00.

---

## Task ID: PA-02-HF1 — hotfix красных гейтов VM — 23.12.2026

База поставки f3ef8169d5f9947166967cca8c9a841f78f84a39 (PA-02 overlay).
Прогон `scripts/local_gates.py` на VM: FAIL `pgv-png-overflow`,
`admin-resources` (оба — `check_routes.py`) и `auth19` (unittest); «ИТОГ:
НЕ ПУШТЕ». Исследование и исправление поверх поставки PA-02.

### Root causes

- **Route-гейты.** `pgv_png_overflow/check_routes.py` (база пина
  98e8018…) и `admin_resources/check_routes.py` (база пина af3c3d9…)
  разрешают только явно внесённые в их списки добавки inventory;
  2 маршрута PA-02 в списках отсутствовали → `unexpected_added` и
  `AssertionError` на `set(new)-set(old)==expected`. Сам parity-шаг
  (`auth06` actual/inventory/registry/proxy) зелёный: 295/295/299/689.
- **auth19 (Windows-only, детерминированный дефект порядка).** Обработчики
  GET PA-02 вычисляли `service(request)` (→ `PersonalAccountReadService`
  → `PostgresAccessStore.from_env()`) ДО `entry(request)`. На хосте без
  `DATABASE_URL`/`CISSTAT_AUTH_DATABASE_URL` `from_env()` бросает
  `AuthStoreUnavailable` → SafeAuthRoute маппит в 503
  `auth_authority_unavailable` → unit-тесты «API-key отклоняется entry до
  любого lookup» получали 503 вместо 401. RED-воспроизведение в чистом venv
  auth19-цепочки без `DATABASE_URL`: `503 != 401` на обоих тестах. В
  песочнице разработки дефект маскировался заданным `DATABASE_URL` (env-урок:
  unit-тесты HTTP-денайлов обязаны быть герметичными к DSN-переменным).

### Исправления

- Роутер `apps/api/routers/personal_account.py`: на обоих GET
  `origin = entry(request)` до `service(request)` — entry-отказ
  (401 `invalid_credential` по API-ключу / 403 `csrf_invalid` по чужому
  Origin) отрабатывает до конструирования любых сторов; happy-path
  семантика прежняя (нативные wire-контракты подтверждены на pgserver).
- Regression-lock: `test_entry_denial_resolves_before_any_store_construction`
  (patch `PostgresAccessStore.from_env` → AssertionError; оба маршрута;
  ожидается 401 + no-store) — PA-02 unit теперь 20, auth19 unit 81.
- `pgv_png_overflow/check_routes.py`: EXPECTED_ADDITIONS += 2 reviewed
  PA-02 GET; `admin_resources/check_routes.py`: expected += те же 2.
  Свойство гейтов сохранено: незапланированные добавки красят.
- Inventory регенерирован (`inventory.py --write`): инкрементально ровно
  1 entry — `evidence[0].line` `/runs` 49→54 (сдвиг тела роутера,
  декораторы на месте); set entries/counts канонически неизменны
  (api 295, entries 689); отпечатки обновлены ровно по 4 отредактированным
  источникам. ARP-08 `inventory_entries_sha256` обновлён документированным
  review (`verify --check` PASS, route_entries 689, vm_accepted=false).

### Проверки

`auth19` unit 81 PASS в обоих окружениях (VM-подобный чистый venv auth19-
цепочки без `DATABASE_URL` и с ним); `pgv-png-overflow` PASS (7 reviewed
добавок), `admin-resources` PASS (12); `auth06` parity 295/295/299/689
added/missing []; `auth00` unit + `inventory --check`; proxy `--check` 295;
`auth01` `--check` + unit; `arp08` `--check` + unit; нативная PA-02 на
pgserver 11 PASS; полная цепочка `--suite auth19` exit 0 (AUTH19/ARP06 62 +
PA-00 14 + PA-01 16 + PA-02 11, без skips). Протоколы:
`scripts/pa02/protocols/hotfix-evidence.txt`. Runtime-изменений вне
маршрутов PA-02 нет; ADMIN wire ARP-08 неизменен (7/32/40); generated TS не
менялся. Никаких новых DDL/ENV.

### Выдача / VM

Состав поставки 33 файла (`scripts/pa02/files.txt`): +3
(`scripts/pgv_png_overflow/check_routes.py`,
`scripts/admin_resources/check_routes.py`,
`scripts/pa02/protocols/hotfix-evidence.txt`). ZIP:
`cisstat-pa02-hf1-f3ef816.zip` (полный overlay поверх базы f3ef816,
применяется вместо первичного `cisstat-pa02-f3ef816.zip`; побайтная сверка
по `PA-02-MANIFEST.json` обновляется pack-скриптом). Документация hotfix:
`docs/pa02/delivery.md` (раздел Hotfix), `docs/pa02/design.md` (строка
рисков), `docs/pa02/route-review.json` (hotfix-блок),
`scripts/pa02/verification.json`, `scripts/local_gates.md` (PA-02-секция).
VM-команды — по регламенту delivery.md: распаковка в чистую копию базы,
`git add --pathspec-from-file=scripts/pa02/files.txt`, полный local_gates;
commit/push/релиз — тимлид; секреты VM не читались; production-ресурсы не
затрагивались.

---

## Task ID: PA-02-HF2 — повторный красный прогон: верифицировались не те шаги — 23.12.2026

База f3ef8169… (overlay PA-02+HF1). Повторный `local_gates.py` на VM: FAIL
`pgv-png-overflow` 4.6 c и `admin-resources` 25.9 c, но команды FAILED STEP
другие: unittest-пятёрка (`test_pgv_png_overflow`, `…_recovery`,
`…_svis_transport`, `…_route_delta`, `…_modeling_volumes_native`) и
`scripts/arp04/check_routes.py`. «ИТОГ: НЕ ПУШТЕ». Push не выполнялся;
исправление поверх поставки PA-02/HF1.

### Root causes

- **Процесс.** `run_gate` в `local_gates.py` останавливает гейт на первом
  упавшем шаге и печатает только его команду. В HF1 верифицировались
  `pgv_png_overflow/check_routes.py` и `admin_resources/check_routes.py`,
  а реально красными были: шаг 1 (unittest) гейта pgv-png-overflow и шаг 5
  (`arp04/check_routes.py`) гейта admin-resources; шаг 6
  (`arp05/check_routes.py`) не выполнялся на VM ни в одном прогоне.
- **pgv-png-overflow step 1.** Синтетический fixture
  `test_pgv_overflow_route_delta.documents()` нёс 5 добавок против
  `EXPECTED_ADDITIONS=7` после HF1 → `missing_added` по 2 PA-02 GET
  (`missing_added = EXPECTED - added`). Детерминированный дефект синхронизации
  fixture, не поведения роутов.
- **admin-resources step 5.** `arp04/check_routes.py` пиннит полную дельту
  inventory от базы 241087c и знал только про access-preview/access-context;
  2 PA-02 GET в множестве отсутствовали. То же у `arp05/check_routes.py`
  (база 62f0569, шаг 6) — воспроизведено в песочнице, на VM ещё не доходил.

### Исправления

- `scripts/arp04/check_routes.py`: `PA02_READ` (2 reviewed GET) в
  reviewed-множество дельты; semantic-пин ровно lifecycle
  resource/admission сохранён; `b[ADDED]`-пины сохранены.
- `scripts/arp05/check_routes.py`: то же расширение; «no old route semantics
  may drift» сохранено (any reclassification красит).
- `tests/unit/test_pgv_overflow_route_delta.py`: fixture синхронизирован
  (7 добавок, method выводится из id); unknown/missing/reclassified-ветки
  по-прежнему красят.
- `tests/unit/test_arp05_profile.py`: ExactRouteDelta expected
  `added = sorted([ADDED, *PA02_READ])`, current несёт 3 добавки;
  extra/missing/changed/removed по-прежнему AssertionError.
- Inventory: entries канонически НЕ менялись (api 295, entries 689) → ARP-08
  пин не трогаем (`inventory_entries_sha256` считается по canonical entries;
  `verify --check` PASS, ADMIN wire 7/32/40). `inventory.py --write` —
  отпечатки ровно 6 отредактированных reviewed-источников (arp04, arp05,
  2 fixture-теста, delivery.md, local_gates.md), `--check` PASS. Сweep по
  всем пинам inventory (`git show …:inventory.json`): arp01/arp08 — не дельты;
  pgv11/12/13/15 — вне гейтов; admin_resources/pgv_png_overflow — уже HF1.

### Проверки (каждый шаг гейта отдельно)

pgv-png-overflow: step1 unittest 16 PASS; step3 check_routes PASS (7
reviewed). admin-resources: step1 unittest 71 PASS (11 модулей);
step3 PASS (12); step4 arp01 --check PASS; step5 arp04 PASS (4);
step6 arp05 PASS (3); step7 arp08 verify --check PASS (689,
vm_accepted=false). auth19 unit 81 PASS; auth00 inventory --check PASS;
check_committed --target index PASS после `git add
--pathspec-from-file=scripts/pa02/files.txt`. Jest-шаги обоих гейтов в
песочнице не воспроизводимы (нет npm ci runtime); на VM проходили в обоих
красных прогонах (гейт падал на другом шаге); HF2 не содержит изменений
UI/generated TS/API-кода. Протокол:
`scripts/pa02/protocols/hotfix02-evidence.txt`.

### Выдача / VM

Состав поставки 38 файлов (`scripts/pa02/files.txt`): +5 (arp04/arp05
check_routes, 2 fixture-теста, hotfix02-протокол). ZIP:
`cisstat-pa02-hf2-f3ef816.zip` — полный overlay поверх базы f3ef816,
применяется ВМЕСТО `cisstat-pa02-hf1-f3ef816.zip` (побайтная сверка по
`PA-02-MANIFEST.json`). Документация: docs/pa02/delivery.md (Hotfix 2),
route-review.json (hotfix2_2026_12_23), scripts/pa02/verification.json
(hotfix2-блок), scripts/local_gates.md (Hotfix 2). Урок зафиксирован:
верифицировать каждый шаг гейта отдельно, а не только команду из сообщения
падения; при edit reviewed-источников — регенерировать inventory ПОСЛЕ всех
правок. VM-команды — по регламенту delivery.md; commit/push/релиз — тимлид
после зелёного полного local_gates; секреты VM не читались; production
DSN/ресурсы/документы не затрагивались.

---

## Task ID: PA-03 — общий shell и MONO, 23.12.2026

База: `8d18ea5d84560fa743f253febbce0ca4bf77f695` (PA-00/01/02 уже реализованы).
Работа выполнена в отдельном detached worktree. Старые незавершённые изменения
в других checkout сохранены. Commit/push и команды на VM не выполнялись.

### Реализация

- Общий `PersonalAccountScreen` для существующих standalone/embedded `/account`.
  Guest видит безопасную оболочку и три pill-вкладки; проверенный ADMIN —
  прежний AccountScreen. Standalone «Вход» остаётся `/dashboard`, guest pivot
  теперь `/account`; embedded guest/user `/account`, ADMIN `/login` top-level.
  Главное меню «Демо» и login/MFA/return_to whitelist сохранены.
- Вкладки поддерживают стрелки/Home/End, focus, fragment, reload, Back/Forward.
  Они не выбирают Account и не создают ресурсы. Default определяется текущим
  Account и access_origin, личная проба starter остаётся MONO.
- Личная таблица имеет пять колонок, авторитетные ресурсы и разные состояния
  finite/unlimited/not_applicable/not_configured/unavailable. micro-CU не
  преобразуются в JS float; нет тарифных fallback и сложения scopes.
  Отдельно показаны резерв, общий ограничитель, срок сгорания, channel cap,
  возможности, серверный timestamp UTC и действующие сроки.
- Новый typed client использует existing first-party transport, no-store,
  schema/context fence и abort/generation guard. Старые данные очищаются при
  ошибке/смене контекста. Часы локальные по server_now + performance.now;
  polling не добавлен. Legacy DemoLimits в user `/account` не монтируется;
  ADMIN и остальные страницы сохраняют прежнее поведение.
- Явный Account select требует подтверждения, блокирует повторные клики,
  обновляет AUTH и полностью загружает `/account#tab`, очищая кэши анализа.
  Existing серверный `_clear` уже удаляет старый analysis pointer cookie,
  не удаляя научные данные. После неопределённого POST автоматического
  повтора нет. Доступен выбор и другого типа, и второго Account того же типа.
  Загрузка списка и ошибка не выдаются за отсутствие Account.
- Приглашения, MONO→MULTI с причиной/ack и прежние team/billing handlers
  доступны в раскрываемом AccountScreen actions-режиме. Legacy ADMIN default
  presentation и guards остаются прежними. MULTI/demo projection и история
  не объявляются завершёнными — это PA-04/05.
- Credential-less TeamService.select исправлен через существующий
  `_issue_external`: family/absolute/auth_time/epoch/scopes/MFA сохранены,
  password branch и defaults login не менялись. SQL rollback обязателен.
  Исторические PA00 SELECT-02/03 переведены из known gap в успешный invariant
  с явным reviewed_transitions, не удалены. DEMO-01 touch discrepancy оставлен.
- AUTH00 policy observed/fingerprints и local_gates coverage актуализированы.
  Новая бизнес-таблица классифицирована одной точной controls-exclusion PGV;
  92 scientific sites сохранены. Два existing exclusion-count pins обновлены
  12→13, coverage unknown-site checks сохранены.

### Проверка маршрутов

Actual ASGI/OpenAPI: 295 API, 299 registry bindings, 689 inventory entries;
added/missing — пусто. Entries идентичны базе; новые HTTP/Next paths и DTO
не добавлены. Reviewed изменение реализации select не ослабляет membership,
origin, CSRF или authority. `/account` guest placeholder существовал и раньше;
теперь изменено пользовательское представление. OpenAPI/generated TS/proxy
allowlist и ARP08 entries pin не требуют изменений. См. route-review.json.

### Проверки и evidence

Дизайн/риски: `docs/pa03/design.md`. RED: новый UI client/shell отсутствовал;
native email/OIDC select давал 503 TypeError; отдельный RED зафиксировал
отсутствие same-type selector и подмену loading состоянием «не найден».
GREEN: targeted React/transport/context/baseline/registry — 62 теста.

Native PostgreSQL 16.2 (свежий loopback cluster, синтетические данные):
66 AUTH19/ARP06, включая 4 PA03, + 14 PA00 + 16 PA01 + 11 PA02 = 107 PASS,
без skips. Подтверждены password/email/OIDC rotation, family/absolute/auth_time,
epoch/scopes/MFA, отзыв старой сессии, отказ при чужом origin/Account и rollback.

Обе Next production builds и print-renderer build прошли. Chromium — 16
сценариев: обе оболочки, light/dark, 320/768/1440, keyboard/history, guest,
ADMIN, отсутствие неверной таблицы и фонового polling при +65 секунд.
Browser transport синтетический; SQL authority проверяется native suite.

Финальный полный Jest: 336 suites / 3787 PASS, два прежних skips (один suite),
failed=0, exit=0. Root runner напечатал предупреждение о принудительном
завершении worker; новый AUTH/UI subset отдельно проверен с detectOpenHandles:
34 PASS, чистое завершение. Источник root-warning не приписывается baseline
без отдельного исследования. Дополнительно native AUTH17 — 17 PASS (включая
настоящий ADMIN MFA proof при select), unit AUTH17 — 4, AUTH04/05 — 26 PASS.

Выбранные local gates: pgv-png-overflow, admin-resources, pgv16, auth19,
auth06, auth01, auth00 — все PASS. AUTH00: 69 unit + INDEX parity (615 discovery
surfaces). Полный набор всех local_gates и отдельный native AUTH06 в этой
поставке не запускались. Native AUTH19 проверен отдельным fresh-PG runner,
поэтому общий summary статических gates правильно не учитывает его запуск.
Структурированные результаты — `scripts/pa03/verification.json`. В `protocols/` сохранены RED, промежуточные
и финальные журналы. Промежуточный полный Jest выявил второй PGV count pin;
предварительный AUTH00/inventory прогон был запущен до окончания правок и
правомерно отказал по fingerprint drift. Финальные проверки выполнены после
стабилизации исходников, с отдельным GIT_INDEX_FILE; основной staging не менялся.

### Поставка и эксплуатация

Task-only ZIP, `scripts/pa03/files.txt`, `docs/pa03/PA-03-MANIFEST.json`,
`docs/pa03/delivery.md`, `docs/pa03/vm.md`. Для VM нужен новый согласованный SHA
после commit/push тимлидом и зелёных CI; coherent API/web/renderer релиз по
`regular_release/08_december_2026.md`, с baseline, IPC, A/B, drain и acceptance.
Секреты с VM не читались. VM/CI acceptance и полные PA04/05/06 не заявляются.

---

## Task ID: PA-04 — MULTI и demo projection, 24.12.2026

База: `e8998026f64b2e9df2c27f6ad6388dd364b739ee`. PA00–03 в базе.
GitHub plugin подтвердил существующий commit/tree; smart git fetch не получил
авторизацию. Недостающие существующие Git-объекты прочитаны через GitHub и
проверены по оригинальным SHA, после чего создан отдельный detached worktree
с точным HEAD e899802. Новых commits/веток/push не создавалось; старые checkout
с незавершёнными задачами сохранены.

### Дизайн и реализация

- MULTI переиспользует ResourceOverview: общая таблица, возможности, clocks,
  confirmed/used/available seats из одного overview snapshot. Ресурсы участников
  не суммируются; личный бюджет участнику не вводится.
- Existing AccountScreen handlers работают в actions-режиме: один current
  detail GET, строгий context fence, дополнительная MEMBER-редукция. OWNER
  сохраняет invitation/revoke, seat request/cancel, transfer/remove/leave/type
  с прежними CAS/reason/idempotency/shared ack/fresh login/MFA. ADMIN default
  presentation и совместная публикация choices/detail сохранены.
- Коммерческий OWNER MULTI сохраняет sandbox BillingPanel/TopupPanel, источники
  и ledger WalletPanel. MEMBER/internal/demo/MONO не получают коммерческих
  действий. Wallet details не повторяет aggregate balance. Micro-CU точны,
  unsafe numbers старого финансового API не округляются в вымышленное число.
- Две demo-карточки отражают текущий Account: личный trial по сохранённой записи
  и собственный campaign grant. Действующая личная проба использует тот же
  snapshot/budget, новый issued period переводит старую пробу в историю.
  Никаких обещаний повторной выдачи. Гость использует existing metadata/email
  entry; просмотр не enroll/enter/resume.
- Cabinet DemoEntry требует explicit confirmation prepare/enter/resume/leave,
  предупреждает о замене рабочего доступа/возможной потере browser resume,
  блокирует double submit и uncertain retry. Успех возвращает /account#demo
  полной загрузкой документа; existing API очищает прежний analysis pointer.
- DemoLimits получает тот же snapshot, не монтируя legacy 30-sec cycle. Reader
  один на context, focus/manual refresh coalesced. После team/financial action
  обновляется общая сводка; controls остаются смонтированы и одноразовый invite
  code/quote не теряется при resource refresh. Actor/context change очищает их.
- Existing GET overview/1 имеет additive optional `demo`: stored trial state/
  issued/end и own grant/campaign window/retention/cleanup_not_before. Поля
  читаются в той же READ ONLY REPEATABLE READ no-touch транзакции; без DDL,
  sweep, выдачи/списания, чужих данных, credentials/aliases/email.
- Реальные данные выявили int(None) при finite own trial analysis budget и
  отсутствии plan ceiling. Исправлена только read projection, включая shared-
  only cap label; policy/coordinator/counters не изменяются. Actual reader bytes
  — canonical strings; UI принимает их точно и показывает per-item row/file
  ceilings вместо остатка хранилища.
- Chromium RED выявил mobile overflow старых OWNER controls (240→310 px) и
  длинного demo h1 (240→249 px). Actions-only поля ограничены контейнером,
  пользовательский h1 адаптирован для mobile; legacy ADMIN CSS не меняется.

### Проверка маршрутов и поставка

Actual ASGI/OpenAPI: 295 API / 299 bindings / 689 entries; добавлений/удалений
нет, entries совпадают с базой. Меняется reviewed DTO existing overview, новые
HTTP/Next paths и операции не появляются. AUTH01 OpenAPI/TS регенерированы;
AUTH00 policy observed/fingerprints и local_gates coverage актуализированы.
Proxy allowlist/admission, ADMIN wire/routes, SQL migrations и ARP08 entries
pin прежние. Новых scientific render-sites нет; существующий business-table
exclusion и все scientific coverage checks сохранены.

### TDD и evidence

RED сохранены: отсутствующие demo models/projection, MULTI/demo UI, canonical
bytes, shared-only cap, responsive overflow, preservation ADMIN legacy timing,
financial refresh callback. Первые native fixtures уточнены до настоящего
PersonalDemoSQL signup и верного origin AUTH-CERT harness; эти исправления
fixture не являются runtime fixes.

Native fresh PostgreSQL 16.2: 71 AUTH19/ARP06/PA03–04 + 14 PA00 + 16 PA01 +
11 PA02 = 112 PASS, без skips. Включает five PA04 cases: MEMBER privacy,
no-touch, собственный grant, окно/retention, отдельные участники, настоящая
личная проба, последующая реальная выдача периода и неизменность trial history.
Контрактные новые проверки: 4 PASS. Сводные окончательные counts Jest/browser/
15 selected local gates и пределы проверки — scripts/pa04/verification.json.

Обе Next production builds и renderer проверены. Browser использует настоящие
собранные страницы/CSS/hydration и синтетические first-party ответы; SQL
identity/resource authority проверена отдельно native suite. Промежуточные
прогоны, остановленные для завершающих исправлений, не выдаются за финальный
PASS. Финальный INDEX parity выполняется с отдельным GIT_INDEX_FILE; основной
staging остаётся нетронутым.

ZIP — task-only overlay, список scripts/pa04/files.txt, SHA-256 manifest и
протоколы. Коммит/push — тимлид после review/full local gates и обязательных CI;
VM — coherent API/web/renderer по regular_release/08_december_2026.md. Новых
миграций/переменных/выдач ресурсов нет. Секреты/.env с VM не читались.
PA05 (история/restore/resume исследований), внешний CI и VM acceptance не
заявляются выполненными этим этапом.


Дополнение PA04 по результату реального browser resume: унаследованный PA03
reloadAccountTab использовал location.assign('/account#tab'), что на том же
path является same-document fragment navigation и не очищает AppShell/cache.
Теперь enum-only fragment ставится через history.replaceState, затем вызывается
реальный location.reload; при входе с другого path остаётся assign. Это
покрывает и demo commands, и явный Account select. RED — отсутствие нового
AUTH/overview request после resume; GREEN — повторное чтение с новым SID и
прежним grant deadline. После этой правки AUTH00 inventory/INDEX parity повторно прошли.


### Итоговая проверка PA04

Jest: 3810 PASS, 2 existing skipped, 338 suites PASS; полный запуск завершился
с code 0 и предупреждением teardown worker. Финальные focused 47 тестов /
5 suites с --detectOpenHandles прошли без такого предупреждения. Последние
изменения presentation проверены focused suite, а исправление reload helper —
последующей production build и реальным browser flow.

Окончательный Chromium: 78 PASS (две оболочки, 320/768/1440, light/dark,
MONO/guest/ADMIN baseline, MULTI OWNER/MEMBER, trial/campaign/history;
в том числе два подтверждённых resume с одним POST и новым AUTH/overview).
Next standalone/embedded и renderer builds PASS. 15 выбранных local gates
PASS; после последней runtime-правки повторный AUTH00: 69 тестов, inventory и
INDEX parity PASS. Native 112 PASS / 0 skips и contract 4 PASS, как выше.

Полный platform local_gates, PostgreSQL 18, внешний CI и VM не запускались.
Детальная сводка с границами проверки — scripts/pa04/verification.json.

---

## PA-05 — Список и возобновление, 24.12.2026 (Europe/Moscow)

База: 7d104e6a586a660108e15b6e804c7a8b09ec2b71. Синхронизация через GitHub
plugin: проверены исходный commit/tree и SHA Git-объектов. Direct git fetch
не прошёл TLS; импортированы существующие объекты (без создания commit/ref),
создан изолированный detached worktree. Старые dirty checkout сохранены.
AGENTS.md и spec_personal_account.md §11–15 изучены. Дизайн/риски — docs/pa05.

### Реализация

Общий PersonalAccountRuns в пользовательском shell переиспользует существующий
account/tenant SQL list, 20 строк/cursor/status и history_mode. Авторство
коллеги в MULTI не скрывает общую работу, чужой Account не смешивается. Demo
без history не получает cross-session restore. GET не создаёт counters,
leases, trial, claims и не продлевает AUTH. По списку не читаются события и
датасеты. DatasetFileStore.source_status читает ограниченную metadata и stat;
нет исходника и unknown различаются. Это snapshot, не final admission.

Новый first-party client проверяет version/account/tenant/filter/rows/cursor,
поздние ответы отбрасываются, смена auth context перемонтирует дерево. Фильтр
и refresh сбрасывают cursor. Нет нового polling и автоматических POST при
монтировании, переключении бейджей или чтении списка.

Read-only detail раскрывается по явному клику; безопасные события/контексты
без raw payload или credential/session identifiers. Completed — только read.
Open/resume проверяет действующую рабочую сессию; restoreResearchRun — прежний
POST, explicit confirm, lock, проверка ответа, без chained resume. Сетевой
неопределённый результат требует explicit reconciliation (working/run/list),
не blind retry. Успех показывает raw note, context/revision и отдельный переход
по STAGE_DEFS+effective restrictions; unknown stage честно ведёт на /upload.
Полная загрузка документа сбрасывает предыдущие in-memory caches.

В existing raw restore общий enforce_dataframe вызывается сразу после parse,
до supersede/session/save/cookie/event writes. Preflight и более поздний kernel
fence сохраняются. Проверяется реальный новый DataFrame, а не размеры старой
сессии или metadata. run_id, claims, CAS, event batch/outbox и policy прежние.
Настоящий SQL restore проверен с намеренно неверными saved rows и actual 2 rows;
новый AnalysisSession принадлежит тому же run, analysis claims неизменны.

Business list получил ровно одно точечное scientific controls exclusion с
явной причиной и проверкой состава; научные sites не удалялись. ADMIN branch,
legacy /demo, финансовые права и resource policy не изменяются.

### TDD и verification

RED сохранены: нет component/client, source_status/working_data, отсутствует
ранний отказ raw guard. Первоначальный unit fixture доведён до настоящего
ResearchRun до повторного RED (не runtime fix). Выявлен и исправлен missing
import re. Native helper уточнён до верного имени suite. Строгая production
сборка выявила implicit-any safe history projection: добавлен явный RunHistory.
Coverage count обновлён только под новый конкретный business exclusion.
Промежуточные протоколы не выдаются за итоговый PASS.

Итоговые counts и ограничения дополняются в scripts/pa05/verification.json.
Полный Jest первый раз выявил существующий 50ms timer-sensitive тест
TsAnalysisPreprocessing R1; повторная проверка фиксируется отдельно.
AUTH00 сверяет реальные маршруты и reviewed source/INDEX parity через отдельный
GIT_INDEX_FILE; основной staging не меняется. Optional working_data runs/1
сгенерирован AUTH01; migrations и runtime operation registry прежние.

### Поставка

Task-only ZIP, paths/manifest/protocols, worklog и VM. Коммиты/push не создавались,
VM и secrets/.env не читались и deployment не выполнялся. После local review/
full gates — commit/push тимлидом, CI нового SHA, VM pull, coherent три образа,
capture/IPC/A-B/apply/acceptance по regular_release/08_december_2026.md.
PA06, внешний CI и production acceptance не заявляются этим этапом.


### Итог PA05

Полный повтор Jest с --ci --runInBand --silent: 3823 PASS, 2 existing skipped,
0 FAIL; 340 suites PASS. В новом PA05 UI/client — 13 cases. Предыдущий R1
предобработки прошёл отдельно в pre-PA05 checkout и в полном финальном повторе;
код/тест предобработки не изменялись. Второй PGV oracle актуализирован ровно
под то же новое controls exclusion; никакие scientific sites не удалялись.

Native PostgreSQL 16.2: 75 AUTH19/ARP06/PA03–05 + 14 PA00 + 16 PA01 + 11 PA02
= 116 PASS, 0 skips. Утечка disposable test rows в первую совместную цепочку
устранена cleanup только созданных PA05 run_id; полный fresh повтор зелёный.
Новые unit cases — 5; с PA01 contract regression — 40 PASS. 17 выбранных gates
PASS по совокупности протоколов; admin-resources и AUTH00 повторены после
финальной регенерации карты. AUTH00 source/INDEX parity прошли.

Обе Next production builds и renderer PASS. Browser 60 PASS: обе оболочки,
320/768/1440, light/dark, raw/current/completed/MEMBER/demo. Восемь command
flows проверяют CSRF, explicit restore, отсутствие chained resume и manual
allowlisted document navigation. Destination document перехвачен; реальные
SQL/claim/raw semantics проверены отдельно native. Existing глобальная шапка
имеет mobile overflow; новая панель помещается и не увеличивает document
width. Проверка не называется полной сертификацией responsive платформы.

Actual check_routes: 295 API / 299 bindings / 689 entries; entries равны базе.
Подробная сводка/границы проверки — scripts/pa05/verification.json. Task-only
ZIP проверен по путям, CRC/байтам и SHA-256 manifest. Main staging не затронут;
commit/push/CI/VM — дальнейший пайплайн тимлида.

## PA05 CI fix — 24.12.2026 (Europe/Moscow)

База: acc003cf20a08d5e8e1889af79092f3d9450baec. Изолированный detached worktree;
GitHub plugin подтвердил original commit/tree, Git objects импортированы и
проверены по SHA. Новых commit/ref/push не создавалось. Старые dirty worktree
сохранены. AGENTS.md изучен, дизайн/риски — docs/pa05cifix/design.md.

### Причина

Мой unit test PA05 импортировал routers.progress ради RawRestoreGuardTests.
Тот тянет scientific session/chart_data и scipy. Локальная полная среда
скрыла ошибку классификации теста. GitHub AUTH19 contracts ставит только
scripts/auth19/requirements.txt; Ubuntu/Windows упали на импорте, native
PostgreSQL 16/18 с apps/api/requirements.txt прошли. Подтверждено через
GitHub run 51601627586 и jobs, failure excerpt сохранён в ci_failure.json.

### TDD и исправление

Fresh venv Python 3.12.16 только с AUTH19 requirements воспроизвёл RED:
86 tests / 1 ModuleNotFoundError scipy. Новый import-boundary regression в
полной локальной среде тоже дал RED на той же цепочке. Затем тяжёлый класс
перенесён в native module, ненужные imports удалены из unit. Тело класса и
все assertions не менялись (AST equality отдельно доказана).

Native load_tests дополнен явно, helper count увеличен с 4 до 5. Проверка
raw DataFrame по-прежнему проверяет 402 dataset_limit_exceeded и отсутствие
supersede/commit/session/cookie writes, а не заменяется анализом исходника
или skip. Unit retains 4 lightweight PA05 cases; новая проверка discovery
срабатывает в свежем Python-процессе без scientific stack. Windows encoding
и cwd зафиксированы через UTF-8/sys.executable/absolute root. Рекурсивный
запуск тестов в subprocess отсутствует: child только собирает suite.

GREEN clean minimal: 90 tests, 0 skips; pip check PASS. Scientific packages
реально отсутствуют, user site выключен. Native PA05: 5 PASS / 0 skips.
Изменённые Python files скомпилированы. Local gates описания и AUTH00
reviewed_sources/fingerprints актуализированы. Итоговые gate/routes counts —
scripts/pa05cifix/verification.json.

### Границы и поставка

Production apps/packages, requirements, workflows/matrices, DDL, routes,
operation registry, guard/runtime и wire не изменены. Это CI/test-only fix;
полная JS/образная пересборка и VM deploy не нужны и не заявляются.
GitHub CI нового SHA, локальные Windows/PG18 и full platform gates не
заявляются. Пересборка/activation на VM не выполнялись, secrets/.env не читались.

ZIP — task-only overlay, список scripts/pa05cifix/files.txt и SHA-256 manifest;
worklog — отдельная копия для скачивания. Commit/push после review/local gates
выполняет тимлид; затем дождаться contracts Linux/Windows и native PG16/18.


### Итоговая проверка

AUTH19 contracts: 90 PASS в clean minimal venv, без scientific packages и
без skips. Local gates auth19/auth01/auth00: PASS; AUTH00 69 tests + inventory
check + INDEX parity. Actual routes: 295 API / 299 bindings / 689 entries;
entries идентичны базе, добавлений/удалений нет. Native PA05 5 PASS / 0 skips,
в том числе перенесённый raw guard; AST assertions идентичны исходным.
Python compileall и pip check PASS. Новые runtime/requirements/workflow
изменения отсутствуют, образная/VM пересборка для этого fix не требуется.
ZIP paths/CRC/байты/SHA-256 manifest проверены; основной staging не тронут.

---

## PA-06 — регрессия и поставка, 25.12.2026 (Europe/Moscow)

База e07750cd85a8c222dfaff5768e16ce79e6ef70fb. Синхронизация через GitHub
plugin: original commit/tree/blobs проверены по SHA, изолированный detached
worktree, без новых commit/ref/push. Старые dirty checkout сохранены. Изучены
AGENTS.md, spec_personal_account.md §15–18 и реализованные PA00–05/CI fix.
Baseline CI: 50 workflows success; это не new-working-tree CI acceptance.

### Дизайн и реализация

Matrix AC01–33 со source bindings и фактическими Jest/native/browser proofs.
Строгий verifier не принимает incomplete/missing coverage и неизвестные test
proofs. Light regression включён в существующий AUTH19 contracts discovery,
native INTERNAL MONO — в existing AUTH19 PostgreSQL. Отдельного workflow нет.

AC32 потребовал исправления ранее известного ограничения PA05: тест ширины
panel недостаточен. Адаптированы обе шапки и ModuleNav; labels/hrefs/handlers
сохранены, desktop classes не удалялись. Закрытая ProgressDrawer display:none
и aria-hidden при сохранении DOM/state. Body overflow не прячется. Новый
поведенческий RED показал видимость закрытого aside; после правки GREEN.
Desktop header margin oracle уточнён до exact base class, чтобы не путать
mobile max-xl:mr-0 с удалением desktop mr-5.

Existing preprocessing R1 test вместо произвольных 50ms ждёт фактический
второй POST bounded waitFor. Все assertions сохранены, production pipeline
не менялся. Browser tools PA04/05 получают output/base параметры и strict
whole-document mode, поэтому не перезаписывают исторические protocols.
PA04 mocks дополнены PA05 GET runs (read-only own empty list). Это исправление
fixture совместимости, не изменение API/прав. Clock skew/reload и существующие
keyboard/Back/Forward/contrast/no-polling сценарии включены в final browser.

Native runner — fresh отдельные loopback clusters для official AUTH19 (с
PA00–05), AUTH12, AUTH21, AUTH24 и AUTH16. Added INTERNAL MONO test использует
настоящие Identity/Account/Session и explicit unlimited policy в DB; отсутствие
кошелька остаётся not_configured. Fixture уточнена до реального internal_analyst
role и полной existing migration chain до policy None. Эти ошибки setup не
являются runtime fixes. Чтение не создаёт counters/claims и не touch AUTH.

### Проверки и поставка

Итоговые counts и статусы записываются после complete full runs в
scripts/pa06/verification.json. Критерии: вся default local_gates последовательность
с --with-pa06-browser, Node22 full PGV1314 procedure (renderer/обе web builds/
typecheck), AUTH00 source/INDEX parity, AUTH01, native resource suites и 138
browser cases с синтетическими first-party ответами (не SQL authority proof).
Ранние RED/промежуточные protocols не выдаются за итоговый PASS.

Actual route entries равны базе: 295 API / 299 bindings / 689 entries, новых
paths/methods/operations нет. API runtime, caps/counters, migrations и wire
не изменены. Нет новых privileges/самовыдач или обхода can_save_history.
ADM flows и Демо menu сохранены. DEMO-01 timing discrepancy authority не
переписывался UI-этапом; сроки читаются фактические.

Task-only ZIP, paths/manifest/hash, matrix и worklog. VM runbook содержит все
обязательные coherent build/capture/IPC/A-B/candidate/drain/apply/acceptance/
rollback блоки и дополнительную PA06 UI приёмку. Использовать НОВЫЙ SHA после
teamlead review/full local gates/commit/push/CI, не базу e07750c. VM/secret
access/deploy не выполнялись. Production acceptance не заявляется.

### PA06 gate ordering RED

При просмотре полного порядка выявлено: существующий Jest gate завершает
`typecheck:all`, который удаляет обе .next. Первая полная последовательность
остановлена оператором во время PGV1314 builds (exit130, отдельный interrupted
protocol, не PASS). Воспроизведено отдельно: typecheck:clean → browser даёт
«Could not find a production build», exit1. Исправление: PA06 opt-in browser
gate сам выполняет build:all непосредственно перед Chromium. Проверки не
ослаблены; ниже результат НОВОГО полного прогона после повторного freeze и
AUTH00 regeneration/staging. Ранний interrupted run не подменяет итоговый.

### Независимые проверки до финального полного прогона

- Fresh official native suites, без skips: AUTH19 76 + PA00 14 + PA01 16 +
  PA02 11 = 117; AUTH12 35; AUTH21 17; AUTH24 48; AUTH16 13. Итого 230
  выполнений. Этот AUTH19 discovery стартовал до добавления нового internal
  файла; он не выдаётся за запуск нового case. Дополнительно новая native
  INTERNAL MONO проверка 1 PASS на fresh PostgreSQL (`native-internal.txt`):
  всего 231 выполнение. Следующий штатный AUTH19 discovery автоматически
  включает и `test_auth19_pa06_regression.py`.
- Minimal AUTH19 venv, без SciPy: 93 PASS, zero skips. Научные импорты не
  возвращены в лёгкий CI; новая evidence suite автоматически включена в
  Linux/Windows pattern `test_auth19*.py`.
- Evidence verifier TDD: 3 PASS; 33 AC source bindings PASS. Drawer RED/GREEN
  сохранены. Первый layout UI прогон 95 PASS/1 FAIL (старый substring margin
  oracle), поэтому он не называется финальным GREEN.
- 138 strict whole-document browser cases проходили до добавления последних
  clock-skew/reload assertions. Финальная версия повторяется в последнем
  полном прогоне; соответствующие final browser reports будут перезаписаны
  только её реальным запуском. Ранний успешный лог сохранён отдельно.
- Source freeze, explicit temporary INDEX (`pa06.index` вне checkout),
  AUTH00 INDEX parity PASS; основной Git index пользователя не изменён.

### Обрыв среды и возобновление последнего гейта

После 52 PASS (включая Jest 3824 PASS, 2 SKIP, 0 FAIL, renderer и typecheck)
executor потерял соединение и стал offline во время последней browser build.
Процесс завершить не удалось; итоговый browser PASS на этом месте не заявлен.
После восстановления все файлы/протоколы сохранены. Повторно проверен КАЖДЫЙ
source fingerprint из последнего успешного PGV1314 summary: drift=[].
Возобновлён только незавершённый `personal-account-browser` с build:all.
В непрерывном local-gates.txt явно отмечены обрыв/проверка/возобновление;
это полный набор default gates + browser в двух процессах на одинаковых
исходниках, а не новый отдельный прогон всех гейтов после reconnect.
Две пропущенные Jest-проверки — неизменённая baseline RED evidence suite
scripts/pgv10cert/test_p10cert_red_evidence.test.ts (describe.skip по умолчанию).
PA06 пропусков не добавляет; native suites выполнены без skips.

### Итог PA-06 — PASS

Final verifier exit0: AC-01…AC-33 связаны с реально исполненными proofs;
complete=true/passed=true. Полный набор 53 local gates PASS
(default + opt-in PA06 browser), с документированным восстановлением только
последнего гейта после offline и нулевым source drift.
Jest: 3824 PASS, 2 baseline SKIP, 0 FAIL;
340 suites PASS, 1 suite pending. Browser: 138 PASS на настоящих
built Next pages; последние clock-skew/reload assertions также исполнены.
Native: 230+1 PASS, zero skips.
Minimal AUTH19: 93 PASS. Node22 full PGV1314 CI procedure PASS; обе production
Next builds, renderer build и typecheck PASS. Новых CI/VM claims нет.

Actual route entries равны e07750c: delta=[], 295 API / 299 bindings /
689 entries. AUTH00 inventory/INDEX/source parity, AUTH01 OpenAPI/TS/proxy и
actual check_routes PASS. Все source fingerprints сохранены. Основной Git
index не менялся; commit/push/deploy не выполнялись.

Поставка: scripts/pa06/files.txt, docs/pa06/MANIFEST.json (SHA-256 каждого
файла кроме самого manifest), verification.json, матрица/дизайн/границы среды,
полные исходные protocols (включая явные RED/промежуточные/обрыв), portable
копия PGV1314 и полного Jest. ZIP проверен на CRC и побайтовое равенство.
Отдельно worklog20 и полный VM runbook. Новый SHA и CI — после review тимлидом;
затем штатный coherent API/web/renderer, не e07750c как целевой релиз.

---

## Task ID: PA-06 Windows UTF-8 hotfix

Дата: 25.12.2026 (Europe/Moscow).

Контекст: пользователь сообщил о трёх UnicodeDecodeError в AUTH19 Windows
Python3.12.10/cp1252, test_auth19_pa06_evidence.setUp. Изучены AGENTS.md,
workflow auth19, PA06 tests/verifier/native writer и существующий AUTH01 подход
к Windows locale parity. Основной Git index, main, VM и секреты не изменялись.

Baseline — ранее выданный cisstat-pa06-e07750c.zip, SHA-256
7ed1eb5580f3bda3afe297188ad83bc7cfb2fa18e57b989d16815d5441205292.
Все затронутые preimage файлы побайтово совпадали с ZIP; новый GitHub SHA не
задан, синхронизация main не выполнялась. Работа — incremental overlay поверх
PA06. Другие workspace checkouts и исходные артефакты сохранены.

Причина: Path.read_text() без encoding использовал платформенную кодировку;
UTF-8 acceptance.json не декодируется cp1252 (0x9d), также есть риск cp1251.
В test setup и всех чтениях JSON/протоколов PA06 verifier теперь явный UTF-8,
как и в записи verification.json/native.json. UTF-8-sig для Python AST сохранён.
Нет errors=ignore/replace, перекодировки матрицы в ANSI или обхода PYTHONUTF8.

TDD: новые три unit regression (всего PA06 6): setup/source-only, чтение и
запись завершённого отчёта с кириллицей, strict invalid UTF-8. RED: 5 errors.
Эмулятор сам проверен позитивным контролем при -X utf8: первоначально 1 FAIL,
после перехвата Path.read_text/write_text/open контроль проходит и на UTF-8
host. Это моделирование файлового I/O, не настоящий Windows kernel/новый CI.
Лёгкий AUTH19 corpus minimal venv без SciPy: 96 PASS, zero skips; cp1251 и
cp1252 также 96 PASS каждая, в том числе с -X utf8. Новые unit автоматически
в existing GitHub Windows/Linux test_auth19*.py discovery. Workflow не менялся.
В personal-account gate добавлен обязательный cp1251/cp1252 corpus runner;
AUTH00 reviewed source/fingerprints обновлены. Старая PA02 passed:false/tests0
строка — ожидаемый вывод негативного runner test, виден и при успешном suite.

Риски: спрятать ошибку UTF8_MODE окружением или errors=ignore; повредить
кириллицу при чтении/записи; потерять light dependency boundary; случайно
поменять runtime/route policy. Защита: строгие UTF-8 encodings, реальный corpus
под обеими кодировками с контролем эмулятора, minimal venv, baseline diff,
actual routes/AUTH00 INDEX и AUTH01/AUTH06 паритет.

Итоговые gate statuses и поставка дополняются после завершения запуска.
Full PA06 53 gates/3824 Jest/138 browser/231 native — исторические результаты
прошлой поставки, не повторный прогон этого CI-only hotfix. Изменённые Python
скомпилированы; API/UI, Dockerfiles/Compose и зависимости не менялись; Next/native не повторялись.


### Итог — PASS

Все пять связанных local gates прошли: auth19, auth06, auth01, auth00,
personal-account. AUTH00 69 tests + inventory/INDEX/source parity PASS;
actual route check 295 API / 299 bindings / 689 entries, delta=[] к PA06,
policy observations unchanged. AUTH01 OpenAPI/TS/proxy parity PASS.
PA06 unit 6 PASS, minimal AUTH19 96 PASS, cp1251/cp1252 по 96 PASS, при
-X utf8 также по 96 PASS; zero skips. Python compile PASS. Реальный новый
GitHub Windows CI требует следующего commit/push тимлидом, агент этого не делал.

Incremental ZIP содержит только семь изменённых файлов прошлой PA06 поставки
и новые locale runner, документацию, paths/manifest/protocols/worklog21.
Каждый прежний preimage зафиксирован SHA-256; все остальные файлы прежнего
66-file ZIP побайтово неизменны, включая runtime и исторические отчёты.
ZIP проверен CRC, manifest hashes и побайтовым сравнением с checkout.
Основной Git index, VM и секреты не затрагивались. Для этой CI-only правки
пересборка образов VM не требуется. Порядок: review overlay → новые локальные
гейты → commit/push тимлидом → новый CI. Полная исходная PA06 поставка при
необходимости выпускается отдельно по ранее выданному coherent VM runbook.

---

## Task ID: PA-06: смешанная поставка

Дата: 25.12.2026 (Europe/Moscow).

Пользователь: локальные pgv-png-overflow, admin-resources, pgv1314cert, auth00,
personal-account красные; AUTH19 зелёный. Запрошен реальный traceback и
expected/actual SHA, без предположений о правке карты ради PASS.

Предоставленный AUTH00 лог называет один файл:
tests/unit/test_auth19_pa06_evidence.py, expected 9fe901d1db2f7ba02ff1c42efd007936c9992fedc83cc8ca1c3cf694f58c3334,
actual fcab773c66f8fc46ca4cbdf0508dda3fe609d82bad10730c06107aedd79a0459.
Первый хеш — файл из выданного UTF-8 hotfix; второй — точный файл исходного
PA06 ZIP. Исследованные архивы сами согласованы со своими картами; текущая
копия предыдущего hotfix и её 25 файлов побайтово равны сохранённой поставке.

Вывод: WORKTREE содержит новую карту и старый тест. Staging сам по себе
этого не исправляет; надо восстановить файл 9fe… из hotfix и затем обновить
INDEX согласованных файлов. Старый файл не имеет windows_text_encoding,
поэтому новый locale runner не может импортироваться. То же рассогласование
останавливает независимые actual route checkers. PGV1314 вызывает один из
них в exact routes subprocess; полный PGV traceback не передан, других
PGV ошибок не исключаем и новый полный PGV/VM PASS не заявляем.

AGENTS соблюдён: дизайн — hash diagnosis → isolated RED/GREEN → restore
matching source → source/index/actual-route checks → minimal ZIP/worklog.
Риск — стереть неизвестные правки или переписать inventory под старый тест.
Защита — восстановление единственной известной версии, preimage/target SHA,
неизменная карта, отдельный Git worktree/INDEX, без commit/push/VM/секретов.

В изолированном worktree из базового e07750c и двух прошлых ZIP воссоздана
точная смесь. RED AUTH00 совпадает с пользовательским логом по обоим SHA;
AUTH19 старых 93 теста проходит, route-checkers и locale ImportError падают.
GREEN восстанавливает только тест из hotfix. Git core.autocrlf=true применён
к реальному checkout-index, а не обходу source hashing. Inventory содержательно
не меняется; Python тест компилируется обычным запуском обеих suites.
Подробные результаты сохранены в recovery_mix/protocols/summary.json.

В recovery ZIP один восстанавливаемый исходник плюс доказательства/инструкции.
Нет новой версии API/UI, правки checker, ослабления тестов или регенерации
inventory. Пересборка образов VM не требуется. Основной рабочий Git index
не меняется; временный repro worktree — локальный и изолированный.


Итог изолированного RED/GREEN: auth19 старого набора exit0 (93 tests),
auth00/overflow/admin/pgv-routes/locale exit1. После восстановления только
теста — все шесть subprocess exit0: AUTH19 96 PASS, locale cp1251/cp1252
по 96 PASS без skips, actual route parity 295 API / 299 bindings / 689 entries,
оба reviewed route-delta guards PASS, AUTH00 INDEX parity 615 surfaces PASS.
Git core.autocrlf=true checkout-index проверен; normalized SHA теста 9fe…,
байты inventory после нормализации LF совпадают с исходными, --write не было.
Полные broad suites и полный PGV1314 driver не повторялись: проверены точные
подпроцессы отказа/общий routes шаг. В README дана команда всех пяти исходно
красных гейтов и затем штатного полного прогона на пользовательском Windows.

Содержимое основного рабочего дерева из предыдущего hotfix не исправлялось:
оно уже согласовано. Файл восстановления скопирован из прежнего ZIP с target
9fe… и известным old preimage fcab…. В поставке только этот восстанавливаемый
исходник и новые docs/protocols/worklog/manifest/files. Ни inventory, ни policy
review не включены для перезаписи. CRC и SHA-256 manifest проверены.

Положительная проверка фактического CRLF: тест материализован из INDEX после
удаления только временной repro-копии, подтверждено 140 CRLF строк. Все шесть
GREEN subprocess повторно exit0 на этих байтах; normalized SHA остаётся 9fe….

---

## Task ID: главная - безопасность данных

Дата: 25.12.2026 (Europe/Moscow). База c78f939c5491d8d2a5d332268d30c78d29374baa.
GitHub read-only sync: исходный commit/tree/blobs сверены SHA; новый отдельный
worktree badge-repo, прежние worktrees/правки сохранены. AGENTS.md прочитан.

Запрос: обоснованный кодом краткий текст. Уточнение пользователя: около 140
символов БЕЗ заголовка; заголовок и три отдельные строки описания. Выбран
текст ровно 140 с двумя переносами (45/46/47 символов); замена переносов на
пробелы оставляет 140. Три факта — HTTPS browser/site, server ACL, HttpOnly
blocking cookie reads. Источники Caddyfile/Compose, identity.authorize_run_access,
authentication._authenticated, firstPartyProxy.responseCookies проверены.
Новые гарантии отсутствия любых утечек/шифрования хранения не выдумывались.

План: source/security review → RED точного текста и длины → три строки в data
и whitespace-pre-line в p → targeted UI/proxy/security tests → actual routes/
AUTH00 parity → renderer/Next builds → browser layout → ZIP/VM.

Риски: смешать durability/LTTB с защитой; обещать абсолютную безопасность;
выполнить подсчёт вместе с заголовком; схлопнуть переносы HTML или обрезать
mobile текст. Три строки задаются данными, CSS их сохраняет; на узком экране
допускается дополнительный перенос слов, без потери содержания. Остальные
описания, размеры/иконки/заголовки, auth guards/политики/лимиты не менялись.

TDD: первоначальный RED на старом тексте 2 FAIL/3 PASS; промежуточный текст
под первое требование прошёл 60 checks. После уточнения новый RED 3 FAIL/
3 PASS (текст, длина без заголовка, три строки). Итоговый targeted Jest:
61 PASS в четырёх suites (card/HomeCapabilities/homepage/firstPartyProxy).
Backing security unit: 26 PASS (ownership/password transport), без новых
security behavior changes. Протоколы сохраняются отдельно по фазам; первые
результаты не выдаются за итог нового требования.

Исходники: capabilities.ts, HomeCapabilities.tsx, два existing UI test файла.
Новых API/Next маршрутов, DDL, env или auth операций нет. Local_gates и карта
не переписываются для презентационной правки; existing Jest автоматически
подхватывает обновлённые тесты. Actual route check/AUTH00 HEAD parity и
build/browser результаты добавляются после завершения. VM/секреты не читались,
commit/push/deploy не выполнялись. Для поставки нужен штатный coherent релиз
после нового SHA/CI; базовый c78f939 ещё не содержит новую формулировку.


Проверка layout выявила, что при viewport1440 текущая трёхколоночная сетка
оставляет параграфу ~325px: выбранные три строки переносятся дополнительно.
При полной ширине макета1600 доступно378px. Продукт сохраняет штатные сетку,
14px кегль и весь текст: не добавлены shrink/nowrap/clamp ради числа строк.
Требование трёх строк реализовано как три явных строки описания;
три визуальных строки проверяются на полной ширине макета1600, меньшие
ширины проверяются на естественный wrap без обрезки. Это ограничение явно
указано в README/VM-приёмке; первоначальный 1440-wrap протокол сохранён.
Browser сначала ожидал networkidle (prefetch мешал); readiness уточнена до
DOMContentLoaded + visible heading + document.fonts.ready. Проверки текста,
числа строк на полном макете, темы и отсутствия обрезки сохранены.


## Итог — PASS

61 targeted UI/proxy tests + 26 backing security unit PASS. Renderer build,
обе Next production builds и их проверки типов PASS на Node22.24.0.
Actual routes: 295 API / 299 bindings / 689 entries, added=[]/missing=[].
AUTH00 HEAD parity PASS, 615 surfaces; docs/auth00 не менялся, local_gates
также не менялся. Browser built homepage: 10 PASS (320/768/1280/1440/1600 ×
light/dark), точный текст140, white-space pre-line и отсутствие обрезки.
При1600 —3визуальных строки; на меньших ширинах естественный wrap.
Полные broad local gates/CI и live VM security audit не заявляются.

Task-only ZIP, files/manifest с preimage/postimage SHA-256, все протоколы,
worklog17 и полный VM runbook. Новых DDL/env нет; web/shared UI меняется,
поэтому после teamlead review/local gates/commit/push/CI новый SHA выпускается
согласованно API/web/renderer по регулярному регламенту. Агент не коммитил,
не пушил и не выполнял VM/secret/deploy действий. Основной Git index не менялся.

---

## Task ID: PA-07 - Three new browser-only API commands: POST workspace, POST workspace/restore, and DELETE run (28.12.2026)

База178f1c3021b6ce0e7ef4ac4a1872eb43e47b106f. Задача: жизненный цикл
исследований личного кабинета по разбору spec_personal_account.md.

Реализованы продолжение последней рабочей сессии либо durable workspace,
явное сохранение в кабинете/«Прогресс», логическое удаление с подтверждением,
безопасные legacy ID, видимые модальные подтверждения/история, отсутствие
автоповтора неопределённых записей. Существующий raw restore оставлен отдельным.

Новые3 browser-only API-команды: POST workspace, POST workspace/restore,
DELETE run. AUTH11/CSRF/Account/capability и OWNER/автор для удаления;
проверяется фактический DataFrame, нет новых claims/compute.
Workspace JSON сохраняет типы/float/преобразования/настройки/результаты сессии,
не зависит от TTL. Старое утраченное состояние не реконструируется.
Queued/running/uncertain и незавершённые session jobs блокируют операции.
Ledger+outbox и переключение run выполняются одной транзакцией под run-lock.

Добавлена0041 без изменения прежних SQL: workspace/tombstone и DB-guards
от resurrection/правки квитанции. Shared source files, финансовый учёт,
аудит и документы с собственной retention не удаляются. Это логическое
удаление, не физический purge. Сессия удаляется best-effort, доступ закрыт
авторитетным tombstone даже при отказе cache.

Регистры/DTO/proxy и точные route-delta gates обновлены для3 добавлений.
Regular release проверяет research.workspace/1 до и после stop; старый
несовместимый rollback после первой workspace/tombstone записи запрещён.
Runbook: docs/pa07/vm-release.md; миграция через scripts/pa07/migrate_vm.py.

TDD: первоначальный lifecycle suite RED (отсутствовал research_workspace),
затем8 основных сценариев GREEN; кнопка полного сохранения в «Прогресс»
RED по отсутствию, затем GREEN. Добавлены native HTTP/SQL/конкурентные
и UI регрессии. Все фактические результаты и пределы проверки —
docs/pa07/validation.md и scripts/pa07/protocols/.

Подготовлен task-only ZIP с manifest/preimage/postimageSHA-256 и CRC/byte
проверкой. Главный Git index не менялся; commit/push/deploy не выполнялись.
Секреты VM не читались. Маршруты затронуты явно, считать delta=[] нельзя.
Полный default CI/VM/PNG certification не подменяются локальными проверками.

### PA-07: исправление native PostgreSQL CI (28.12.2026)

GitHub run 52271209051, commit 0569a2afd931e950efff757a4f65f967edf21874:
PostgreSQL 16/18 — 91 тест, одно падение в ARP-01: 41 != 40.
После добавления PA-07 миграции 0041 глобальный pin в
tests/integration/test_arp01_schema_constraints.py остался на 40.

Pin обновлён на 41 с проверкой единственного имени 0041_research_workspaces.sql.
Legacy проверки реальных индексов, trigger и неизменяемости trial/grant/lot
сохранены. Код приложения, SQL, HTTP-контракты и frontend не изменены.
AUTH00 inventory обновлён только по fingerprint исправленного теста.

Результаты повторной проверки и границы приведены в
docs/pa07/pg_cifix/validation.md; протоколы — scripts/pa07/pg_cifix/protocols/.
Поставка — отдельное дополнение к предыдущему PA-07 CIFIX, без перезаписи
операторского worklog16. Commit/push и VM-действия не выполнялись.
Для этого исправления пересборка и миграция на VM не требуются.

---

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

### PA-08 CIFIX: shallow checkout AUTH19 (28.12.2026)

GitHub ff2d7fd315456cf5ee86662de1289bc26c9d2400, run 52307464674:
contracts Ubuntu/Windows упали с 46 ошибками; native PostgreSQL16/18 прошли.
Причина — новые тесты выполняли git show ca0c4c7, недоступный при fetch-depth:1.

Вместо runtime Git lookup добавлена reviewed baseline исходной базы:
692 прежних inventory entries и 45 файлов (4 contract/registry/proxy + 41 SQL).
Тест проверяет её integrity pin и текущие хэши с прежней нормализацией CRLF→LF.
Нет skip/fallback/fetch или вычисления ожидаемых значений по текущим файлам.

Добавлены отрицательные проверки route drift, duplicate IDs, каждого
зафиксированного файла, добавления/удаления миграции и подмены baseline.
Положительная регрессия работает без .git/Git и на CRLF-копии.
Весь AUTH19 — 115 PASS в рабочей и исходной копии без Git; дополнительные
проверки/протоколы — docs/pa08/cifix/validation.md и scripts/pa08/cifix/protocols/.

AUTH00 fingerprints обновлены; entries/API/DTO/SQL/UI и runtime PA-08 неизменны.
Журнал сохранён append-only. Исправление test-only, новых VM-команд не требует.
Коммит, push и действия на VM не выполнялись.

---

## Task ID: PA-09 — удаление исследований без потери результата, 28.12.2026

База production/CI 09712b7080e2599ac6aab159171323b0042558fd.
Оператор: после удаления превышения над 20 оставшиеся записи не исчезают,
ошибка не видна. Диагностика: один run уже скрыт сервером; другой имеет
render/uncertain и обоснованный409. Ни удержания, ни CU не сбрасывались.

Воспроизведены RED: потеря pending dialog при focus/эквивалентном auth/me,
потеря результата DELETE при параллельном overview refresh, закрытие диалога
до отображения409. Исправлены AdminResearchScreen и PersonalAccountRuns:
same-context refresh сохраняет mount/команду; список перечитывается после
успеха; ошибки остаются в диалоге; unknown replay блокируется до проверки.
Удаление не требует предварительного UI-чтения текущего датасета.

Контроль: 23→20→0 через реальный PostgreSQL/ADMIN/MFA/CSRF; полный Jest3848 PASS,
2 skips;60 targeted UI PASS;8 built-page browser PASS (обе оболочки,
320/1440, light/dark, delayed DELETE/focus, protected409). Оба Next build PASS.
Остальные gates/границы: docs/pa09/validation.md, scripts/pa09/protocols/.

API/runtime/DTO/SQL/права/worker guards не менялись;298 API/302 bindings/694
entries, route delta пуст. Native auth19 автоматически включает PA09 case.
AUTH00 обновлён по fingerprints/review. Журнал дополнен append-only.
После CI нужен coherent релиз трёх образов по docs/pa09/vm-release.md.
Commit/push, deploy/recovery и чтение секретов агент не выполнял.

---

## Task ID: PA-10 — подтверждение удаления и обновления списка, 29.12.2026

Синхронизация до a936b7fd2438f6352787fffad7a64a9ab5afc407: отдельный clean
checkout, GitHub tree14e7d9f46353b694d74d9c5fe7c15de0ee7e8951 проверен.
Старые каталоги и INDEX сохранены. Новых коммитов/веток на GitHub нет.

Диагностика оператора VM: три DELETE200 действительно создали tombstone;
осталось19 исследований. Три409 относятся к одной записи render/uncertain,
без tombstone. Общего запрета «после20» нет. В cloud browser при открытии
production наблюдались ChunkLoadError и после одного reload HTTP500 nginx;
доступ к приватной таблице в этом браузере не был получен. Не объявляем
эксплуатационный сбой устранённым или причиной конкретных409.

RED воспроизвёл преждевременное закрытие диалога после ACK DELETE, до GET:
задержка, отказ и stale ответ оставляли результат без подтверждения таблицы.
PersonalAccountRuns теперь сохраняет run_id/итог в диалоге до ручного закрытия,
различает серверный ACK и проверку списка, не публикует stale список. Retry
после ACK — только GET; повторного DELETE из этого диалога нет. Число строк
страницы и её заполнение следующими исследованиями показаны явно.

63 targeted UI tests и native PG23→20→0/20 workspace/ownership/worker tests
прошли. Полные проверки, сборки, browser cases и AUTH00: docs/pa10/validation.md,
scripts/pa10/protocols/. PA07/08/09 browser runners учитывают ручное закрытие
результата. Runtime API/DTO/SQL/guards не меняются, route delta пуст298/302/694.

Worker uncertain/holds, квоты и CU не менялись. Recovery защищённого задания
не входит в UI-патч. ZIP без замены operator-owned worklog16, append-only
helper; после нового зелёного CI — coherent релиз по docs/pa10/vm-release.md.
Агент не выполнял production delete/recovery, deploy, commit и push.

---

## Task ID: PA-11 - удаление незавершённых расчётных операций (29.12.2026)

База 024c26d47038325e4256810009863e825cd2a820, отдельный worktree. Связь между незавершёнными 
worker-операциями и запретом удаления исследования подтверждена кодом и воспроизведением на disposable PostgreSQL.
Связь по run_id; delivery исключён.

Реализовано согласованное удаление из рабочего контура: named ADMIN + fresh MFA/CSRF, обязательное основание,
CAS fence и immutable idempotent receipt. Поздняя публикация блокируется; сведения об исполнителе, аудит и
неподтверждённые удержания running/uncertain сохранены. Queued отменяется с освобождением неиспользованных резервов.
После снятия всех блокировок обычный DELETE исследования доступен. Два API GET/DELETE операции, новая явная аддитивная
миграция 0042. UI: подтверждение, ошибки/квитанция в диалоге, проверка потерянного ответа чтением, история удержаний и переход от исследования к его операциям.

Контракты AUTH-00/AUTH-01/proxy расширены явно; старые SQL и frozen baseline PA-08 сохранены. Проверки и фактические результаты:
docs/pa11/validation.md, протоколы scripts/pa11/protocols/. Регламент VM: docs/pa11/vm-release.md. Секреты VM не читались;
production в этой сессии не изменялся. Коммитов и push агент не делал; Actions остаются отключены по решению тимлида.

---

## Task ID: PA-12 - распознавание и готовность удаления операций (30.12.2026)

База be41261c9e9db19e0b37776808ad669c51dc9ed1, отдельный checkout. Read-only диагностика VM: migration_record=false, checksum_matches=false,
table_exists=false, guard_enabled=false. Причина недоступного удаления — 0042 не была применена; прежний штатный apply не обеспечивал этот шаг.

Список операций дополнен назначением, датасетом/колонкой и связанным исследованием, временем, понятным статусом, видом визуализации/моделью,
профилем/версией документа, удержанными слотами и CU. Контекст виден до миграции; сведения другого account/tenant не подмешиваются,
raw descriptor/данные/ключи не выдаются. Подтверждение удаления показывает тот же контекст. Неготовность схемы имеет точную причину вместо единого сообщения.

В штатном release check добавлен read-only probe новой pinned API image. Apply после остановки publishers автоматически применяет отсутствующую 0042
и проверяет ready до запуска сервисов. Повреждённые/частичные схемы не «чинятся» подменой checksum/guard; rollback DDL не выполняет.
Обновлён regular_release/08_december_2026.md, полный VM-порядок docs/pa12/vm-release.md. Исходная SQL 0042 и финансовые правила PA11 сохранены.
Новых HTTP-маршрутов нет; изменение внутренней release boundary отражено отдельным review PA12 без переписывания замороженных PA08/PA11 baseline.

TDD и фактические результаты: docs/pa12/validation.md, scripts/pa12/protocols/.

---

## Task ID: PA-13 - решения администратора по неподтверждённым удержаниям (30.12.2026)

База 0d11c68af581b61f3b543f0ec99761a3e9762845 (PA-12), подтверждена тимлидом как VM release. Новый изолированный checkout без изменения main/исходных
рабочих деревьев. Для старого PNG со слотом1 и CU0 нужен отдельный административный выбор: удаление операции не означало освобождение резерва.

Добавлены «Удержания, требующие решения» (отдельная выборка старых резервов, не только последние50 удалений), контекст, отдельное подтверждение с обязательным
основанием и явным принятием риска. Для CU>0 выбор: вернуть неиспользованное с сохранением accrued либо учесть весь резерв как расход. CU0 освобождает слот без
расхода CU. Аудит и receipt сохраняются; физическая остановка не объявляется подтверждённой.

Новый named ADMIN/MFA POST hold-decision: Origin/CSRF, строгий body без дублей, Account/worker/reservation binding, fence+reservation_version CAS, idempotency,
mandatory audit. Аддитивные resource/wallet postings сохраняют source/expiry; terminal cancelled/admin_hold_closed освобождает логический глобальный слот.
Поздний результат и повторный расход блокируются. 0043 immutable decisions; 0042/0043 обязательны внутри штатного pinned release apply до up. HTTP DDL не выполняет;
rollback историю не стирает. Новая boundary явно отражена в AUTH00/registry/proxy и PA13 contract extension.

TDD RED/GREEN и фактические результаты: docs/pa13/validation.md, scripts/pa13/protocols/. Агент VM/секреты не трогал, commit/push/Actions не выполнял.
Согласие тимлида на риск и выбор возврат/расход получено в чате.

---

## Task ID: ACCESS-TARIFFS-PAGE — реализация страницы «Доступ и тарифы» (/pricing), 02.01.2027

Реализация по дизайн-постановке docs/access_tariffs_page_design.md после ответов тимлида:
(1) v1 — статическая страница БЕЗ API (персонализация — отдельная задача, страница
кешируемая, без новых API-поверхностей); (2) коммерческий CTA — admin@datasetup.ru
(PRICING_COMMERCIAL_EMAIL, mailto в S1 и S6; cisstat@cisstat.org отклонён); (3) числа
пробного профиля задаются ЯВНО и точно — 14 дней / 100 CU / 10 исследований /
1 одновременное вычисление / 50 000 строк (PERSONAL_TRIAL_FACTS == PROFILE из
apps/api/authentication/personal_demo.py, без «порядка» и «до»); (4) терминология
«микро-CU» в публичном тексте сохраняется (1 CU = 1 000 000 микро-CU).

TDD: контракты страницы зафиксированы тестами — pricing.plan-facts.test.ts (литеральный
пин всех 12 строк таблицы тарифов; строки ВЫВОДЯТСЯ из PLAN_DEFINITIONS сгенерированного
контракта auth01 — ручного копирования чисел нет, изменение тарифов plans.py падает
осознанно; пин конверта, пин коммерческого контакта, запрет ₽ в таблице), PricingPage.test.tsx
(H1, 6 H2-секций, таблица 4×12 с семантикой th scope, примечания, MULTI, CU-карточки,
пополнение с формулировкой тестового контура BillingPanel, dl Q/A ×6 без упоминаний админ-
контура, mailto ×2, aria-hidden иконки, три именованные role="list"), PricingPageBackground.test.tsx
(клон контракта EducationPageBackground: aria-hidden, absolute inset-0 -z-10, rounded-2xl,
токен --wave-home-2 без hex-литералов, пин #EFF6FD/#17212C), page.test.tsx (обёртка
-mt-6/pt-6 симметрична, фон — первый ребёнок, HomeFooter — последний, metadata title /
robots index:true / no-referrer).

Код: packages/ui/lib/pricing.ts (данные страницы: hero, 4 маршрута доступа, PLAN_COLUMNS +
planFactsRows() из PLAN_DEFINITIONS, notes, MULTI, CU_INTRO + 4 карточки, topup, Q/A ×6,
финальные маршруты; иконки lucide), packages/ui/components/PricingPage.tsx (композиция
S0–S6; H1/подзаголовок + шаблон H2 — канон индиго; секции с чертой border-t border-brand
по паттерну PlatformIntroduction; RouteCard без правок компонента; статичные карточки —
паттерн CapabilityCard главной; таблица min-w-[720px] в overflow-x-auto коробке, thead
bg-brand-light/60, text-отметки «Да»/«—»; без "use client" — полностью статичный),
packages/ui/components/PricingPageBackground.tsx (1:1 клон EducationPageBackground под
новым именем — сертифицированные тесты /education не тронуты),
apps/standalone/app/pricing/page.tsx (каркас + metadata, standalone-only), экспорты в
packages/ui/index.ts. Гейты: инвентарь heading-indigo-calibration пополнен осознанно
(13→16 исходных вхождений класса в 7 файлах: +3 в PricingPage — h1, p-подзаголовок,
шаблон H2 секции, одна строка рендерит 6 H2; скан считает исходные вхождения, литералы
класса из комментариев убраны); PGV-00 coverage-оракул: PricingPage.tsx исключён из
scientific render-sites записью reason_class "info_content" (таблица тарифов —
информационный маркетинговый контент без научных данных), реестр 14→15 исключений,
JSON-твин config/visual_registry.json перегенерирован export_registry.ts.

Роуты и карта роутов (AUTH-00): дельта API = 0 (301 API, 2 proxy, 2+2 рендера — без
изменений); новая запись page:standalone:/pricing (kind page 45→46, 700 записей),
биндинг в policy_review.json по прецеденту /education (policy ui.page, stage platform,
effects navigation, admission "UI does not replace backend enforcement"); инвентарь
регенерирован inventory.py --write, --check зелёный; check_committed.py --target index
ok (624 discovery surfaces); unittest test_auth00* — 73 ok. Бейдж «Доступ и тарифы»
главной (HOME_ROUTES[3]), пункт шапки «Тарифы», подменю «О платформе» и ссылка
«Обновить план →» оживлены одной страницей без правки существующих компонентов.

Гейты поставки: локальный полный jest (test:ci) — 346 suites, 3898 passed / 2 skipped /
0 failed (два осознанных обновления пинов PGV-00: coverage-исключение и счётчик
исключений); typecheck:all — ok; сборки обеих оболочек npm run build:all — ok,
/pricing — статический маршрут (○, 664 B / 631 kB). Chromium-верификация собранной
standalone (scripts/access_tariffs_page/verify_ui.cjs по прецеденту pa10/pa13,
playwright-core + CISSTAT_TEST_CHROMIUM_PATH): сценарии «прямой вход /pricing», «клик
по бейджу главной → /pricing», «пункт шапки Тарифы → /pricing» на 320/1440 в light/dark
— все зелёные, pageerror = 0; скриншоты scripts/access_tariffs_page/shots/ (визуальная
проверка: каркас/таблица/карточки/футер в обеих темах, мобильная компенсация обёртки,
горизонтальный скролл таблицы на 320). prefers-reduced-motion не затронут — анимаций нет.

Риски/границы: цены планов и пакетов CU на странице отсутствуют (честные границы 1–2),
формулировка оплаты синхронна BillingPanel (граница 3), «Без тарифного ограничения» с
примечанием о BaselineLimits (граница 4), конверт и план не смешиваются (граница 5),
внутренний пользователь — один пункт Q/A без админ-контура (постановка). Числа конверта —
дефолтный PROFILE; live-лимиты показывает /demo (drift-тест пиннирует значения — изменение
профиля оператором рвётся осознанно). ENG-версия — отдельное решение. Секреты VM не
читались; commit/push/Actions не выполнялись.

---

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

---

## Task ID: ACCESS-TARIFFS-PAGE-FIX2 — доведение остальных пинов route-delta, 02.01.2027

После FIX1 локальный прогон оператора оставил 2 красных шага (pgv-png-overflow,
admin-resources) при 48 PASS — pgv16, auth19, personal-account, ARP08 и auth00
стали зелёными. Первопричина та же: в репозитории несколько независимых пинов
обозреваемой route-delta, и в FIX1 был доведён только scripts/pgv_png_overflow/
check_routes.py. Полный grep по `EXPECTED_ADDITIONS | set(new)-set(old) |
set(b)-set(a) | == reviewed_added | == expected` подтверждает: других живых пинов
дельты инвентаря нет (auth05/auth06 сверяют актуальный ASGI с ТЕКУЩИМ инвентарём
и зелёные, oracle-скрипты — другой домен).

Исправления (только пины дельты, код страницы не тронут):
1) scripts/admin_resources/check_routes.py — "page:standalone:/pricing" добавлен
   в expected-набор (снимок с шага: unittest 74 ok прошёл, упал следующий подшаг
   check_routes на assert set(new)-set(old)==expected).
2) scripts/arp04/check_routes.py — добавлен в кортеж соседних обозреваемых
   добавлений (PA02_READ); reviewed-семантика ARP-04 не изменилась: дельта полей
   по-прежнему ровно lifecycle resource/admission.
3) scripts/arp05/check_routes.py — аналогично; ARP-05 семантика без изменений.
   Оба скрипта — подшаги того же шага admin-resources (local_gates строки 212-213),
   упали бы следом за п.1 и были доведены за один заход.
4) tests/unit/test_pgv_overflow_route_delta.py — фикстура documents() синхронна
   с EXPECTED_ADDITIONS (прецедент PA-02-комментария «the reviewed set stays in
   sync»); pricing добавлен в additions последним (pop()-тампер оракула остаётся
   красным по замыслу). Модуль: 4 ok, включая оба тампер-оракула.

Фактические прогоны дельт (ASGI-паритет не воспроизводим в среде разработки без
научного runtime; на машине оператора 301==301 подтверждён в логах): все четыре
check_routes — DELTA-OK, page:standalone:/pricing в каждом обозреваемом наборе,
удалений нет, семантика существующих маршрутов сохранена.

AUTH-00: source_fingerprints 4 изменившихся файлов перевязаны штатно
inventory.py --write (итого 11 пинов за две fix-фазы), --check зелёный, counts
без изменений (api 301, page 46, 700 записей), test_auth00* — 73 ok. Контроль:
ARP08/PA-08/PA-02-пины и PGV-16 — 31 ok, coverage_gate PASS, pa06 locale-check —
exit 0. Базлайны PA-08/ARP08 не задеты (entries не менялись с FIX1).

Гигиена: в клоне разработки повторно пропали два unstaged-файла app/upload/page.tsx
(первое восстановление не сработало — статус был обрезан при проверке); файлы
восстановлены из git. На поставку не влияет: у оператора файлы на месте (auth00
зелёный в обоих его прогонах, инвентарь 700 записей включает обе upload-страницы).
Поставка: CISStat-ACCESS-TARIFFS-PAGE-FIX2.zip поверх FIX1 (5 payload-файлов +
files.txt + package-manifest.json, побайтная сверка). ВМ: пересборка только образа
web. Секреты VM не читались; commit/push/Actions не выполнялись.
