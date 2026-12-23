# PA-03 — общий shell и MONO

База: 8d18ea5d84560fa743f253febbce0ca4bf77f695. Дата: 23.12.2026.

1. Отдельный общий PersonalAccountScreen подключается обеими существующими
   /account страницами. Проверенный ADMIN остаётся на legacy AccountScreen.
   Гостевой pivot направляется в оболочку; embedded сохраняет ADMIN /login.
2. Три доступных pill-вкладки используют только fragment. Клавиатура и
   Back/Forward не выполняют команд. Начальный раздел определяется snapshot
   origin/type. Другая вкладка предлагает явный select доступного Account.
3. MONO читает только существующий no-touch overview. Строгий version/context
   guard, отмена и отбрасывание поздних ответов; нет фонового polling.
   Значения показываются без тарифных fallback и без вычисления балансов.
   micro-CU форматируются строками/BigInt. Clocks — server_now + performance.now.
4. Выбор Account имеет отдельное подтверждение, блокировку двойного клика,
   refresh AUTH и полную загрузку /account#tab, очищающую аналитические кэши.
   Старый analysis cookie уже удаляется existing _clear на select route.
   При неопределённом исходе POST автоматического повтора нет.
5. Исправляется только credential-less ветка существующего TeamService.select:
   сохраняются family, absolute deadline, auth_time, epoch, scopes и MFA proof.
   Password branch и defaults внешнего login остаются прежними. Транзакция
   обязана откатить rotation при отказе. SELECT-02/03 PA00 имеют явный reviewed
   переход от исторического TypeError к инварианту успешной ротации.
6. Existing AccountScreen получает необязательный режим actions: старые
   invitation/conversion/team/billing handlers доступны в раскрываемом блоке,
   без второй панели выбора аккаунта. ADMIN default render сохраняется.
   Перенос MULTI/demo projection и история относятся к PA04/05, не объявляются
   готовыми PA03. Действующее меню /demo сохраняется.
7. В кабинете отключается общий DemoLimits polling (остальные страницы и ADMIN
   прежние); часы не вызывают auth/me, demo/me или session/current.

Риски: смешение Account (guard + keyed mount + hard navigation), продление
сессии (overview/no polling), потеря точности (decimal strings), утечка ошибок
(без raw response), потеря старых действий (reuse), изменение ADMIN (baseline).

Проверки: RED/GREEN React shell/transport/clock/select + native email/OIDC/
password/MFA/rollback; полный Jest; AUTH19; AUTH01; AUTH00 actual routes и INDEX
parity; обе Next production builds и renderer. Новых HTTP/Next маршрутов нет;
существующий select reviewed на изменение реализации, не guards/DTO.


Проверка дизайна уточнила same-type selector: в текущем режиме отдельный
раскрываемый список позволяет выбрать второй MONO/MULTI, не возвращая legacy
безусловный /upload redirect. Loading/ошибка списка отделены от empty state.
Это покрыто отдельным RED→GREEN и не добавляет background reads.
