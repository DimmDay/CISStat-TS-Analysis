# Modeling PDF physical page containment — база 0670a99

GitHub run 50074350051, postgres16 job 154377919259: Chromium сформировал
94 страницы/5 томов landscape и 66 страниц/4 тома portrait, но production
API validator отклонил PDF на encryption/page count. Это счётчик DOM-плана,
а не доказательство фактического числа страниц внутри каждого PDF. Сохранён
traceback; исходных PDF в GitHub логе нет, expected/actual там не напечатаны.

## Причина и решение

preparePdfVolume помещал источник 300ppi в физический mm-лист посредством
absolute positioning и transform scale(0.32). Transform уменьшает отрисовку,
но не устраняет layout overflow исходного слоя. Неограниченная обёртка может
фрагментироваться при печати Chromium; также есть субпиксельное расхождение
между округлёнными 2480/3508px и 210/297mm. Обёртка листа теперь явно
border-box с overflow:hidden и break-inside:avoid. Последний лист сохраняет
break-after:auto. Исходные научные поверхности уже прошли проверку fit,
размер шрифта, геометрия, padding и table pagination не меняются. Не режем
таблицы на произвольные части, не фильтруем/удаляем PDF pages и не ограничиваем
pageRanges ради получения ожидаемого числа страниц.

Правка находится в общей production/native функции. PNG-путь её не вызывает.
Строгий API validator, пределы 100/20 страниц, 50MiB, active PDF rejection,
source/cell coverage и проверки hashes не изменены. Print identity/протоколы
и HTTP маршруты сохраняются. Не сбрасываем failed/uncertain или число попыток.

## Проверки и границы доказательств

RED: новый тест наблюдает отсутствующий overflow барьер; GREEN: все 5 тестов
общего сборщика. JSDOM не доказывает фактическую PDF pagination Chromium.
Два новых теста добавлены в strict Jest inventory (437 -> 439, старые сохранены).
Добавлен Python контроль: одна PDF-страница обеих A4, лишние/пропущенные
страницы по-прежнему отклоняются. Native oracle дополнен отдельным one-sheet
probe каждой A4 и проверкой каждого PDF folio: том, локальный и глобальный
номер страницы. Старые проверки searchable Cyrillic, последней строки500,
embedded fonts, всех table fragments и production API validator сохранены.

Локальный /usr/bin/chromium — неработающая оболочка, binary отсутствует.
Первоначальная загрузка Playwright Chromium1200 была отклонена auto-review.
Затем пользователь явно разрешил штатный Chromium143.0.7499.4/Playwright1.57.0.
Повторная штатная установка завершилась сетевым GatewayExceptionResponse400
на официальном CDN. Обходы не выполняются. Native proof и реальная PDF
pagination локально не подтверждены; это кандидат до зелёного native CI.

Работа в отдельном detached worktree 0670a99. Источники прежних задач
сохранены. Commit/push, VM и staging рабочего INDEX агент не выполняет.

Основание анализа overflow: W3C CSS Transforms, transformed elements —
https://www.w3.org/TR/css-transforms-1/#transform-rendering . Масштабирование
не сокращает scrollable overflow до визуального размера. Вывод о причине
лишних физических листов — inference по исходнику и GitHub traceback;
его должен подтвердить реальный native-прогон с production validator.
