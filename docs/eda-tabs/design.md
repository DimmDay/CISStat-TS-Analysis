# SVIS — PNG активной вкладки EDA

База59a6baa63449ea3e1327280f481a821caba26a88. План до реализации, 15.12.2026.

## Инвентарь и репродукция

10 аналитических остановок /43 вкладки. 16 research view IDs; два EDA passport
site остаются в прежнем паспортном контуре. Описательная статистика отдельно
GET stats и distribution; остальные остановки используют профильные ответы;
структурные сдвиги имеют expanded regimes/CUSUM. Матрица Pearson/Spearman —
отдельный display выбор. Старые кнопки выбирают общий view_id/первый SVG;
таблицы/подграфики не соответствуют активной вкладке, queued не сбрасывается.

## Решение

* Каталог pgv.eda_scene/1 — все43 tab/source/view/composition. Existing URL/DTO,
  registry IDs/authority/admission сохраняются. Scoped selection eda_tab.
* Freeze полного фактического response pgv.eda_source/1 до показа, с версией
  в producer params/result_ref. У общего distribution producer upload и EDA
  получают один и тот же opaque response ref; full EDA source несут только
  EDA artifacts. Старые immutable artifacts и upload presenters прежние.
* Atomic UI identity из того же response (включая cached/expanded), одна
  кнопка, source/selection key, disabled до готовности. Никаких GET науки на
  export и подмены latest. Отдельные stats/distribution identities не смешивать.
* Чистый presenter: только проекция готовых фактов в fixed-size SVG/таблицы/
  теплокарты. Смешанные bar+normal/ACF+CI/Q–Q и ECDF step, отрицательные
  коэффициенты/синергия, VIF infinity/clamp/NA, Granger q/threshold, folds
  train/gap/test, categorical model criteria с полной легендой. Без пересчёта
  статистик. Подписи/units/методы/числа/охват — из frozen ответа; неизвестное
  остаётся unknown/NA. Matrix method строго выбирает свои готовые значения.
* Композиция/версия проверяются Python, TS, renderer. Old paths прежние.
  Контракт нового EDA chart scoped, общий preprocessing presenter сохраняется.
* Новые JSON assets включить в API/web Docker stages; renderer COPY config уже
  есть. Build guards и отрицательные asset tests до поставки.

## Проверки и риски

RED→GREEN HTTP всех43 вкладок, distinct/idempotent snapshots, source mismatch,
legacy fail-closed, stale CAS/cross-run, переключения queued/late responses,
expanded и matrix method, точные графические значения/CI/NA и таблицы. Реальный
worker builder и compiled SSR каждого вида, malformed models/unknown versions/
loss-of-panel negative controls. Native PNG при наличии закреплённого Chromium,
иначе честная граница VM. Existing preprocessing/upload/legacy print regression.

AUTH00 reviewed routes/evidence/source hashes, ARP08 reviewed entries pin после
review; HTTP/SQL сравнения не ослаблять. Генераторы обоих registry/scenes twins и
mutation fixture versions; PGV16. Scoped EDA gate включить в прежний Ubuntu/
Windows CI; full Node22 PGV13/14 local procedure с обеими production builds.

## Поставка

Changed/new ZIP + full worklog15, safe manifest/CRC/byte parity и clean overlay
на59a6baa. Commit/push — тимлид. VM: coherent API/web/renderer по
regular_release/08_december_2026.md после нового SHA и зелёного CI, по одному
блоку; source/UDS/baseline/drain/holds/aware rollback сохранить. Без secret/ENV/
DDL/access/CU/reset/requeue/refund изменений.
