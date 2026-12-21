# PGV-SVIS — поставка, 21.12.2026

База: bd302f05c2110a3933daae10b0031be6dd2f695e.
ZIP содержит только файлы текущей задачи, пути от корня репозитория.
Точный список — scripts/pgv_svis_controls/files.txt. Файлов на удаление нет.

## Применение на локальной машине

Распаковать в чистую копию указанной базы. Выполнить review дельты. После
review явно stage весь manifest; оригинальный INDEX агента не менялся:

```powershell
git add --pathspec-from-file=scripts/pgv_svis_controls/files.txt
python scripts/local_gates.py --skip-install
```

Существующий svis-sheet Linux/Windows автоматически включает расширенный
svis11-profile.test.tsx. Команды gates/workflows не менялись; инструкция
scripts/local_gates.md дополнена browser-check с явным Chromium path.
После полного default gate run тимлид выполняет commit/push; дождаться
зелёных обязательных CI именно нового SHA. Агент commit/push не выполняет.

## Состав изменения

- packages/ui/components/VisualExportButton.tsx: цельный print row для всех
  его sites/ChartScope/tab wrappers; hints/status/error отдельно.
- packages/ui/components/ForecastExportMenu.tsx: тот же порядок у отдельного
  прогноза; CSV/JSON доступны отдельной строкой, audit/handlers прежние.
- packages/ui/components/PrintProfileSelect.tsx: ровно два A4, корректные
  platform theme tokens без повторного dark override.
- packages/ui/components/PassportDocumentsPanel.tsx: удалить избыточный prop
  documentsOnly, прежний A4-only выбор создания паспорта сохраняется.
- packages/ui/components/svis11-profile.test.tsx: TDD regression уже внутри CI.
- scripts/pgv_svis_controls/verify_ui.cjs: настоящий браузер, CSS и геометрия.
- docs/auth00/{policy_review,inventory}.json: reviewed sources/fingerprints;
  entries/policies/route map равны базе. scripts/local_gates.md, docs, protocols,
  manifest и worklog/worklog16.md — проектирование, результаты и поставка.

Каталог printSchema/config/API/renderer не менялся. figure-landscape скрыт
из UI selector; frozen исторические документы сохраняют прежний профиль.

Результаты — scripts/pgv_svis_controls/verification.json и protocols/.
В полном Jest два штатных skip; ошибки/пропуски не скрывались. Browser fixtures
проверяют реальные shared components и CSS, не являются обходом всех живых
станций или PNG/job/download сертификатом. Production VM и Docker image
rollout не запускались. Полный default local_gates/CI нового SHA остаётся
обязательным шагом тимлида.

## VM

Полная последовательность команд с остановкой при ошибке:
[vm-release.md](vm-release.md). Это тот же регламент
regular_release/08_december_2026.md: новый clean SHA → новый bundle/build →
capture → IPC → A/B → candidate → SIGKILL/recreate → preflight → drain/stop
→ apply --quiesced → live → HTTP/UI. Пересобираются три образа одного SHA.
Прямой docker compose build/up web не применять.
