# PA-10 — подтверждение результата удаления, 29.12.2026

Поставка поверх a936b7fd2438f6352787fffad7a64a9ab5afc407. ZIP содержит только
новые/изменённые файлы этой задачи. Состав: scripts/pa10/files.txt;
контрольные суммы: PA10-MANIFEST.json.

Диагностика VM подтвердила три настоящих удаления и19 оставшихся run.
Отдельная запись обоснованно блокируется render/uncertain. Серверный лимит
удаления «не более20» не обнаружен;20 — размер страницы.

Исправлена преждевременная потеря подтверждения: диалог с run_id остаётся
до ручного закрытия и различает ACK DELETE, проверку списка, подтверждённый
результат, ошибку и stale read. Проверить список — только GET; принятый DELETE
из этого диалога не повторяется. Причины 409/403 сохраняются в подтверждении.
Число строк страницы и её заполнение следующими исследованиями объяснены.

Основной код: packages/ui/components/PersonalAccountRuns.tsx.
Регрессии: packages/ui/components/pa05-runs.test.tsx и scripts/pa10/verify_ui.cjs.
Ранее созданные PA07/08/09 browser runners обновлены под явное закрытие итога.
API/DTO/SQL/guards и финансовые удержания не менялись (298/302/694, delta пуст).

## Локальная установка и проверки

Распаковать в корень репозитория, затем дополнить существующий журнал:

```powershell
python scripts/pa10/append_worklog.py
python scripts/local_gates.py --only auth19,auth06,admin-resources,pgv-png-overflow --skip-install
npm run build:all
```

Сохраняется полный обычный local_gates/CI регламент; Jest подхватывает новые
регрессии. На disposable Linux дополнительно: python scripts/pa09/run_postgres.py
и python scripts/pa07/run_postgres.py (dev pgserver; только новый loopback PG).
После builds: CISSTAT_TEST_CHROMIUM_PATH на локальный Chromium,
node scripts/pa10/verify_ui.cjs. Browser fixtures не заменяют реальный PG/AuthN.

После review явно подготовить INDEX и проверить AUTH00:

```powershell
git diff --stat
git add --pathspec-from-file=scripts/pa10/files.txt
python scripts/local_gates.py --only auth00 --skip-install --staging-manifest scripts/pa10/files.txt
```

После ручного commit проверяется --auth00-target head. Реальные INDEX
сохранены. Commit/push, production delete/recovery и deploy агент не выполнял.

## Журнал, результаты и VM

Полный operator-owned worklog16 в ZIP не включён для замены. Helper добавляет
docs/pa10/worklog16_entry.md однократно, сохраняя прежние байты и CRLF/BOM.
Разбор/риски: design.md; результаты и ограничения: validation.md;
протоколы и скриншоты: scripts/pa10/protocols/.

После нового зелёного CI нужен новый web image и штатный coherent релиз
API/web/renderer по vm-release.md с новым SHA/bundle. Перед приёмкой Ctrl+F5.
Cloud-browser получил ChunkLoadError/HTTP500 при чтении production; если это
сохраняется, нужна отдельная эксплуатационная диагностика. На VM приёмка
проверяет конкретный run_id, явный итог и обновлённый список, не только HTTP200.

Защищённое render/uncertain этим UI-патчем не удаляется. Удержания/CU не
сбрасываются; повтор DELETE не заменяет recovery задания.
