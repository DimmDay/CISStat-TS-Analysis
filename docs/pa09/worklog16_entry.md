<!-- PA09-DELETE-REFRESH-20261228 -->
## Task ID: PA-09 — удаление исследований без потери результата, 28.12.2026

База production/CI 09712b7080e2599ac6aab159171323b0042558fd.
Оператор: после удаления превышения над 20 оставшиеся записи не исчезают,
ошибка не видна. Диагностика: один run уже скрыт сервером; другой имеет
render/uncertain и обоснованный409. Ни удержания, ни CU не сбрасывались.

Воспроизведены RED: потеря pending dialog при focus/эквивалентном auth/me,
потеря результата DELETE при параллельном overview refresh, закрытие диалога
до отображения409. Исправлены AdminResearchScreen и PersonalAccountRuns:
same-context refresh сохраняет mount/команду; список перечитывается после
успеха; ошибки остаются в диалоге; unknown replay блокируется до проверки.
Удаление не требует предварительного UI-чтения текущего датасета.

Контроль: 23→20→0 через реальный PostgreSQL/ADMIN/MFA/CSRF; полный Jest3848 PASS,
2 skips;60 targeted UI PASS;8 built-page browser PASS (обе оболочки,
320/1440, light/dark, delayed DELETE/focus, protected409). Оба Next build PASS.
Остальные gates/границы: docs/pa09/validation.md, scripts/pa09/protocols/.

API/runtime/DTO/SQL/права/worker guards не менялись;298 API/302 bindings/694
entries, route delta пуст. Native auth19 автоматически включает PA09 case.
AUTH00 обновлён по fingerprints/review. Журнал дополнен append-only.
После CI нужен coherent релиз трёх образов по docs/pa09/vm-release.md.
Commit/push, deploy/recovery и чтение секретов агент не выполнял.
