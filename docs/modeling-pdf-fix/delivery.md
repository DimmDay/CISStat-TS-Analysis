# Поставка Modeling PDF fix — 0670a99

Распаковать ZIP поверх 0670a999bb76b01deb2449ee04bde59fb66dbad8. Проверить
diff и scripts/modeling_pdf_fix/checksums.sha256, явно подготовить INDEX:

```bash
git add --pathspec-from-file=scripts/modeling_pdf_fix/files.txt
python scripts/local_gates.py --skip-install
```

После commit тимлидом: AUTH00 --auth00-target head и полный GitHub CI.
Нужен новый approved SHA; rerun старого 0670a99 использует старый исходник.
Native pgv-png-overflow-native обязателен до VM: PDF действительно должен
содержать ровно столько листов, сколько заявлено в manifest, во всех томах.
Контрольные суммы прежних поставок имеют исторический scope и не меняются.

Регламент VM — vm.md. Production/runtime renderer меняется; coherent
пересборка и переключение трёх образов по стандартному release workflow.
Никаких VM-команд или чтения секретов агент не выполнял.

Локальные результаты: full PGV CI procedure PASS (188 tests +81 subtests,
439 print Jest, 18 typography, CP1252, typechecks, renderer и обе production
web builds), svis-modeling/overflow/ARP08/source-INDEX parity PASS.
Статус поставки REQUIRES_NATIVE_CI: runtime PDF count дефект здесь не
воспроизведён из-за недоступного браузера; это проверяемый патч-кандидат.
После явного user approval загрузка Chromium блокирована CDN gateway400.
