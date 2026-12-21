# Поставка Forecast native oracle fix

ZIP применяется поверх чистой базы 8559648 (HEAD «Forecast chart landscape
reflow — 21.12.2026»). Полный состав: scripts/forecast_oracle_fix/files.txt.

```bash
git add --pathspec-from-file=scripts/forecast_oracle_fix/files.txt
python scripts/local_gates.py --skip-install --with-svis-sheet-native
```

(локально без постоянного браузера: `--only` по одному; нативный гейт требует
`CISSTAT_TEST_CHROMIUM_PATH` на установленный Chromium)

Существующий svis-modeling включает новый Python-регресс
tests.unit.test_forecast_oracle_fix. Native svis-sheet-native включает
исправленный оракул Forecasting: legacy-диагностика берёт точный screen_svg
из frozen snapshot (наличие обязательна) и утверждает историческую подпись
«два album RED при portrait PASS»; компактный figure-landscape честно
отказывает листу любого вида (включая график Прогноз), отказ на A4 — всегда
FAIL; компактный отказ графика охраняется guard'ом реального полноширинного
reflow-графика (не unwired placeholder, не screen SVG).

Обязательны штатные Node22/npm ci, обе web production сборки и native CI.
Локальные ограничения и фактически пройденные проверки см. verification.json.
Изменения образов на VM НЕ требуются: изменён только тестовый оракул,
используемый CI/гейтами (chromium устанавливается штатно
`node node_modules/playwright-core/cli.js install --with-deps chromium`).
