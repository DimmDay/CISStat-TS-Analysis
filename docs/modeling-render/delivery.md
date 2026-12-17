# Поставка Modeling PNG — база db205d8

Причина/дизайн/границы проверки: design.md. Production протоколv2 сохраняет
покрытие каждой logical section при общем потоке страниц, API валидирует его
до publication. Никакого отключения integrity/coverage/лимитов.
Реальный HTTP-worker-download corpus покрывает все12представлений, включая
negative missing-section и same-job replay. Native дополнен Python acceptance
каждого полученного архива. Исторический v1 и P01/P02 сохраняются.

После распаковки проверить diff и scripts/modeling_render/checksums.sha256,
явно подготовить INDEX и запустить:

```bash
git add --pathspec-from-file=scripts/modeling_render/files.txt
python scripts/local_gates.py --skip-install
```

После commit: `python scripts/local_gates.py --only auth00 --auth00-target head --skip-install`.
Далее CI и coherent VM rollout по vm.md. Не использовать db205d8 как SHA патча.
Готовый PNG/ZIP публикуется только после полного API validation. CSV/JSON не
связан с renderer и сохранён. Исторические checksum manifests других ZIP имеют
свой scope, не пересчитываются. Agent не выполнял commit/push/VM/staging INDEX.

Проверено локально: шесть профильных гейтов, полный PGV13/14 CI procedure
(188 tests + 81 subtests; 434 print Jest; 18 typography; CP1252; typechecks
и обе web production builds), общий Jest 3729 PASS / 2 skipped, AUTH00 69 tests.
Все 12 представлений прошли HTTP-worker-download/replay с synthetic PNG.
Эта проверка не заменяет native Chromium/визуальную приёмку на CI/VM.
После нового rollout создать НОВЫЙ экспорт. Исторический failed документ
не должен самопроизвольно менять состояние.
AUTH00 INDEX parity PASS во временном INDEX; рабочий INDEX не изменён.
Полный список поставки — files.txt, проверка bytes — checksums.sha256.
