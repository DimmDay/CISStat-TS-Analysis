# SVIS-11 — проектирование

База main@e37a3227ab992061b60d8332937716ced9638deb; дата03.12.2026.

1. Новый default A4 portrait во всех producer/API/UI/schema layers. Explicit
   figure/A4 landscape остаются в каталоге, immutable history не меняется.
2. Отдельная политика print.layout_version=pgv.science_sheet/1. Новый V01
   builder4/P01-P02 builder5 и caption-facts в identity предотвращают
   переиспользование прежнего print input под новым layout.
3. science_metadata/1 — frozen safe dataset/subject/units/coverage/method
   facts. Никаких current DataFrame/GET/fit при печати. Источники:
   SavedVisualResponse.dataset_identity → durable refs → snapshot;
   PassportSnapshot capture-time facts → durable payload → history → print.
   Отсутствие legacy факта остаётся null с читаемой подписью.
4. Новый отдельный print frame, подключённый ТОЛЬКО по layout marker:
   exact platform notice → конкретный заголовок → dataset/source → признак/
   единицы → структура/date/entity → observed/displayed period/counts.
   Footer: метод/существенные параметры/ограничения, разные даты,
   короткий ref/версия данных/страница. Полные коды/refs остаются в JSON.
5. Shared source geometry получает размеры профиля. У одиночного ряда
   plot-frame вместе с осями —37.5% высоты A4; legend отдельно. Длинные
   поля переносятся; шрифты8.5–9.5pt, поля12mm. Overflow не скрывается.
   Таблицы/матрицы/mixed не наследуют процент одиночного графика.
6. Выбор профиля у VisualExportButton и PassportDocumentsPanel; выбор
   сериализуется явно, frozen revision в Documents имеет человекочитаемый
   profile label. PNG preview использует ровно скачиваемый rendition,
   ZIP preview — frozen metadata; исторический профиль не подменяется.
7. P01/P02: notice вне headerMode; measured page sets; профиль A4 выбран
   пользователем; capture facts не добавляются к старым snapshot задним числом.

Риски/проверки: default drift TS/JSON/Python/routes/UI, cache aliasing,
caption из будущего состояния, дубли header/counts, обрезанные ticks/NA,
технические labels в основном тексте, большие mixed/indivisible rows,
small/large screen SVG, landscape, pHYs, exact legacy SSR, complete gate
case catalogs, полный Jest/DKT-3, AUTH00/strict isolated INDEX и обе builds.

Порядок TDD: unit/HTTP/UI/SSR RED → реализация → compiled worker/Chromium
PNG/DOM checks → complete local gates/builds → task-only ZIP + worklog.
Никаких commit/push/VM secrets; VM build/release — после CI тимлида.

Матрицы: собственный шаблон с фиксированными читаемыми полосами столбцов;
каждая полоса хранит все строки и общий frozen domain/NA. Шкала находится в
`thead`, поэтому повторяется и на вертикальных продолжениях. Mixed: одна
логическая секция начинает отдельную физическую страницу; таблица дробится
по целым строкам, график+оси+легенда+caption — неделимый блок.

Новые application/default factory пути явно сохраняют A4. SQL migration0016
и legacy row-decoder fallback figure сохраняют историческую семантику;
INSERT новой ревизии всегда передаёт `profile_id`, DDL/миграция не нужны.
Печать не переопределяет профиль уже существующей ревизии.

Нативный просмотр выявил отсутствующий контекст CSS variables у общего
серверного chart. Только новый layout получает фиксированную светлую карту,
линия и swatch ряда используют одну source-brand роль; computed stroke
проверяется в Chromium. Старые v1/v2 HTML остаются побайтово прежними.
