# Проверка PA-07 native PostgreSQL CI fix

Дата: 28.12.2026. Исходная локальная база 178f1c3021b6ce0e7ef4ac4a1872eb43e47b106f
+ предыдущая полная PA-07 CIFIX поставка (SHA256 в protocols/scope.json).
GitHub failing run 52271209051 на commit 0569a2afd931e950efff757a4f65f967edf21874.
Полученный read-only исходник упавшего теста побайтно совпал с локальным preimage.
Синхронизация ветки, commit и push не выполнялись.

## RED

Оба GitHub job PostgreSQL 16/18: 91 тест, ровно одно падение — устаревший
глобальный pin 40 при существующей migration 0041. Выдержки логов:
scripts/pa07/pg_cifix/protocols/github-pg16-red.txt и github-pg18-red.txt.

Локальный strict runner на свежем одноразовом PostgreSQL 16.2 воспроизвёл
тот же результат: 91 тест, одно падение, без ошибок и пропусков.
Протокол: native-red-summary.txt. Отдельная проверка самого version assertion
до SQL: local-pin-red.txt.

## GREEN

| Проверка | Результат | Протокол в scripts/pa07/pg_cifix/protocols/ |
| --- | --- | --- |
| Полный strict native admin suite, PostgreSQL 16.2 | 91 PASS, 346.492 с, без skips | native-green.txt |
| admin-resources | PASS: 71 Python + 62 Jest; route/contract/ARP08 checks | contracts.txt |
| auth06 | PASS: 3 Python + 56 Jest; proxy generation check | contracts.txt |
| AUTH00, отдельный INDEX | PASS: 73 теста, 618 discovery surfaces, полная parity | auth00-index.txt |
| Future/duplicate migration negative controls | ожидаемый FAIL | controls.txt |
| Python compilation и сравнение runtime/SQL | PASS | scope.json |

AUTH00 проверен через временный GIT_INDEX_FILE. Основной INDEX сохранён
побайтно; автоматический staging рабочего INDEX не выполнялся.

## Сохранение контракта

Сверка с предыдущим PA-07 CIFIX ZIP: поменялся только source fingerprint
tests/integration/test_arp01_schema_constraints.py в AUTH00 inventory.
Все entries/маршруты, DDL, файлы apps/ и packages/ идентичны прежней поставке.
Хэши SQL также сверяет ARP08 verifier в admin-resources gate.
Весь код SQL-проверок legacy схемы и второй тест побайтно сохранены.
Точный diff двух изменённых существующих файлов: protocols/change.diff.

Негативные проверки: воображаемая миграция 0042_future.sql и второй файл
0041_conflicting_number.sql по-прежнему вызывают AssertionError до обращения
к БД. Проверки не заменены на вычисляемый максимум либо >=41.

## Сборка, журнал и границы

Оба изменённых/новых Python файла скомпилированы через py_compile.
Frontend/API runtime и зависимости не менялись; повторная production
Next/Docker сборка к этому test-only исправлению не приписывается.

Append helper проверен на BOM, CRLF, побайтное сохранение исходного префикса,
повторный вызов, отсутствие файла и не-UTF-8 данные. worklog16 локально
дополнен один раз; целый операторский файл в ZIP не входит.

Локально доступна PostgreSQL 16.2; исправленный PG18 job не запускался.
После ручного commit/push требуется повторный GitHub matrix 16/18.
Проверки VM, production-миграции и PNG-сертификация не выполнялись и не требуются
для этого исправления теста.
