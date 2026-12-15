# Поставка

База exact `4ab1d304ebf3f15c57ea9f84265bc2fc37a5cec4`, detached worktree;
предыдущий dirty checkout сохранён. Никаких commit/push или VM-действий.

Полный перечень файлов — `scripts/preprocessing_tabs/files.txt`. ZIP содержит
только изменённые/новые файлы текущей задачи, пути от корня репозитория и полный
`worklog/worklog15.md`. Протоколы — `scripts/preprocessing_tabs/protocols/`.

Основные точки: API full-response capture и чистый presenter
`apps/api/preprocessing_scenes.py`; UI atomic identity и общая кнопка;
версионированный каталог 46 вкладок; fixed-size SVG presenter и совпадающие
Python/TS/renderer composition validators; existing gate + compiled SSR controls.

JSON-twin scientific_scenes и 24 mutation-version fixtures пересозданы штатными
генераторами после расширения view_params. Знаменатель92 sites /93 scenes и все
negative expectations прежние. AUTH00 содержит687 семантически прежних entries,
54 сдвига line evidence и один AST mention metadata-конвертации reviewed в `route-review.json`; ARP08 изменяет только
pin entries, HTTP/SQL baseline и verifier прежние.

Существующий `svis-validation-preprocessing` включает новый HTTP/UI/SSR корпус
через прежний CI Ubuntu/Windows. Нативный PNG/VM и реальная Windows локально
не выдаются как PASS. UI/SSR/route/build протоколы имеют отдельные границы.
VM-команды и приёмка: [vm.md](vm.md), полный штатный rollout трёх образов.

API/web Dockerfile явно копируют новый JSON; API build guard проверяет46 сцен.

После наложения ZIP на проверенную базу просмотреть diff и явно stage manifest:

```bash
git add --pathspec-from-file=scripts/preprocessing_tabs/files.txt
python scripts/local_gates.py --only svis-sheet,svis-print,svis-scenes,svis-validation-preprocessing,svis-freeze,pgv16,admin-resources,auth00,pgv1314cert --skip-install
```

Перед push тимлида также нужен полный default прогон и зелёные обязательные CI
на новом SHA. После commit AUTH00 проверять с `--auth00-target head`.
Локальные протоколы поставки не являются разрешением пропускать эти проверки.
