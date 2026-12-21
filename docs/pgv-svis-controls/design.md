# PGV-SVIS — панель экспорта PNG, 21.12.2026

База: bd302f05c2110a3933daae10b0031be6dd2f695e.

## Исследование и решение до реализации

Обе оболочки standalone/embedded используют packages/ui. Все обычные,
компактные и tab-specific PNG controls проходят через VisualExportButton,
включая VisualExportChartScope, EdaTabExport и PreprocessingTabExport.
Отдельная реализация — ForecastExportMenu; она тоже требует изменения.
PassportDocumentsPanel использует тот же PrintProfileSelect для создания
документов, но его последующие кнопки скачивания готовых файлов не выбирают
профиль. Других реализаций подписи «Формат печати» в UI нет.

1. В VisualExportButton создать отдельный непрерывный горизонтальный ряд
   «Формат печати — select — PNG button». Подсказки, ошибки и статусы остаются
   самостоятельными строками. Modeling content selector/PDF/CSV сохраняются.
   На узкой поверхности ряд прокручивается горизонтально в своих границах,
   элементы не переносятся и не расширяют страницу.
2. В ForecastExportMenu сгруппировать print selector с PNG, CSV/JSON оставить
   отдельной строкой. Надпись действия «Скачать PNG»; прежние handlers/audit.
3. PrintProfileSelect всегда предлагает ровно два A4 профиля. Убрать ставший
   ненужным documentsOnly. Default A4 portrait не меняется. Каталог TS/JSON,
   API и renderer сохраняют figure-landscape для старой immutable истории.
4. Удалить dark:* color overrides селектора: платформа уже инвертирует
   neutral-* через CSS variables. dark:text-neutral-300 давал #3B3E47 вместо
   светлого текста, dark:text-neutral-100 — тёмный текст select, а
   dark:bg-neutral-900 — светлый фон. Использовать text-neutral-600 и
   bg-white/text-neutral-800 с существующим общим preset обеих оболочек.

## Риски и проверки

Не менять научные данные, print layout/schema, identity, request handlers,
маршруты, guards, job lifecycle или сохранённые документы. Проверить explicit
A4 selection/re-export и disabled/submitting/queued/error, modeling PDF/data,
отдельный прогнозный exporter и готовые документы. TDD: расширить существующий
svis11-profile (он уже входит в svis-sheet Linux/Windows), сначала RED.
Настоящий Chromium + CSS из существующего Tailwind preset проверит геометрию
и computed contrast обеих тем на 320/768/1440px, обе ориентации, обычный,
compact/blocked, modeling и forecast. JSDOM не считается проверкой CSS.
Далее targeted Jest, route check/AUTH00 с временным INDEX, обе production
builds. Полные default gates и CI нового SHA выполняет тимлид до релиза.
VM — весь штатный coherent API/web/renderer release по
regular_release/08_december_2026.md; никаких base-only compose up.
