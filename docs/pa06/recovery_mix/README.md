# PA-06 — восстановление согласованной поставки

По переданному auth00.log доказана смесь двух поставок:

| Поле | SHA-256 LF-нормализованного теста | Версия |
| --- | --- | --- |
| expected | 9fe901d1db2f7ba02ff1c42efd007936c9992fedc83cc8ca1c3cf694f58c3334 | UTF-8 hotfix, 6 тестов PA06 и windows_text_encoding |
| actual | fcab773c66f8fc46ca4cbdf0508dda3fe609d82bad10730c06107aedd79a0459 | исходная PA06, 3 теста и read_text без encoding |

Оба хеша побайтово сопоставлены с ранее выданными ZIP. В текущем worktree
пользователя остался старый tests/unit/test_auth19_pa06_evidence.py, а карта
уже ожидает новый. Из-за этого оба route checker отклоняют inventory,
AUTH00 останавливается ДО INDEX; locale runner импортирует отсутствующий в
старом файле helper windows_text_encoding. AUTH19 может при этом проходить
под UTF-8 режимом local_gates: это воспроизведено отдельно (93 старых теста).
PGV1314 использует тот же scripts/auth06/check_routes.py как шаг routes.
Полный PGV traceback пользователь не передавал; воспроизведён его точный
routes subprocess, новая полная PGV/VM сертификация не заявляется.

## Что восстанавливается

Архив возвращает ОДИН исходный файл в версию из уже выданного UTF-8 hotfix.
Тестовые проверки/guards не ослаблены; runtime, workflows, маршруты,
policy review и inventory не меняются и не перегенерируются. Остальные
файлы архива — только диагностика, manifest/список путей и worklog22.
Это не новая функциональная версия кабинета.

## Действия в PowerShell

В корне проекта, в активированном .venv, распаковать архив с заменой файла.
Вместо placeholder указать фактический путь к загруженному архиву:

```powershell
python -c "import hashlib; from pathlib import Path; h=hashlib.sha256(Path('tests/unit/test_auth19_pa06_evidence.py').read_bytes().replace(b'\r\n',b'\n')).hexdigest(); print(h); assert h in ('fcab773c66f8fc46ca4cbdf0508dda3fe609d82bad10730c06107aedd79a0459','9fe901d1db2f7ba02ff1c42efd007936c9992fedc83cc8ca1c3cf694f58c3334')"
if ($LASTEXITCODE -ne 0) { throw 'Unknown local source version; stop before replacement' }
Expand-Archive -LiteralPath 'ПОЛНЫЙ_ПУТЬ_К_cisstat-pa06-restore-test.zip' -DestinationPath . -Force
if (-not $?) { throw 'Archive extraction failed' }
```

Проверить, что код и уже существующая карта согласованы, с той же
нормализацией CRLF, которую использует AUTH00:

```powershell
python -c "import hashlib,json; from pathlib import Path; p='tests/unit/test_auth19_pa06_evidence.py'; h=hashlib.sha256(Path(p).read_bytes().replace(b'\r\n',b'\n')).hexdigest(); e=json.loads(Path('docs/auth00/inventory.json').read_text(encoding='utf-8'))['source_fingerprints'][p]; print(h); assert h==e=='9fe901d1db2f7ba02ff1c42efd007936c9992fedc83cc8ca1c3cf694f58c3334'"
if ($LASTEXITCODE -ne 0) { throw 'Source/map mismatch; stop without rewriting inventory' }
```

После review согласованного diff явно обновить INDEX. Первая команда берёт
восемь согласованных исходников/карт UTF-8 hotfix, вторая — эту диагностику:

```powershell
git diff --check
if ($LASTEXITCODE -ne 0) { throw 'Diff check failed' }
git add -- tests/unit/test_auth19_pa06_evidence.py scripts/pa06/verify.py scripts/pa06/run_native.py scripts/pa06/windows_locale_check.py scripts/local_gates.py scripts/local_gates.md docs/auth00/inventory.json docs/auth00/policy_review.json
if ($LASTEXITCODE -ne 0) { throw 'Hotfix staging failed' }
git add --pathspec-from-file=scripts/pa06/recovery-files.txt
if ($LASTEXITCODE -ne 0) { throw 'Recovery staging failed' }
python scripts/local_gates.py --skip-install --only pgv-png-overflow,admin-resources,pgv1314cert,auth00,personal-account
```

При зелёных связанных проверках повторить полный штатный локальный прогон;
commit/push и новый CI — затем по обычному порядку тимлида. Ничего не
перегенерировать и не скрывать reset/clean ради PASS. Если после восстановления
этого хеша PGV1314 остаётся красным, нужен failed_check/failed_log из его
отдельного summary: сводка gate не определяет другие возможные ошибки.
Пересборка образов VM для восстановления dev/CI файла не нужна.

## Доказательства

Изолированный Git worktree из прежних двух архивов, без правки исходного
рабочего дерева/INDEX. RED: искусственно оставлен именно старый тест fcab…;
совпадают обе строки SHA из пользовательского auth00.log, воспроизводятся
route/inventory отказы и ImportError locale. GREEN: возвращён 9fe…,
та же карта без --write, отдельный INDEX и настоящий Git core.autocrlf=true
checkout-index. Протоколы и точные exit codes — protocols/summary.json.
Это проверка согласованности поставки и файловой переносимости на Linux,
не утверждение нового native Windows/PG/VM прогона.
