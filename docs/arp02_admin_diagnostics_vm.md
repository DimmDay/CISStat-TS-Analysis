# ARP-02 — доставка и приёмка на VM

Исходная база6f12b51. Новый SHA поставки появится после review/commit/push
тимлида; **6f12b51 не содержит ARP-02**. Нужен чистый checkout нового SHA и
успешные CI jobs. Изменены API/runtime и общий packages/ui для двух оболочек;
одного pull недостаточно.

## Штатный coherent release

Использовать `regular_release/08_december_2026.md` целиком. Новый bundle,
build трёх images, capture настоящего production baseline, новые IPC,
A/B, candidate/recreate native, preflight, drain, apply, readiness/live UDS,
HTTP и UI, затем stop candidate. Никаких base-only compose recreate и
произвольного переключения одного web/API. Renderer source/security/UDS/
Compose не менялись, но release stamp/pins должны быть одной новой ревизии.

DDL/миграция0040/дополнительные ENV/новые secrets **не требуются**.
Существующие0038/0039 уже должны быть готовы; диагностика503 не исправляется
ослаблением schema checks или повторным входом. Никакие holds/uncertain,
ledger/данные/volumes не удалять. Не читать `.env` или docker Env/config dump.

1. На локальной машине распаковать ZIP в корень репозитория, stage, прогнать
   гейты (scripts/local_gates.md), commit/push выполняет тимлид.
2. На VM установить RELEASE_SOURCE_REVISION в **новый согласованный SHA**,
   CISSTAT_REPO/project names и функции по §§4–5 регламента. Проверить clean
   checkout/pull/точный SHA/место, не reset/clean.
3. Следующая одна Bash-команда соответствует §6 (контекст и pgv13_release уже
   определены, новый SHA на VM проверен):

```bash
test "$(git rev-parse HEAD)" = "$RELEASE_SOURCE_REVISION" && export PGV13_BUNDLE="/opt/cisstat/releases/regular-$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)" && test ! -e "$PGV13_BUNDLE" && pgv13_release build --bundle "$PGV13_BUNDLE"
```

4. Дальше выполнять по одному блоку §§6–17 регламента с проверкой каждого
   результата. Source/pins/capture не подставлять из старого bundle.
   Rollback — только baseline нового bundle штатной командой; эта поставка
   не активирует period heads, запрет старых images из ARP-01 для будущей
   активации здесь ещё не наступает. Финансовые операции rollback не отменяет.

## Приёмка

- Войти личным ADMIN с MFA, открыть /admin/resources в обеих оболочках.
- Мой аккаунт: policy/null/unlimited/concurrency и holds как раньше; числовая
  форма работает с fresh MFA, receipt и обновлённой версией. Не выдавать
  тестовые CU/изменения реальному пользователю только ради приёмки чтения.
- Найти email исходного кейса из чата. Должны быть отдельно указаны Account
  expired и grant expired01.12.2026 13:54:58 UTC (16:54:58 МСК), analyses10/10
  в таблице расхода, spendable0 и expired available100 CU. Снимок новый;
  если факты изменились после ARP-00, принять новые authoritative данные,
  не подгонять UI к прошлому результату.
- Нет кнопки выдать/продлить период: управление новым периодом ещё ARP-03/04.
  Форма числовой выдачи остаётся disabled при expiry; повторный admin MFA
  не предлагается как исправление срока найденного пользователя.
- Multiple Account → явный select; inactive Identity/revoked membership
  видны диагностикой, selected Account остаётся доступен для refresh.
- Active Account / expired grant показывает подходящие условия Account для
  входа и отдельный ресурсный отказ; исчерпанный budget/locked wallet не
  выдаются за неправильный пароль. Closed Account не предлагает renewal.
- Проверить прежние вход/MFA, исследования, загрузку, PNG/download после
  полного релиза; существующие uncertain/резервы не сбрасываются.

Приёмка не требует чтения/отправки DSN, cookies, MFA secrets или raw payload.
В чат достаточно revision/bundle, image IDs, gate/HTTP итогов и описания UI.
