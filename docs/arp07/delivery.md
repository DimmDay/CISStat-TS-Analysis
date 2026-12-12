# ARP-07 — применение пакета

ZIP предназначен для базы `1d62a1472feae806b03eff016a33b839f62297d6`.
Перед распаковкой сохранить свои незакоммиченные изменения; пакет не удаляет
посторонние файлы. Состав — `scripts/arp07/files.txt`; полный worklog15 содержит
также подтверждённый оператором финал VM-релиза ARP-06 из этого диалога.
Commit/push выполняет тимлид.

```powershell
git add --pathspec-from-file=scripts/arp07/files.txt
python scripts/local_gates.py --only admin-resources,auth00,auth01,auth04,auth05,auth06,auth07,auth19,rules --skip-install
```

Native evidence обязательно отдельно, на disposable PostgreSQL16/18:

```powershell
python scripts/local_gates.py --only admin-resources-postgres,auth19-postgres --skip-install
```

Обычная default-проверка без DSN не подтверждает native. Строгий runner без
DSN возвращает2, при empty/skip/failure возвращает1. Существующий GitHub CI
`admin_resources.yml` и `auth19.yml` запускает те же strict suites на PG16/18.
Полный CI/local_gates по регламенту тимлида сохраняется.

При уже установленном development-only pgserver можно воспроизвести Linux/macOS
локальные проверки без внешней БД; каждый вызов создаёт свой временный cluster:

```bash
python scripts/arp07/run_local_postgres.py --gate negative-control
python scripts/arp07/run_local_postgres.py --gate admin
python scripts/arp07/run_local_postgres.py --gate auth19
```

Первый вызов должен вывести EXPECTED RED и закончиться exit0: контролируемый
запуск одного acceptance test завершился ожидаемой assertion failure именно
на отсутствии активации. Errors/skips/неожиданный PASS не принимаются.

Сборки для проверки совместимости:

```bash
npm run build --workspace=@cisstat/print-renderer
npm run typecheck:all
npm run build:all
```

ARP-07 меняет tests/gates/review/docs, не runtime-образы: дополнительных bash
команд build/apply на VM для этой поставки нет. Не пересоздавать production
из base-only Compose ради синхронизации тестов. При будущем runtime-релизе
по-прежнему действует `regular_release/08_december_2026.md` и полная согласованная
цепочка API/web/renderer. PGV13/14 certification эта поставка не выдаёт.
