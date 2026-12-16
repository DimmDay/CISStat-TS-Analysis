# MODELING-PNG: исправление ARP-08 baseline (16.12.2026)

Дополнение к CISStat-MODELING-PNG-8c83be6-20261216.zip
(SHA-256 c0c7ec7fc5ec89fbcdfd01a217a694c0b0c2cebedee019ed6f15f7e01e0310e8).
Накладывается поверх предыдущего пакета. Commit/push и рабочий INDEX агент
не меняет. ZIP содержит только новые/изменённые файлы этой коррекции.

## Причина

`scripts/arp08/verify.py --check` строго сверяет SHA-256 ПОЛНЫХ inventory.entries,
включая evidence.line. Поставка MODELLING-PNG сдвинула номера строк у 30 маршрутов
в apps/api/routers/modeling_session.py; обновлённый AUTH00 inventory был доставлен,
а старый ARP08 inventory_entries_sha256 остался прежним. Поэтому AUTH00 PASS,
но Reviewed route entries drift. Приложенный auth00.log подтверждает успешную
проверку INDEX; причиной данной коррекции является отдельный ARP08 baseline.

## Review и изменение

review.json фиксирует сравнение всех 687 записей с исходным 8c83be6:
нет added/removed, нет изменений полей кроме evidence.line, источники evidence
и политика не менялись. Реальный administrator OpenAPI со всеми referenced
schemas и вся SQL-цепочка сверены с прежним baseline и совпали.

Обновлено ровно поле inventory_entries_sha256 в docs/arp08/contract-baseline.json.
Поля base/wire/migrations сохранены. Строгий verifier не изменён и не ослаблен.
Добавлен тест соответствия доставленных inventory.entries и ARP08 baseline
в tests/unit/test_arp08_delivery.py (уже входит в admin-resources). AUTH00
inventory.json обновлён по fingerprints baseline и этого теста; записи маршрутов
от этой коррекции не изменились.

## Применение после просмотра diff

Распаковать ZIP в корень репозитория поверх предыдущей поставки. Проверить
наличие файлов (PowerShell из корня):

```powershell
Get-Content scripts/modeling_png_arp08/files.txt |
  Where-Object { $_ -and -not (Test-Path -LiteralPath $_) }
```

Вывод должен быть пустым. Затем явно подготовить INDEX и повторить оба гейта:

```powershell
git diff --check
git add --pathspec-from-file=scripts/modeling_png_arp08/files.txt
python scripts/local_gates.py --only admin-resources,auth00 --skip-install
```

Контрольные суммы относятся к файлам ЭТОЙ коррекции. Контрольные суммы
предыдущего пакета остаются историческим описанием его исходных байтов.
После commit тимлида AUTH00 для HEAD проверяется с --auth00-target head.
Не регенерировать baseline автоматически для обхода непроверенного drift.

## VM

Коррекция содержит только reviewed baseline, карту fingerprints, unit test,
документы и протоколы. Runtime/API/web/renderer/SQL/Compose не меняются;
отдельная пересборка образов для этого дополнения не нужна. Для основной
MODELING-PNG поставки действует ранее выданный coherent VM-регламент.
Новая production/native/VM приёмка этим дополнением не объявляется.
