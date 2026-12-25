# PA-06 — Windows UTF-8 hotfix

Исправление поверх уже выданной поставки PA-06 `cisstat-pa06-e07750c.zip`
(SHA-256 `7ed1eb5580f3bda3afe297188ad83bc7cfb2fa18e57b989d16815d5441205292`).
Новый SHA GitHub пользователь не указывал; main не синхронизировался и не
изменялся. Перед правкой все затронутые исходники побайтово сверены с этим ZIP.

## Причина и решение

`EvidenceTests.setUp` читал UTF-8 acceptance.json через Path.read_text без
encoding. Windows Python3.12 использует cp1252: байт 0x9d не декодируется.
Linux UTF-8 скрывал ошибку, поэтому три теста падали ещё до своих assertions.
Такая же зависимость была в чтении других JSON/протоколов и записи отчёта
scripts/pa06/verify.py. Все эти операции теперь явно используют строгий UTF-8.
AST-чтение Python с utf-8-sig сохранено. Запись native.json также явная UTF-8.
Ошибки не игнорируются, повреждённый UTF-8 по-прежнему отклоняется.

CI workflow и PYTHONUTF8 не менялись. В default gate personal-account добавлен
windows_locale_check.py: весь реальный лёгкий AUTH19 corpus с cp1251/cp1252
по умолчанию для Path read/write/open. Эмулятор не зависит от UTF-8 mode хоста;
проверен и при -X utf8. Это файловая эмуляция, а не новый native Windows CI run.
Три новые regression автоматически входят в existing Windows/Linux AUTH19 CI.

## План, RED/GREEN и пределы

1. Сверить исходники с прошлой поставкой, сохранить baseline/preimage hashes.
2. Воспроизвести default locale; добавить source-only/setup и final report I/O
   regression с кириллицей, контроль самого эмулятора и invalid UTF-8.
3. Указать encoding во всех PA06 файловых операциях; добавить parity в local
   gates и reviewed source в AUTH00. API/UI/DTO/DDL/политики не менять.
4. Проверить minimal AUTH19, обе кодировки и -X utf8, Python compile, связанные
   auth19/personal-account/auth00/auth01/auth06 gates, routes/index parity.
   Выдать incremental ZIP, manifest, paths и worklog.

RED: 6 тестов, 5 errors на прежнем файловом I/O. Отдельный RED эмулятора при
-X utf8: 1 failure, затем helper стал перехватывать read_text/write_text/open,
сохраняя explicit encoding. GREEN: 6 тестов; весь AUTH19 96 без skips в
минимальном venv без SciPy, обе кодировки, в том числе при -X utf8.
Точные итоговые статусы — encoding-fix-protocols/ и worklog21.

Негативный test_collection_drift_is_never_a_pass (PA02) намеренно печатает
passed:false/tests:0; этот вывод есть и в успешном AUTH19 прогоне. Это не
дополнительное падение API. Первичная причина данного CI — UnicodeDecodeError.

API/Next paths и HTTP методы не затронуты. AUTH00 меняется только reviewed
source/fingerprints; entries и наблюдения policies равны исходной PA06 карте.
Новые GitHub runs, native PostgreSQL и обе Next builds в этом hotfix заново
не заявляются: это dev/CI-only правка, API/UI, Dockerfiles/Compose и зависимости не менялись.
Проверена компиляция изменённых Python. Пересборка образов VM не требуется.
Полные PA06 protocols/verification остаются историей предыдущей поставки.

## Применение

ZIP содержит ТОЛЬКО изменения hotfix поверх PA06, не весь прежний PA06 ZIP.
Проверить baseline hashes в ENCODING_FIX_MANIFEST.json, не затирать собственные
правки. Исторический MANIFEST.json PA06 остаётся документом той поставки;
новый manifest фиксирует именно этот overlay. Для review/staging использовать
новый список, включающий windows_locale_check.py:

```bash
git diff --check &&
git add --pathspec-from-file=scripts/pa06/encoding-fix-files.txt &&
python scripts/local_gates.py --skip-install \
  --only auth19,personal-account,auth00,auth01,auth06
```

С установленными scripts/auth19/requirements.txt доступны отдельно:

```bash
python -m unittest discover -s tests/unit -p 'test_auth19*.py' -v
python scripts/pa06/windows_locale_check.py
python -X utf8 scripts/pa06/windows_locale_check.py
```

Затем обычный полный локальный прогон тимлида, commit/push и новый CI.
Commit/push/VM/секреты агент не выполнял. Этот CI hotfix сам по себе не требует
нового image rollout; исходная поставка PA06 выпускается по своему runbook.
