# SVIS-09 SOURCE-акт — Freeze точного принятого источника и совместимость истории

Задача: `upgrade_science_visual.md` §6 SVIS-09 (зависимости SVIS-01/02/
04/05 выполнены: 2d6a940/6cb9773/SVIS-05). База main@e23d90c. Дата:
02.12.2026.

## Покрытие DoD (построчно)

- **«UI сохраняет response-bound result_ref/context/data_revision, а
  не получает новое доказательство показа через свежий /trace»** —
  identity захватывается В МОМЕНТ ПОКАЗА: один GET /visual-sources на
  остановку «Загрузка» (эффект от uploadData), карта view→identity;
  кнопки (10 точек остановки) переиспользуют сохранённое; клик делает
  только resolveCurrentRun + POST (никаких свежих источников);
  captureVisualSourceIdentity — честное null при отсутствии frozen
  результата/сети; wiring-тест: «Ровно ОДИН запрос /visual-sources на
  показ... Клик НЕ делает свежего доказательства показа».
- **«Передаёт разрешённую display selection: active subview/series/
  entity/window/table sort/filter»** — selection prop кнопки/ChartScope;
  сериализация в POST body.selection; allowlist вида =
  view_params ∪ site.display_selection (display_selection_allowlist);
  неизвестный ключ — 422 invalid_selection ДО создания артефакта
  (unknown_selection); значения — скаляры (канонизируемы).
- **«Backend проверяет связь run/view/result/data/context/selection и
  permissions до создания артефакта»** — авторизация первым шагом
  (R09, прежняя); selection — на allowlist ДО resolve/build; ранняя
  сверка expected_context_id/expected_data_revision с ЗАФИКСИРОВАННЫМ
  результатом (PrintContextConflict → 409); result_ref несуществующего
  ответа — честный 409 source_unavailable (НЕ привязка к «последнему»).
- **«частично обновлённый экран не связывается с "последним"
  результатом другого ответа»** — гонка старого UI: 409 context_changed
  и _snapshot_count() == before (ни одного нового артефакта,
  тест stale_expected_revision_conflicts_without_artifact).
- **«В frozen result/snapshot входят dataset/provenance, axes/legend/
  styles, units, counts, warnings, таблицы/шкалы и реальные
  timestamps»** — снапшот дополнен: warnings из frozen факта;
  counts/legend_ordering — честный lift из frozen data (отсутствие —
  {}/None); provenance {execution_ref, producer_origin,
  dataset_fingerprint}; axes/units/table_headings/heatmap_scale/print
  styles — прежние; timestamps прежние + контрактный тест «computed_at
  unknown не заменяется временем export».
- **«Идентичность результата и печатного снимка разделены»** —
  pgv.print_identity/2 (view/result_ref/content digest/ПОЛНЫЙ svg
  sha256/profile/selection/renderer env digest/presentation/builder/
  layout versions) вшита в снапшот; identity результата (content
  digest) остаётся отдельным фактом.
- **«Версионированный print identity учитывает profile, значимые
  metadata/selection, full SVG/content digest и presentation/builder/
  layout versions»** — юнит-тесты: profile_change/selection_change/
  hidden_series (полный digest)/result_content_change/renderer_env_
  change меняют identity; поля payload зафиксированы.
- **«повтор идентичного запроса не создаёт дубль»** — producer-key v2
  pgv.print_snapshot:v2:{view}:{identity_digest}; HTTP-тест: два
  одинаковых POST → один snapshot/revision (_snapshot_count()==1).
- **«Renderer/rendition identity учитывает закреплённую среду
  рендера»** — renderer_env {dependency_status/renderer_version/
  font_profile} закреплён в снапшоте + env_digest входит в identity;
  смена среды — другой print input.
- **«гонка старого UI»** — см. выше (409 без артефактов).
- **«одинаковые числа при разных колонках/units»** — другой content
  digest → другой print input (result_content_change_changes_identity;
  selection_change_creates_new_snapshot).
- **«A4 после figure»** — profile в identity
  (test_profile_change_creates_new_snapshot; profiles ==
  {figure-landscape, a4-portrait} в frozen артефактах).
- **«изменение легенды/selection, hidden series»** — selection в
  identity; иной SVG — другой полный digest.
- **«audit failure»** — validator persist (Audit-правила PGV-01)
  отвергает невалидный payload ДО регистрации (задокументировано
  fixture-отказом в RED-истории; гейт сохранён).
- **«CAS»** — expected_context CAS freeze (прежний) + ранняя сверка;
  нечисловая ревизия — fail-closed (F-P2C2, прежний).
- **«повтор, restore»** — повтор: без дубля; restore: legacy v1-снапшот
  байт-в-байт тем же после v2-экспортов (test_legacy_v1_snapshot_
  untouched_after_new_export), старый producer-key находим
  (find_by_producer по прежнему формату).
- **«historical v1 без current-session fallback»** — payload без
  print_identity → прежний ключ байт-в-байт (LegacyProducerKeyCompat);
  resolve_frozen_result не подставляет current-session.
- **«Старые bytes/refs не меняются»** — см. restore; все изменения
  снапшота — аддитивные поля; прежние поля не тронуты.

## Доказательства

- RED: scripts/svis09/protocols/red_evidence_python.txt
  (ImportError слоя identity), red_evidence_http.txt (8 failures
  ровно на отсутствующих механизмах), red_evidence_jest.txt
  (TS2305/TS2353 на отсутствии captureVisualSourceIdentity/resultRef),
  red_evidence_jest_wiring.txt (отсутствие captureIdentity/selection
  props).
- GREEN: tests/unit/test_svis09_print_identity 27/27; tests/api/
  test_svis09_export_binding_http 11/11 (полный HTTP-контур POST
  /visuals на изолированной среде); Jest visualExports.svis09.test.ts
  + svis09-export-wiring.test.tsx 9/9; регрессии: pgv10/11/12+auth09
  122/122, смежные Jest-сюиты 30/30, typecheck:all PASS; гейт
  svis-freeze PASS.
- Роуты: HTTP-DTO POST /v1/documentation/runs/{run_id}/visuals
  расширен АДДИТИВНО (result_ref/expected_data_revision существовали,
  selection — новое опциональное поле запроса; новых URL/методов нет);
  фактическая ASGI-сверка PASS (protocols/check_routes_evidence.txt);
  AUTH-00: fingerprints обновлены inventory.py --write (--check PASS),
  policy_review.json +9 reviewed_sources; auth00-гейт целиком —
  INDEX-parity по определению выполняется при staging тимлида
  (git add --pathspec-from-file=scripts/svis09/files.txt).
