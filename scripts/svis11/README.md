# SVIS-11 — A4 scientific print

Применять ZIP поверх main@e37a3227ab992061b60d8332937716ced9638deb.
Исходный SVIS-10/hotfix повторно поверх него не распаковывать.
В `files.txt` — только новые/изменённые файлы текущей задачи относительно базы.
Артефакты `data/artifacts/objects`, node_modules, .next, venv и секреты в ZIP
не входят. Рабочий Git index, HEAD и GitHub не изменялись.

1. Распаковать в корень локального checkout, review по design/acceptance.
2. Проиндексировать всю дельту из files.txt, включая AUTH00 maps и новый CI.
3. `python scripts/local_gates.py --skip-install` (или без skip при отсутствии deps).
4. Commit/push выполняет тимлид, дождаться всех зелёных CI.
5. VM pull и согласованная пересборка api/web/renderer одной ревизии — по
   docs/svis11_vm.md; deployment review/drain/apply по docs/pgv13_release.md.

Адресный контракт: `--only svis-sheet,svis-print,auth00,jest`.
Нативный: установить Chromium из закреплённого Playwright, задать
CISSTAT_TEST_CHROMIUM_PATH и выполнить `--only svis-sheet-native`.
Отсутствие браузера не даёт PASS. Host evidence не заменяет VM/native cert.

Полный состав работы/риски: docs/svis11_design.md; акт: docs/svis11_acceptance.md;
журнал: worklog/worklog13.md. PNG в protocols/native — синтетические образцы,
их размер/смысл проверены до упаковки. Runtime/application версия печати
меняется; старые готовые документы не перезаписываются.
