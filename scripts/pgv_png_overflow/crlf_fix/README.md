# PGV PNG OVERFLOW — AUTH00 CJS / Windows CRLF fix

Применять ПОСЛЕ исходного cisstat-pgv-png-overflow-98e8018.zip.
Это небольшой дополнительный patch; API/web/renderer runtime не меняются.

Лог auth00(9).log точно совпал с CRLF-хешами двух файлов: chromium.cjs и
host_renderer.cjs. WORKTREE прошёл, INDEX содержал CRLF, а карта рассчитана поLF.
В нормализаторе AUTH00 были .js/.mjs, но не .cjs. Исправление добавляет только
текстовый .cjs в существующий CRLF→LF список. Бинарные файлы остаются byte-exact;
изменение содержания .cjs по-прежнему приводит к FAIL. Нет исключения этих
файлов из карты, автоматического staging или ослабления INDEX проверки.

TDD: новые два теста сначала получили ERROR/FAIL на исходном коллекторе.
После fix проверены LF worktree/CRLF INDEX и обратное направление с настоящим
Git, сохранность INDEX, отказ при смысловой правке и существующий binary guard.
Полный AUTH00 и полный PGV local CI procedure проверяются отдельно; протоколы
и raw source-bound evidence находятся в этой папке.

PowerShell из корня репозитория, после распаковки обоих архивов:

```powershell
git add --pathspec-from-file=scripts/pgv_png_overflow/files.txt
git add --pathspec-from-file=scripts/pgv_png_overflow/crlf_fix/files.txt
python scripts/local_gates.py --only auth00 --skip-install
```

Подсказка scripts/auth25/files.txt в общем local_gates — прежний выбор последней
AUTH-задачи; для этой поставки она неполна. Правильные два манифеста приведены
выше. Не выполнять git add . и не менять core.autocrlf ради прохождения гейта.
После commit по решению тимлида — тот же auth00 с --auth00-target head.
Для полного повторения использовать python scripts/local_gates.py --skip-install.

Новых VM образов для этого patch не требуется; исходный PNG runtime fix
по-прежнему развёртывается по docs/pgv_png_overflow_vm.md после push/pull тимлида.
Готовые старые local-evidence/receipts сохраняются как история прежней source
revision; новый проход после CJS fix приложен отдельно. Финальная PGV-CERT
или развёртывание на VM данным host-only patch не утверждаются.
