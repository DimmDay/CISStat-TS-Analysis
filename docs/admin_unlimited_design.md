# ADMIN-RESOURCES-2 — внутренний аккаунт без ресурсных квот

База: main@6a240614c9034b4a6d25ae6192786c61597c4a5f. Причина: два сохранённых
uncertain render hold исчерпали concurrency2; в панели нет безлимитного режима,
а состояние отправки и сообщение результата удалены от кнопки применения.
Фактическую причину несохранения25 на VM не объявляем установленной без HTTP
ответа: воспроизводим отдельно реальную named ADMIN/MFA allocation2→25.

Решение: явная allocation через существующий ADMIN+MFA/CSRF endpoint. Для
INTERNAL Account с единственным корневым account scope без parent/grant
разрешить concurrency=null (настоящий безлимит, не большое конечное число).
UI «Все ресурсы без ограничений» очищает три numeric override до INTERNAL
defaults и передаёт concurrency=null. Role не повышает plan и не даёт доступ
к чужим объектам. Обычным планам/цепочкам sponsor/grant безлимит запрещён.
INTERNAL не нуждается в commercial CU: wallet/покупки не изменяются.

0039 — отдельная явная миграция после неизменной0038: разрешить NULL только
для concurrency внутреннего корневого account scope; CU остаётся конечным.
Schema receipt/checksum и guards проверяются fail-closed. Никакого DDL во
время HTTP. Сохранить spent/reserved/postings/jobs/stop proofs и audit/CAS/
idempotency. Вернуть finite limit можно только не ниже spent+reserved.
Admission дополнительно проверяет правомерность NULL по текущему plan/scope,
поэтому downgrade/смена topology не сохраняют неограниченную квоту молча.
DB guard требует сначала назначить конечную concurrency перед сменой INTERNAL
на другой plan; это сохраняет защиту при rollback старых образов. Приостановка
и закрытие Account разрешены, удержания не освобождаются.

Панель показывает NULL как «без ограничения», reserved2 остаётся видимым.
Явный режим безлимита и процесс/ошибку/успех применения показывать рядом с
кнопкой. Не заявлять успех до server response; потерянный ответ повторять с
тем же idempotency key. Technical worker/renderer capacity, request size,
deadline, sandbox и per-job compute profile остаются конечными: они нужны
для работоспособности сервера и не являются квотами аккаунта.

TDD: реальные PostgreSQL/HTTP/MFA два uncertain slots → finite25, затем
NULL → новый PNG job; старые holds/postings неизменны. Проверить replay,
CAS/audit rollback, запрет обычному plan/grant/API-key/Owner, downgrade,
схему/idempotence/NULL-CU guard; UI request/null/table/feedback и finite25.
AUTH00 review/fingerprints, actual ASGI route parity (URL/method/permission
не меняются), local admin-resources/native gates, typecheck и обе Next builds.
VM: coherent release protocol с ordered overlays, затем явная0039 и одна
allocation в UI. Не пересоздавать API с одним base Compose. Commit/push нет.
