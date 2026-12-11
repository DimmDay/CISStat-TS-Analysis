# ARP-04 HOTFIX01 — Windows local gates и AUTH07 fixture

Накладывается поверх cisstat-arp04-241087c.zip (78 файлов), база241087c.
Исходный runtime/DDL ARP-04 в этой поправке не меняется.

## Причины и исправления

1. admin-resources: тест rollback preflight сравнивал argv с жёсткой строкой
   `/release/baseline-stack.json`. Windows формирует обратные разделители.
   Теперь ожидаемый аргумент построен из того же bundle через Path, проверяется
   его полное значение. В одном тесте проверяются native temporary path и
   PureWindowsPath `C:/review/release`. Проверки отказа unaware API, private
   ordered Compose inputs и вызова реального preflight не ослаблены.
2. AUTH07: собственный FakeStore на любой SELECT возвращал `{"present":null}`.
   После подключения optional0040 reader schema_versions query ошибочно получал
   непустую строку неправильной формы и попадал в строгую проверку схемы →503.
   Теперь fixture различает to_regclass (нет таблиц) и schema_versions (нет строки).
   Неизвестный запрос вызывает AssertionError. Production authority/reader и
   правила ADMIN/MFA/OWNER не менялись. В RED7 тестов падали,4 проходили.
3. Дополнительно проверен прямой запуск route checker без UTF-8 mode:
   scripts/arp04/check_routes.py читал UTF-8 inventory через locale default.
   cp1251/cp1252 поднимали UnicodeDecodeError. Задан явный UTF-8; regression
   на обоих default code pages проверяет передачу полного неизменного JSON
   в прежний exact-delta validator. Штатный local_gates задаёт PYTHONUTF8=1:
   этот дополнительный дефект не является причиной первого unittest FAIL
   из присланной сводки. Routes/allowlists не расширяются.

Риски: не маскировать частичную схему как legacy, не убрать rollback fence ради
теста, не заменить exact path на permissive basename, не переинтерпретировать
кодировку карты. Для этого сохранены существующие отрицательные проверки и
добавлены два стиля путей/две Windows locale. Это моделирование на Linux;
полноценный Windows kernel/CI в сессии не запускался.

## Применение в PowerShell

Распаковать hotfix ZIP в корень того же checkout поверх ARP-04. Полный worklog14
сохраняет предыдущую историю. scripts/arp04/files.txt — объединённый manifest
ARP-04+HOTFIX01; ниже staging только файлов поправки (базовая поставка уже stage).

```powershell
git add --pathspec-from-file=scripts/arp04/hotfix01/files.txt
```

```powershell
python scripts/local_gates.py --only "admin-resources,auth07,auth00" --skip-install
```

Перед commit/push повторить полный `python scripts/local_gates.py --skip-install`.
Inventory/INDEX drift не обходить локальной перегенерацией: этот ZIP содержит
согласованную карту. При ином FAIL нужен полный блок traceback, сводка не даёт
точной причины. Коммитов/push из сессии нет.

Новых/удалённых роутов в HOTFIX01 нет. AUTH00 fingerprints согласованы с fixture
и regression тестами. AUTH01/proxy/продуктовые capabilities не меняются.
Проверки/результаты — scripts/arp04/hotfix01/protocols и worklog14.

Для этой поправки дополнительной миграции/секретов/пересборки VM нет. Для самой
поставки ARP-04 остаётся прежний coherent release3images + explicit0040 и
compatible rollback перед activation: docs/arp04_resources_vm.md.
