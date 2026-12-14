# ARP-08 pin hotfix после validation PNG source

База — 59849989f8926f083c520440ef9c07b54cfd241d + выданный
cisstat-validation-png-source-5984998.zip. Проектирование до изменения pin.

Тимлид: полный local_gates — все PASS, кроме admin-resources, последний
шаг scripts/arp08/verify.py --check. Причина — его строгий hash ВСЕХ
inventory.entries, включая source evidence line numbers. Вставка шести
строк в get_dataset_validate сдвинула line у 67 entries. AUTH00 инвентарь
обновлён, но ожидаемый hash в docs/arp08/contract-baseline.json остался
прежним. Предыдущая адресная проверка не включала admin-resources.

Сверка до правки: hash HEAD inventory совпадает со старым pin; все687
entries прежние по ID/порядку и всем семантическим полям. В evidence меняются
ТОЛЬКО line у apps/api/routers/session.py, ровно +6; source/symbol прежние.
Все40 SQL hashes совпадают. Полный verifier должен дополнительно проверить
actual ASGI/proxy/OpenAPI/AUTH01/ARP01,7 admin paths и32 schemas.

Решение — обновить РОВНО inventory_entries_sha256 после review, не ослаблять
и не переписывать scripts/arp08/verify.py. Исходный base8dc27b8 и весь wire/SQL
baseline сохраняются; эта ревизия pin документирована здесь на5984998 overlay.
Обновить AUTH00 fingerprint baseline и local_gates.md. В инструкции и полном
манифесте validation PNG source включить admin-resources и новый baseline.

TDD для поправки данных — существующий настоящий verifier как RED→GREEN;
новый тест, повторяющий вычисление hash, не нужен. Полный admin-resources и
AUTH00 gates, strict stale-pin rejection, wire/SQL/route review, ZIP clean
overlay. Product/API/renderer/SQL/DTO/guards/Windows runtime не меняются.
Повторные сборки образов для ЭТОГО hotfix не требуются. Релиз API из основного
PNG исправления по-прежнему нужен после commit/CI; выдачи периода/CU нет.

ZIP — только delta поверх прежнего пакета. После распаковки:

```powershell
git add --pathspec-from-file=scripts/validation_png_source/arp08_hotfix/files.txt
python scripts/local_gates.py --only admin-resources,auth00 --skip-install
```

Предыдущие runtime файлы должны остаться в INDEX (если ещё не staged, сначала
git add по scripts/validation_png_source/files.txt). Commit/push — тимлид.
Остальные50 гейтов пользователь уже выполнил успешно; их повторение из-за
одного pin необязательно. GitHub CI нового commit всё равно обязателен.
