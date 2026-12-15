# Поставка EDA PNG

База exact `59a6baa63449ea3e1327280f481a821caba26a88`. Изолированный worktree;
предыдущие dirty деревья сохранены, commit/push/main refs не менялись.

ZIP: только changed/new этой задачи, пути от корня репозитория, полный
`worklog/worklog15.md`, manifest `scripts/eda_tabs/files.txt` и протоколы.
Контуры: `eda_scenes.py`, каталог43 вкладок, atomic response identity UI,
версионированный print model и строгий состав научных рядов, API/web assets.
Исходные научные движки/endpoint URLs/DTO/SQL/guards не меняются.
Паспорта EDA остаются в существующем паспортном контуре.

Shared distribution endpoint сохраняет один opaque response result_ref для
upload и EDA. Версия EDA capture участвует в новом producer ref; upload data и
presenters прежние, исторические artifacts не переписываются. Его регрессия
проверяется вместе с Предобработкой. Новые EDA selection не принимают подмену
научных параметров через клиент; Pearson/Spearman и выделенная колонка stats —
разрешённые display choices из сохранённого источника.

Review: AUTH00 все687 entries прежние, включая evidence; меняются reviewed
source fingerprints. ARP08 entries pin, HTTP/SQL baseline и verifier прежние.
Registry/scenes twins и mutation versions — штатные генераторы.

После наложения ZIP проверить diff, затем:

```bash
git add -f --pathspec-from-file=scripts/eda_tabs/files.txt
python scripts/local_gates.py --only svis-eda,svis-validation-preprocessing,svis-upload-source,svis-sheet,svis-print,svis-scenes,svis-freeze,svis-contract,pgv16,admin-resources,auth00,pgv1314cert --skip-install
```

Перед push тимлида — полный default и обязательные CI нового SHA. После commit
AUTH00 проверять с `--auth00-target head`. Локальные отчёты не являются native
PNG/VM/Windows-сертификатом. Нужен coherent rebuild API/web/renderer по [vm.md](vm.md).

`-f` нужен только для перечисленных protocol .log: они входят в hash manifest
локального CI отчёта. Manifest не содержит data/.env/посторонних файлов.
