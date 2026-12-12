# ARP-08 — контракты, поставка и VM-приёмка

База8dc27b8f080cdb3e00d9c6931c6e6a629e00f7f1. Проектирование до реализации.

Завершить техническую сверку ARP-00…07 отдельным обязательным check в существующем
admin-resources gate: реальный ASGI/proxy/AUTH00, AUTH01 DTO/registry, ARP01
schemas/examples, замороженный HTTP wire контракт admin/resources и checksum
всей существующей SQL-цепочки. Golden baseline фиксируется с exact base после
review; --check ничего не генерирует. Новый workflow/dependency не нужен.

Новые URL/методы/guards/runtime/SQL не требуются. Код меняется в scripts/arp08,
unit tests и local_gates, source fingerprints — в AUTH00. Baseline wire включает
схемы зависимостей по $ref, чтобы изменение вложенного policy/envelope/CAS поля
не скрывалось за прежним URL. Старая migration не может быть удалена/изменена;
новая SQL также требует явного обновления reviewed baseline.

| Риск | Проверка |
| --- | --- |
| Зелёный URL при сломанном DTO | полный wire + referenced schemas и AUTH01 generated parity |
| Переписанный старый SQL checksum | exact names + SHA256 normal LF, mutation RED |
| Опасный путь в ZIP | canonical nonempty manifest, no traversal/drive/symlink, CRC/byte parity |
| Read/preview выданы за funded production acceptance | шаблон акта явно pending; отдельные факты/schema/HTTP/UI/issue receipts |
| Новый tests-only SHA требует ненужного recreate | source diff against deployed1d62a147; production state отдельно проверяет оператор |
| Выдуманные production лимиты | funding/window/policy/Account согласуются до write; fixture values не используются |
| Потеря old periods/holds при откате | прежний aware baseline/0040/IPC сохранены; только штатный coherent rollout при runtime diff |

TDD: сначала unit tests отсутствующего verifier и path/checksum/schema drift,
затем реализация, gates, native91, builds обеих оболочек/renderer. GitHub CI
8dc27b8 отдельно прочитан:50 successful push runs; ключевые PG16/18 и Windows
jobs проверены. Этот evidence не относится к ещё не созданному ARP-08 commit.

VM: по диалогу coherent1d62a147 уже принят, ARP07/CIFIX не меняли runtime.
ARP08 также не требует новых images. Подготовить пошаговую read-only проверку
schema/runtime/live, затем явно согласованный funded workflow и акт. Не считать
локальные native tests либо прежний smoke фактом новой production выдачи.
Фактические команды на VM исполняет оператор и возвращает выводы; доступа к VM
и её секретам у агента нет. Ни source approval, ни credit/period не выполняются
автоматически. Commit/push агентом запрещены.
