# ARP-03 — доставка и приёмка на VM

Новая ревизия появится после review/commit/push тимлида и полного зелёного CI.
cd792e1 — исходная база, она не содержит ARP-03. В ZIP новых SQL/ENV/secrets нет.
Действующие 0038/0039 нужны; новая миграция0040 и period activation отсутствуют.
Нельзя изменять срок expired trial вручную, разблокировать wallet или переписывать
старые grant/lot/receipt. Эта поставка не выдаёт новый funded период.

После pull нового SHA выполнить весь regular_release/08_december_2026.md:
контекст/clean checkout/tool+disk checks → новый bundle/build3 images → pins →
capture → IPC → A/B → candidate/native/SIGKILL/recreate → preflight/drain →
stop publishers/apply → live UDS/HTTP/UI → stop candidate. Base-only up не применять.
При установленном и проверенном контексте первая build-команда:

```bash
test "$(git rev-parse HEAD)" = "$RELEASE_SOURCE_REVISION" &&
export PGV13_BUNDLE="/opt/cisstat/releases/regular-$(git rev-parse --short HEAD)-$(date -u +%Y%m%dT%H%M%SZ)" &&
test ! -e "$PGV13_BUNDLE" &&
pgv13_release build --bundle "$PGV13_BUNDLE"
```

Для мутационной UI-приёмки использовать отдельный согласованный тестовый
starter/professional/enterprise Account с активной person/membership, не реального
пользователя из ARP-00. Не менять текущий Account самого администратора.
Проверить named ADMIN/MFA и диагностику, приостановить тестовый Account с основанием,
увидеть новый status/version, отказ прежнего SID. Восстановить отдельной командой
после обновления snapshot: старый SID остаётся отозван, новый вход требует proof.
У Account с истёкшим сроком restore не меняет expiry и не открывает вход.
MULTI требует подтверждения всех участников; locked wallet/closed/revoked не лечатся.

Не выдавать CU и не снимать holds ради теста. Проверить прежний login/MFA,
загрузку, новый PNG/download и доступ к ранее готовым документам. Production
expired-trial кейс по-прежнему требует ARP-04/05; новый funded период не объявлять
успешным только из-за active status. Отчёты и baseline сохранить для штатного
image rollback; DB в этом срезе не меняет схему/period heads.
