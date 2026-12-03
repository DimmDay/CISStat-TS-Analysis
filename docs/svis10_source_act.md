# SVIS-10 — акт локальной приёмки

База `89b382800ff3cf1d82fdc7b720457953bac1b819`, 02.12.2026.
Изолированный checkout; main/HEAD и основной Git index сохранены.
Runtime commit/push и VM deploy не выполнялись.

| Требование SVIS-10 | Доказательство | Результат |
|---|---|---|
| Spike: fixed dimensions, real Recharts, JS-off/fonts-ready | Python fixtures → compiled htmlWorker → Chromium143.0.7499.0, Node22.23.5 | PASS, repeat-identical HTML и PNG |
| Frozen axes/legend/units/spec не подменяются | Exact spec/content binding validator; tamper tests; настоящие series styles в ScientificChart | PASS для shared моделей; SVG fallback сохраняет frozen metadata |
| Проба C: фактические columns/NA | Parent bridge из git show: 2 headings на 4 cells; новый мост — 4 column IDs/4 cells | RED → GREEN |
| Проба D: signed scale | Parent терял frozen [-1,1] в wire; новая модель сохраняет [-1,1], center0, palette и NA | RED → GREEN |
| Метод матрицы соответствует экрану | Старый мост возвращал Pearson−0.2 за Spearman+0.6; новый frozen response хранит оба метода, UI передаёт resolved selection | RED → GREEN, native PNG Spearman |
| Несколько серий, break и легенда | Actual/forecast, реальный штрих и цвет, null gap, HTML labels, notes | PASS |
| Metadata версии файла | HTTP PNG/ZIP раньше отвечали X-Render-Payload-Version=v1 на v2; теперь actual wire version | RED → GREEN |
| P01/P02 и headerMode=none | 60 frozen метрик; P01 4 страницы, P02 3; каждая метрика ровно раз, точный notice на каждой странице | PASS |
| Читаемые физические шрифты | Notice/ticks 35.4167 px @300ppi =8.5pt; tick bounding boxes в SVG; кириллица/unknown units | PASS на проверенных A4 формах |
| История v1 | SSR трёх baseline fixtures побайтно совпадает с compiled renderer исходного89b3828 | PASS; v1 notice не добавляется |
| Безопасность/ограничения | Existing sanitizer/CSP/overflow/transport tests + полный PGV13/14 local CI | PASS локально; VM sandbox не сертифицирован |
| Роуты | actual_api288 / bindings292 / inventory678, added=[] / missing=[] | PASS; те же 4 renderer routes, additive version metadata |
| Сборки | Renderer, typecheck:all, production build:all embedded/standalone на Node22.23.5 | PASS |

Тесты: полный штатный PGV1314 local pipeline — 10 checks PASS, Python168,
print Jest422, typography и Windows-parity oracle. Отдельный адресный Python
корпус — 304 PASS, 257 subtests, skips0. Гейты svis-print, svis-primitives,
svis-upload-source, svis-eda, svis-freeze и svis-print-native — PASS.
Это пересекающиеся корпуса, их количества не суммируются.

Native corpus: 13 сценариев; 11 успешных форм (16 PNG-страниц), два
ожидаемых overflow (малый figure и огромная single-page таблица).
В PNG сохранён pHYs11811 px/m =300ppi. Сетевых запросов0; payload не
мутирован. Снятые PNG включены как синтетические контрольные примеры.

Исходные RED/контрпробы: scripts/svis10/protocols/parent-probes-cd-red.json,
selection-red.txt, http-version-red.txt, vm-wire-red.txt, red-python.txt,
red-jest.txt. GREEN: bridge-green.txt, local-gates.txt, native-gate.txt,
chromium.json, legacy-parity.json, python.txt, routes.json; полный source-bound
локальный отчёт и логи — protocols/ci/.

## Явные границы

Общие print/source тела подключены к frozen timeseries, таблицам и двум
принятым continuous heatmap-семействам; generic ScientificChart ветка
подтверждена native несколькими сериями. Остальные семейства продолжают
frozen SVG passthrough. Полная миграция их SOURCE/series styles не объявлена.
Новые typed модели не реконструируют отсутствующие легенды из SVG DOM.

Малый текущий figure-landscape не вмещает полный новый timeseries template:
это доказанный отказ, не успешный export. До публичного rollout нужен
SVIS-11 с выбором/default A4 и новой композицией. Правило 35–40% графика
и переименование основных metadata здесь не реализуются за соседнюю задачу.

Не выполнялись: Docker image build/prune, production UDS/native sandbox,
PG16/18, native Windows, live datasetup.ru, OCR production комплектов.
Наличие локального PASS не разрешает пропускать coherent release acceptance.
Действия на VM — docs/svis10_vm.md.
