# Modeling PDF bridge — база da9a4ea, 18.12.2026

## Проверка гипотезы

README_MODELING-PDF-BRIDGE-FIX.md прочитан из приложенной workspace copy.
Гипотеза dispatcher подтверждена исходниками и свежим RED на da9a4ea.
Legacy _process_print_job выбирает validate_collection для PDF/PNG collections;
AUTH13 workers/render.process отправлял каждый page_set в validate_page_set.
Пути volume-001.pdf и volume-NNN/page-NNN.png не являются обычным page set.
Получен тот же page_set member path/member count отказ, затем abort с кодом
worker_stopped и ready=0/failed=0 в отчёте цикла. Renderer успешно вернул bytes
в joined bounded child, проблема находится в последующей API boundary.
Live production job/SQL агент не читал; описание production logs в README —
свидетельство коллеги. Воспроизведение здесь использует настоящий protected
adapter, Execution, subprocess/stop proof, validators и публикацию/download.

Зелёный native renderer CI базы не покрывал данный production worker branch.
Существующие Modeling HTTP tests с Memory registry запускали legacy branch.

## Решение

Единая _validate_print_page_set в document_render_worker выбирает тот же
строгий collection/page-set validator из frozen intent и bounded manifest
discriminator. Используется обеими ветками. Plain PNG <=20 и P01/P02 остаются
на validate_page_set; PDF collection и >20 PNG collection — validate_collection.
Состав, source/cell coverage, hashes, PDF physical geometry, активное содержимое
и лимиты не ослаблены. Probe отклоняет encrypted/unsupported manifest и
необъектный JSON, чтобы плохие bytes доходили до обычного строгого валидатора,
а не превращались в неатрибутированный AttributeError.

Только при локальной валидации УЖЕ возвращённых/дочитанных bytes отмечается
work.failure_code=renderer_bad_output; abort использует существующее signed
stop proof/authority.stopped. _process учитывает failed лишь когда authority
уже оселила job matching error code. Ошибка транспорта с remote_unknown
не получает этот marker, остаётся uncertain и не публикуется. Cancel/fence
публикации не перехватываются как validation error. work.publish остаётся
единственной точкой записи результата, со штатным guard/CAS/stop proof.

## Проверки

Новый tests/api/test_modeling_pdf_bridge.py: 9 сценариев — PDF5 -> application/pdf,
PDF21 и PNG21 -> ZIP, plain PNG page-set fallback, corrupt PDF, missing PNG
volume, manifest-list, cancel before publication, unverified remote failure.
HTTP freeze/enqueue -> guarded adapter -> real Execution/run_bounded child ->
real validators -> work.publish -> HTTP download/hash + same-job replay.
Stage контролируется PUBLISHING context; при отказе ни main, ни sidecar ready
не публикуются. Authority/SQL — явный in-memory double; это не PG/VM certificate.
PDF/PNG fixture synthetic, Chromium renderer в этих тестах не подменяется
именем native acceptance. Existing native renderer corpus базы остаётся прежним.

RED-bridge-only: 8 tests, 6 failures, exact symptom. Первый green:8/8.
Дополнительный RED manifest-list пинит ошибку типа JSON; итоговый green9/9.
Новый corpus включён в svis-modeling, значит Linux/Windows workflow проверит
именно protected path даже при выключенном по умолчанию bridge.

## Риски/совместимость

Нет новых маршрутов/DTO/DDL/ENV/dependencies. Authority, signed proof, sandbox,
worker quotas, retry limit, holds/CU и frozen science не изменены. Никаких
исправлений исторических failed/uncertain rows или ручного reset/requeue.
Новая попытка — штатным UI/API после обновления. Идемпотентность ready PNG/
PDF/ZIP и sidecar сохраняется. Повторный export после terminal failed по-прежнему
подчиняется действующим MAX_JOB_ATTEMPTS; исчерпание не обходится.

Предложенные в README cp/restart API и checkout/rm rollback не являются
нашим deployment: restart старого image не устанавливает код, base-only
Compose recreate способен потерять UDS overlay. Используется полный coherent
release/capture/prepare/candidate/apply/rollback по vm.md и новому approved SHA.
Секреты VM не читались. Рабочий INDEX, commit/push и VM агент не меняет.

Карта AUTH00: три автоматические thread-dispatch ссылки сдвинуты на3 строки
(734->731,771->768,793->790). Policy/effects/target/admission перенесены
без изменений. После нормализации id/line все687entries совпадают с базой;
доказательство — route-review.json. ARP08 entries SHA pin обновлён только
после этой проверки; HTTP wire7/schema32/SQL40 поля baseline прежние.
Сначала регламент честно отказал на unclassified moved locations; финальная
карта и её source fingerprints проходят без отключения guards.
