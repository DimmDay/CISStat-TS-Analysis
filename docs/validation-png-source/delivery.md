# Применение validation PNG source

База: 59849989f8926f083c520440ef9c07b54cfd241d, main.
Агент не выполняет commit/push или переключение production.

## Локально (PowerShell)

Распаковать ZIP в корень checkout этой базы с заменой файлов. Проверить
diff, установить штатные зависимости при необходимости (Node22), затем:

```powershell
git add --pathspec-from-file=scripts/validation_png_source/files.txt
python scripts/local_gates.py --only svis-sheet,svis-print,svis-freeze,svis-validation-preprocessing,svis-dataset-meta,svis-upload-source,pgv-png-ssr,pgv-png-overflow,admin-resources,auth00,pgv1314cert --skip-install
```

После адресной проверки — полный `python scripts/local_gates.py --skip-install`.
Commit/push выполняет тимлид, затем требуется зелёный CI нового SHA.
В архиве полный worklog/worklog15.md, прежняя история сохранена побайтно.

Поправка ARP-08 pin поверх первого ZIP: распаковать отдельный hotfix,
затем выполнить staging и два гейта из `arp08-pin-hotfix.md`. Runtime-файлы
предыдущего PNG исправления сохраняются; hotfix не требует повторной выдачи
доступа/CU и сам по себе не меняет образы.

## VM после commit/зелёного CI

Изменены исходники API. Требуется штатный coherent API/web/renderer release
по `regular_release/08_december_2026.md` §§4–17: exact согласованный SHA →
build → capture actual baseline/ordered Compose inputs → prepare-ipc → A/B →
candidate → SIGKILL/recreate candidate → preflight → drain → stop publishers →
apply --quiesced → live API/UDS → HTTP/UI. Применять текущую release.py,
сохранять aware rollback reference, старые bundles/images/volumes/holds.
Новых миграций, ENV, выдачи access period/CU нет. Base-only compose up
не заменяет этот процесс. Секреты/config dump не выводить.

Первая команда (только чтение, вернуть вывод перед следующей командой):

```bash
cd /opt/cisstat/CISStat-TS-Analysis && git status --short && git rev-parse HEAD
```

Следующие команды выдаются по одной после проверки результата и текущего
согласованного SHA/bundle, без подстановки исторических image/IPC IDs.
Число uncertain считывается актуально при drain; исторические восемь не
объявляются завершёнными и не сбрасываются.

## UI приёмка

1. Загрузить обычный временной CSV/demo, перейти в «Валидацию». Для отдельной
   регрессии не подтверждать «Структуру» перед этим: отсутствие записанной
   session.date_column больше не должно ломать экспорт, если валидация уже
   разрешила реальную временную колонку.
2. Запустить валидацию ЗАНОВО после обновления API (новый result_ref). Проверить
   «Типы данных» → «Скачать PNG»: 202/job, затем готовый новый V01 в «Документах».
   Скачать и открыть PNG: имя датасета, временная колонка, матрица типов/сводка.
3. Повторить для остальных восьми таблиц, у которых на экране доступна кнопка:
   диапазоны, логика/хронология, уникальность, включённость, связи, текст,
   регулярность, достаточность. Для видов, требующих правил, настроить их
   штатным UI и снова выполнить валидацию.
4. Повторить после подтверждённой структуры. Старый экран после смены контекста
   должен получить отказ; новое выполнение и новый PNG должны работать.

Старые frozen результаты/failed документы не переписываются. Если временная
колонка не определена вовсе или указана отсутствующая колонка, обязательные
refs не выдумываются. Полный PGV13/14 content/visual/OCR/job-download акт
остаётся отдельным; technical rollout/HTTP приёмка его не заменяют.
