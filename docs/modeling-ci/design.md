# SVIS Modeling CI: unittest без pytest — 17.12.2026

Hotfix поверх 06ddad6a0cf819a01cbefecd73c07b889cedd4a4.
Локальные bytes tests/unit/test_modeling_page_sets.py и docs/auth00/inventory.json
до изменения совпали с GitHub blobs указанного коммита. Новый fetch/checkout,
commit/push и staging рабочего INDEX не выполнялись.

## Причина и решение

Оба job SVIS-08 на ubuntu-24.04 и windows-2025 упали на одном импорте:
`from scripts.pgv14.test_page_sets import png` транзитивно импортирует pytest,
который этот unittest workflow не устанавливает. Локальный dev runtime имел
pytest, поэтому предыдущий прогон пропустил дефект тестового окружения.
GitHub run 50004900698, jobs 154139855356 и 154139855719; traceback сохранены
в scripts/modeling_ci/protocols/github-failure.json.

PNG fixture теперь строится непосредственно в unittest через struct/zlib
из стандартной библиотеки. Это тот же RGBA PNG: IHDR, pHYs 300ppi, IDAT, IEND
с корректными CRC. Все существующие проверки архивов/полноты сохранены.
Добавлен свежий Python subprocess с блокировкой импорта pytest/_pytest:
он импортирует модуль, строит настоящий архив v2 и пропускает его через API
validate_page_set. Импорт pytest нельзя замаскировать наличием dev-пакета.
RED воспроизвёл прежний ModuleNotFoundError; GREEN проходит с локальным PNG.
Весь svis-modeling gate отдельно запущен с запретом pytest/_pytest во ВСЕХ
Python subprocess через временный sitecustomize; это не отключение тестов.

## Область изменений и риски

Изменён только unittest; в AUTH00 обновлён ровно один fingerprint этого файла.
API, renderer, UI, workflow, requirements, маршруты, SQL и ENV не меняются.
Подмена runtime/ослабление проверок или добавление pytest в production deps
не требуются. Полный svis-modeling включает сборку renderer, Jest, SSR,
HTTP-worker-download/replay. Этот hotfix не требует пересборки VM images.
Native Windows повторно выполнится в GitHub; локальный прогон выполнен на Linux.

## Применение

Распаковать ZIP поверх 06ddad6, проверить diff и checksums.sha256, явно
подготовить INDEX по scripts/modeling_ci/files.txt. Запустить local_gates.py
--only svis-modeling,auth00 --skip-install; после commit проверить auth00
--auth00-target head. Commit/push выполняет тимлид. Для GitHub важен НОВЫЙ
коммит: rerun прежнего SHA использует прежний ошибочный импорт.
Исторические checksums в scripts/modeling_render относятся к старому ZIP;
не пересчитывать их как будто тот пакет уже содержал данный hotfix.

Фактические результаты: svis-modeling PASS 63.3s, начальная группа 92 Python
tests, 113 Jest tests, renderer build, SSR, lifecycle. AUTH00 source/INDEX parity
PASS, check_routes 293 API/687 entries без добавлений/пропусков. Рабочий INDEX
сохранён. Проверен Linux; Windows ожидает нового GitHub запуска.
