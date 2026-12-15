# EDA — 10 остановок /43 вкладки

| Остановка | Вкладка | Response endpoint | Existing view ID |
|---|---|---|---|
| descriptive | Таблица (`table`) | `/dataset/stats` | `eda.descriptive.stats` |
| descriptive | Гистограмма (`histogram`) | `/dataset/distribution` | `eda.descriptive.distribution.histogram` |
| descriptive | KDE (`kde`) | `/dataset/distribution` | `eda.descriptive.distribution.kde` |
| descriptive | Разброс (`scatter`) | `/dataset/distribution` | `eda.descriptive.distribution.scatter` |
| distribution | Гистограмма (`histogram`) | `/dataset/eda-distribution` | `eda.distribution.tests` |
| distribution | Плотность (`density`) | `/dataset/eda-distribution` | `eda.distribution.tests` |
| distribution | Q–Q (`qq`) | `/dataset/eda-distribution` | `eda.distribution.tests` |
| distribution | F(x) (`cdf`) | `/dataset/eda-distribution` | `eda.distribution.tests` |
| distribution | Тесты (`tests`) | `/dataset/eda-distribution` | `eda.distribution.tests` |
| correlation | ACF (`acf`) | `/dataset/eda-correlation` | `eda.correlation.acf_pacf` |
| correlation | PACF (`pacf`) | `/dataset/eda-correlation` | `eda.correlation.acf_pacf` |
| correlation | Таблица (`table`) | `/dataset/eda-correlation` | `eda.correlation.acf_pacf` |
| stationarity | Ряд и μ (`series`) | `/dataset/eda-stationarity` | `eda.stationarity.tests` |
| stationarity | Скользящее σ (`rolling_std`) | `/dataset/eda-stationarity` | `eda.stationarity.tests` |
| stationarity | p-значения (`pvalues`) | `/dataset/eda-stationarity` | `eda.stationarity.tests` |
| stationarity | Таблица (`tests`) | `/dataset/eda-stationarity` | `eda.stationarity.tests` |
| seasonality | FFT (`fft`) | `/dataset/eda-seasonality` | `eda.seasonality.spectrum` |
| seasonality | Периодограмма (`periodogram`) | `/dataset/eda-seasonality` | `eda.seasonality.spectrum` |
| seasonality | Фазовый профиль (`phase`) | `/dataset/eda-seasonality` | `eda.seasonality.spectrum` |
| seasonality | Кандидаты (`candidates`) | `/dataset/eda-seasonality` | `eda.seasonality.spectrum` |
| structural | Режимы (`regimes`) | `/dataset/eda-structural-breaks` | `eda.structural.breakpoints` |
| structural | CUSUM (`cusum`) | `/dataset/eda-structural-breaks` | `eda.structural.breakpoints` |
| structural | Чувствительность (`sensitivity`) | `/dataset/eda-structural-breaks` | `eda.structural.breakpoints` |
| structural | Сегменты (`segments`) | `/dataset/eda-structural-breaks` | `eda.structural.breakpoints` |
| structural | Кандидаты (`candidates`) | `/dataset/eda-structural-breaks` | `eda.structural.breakpoints` |
| ih | Рейтинг (`ranking`) | `/dataset/eda-ih` | `eda.ih.results` |
| ih | Карта метрик (`metrics`) | `/dataset/eda-ih` | `eda.ih.metrics_table` |
| ih | Синергия (`synergy`) | `/dataset/eda-ih` | `eda.ih.results` |
| ih | Условная карта (`conditional`) | `/dataset/eda-ih` | `eda.ih.conditional_map` |
| ih | Таблица (`table`) | `/dataset/eda-ih` | `eda.ih.results` |
| feature_select | Связь с Y (`association`) | `/dataset/eda-feature-selection` | `eda.feature_select.scores` |
| feature_select | Матрица (`matrix`) | `/dataset/eda-feature-selection` | `eda.feature_select.matrix` |
| feature_select | VIF (`vif`) | `/dataset/eda-feature-selection` | `eda.feature_select.scores` |
| feature_select | Granger (`granger`) | `/dataset/eda-feature-selection` | `eda.feature_select.scores` |
| feature_select | Решение (`decision`) | `/dataset/eda-feature-selection` | `eda.feature_select.scores` |
| validation_strategy | Схема folds (`folds`) | `/dataset/eda-validation-strategy` | `eda.validation_strategy.windows` |
| validation_strategy | Размер train (`train`) | `/dataset/eda-validation-strategy` | `eda.validation_strategy.windows` |
| validation_strategy | Альтернативы (`alternatives`) | `/dataset/eda-validation-strategy` | `eda.validation_strategy.windows` |
| validation_strategy | Таблица (`table`) | `/dataset/eda-validation-strategy` | `eda.validation_strategy.windows` |
| model_matrix | Матрица (`matrix`) | `/dataset/eda-model-matrix` | `eda.model_matrix.applicability` |
| model_matrix | Семейства (`families`) | `/dataset/eda-model-matrix` | `eda.model_matrix.applicability` |
| model_matrix | Shortlist (`shortlist`) | `/dataset/eda-model-matrix` | `eda.model_matrix.applicability` |
| model_matrix | Детали (`details`) | `/dataset/eda-model-matrix` | `eda.model_matrix.applicability` |
