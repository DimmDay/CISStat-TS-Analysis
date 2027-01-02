<!-- ACCESS-TARIFFS-PAGE-20270102-FIX2 -->
## Task ID: ACCESS-TARIFFS-PAGE-FIX2 — доведение остальных пинов route-delta, 02.01.2027

После FIX1 локальный прогон оператора оставил 2 красных шага (pgv-png-overflow,
admin-resources) при 48 PASS — pgv16, auth19, personal-account, ARP08 и auth00
стали зелёными. Первопричина та же: в репозитории несколько независимых пинов
обозреваемой route-delta, и в FIX1 был доведён только scripts/pgv_png_overflow/
check_routes.py. Полный grep по `EXPECTED_ADDITIONS | set(new)-set(old) |
set(b)-set(a) | == reviewed_added | == expected` подтверждает: других живых пинов
дельты инвентаря нет (auth05/auth06 сверяют актуальный ASGI с ТЕКУЩИМ инвентарём
и зелёные, oracle-скрипты — другой домен).

Исправления (только пины дельты, код страницы не тронут):
1) scripts/admin_resources/check_routes.py — "page:standalone:/pricing" добавлен
   в expected-набор (снимок с шага: unittest 74 ok прошёл, упал следующий подшаг
   check_routes на assert set(new)-set(old)==expected).
2) scripts/arp04/check_routes.py — добавлен в кортеж соседних обозреваемых
   добавлений (PA02_READ); reviewed-семантика ARP-04 не изменилась: дельта полей
   по-прежнему ровно lifecycle resource/admission.
3) scripts/arp05/check_routes.py — аналогично; ARP-05 семантика без изменений.
   Оба скрипта — подшаги того же шага admin-resources (local_gates строки 212-213),
   упали бы следом за п.1 и были доведены за один заход.
4) tests/unit/test_pgv_overflow_route_delta.py — фикстура documents() синхронна
   с EXPECTED_ADDITIONS (прецедент PA-02-комментария «the reviewed set stays in
   sync»); pricing добавлен в additions последним (pop()-тампер оракула остаётся
   красным по замыслу). Модуль: 4 ok, включая оба тампер-оракула.

Фактические прогоны дельт (ASGI-паритет не воспроизводим в среде разработки без
научного runtime; на машине оператора 301==301 подтверждён в логах): все четыре
check_routes — DELTA-OK, page:standalone:/pricing в каждом обозреваемом наборе,
удалений нет, семантика существующих маршрутов сохранена.

AUTH-00: source_fingerprints 4 изменившихся файлов перевязаны штатно
inventory.py --write (итого 11 пинов за две fix-фазы), --check зелёный, counts
без изменений (api 301, page 46, 700 записей), test_auth00* — 73 ok. Контроль:
ARP08/PA-08/PA-02-пины и PGV-16 — 31 ok, coverage_gate PASS, pa06 locale-check —
exit 0. Базлайны PA-08/ARP08 не задеты (entries не менялись с FIX1).

Гигиена: в клоне разработки повторно пропали два unstaged-файла app/upload/page.tsx
(первое восстановление не сработало — статус был обрезан при проверке); файлы
восстановлены из git. На поставку не влияет: у оператора файлы на месте (auth00
зелёный в обоих его прогонах, инвентарь 700 записей включает обе upload-страницы).
Поставка: CISStat-ACCESS-TARIFFS-PAGE-FIX2.zip поверх FIX1 (5 payload-файлов +
files.txt + package-manifest.json, побайтная сверка). ВМ: пересборка только образа
web. Секреты VM не читались; commit/push/Actions не выполнялись.
