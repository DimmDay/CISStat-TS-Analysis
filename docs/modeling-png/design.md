# Моделирование: аудит научных визуализаций, 16.12.2026

База: exact 8c83be6d0b58d55e0a02634bc441d784112ec7dd. Отдельный detached worktree;
предыдущие рабочие изменения не затронуты. Commit/push не выполняются.

Контракт: поддержаны все представления каждой остановки; одно нажатие экспортирует
активное представление, выбранную группу/модель и соответствующий показанный ответ.
При переключении вкладки кнопка получает новую selection и сбрасывает queued state.
Экспорт не запускает вычисления моделей. Сохраняются API/web/renderer контуры.

| Остановка | Экранный источник и печатная форма | Выбор |
| --- | --- | --- |
| Постановка задачи | GET modeling/context, карточки трассы → таблица с evidence/статусом/inputs | validation/preprocessing/eda |
| Структура данных | Тот же смонтированный ModelingTraceabilityOverview | выбранная группа |
| Карта ограничений | Тот же смонтированный ModelingTraceabilityOverview | выбранная группа |
| Генерация кандидатов | POST candidates → научная таблица каталога | availability/level фильтры |
| Базовые модели | Сравнение сохранённых backtests, MASE + полные названия/MAE/RMSE/MAPE/MASE | весь показанный пул |
| Бэктест | Та же диаграмма сравнения; OOF активного кандидата | model_id + frozen state identity |
| Тюнинг | Завершённый model job / legacy tuning response → полные поля результата | показанный завершённый job |
| Диагностика | POST diagnostics → тесты остатков | выбранная модель |
| Сравнение | POST compare → рейтинг и матрица точно совмещённых OOF-ошибок | family/diagnostic/applicability/baseline фильтры рейтинга |
| Выбор | POST selection/evaluate / select → рейтинг, основания и итог выбора | показанный ответ selection + фильтры рейтинга |
| Model Card | POST card → все поля зафиксированной карты | показанная карта |
| Панельный контур | POST panel/backtest → per-entity метрики | identity конкретного ответа |

## Воспроизведение и исправления

1. В base rendererCore.tsx legacy SVG помещается в HTML viewport ширины экранного
   узла (например 926px), а печатная область A4 шире. RED-тест width не находит
   печатного viewport. Снимок пользователя соответствует этой ветке.
2. Исправление для versioned science_sheet/1: дополнительный векторный SVG viewport размера печатной области,
   viewBox равен исходным координатам; оригинальный санитизированный SVG вложен
   без изменения XML/path. Одинаковый масштаб X/Y; шрифты/штрихи масштабируются
   вместе с геометрией. CSS transform, скрытие overflow и растровое растяжение
   не применяются. Высота вычисляется из сохранённого aspect ratio. При превышении
   страницы действует прежний native overflow guard. Неканоничная геометрия без
   записанных размеров сохраняет прежний fallback.
3. Трасса раньше экспортировала все группы вместо выбранной; OOF не передавал
   model_id. Workflow на разных остановках печатал общие статусы GET /state.
4. Producer сохраняет полное тело modeling_source (pgv.modeling_print/1) с контекстом/units в момент
   ответа; сцены описаны config/modeling_print_scenes.json и проверяются Python,
   UI и renderer валидаторами. Данные не читаются из изменяемой сессии при export.
5. UI передаёт response-bound result_ref/context/data_revision. Без показанного
   источника кнопка disabled; старый response другой стадии получает 409, unknown
   selection — 422. JSON/debug UI не показывает служебную identity postJson.
6. Print builder /6 различает новую печатную механику; сохранённые artifacts не
   переписываются. Registry/scene twins и negative fixtures обновляются штатными
   генераторами. Legacy кнопки без новой selection продолжают старый контракт.

## Риски и границы

Дополнение после CI 272daf5: печатный viewport применяется только к листам
science_sheet/1. Исторические payload /1 и /2 без layout marker сохраняют
исходные физические размеры и прежние native overflow-контракты. Санитизация,
CSP, JS-off и отказ при переполнении сохранены. Новые Modeling HTTP-снимки
имеют science_sheet/1; ширина OOF проверяется на реальном synthetic frozen wire
во всех трёх профилях. Legacy native width-oracles восстановлены; дополнительный
scientific width-oracle включён в pgv-png-overflow-native. Причина и протоколы:
../modeling-png-native/delivery.md.

Native Chromium в текущем окружении не выполнен: системный launcher не имеет
binary, загрузка Playwright CDN возвращает 403; cloud browser не получил доступ
к локальному стенду. Автоматический review отклонил альтернативный Chromium как
обход этого ограничения. В пакет включены native-oracles для разрешённого CI/VM
контура. Host SSR/API проверки не являются P01/P02, UDS или VM сертификатом.

## Дополнительная backend-регрессия

58 тестов workflow/model_jobs/tuning_plan прошли. Один существующий тест
`test_workflow_rejects_catalog_only_model_instead_of_fabricating_metrics`
ожидает отказ DeepAR из матрицы применимости, но в этом окружении backend
возвращает 422 «Production backtest ... не реализован». Тот же результат
получен на чистом `git archive` исходного 8c83be6 без правок задачи. Протоколы
`model-workflow-regression.txt` и `baseline-deepar-clean.txt` сохраняются;
этот дополнительный набор не объявляется полностью зелёным.
