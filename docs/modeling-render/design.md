# Modeling PNG boundary fix — db205d8, 17.12.2026

## Воспроизведение

Общий поток отчёта содержит 5 logical sections tuning, но старый paginator
считал весь article одной секцией0. Renderer выдавал корректные PNG и ZIPv1,
API validate_page_set требовал coverage0..4 и получал только0: детерминированный
renderer_bad_output, в UI обобщённый «Не удалось создать PNG». CSV/JSON не
использует этот контур. Затронуты все multi-section reports, а не только tuning.
RED: tests.unit.test_modeling_page_sets; unit reproduction ZIP имеет полный
CRC/PNG/hash/input binding и отклоняется именно на section coverage/order.

## Решение

Версионированный pgv.page_set/2 + pgv.page_metadata/2 для modeling_report/1.
Секции SSR несут исходный section index; paginator сохраняет unit IDs
logical_section:ordinal, page section_indices и primary section_index.
Mixed page может продолжать предыдущую секцию и начинать следующие.
API требует точного состава секций из versioned catalog, canonical indices,
source refs/role, полное coverage, порядок, отсутствие gap/duplicate units,
равенство metadata/manifest и прежние hashes/CRC/PNG geometry/300ppi/limits.
V2 нельзя использовать для иных layouts. V1 остаётся со старой строгой
проверкой и продолжает обслуживать P01/P02 и обычные научные листы.

Общий production assembler pageSetOutput.ts используется worker и native
oracle. Это исключает разные metadata/manifest builders в тесте и runtime.
Print builder visual_exports/8 даёт новый immutable input/job вместо повтора
ошибочного /7. История failed/ready не переписывается; uncertain не сбрасывается.
CSV/JSON, научные расчёты, typography, ширина, лимиты и sandbox не менялись.

## Покрытие

12 Modeling representations: три trace-группы, candidates, tuning, diagnostics,
comparison, selection, model card, OOF (baseline/backtest), backtest comparison,
panel. Real HTTP -> production TS archive assembler with controlled synthetic
PNG -> actual DocumentRenderWorker -> READY -> authorized HTTP download ->
idempotent same job. Negative publication test refuses missing section with
no partial ready outputs. Controlled PNG tests не являются visual acceptance.
Native CI расширен: все12сцен×2A4, screenshot КАЖДОЙ страницы, production
archive assembler, затем ТОТ ЖЕ Python validator, который выполняет worker.
Проверка всех fragments при пагинации сохранена. Старый oracle заканчивался
layout и первым screenshot; успешный CI db205d8 не проверял API ZIP acceptance.

Live UI открывался: в cloud browser отсутствует активный dataset/run, доступ
к конкретному заданию пользователя отсутствует. Пользователь подтвердил только общий текст ошибки: job_id/error_code ему
недоступны. Воспроизведение на границе renderer/API не зависит от этих данных.
Локальный native Chromium отсутствует; альтернативные установки запрещённого
ранее browser workaround не выполняются. Реальные PNG проверяются CI/VM.

Новых URL/DTO/SQL/ENV/Compose/dependencies нет. AUTH00 source fingerprints и
strict Jest case inventory обновляются, source/index parity проверяется в
отдельном INDEX. Рабочий INDEX, commit/push и VM агент не трогает.
