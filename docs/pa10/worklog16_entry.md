<!-- PA10-DELETE-RECEIPT-20261229 -->
## Task ID: PA-10 — подтверждение удаления и обновления списка, 29.12.2026

Синхронизация до a936b7fd2438f6352787fffad7a64a9ab5afc407: отдельный clean
checkout, GitHub tree14e7d9f46353b694d74d9c5fe7c15de0ee7e8951 проверен.
Старые каталоги и INDEX сохранены. Новых коммитов/веток на GitHub нет.

Диагностика оператора VM: три DELETE200 действительно создали tombstone;
осталось19 исследований. Три409 относятся к одной записи render/uncertain,
без tombstone. Общего запрета «после20» нет. В cloud browser при открытии
production наблюдались ChunkLoadError и после одного reload HTTP500 nginx;
доступ к приватной таблице в этом браузере не был получен. Не объявляем
эксплуатационный сбой устранённым или причиной конкретных409.

RED воспроизвёл преждевременное закрытие диалога после ACK DELETE, до GET:
задержка, отказ и stale ответ оставляли результат без подтверждения таблицы.
PersonalAccountRuns теперь сохраняет run_id/итог в диалоге до ручного закрытия,
различает серверный ACK и проверку списка, не публикует stale список. Retry
после ACK — только GET; повторного DELETE из этого диалога нет. Число строк
страницы и её заполнение следующими исследованиями показаны явно.

63 targeted UI tests и native PG23→20→0/20 workspace/ownership/worker tests
прошли. Полные проверки, сборки, browser cases и AUTH00: docs/pa10/validation.md,
scripts/pa10/protocols/. PA07/08/09 browser runners учитывают ручное закрытие
результата. Runtime API/DTO/SQL/guards не меняются, route delta пуст298/302/694.

Worker uncertain/holds, квоты и CU не менялись. Recovery защищённого задания
не входит в UI-патч. ZIP без замены operator-owned worklog16, append-only
helper; после нового зелёного CI — coherent релиз по docs/pa10/vm-release.md.
Агент не выполнял production delete/recovery, deploy, commit и push.
