# Modeling CI hotfix — VM, 17.12.2026

Пакет применяется поверх 06ddad6a0cf819a01cbefecd73c07b889cedd4a4.
Меняется тестовый PNG fixture и AUTH00 fingerprint; runtime API/web/renderer,
SQL, ENV и Compose не меняются. Для этого hotfix пересборка и переключение
образов на VM не требуются. Команд VM, обращений к секретам не выполнялось.

После review, явного staging, commit/push тимлида дождаться зелёной матрицы
SVIS-08 на Linux и Windows. Rerun старого SHA не применяет исправленный файл.

Если предыдущий функциональный пакет Modeling PNG ещё не установлен,
первое функциональное обновление выполнить по полному действующему
регламенту docs/modeling-render/vm.md из 06ddad6 с новым согласованным SHA
после зелёного CI. Там по-прежнему требуется согласованный API/web/renderer
rollout и новая попытка экспорта; этот тестовый hotfix порядок не меняет.
