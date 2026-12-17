# Modeling native import hotfix delivery

Применить ZIP в корень репозитория поверх
9246b7189e1af7459935dbc831ef52eab048ce39 с заменой. Только delta текущего
исправления; предыдущий pypdf7 hotfix уже входит в этот commit и не меняется.
Полный worklog15.md и TDD/route/AUTH00 evidence включены.

Ошибка GitHub: после успешного нативного рендера четырёх комплектов родительский
Python-процесс не видел пакет apps. ROOT был вычислен, но cwd дочерних процессов
не меняет sys.path родителя. Теперь CLI явно добавляет свой корень в sys.path
и импортирует production validator/PdfReader перед тяжёлым рендером. Схема
проверок PDF/PNG, шрифтов/кириллицы и ненулевых exit остаётся строгой.

PowerShell в прежней .venv (дополнительные зависимости не нужны):

```powershell
git add -f --pathspec-from-file=scripts/modeling_volumes/native_import_hotfix/files.txt
python scripts/local_gates.py --only pgv-png-overflow,auth00 --skip-install
```

Затем полный штатный default прогон, новый commit/push тимлидом, новый GitHub
run. Re-run старого SHA не подхватит исправление. Native-команда в
pgv_png_overflow.yml остаётся прежней и проверяется на disposable PG16/18.
Без native browser/DSN локальный contract PASS не является native PASS.

Поставка не меняет apps/, packages/, renderer, SQL или Docker inputs; для
этого hotfix нет дополнительных VM build/up/apply/миграций. Основная поставка
томов/PDF требует прежнего штатного coherent API/web/renderer релиза нового
approved SHA после полного зелёного CI/native. Агент не commit/push и не
выполняет VM-действия.

Пути изменений: scripts/modeling_volumes/verify_native.py;
tests/unit/test_modeling_volumes_native.py; scripts/local_gates.py/.md;
docs/auth00/policy_review.json/inventory.json; docs/modeling-volumes/native-import/;
scripts/modeling_volumes/native_import_hotfix/; worklog/worklog15.md.
Canonical точный состав ZIP — files.txt в папке hotfix.
