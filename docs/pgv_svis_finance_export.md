# PGV-SVIS: экспорт таблицы типов и показанного ряда OHLCV

08.12.2026, база `1479ca40e52e9314a56e21446511be87add254d3`.

Итог: причина таблицы установлена и устранена на VM восстановлением UDS;
тимлид подтвердил новый готовый и скачиваемый PNG. Исправление графика и
защита print admission готовы в поставке, их VM rollout ещё предстоит.
Конечные проверки зелёные, включая оба полных native-набора по 6 тестов.
Ниже сохранён ход расследования; окончательный акт — в последнем разделе
и `docs/pgv_svis_finance_vm.md`.

Постановка: demo_finance_ohlcv.csv → «Превью датасета / Типы данных» → PNG
получает uncertain; «График» → PNG получает context_changed.

## План и риски до изменения runtime

1. Воспроизвести multipart finance demo → реальные producers → freeze →
   guarded worker → renderer → download на отдельном PostgreSQL и тестовом
   Chromium. Не подменять таблицу/график готовым успешным payload.
2. Зафиксировать RED: реальный renderer уже принимает таблицу и отдаёт ZIP
   страниц, SSR проходит; следующий проверяемый участок — валидация и
   публикация page-set в worker. Не заменять uncertain успехом без proof.
3. Для графика проверить привязку показанного ответа в TsAnalysisUpload:
   первоначальный GET visual-sources не обновляется при новом timeseries.
   Привязать данные/identity к одному HTTP-ответу и сбрасывать их при смене
   признака/датасета/даты, отказе и гонках. В период загрузки блокировать
   экспорт с понятной причиной, не брать latest на клике.
4. Проверить guards: настоящий stale context/revision по-прежнему409;
   malformed archive не публикуется; отсутствие stop proof сохраняет hold.
5. GREEN: native+UI регрессии, AUTH00/check_routes, renderer и обе сборки;
   обновить inventory/gates по необходимости, worklog14 и task-only ZIP.

Риски: ложный response-bound статус, экспорт старого признака под новым
заголовком, потеря страниц/metadata/строк таблицы, независимая запись вне
guarded publication tx, сброс исторических holds. Runtime лимиты, sandbox,
входные validators, immutable snapshots и финансовые резервы не ослаблять.
Старые uncertain задания на VM требуют отдельного доказательного recovery;
эта задача не разрешает их массовый reset/requeue/settle.

Локальный тестовый Chromium устанавливается отдельно от production pin.
Host browser launcher снимает sandbox только в тесте; VM/UDS/final-image
сертификацию таким прогоном не заявляем. Конечные причины/результаты ниже
будут дополнены после TDD.

## Результат расследования на 08.12.2026

График: дефект воспроизведён независимым UI-тестом на исходном компоненте
из `1479ca4`: запрос отправлял `vr-old/ctx-old` вместо показанных
`vr-shown/ctx-shown`. В HTTP-пути реального finance demo устаревшие context
и revision дают 409 context_changed без document job; заголовки показанного
timeseries дают 202, guarded child → реальный Chromium → ready → download.

Исправление: TsAnalysisUpload хранит points/identity/request key атомарно
из одного ответа timeseries. Отдельная upload-wide карта для этого графика
не используется. Смена датасета, признака, даты или transformEpoch
инвалидирует пару; export disabled при загрузке, ошибке, неполной identity
или несовпадении выбранной колонки/даты. Scope передаёт disabled/reason,
смена источника сбрасывает состояние старой кнопки. Revision 0 сохраняется.
Серверные CAS/guards, sandbox, timeout и quotas не изменялись.

Таблица: проблема uncertain **пока не воспроизведена**. Реальный multipart
`tests/fixtures/svis11_1/demo_finance_ohlcv.csv` (500 строк, 6 колонок),
выбор open, GET dataset, frozen tech_table, очередь, guarded child,
Chromium 143.0.7499.0, page-set ZIP, validate/publish и download проходят;
worker completed, concurrency hold освобождён штатной транзакцией.
Этот успех локального HTTP-пути не устанавливает причину сбоя production
UDS. Запрошены read-only метаданные последних render jobs на VM:
job_id/state/error_code/time/fence и разрешённые поля stop proof, без
delegation/descriptor/payload/DSN. До ответа не заявляем устранение первого
дефекта и не выполняем recovery исторических uncertain jobs.

Проверки:

- RED UI: 2/2 новых сценария падают на исходном TsAnalysisUpload; первый
  именно на старых идентификаторах, второй — на незаблокированной кнопке.
- GREEN `svis-freeze`: 38 Python + 19 Jest; дополнительно отсутствие
  заголовков и pending преобразованного ряда с последующим новым binding.
- Native suite на Chromium 143: 4 PASS (включая обе новые finance
  регрессии и сохранение unknown hold). 2 существующих overflow-теста
  FAIL: они ожидают отказ по экранному SVG height=3000, но нынешний shared
  presenter строит график из данных в фиксированном печатном viewport и
  успешно публикует его. Их проверки не ослаблялись. Это отдельное
  расхождение старого fixture с текущим presenter, не GREEN полного native
  gate и не доказательство причины production uncertain.
- check_routes: 288 actual API / 288 inventory API, 680 entries, added=[] /
  missing=[]; полный entries совпадает с HEAD, обновлены только hashes.
- `npm run build:all` Node 22.23.5: embedded и standalone PASS;
  renderer build PASS. Chromium установлен только в тестовой среде,
  production pin/package-lock не менялись.

Поставка всей задачи и VM acceptance ожидают диагностики первой ошибки.

Получены метаданные VM: 5 последних render jobs (08.12, 09:39–09:58 UTC)
имеют uncertain/worker_uncertain, phase=0, fence=3 и NULL stop_proof в БД.
Это не доказывает отсутствие локального proof: seal_stop подписывает его
в памяти, затем Execution.run пишет signed spool; uncertain() в БД proof
не сохраняет. Следующая read-only проверка — наличие и разрешённые поля
spool именно этих worker_id, без вывода signature/claim/descriptor/секретов.

Spool VM подтверждает у всех 5: stopped=true, exit_code=0,
outcome=completed, remote_unknown=true; wall 0.87–1.08 s,
RSS 390–393 MB. Это положительный join локального Python child,
но не подтверждение remote outcome. По Execution.run эта комбинация
сохраняется при WorkFailed без verified_rejection (либо обобщённом
WorkStopped с completed proof). Следующий источник — allowlist кодов
операционного сообщения Document render worker, без сырых строк журнала.

Allowlist-журнал VM дал 5/5 ConnectionRefusedError + renderer_unavailable.
Отказ сетевого/UDS соединения подтверждён; payload/layout не установлены
как причина. Теперь проверяются фактически выбранный transport API,
параметры endpoint (без URL/секретов), readiness и тот же probe в очищенном
bounded child. Не подменять отсутствующий TCP/UDS endpoint другим транспортом
автоматически; восстановление должно соответствовать release topology.

## Подтверждённая причина и дизайн защиты до изменения backend

VM: transport=tcp, enabled=true, expected_socket=false, tcp_loopback=true,
tcp_url_configured=false; readiness parent/child = RendererUnavailable.
Compose labels API/web содержат только базовый docker-compose.yml; IPC
mount отсутствует. Renderer сохранил release-overlay 3980559, network:none
и RW volume cisstat_renderer_ipc_ee39100a342a. Это потеря API UDS overlay
при последующем plain Compose recreate, не дефект таблицы/Chromium.

Исправление конфигурации: отдельный repair overlay, сохраняющий текущие
immutable image IDs API/web, с существующим renderer volume, RO+nocopy
API mount, GID10001 и явным IPC endpoint. Перед применением — проверка
отсутствия queued/running work; uncertain и финансовые holds не трогать.
Renderer не пересоздаётся. После — parent/child readiness и UI table
acceptance. Никаких новых портов, TCP fallback, sandbox bypass или секретов.
Для следующего полноценного релиза — прежний coherent PGV13 protocol.

Регрессионная защита: в защищённой регистрации нового print job после
проверки аккаунта, до WorkerAuthority.admit, отсутствие обоих явно
заданных CISSTAT_PNG_RENDERER_IPC/URL (включая whitespace) даёт 503
renderer_transport_unconfigured. Никаких document/worker jobs, reservations
или usage postings при таком отказе. Готовые/активные jobs и доступные
байты не переоцениваются; legacy explicit TCP разрешён, Python D01–D12
не требуют renderer transport. Динамическая потеря endpoint после admission
остаётся честным remote_unknown; новый guard не превращает её в refund.
API error DTO и UI-текст для визуализаций/паспортов не раскрывают endpoint.
Readiness по сети в browser request не добавляется.

TDD backend: новый unit-корпус RED — пустые/blank настройки проходят
admission вместо отказа; UI RED — оба семейства дают generic error.
Native RED использует настоящий показ таблицы после подтверждения даты,
а не stale preview другого контекста. Общий native HTTP fixture будет
явно конфигурировать synthetic TCP transport для тестов, использующих
отдельно injected renderer. Это конфигурация fixture, не bypass guard.

## Итоговый акт

На VM подготовлен и применён repair overlay, сохраняющий действующие
API/web image IDs. Восстановлены IPC env, GID10001 и RO+nocopy volume API;
renderer не пересоздавался. Parent и bounded-child readiness: uds, expected
socket=true, ready=true; child_stop_confirmed=true. Новый OHLCV PNG таблицы
готов и скачивается — подтверждение тимлида. Перед repair active=[] и
8 uncertain; автоматического reset/requeue/settle этих заданий не было.

Backend guard реализован в register_render после проверки аккаунта и до
admit. Unit RED (пустые настройки проходили) → GREEN 4 tests; native RED
202 вместо 503 → GREEN 503 без jobs/reservations/postings и retry после
восстановления настроек. Готовая rendition повторно выдаётся даже при
последующей потере transport, новый job не создаётся. UI имеет отдельный
понятный текст для visual/passport export.

Тестовые предпосылки обновлены без отключения guards:

- Immediate-preview fixture передаёт date_column как UI, не меняет
  контекст отдельным подтверждением даты между показом и экспортом.
  Отдельный отрицательный запрос без date_column сохранён и даёт409.
- Protocol double возвращает актуальный bound page-set/manifest/metadata,
  а не устаревший one-pixel PNG; штатный validator проверяет всё содержимое.
  Native workflow/local_gates устанавливают уже объявленные pytest deps.
- Два ранних overflow FAIL устранены исправлением входа oracle: огромная
  неделимая строка таблицы из настоящего CSV вместо height экранного SVG,
  которое shared presenter не использует как печатную высоту. Проверяются
  реальный отказ413, связанный remote completion, release и последующий
  успешный график того же run; audit failure оставляет hold, signed spool
  восстанавливает его ровно один раз. Нет xfail/skips/подмены renderer.

Конечные проверки: svis-freeze, pgv-png, pgv-png-overflow, auth13 PASS;
оба native-корпуса по 6 PASS; реальные Chromium geometry oracle 6+3 PASS;
renderer/embedded/standalone build PASS. Полный check_routes: 288 API,
43 pages, 680 entries, added=[]/missing=[]. HTTP/page entries равны базе;
обновлён anchor того же IPC deadline worker495→505 и fingerprints,
включая три новых reviewed test sources. AUTH-00 INDEX проверен на
изолированном индексе, основной INDEX/HEAD не изменялись.

Host Chromium143 не заменяет final-image/UDS certification. Новый frontend
ещё не установлен на VM; после ZIP→review/gates→commit/push тимлида нужен
coherent PGV13 rollout и UI-приёмка графика. PGV13/14 certified не заявлены.
