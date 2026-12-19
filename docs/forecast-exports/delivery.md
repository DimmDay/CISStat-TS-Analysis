# Поставка Forecasting scientific export

База: 9e87498ffbc749153ca0ae78dfd6b2eec462fd48.
ZIP содержит только изменённые/новые файлы этой задачи, с путями от корня repo.
Полный список: scripts/forecast_exports/files.txt. SHA/размеры членов: отдельный
sidecar manifest поставки; CRC и точные байты членов проверяются при упаковке.

После распаковки в checkout указанной базы проверить diff, не затирать чужие
изменения. Автоматического staging, commit, push и действий на VM не было.

```bash
git diff --check
git diff --stat
# Только после собственного review всех перечисленных файлов:
git add --pathspec-from-file=scripts/forecast_exports/files.txt
python scripts/local_gates.py --skip-install
# После собственного commit:
python scripts/local_gates.py --only auth00 --auth00-target head --skip-install
```

Native-проверка обязательна отдельно: см. docs/forecast-exports/vm.md.
Поставка меняет API/UI/renderer; пересборка и rollout всех трёх по штатному
runbook, только из clean committed approved SHA с обязательным зелёным CI.
Рестарт старого образа исправление не устанавливает. Секреты VM не извлекаются.

Ограничения и точная область проверки: docs/forecast-exports/audit.md.
687 AUTH00 entry IDs и их guards/policies/effects/dependencies не изменены;
пересмотрены только две строки evidence D12 после добавления response identity.
ARP08 baseline обновлён только по reviewed inventory entry signature, после
проверки семантической эквивалентности (route-review.json).
