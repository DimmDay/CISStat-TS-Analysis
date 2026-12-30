<!-- PA13-PGV-FIXTURE-CIFIX-20261230 -->
## 30.12.2026 — PA-13 CIFIX: согласование тестовой фикстуры маршрутов

После локального прогона тимлида единственный красный gate — pgv-png-overflow: фикстура test_exact_reviewed_additions_are_accepted не содержала POST …/hold-decision, уже обязательный в проверяющем скрипте PA13. Воспроизведено на исходной поставке PA13 (16 tests, 1 failure, тот же missing_added).

В tests/unit/test_pgv_overflow_route_delta.py добавлен независимый статический PA13 маршрут и негативная проверка его удаления/переименования. Защитный route validator/EXPECTED_ADDITIONS и runtime не меняются. Штатно пересоздан AUTH00 fingerprint тестового исходника; route entries/counts/политики и43 SQL-файла сохранены. Протоколы и проверка стабильности файлов до/после: scripts/pa13/cifix/protocols/.

ZIP — только дополнение к ранее распакованному PA13; journal дописывается append helper. Реальные INDEX/ветка main, GitHub Actions, production и секреты VM агент не менял. Дополнительного VM релиза для самого test-only CIFIX нет; первоначальный PA13 остаётся по прежнему coherent регламенту.
