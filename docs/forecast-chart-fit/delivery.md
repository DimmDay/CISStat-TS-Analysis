# Поставка Forecast chart fit

ZIP применяется поверх чистой базы 93fabf47a73a022e0a0cb6d15c970f4758be7152.
Полный состав: scripts/forecast_chart_fit/files.txt.

```bash
git add --pathspec-from-file=scripts/forecast_chart_fit/files.txt
python scripts/local_gates.py --skip-install
```

Существующий svis-modeling включает новые Python/Jest регрессии.
Native svis-sheet-native включает обновлённый oracle Forecasting: у графика
Прогноз не допускается overflow ни в одном из трёх профилей, проверяется
полноширинный SVG из общего ForecastChart вместо увеличения screen SVG.

Обязательны штатные Node22/npm ci, обе web production сборки и native CI.
Локальные ограничения и фактически пройденные проверки см. verification.json.
VM-порядок/команды: docs/forecast-chart-fit/vm.md.
