# SVIS-10 hotfix01 — DKT-3 и цвет NA

Применять поверх ZIP SVIS-10 для базы89b3828. Основной SVIS-10 повторно
распаковывать после hotfix не нужно: он вернёт прежний компонент/карты.

## Причина и решение

Полный Jest выявил фиксированный hex в EdaFeatureSelectionOverview:
цвет текста отсутствующей ячейки был задан литералом. Это нарушение
действующего DKT-3; узкие SVIS-10/PGV-наборы первоначально его не проверяли.
В приложенном пользователем auth00.log отказов не было — это отдельный гейт.

Изменён только foreground NA: компонент использует существующую светлую
текстовую роль CHART_VARS_LIGHT["chart-axis"]. Выбор светлой роли намеренный:
sourceHeatmapColor задаёт NA фиксированную светлую серую заливку и при
тёмной теме страницы. Обычная тёмная axis-переменная дала бы светлый текст
на светлой ячейке. Новых цветов/токенов/whitelist entries не добавлено.
Числа матрицы, NA вместо0, выбранный метод, domain, freeze/print не меняются.

Усилен существующий компонентный тест: роль NA проверяется до и после
переключения Pearson/Spearman. Существующий DKT-3-тест добавлен в svis-print
как обязательная зависимость, без исключений. Полный Jest остаётся обязательным.
AUTH00 карты обновлены вслед за изменением reviewed sources/gate; HTTP
пути/методы, ACL, квоты и DDL не меняются.

## Проверки

RED воспроизвёл пользовательский результат:1FAIL,3564PASS,2SKIP; отдельный
RED — DKT-3 и неверная NA-role. GREEN полного npm run test:ci —3565PASS,
0FAIL,2SKIP;309PASS suites,1SKIP suite. Два старых пропуска находятся в
scripts/pgv10cert/test_p10cert_red_evidence.test.ts; их набор не изменён.
Адресный DKT-3 + EDA:23/23, без skips. Протоколы — protocols/.

## Применение в PowerShell

Из корня локального репозитория распаковать hotfix с заменой файлов.
Затем явно обновить staged snapshot, включая inventory.json и policy_review.json:

```powershell
Get-Content scripts/svis10/hotfix01/files.txt |
    Where-Object { $_ -and -not $_.StartsWith('#') } |
    ForEach-Object { git add -- $_ }
python scripts/local_gates.py --only svis-print,auth00,jest --skip-install
```

Это не автоматический commit/push. Если гейты зелёные — продолжать обычный
commit/push/CI. Образы VM сейчас не менять: согласованный порядок сохраняется
SVIS-10 → SVIS-11 → все3images → candidate/native приёмка → production.
Этот hotfix меняет web source, не API/renderer runtime; секреты не нужны.
