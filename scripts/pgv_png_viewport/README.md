# PGV Recharts viewport fix — apply on8675abc

Реальный frozen SVG926×354 с width:100%;height:100% воспроизвёл ровно тот же
413/content1860 в Chromium. Исправление сохраняет его viewport и XML, подключает
известную light chart palette. Нет изменения API/worker/квот/DDL/научных данных.
Слишком большой SVG по-прежнему413. PGV-CERT на VM ещё не утверждается.

Распаковать ZIP в корень локального checkout8675abc. Просмотреть файлы и
подготовить INDEX именно текущим манифестом (не подсказкой auth25):

```powershell
git add --pathspec-from-file=scripts/pgv_png_viewport/files.txt
python scripts/local_gates.py --skip-install
```

Перед full local PGV нужен Node22 и собственная npm ci установка ЭТОГО checkout,
без ссылки на соседний node_modules. Строгий workspace_dependencies guard
сохранён. В нашем первом общем прогоне он выявил именно такую ссылку окружения;
после отдельного npm ci на чистом8675abc+task overlay повторён полный PGV CI
procedure. Исходный FAIL и новый PASS сохраняются отдельными протоколами.
Нативные случаи проверяют скопированный responsive SVG-формат с синтетическими
точками, полные HTML/SSR/PNG байты, shape/color/dimensions и native PG/AUTH13.
Это не замена приёмки конкретного пользовательского PNG на новой VM ревизии.

Commit/push выполняет тимлид. Полный VM порядок — docs/pgv_png_viewport_vm.md.
После pull нужен НОВЫЙ coherent API/web/renderer release bundle. Старый
490805cdd38d сохраняется. Legacy recover_refusal.py для нового failed job не
запускать, reserved не обнулять. Повторить экспорт того же frozen результата;
новый датасет и повторный научный расчёт не нужны. PNG искать в Документы
исследования → Визуализации. После проверки Графика повторить Распределение.
