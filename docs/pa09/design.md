# PA-09 — разбор и проект исправления

## Наблюдение

На /admin/research после удаления нескольких записей оставалась страница
из 20 строк, без заметного сообщения об отказе. Оператор подтвердил:
диалог есть, после подтверждения строка остаётся. В Network были отменённый
overview, новый overview и runs; затем обнаружены HTTP409 и HTTP403.

Без токенов/данных исследования проверены метаданные двух run: первый
сервером уже не возвращается; второй существует, его ownership bound,
рабочая session не соответствует run, активных model/tuning hints нет,
но есть ровно один worker render/uncertain. Предыдущий SQL-запрос исследовал
только PostgreSQL; повтор через реальные фабрики подтвердил оба backend
Postgres и разницу между уже скрытым run и защищённым worker-отказом.

## Воспроизведение

Контроль без ошибки UI: 23 обычных run удаляются до 0 и в компонентном
тесте, и через реальный PostgreSQL/ADMIN/MFA/CSRF. Поэтому пагинация 20
не является причиной запрета.

Три RED: same-context focus refresh уничтожает pending dialog; refresh
внутри незавершённого DELETE теряет завершение/обновление списка; 409
закрывает диалог до показа причины в нём.

## Исправление

AdminResearchAccount использует неизменную callback чтения в пределах
context-key и ref текущего auth snapshot. Новая копия auth/me с теми же
полями не запускает повторный mount. Background read оставляет прежний
валидный data/PersonalAccountRuns на месте до результата; ошибка чтения
снимает data. Context-key дополнен account_type; смена scope по-прежнему
снимает старый компонент и его поздние результаты.

PersonalAccountRuns привязывает чтение к значениям контекста, а не ссылке
на объект AuthSession. DELETE открывает подтверждение без workingRun GET:
удаление адресует run_id, не заменяет текущий датасет. Серверные проверки
остаются прежними. Диалог живёт до успеха; ошибка находится в нём,
feedback не крадёт у него фокус. Unknown outcome блокирует повтор и использует
прежнюю read-only reconciliation. После успеха refresh возвращает первую
страницу и перечитывает список, даже при одновременном обновлении overview.

## Риски

| Риск | Защита |
| --- | --- |
| Данные старого Account после refresh | Полный context-key remount, generation/abort fence; исходные privacy tests |
| Потеря команды при возврате фокуса | Сохранённый mount и scalar context dependencies; delayed DELETE browser test |
| Скрытый серверный отказ | Alert внутри native modal, сохранённый pending; screenshot/viewport/focus assertions |
| Повтор неизвестной записи | Confirm disabled до reconciliation; единичный command test |
| Обход действующих удержаний | Backend/API/SQL/worker guards побайтно не менялись; protected 409 browser case |
| Ошибка только после 20 строк | Native 23→20→0 и browser переход со второй страницы |

Новых bindings, migrations, capabilities и финансовых операций нет.
Функциональность admin/research и общий компонент действий проверены в обеих
оболочках. Неподтверждённое render-задание требует отдельного recovery,
а не обхода проверки удаления.
