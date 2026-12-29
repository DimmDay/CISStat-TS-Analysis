# Email subject fix — поставка и релиз на VM, 29.12.2026

Порядок: ZIP → распаковка в чистую копию базы → локальные гейты → коммит
тимлида → зелёный CI для точного SHA → pull на VM → согласованный
API/web/renderer release. Агент коммитов, push, VM-команд и доступа к
секретам не выполнял.

В этой поставке изменена только тема письма входа по email
(`apps/api/authentication/email_challenges.py`, ветка `trial_login`):
«Подтверждение входа в CISStat DataTime Lab». Новых API/DTO/SQL/ENV/
зависимостей/миграций нет; контракт 0041 не менялся. Меняется API-образ;
применяется согласованный API/web/renderer bundle из одного clean committed
tree с прежними UDS/security inputs. База
07f2fa7c8563e8e5b6474f6ab676fb687ea635db; в RELEASE_SOURCE_REVISION ниже
указывается новый согласованный SHA после применения поставки и зелёного CI.

До commit: регламент local_gates/CI. Затронутые гейты: auth19 (юнит
discovery test_auth19*), auth19-postgres (нативный email/oidc), auth00
(inventory --check с обновлёнными отпечатками), check_routes actual
(298/302/694), route-дельты pgv_png_overflow/admin_resources/arp04/arp05.
Итоги и границы: scripts/email_subject_fix/verification.json, протоколы в
scripts/email_subject_fix/protocols/.

На VM выполнить блоки последовательно в одном Bash-терминале по
regular_release/08_december_2026.md, разделы 4–16 (последний подтверждённый
порядок — docs/pa10/vm-release.md; те же команды). Отличия этой поставки:

- шаг миграции перед apply НЕ выполняется (новых миграций нет; контракт
  0041 прежний — `scripts/pa07/migrate_vm.py` из PA-10-блока не запускать);
- HTTP-приёмка (раздел 16) дополняется проверкой входа по email: на
  прод-странице «Личный кабинет → Войти → Вход по email» отправить письмо
  на контролируемый адрес и убедиться, что тема — «Подтверждение входа в
  CISStat DataTime Lab», отправитель — настроенный CISSTAT_AUTH_SMTP_FROM.
  Реальную доставку SMTP выполняет оператор с его учётными данными; агент
  SMTP-секретов не имеет и их не запрашивал;
- при диагностике 29.12 cloud-browser получал ChunkLoadError/HTTP500 nginx:
  перед функциональной приёмкой подтвердить доступность страницы после
  Ctrl+F5 (урок PA-10 сохраняется).

```bash
# Раздел 4: параметры нового релиза (SHA — новый согласованный коммит)
cd /opt/cisstat/CISStat-TS-Analysis &&
export CISSTAT_REPO="$PWD" &&
export RELEASE_SOURCE_REVISION='REPLACE_WITH_APPROVED_FULL_40_CHAR_SHA' &&
export PGV13_STACK_PROJECT='cisstat-stack' &&
export PGV13_RENDERER_PROJECT='deployment' &&
[[ "$RELEASE_SOURCE_REVISION" =~ ^[0-9a-f]{40}$ ]]
```

Далее — разделы 5–16 regular_release/08_december_2026.md без изменений
(pull --ff-only до $RELEASE_SOURCE_REVISION, новый bundle и три образа,
baseline, IPC volumes, A/B renderer, candidate+SIGKILL/recreate, preflight,
drain, apply --quiesced, live, HTTP/UI приёмка, завершение и откат).
Старые image IDs не подставлять; при ненулевом выходе/несовпадении SHA
остановиться. Recreate — только по прямому разрешению оператора; uncertain
не сбрасываются; backup БД/данных перед релизом штатный.

Откат: прежний bundle по разделу «Завершение и откат» регламента; строка
темы письма не имеет состояния БД, rollback безопасен без компенсаций.
Письмо — side-effect SMTP без durable-состояния: повторная отправка
выполняется штатным «Запросить новое письмо» на странице входа.
