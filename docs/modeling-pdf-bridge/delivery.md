# Modeling PDF bridge — поставка поверх da9a4ea

Распаковать ZIP поверх da9a4eaa12439589a615cad3b4f1880e9ffc0f63.
Причина/доказательства/границы проверки — design.md, результаты — verification.json.
В пакете только новые/изменённые файлы этой задачи, исходники/layout renderer
и предыдущие manifests не переписываются. Проверить checksums и diff, затем
явно подготовить INDEX и выполнить полный локальный регламент:

```bash
git add --pathspec-from-file=scripts/modeling_pdf_bridge/files.txt
python scripts/local_gates.py --skip-install
```

После commit тимлидом — auth00 с --auth00-target head и полный GitHub CI.
Для VM нужен новый approved full SHA, а не база da9a4ea. Coherent rollout
API/web/renderer по vm.md, без copy-in-container и без одного restart API.
Заново запросить PDF текущего результата. Старые failed jobs остаются историей.

Тестовая authority substitute не выдаётся за PostgreSQL certification; новый
регресс включает реальный Execution/bounded child, но controlled renderer bytes.
Ни native Chrome, ни SQL credentials/секреты VM для этого не используются.

Итоговые проверки: protected corpus9/9; adjacent113 pytest+15 unittest;
svis-modeling/overflow/admin-resources PASS. Полная PGV CI procedure PASS:
188 tests+81 subtests,440 print Jest,18 typography,CP1252,оба typecheck,
renderer и обе production web builds. AUTH00 source/INDEX613 parity PASS
через отдельный INDEX, рабочий INDEX не изменён. Полные протоколы и sealed
evidence в scripts/modeling_pdf_bridge/protocols.
