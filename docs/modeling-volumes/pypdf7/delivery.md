# pypdf7 fixture hotfix

Применить ZIP поверх ранее выданного cisstat-modeling-volumes-pdf-3abc380.zip
в корень репозитория с заменой. Только delta текущего исправления, полный
worklog15 включён. Прежний архив/его FAIL evidence не заменены.

Причина из svis-modeling-failure.log: один из98 тестов вызывает удалённый в
pypdf7 PdfWriter.add_js и получает DeprecationError ДО вызова валидатора.
В task runtime pypdf6.21.4 метод только предупреждал — compatibility gap
предыдущей проверки. Исправлен fixture, без downgrade/pin пакета, skips и
ослабления проверок. В PDF действительно записывается JavaScript page action,
затем production boundary обязан отказать именно с PDF active content.

PowerShell, прежнее окружение .venv (pypdf не переустанавливать):

```powershell
git add -f --pathspec-from-file=scripts/modeling_volumes/pypdf7_hotfix/files.txt
python scripts/local_gates.py --only svis-modeling,auth00 --skip-install
```

Полный default прогон перед commit/push выполняется по прежнему регламенту.
Состав98-test первого шага и437 print Jest не менялся. AUTH00 меняет только
fingerprints test_modeling_collections.py и scripts/local_gates.md; URL/method/
DTO/guards/SQL и ARP08 entries pin прежние. Runtime, renderer и Docker inputs
не изменены: этот hotfix сам не требует rebuild/apply/миграций на VM. Основная
реализация томов/PDF по-прежнему выпускается новым coherent API/web/renderer
релизом после нового SHA тимлида и полного зелёного CI/native.
