# Структурированные отчёты Modeling — база 85dec67

Поставка для наложения на 85dec67875f6badea62b65e53dbd929bb7827b4e.
Новых URL, зависимостей, миграций, ENV, topology и transport boundary нет.
Существующий POST /v1/documentation/runs/{run_id}/visuals дополнен format=data:
200 application/zip; прежний PNG — 202. В OpenAPI документирован ответ 200.

## Поведение для аналитика

Одна кнопка экспорта у текущего показанного представления. В селекторе:
«Научный отчёт PNG / комплект страниц» или «Полные данные CSV/JSON (ZIP)».
PNG автоматически пагинируется; профиль остаётся явным выбором пользователя.
Data ZIP скачивается сразу, без SVG, renderer, job, новых print artifacts или
lazy-transfer. Временный blob URL освобождается. Ошибка не переводит PNG в queued.

CSV таблиц содержит ВСЕ выбранные строки и фильтры. source.json и
source-values.csv содержат ПОЛНЫЙ frozen аналитический ответ/params, включая
другие модели в том же ответе; это явно написано в UI и README архива.
metadata.json несёт source identity/context/revision/units/selection и состав
таблиц; manifest.json — размеры и SHA-256 файлов. CSV UTF-8 BOM, quoting;
строки, похожие на spreadsheet formulas, экранированы апострофом, JSON точный.
Null в CSV — пустая ячейка; в source-values.csv сохранены JSON Pointer и тип.
Никакого пересчёта, округления source JSON или скрытого top-N.

## Все остановки

| Остановка / представление | Печать | Полная выгрузка |
| --- | --- | --- |
| Трасса: Валидация | Выбранная группа, состояние, evidence, блокеры, inputs | Та же группа в CSV; полный ответ в JSON |
| Трасса: Предобработка | То же для preprocessing | То же |
| Трасса: EDA | То же для eda | То же |
| Кандидаты | Выбранный каталог/фильтр, статус, действия, причины и правила | Все выбранные кандидаты + исходный каталог |
| Базовые модели | Прежний OOF-график выбранной модели, полная ширина | Все её OOF-точки; исходный ответ |
| Бэктест | OOF выбранной модели либо график сравнения с метриками | Все выбранные точки/метрики + полный ответ |
| Тюнинг | Сводка, победитель, ВСЕ trials (все 9 метрик), folds, условия | Включая promoted_backtest/OOF без сокращения |
| Диагностика | Контекст/α, все тесты, пояснения и параметры отдельно | Полный diagnostic response |
| Сравнение | Все метрики рейтинга, baseline/fold evidence, согласованная с фильтром матрица, условия | Все выбранные таблицы + полный ответ |
| Выбор модели | Рейтинг, основания выбора/ансамбля, baseline и условия | Весь ответ analysis/selection |
| Model Card | Содержательная карточка; технические массивы и подписи заменены явными ссылками на CSV/JSON | ВСЯ карточка, включая OOF и технические подписи |
| Панельные метрики | Все сущности / явный entity filter, readable bands | Все выбранные метрики + исходный panel response |

Графики OOF сохраняют прежний full-width SVG viewport и aspect ratio.
Legacy /1 и /2 без science marker сохраняют intrinsic geometry. Старые
modeling_scene/1 и immutable snapshots валидируются и не переписываются.
Новый report marker pgv.modeling_report/1 и builder visual_exports/7 исключают
переиспользование старого print input для новой композиции.

## Переносы и пределы

Полосы колонок повторяют identity. Длинные ячейки делятся на целые Unicode
code points без усечения; видимые номера записей/продолжений связывают части.
Длинные заголовки получают стабильные псевдонимы с полным ключом в отчёте.
Measured pagination сохраняет каждую строку/fragment, повторяет thead,
metadata и footer; разделы отчёта заполняют общий поток страниц. Prefix fitting
ограничивает число полных DOM-проверок больших таблиц; P01/P02 идут прежней веткой.

Лимиты 20 страниц / 50 MiB / 60 секунд не повышены. Действительно большой
печатный отчёт может быть отвергнут; CSV/JSON доступен независимо от рендера.
У выгрузки данных отдельный предел 50 MiB суммарных распакованных файлов;
превышение — полный отказ, без частичного ZIP. В этой фазе нет PDF/томов или
предварительного точного прогноза страниц: геометрию принимает только renderer.

## Авторизация и проверка

Data mode использует тот же owner/write gate, view selection allowlist,
обязательный result_ref показанного ответа, сравнение с frozen context/revision
и CAS текущего durable run до и после подготовки архива. Новый lazy artifact
в data mode запрещён. Факт запроса скачивания аудируется без фиктивного
подтверждения сохранения пользователем. Заголовки no-store/nosniff сохранены.

Route review: docs/modeling-reports/route-review.json. Семантика всех 687
inventory entries прежняя; изменились только три evidence.line. Administrator
wire и SQL hashes прежние. ARP08 pin обновлён после сравнения, verifier не ослаблен.
Новые helpers/tests/native scripts включены в reviewed_sources.

TDD и конечные протоколы — scripts/modeling_reports/protocols/. `svis-modeling`
включает unit, real HTTP, UI, table fragments и compiled SSR. В existing
pgv-png-overflow-native включён строгий native oracle: пять крупных frozen
сцен, обе A4 формы, все fragments один раз, overflow/page limit, PNG 300 ppi,
нулевой network. Native локально не выполнен из-за недоступного Chromium;
установка альтернативного браузера не предпринималась. CI/VM acceptance нужна.

## Применение

После распаковки просмотреть diff/манифест и явно подготовить INDEX:

```bash
git add --pathspec-from-file=scripts/modeling_reports/files.txt
python scripts/local_gates.py --skip-install
```

После commit: `python scripts/local_gates.py --only auth00 --auth00-target head --skip-install`.
На разрешённом host/CI с установленным Chromium и disposable PG DSN:

```bash
python scripts/local_gates.py --only svis-print-native,svis-sheet-native,pgv-png-overflow-native --skip-install
```

Рабочий INDEX агента не stage; parity проверяется отдельным временным INDEX.
Commit/push/VM агент не выполняет. Нужна coherent-пересборка API/web/renderer
по docs/modeling-reports/vm.md, после нового согласованного SHA и зелёного CI.
Контроль SHA ZIP и отдельных файлов — scripts/modeling_reports/checksums.sha256.
Исторические manifests/checksums других поставок остаются в своём scope.


## Зафиксированная проверка

3728 Jest PASS / 2 исторических skipped; AUTH0069/69; 11 связанных local
 gates и полная pgv1314cert процедура PASS. Последний sealed CI включает
188 Python tests,433 print Jest, typography, CP1252, routes/inventory,
typecheck и production build обеих оболочек. Архив hash-bound evidence:
scripts/modeling_reports/protocols/pgv-ci-evidence.zip. Нужен отдельно новый
native CI; task certification/VM acceptance не выдавались. Итоговая сводка —
protocols/verification.json. Начальные RED и промежуточные прогоны сохранены
отдельно и не являются финальной приёмкой.

НД в печатной таблице — компактное обозначение отсутствующего/неопределённого
показателя; расшифровка повторяется в thead. Обычные строки не дублируют
identity дополнительной надписью «Запись», номера нужны продолжениям.
