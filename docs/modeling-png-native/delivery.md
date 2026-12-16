# Native CI correction — 16.12.2026

Пакет накладывается на 272daf550c9a68984819eefd3b1dd65824c6e1e6,
включающий основной Modeling PNG пакет и ARP08 correction. Синхронизация ветки,
commit, push, staging рабочего INDEX и действия на VM агентом не выполнялись.
Содержимое семи затронутых исходников и inventory этого SHA побайтно совпало
с предыдущей выдачей (Git blob SHA в protocols/github-source.json).

## Причина, воспроизведение и решение

Это регрессия общего renderer из основной поставки. Полные GitHub logs:

| Workflow/run | Failing job | Наблюдение |
| --- | --- | --- |
| svis_print / 49815725659 | 153484366027 | legacy vertical overflow: slot 511, scroll 1116 px |
| svis_sheet / 49815724930 | 153484358613 | тот же legacy fixture и размеры |
| pgv_png_overflow / 49815725161 | 153484358453 | upload.chart.series: actual fit false, expected true |

Browser installation в jobs прошла; оба первых oracle дошли до legacy после
успешных scientific cases. SVG 600×300 был увеличен до 2114×1057, хотя
исторический figure-landscape frame не имеет для него столько высоты.
Это не сбой установки Chromium и не основание ослаблять overflow guard.

Печатный SVG viewport теперь включён только при science_sheet/1. До этого
маркера /1 и /2 сохраняют intrinsic geometry (старый HTML viewport исходного
размера). Активные HTTP Modeling снимки содержат science_sheet/1 и по-прежнему
заполняют ширину профиля; path/XML и отношение сторон не переписываются.
Без записанных размеров сохраняется прежний fallback. Слишком высокий
неделимый рисунок честно отклоняется, без crop, shrink или скрытия footer.

Legacy overflow/viewport oracle и тесты восстановлены к контракту 8c83be6:
4000px legacy SVG должен отклоняться. Scientific width проверяется отдельно
на synthetic HTTP-frozen Modeling OOF wire (tests/fixtures/modeling_png/oof.json),
с metadata и legend, на трёх профилях и ширинах 600/926/4000. Отдельный негативный
контроль требует отказа при height_px=10000. Этот oracle добавлен в существующий
pgv-png-overflow-native; измерения выводятся до assertion для диагностики CI.

TDD: до renderer-правки два compatibility теста RED, три scientific width теста
GREEN; после правки все пять GREEN. Изменения не затрагивают API, guards,
маршруты, DTO, SQL, Compose, transport или зависимости. AUTH00 fingerprints
перегенерированы; ARP08 entries baseline остаётся прежним.

## Применение и приёмка

После распаковки проверить scripts/modeling_png_native/checksums.sha256,
просмотреть diff и явно подготовить INDEX. Команды из корня репозитория:

```bash
git add --pathspec-from-file=scripts/modeling_png_native/files.txt
python scripts/local_gates.py --skip-install
```

На разрешённом host с установленным Chromium и disposable PostgreSQL DSN:

```bash
python scripts/local_gates.py --only svis-print-native,svis-sheet-native,pgv-png-overflow-native --skip-install
```

CISSTAT_TEST_CHROMIUM_PATH и CISSTAT_AUTH_TEST_DSN задаются по штатной инструкции
стенда; production credentials сюда не подставлять. После commit AUTH00:
`python scripts/local_gates.py --only auth00 --auth00-target head --skip-install`.
В GitHub необходимы все три workflow, включая PostgreSQL 16/18 matrix.

Native здесь не выполнен: локальный Chromium недоступен. Повторный запуск в
GitHub возможен после commit/push тимлида; зелёный статус не заявляется заранее.
Локальные протоколы — scripts/modeling_png_native/protocols/.

Runtime renderer изменён: VM требует нового согласованного полного SHA после
зелёного CI и штатного coherent API/web/renderer rollout. Полные команды,
A/B, candidate, capture/drain/apply/live и rollback — docs/modeling-png/vm.md,
включён в этот ZIP. Не использовать 272daf5 как SHA исправления; это красная база.
Проверить и historical 600×300 figure, и новый Modeling OOF A4 по ширине.

Исторические checksums/report предыдущих ZIP сохраняют свой scope и не
пересчитываются. Новый checksum manifest относится только к этому hotfix.

## Зафиксированная локальная проверка

Четыре перечисленных gate PASS; print Jest 19 suites / 309 tests PASS;
AUTH00 69/69 PASS; renderer build, ARP08 verify и inventory check PASS.
AUTH00 source/INDEX parity PASS во временном INDEX; реальный INDEX прежний.
687 entries неизменны, обновлены fingerprints семи исходников. Полная сводка:
scripts/modeling_png_native/protocols/verification.json. Ошибка имени модуля
в первой дополнительной unit-команде сохранена отдельно (unit-command-error.txt);
исправленный набор 69/69 — auth00-unit.txt. Native и VM не сертифицированы.
