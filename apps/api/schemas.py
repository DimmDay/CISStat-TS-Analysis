# apps/api/schemas.py
"""
Pydantic-схемы запросов/ответов. Форма ответов передаёт структуру,
которую реально возвращают app/core/passport.py и app/validation/regularity.py
(мы её проверяли построчно за этот разговор) -- не выдумана заново.
"""
from typing import Annotated, Any, Dict, List, Literal, Optional, Union
from pydantic import BaseModel, ConfigDict, Field


class SeriesPoint(BaseModel):
    date: str
    value: Optional[float] = None


class PassportRequest(BaseModel):
    series: List[SeriesPoint] = Field(..., min_length=1)
    target_col: Optional[str] = None


class PassportResponse(BaseModel):
    # Соответствует ключам, которые реально возвращает calculate_ts_passport:
    # freq, stationarity, determinism, autocorrelation, normality, trend,
    # correlations, seasonality, seasonal_periods, hurst, fft, periodogram,
    # wavelet, basic_stats, timestamp (+ error_log при передаче).
    freq: Optional[Dict[str, Any]] = None
    stationarity: Optional[Dict[str, Any]] = None
    determinism: Optional[Dict[str, Any]] = None
    autocorrelation: Optional[Dict[str, Any]] = None
    normality: Optional[Dict[str, Any]] = None
    trend: Optional[Dict[str, Any]] = None
    correlations: Optional[Dict[str, Any]] = None
    seasonality: Optional[Dict[str, Any]] = None
    seasonal_periods: Optional[Dict[str, Any]] = None
    hurst: Optional[Dict[str, Any]] = None
    fft: Optional[Dict[str, Any]] = None
    periodogram: Optional[Dict[str, Any]] = None
    wavelet: Optional[Dict[str, Any]] = None
    basic_stats: Optional[Dict[str, Any]] = None
    timestamp: Optional[str] = None
    error: Optional[str] = None


class RegularityRequest(BaseModel):
    series: List[SeriesPoint] = Field(..., min_length=1)
    entity_col: Optional[str] = None
    gap_threshold_multiplier: float = 1.5


class RegularityResponse(BaseModel):
    gaps_count: int
    freq_info: Dict[str, Any]
    error: Optional[str] = None


class PreviewData(BaseModel):
    """Предпросмотр данных: первые и последние 5 строк."""
    head: List[List[str]] = Field(..., description="Первые 5 строк (включая заголовки)")
    tail: List[List[str]] = Field(..., description="Последние 5 строк")

class ColumnInfoOut(BaseModel):
    """Техническая информация по колонке -- секция «Техническая информация»
    контракта вкладки «Загрузка» (см. TsAnalysisUpload.tsx)."""
    name: str
    dtype: str
    type_icon: str = Field(..., description="numeric | datetime | categorical | text")
    non_null: int
    nulls: int
    unique: int


class ValidationTypeProfileOut(ColumnInfoOut):
    """Профиль dtype с результатом сверки с пользовательским эталоном."""
    expected_type: Optional[str] = None
    validation_status: Literal["matched", "mismatch", "profile"] = "profile"
    violations: Optional[int] = None


class QualityTeaserOut(BaseModel):
    """Только счётчики -- содержательный анализ проблем качества живёт в
    модуле «Валидация», не здесь (по контракту вкладки «Загрузка")."""
    cols_with_missing: int
    cols_with_outliers: int
    rows_total: int
    duplicates: int
    missing_cols: List[str]
    outlier_cols: List[str]


class UploadResponse(BaseModel):
    """Ответ на загрузку файла."""
    dataset_id: str = Field(..., description="Уникальный идентификатор датасета")
    name: str = Field(..., description="Имя файла")
    rows: int = Field(..., description="Количество строк")
    columns: int = Field(..., description="Количество колонок")
    preview: PreviewData = Field(..., description="Предпросмотр данных")
    columns_info: Optional[List[ColumnInfoOut]] = Field(
        None, description="Тех. информация по каждой колонке (dtype/nulls/unique)"
    )
    quality: Optional[QualityTeaserOut] = Field(
        None, description="Предварительная оценка качества (только счётчики)"
    )
    size_label: Optional[str] = Field(None, description="Размер файла (KB/MB) — для UI")
    parse_warnings: List[str] = Field(
        default_factory=list,
        description="Технические флаги парсинга (кодировка, неверно определённый заголовок) -- пункт 7 контракта вкладки «Загрузка»",
    )
    source_kind: str = Field(
        "",
        description="SVIS-05: честное происхождение 'file'|'db'|'demo' (SVIS-02 DatasetInfo); '' -- legacy-документы без маркировки, экран показывает честное «источник не зафиксирован»",
    )
    source_description: str = Field(
        "",
        description="SVIS-05: каноническое безопасное описание источника (без DSN/SQL/локальных путей; имя файла не выдаётся за первоисточник)",
    )
    error: Optional[str] = Field(None, description="Ошибка при загрузке")


# ── UPLOAD-DB-4 (spec_database_plan.md, фаза B): API-контракт сервисов
# «Загрузка → База данных (SQL)». Два профиля подключения --
# дискриминированный union по db_type (архитектурное решение 3 плана):
# серверные креды (4 СУБД) и embedded-путь (DuckDB/SQLite). Канонические
# id -- реестр коннекторов app/data/db_connectors.py (Фаза A); алиасы
# ("Postgres Pro", "MariaDB", ...) -- UI-удобство форм UPLOAD-DB-5, API
# принимает только канонические id (строгий контракт OpenAPI).


class ServerDbCredentials(BaseModel):
    """Профиль подключения к СЕРВЕРНОЙ СУБД (PostgreSQL/Postgres Pro,
    ClickHouse, MS SQL Server, MySQL/MariaDB).

    Safe-дефолты фазы B: ssl=False (паритет legacy-прототипа, находка D3);
    port None → default_port реестра (5432/8123/1433/3306). Пароль живёт
    только в теле запроса: в URL соединения он не попадает (D4, ядро
    Фазы A), в ответах/трассе маскируется."""

    model_config = ConfigDict(extra="forbid")

    db_type: Literal["postgresql", "clickhouse", "mssql", "mysql"] = Field(
        ..., description="Канонический id реестра коннекторов"
    )
    host: str = Field(..., min_length=1, description="Хост сервера")
    port: Optional[int] = Field(
        None, ge=1, le=65535,
        description="Порт (None → default_port реестра)",
    )
    database: str = Field(..., min_length=1, description="Имя базы данных")
    user: str = Field(..., description="Имя пользователя")
    password: str = Field(..., description="Пароль (в URL соединения не попадает — D4)")
    ssl: bool = Field(
        False,
        description="TLS-подключение (D3: PG sslmode / CH secure / MSSQL Encrypt / MySQL ssl; safe-дефолт False)",
    )


class EmbeddedDbSource(BaseModel):
    """Профиль ВСТРОЕННОЙ СУБД (DuckDB/SQLite) -- вторая ветка union.

    Путь на серверной ФС (скоуп-решение S3: drag-and-drop .duckdb/.parquet
    вне v1). DuckDB дополнительно читает Parquet/CSV прямым SELECT без
    сервера (допустимые расширения валидируются ядром Фазы A)."""

    model_config = ConfigDict(extra="forbid")

    db_type: Literal["duckdb", "sqlite"] = Field(
        ..., description="Канонический id реестра коннекторов"
    )
    path: str = Field(
        ..., min_length=1,
        description="Путь к файлу на серверной ФС (.db/.sqlite/.duckdb/.parquet/.csv)",
    )


DbConnection = Annotated[
    Union[ServerDbCredentials, EmbeddedDbSource],
    Field(discriminator="db_type"),
]


class DbTestRequest(BaseModel):
    """Тело пробы подключения («Тест»): один профиль -- union."""

    connection: DbConnection


class DbTestResponse(BaseModel):
    """Ответ пробы: ok + факты (контракт плана: ok/db_type/server_version/
    latency_ms) + маскированная причина отказа.

    ok=False -- честный отрицательный результат пробы (транспорт/креды/
    драйвер/файл); контрактные нарушения -- HTTP 422. server_version --
    результат version_probe реестра (SELECT version() -- вендор-детекция
    PG-семейства, UPLOAD-DB-8); None -- у СУБД без probe (embedded)."""

    ok: bool
    db_type: str = Field(..., description="Канонический id реестра коннекторов")
    server_version: Optional[str] = Field(
        None, description="Версия/вендор сервера (version_probe реестра)"
    )
    latency_ms: Optional[int] = Field(
        None, ge=0, description="Длительность успешной пробы, мс"
    )
    error: Optional[str] = Field(
        None, description="Маскированная причина отказа (ok=False; D4)"
    )


class DbLoadRequest(BaseModel):
    """Тело загрузки БД-датасета: профиль union + SQL-запрос чтения
    (проходит read-only guard ядра -- только SELECT/WITH) + желаемый
    лимит строк (жёстко ограничен env UPLOAD_DB_ROW_LIMIT, дефолт
    1 000 000 -- скоуп-решение S4)."""

    connection: DbConnection
    sql: str = Field(
        ..., min_length=1,
        description="SQL-запрос чтения (SELECT/WITH; DML/DDL/мультистейтмент отклоняются guard'ом — 422)",
    )
    row_limit: Optional[int] = Field(
        None, ge=1,
        description="Лимит строк выборки (None → env-потолок UPLOAD_DB_ROW_LIMIT, S4)",
    )


class DerivedColumnOut(BaseModel):
    """Метаданные ОДНОЙ производной колонки сессии -- запись реестра
    происхождения (PROGR-24-ORIGIN-A). Поля -- зеркало
    session.derived_columns[name]: остановка-источник, человекочитаемое
    описание происхождения (метод/операция/исходные колонки) и метка
    времени регистрации."""

    column: str = Field(..., description="Имя производной колонки")
    stage: str = Field(..., description="Остановка-источник (stage регистрации)")
    source: str = Field(..., description="Человекочитаемое описание происхождения")
    created_at: str = Field(..., description="Метка времени регистрации (ISO 8601, UTC)")


class DatasetDerivedColumnsResponse(BaseModel):
    """Read-only реестр производных колонок сессии, пересечённый с
    фактическими колонками датафрейма (задача DATASET-VIEW-EDITOR-1,
    2026-10-16, проект решения в worklog10.md).

    Источник истины -- session.derived_columns (PROGR-24-ORIGIN-A,
    derived_columns_in_frame): реестр append-only, запись о колонке,
    удалённой мимо реестра, в ответ НЕ попадает (область определяется
    фактом присутствия в датафрейме). Старые сессии/свежая загрузка без
    реестра -- columns: [] (честное отсутствие, задокументированная
    совместимость column_origin.py).

    Эндпоинт СТРОГО read-only: строки НЕ отдаёт (источник строк --
    GET /dataset/rows, читающий живой session.dataframe); ни touch, ни
    save, ни set_dataframe -- мутационная безопасность пинится тестом."""

    columns: List[DerivedColumnOut] = Field(
        ..., description="Производные колонки, отсортированные по created_at"
    )
    total: int = Field(..., ge=0, description="Число производных колонок (== len(columns))")


class DatasetDerivedColumnsDeleteRequest(BaseModel):
    """Запрос сохранения удаления добавленных (производных) колонок из
    «Редактора датасета» (дефект-репорт к DATASET-VIEW-EDITOR-1,
    2026-10-16: кнопка «Сохранить» справа от «Вернуть все колонки»).

    ``columns`` -- имена колонок, скрытых в редакторе (очередь удаления):
    принимаются ТОЛЬКО добавленные колонки, присутствующие в датафрейме
    (реестр ∩ кадр, derived_columns_in_frame). Исходные (канонические)
    колонки НЕ удаляемы -- 422, датасет не мутирует (гарантия безопасности
    источника данных, пинится tests/api/test_dataset_derived_columns_delete.py)."""

    columns: List[str] = Field(
        ...,
        description="Имена добавленных (производных) колонок к удалению",
    )


class DatasetDerivedColumnsDeleteResponse(BaseModel):
    """Ответ сохранения удаления: факт (что удалено) и новое состояние
    реестра производных колонок (сколько осталось). Строки НЕ отдаёт --
    источник строк по-прежнему GET /dataset/rows, читающий уже
    обновлённый session.dataframe."""

    deleted: List[str] = Field(
        ...,
        description="Фактически удалённые имена колонок (дубли запроса схлопнуты, порядок запроса сохранён)",
    )
    remaining_total: int = Field(
        ...,
        ge=0,
        description="Число добавленных колонок, оставшихся в датасете после удаления (реестр ∩ кадр)",
    )


class DatasetRowsResponse(BaseModel):
    """Окно строк ПОЛНОГО датасета -- вкладка «Весь датасет» остановки
    «Превью датасета» (UI-UPLOAD-FULL-1, 2026-10-14, постановка тимлида).

    Пагинация поверх session.dataframe: фронт запрашивает окна строк по
    мере прокрутки (виртуализация), поэтому ответ НЕ содержит весь
    датасет целиком -- только окно [offset, offset+limit) и честные
    счётчики, по которым фронт размечает ползунок на все total_rows.

    Представление ячеек -- ТОТ ЖЕ str(cell), что и в превью UploadResponse
    (паритет значений вкладок «Превью» и «Весь датасет», включая NaN --
    'nan' -- и None -- 'None')."""

    columns: List[str] = Field(..., description="Названия колонок в порядке датафрейма")
    rows: List[List[str]] = Field(..., description="Строки окна, строковое представление ячеек (как в превью)")
    offset: int = Field(..., ge=0, description="Смещение первого ряда окна от начала датасета")
    limit: int = Field(..., ge=1, description="Запрошенный размер окна")
    total_rows: int = Field(..., description="Всего строк в датасете (разметка ползунка)")
    returned: int = Field(..., description="Фактическое число строк в окне")
    has_more: bool = Field(..., description="Есть ли строки датасета после окна")


class ColumnStatsValues(BaseModel):
    mean: float
    median: float
    std: float
    skewness: Optional[float] = Field(None, description="Недоступно при N < 3")
    kurtosis: Optional[float] = Field(None, description="Недоступно при N < 4")
    q1: float
    q3: float
    iqr: float
    distribution_hint: str = Field(
        ..., description="Грубая эвристика по skew/kurtosis (не замена KS-теста в «Моделировании»)"
    )


class ColumnStatsOut(BaseModel):
    """Описательная статистика по числовой колонке -- пункт 4 контракта
    вкладки «Загрузка». Реальный расчёт (pandas/scipy) над полным
    столбцом, хранящимся в AnalysisSession, а не над превью.

    Колонка МОЖЕТ не иметь статистики (реальные данные часто разрежены --
    например, панельные цены ФАО по странам/годам) -- в этом случае
    stats=None, а non_null_count честно объясняет почему, вместо того
    чтобы колонка тихо пропадала из ответа без объяснения."""
    name: str
    non_null_count: int
    stats: Optional[ColumnStatsValues] = None


class DatasetStatsResponse(BaseModel):
    columns: List[ColumnStatsOut]
    min_non_null_for_stats: int = Field(2, description="Порог непустых значений, ниже которого статистика не считается")


class UnitDeclaration(BaseModel):
    """Декларация единиц в XOR-форме SVIS-01/§5.1: ровно одно из
    {value}|{reason}. Переносится с экран из доверенного слоя
    scientific_dataset_meta.column_units (SVIS-02): единицы НЕ выводятся
    из значений колонки; отсутствие декларации -- честная причина
    ("unknown"), не выдуманное значение. SVIS-05. Определение поднято
    выше value-конвертов EDA (SVIS-07): seasonality/structural/
    stationarity/distribution несут units для value-осей."""
    value: Optional[str] = Field(None, description="Единицы, заданные аналитиком (XOR с reason)")
    reason: Optional[str] = Field(
        None,
        description="Честная причина отсутствия (закрытый набор SP_UNIT_REASON_TOKENS SVIS-01)",
    )


class EdaCorrelationPoint(BaseModel):
    lag: int
    value: float
    confidence_lower: float
    confidence_upper: float
    significant: bool


class DatasetEdaCorrelationResponse(BaseModel):
    """ACF/PACF-профиль одного исследуемого временного ряда."""
    column: str
    applicable: bool
    reason: Optional[str] = None
    n_observations: int
    missing_count: int
    requested_max_lags: int
    max_lag: int
    alpha: float
    order_source: Literal["time_column", "row_order"]
    order_column: Optional[str] = None
    order_warning: Optional[str] = None
    frequency: Optional[str] = None
    # SVIS-07: факты метода движка (bounds/alpha/method) -- экран
    # подписывает уровень ДИ из фактического alpha, не «95%»;
    # legacy-ответы без фактов -- честное None.
    acf_method: Optional[str] = Field(None, description="Факт метода ACF движка (например fft)")
    pacf_method: Optional[str] = Field(None, description="Факт метода PACF движка (например ywm)")
    ci_basis: Optional[str] = Field(None, description="Базис доверительных интервалов (например statsmodels_confint)")
    acf: List[EdaCorrelationPoint] = Field(default_factory=list)
    pacf: List[EdaCorrelationPoint] = Field(default_factory=list)
    significant_acf_lags: List[int] = Field(default_factory=list)
    significant_pacf_lags: List[int] = Field(default_factory=list)
    ljung_box_lag: Optional[int] = None
    ljung_box_pvalue: Optional[float] = None
    is_white_noise: Optional[bool] = None
    suggested_p: Optional[int] = None
    suggested_q: Optional[int] = None


class EdaIhFeatureOut(BaseModel):
    feature: str
    kind: Literal["numeric", "categorical", "lag"]
    dtype: str
    n_observations: int
    r: float
    r_adjusted: float
    mi: float
    h_x: float
    h_y: float
    n_bins_x: int
    n_bins_y: int
    permutation_baseline: float
    p_value: float
    q_value: float
    significant: bool
    error: Optional[str] = None


class EdaIhSynergyOut(BaseModel):
    pair: str
    feature_1: str
    feature_2: str
    r_1: float
    r_2: float
    r_combined: float
    incremental_gain: float
    interaction_delta: float


class EdaIhConditionalRow(BaseModel):
    x_bin: str
    values: List[float]


class DatasetEdaIhResponse(BaseModel):
    column: str
    applicable: bool
    reason: Optional[str] = None
    n_observations: int
    features_analyzed: int
    sharpness: float
    min_samples: int
    top_k: int
    max_lag: int
    permutations: int
    target_entropy: Optional[float] = None
    target_bins: int
    order_source: Literal["time_column", "row_order"]
    order_column: Optional[str] = None
    order_warning: Optional[str] = None
    frequency: Optional[str] = None
    lag_features_included: bool
    results: List[EdaIhFeatureOut] = Field(default_factory=list)
    synergies: List[EdaIhSynergyOut] = Field(default_factory=list)
    conditional_feature: Optional[str] = None
    conditional_x_bins: List[str] = Field(default_factory=list)
    conditional_y_bins: List[str] = Field(default_factory=list)
    conditional_matrix: List[EdaIhConditionalRow] = Field(default_factory=list)
    # SVIS-07: факты метода IH и знаменатели условной карты (нормировка
    # normalize="index" теряет N строк); NaN-бины названы явно -- пропуски
    # не выглядят категорией данных. Legacy -- честные пустые значения.
    estimator: Optional[str] = Field(None, description="Факт оценщика IH (binned_mutual_information)")
    baseline_method: Optional[str] = Field(None, description="Факт baseline (permutation)")
    fdr_method: Optional[str] = Field(None, description="Факт поправки множественности p→q (benjamini_hochberg)")
    conditional_row_counts: List[int] = Field(default_factory=list, description="Знаменатель каждой строки условной карты (наблюдений)")
    conditional_missing_bins: List[str] = Field(default_factory=list, description="Метки NaN-бинов условной карты (пропуски)")
    recommendations: List[str] = Field(default_factory=list)


class EdaSpectrumPoint(BaseModel):
    frequency: float
    period: float
    amplitude: Optional[float] = None
    power: Optional[float] = None
    is_peak: bool


class EdaSeasonalityCandidateOut(BaseModel):
    rank: int
    period: float
    period_rounded: int
    frequency: float
    amplitude: float
    power: float
    power_share: float
    prominence: float
    spectral_snr: float
    autocorrelation: float
    seasonal_strength: float
    cycles: float
    confirmed: bool
    calendar_hint: Optional[str] = None
    harmonic_of: Optional[float] = None


class EdaSeasonalityPhasePoint(BaseModel):
    phase: int
    mean: float
    lower: float
    upper: float
    count: int


class DatasetEdaSeasonalityResponse(BaseModel):
    """Спектральный и фазовый профиль одного равномерного временного ряда."""
    column: str
    applicable: bool
    reason: Optional[str] = None
    n_observations: int
    missing_count: int
    min_cycles: int
    max_candidates: int
    max_period: Optional[float] = None
    detrend: Literal["linear"]
    window: Literal["hann"]
    order_source: Literal["time_column", "row_order"]
    order_column: Optional[str] = None
    order_warning: Optional[str] = None
    frequency: Optional[str] = None
    spectral_entropy: Optional[float] = None
    dominant_period: Optional[float] = None
    dominant_strength: Optional[float] = None
    confirmed_periods: int
    fft: List[EdaSpectrumPoint] = Field(default_factory=list)
    periodogram: List[EdaSpectrumPoint] = Field(default_factory=list)
    candidates: List[EdaSeasonalityCandidateOut] = Field(default_factory=list)
    phase_period: Optional[int] = None
    phase_profile: List[EdaSeasonalityPhasePoint] = Field(default_factory=list)
    # SVIS-07: факт базиса границ фазового профиля (±1,96·SE движка) --
    # границы подписаны честно, не захардкоженными «95%» именами;
    # units -- исходные единицы признака (доверенный слой SVIS-02) для
    # value-оси фазового профиля. Legacy -- честные отсутствие/unknown.
    phase_ci_basis: Optional[str] = Field(None, description="Базис границ фаз (normal_1_96_se)")
    units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Исходные единицы признака (доверенный слой SVIS-02, XOR SVIS-01)",
    )
    recommendations: List[str] = Field(default_factory=list)


class EdaStationarityTestOut(BaseModel):
    id: Literal[
        "adf_level",
        "adf_trend",
        "kpss_level",
        "kpss_trend",
        "pp",
        "zivot_andrews",
    ]
    label: str
    null_hypothesis: str
    alternative_hypothesis: str
    available: bool
    statistic: Optional[float] = None
    p_value: Optional[float] = None
    lags: Optional[int] = None
    reject_null: Optional[bool] = None
    supports_stationarity: Optional[bool] = None
    critical_values: Dict[str, float] = Field(default_factory=dict)
    note: Optional[str] = None


class EdaStationarityRollingPointOut(BaseModel):
    index: int
    label: Optional[str] = None
    value: float
    rolling_mean: Optional[float] = None
    rolling_std: Optional[float] = None


class DatasetEdaStationarityResponse(BaseModel):
    """Комплементарные unit-root тесты и скользящие диагностики ряда."""
    column: str
    applicable: bool
    reason: Optional[str] = None
    n_observations: int
    missing_count: int
    min_observations: int = 30
    alpha: float
    requested_rolling_window: int
    rolling_window: int
    consensus: Optional[Literal[
        "stationary",
        "trend-stationary",
        "non-stationary",
        "inconclusive",
    ]] = None
    recommendation: Optional[str] = None
    order_source: Literal["time_column", "row_order"]
    order_column: Optional[str] = None
    order_warning: Optional[str] = None
    frequency: Optional[str] = None
    breakpoint_index: Optional[int] = None
    breakpoint_label: Optional[str] = None
    # SVIS-07: units -- исходные единицы признака (доверенный слой
    # SVIS-02) для value-осей «Ряд и μ»/«Скользящее σ». Legacy -- unknown.
    units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Исходные единицы признака (доверенный слой SVIS-02, XOR SVIS-01)",
    )
    tests: List[EdaStationarityTestOut] = Field(default_factory=list)
    rolling: List[EdaStationarityRollingPointOut] = Field(default_factory=list)
    rolling_sampled: bool = False
    rolling_original_count: int
    recommendations: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class EdaDistributionTestOut(BaseModel):
    id: Literal["shapiro", "jarque_bera", "lilliefors"]
    label: str
    available: bool
    statistic: Optional[float] = None
    p_value: Optional[float] = None
    adjusted_p_value: Optional[float] = None
    reject_normality: Optional[bool] = None
    n_used: Optional[int] = None
    calibration: Optional[Literal["standard", "monte_carlo", "asymptotic", "table"]] = None
    note: Optional[str] = None


class EdaDistributionHistogramBinOut(BaseModel):
    x0: float
    x1: float
    count: int
    density: float
    normal_expected_count: float


class EdaDistributionDensityPointOut(BaseModel):
    x: float
    empirical: float
    normal: float


class EdaDistributionQqPointOut(BaseModel):
    theoretical: float
    observed: float
    reference: float


class EdaDistributionCdfPointOut(BaseModel):
    x: float
    empirical: float
    normal: float


class DatasetEdaDistributionResponse(BaseModel):
    """Форма распределения, тесты нормальности и графические диагностики."""
    column: str
    applicable: bool
    reason: Optional[str] = None
    n_observations: int
    missing_count: int
    min_observations: int = 8
    alpha: float
    requested_bins: int
    bins: int
    is_discrete: bool
    unique_count: int
    mean: Optional[float] = None
    median: Optional[float] = None
    std: Optional[float] = None
    q1: Optional[float] = None
    q3: Optional[float] = None
    iqr: Optional[float] = None
    mad: Optional[float] = None
    skewness: Optional[float] = None
    excess_kurtosis: Optional[float] = None
    shape_label: str
    normality_applicable: bool
    normality_status: Literal["compatible", "departed", "inconclusive", "not_applicable"]
    qq_r: Optional[float] = None
    qq_slope: Optional[float] = None
    qq_intercept: Optional[float] = None
    # SVIS-07: units -- исходные единицы признака (доверенный слой
    # SVIS-02) для value-осей гистограммы/Q–Q. Legacy -- unknown.
    units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Исходные единицы признака (доверенный слой SVIS-02, XOR SVIS-01)",
    )
    tests: List[EdaDistributionTestOut] = Field(default_factory=list)
    histogram: List[EdaDistributionHistogramBinOut] = Field(default_factory=list)
    density: List[EdaDistributionDensityPointOut] = Field(default_factory=list)
    qq: List[EdaDistributionQqPointOut] = Field(default_factory=list)
    cdf: List[EdaDistributionCdfPointOut] = Field(default_factory=list)
    recommendation: Optional[str] = None
    recommendations: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class EdaStructuralCusumOut(BaseModel):
    statistic: Optional[float] = None
    p_value: Optional[float] = None
    reject_stability: Optional[bool] = None
    # SVIS-07: факт уровня критических границ (5%); legacy -- честное None.
    level: Optional[float] = Field(None, description="Уровень критических границ CUSUM (например 0.05)")
    critical_values: Dict[str, float] = Field(default_factory=dict)


class EdaStructuralCandidateOut(BaseModel):
    rank: int
    index: int
    label: Optional[str] = None
    level_change: float
    standardized_level_change: float
    slope_before: float
    slope_after: float
    slope_change: float
    rss_gain: float
    chow_statistic: float
    p_value: float
    adjusted_p_value: Optional[float] = None
    chow_reject_stability: Optional[bool] = None
    stability_support: float
    supported: bool


class EdaStructuralSegmentOut(BaseModel):
    id: int
    start_index: int
    end_index: int
    start_label: Optional[str] = None
    end_label: Optional[str] = None
    n_observations: int
    mean: float
    std: float
    slope: float


class EdaStructuralSeriesPointOut(BaseModel):
    index: int
    label: Optional[str] = None
    value: float
    fitted: float
    segment_id: int


class EdaStructuralCusumPointOut(BaseModel):
    index: int
    label: Optional[str] = None
    value: float
    upper: float
    lower: float


class EdaStructuralSensitivityPointOut(BaseModel):
    penalty_multiplier: float
    index: int
    label: Optional[str] = None


class DatasetEdaStructuralBreaksResponse(BaseModel):
    """Глобальная стабильность, локализация режимов и чувствительность."""
    column: str
    applicable: bool
    reason: Optional[str] = None
    n_observations: int
    missing_count: int
    min_observations: int = 60
    alpha: float
    requested_min_segment: int
    min_segment: int
    requested_penalty_multiplier: float
    penalty_multiplier: float
    penalty_value: Optional[float] = None
    max_breaks: int
    jump: int
    model: Literal["piecewise_linear"]
    status: Literal["breaks_detected", "candidates_only", "global_instability", "stable", "not_applicable"]
    break_count: int
    supported_count: int
    order_source: Literal["time_column", "row_order"]
    order_column: Optional[str] = None
    order_warning: Optional[str] = None
    frequency: Optional[str] = None
    # SVIS-07: факт поправки Холма для p кандидатов; units -- исходные
    # единицы признака (доверенный слой SVIS-02) для value-оси «Режимы».
    p_adjust_method: Optional[str] = Field(None, description="Факт поправки множественности (holm)")
    units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Исходные единицы признака (доверенный слой SVIS-02, XOR SVIS-01)",
    )
    cusum: EdaStructuralCusumOut
    candidates: List[EdaStructuralCandidateOut] = Field(default_factory=list)
    segments: List[EdaStructuralSegmentOut] = Field(default_factory=list)
    series: List[EdaStructuralSeriesPointOut] = Field(default_factory=list)
    cusum_path: List[EdaStructuralCusumPointOut] = Field(default_factory=list)
    sensitivity: List[EdaStructuralSensitivityPointOut] = Field(default_factory=list)
    series_sampled: bool = False
    series_original_count: int
    cusum_sampled: bool = False
    recommendation: Optional[str] = None
    recommendations: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class EdaFeatureCorrelationCellOut(BaseModel):
    row: str
    column: str
    pearson: float
    spearman: float


class EdaFeatureItemOut(BaseModel):
    name: str
    n_observations: int
    pearson: float
    spearman: float
    vif: Optional[float] = None
    vif_infinite: bool
    max_abs_predictor_correlation: float
    granger_available: bool
    best_granger_lag: Optional[int] = None
    granger_p_value: Optional[float] = None
    granger_adjusted_p_value: Optional[float] = None
    granger_significant: bool
    decision: Literal["keep", "review", "low_signal"]
    decision_reason: str


class EdaFeatureGrangerPointOut(BaseModel):
    feature: str
    lag: int
    f_statistic: float
    p_value: float
    adjusted_p_value: float
    significant: bool


class EdaFeatureCorrelationPairOut(BaseModel):
    first: str
    second: str
    correlation: float


class EdaFeatureExcludedOut(BaseModel):
    name: str
    reason: str


class DatasetEdaFeatureSelectionResponse(BaseModel):
    column: str
    applicable: bool
    applicability_status: Literal["applicable", "not_required", "requires_preprocessing", "not_applicable"]
    reason: Optional[str] = None
    n_observations: int
    min_observations: int
    numeric_candidates: int
    analyzed_features: int
    alpha: float
    requested_max_lag: int
    max_lag: int
    correlation_threshold: float
    vif_threshold: float
    difference_order: Literal[0, 1]
    granger_n_observations: int
    granger_available: bool
    granger_reason: Optional[str] = None
    order_source: Literal["time_column", "row_order"]
    order_column: Optional[str] = None
    order_warning: Optional[str] = None
    frequency: Optional[str] = None
    correlation_matrix: List[EdaFeatureCorrelationCellOut] = Field(default_factory=list)
    features: List[EdaFeatureItemOut] = Field(default_factory=list)
    granger: List[EdaFeatureGrangerPointOut] = Field(default_factory=list)
    high_correlation_pairs: List[EdaFeatureCorrelationPairOut] = Field(default_factory=list)
    excluded_features: List[EdaFeatureExcludedOut] = Field(default_factory=list)
    kept_features: List[str] = Field(default_factory=list)
    review_features: List[str] = Field(default_factory=list)
    low_signal_features: List[str] = Field(default_factory=list)
    # SVIS-07: факт поправки множественности Granger (fdr_bh движка);
    # Granger недоступен -- честное None.
    granger_fdr_method: Optional[str] = Field(None, description="Факт поправки q-значений Granger (fdr_bh)")
    recommendation: Optional[str] = None
    recommendations: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class EdaValidationFoldOut(BaseModel):
    fold: int
    train_start: int
    train_end: int
    train_size: int
    gap_start: Optional[int] = None
    gap_end: Optional[int] = None
    gap_size: int
    test_start: int
    test_end: int
    test_size: int
    train_start_label: Optional[str] = None
    train_end_label: Optional[str] = None
    test_start_label: Optional[str] = None
    test_end_label: Optional[str] = None


class EdaValidationAlternativeOut(BaseModel):
    strategy: Literal["expanding", "sliding", "single"]
    label: str
    suitable: bool
    required_observations: int
    reason: str


class DatasetEdaValidationStrategyResponse(BaseModel):
    column: str
    applicable: bool
    reason: Optional[str] = None
    strategy: Literal["expanding", "sliding", "single"]
    horizon: int
    requested_splits: int
    effective_splits: int
    gap: int
    train_window: int
    min_train_observations: int
    n_observations: int
    missing_count: int
    required_observations: int
    initial_train_size: int
    unused_observations: int
    test_coverage: float
    order_source: Literal["time_column", "row_order"]
    order_column: Optional[str] = None
    order_warning: Optional[str] = None
    frequency: Optional[str] = None
    comparable_duration: bool
    folds: List[EdaValidationFoldOut] = Field(default_factory=list)
    alternatives: List[EdaValidationAlternativeOut] = Field(default_factory=list)
    recommendation: Optional[str] = None
    recommendations: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class EdaModelCriterionOut(BaseModel):
    id: str
    label: str
    status: Literal["pass", "attention", "fail", "unknown", "not_required"]
    observed: str
    requirement: str
    conclusion: str
    blocking: bool = False


class EdaModelMatrixModelOut(BaseModel):
    model_id: str
    model_name: str
    family_id: str
    family_name: str
    compatibility: Literal["candidate", "conditional", "blocked"]
    platform_status: Literal["ready", "catalog_only"]
    min_observations: int
    supports_exogenous: bool
    libraries: List[str] = Field(default_factory=list)
    training_time: str
    criteria: List[EdaModelCriterionOut] = Field(default_factory=list)
    blocking_reasons: List[str] = Field(default_factory=list)
    cautions: List[str] = Field(default_factory=list)


class EdaModelMatrixFamilyOut(BaseModel):
    family_id: str
    family_name: str
    candidates: int
    conditional: int
    blocked: int
    ready: int
    catalog_only: int


class EdaModelMatrixProfileOut(BaseModel):
    n_observations: int
    missing_count: int
    numeric_series_count: int
    n_exogenous: int
    order_source: Literal["time_column", "row_order"]
    order_column: Optional[str] = None
    frequency: Optional[str] = None
    is_regular: Optional[bool] = None
    temporal_status: Literal["regular", "irregular", "panel", "invalid", "unknown"]
    seasonality_status: Literal["present", "absent", "unknown"]
    seasonal_periods: List[int] = Field(default_factory=list)
    stationarity_status: Literal["stationary", "non_stationary", "inconclusive", "unknown"]
    has_negative_values: bool
    validation_strategy: Literal["expanding", "sliding", "single"]
    initial_train_observations: int
    required_observations: int


class EdaModelMatrixSummaryOut(BaseModel):
    total_models: int
    candidates: int
    conditional: int
    blocked: int
    ready: int
    catalog_only: int


class DatasetEdaModelMatrixResponse(BaseModel):
    column: str
    applicable: bool
    reason: Optional[str] = None
    task: Literal["forecast", "multivariate", "volatility"]
    horizon: int
    spec_version: str
    profile: EdaModelMatrixProfileOut
    summary: EdaModelMatrixSummaryOut
    families: List[EdaModelMatrixFamilyOut] = Field(default_factory=list)
    models: List[EdaModelMatrixModelOut] = Field(default_factory=list)
    shortlist: List[str] = Field(default_factory=list)
    runnable_shortlist: List[str] = Field(default_factory=list)
    recommendation: str
    methodology_note: str
    warnings: List[str] = Field(default_factory=list)


class PanelBalanceResponse(BaseModel):
    """Реальная проверка Balanced/Unbalanced для панельных данных --
    пункт 8 контракта (структурный класс), визуальная схема на
    остановке «Структура». Требует ПОЛНЫЙ датасет (не превью): нужно
    сравнить множества дат у каждой группы, 5+5 строк для этого мало."""
    balanced: bool
    n_entities: int
    n_distinct_date_sets: int


# ── Графики распределения (пункт 3 контракта, apps/api/chart_data.py) ──

class ScatterPoint(BaseModel):
    x: int = Field(..., description="Позиция в очищенном от NaN столбце (0-based)")
    y: float


class HistogramBin(BaseModel):
    x0: float
    x1: float
    count: int


class KdePoint(BaseModel):
    x: float
    y: float


class DistributionChartResponse(BaseModel):
    """Данные для трёх графиков остановки «Распределение» вкладки
    «Загрузка» -- точечный график, гистограмма, KDE. Реальный расчёт
    (numpy/scipy) над ПОЛНЫМ столбцом сессии, не превью -- тот же
    принцип, что и в ColumnStatsOut.

    SVIS-05 (аддитивно): units -- доверенные единицы колонки (XOR,
    trusted-слой SVIS-02; экран подписывает оси без выдумки); kde_method/
    kde_bandwidth/kde_bandwidth_rule -- факты РЕАЛЬНОГО расчёта KDE
    (scipy gaussian_kde, Scott); kde_not_applicable_reason -- различённая
    честная причина отсутствия KDE."""
    column: str
    non_null_count: int
    min: Optional[float] = None
    max: Optional[float] = None
    scatter: List[ScatterPoint]
    scatter_sampled: bool = Field(..., description="True, если scatter прошёл через LTTB-сэмплинг")
    scatter_sampling_method: Optional[str] = Field(None, description="'lttb' | None (не сэмплировано)")
    scatter_original_count: int = Field(..., description="Число точек ДО сэмплинга")
    histogram: List[HistogramBin]
    kde: Optional[List[KdePoint]] = Field(None, description="None -- KDE не определена (<2 значений или нулевая дисперсия)")
    units: Optional[UnitDeclaration] = Field(None, description="Единицы колонки (XOR value/reason) из доверенного слоя; None -- старый бэкенд")
    kde_method: Optional[str] = Field(None, description="Фактический оценщик KDE ('gaussian_kde') или None при неприменимости")
    kde_bandwidth: Optional[float] = Field(None, description="Фактический коэффициент полосы (Scott-фактор) или None")
    kde_bandwidth_rule: Optional[str] = Field(None, description="Правило полосы scipy ('scott') или None")
    kde_not_applicable_reason: Optional[str] = Field(None, description="Различённая честная причина отсутствия KDE; None при успехе")


# ── График (пункт из чата 2026-08-14: остановка «График» между «Превью
# датасета» и «Распределение», линейный график + бейджи декомпозиции) ──

class TimeSeriesPoint(BaseModel):
    x: str = Field(..., description="ISO-дата точки (прежняя форма, UTC)")
    t: int = Field(..., description="epoch-миллисекунды UTC -- числовая временная ось (SVIS-03)")
    y: float


class TimeSeriesGap(BaseModel):
    """Разрыв между соседними наблюдениями (SVIS-03): факт отсутствия
    данных по ЯВНОМУ правилу gap_rule, а не выдуманная точка. prev/next --
    подлинные соседние наблюдения, между которыми данных нет."""
    prev_x: str = Field(..., description="ISO-дата последнего наблюдения перед разрывом")
    prev_t: int
    next_x: str = Field(..., description="ISO-дата первого наблюдения после разрыва")
    next_t: int
    interval_days: float = Field(..., description="Длительность разрыва в сутках")
    ratio: float = Field(..., description="interval / медианный интервал")


class TimeSeriesResponse(BaseModel):
    """Ответ GET /dataset/timeseries -- линейный график исследуемого
    признака с РЕАЛЬНЫМИ датами на оси X (в отличие от /dataset/distribution,
    где x -- позиция в очищенном ряде). was_resorted=True, если исходный
    порядок строк в файле был не хронологическим -- график всегда рисует
    слева направо по возрастанию даты, честно предупреждая об этом.

    SVIS-03 (аддитивно): лестница наблюдений input/valid/displayed с
    раздельными причинами исключений, time_kind (year_only/date_only/
    datetime/tz_aware/unknown), дубли дат (панельные данные) с честным
    render_mode="scatter" (точки без соединения; среднее не вычисляется),
    разрывы gaps по ЯВНОМУ правилу (points не содержат служебных
    null-маркеров -- frozen-слой получает только подлинные наблюдения),
    счётчики сэмплинга lttb_kept/forced_extra."""
    observed_start: Optional[int] = None
    observed_end: Optional[int] = None
    selected_count: Optional[int] = None
    column: str
    display_name: Optional[str] = None
    time_axis_policy: Literal['utc-calendar/1'] = 'utc-calendar/1'
    date_column: str
    points: List[TimeSeriesPoint]
    sampled: bool
    sampling_method: Optional[str] = None
    original_count: int
    was_resorted: bool = Field(..., description="Исходный порядок строк был не хронологическим")
    input_count: int = Field(0, description="Исходное число строк датасета")
    valid_count: int = Field(0, description="Валидные пары (дата распарсена + конечное число)")
    excluded_bad_date: int = Field(0, description="Строки с непарсимой датой")
    excluded_missing_value: int = Field(0, description="Строки с null/NaN значением")
    excluded_non_finite_value: int = Field(0, description="Строки с +/-inf значением")
    time_kind: str = Field("unknown", description="year_only|date_only|datetime|tz_aware|unknown")
    duplicate_date_count: int = Field(0, description="Дат с несколькими наблюдениями")
    duplicate_row_count: int = Field(0, description="Строки, участвующие в дублях дат")
    render_mode: str = Field(
        "line",
        description="line -- уникальные даты; scatter -- есть дубли (точки без соединения)",
    )
    gaps: List[TimeSeriesGap] = Field(default_factory=list)
    gap_rule: Optional[str] = Field(None, description="Явное правило разрывов; None -- правило не определено")
    median_interval_days: Optional[float] = None
    displayed_count: int = Field(0, description="Число точек данных в ответе")
    lttb_kept_count: Optional[int] = Field(None, description="Точек выбрал LTTB; None -- без сэмплинга")
    forced_extra_count: int = Field(0, description="Точек добавлено сверх LTTB (экстремумы/выбросы/границы gap)")
    units: Optional[UnitDeclaration] = Field(
        None,
        description="SVIS-05: единицы признака (XOR value/reason) из доверенного слоя SVIS-02; None -- старый бэкенд",
    )


class DecompositionResponse(BaseModel):
    """Ответ GET /dataset/decomposition -- бейджи Тренд/Сезонность/
    Цикличность/Остаток (доли дисперсии, ~100% суммарно). applicable=False
    -- ЧЕСТНЫЙ отказ (не 0%!), когда декомпозиция технически неприменима:
    годовая/нерегулярная частота (нет внутригодового цикла), панельные
    дубли дат (несколько сущностей на дату), недостаточно точек или
    константный ряд -- reason объясняет причину. См. apps/api/decomposition_data.py.
    cyclical_pct -- ОЦЕНОЧНАЯ эвристика (не строгий метод, как STL для
    trend/seasonal/resid)."""
    applicable: bool
    reason: Optional[str] = None
    frequency: Optional[str] = Field(None, description="pandas-код определённой частоты, например 'MS'")
    frequency_label: Optional[str] = None
    period_used: Optional[int] = None
    n_points: int
    method: Optional[str] = None
    trend_pct: Optional[float] = None
    seasonal_pct: Optional[float] = None
    cyclical_pct: Optional[float] = Field(None, description="Оценочная эвристика, не строгий метод")
    resid_pct: Optional[float] = None
    units: Optional[UnitDeclaration] = Field(
        None,
        description="SVIS-05: единицы признака (XOR) из доверенного слоя; компоненты STL аддитивны -- те же единицы ряда",
    )


class DecompositionSeriesPoint(BaseModel):
    x: str = Field(..., description="ISO-дата точки")
    trend: float
    seasonal: float
    cyclical: float
    resid: float


class DecompositionSeriesResponse(BaseModel):
    """Ответ GET /dataset/decomposition-series -- РЕАЛЬНЫЕ ряды компонент
    декомпозиции (Тренд/Сезонность/Цикличность/Остаток) для графика под
    бейджами (согласовано с тимлидом 2026-08-19: "визуализировать данный
    декомпозированный ряд на дополнительном графике"). См.
    apps/api/decomposition_data.py::build_decomposition_series --
    переиспользует app/preprocessing/decomposition.py::apply_decomposition
    (реальные ряды, не только дисперсии, как в /dataset/decomposition).

    applicable/reason -- ТОТ ЖЕ гейт (частота/панельные дубли/точки/
    константа), что и в /dataset/decomposition -- не должны расходиться
    на одном и том же датасете.

    SVIS-05 (аддитивно): period_used/frequency_label -- метод/частота/
    период ИЗ РЕЗУЛЬТАТА (тот же гейт), экран графика компонент
    самодостаточен без наведения; units -- единицы ряда (STL аддитивен,
    компоненты в тех же единицах)."""
    applicable: bool
    reason: Optional[str] = None
    method: Optional[str] = None
    sampled: bool = False
    sampling_method: Optional[str] = None
    original_count: int = 0
    points: List[DecompositionSeriesPoint] = Field(default_factory=list)
    period_used: Optional[int] = Field(None, description="SVIS-05: period, переданный в STL (факт результата)")
    frequency_label: Optional[str] = Field(None, description="SVIS-05: человекочитаемая частота из результата")
    units: Optional[UnitDeclaration] = Field(
        None,
        description="SVIS-05: единицы ряда (XOR) из доверенного слоя; компоненты STL -- те же единицы",
    )


class PreprocessingDecompositionPointOut(BaseModel):
    x: str
    observed: float
    trend: float
    seasonal: float
    resid: float


class PreprocessingSeasonalPatternPointOut(BaseModel):
    phase: int
    label: str
    value: float


class PreprocessingResidualAcfPointOut(BaseModel):
    lag: int
    value: float


class PreprocessingDecompositionProfileOut(BaseModel):
    """Диагностический профиль робастного STL без псевдо-компонент.

    ``trend_strength``/``seasonal_strength`` — ограниченные [0, 1]
    strength-метрики через дисперсию остатка, не «проценты дисперсий»,
    которые нельзя честно складывать для коррелированных компонент STL.
    """
    column: str
    date_column: Optional[str] = None
    applicable: bool
    reason: Optional[str] = None
    method: Literal["STL"] = "STL"
    robust: bool = True
    frequency: Optional[str] = None
    period: Optional[int] = None
    n_points: int = 0
    sampled: bool = False
    original_count: int = 0
    trend_strength: Optional[float] = None
    seasonal_strength: Optional[float] = None
    residual_mean: Optional[float] = None
    residual_std: Optional[float] = None
    ljung_box_lag: Optional[int] = None
    ljung_box_pvalue: Optional[float] = None
    jarque_bera_pvalue: Optional[float] = None
    points: List[PreprocessingDecompositionPointOut] = Field(default_factory=list)
    seasonal_pattern: List[PreprocessingSeasonalPatternPointOut] = Field(default_factory=list)
    residual_acf: List[PreprocessingResidualAcfPointOut] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    recommendation: str
    methodology_note: str


class DatasetPreprocessingDecompositionProfileResponse(BaseModel):
    mode: Literal["auto", "enabled", "disabled"] = "auto"
    status: Literal["done", "warning", "pending", "skipped"] = "pending"
    status_reason: Optional[Literal["not_required", "disabled"]] = None
    # SVIS-06: единицы признака из доверенного слоя SVIS-02 (STL
    # аддитивен -- компоненты в тех же единицах); без декларации --
    # честное {"value": None, "reason": "unknown"}.
    units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Единицы признака (доверенный слой SVIS-02, XOR SVIS-01)",
    )
    profile: PreprocessingDecompositionProfileOut


class DatasetPreprocessingDecompositionRequest(BaseModel):
    column: str = Field(..., min_length=1)
    period: Optional[int] = Field(None, ge=2)
    robust: bool = True
    outputs: List[Literal["components", "seasonally_adjusted", "detrended"]] = Field(
        default_factory=lambda: ["components"], min_length=1, max_length=3,
    )
    apply: bool = Field(False, description="False — preview; True — сохранить новые колонки в сессии")


class DatasetPreprocessingDecompositionResponse(BaseModel):
    applied: bool
    column: str
    method: Literal["STL"] = "STL"
    robust: bool
    period: int
    outputs: List[str]
    rows_before: int
    rows_after: int
    columns_before: int
    columns_after: int
    added_columns: List[str] = Field(default_factory=list)
    profile: PreprocessingDecompositionProfileOut


VarianceMethod = Literal["box_cox", "yeo_johnson", "log", "log1p", "sqrt"]


class VarianceDiagnosticOut(BaseModel):
    rolling_window: int
    mean_std_correlation: Optional[float] = None
    levene_statistic: Optional[float] = None
    levene_pvalue: Optional[float] = None
    block_variance_ratio: Optional[float] = None
    arch_lm_lag: int
    arch_lm_pvalue: Optional[float] = None
    skewness: Optional[float] = None
    stability_score: float


class VarianceCandidateOut(BaseModel):
    method: VarianceMethod
    label: str
    available: bool
    reason: Optional[str] = None
    lambda_value: Optional[float] = None
    stability_score: Optional[float] = None


class VariancePointOut(BaseModel):
    x: str
    original: float
    transformed: float
    rolling_std_before: Optional[float] = None
    rolling_std_after: Optional[float] = None


class VarianceHistogramPointOut(BaseModel):
    bin: int
    original_x: float
    original_density: float
    transformed_x: float
    transformed_density: float


class PreprocessingVarianceProfileOut(BaseModel):
    column: str
    applicable: bool
    reason: Optional[str] = None
    n_observations: int = 0
    missing_count: int = 0
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    order_source: Literal["time_column", "row_order"] = "row_order"
    order_column: Optional[str] = None
    selected_method: Optional[VarianceMethod] = None
    lambda_value: Optional[float] = None
    needs_stabilization: bool = False
    diagnostics_before: Optional[VarianceDiagnosticOut] = None
    diagnostics_after: Optional[VarianceDiagnosticOut] = None
    candidates: List[VarianceCandidateOut] = Field(default_factory=list)
    points: List[VariancePointOut] = Field(default_factory=list)
    histogram: List[VarianceHistogramPointOut] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    recommendation: str
    methodology_note: str


class DatasetPreprocessingVarianceProfileResponse(BaseModel):
    mode: Literal["auto", "enabled", "disabled"] = "auto"
    status: Literal["done", "warning", "pending", "skipped"] = "pending"
    status_reason: Optional[Literal["not_required", "disabled"]] = None
    # SVIS-06: units -- исходные единицы признака (доверенный слой
    # SVIS-02); transformed_units -- честная декларация оси «после
    # преобразования» из фактического selected_method профиля
    # (scientific_preprocessing_meta.transformed_units_decl): степенные/
    # логарифмические шкалы НЕ наследуют исходные единицы; без
    # преобразования -- None.
    units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Исходные единицы признака (доверенный слой SVIS-02, XOR SVIS-01)",
    )
    transformed_units: Optional[UnitDeclaration] = Field(
        None,
        description="Единицы оси «после преобразования» (факт метода; None -- без преобразования)",
    )
    profile: PreprocessingVarianceProfileOut


class DatasetPreprocessingVarianceRequest(BaseModel):
    column: str = Field(..., min_length=1)
    method: VarianceMethod
    lambda_value: Optional[float] = Field(None, ge=-5, le=5)
    apply: bool = Field(False, description="False — preview; True — сохранить новую колонку и inverse-метаданные")


class VarianceTransformationMetadataOut(BaseModel):
    source_column: str
    output_column: str
    method: VarianceMethod
    lambda_value: Optional[float] = None
    inverse_supported: bool = True
    fitted_on_n: int
    standardized: bool = False
    shift: float = 0.0


class DatasetPreprocessingVarianceResponse(BaseModel):
    applied: bool
    column: str
    method: VarianceMethod
    lambda_value: Optional[float] = None
    output_column: str
    rows_before: int
    rows_after: int
    columns_before: int
    columns_after: int
    metadata: VarianceTransformationMetadataOut


SmoothingMethod = Literal["sma", "ema", "wma", "median", "savgol", "lowess"]


class SmoothingDiagnosticOut(BaseModel):
    normalized_roughness: Optional[float] = None
    difference_std_ratio: Optional[float] = None
    lag1_autocorrelation: Optional[float] = None
    high_frequency_power_share: Optional[float] = None
    standard_deviation: Optional[float] = None


class SmoothingCandidateOut(BaseModel):
    method: SmoothingMethod
    label: str
    causal: bool
    available: bool
    reason: Optional[str] = None
    parameter_label: str
    correlation: Optional[float] = None
    roughness_reduction_pct: Optional[float] = None
    high_frequency_reduction_pct: Optional[float] = None
    variance_retained_pct: Optional[float] = None
    residual_ljung_box_pvalue: Optional[float] = None


class SmoothingPointOut(BaseModel):
    x: str
    original: float
    smoothed: float
    residual: float


class SmoothingSpectrumPointOut(BaseModel):
    frequency: float
    before: float
    after: float


class SmoothingAcfPointOut(BaseModel):
    lag: int
    value: float


class PreprocessingSmoothingProfileOut(BaseModel):
    column: str
    applicable: bool
    reason: Optional[str] = None
    n_observations: int = 0
    missing_count: int = 0
    order_source: Literal["time_column", "row_order"] = "row_order"
    order_column: Optional[str] = None
    frequency: Optional[str] = None
    regular: Optional[bool] = None
    selected_method: Optional[SmoothingMethod] = None
    selected_parameters: Dict[str, float] = Field(default_factory=dict)
    needs_smoothing: bool = False
    diagnostics_before: Optional[SmoothingDiagnosticOut] = None
    diagnostics_after: Optional[SmoothingDiagnosticOut] = None
    candidates: List[SmoothingCandidateOut] = Field(default_factory=list)
    points: List[SmoothingPointOut] = Field(default_factory=list)
    spectrum: List[SmoothingSpectrumPointOut] = Field(default_factory=list)
    residual_acf: List[SmoothingAcfPointOut] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    recommendation: str
    methodology_note: str


class DatasetPreprocessingSmoothingProfileResponse(BaseModel):
    mode: Literal["auto", "enabled", "disabled"] = "auto"
    status: Literal["done", "warning", "pending", "skipped"] = "pending"
    status_reason: Optional[Literal["not_required", "disabled"]] = None
    # SVIS-06: units -- исходные единицы признака (доверенный слой
    # SVIS-02); сглаживание единицы СОХРАНЯЕТ (SMA/EMA/LOWESS/median
    # линейны по значению) -- отдельной transformed_units не вводится;
    # frequency_units/period_units -- факты шага дискретизации спектра
    # (scientific_preprocessing_meta.frequency_axis_facts).
    units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Единицы признака (доверенный слой SVIS-02, XOR SVIS-01)",
    )
    frequency_units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Единицы оси частоты спектра (факт шага дискретизации)",
    )
    period_units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Единицы периода (величина, обратная частоте)",
    )
    profile: PreprocessingSmoothingProfileOut


class DatasetPreprocessingSmoothingRequest(BaseModel):
    column: str = Field(..., min_length=1)
    method: SmoothingMethod
    window: int = Field(7, ge=3, le=501)
    span: int = Field(7, ge=2, le=501)
    frac: float = Field(0.2, gt=0, le=1)
    polyorder: int = Field(2, ge=1, le=10)
    confirm_non_causal: bool = False
    apply: bool = Field(False, description="False — preview; True — сохранить новую колонку и параметры")


class SmoothingTransformationMetadataOut(BaseModel):
    kind: Literal["smoothing"] = "smoothing"
    source_column: str
    output_column: str
    method: SmoothingMethod
    parameters: Dict[str, float] = Field(default_factory=dict)
    causal: bool
    modeling_safe: bool
    inverse_supported: bool = False
    fitted_on_n: int


class DatasetPreprocessingSmoothingResponse(BaseModel):
    applied: bool
    column: str
    method: SmoothingMethod
    output_column: str
    rows_before: int
    rows_after: int
    columns_before: int
    columns_after: int
    metadata: SmoothingTransformationMetadataOut


StationarityTransformMethod = Literal[
    "linear_detrend", "first_difference", "second_difference",
    "seasonal_difference", "combined_difference", "log_difference",
]
StationarityProfileMethod = Literal[
    "none", "linear_detrend", "first_difference", "second_difference",
    "seasonal_difference", "combined_difference", "log_difference",
]
StationarityConsensus = Literal[
    "stationary", "trend-stationary", "non-stationary", "inconclusive",
]


class StationarityTestComparisonOut(BaseModel):
    id: Literal["adf_level", "adf_trend", "kpss_level", "kpss_trend", "pp", "zivot_andrews"]
    label: str
    null_hypothesis: str
    before_p_value: Optional[float] = None
    after_p_value: Optional[float] = None
    before_supports_stationarity: Optional[bool] = None
    after_supports_stationarity: Optional[bool] = None


class StationarityCandidateOut(BaseModel):
    method: StationarityTransformMethod
    label: str
    available: bool
    reason: Optional[str] = None
    consensus: Optional[StationarityConsensus] = None
    lost_observations: int = 0
    adf_p_value: Optional[float] = None
    kpss_p_value: Optional[float] = None
    acf_lag1: Optional[float] = None
    variance_ratio: Optional[float] = None
    over_differencing_warning: bool = False


class StationarityPointOut(BaseModel):
    x: str
    original: float
    transformed: Optional[float] = None
    rolling_mean_z_before: Optional[float] = None
    rolling_mean_z_after: Optional[float] = None
    rolling_std_ratio_before: Optional[float] = None
    rolling_std_ratio_after: Optional[float] = None


class StationarityAcfPointOut(BaseModel):
    lag: int
    before: float
    after: float
    confidence_before: float
    confidence_after: float


class PreprocessingStationarityProfileOut(BaseModel):
    column: str
    applicable: bool
    reason: Optional[str] = None
    n_observations: int = 0
    missing_count: int = 0
    min_observations: int = 30
    alpha: float = 0.05
    order_source: Literal["time_column", "row_order"] = "row_order"
    order_column: Optional[str] = None
    frequency: Optional[str] = None
    regular: bool = False
    seasonal_period: int = 12
    selected_method: Optional[StationarityProfileMethod] = None
    needs_transformation: bool = False
    consensus_before: Optional[StationarityConsensus] = None
    consensus_after: Optional[StationarityConsensus] = None
    lost_observations: int = 0
    acf_lag1_before: Optional[float] = None
    acf_lag1_after: Optional[float] = None
    variance_before: Optional[float] = None
    variance_after: Optional[float] = None
    over_differencing_warning: bool = False
    tests: List[StationarityTestComparisonOut] = Field(default_factory=list)
    candidates: List[StationarityCandidateOut] = Field(default_factory=list)
    points: List[StationarityPointOut] = Field(default_factory=list)
    acf: List[StationarityAcfPointOut] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    recommendation: str
    methodology_note: str


class DatasetPreprocessingStationarityProfileResponse(BaseModel):
    mode: Literal["auto", "enabled", "disabled"] = "auto"
    status: Literal["done", "warning", "pending", "skipped"] = "pending"
    status_reason: Optional[Literal["not_required", "disabled"]] = None
    # SVIS-06: единицы признака -- ось «Исходный уровень» в исходных
    # единицах (доверенный слой SVIS-02); ось «После» -- факт метода
    # (разности/log-разность НЕ наследуют единицы), подпись шкалы строит
    # presenter из фактического selected_method.
    units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Исходные единицы признака (доверенный слой SVIS-02, XOR SVIS-01)",
    )
    profile: PreprocessingStationarityProfileOut


class DatasetPreprocessingStationarityRequest(BaseModel):
    column: str = Field(..., min_length=1)
    method: StationarityTransformMethod
    seasonal_period: int = Field(12, ge=2, le=10000)
    confirm_non_causal: bool = False
    apply: bool = Field(False, description="False — preview; True — добавить колонку и удалить неопределённый префикс")


class StationarityTransformationMetadataOut(BaseModel):
    kind: Literal["stationarity"] = "stationarity"
    source_column: str
    output_column: str
    method: StationarityTransformMethod
    regular_order: int
    seasonal_order: int
    seasonal_period: Optional[int] = None
    domain_transform: Optional[Literal["log"]] = None
    causal: bool
    modeling_safe: bool
    inverse_supported: bool
    lost_observations: int
    fitted_on_n: int
    history_tail: List[float] = Field(default_factory=list)
    trend_intercept: Optional[float] = None
    trend_slope: Optional[float] = None
    order_source: Literal["time_column", "row_order"]
    order_column: Optional[str] = None
    frequency: Optional[str] = None


class DatasetPreprocessingStationarityResponse(BaseModel):
    applied: bool
    column: str
    method: StationarityTransformMethod
    output_column: str
    rows_before: int
    rows_after: int
    rows_dropped: int
    columns_before: int
    columns_after: int
    metadata: StationarityTransformationMetadataOut


class SpectralWelchPointOut(EdaSpectrumPoint):
    power_share: float


class SpectralBandOut(BaseModel):
    id: Literal["low", "mid", "high"]
    label: str
    frequency_min: float
    frequency_max: float
    power_share: float


class SpectralWaveletPointOut(BaseModel):
    x: str
    index: int
    period: float
    power: float
    normalized_power: float
    edge_affected: bool


class SpectralWaveletGlobalOut(BaseModel):
    period: float
    power_share: float


class PreprocessingSpectralProfileOut(BaseModel):
    column: str
    applicable: bool
    reason: Optional[str] = None
    n_observations: int = 0
    missing_count: int = 0
    min_cycles: int = 3
    max_candidates: int = 6
    max_period: Optional[float] = None
    detrend: Literal["linear"] = "linear"
    window: Literal["hann"] = "hann"
    order_source: Literal["time_column", "row_order"] = "row_order"
    order_column: Optional[str] = None
    order_warning: Optional[str] = None
    frequency: Optional[str] = None
    spectral_entropy: Optional[float] = None
    dominant_period: Optional[float] = None
    dominant_strength: Optional[float] = None
    confirmed_periods: int = 0
    frequency_resolution: Optional[float] = None
    nyquist_frequency: Optional[float] = None
    welch_segment_length: Optional[int] = None
    welch_segments: int = 0
    wavelet_method: str = "cmor1.5-1.0"
    wavelet_period_min: Optional[float] = None
    wavelet_period_max: Optional[float] = None
    analysis_only: bool = True
    causal: bool = False
    modeling_safe: bool = False
    saved_periods: List[int] = Field(default_factory=list)
    fft: List[EdaSpectrumPoint] = Field(default_factory=list)
    periodogram: List[EdaSpectrumPoint] = Field(default_factory=list)
    welch: List[SpectralWelchPointOut] = Field(default_factory=list)
    bands: List[SpectralBandOut] = Field(default_factory=list)
    candidates: List[EdaSeasonalityCandidateOut] = Field(default_factory=list)
    phase_period: Optional[int] = None
    phase_profile: List[EdaSeasonalityPhasePoint] = Field(default_factory=list)
    wavelet: List[SpectralWaveletPointOut] = Field(default_factory=list)
    wavelet_global: List[SpectralWaveletGlobalOut] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    methodology_note: str


class DatasetPreprocessingSpectralProfileResponse(BaseModel):
    mode: Literal["auto", "enabled", "disabled"] = "auto"
    status: Literal["done", "warning", "pending", "skipped"] = "pending"
    status_reason: Optional[Literal["not_required", "disabled"]] = None
    # SVIS-06: units -- единицы признака (доверенный слой SVIS-02; ось
    # амплитуды FFT в единицах данных); frequency_units/period_units --
    # факты шага дискретизации (scientific_preprocessing_meta).
    units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Единицы признака (доверенный слой SVIS-02, XOR SVIS-01)",
    )
    frequency_units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Единицы оси частоты спектра (факт шага дискретизации)",
    )
    period_units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Единицы периода (величина, обратная частоте)",
    )
    profile: PreprocessingSpectralProfileOut


class DatasetPreprocessingSpectralSelectionRequest(BaseModel):
    column: str = Field(..., min_length=1)
    periods: List[int] = Field(default_factory=list, max_length=10)
    min_cycles: int = Field(3, ge=2, le=10)
    max_candidates: int = Field(6, ge=1, le=10)
    welch_segment_length: Optional[int] = Field(None, ge=8, le=4096)
    confirm_unconfirmed: bool = False
    apply: bool = Field(False, description="False — preview; True — сохранить аналитическое решение без изменения датасета")


class SpectralSelectionMetadataOut(BaseModel):
    kind: Literal["spectral_selection"] = "spectral_selection"
    source_column: str
    selected_periods: List[int]
    frequencies: List[float]
    confirmed_periods: List[int]
    unconfirmed_periods: List[int]
    min_cycles: int
    max_candidates: int
    welch_segment_length: int
    detrend: Literal["linear"]
    window: Literal["hann"]
    wavelet: str
    analysis_only: bool
    causal: bool
    modeling_safe: bool
    analyzed_on_n: int
    order_source: Literal["time_column", "row_order"]
    order_column: Optional[str] = None
    frequency: Optional[str] = None


class DatasetPreprocessingSpectralSelectionResponse(BaseModel):
    applied: bool
    column: str
    selected_periods: List[int]
    confirmed_periods: List[int]
    unconfirmed_periods: List[int]
    suggested_lags: List[int]
    metadata: SpectralSelectionMetadataOut


FeatureFamily = Literal["lag", "rolling", "difference", "calendar", "fourier", "trend"]
RollingStatistic = Literal["mean", "std", "min", "max"]
CalendarFeature = Literal[
    "year", "quarter", "month_cyclic", "dayofweek_cyclic",
    "dayofyear_cyclic", "hour_cyclic", "is_weekend",
]


class FeatureCatalogItemOut(BaseModel):
    name: str
    family: FeatureFamily
    formula: str
    lookback: int
    known_in_advance: bool
    causal: bool
    missing_count: int
    coverage: float


class FeaturePreviewPointOut(BaseModel):
    x: str
    target: float
    lag: Optional[float] = None
    rolling: Optional[float] = None
    fourier: Optional[float] = None


class FeatureLagCorrelationOut(BaseModel):
    lag: int
    correlation: Optional[float] = None
    selected: bool


class FeatureAvailabilityOut(BaseModel):
    name: str
    family: FeatureFamily
    available_count: int
    missing_count: int
    coverage: float


class FeatureCyclicPointOut(BaseModel):
    x: str
    feature: str
    value: Optional[float] = None


class PreprocessingFeatureGenerationProfileOut(BaseModel):
    column: str
    applicable: bool
    reason: Optional[str] = None
    n_observations: int = 0
    order_source: Literal["time_column", "row_order"] = "row_order"
    order_column: Optional[str] = None
    frequency: Optional[str] = None
    regular: bool = False
    spectral_periods: List[int] = Field(default_factory=list)
    suggested_lags: List[int] = Field(default_factory=list)
    suggested_rolling_windows: List[int] = Field(default_factory=list)
    suggested_calendar_features: List[CalendarFeature] = Field(default_factory=list)
    suggested_fourier_periods: List[int] = Field(default_factory=list)
    generated: bool = False
    saved_feature_names: List[str] = Field(default_factory=list)
    max_lookback: int = 0
    preview_feature_count: int = 0
    preview_points: List[FeaturePreviewPointOut] = Field(default_factory=list)
    lag_correlations: List[FeatureLagCorrelationOut] = Field(default_factory=list)
    availability: List[FeatureAvailabilityOut] = Field(default_factory=list)
    cyclic_points: List[FeatureCyclicPointOut] = Field(default_factory=list)
    catalog: List[FeatureCatalogItemOut] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    recommendation: str
    methodology_note: str


class DatasetPreprocessingFeatureGenerationProfileResponse(BaseModel):
    mode: Literal["auto", "enabled", "disabled"] = "auto"
    status: Literal["done", "warning", "pending", "skipped"] = "pending"
    status_reason: Optional[Literal["not_required", "disabled"]] = None
    # SVIS-06: единицы признака -- превью лаговых признаков в единицах
    # исходного ряда (доверенный слой SVIS-02).
    units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Единицы признака (доверенный слой SVIS-02, XOR SVIS-01)",
    )
    profile: PreprocessingFeatureGenerationProfileOut


class DatasetPreprocessingFeatureGenerationRequest(BaseModel):
    column: str = Field(..., min_length=1)
    lags: List[int] = Field(default_factory=list, max_length=20)
    rolling_windows: List[int] = Field(default_factory=list, max_length=10)
    rolling_statistics: List[RollingStatistic] = Field(default_factory=list, max_length=4)
    difference_lags: List[int] = Field(default_factory=list, max_length=10)
    calendar_features: List[CalendarFeature] = Field(default_factory=list, max_length=7)
    fourier_periods: List[int] = Field(default_factory=list, max_length=10)
    fourier_harmonics: int = Field(1, ge=1, le=5)
    include_time_index: bool = True
    drop_warmup_rows: bool = True
    apply: bool = Field(False, description="False — preview; True — добавить признаки к активному датасету")


class FeatureGenerationMetadataOut(BaseModel):
    kind: Literal["feature_generation"] = "feature_generation"
    source_column: str
    date_column: Optional[str] = None
    feature_names: List[str]
    feature_catalog: List[FeatureCatalogItemOut]
    lags: List[int]
    rolling_windows: List[int]
    rolling_statistics: List[RollingStatistic]
    difference_lags: List[int]
    calendar_features: List[CalendarFeature]
    fourier_periods: List[int]
    fourier_harmonics: int
    include_time_index: bool
    drop_warmup_rows: bool
    target_shift: Literal[1]
    max_lookback: int
    rows_dropped: int
    generated_on_n: int
    result_rows: int
    order_source: Literal["time_column", "row_order"]
    order_column: Optional[str] = None
    frequency: Optional[str] = None
    causal: bool
    row_level_modeling_safe: bool
    selection_requires_train_fold: bool
    forecast_contract: str


class DatasetPreprocessingFeatureGenerationResponse(BaseModel):
    applied: bool
    column: str
    feature_names: List[str]
    feature_count: int
    rows_before: int
    rows_after: int
    rows_dropped: int
    max_lookback: int
    warnings: List[str] = Field(default_factory=list)
    metadata: FeatureGenerationMetadataOut


ScalingMethod = Literal["standard", "minmax", "robust", "maxabs", "quantile"]


class ScalingColumnOut(BaseModel):
    name: str
    role: Literal["target", "generated", "source"]
    dtype: str
    missing_count: int
    unique_count: int
    binary: bool
    constant: bool
    eligible: bool
    recommended: bool
    exclusion_reason: Optional[str] = None
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    mean: Optional[float] = None
    std: Optional[float] = None
    median: Optional[float] = None
    q1: Optional[float] = None
    q3: Optional[float] = None
    iqr: Optional[float] = None
    outlier_pct: Optional[float] = None
    skewness: Optional[float] = None
    scale: Optional[float] = None


class ScalingPreviewPointOut(BaseModel):
    x: str
    original: Optional[float] = None
    scaled: Optional[float] = None


class ScalingRangePointOut(BaseModel):
    column: str
    scale_before: Optional[float] = None
    scale_after: Optional[float] = None
    log_scale_before: Optional[float] = None
    log_scale_after: Optional[float] = None


class ScalingDistributionPointOut(BaseModel):
    x_before: Optional[float] = None
    density_before: Optional[float] = None
    x_after: Optional[float] = None
    density_after: Optional[float] = None


class ScalingBoxPointOut(BaseModel):
    column: str
    stage: Literal["before", "after"]
    minimum: Optional[float] = None
    q1: Optional[float] = None
    median: Optional[float] = None
    q3: Optional[float] = None
    maximum: Optional[float] = None


class ScalingCorrelationPointOut(BaseModel):
    x: str
    y: str
    before: Optional[float] = None
    after: Optional[float] = None
    delta: Optional[float] = None


class ScalingMethodOut(BaseModel):
    method: ScalingMethod
    label: str
    linear: bool
    centers: str
    scales: str
    outlier_robust: bool
    bounded: bool
    preserves_zero: bool
    max_correlation_delta: float
    note: str


class ScalingRecipeOut(BaseModel):
    kind: Literal["scaling_recipe"] = "scaling_recipe"
    target_column: str
    columns: List[str]
    method: ScalingMethod
    parameters: Dict[str, Any]
    fit_policy: Literal["per_train_fold"]
    modeling_safe: bool
    materializes_columns: bool
    configured_on_n: int
    source_signature: str
    target_included: bool
    inverse_transform_required_for_target: bool
    nonlinear: bool


class PreprocessingScalingProfileOut(BaseModel):
    target_column: str
    applicable: bool
    reason: Optional[str] = None
    n_observations: int
    numeric_count: int
    eligible_count: int
    suggested_columns: List[str] = Field(default_factory=list)
    recommended_method: ScalingMethod
    configured: bool
    saved_recipe: Optional[ScalingRecipeOut] = None
    focus_column: Optional[str] = None
    scale_ratio: float
    orders_of_magnitude: float
    columns: List[ScalingColumnOut] = Field(default_factory=list)
    preview_points: List[ScalingPreviewPointOut] = Field(default_factory=list)
    range_points: List[ScalingRangePointOut] = Field(default_factory=list)
    distribution_points: List[ScalingDistributionPointOut] = Field(default_factory=list)
    box_points: List[ScalingBoxPointOut] = Field(default_factory=list)
    correlation_points: List[ScalingCorrelationPointOut] = Field(default_factory=list)
    methods: List[ScalingMethodOut] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    recommendation: str
    methodology_note: str


class DatasetPreprocessingScalingProfileResponse(BaseModel):
    mode: Literal["auto", "enabled", "disabled"] = "auto"
    status: Literal["done", "warning", "pending", "skipped"] = "pending"
    status_reason: Optional[Literal["not_required", "disabled"]] = None
    # SVIS-06: units -- исходные единицы признака (доверенный слой
    # SVIS-02); transformed_units -- безразмерность нормированных
    # значений (факт метода, scientific_preprocessing_meta).
    units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Исходные единицы признака (доверенный слой SVIS-02, XOR SVIS-01)",
    )
    transformed_units: Optional[UnitDeclaration] = Field(
        None,
        description="Единицы оси «после масштабирования» (факт метода; None -- профиль неприменим)",
    )
    profile: PreprocessingScalingProfileOut


class DatasetPreprocessingScalingRecipeRequest(BaseModel):
    target_column: str = Field(..., min_length=1)
    columns: List[str] = Field(..., min_length=1, max_length=50)
    method: ScalingMethod = "standard"
    feature_range: List[float] = Field(default_factory=lambda: [0.0, 1.0], min_length=2, max_length=2)
    quantile_range: List[float] = Field(default_factory=lambda: [25.0, 75.0], min_length=2, max_length=2)
    output_distribution: Literal["uniform", "normal"] = "normal"
    n_quantiles: int = Field(1000, ge=10, le=1000)
    confirm_nonlinear: bool = False
    apply: bool = Field(False, description="False — preview; True — сохранить fold-safe рецепт без мутации DataFrame")


class ScalingMetricOut(BaseModel):
    column: str
    minimum_before: Optional[float] = None
    maximum_before: Optional[float] = None
    mean_before: Optional[float] = None
    std_before: Optional[float] = None
    median_before: Optional[float] = None
    q1_before: Optional[float] = None
    q3_before: Optional[float] = None
    iqr_before: Optional[float] = None
    minimum_after: Optional[float] = None
    maximum_after: Optional[float] = None
    mean_after: Optional[float] = None
    std_after: Optional[float] = None
    median_after: Optional[float] = None
    q1_after: Optional[float] = None
    q3_after: Optional[float] = None
    iqr_after: Optional[float] = None
    original_scaled_correlation: Optional[float] = None


class ScalingPreviewMetadataOut(BaseModel):
    method: ScalingMethod
    scaler_class: str
    parameters: Dict[str, Any]
    columns: List[str]
    fitted_on_n: int
    linear: bool
    fit_scope: Literal["full_history_diagnostic"]
    modeling_safe: bool
    applied_to_dataframe: bool
    actual_n_quantiles: Optional[int] = None


class DatasetPreprocessingScalingRecipeResponse(BaseModel):
    applied: bool
    target_column: str
    columns: List[str]
    method: ScalingMethod
    metrics: List[ScalingMetricOut]
    warnings: List[str] = Field(default_factory=list)
    recipe: ScalingRecipeOut
    preview_metadata: ScalingPreviewMetadataOut


# ── Структурная детекция (2026-08-14, найден реальный баг: фронт
# показывал позиционную заглушку "первые 3 колонки файла" вместо
# реального контентного скоринга -- см. app/data/detectors.py) ──

class DetectionCandidateOut(BaseModel):
    name: str
    score: float = Field(..., description="0..1, реальный контентный скоринг (не позиция в файле)")


class ColumnDetectionOut(BaseModel):
    selected: str = Field(..., description="Лучший кандидат, либо '(не использовать)'/'(нет)', если ни одного")
    confidence: int = Field(..., description="round(top_score * 100), 0..100")
    candidates: List[DetectionCandidateOut] = Field(..., description="Отсортировано по score убыв., включает нулевые (фронт решает порог отсечения)")


class FrequencyDetectionOut(BaseModel):
    """Реальная частота date-колонки (pd.infer_freq на уникальных
    отсортированных датах) -- заменяет захардкоженную заглушку
    "D — ежедневная" на фронте (найдено пользователем 2026-08-14 на
    годовом FAO-датасете, см. app/data/detectors.py::detect_column_frequency)."""
    selected: str = Field(..., description="Человекочитаемая метка, '(не определена)' если нерегулярно")
    code: Optional[str] = Field(None, description="Код pandas-частоты, например 'YS-JAN'")
    confidence: int = Field(..., description="100, если pd.infer_freq определил частоту, иначе 0")


class StructureDetectionResponse(BaseModel):
    """Ответ GET /dataset/structure-detection -- РЕАЛЬНАЯ (не клиентская
    позиционная) детекция даты и группирующей колонки. См.
    app/data/detectors.py::score_all_columns_as_date /
    score_all_columns_as_entity_group -- уже существовавшая, протестированная
    (tests/unit/test_detectors.py), но НЕ подключённая к API логика
    (см. историю: комментарий в apps/api/upload_common.py признавал
    этот пробел явно).

    frequency (2026-08-14) -- реальная частота ВЫБРАННОЙ date-колонки
    (date_col.selected), None если date_col не определена уверенно."""
    date_col: ColumnDetectionOut
    entity_col: ColumnDetectionOut
    frequency: Optional[FrequencyDetectionOut] = None


# ── Валидация (10 проверок вкладки «Валидация», validation/engine.py::_run_all_checks) ──

class ValidationCheckItem(BaseModel):
    label: str = Field(..., description="Колонка/правило/группа, к которой относится нарушение")
    count: int = Field(..., description="Число нарушений по этой строке детализации")


class ValidationCheckResult(BaseModel):
    """Один из 10 пунктов CHECKS (TsAnalysisValidation.tsx).

    ``pending`` означает, что принудительно включённой проверке нужна
    настройка; ``skipped`` -- нейтральный пропуск в режиме auto либо
    явное отключение аналитиком. Набор значений синхронизирован с UI.
    """
    status: Literal["done", "warning", "pending", "skipped"] = Field(
        ..., description="Результат проверки либо нейтральный пропуск"
    )
    count: Optional[int] = Field(None, description="Суммарное число нарушений; None при pending/skipped")
    items: List[ValidationCheckItem] = Field(default_factory=list, description="Детализация для графика")
    scope: str = Field("dataset", description="'column' -- учитывает выбранную колонку, 'dataset' -- всегда весь датасет")
    error: Optional[str] = Field(None, description="Текст исключения, если sub-check упал (см. _safe в engine.py)")
    rule_source: Literal["system", "template", "session", "not_applicable"] = Field(
        "system",
        description="Источник эталона именно этой проверки",
    )
    mode: Literal["auto", "enabled", "disabled"] = "auto"
    status_reason: Optional[Literal["not_required", "disabled", "needs_rule"]] = None


class DatasetValidateResponse(BaseModel):
    """Ответ GET /dataset/validate -- реальная валидация session.dataframe
    по всем 10 проверкам. rules_source сообщает сводный источник правил:
    system, template либо session; у каждой проверки есть отдельный
    rule_source с учётом неприменимости к конкретному датасету.

    column (2026-08-14) -- эхо переданного query-параметра column, если
    был задан. None значит "весь датасет" (старое поведение, backward
    compatible). Часть проверок (см. ValidationCheckResult.scope) учитывают
    column, часть принципиально нет -- см. validation/engine.py::_run_all_checks.
    """
    is_valid: bool
    rules_source: Literal["system", "template", "session"] = Field(
        "system",
        description="Сводный источник: system | template | session",
    )
    validation_template_id: str = Field("system", description="Активный шаблон правил текущей сессии")
    column: Optional[str] = Field(None, description="Колонка, до которой скоупились применимые проверки; None -- весь датасет")
    total_rows: int
    total_columns: int
    type_validation_mode: Literal["profile", "schema"] = Field(
        "profile",
        description="'profile' -- только фактические типы; 'schema' -- выполнена сверка с ожидаемой Pandera-схемой",
    )
    type_profile: List[ValidationTypeProfileOut] = Field(
        default_factory=list,
        description="Фактический профиль типов колонок; переиспользует контракт columns_info вкладки «Загрузка»",
    )
    checks: Dict[str, ValidationCheckResult]


class TypeConversionSpec(BaseModel):
    column: str = Field(..., min_length=1)
    target_type: Literal["integer", "float", "datetime", "string", "boolean"]


class DatasetTypeConversionRequest(BaseModel):
    conversions: List[TypeConversionSpec] = Field(..., min_length=1, max_length=100)
    invalid_policy: Literal["reject", "coerce"] = "reject"
    apply: bool = Field(False, description="False -- preview без мутации; True -- применить к session.dataframe")


class DatasetTypeSchemaRequest(BaseModel):
    columns: List[TypeConversionSpec] = Field(..., min_length=1, max_length=100)


class DatasetTypeSchemaResponse(BaseModel):
    saved: bool = True
    columns: List[TypeConversionSpec]


class DatasetValidationRulesRequest(BaseModel):
    template_id: Literal["system", "default", "fao_prices", "macro"] = "system"
    overrides: Dict[str, Any] = Field(default_factory=dict)


class DatasetValidationRulesResponse(BaseModel):
    template_id: str
    overrides: Dict[str, Any] = Field(default_factory=dict)


class DatasetValidationCheckModesRequest(BaseModel):
    modes: Dict[str, Literal["auto", "enabled", "disabled"]] = Field(default_factory=dict)


class DatasetValidationCheckModesResponse(BaseModel):
    modes: Dict[str, Literal["auto", "enabled", "disabled"]]


class TypeConversionResultOut(BaseModel):
    column: str
    from_dtype: str
    to_dtype: str
    converted_count: int
    invalid_count: int
    invalid_examples: List[str] = Field(default_factory=list)


class DatasetTypeConversionResponse(BaseModel):
    applied: bool
    invalid_policy: Literal["reject", "coerce"]
    total_invalid: int
    target_column_reset: bool = False
    columns: List[TypeConversionResultOut]
    type_profile: List[ValidationTypeProfileOut]


class FormatProfileItemOut(BaseModel):
    column: str
    pattern: str
    threshold: float
    total_count: int
    valid_count: int
    invalid_count: int
    match_pct: Optional[float] = None
    invalid_examples: List[str] = Field(default_factory=list)


class DatasetFormatProfileResponse(BaseModel):
    rule_source: Literal["system", "template", "session", "not_applicable"]
    columns: List[FormatProfileItemOut] = Field(default_factory=list)


class DatasetFormatCorrectionRequest(BaseModel):
    columns: List[str] = Field(..., min_length=1, max_length=100)
    strategy: Literal["replace_null", "smart_replace", "normalize", "flag"] = "flag"
    apply: bool = Field(False, description="False -- preview; True -- сохранить в сессии")


class FormatCorrectionResultOut(BaseModel):
    column: str
    invalid_count: int
    changed_count: int
    still_invalid: int
    invalid_examples: List[str] = Field(default_factory=list)
    flag_column: Optional[str] = None


class DatasetFormatCorrectionResponse(BaseModel):
    applied: bool
    strategy: Literal["replace_null", "smart_replace", "normalize", "flag"]
    total_violations: int
    total_changed: int
    total_still_invalid: int
    added_columns: List[str] = Field(default_factory=list)
    columns: List[FormatCorrectionResultOut]
    profile: List[FormatProfileItemOut]


class RangeProfileItemOut(BaseModel):
    column: str
    rule_name: str
    min_allowed: Optional[float] = None
    max_allowed: Optional[float] = None
    actual_min: Optional[float] = None
    actual_max: Optional[float] = None
    total_count: int
    valid_count: int
    invalid_count: int
    invalid_pct: Optional[float] = None
    invalid_examples: List[float] = Field(default_factory=list)


class DatasetRangeProfileResponse(BaseModel):
    rule_source: Literal["system", "template", "session", "not_applicable"]
    columns: List[RangeProfileItemOut] = Field(default_factory=list)


class DatasetRangeCorrectionRequest(BaseModel):
    columns: List[str] = Field(..., min_length=1, max_length=100)
    strategy: Literal["clip", "median", "replace_null", "drop_rows", "flag"] = "clip"
    apply: bool = Field(False, description="False -- preview; True -- сохранить в сессии")


class RangeCorrectionResultOut(BaseModel):
    column: str
    invalid_count: int
    changed_count: int
    still_invalid: int
    invalid_examples: List[float] = Field(default_factory=list)
    flag_column: Optional[str] = None


class DatasetRangeCorrectionResponse(BaseModel):
    applied: bool
    strategy: Literal["clip", "median", "replace_null", "drop_rows", "flag"]
    total_violations: int
    total_changed: int
    total_still_invalid: int
    rows_removed: int = 0
    added_columns: List[str] = Field(default_factory=list)
    columns: List[RangeCorrectionResultOut]
    profile: List[RangeProfileItemOut]


class MissingProfileItemOut(BaseModel):
    column: str
    dtype: str
    semantic: Literal["numeric", "datetime", "categorical", "text"]
    total_count: int
    missing_count: int
    non_missing_count: int
    missing_pct: Optional[float] = None
    recommended_strategy: Literal[
        "none", "drop_rows", "median_mode", "mean_mode", "constant", "interpolate", "flag"
    ]
    missing_examples: List[int] = Field(default_factory=list)


class MissingRowHistogramItemOut(BaseModel):
    missing_in_row: int
    row_count: int


class DatasetMissingProfileResponse(BaseModel):
    rule_source: Literal["system", "not_applicable"]
    # Режимы остановки «Пропуски» модуля «Предобработка» -- та же семантика
    # auto/enabled/disabled, что и validation_check_modes (Task 47), но
    # применённая к остановке степпера, а не к правилу валидации: у
    # проверки пропусков нет отдельного "правила" для настройки, она
    # безусловна для любого датасета, поэтому auto и enabled расходятся
    # ТОЛЬКО в одном случае -- см. _preprocessing_missing_status в
    # apps/api/routers/session.py.
    mode: Literal["auto", "enabled", "disabled"] = "auto"
    status: Literal["done", "warning", "pending", "skipped"] = "pending"
    status_reason: Optional[Literal["not_required", "disabled"]] = None
    total_rows: int
    total_columns: int
    total_missing: int
    missing_rate_pct: Optional[float] = None
    rows_with_missing: int
    rows_with_missing_pct: Optional[float] = None
    empty_rows: int
    columns: List[MissingProfileItemOut] = Field(default_factory=list)
    row_histogram: List[MissingRowHistogramItemOut] = Field(default_factory=list)
    # PROGR-24-ORIGIN-A (spec_status_original_series.md): информационный
    # профиль по производным колонкам -- ВНЕ статуса и вне свёртки.
    # None = производных колонок в датафрейме нет (ответ обратной
    # совместимости).
    derived_summary: Optional["DerivedMissingSummaryOut"] = None


class DatasetMissingCorrectionRequest(BaseModel):
    columns: List[str] = Field(..., min_length=1, max_length=100)
    strategy: Literal["drop_rows", "median_mode", "mean_mode", "constant", "interpolate", "flag"] = "median_mode"
    apply: bool = Field(False, description="False -- preview; True -- сохранить в сессии")


class MissingColumnStatsOut(BaseModel):
    """Mean/std/median одной колонки -- используется и для "before", и для
    "after" в прогнозе влияния стратегии на статистики (перенос app.py
    "Прогноз влияния на статистики"). Поля Optional по отдельности (не
    весь объект), чтобы отличать "числовая колонка без валидных значений"
    (объект есть, поля None) от "колонка не числовая" (stats_* is None)."""
    mean: Optional[float] = None
    std: Optional[float] = None
    median: Optional[float] = None


class MissingCorrectionResultOut(BaseModel):
    column: str
    missing_count: int
    changed_count: int
    still_missing: int
    missing_examples: List[int] = Field(default_factory=list)
    flag_column: Optional[str] = None
    stats_before: Optional[MissingColumnStatsOut] = None
    stats_after: Optional[MissingColumnStatsOut] = None


class DatasetMissingCorrectionResponse(BaseModel):
    applied: bool
    strategy: str
    total_missing: int
    total_changed: int
    total_still_missing: int
    rows_removed: int = 0
    added_columns: List[str] = Field(default_factory=list)
    columns: List[MissingCorrectionResultOut]
    # Профиль ПОСЛЕ операции в канонической области (PROGR-24-ORIGIN-A):
    # флаг-колонки самой операции производные и в профиль не попадают.
    profile: List[MissingProfileItemOut]
    derived_summary: Optional["DerivedMissingSummaryOut"] = None


# ── Ручное исправление пропусков (MANUAL-MISSING-1, 2026-10-15) ──────
# Перенос legacy-функционала app.py (~7760-7930): radio-фильтр
# «Все/Пропуски/Без пропусков» → st.data_editor → «💾 Сохранить»
# (df_work.update(edited_df)). Аналитик восстановил данные из-за ошибки
# ввода и правит ячейки руками; фильтр «Только с пропусками» -- legacy
# «Пропуски», «Весь датасет» -- legacy «Все».

EditorCellValue = Union[str, float]


class MissingEditorColumnOut(BaseModel):
    """Метаданные колонки редактора. semantic -- ТА ЖЕ классификация
    _semantic_class, что у профиля остановки (вторая реализация семантики
    запрещена -- закреплённая практика платформы)."""

    column: str
    dtype: str
    semantic: Literal["numeric", "datetime", "categorical", "text"]


class MissingEditorRowOut(BaseModel):
    """Строка редактора. row_index -- ПОЗИЦИОННЫЙ индекс исходного
    датафрейма (не порядковый номер в окне/фильтре): правки адресуются
    им, поэтому missing_only-окно с несмежными позициями честно. Ячейки:
    None = NaN/None (редактор показывает пустое поле, честное отличие от
    строкового 'nan' превью /dataset), число в numeric-колонке, строка
    в остальных."""

    row_index: int = Field(..., ge=0, description="Позиционная строка исходного датафрейма")
    cells: List[Optional[EditorCellValue]]


class DatasetMissingEditorRowsResponse(BaseModel):
    """Окно строк редактора ручного исправления пропусков. Пагинация
    поверх ОБЛАСТИ ФИЛЬТРА: missing_only=False -- весь датафрейм,
    missing_only=True -- только строки df.isnull().any(axis=1)
    (legacy-маска «Пропуски»). total_rows -- счётчик области фильтра,
    по ней размечается ползунок."""

    columns: List[MissingEditorColumnOut]
    rows: List[MissingEditorRowOut]
    offset: int = Field(..., ge=0)
    limit: int = Field(..., ge=1)
    total_rows: int = Field(..., description="Строк в ОБЛАСТИ фильтра (разметка ползунка)")
    returned: int
    has_more: bool


class MissingManualEditIn(BaseModel):
    """Одна ячеечная правка. value: None/"" = очистка в NaN (контекст
    исправления пропусков: аналитик может честно ПОМЕТИТЬ пропуск);
    число -- значение numeric-колонки; строка -- значение остальных."""

    row_index: int = Field(..., ge=0)
    column: str = Field(..., min_length=1)
    value: Optional[EditorCellValue] = None


class DatasetMissingManualCorrectionsRequest(BaseModel):
    edits: List[MissingManualEditIn] = Field(..., min_length=1, max_length=10000)
    apply: bool = Field(
        True,
        description="True -- применить к сессии (set_dataframe, AUDIT-C); False -- только проверить и посчитать",
    )


class DatasetMissingManualCorrectionsResponse(BaseModel):
    """Честные счётчики: total_changed -- ФАКТИЧЕСКИ изменившиеся ячейки
    (перебор того же числа не считается; no-op apply не повышает
    data_revision -- AUDIT-C). Профиль ПОСЛЕ -- в канонической области
    (PROGR-24-ORIGIN-A)."""

    applied: bool
    total_edited_requested: int
    total_changed: int
    total_missing_before: int
    total_missing_after: int
    profile: List[MissingProfileItemOut]
    derived_summary: Optional["DerivedMissingSummaryOut"] = None


class DatasetPreprocessingCheckModesRequest(BaseModel):
    modes: Dict[str, Literal["auto", "enabled", "disabled"]] = Field(default_factory=dict)


class DatasetPreprocessingCheckModesResponse(BaseModel):
    modes: Dict[str, Literal["auto", "enabled", "disabled"]]


class MissingMatrixBinOut(BaseModel):
    bin_index: int
    row_start: int
    row_end: int
    row_count: int
    missing_share: Dict[str, float]


class DatasetMissingMatrixResponse(BaseModel):
    columns: List[str]
    bins: List[MissingMatrixBinOut] = Field(default_factory=list)
    rows_per_bin: int = 0
    total_rows: int = 0


class DatasetMissingCorrelationResponse(BaseModel):
    columns: List[str]
    matrix: List[List[Optional[float]]] = Field(default_factory=list)


class MissingDistributionGroupOut(BaseModel):
    count: int
    min: float
    q1: float
    median: float
    q3: float
    max: float
    mean: float


class DatasetMissingDistributionResponse(BaseModel):
    value_column: str
    indicator_column: str
    with_missing: Optional[MissingDistributionGroupOut] = None
    without_missing: Optional[MissingDistributionGroupOut] = None


class OutlierBoundsOut(BaseModel):
    lower: float
    upper: float


class OutlierProfileItemOut(BaseModel):
    column: str
    sample_size: int
    outlier_count: int
    outlier_pct: Optional[float] = None
    recommended_method: Literal["iqr", "zscore", "mad", "percentile"]
    bounds: Optional[OutlierBoundsOut] = None
    outlier_examples: List[int] = Field(default_factory=list)
    insufficient_sample: bool = False


class DerivedMissingSummaryOut(BaseModel):
    """Информационный профиль по производным колонкам -- ВНЕ статуса
    (spec_status_original_series.md, задача A). Гейты качества применяются
    к каноническому исходному ряду; производные колонки (разности,
    сглаживание, флаги) не возвращают свои пропуски на остановку.
    Поле -- носитель будущей нейтральной плашки мастера (задача B)."""

    total_columns: int
    total_missing: int
    affected_columns: List[str] = Field(default_factory=list)
    columns: List[MissingProfileItemOut] = Field(default_factory=list)


class DerivedOutlierSummaryOut(BaseModel):
    """Информационный профиль по производным колонкам -- ВНЕ статуса
    (spec_status_original_series.md, задача A). Всплески разностного ряда
    отвечают на другой статистический вопрос («аномально ли ПРИРАЩЕНИЕ?») и
    не окрашивают остановку «Выбросы» исходного ряда; канал -- носитель
    нейтральной плашки «На производных колонках: N всплесков» (задача B)
    и правила Наставника derived_spikes (задача C)."""

    total_columns: int
    total_numeric_columns: int
    total_outliers: int
    affected_columns: List[str] = Field(default_factory=list)
    columns: List[OutlierProfileItemOut] = Field(default_factory=list)


# PROGR-24-ORIGIN-A: DatasetMissingProfileResponse/DatasetMissingCorrectionResponse
# объявлены РАНЬШЕ Derived-классов и ссылаются на них по имени (forward ref) --
# после определения обоих классов схемы пересобираются явно.
DatasetMissingProfileResponse.model_rebuild()
DatasetMissingCorrectionResponse.model_rebuild()


# ── Ручное исправление выбросов (MANUAL-OUTLIERS-1, 2026-10-15) ───────
# Паттерн MANUAL-MISSING-1 для остановки «Выбросы»: перенос legacy app.py
# (radio «Все/Только выбросы/Только норма» → st.data_editor с маркировкой
# «Выброс/Норма» → «💾 Сохранить», блок ~8256-8334) с улучшениями.
# Схемы ПЕРЕИСПОЛЬЗУЮТ редакторные классы пропусков (MissingEditorColumnOut/
# MissingEditorRowOut/MissingManualEditIn): ячеечная правка и метаданные
# колонки -- ОДИН контракт (вторая реализация семантики запрещена --
# закреплённая практика платформы).


class DatasetOutlierEditorRowsResponse(BaseModel):
    """Окно строк редактора ручного исправления выбросов. Пагинация
    поверх ОБЛАСТИ ФИЛЬТРА: outliers_only=False -- весь датафрейм,
    outliers_only=True -- только строки хотя бы с одним выбросом
    (маска: числовые колонки КАНОНИЧЕСКОЙ области, кард-шкала iqr-1.5 --
    та же шкала, что у карточки Обзора и статуса остановки, PROGR-23/24).
    total_rows -- счётчик области фильтра, по ней размечается ползунок."""

    columns: List[MissingEditorColumnOut]
    rows: List[MissingEditorRowOut]
    offset: int = Field(..., ge=0)
    limit: int = Field(..., ge=1)
    total_rows: int = Field(..., description="Строк в ОБЛАСТИ фильтра (разметка ползунка)")
    returned: int
    has_more: bool


class DatasetOutlierManualCorrectionsRequest(BaseModel):
    """Ячеечные правки редактора выбросов -- тот же контракт, что у
    пропусков (MissingManualEditIn: None/"" = очистка в NaN -- аналитик
    честно решает, что значение -- ошибка ввода без замены; пропуск
    подхватит остановка «Пропуски»)."""

    edits: List[MissingManualEditIn] = Field(..., min_length=1, max_length=10000)
    apply: bool = Field(
        True,
        description="True -- применить к сессии (set_dataframe, AUDIT-C); False -- только проверить и посчитать",
    )


class DatasetOutlierManualCorrectionsResponse(BaseModel):
    """Честные счётчики: total_changed -- ФАКТИЧЕСКИ изменившиеся ячейки
    (перебор того же числа не считается; no-op apply не повышает
    data_revision -- AUDIT-C). total_outliers_before/after и profile --
    КАРД-ШКАЛА (iqr-1.5) канонической области (PROGR-23/24): редактор
    живёт в шкале карточки, у мастера выбросов шкала выбирается методом,
    здесь метода нет -- честная фиксированная шкала. derived_summary НЕТ:
    ячеечные правки структурно не меняют производный состав (fresh
    derived_summary отдаёт GET /dataset/outlier-profile, который Обзор
    перечитывает каскадом datasetVersion)."""

    applied: bool
    total_edited_requested: int
    total_changed: int
    total_outliers_before: int
    total_outliers_after: int
    profile: List[OutlierProfileItemOut]


class DatasetOutlierProfileResponse(BaseModel):
    rule_source: Literal["system", "not_applicable"]
    mode: Literal["auto", "enabled", "disabled"] = "auto"
    status: Literal["done", "warning", "pending", "skipped"] = "pending"
    status_reason: Optional[Literal["not_required", "disabled"]] = None
    method: Literal["iqr", "zscore", "mad", "percentile"]
    total_rows: int
    total_numeric_columns: int
    total_outliers: int
    outlier_rate_pct: Optional[float] = None
    affected_columns: List[str] = Field(default_factory=list)
    columns: List[OutlierProfileItemOut] = Field(default_factory=list)
    # PROGR-24-ORIGIN-A: профиль по производным колонкам -- ВНЕ статуса
    # (информационный канал). None = производных колонок нет.
    derived_summary: Optional[DerivedOutlierSummaryOut] = None


class DatasetOutlierCorrectionRequest(BaseModel):
    columns: List[str] = Field(..., min_length=1, max_length=100)
    strategy: Literal["drop_rows", "cap", "median", "flag"] = "cap"
    method: Literal["iqr", "zscore", "mad", "percentile"] = "iqr"
    param: Optional[Any] = None
    use_residual: bool = False
    date_column: Optional[str] = None
    apply: bool = Field(False, description="False -- preview; True -- сохранить в сессии")


class OutlierCorrectionResultOut(BaseModel):
    column: str
    outlier_count: int
    changed_count: int
    still_outliers: int
    outlier_examples: List[int] = Field(default_factory=list)
    flag_column: Optional[str] = None
    stats_before: Optional[MissingColumnStatsOut] = None
    stats_after: Optional[MissingColumnStatsOut] = None


class OutlierScatterPointOut(BaseModel):
    x: int
    y: float


class DatasetOutlierLineResponse(BaseModel):
    """Точки для «Линейного» графика вкладки визуализаций остановки
    «Выбросы» -- прямое переиспользование build_scatter_series
    (apps/api/chart_data.py), тот же контракт, что и у графика
    распределения на вкладке «Загрузка» (гарантирует сохранение
    глобальных min/max и IQR-выбросов при LTTB-сэмплинге).

    bounds -- границы метода обнаружения в единицах исходной величины
    (method_bounds, тот же источник, что у гистограммы): линейный график
    рисует их горизонтальными линиями, чтобы результат исправления был
    верифицируем глазами -- после кэпирования прижатые значения лежат НА
    границе, за пунктиром точек нет (дефект 2026-09-25 «график не
    изменился после кэпирования»)."""
    points: List[OutlierScatterPointOut] = Field(default_factory=list)
    sampled: bool = False
    sampling_method: Optional[str] = None
    bounds: Optional[OutlierBoundsOut] = None
    original_count: int = 0
    # SVIS-06: единицы исходной величины (доверенный слой SVIS-02);
    # bounds -- в единицах исходной величины, как и прежде.
    units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Единицы исходной величины (доверенный слой SVIS-02, XOR SVIS-01)",
    )


class OutlierHistogramBinOut(BaseModel):
    x0: float
    x1: float
    count: int


class DatasetOutlierHistogramResponse(BaseModel):
    bins: List[OutlierHistogramBinOut] = Field(default_factory=list)
    bounds: Optional[OutlierBoundsOut] = None
    # SVIS-06: единицы оси X (доверенный слой SVIS-02).
    units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Единицы исходной величины (доверенный слой SVIS-02, XOR SVIS-01)",
    )


class OutlierDensityPointOut(BaseModel):
    x: float
    y: float


class DatasetOutlierDensityResponse(BaseModel):
    points: Optional[List[OutlierDensityPointOut]] = None
    # SVIS-06: единицы оси X плотности (доверенный слой SVIS-02).
    units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Единицы исходной величины (доверенный слой SVIS-02, XOR SVIS-01)",
    )


class OutlierBoxplotGroupOut(BaseModel):
    count: int
    min: float
    q1: float
    median: float
    q3: float
    max: float
    mean: float


class DatasetOutlierBoxplotResponse(BaseModel):
    column: str
    outliers: Optional[OutlierBoxplotGroupOut] = None
    normal: Optional[OutlierBoxplotGroupOut] = None
    # SVIS-06: единицы оси Y (доверенный слой SVIS-02).
    units: UnitDeclaration = Field(
        default_factory=lambda: UnitDeclaration(value=None, reason="unknown"),
        description="Единицы исходной величины (доверенный слой SVIS-02, XOR SVIS-01)",
    )


class DatasetOutlierCorrectionResponse(BaseModel):
    applied: bool
    strategy: str
    method: str
    used_residual: bool = False
    total_outliers: int
    total_changed: int
    total_still_outliers: int
    rows_removed: int = 0
    added_columns: List[str] = Field(default_factory=list)
    columns: List[OutlierCorrectionResultOut]
    profile: List[OutlierProfileItemOut]
    # G345-фикс (PROGR-23): честный исход операции в КАРТОЧНОЙ шкале
    # (фиксированный iqr-1.5 -- метод карточки остановки, фронт
    # TsAnalysisPreprocessing.tsx запрашивает карточку только им):
    # status -- статус остановки «Выбросы» ПОСЛЕ операции (для preview --
    # по копии, гипотетический; для apply -- по исправленным данным),
    # total_outliers_after -- число выбросов по карточной шкале после
    # операции. Носители честного баннера мастера (Г4: «профиль
    # пересчитан» при оставшихся выбросах) и payload-статуса
    # correction_applied в трассе (класс C5 G345 -- last-wins).
    status: Optional[Literal["done", "warning", "pending", "skipped"]] = None
    total_outliers_after: Optional[int] = None
    # PROGR-24-ORIGIN-A: информационный профиль производных колонок ПОСЛЕ
    # операции (тем же методом, что и основной профиль ответа), вне статуса.
    derived_summary: Optional[DerivedOutlierSummaryOut] = None


class InclusionInvalidValueOut(BaseModel):
    value: str
    count: int


class InclusionProfileItemOut(BaseModel):
    column: str
    allowed_values: List[Any] = Field(default_factory=list)
    allowed_count: int
    total_count: int
    valid_count: int
    invalid_count: int
    invalid_pct: Optional[float] = None
    invalid_values: List[InclusionInvalidValueOut] = Field(default_factory=list)
    default_value: Optional[Any] = None
    default_valid: bool = False
    supported_actions: List[str] = Field(default_factory=list)


class DatasetInclusionProfileResponse(BaseModel):
    rule_source: Literal["system", "template", "session", "not_applicable"]
    columns: List[InclusionProfileItemOut] = Field(default_factory=list)


class DatasetInclusionCorrectionRequest(BaseModel):
    columns: List[str] = Field(..., min_length=1, max_length=100)
    strategy: Literal["mode", "replace_null", "drop_rows", "replace_default", "flag"] = "mode"
    apply: bool = Field(False, description="False -- preview; True -- сохранить в сессии")


class InclusionCorrectionResultOut(BaseModel):
    column: str
    invalid_count: int
    changed_count: int
    still_invalid: int
    replacement_value: Optional[Any] = None
    flag_column: Optional[str] = None


class DatasetInclusionCorrectionResponse(BaseModel):
    applied: bool
    strategy: Literal["mode", "replace_null", "drop_rows", "replace_default", "flag"]
    total_violations: int
    total_changed: int
    total_still_invalid: int
    rows_removed: int = 0
    added_columns: List[str] = Field(default_factory=list)
    columns: List[InclusionCorrectionResultOut]
    profile: List[InclusionProfileItemOut]


class ReferentialProfileItemOut(BaseModel):
    rule_index: int
    rule_name: str
    child_column: str
    allowed_values: List[Any] = Field(default_factory=list)
    reference_count: int
    applicable: bool
    applicability_message: Optional[str] = None
    total_count: int
    valid_count: int
    invalid_count: Optional[int] = None
    invalid_pct: Optional[float] = None
    invalid_values: List[InclusionInvalidValueOut] = Field(default_factory=list)
    default_value: Optional[Any] = None
    default_valid: bool = False
    supported_actions: List[str] = Field(default_factory=list)


class DatasetReferentialProfileResponse(BaseModel):
    rule_source: Literal["system", "template", "session", "not_applicable"]
    rules: List[ReferentialProfileItemOut] = Field(default_factory=list)


class DatasetReferentialCorrectionRequest(BaseModel):
    rule_indices: List[int] = Field(..., min_length=1, max_length=100)
    strategy: Literal["mode", "replace_null", "drop_rows", "replace_default", "flag"] = "mode"
    apply: bool = Field(False, description="False -- preview; True -- сохранить в сессии")


class ReferentialCorrectionResultOut(BaseModel):
    rule_index: int
    rule_name: str
    child_column: str
    invalid_count: int
    changed_count: int
    still_invalid: int
    replacement_value: Optional[Any] = None
    flag_column: Optional[str] = None


class DatasetReferentialCorrectionResponse(BaseModel):
    applied: bool
    strategy: Literal["mode", "replace_null", "drop_rows", "replace_default", "flag"]
    total_violations: int
    total_changed: int
    total_still_invalid: int
    rows_removed: int = 0
    added_columns: List[str] = Field(default_factory=list)
    rules: List[ReferentialCorrectionResultOut]
    profile: List[ReferentialProfileItemOut]


class TextQualityIssueCountsOut(BaseModel):
    garbage: int = 0
    empty: int = 0
    too_short: int = 0
    too_long: int = 0
    whitespace: int = 0
    pattern: int = 0


class TextQualityProfileItemOut(BaseModel):
    column: str
    total_count: int
    valid_count: int
    invalid_count: int
    invalid_pct: Optional[float] = None
    min_length: int
    max_length: int
    issue_counts: TextQualityIssueCountsOut
    invalid_examples: List[str] = Field(default_factory=list)
    supported_actions: List[str] = Field(default_factory=list)


class DatasetTextQualityProfileResponse(BaseModel):
    rule_source: Literal["system", "template", "session", "not_applicable"]
    columns: List[TextQualityProfileItemOut] = Field(default_factory=list)


class DatasetTextQualityCorrectionRequest(BaseModel):
    columns: List[str] = Field(..., min_length=1, max_length=100)
    strategy: Literal["normalize", "replace_null", "drop_rows", "replace_unknown", "flag"] = "normalize"
    apply: bool = Field(False, description="False -- preview; True -- сохранить в сессии")


class TextQualityCorrectionResultOut(BaseModel):
    column: str
    invalid_count: int
    changed_count: int
    still_invalid: int
    flag_column: Optional[str] = None


class DatasetTextQualityCorrectionResponse(BaseModel):
    applied: bool
    strategy: Literal["normalize", "replace_null", "drop_rows", "replace_unknown", "flag"]
    total_violations: int
    total_changed: int
    total_still_invalid: int
    rows_removed: int = 0
    added_columns: List[str] = Field(default_factory=list)
    columns: List[TextQualityCorrectionResultOut]
    profile: List[TextQualityProfileItemOut]


class RegularityGapExampleOut(BaseModel):
    previous_date: str
    current_date: str
    missing_periods: int


class RegularityGroupOut(BaseModel):
    group: str
    observations: int
    inferred_frequency: Optional[str] = None
    modal_interval: Optional[str] = None
    gap_count: int
    missing_period_count: int
    duplicate_count: int
    sort_violations: int
    gap_examples: List[RegularityGapExampleOut] = Field(default_factory=list)


class RegularityProfileOut(BaseModel):
    applicable: bool
    applicability_message: Optional[str] = None
    date_column: Optional[str] = None
    entity_column: Optional[str] = None
    target_frequency: Optional[str] = None
    detected_frequency: Optional[str] = None
    gap_threshold_multiplier: float = 1.5
    is_sorted: bool
    sort_violations: int
    invalid_date_count: int
    duplicate_count: int
    gap_count: int
    missing_period_count: int
    total_violations: int
    groups: List[RegularityGroupOut] = Field(default_factory=list)
    supported_actions: List[str] = Field(default_factory=list)


class DatasetRegularityProfileResponse(BaseModel):
    rule_source: Literal["system", "template", "session", "not_applicable"]
    profile: RegularityProfileOut


class DatasetRegularityCorrectionRequest(BaseModel):
    strategy: Literal["sort", "interpolate", "ffill", "bfill", "asfreq", "fictitious_zero", "flag"] = "interpolate"
    frequency: Optional[str] = None
    apply: bool = Field(False, description="False -- preview; True -- сохранить в сессии")


class DatasetRegularityCorrectionResponse(BaseModel):
    applied: bool
    strategy: str
    frequency: Optional[str] = None
    rows_before: int
    rows_after: int
    rows_added: int
    duplicates_aggregated: int
    total_violations_before: int
    total_violations_after: int
    sort_violations_before: int
    sort_violations_after: int
    added_columns: List[str] = Field(default_factory=list)
    profile: RegularityProfileOut


class DatasetPreprocessingRegularityProfileResponse(BaseModel):
    """Обёртка RegularityProfileOut для остановки «Регулярность» модуля
    «Предобработка» -- тот же профиль, что и у «Валидации», но с полями
    mode/status/status_reason режима остановки (auto/enabled/disabled),
    как у DatasetMissingProfileResponse/DatasetOutlierProfileResponse.
    У «Регулярности» тоже нет отдельного настраиваемого «правила»: она
    либо применима (найдена колонка с датой, ≥2 корректных меток), либо
    нет -- то же самое разграничение auto/enabled, что и у Пропусков/
    Выбросов (расходятся только через explicit disabled)."""
    mode: Literal["auto", "enabled", "disabled"] = "auto"
    status: Literal["done", "warning", "pending", "skipped"] = "pending"
    status_reason: Optional[Literal["not_required", "disabled"]] = None
    profile: RegularityProfileOut


class RegularityIntervalBucketOut(BaseModel):
    """Один бин гистограммы интервалов между соседними наблюдениями --
    данные для графика «Интервалы» Обзора остановки «Регулярность»."""
    x0: float
    x1: float
    count: int


class DatasetRegularityIntervalsResponse(BaseModel):
    group: str
    unit: Literal["seconds"] = "seconds"
    bins: List[RegularityIntervalBucketOut] = Field(default_factory=list)
    modal_seconds: Optional[float] = None
    threshold_seconds: Optional[float] = None


class RegularityTimelineEventOut(BaseModel):
    date: str
    kind: Literal["gap", "duplicate", "sort_violation"]
    group: str


class DatasetRegularityTimelineResponse(BaseModel):
    date_column: Optional[str] = None
    entity_column: Optional[str] = None
    min_date: Optional[str] = None
    max_date: Optional[str] = None
    events: List[RegularityTimelineEventOut] = Field(default_factory=list)
    truncated: bool = False


class SufficiencyCheckOut(BaseModel):
    id: str
    label: str
    actual: int
    threshold: int
    unit: str
    passed: bool
    deficit: int
    models: str


class SufficiencyThresholdOut(BaseModel):
    id: str
    label: str
    threshold: int
    unit: str
    models: str


class SufficiencyGroupOut(BaseModel):
    group: str
    rows_total: int
    valid_observations: int
    invalid_target_count: int
    invalid_date_count: int
    unique_timestamps: int
    frequency: Optional[str] = None
    seasonal_period: int
    seasonal_cycles: int
    failed_checks: int
    passed_checks: int
    checks: List[SufficiencyCheckOut] = Field(default_factory=list)
    available_capabilities: List[str] = Field(default_factory=list)
    unavailable_capabilities: List[str] = Field(default_factory=list)


class SufficiencyProfileOut(BaseModel):
    applicable: bool
    applicability_message: Optional[str] = None
    date_column: Optional[str] = None
    entity_column: Optional[str] = None
    target_column: Optional[str] = None
    frequency: Optional[str] = None
    seasonal_period: Optional[int] = None
    groups_total: int
    sufficient_groups: int
    insufficient_groups: int
    total_failed_checks: int
    groups: List[SufficiencyGroupOut] = Field(default_factory=list)
    thresholds: List[SufficiencyThresholdOut] = Field(default_factory=list)
    supported_actions: List[str] = Field(default_factory=list)


class DatasetSufficiencyProfileResponse(BaseModel):
    rule_source: Literal["system", "template", "session", "not_applicable"]
    plan: Dict[str, Any] = Field(default_factory=dict)
    profile: SufficiencyProfileOut


class DatasetSufficiencyPlanRequest(BaseModel):
    strategy: Literal["restrict_models", "flag_groups", "drop_groups"] = "restrict_models"
    apply: bool = Field(False, description="False -- preview; True -- сохранить решение в сессии")


class DatasetSufficiencyPlanResponse(BaseModel):
    applied: bool
    strategy: str
    rows_before: int
    rows_after: int
    rows_removed: int
    added_columns: List[str] = Field(default_factory=list)
    eligible_groups: List[str] = Field(default_factory=list)
    insufficient_groups: List[str] = Field(default_factory=list)
    profile: SufficiencyProfileOut


class ConsistencyProfileItemOut(BaseModel):
    rule_index: int
    rule_name: str
    rule_type: str
    description: Optional[str] = None
    columns: List[str] = Field(default_factory=list)
    time_column: Optional[str] = None
    group_column: Optional[str] = None
    applicable: bool
    applicability_message: Optional[str] = None
    checked_count: int = 0
    valid_count: int = 0
    invalid_count: Optional[int] = None
    affected_rows: int = 0
    invalid_examples: List[str] = Field(default_factory=list)
    supported_actions: List[str] = Field(default_factory=list)


class DatasetConsistencyProfileResponse(BaseModel):
    rule_source: Literal["system", "template", "session", "not_applicable"]
    rules: List[ConsistencyProfileItemOut] = Field(default_factory=list)


class DatasetConsistencyCorrectionRequest(BaseModel):
    rule_indices: List[int] = Field(..., min_length=1, max_length=100)
    strategy: Literal["sort_chronology", "drop_rows", "replace_null", "flag"] = "flag"
    apply: bool = Field(False, description="False -- preview; True -- сохранить в сессии")


class ConsistencyCorrectionResultOut(BaseModel):
    rule_index: int
    rule_name: str
    invalid_count: int
    affected_rows: int
    changed_count: int
    still_invalid: int
    flag_column: Optional[str] = None


class DatasetConsistencyCorrectionResponse(BaseModel):
    applied: bool
    strategy: Literal["sort_chronology", "drop_rows", "replace_null", "flag"]
    total_violations: int
    total_changed: int
    total_still_invalid: int
    rows_removed: int = 0
    added_columns: List[str] = Field(default_factory=list)
    rules: List[ConsistencyCorrectionResultOut]
    profile: List[ConsistencyProfileItemOut]


class UniquenessGroupOut(BaseModel):
    key_values: Dict[str, str] = Field(default_factory=dict)
    occurrences: int
    redundant_rows: int
    row_numbers: List[int] = Field(default_factory=list)


class UniquenessProfileOut(BaseModel):
    applicable: bool
    applicability_message: Optional[str] = None
    mode: Literal["composite_key", "inferred_key", "full_row"]
    key_columns: List[str] = Field(default_factory=list)
    total_rows: int
    valid_rows: int
    duplicate_rows: Optional[int] = None
    duplicate_groups: Optional[int] = None
    redundant_rows: Optional[int] = None
    duplicate_pct: Optional[float] = None
    groups: List[UniquenessGroupOut] = Field(default_factory=list)
    supported_actions: List[str] = Field(default_factory=list)


class DatasetUniquenessProfileResponse(BaseModel):
    rule_source: Literal["system", "template", "session", "not_applicable"]
    profile: UniquenessProfileOut


class DatasetUniquenessCorrectionRequest(BaseModel):
    strategy: Literal["keep_first", "keep_last", "drop_all", "aggregate", "flag"] = "keep_first"
    apply: bool = Field(False, description="False -- preview; True -- сохранить в сессии")


class DatasetUniquenessCorrectionResponse(BaseModel):
    applied: bool
    strategy: Literal["keep_first", "keep_last", "drop_all", "aggregate", "flag"]
    duplicate_rows: int
    redundant_rows: int
    rows_changed: int
    rows_removed: int
    still_duplicate_rows: int
    added_columns: List[str] = Field(default_factory=list)
    profile: UniquenessProfileOut


class DatasetSummaryOut(BaseModel):
    """Сводка по активному датасету сессии -- для Home page ("Рабочий стол")."""
    dataset_id: str
    name: str
    rows: int
    columns: int
    size_label: str


class SessionStateResponse(BaseModel):
    """Состояние AnalysisSession -- см. apps/api/session_store.py.
    Sessions-aware Home page решает "рабочий стол vs онбординг/маркетинг"
    по полю has_active_dataset.

    Phase 0.5: target_column -- выбранная прогнозируемая колонка (мост
    Upload → Backtest). None, если пользователь ещё не выбрал.
    """
    has_active_dataset: bool
    dataset: Optional[DatasetSummaryOut] = None
    stages: Dict[str, str]
    last_active_stage: Optional[str] = None
    target_column: Optional[str] = None
    # PROGR-25-A: происхождение выбора (spec_progress_target_column.md
    # §4-A): "auto" -- авто-фиксация при загрузке; "user" -- ручной выбор;
    # None -- старый корпус (без source), читается как "user". Аддитивно.
    target_column_source: Optional[str] = None
    date_column: Optional[str] = None
    # AUDIT-C (контракт docs/progress_audit_contract.md §3.4/§14):
    # серверный контекст расчёта -- вычисляется сервером от run_id +
    # компонентов (fingerprint+ревизия данных/target/date); фронт контекст
    # не создаёт догадками и счётчик версий не поставляет (план §6 GREEN).
    # None -- нет активного датасета или запуск не зафиксирован.
    context_id: Optional[str] = None
    # Число применённых мутаций контента данных с момента загрузки
    # (no-op не учитывается). Аддитивно; 0 -- начальная/неизвестная.
    data_revision: int = 0
    updated_at: Optional[str] = None


# ── Target column (Phase 0.5) ──

class TargetColumnRequest(BaseModel):
    """Запрос: установить выбранную прогнозируемую колонку."""
    column: str = Field(..., description="Имя колонки в загруженном датасете")


class TargetColumnResponse(BaseModel):
    """Ответ: текущая target_column + список доступных числовых колонок.

    available_columns нужен UI для отрисовки селектора. Содержит ТОЛЬКО
    числовые колонки -- target для TS-прогноза должен быть числовым.

    suggested_column -- рекомендация для UI, когда target_column ещё не
    выбран: первый кандидат единого правила исследуемого признака
    (apps/api/target_column_rule.py, PROGR-25-A): числовые минус
    session.date_column и реестр производных (канон PROGR-24), ранжирование
    не вводится (§6 спеки). Раньше каждая вкладка (Загрузка/Валидация)
    считала свой дефолт независимо -- отсюда несогласованность между
    вкладками и выбор 'Year' вместо 'Price' на датасетах вида FAO
    (Country, Year, Price, ...). Единая эвристика на бэкенде --
    единственный источник истины для ВСЕХ фронтендов. None только если
    кандидатов нет (нет числовых колонок либо все -- дата-ось/производные).

    target_column_source (PROGR-25-A, аддитивно): "auto" -- зафиксирован
    автоматически при загрузке; "user" -- ручной выбор; None -- старый
    корпус (читается как "user").
    """
    target_column: Optional[str] = None
    target_column_source: Optional[str] = None
    suggested_column: Optional[str] = None
    available_columns: List[str] = Field(
        default_factory=list,
        description="Числовые колонки, доступные для выбора как target",
    )
    has_dataset: bool = Field(
        False, description="Загружен ли датасет (если нет -- выбор target невозможен)"
    )
    passport_history_reset: bool = Field(
        False,
        description="Смена target сбросила историю несопоставимых паспортов",
    )


# ── Date column + session passports ──

PassportStage = Literal["start", "validation", "exit", "modeling_entry"]


class DateColumnRequest(BaseModel):
    # UPLOAD-RECOMP-2 (2026-10-20), §3.1: подтверждение структуры
    # аналитиком -- явное подтверждение снимает искусственный гейт
    # score>=0.7 (аналитик взял ответственность, семантика PROGR-14-A
    # «явный выбор снимает»); confirmed=False -- прежний контракт
    # (обратная совместимость существующих вызовов). column может нести
    # маркер «(не использовать)» -- легитимное подтверждение отсутствия
    # временной колонки (date_column=None).
    column: str = Field(..., min_length=1, description="Имя временной колонки или маркер «(не использовать)»")
    confirmed: bool = Field(
        False,
        description="Явное подтверждение аналитика: True -- снимает гейт score>=0.7; False -- прежний контракт",
    )


class EntityFilterRequest(BaseModel):
    """UPLOAD-RECOMP-2 §3.3, микросервис 1 «Фильтр сущности»:
    сведение панели к одному ряду одной сущности. value=None +
    apply=False -- опрос доступных значений entity-колонки (селектор
    UI); value + apply=False -- preview результата; apply=True --
    сохранение в сессии."""

    entity_col: str = Field(..., min_length=1, description="Группирующая колонка (сущность)")
    date_col: Optional[str] = Field(None, description="Временная колонка для статистик preview (по умолчанию -- session.date_column)")
    value: Optional[str] = Field(None, description="Значение сущности; None -- только доступные значения")
    apply: bool = Field(False, description="False -- preview; True -- сохранить в сессии")


class EntityFilterResponse(BaseModel):
    applied: bool
    entity_col: str
    value: Optional[str] = None
    available_values: List[str] = Field(default_factory=list)
    available_values_truncated: bool = False
    n_rows_before: int = 0
    n_rows_after: Optional[int] = None
    n_dates: Optional[int] = None
    date_min: Optional[str] = None
    date_max: Optional[str] = None
    frequency: Optional[str] = None


class PanelAggregateRequest(BaseModel):
    """UPLOAD-RECOMP-2 §3.3, микросервис 2 «Агрегация по времени»:
    панель -> один агрегированный ряд по сущностям. Группировка ТОЛЬКО
    по date_col: числовые -- func, нечисловые -- first; entity-колонка
    удаляется из результата с пометкой."""

    date_col: str = Field(..., min_length=1, description="Временная колонка группировки")
    entity_col: Optional[str] = Field(None, description="Группирующая колонка панели (удаляется из результата)")
    func: Literal["mean", "sum", "median", "min", "max"] = "mean"
    apply: bool = Field(False, description="False -- preview; True -- сохранить в сессии")


class PanelAggregateResponse(BaseModel):
    applied: bool
    date_col: str
    func: str
    n_rows_before: int = 0
    n_rows_after: Optional[int] = None
    n_dates: int = 0
    n_dates_skipped: int = 0
    n_rows_dropped_invalid_date: int = 0
    dropped_columns: List[str] = Field(default_factory=list)
    numeric_columns: List[str] = Field(default_factory=list)
    first_kept_columns: List[str] = Field(default_factory=list)


class DateColumnCandidateOut(BaseModel):
    name: str
    score: float = Field(..., ge=0, le=1)


class DateColumnResponse(BaseModel):
    date_column: Optional[str] = None
    suggested_column: Optional[str] = None
    candidates: List[DateColumnCandidateOut] = Field(default_factory=list)
    has_dataset: bool = False
    passport_history_reset: bool = False


class PassportPointStatusOut(BaseModel):
    captured: bool = False
    captured_at: Optional[str] = None
    is_stale: Optional[bool] = None
    fingerprint: Optional[str] = None
    history_count: int = 0


class PassportCheckpointStatusOut(PassportPointStatusOut):
    checkpoint_id: Optional[str] = None
    snapshot_id: Optional[str] = None
    source_stage: Optional[PassportStage] = None
    reused_snapshot: Optional[bool] = None


class DatasetPassportStatusResponse(BaseModel):
    has_dataset: bool
    target_column: Optional[str] = None
    date_column: Optional[str] = None
    series_ready: bool = False
    reason: Optional[str] = None
    current_fingerprint: Optional[str] = None
    start: PassportPointStatusOut
    validation: PassportPointStatusOut
    exit: PassportPointStatusOut
    modeling_entry: PassportCheckpointStatusOut


class DatasetPassportCaptureResponse(BaseModel):
    snapshot_id: str
    stage: PassportStage
    passport: Dict[str, Any]
    fingerprint: str
    target_column: str
    date_column: Optional[str] = None
    captured_at: str
    checkpoint_id: Optional[str] = None
    source_stage: Optional[PassportStage] = None
    reused_snapshot: bool = False


class PassportComparisonPairOut(BaseModel):
    from_stage: PassportStage
    to_stage: PassportStage
    from_snapshot_id: str
    to_snapshot_id: str
    comparison: Dict[str, Any]


class PassportCheckpointOut(BaseModel):
    checkpoint_id: str
    stage: Literal["modeling_entry"]
    snapshot_id: str
    source_stage: PassportStage
    reused_snapshot: bool
    unchanged_from_previous: bool
    confirmed_at: str


class DatasetPassportCompareResponse(BaseModel):
    target_column: str
    date_column: Optional[str] = None
    path: List[PassportStage]
    comparisons: List[PassportComparisonPairOut]
    checkpoint: Optional[PassportCheckpointOut] = None


# ── Управление правилами валидации ──

class RulesTemplate(BaseModel):
    """Один доступный шаблон правил."""
    id: str = Field(..., description="Идентификатор шаблона (совпадает с именем YAML без расширения)")
    label: str = Field(..., description="Человекочитаемое название")
    description: Optional[str] = Field(None, description="Краткое описание шаблона")


class RulesTemplatesResponse(BaseModel):
    """Ответ: список доступных шаблонов."""
    templates: List[RulesTemplate]


class RangeRule(BaseModel):
    """Одно правило диапазона (ranges[] из YAML)."""
    name: Optional[str] = None
    keywords: List[str] = Field(default_factory=list)
    min: Optional[float] = None
    max: Optional[float] = None
    description: Optional[str] = None


class RulesContent(BaseModel):
    """Содержимое загруженного шаблона правил."""
    ranges: List[RangeRule] = Field(default_factory=list)
    inclusion: Optional[Dict[str, Any]] = None
    consistency: Optional[List[Dict[str, Any]]] = None
    uniqueness: Optional[Dict[str, Any]] = None
    formats: Optional[Dict[str, Any]] = None
    referential: Optional[List[Dict[str, Any]]] = None
    text_quality: Optional[Dict[str, Any]] = None
    regularity: Optional[Dict[str, Any]] = None
    outliers: Optional[Dict[str, Any]] = None
    sufficiency: Optional[Dict[str, Any]] = None


class RulesLoadResponse(BaseModel):
    """Ответ: загруженные правила из шаблона."""
    template_id: str
    rules: RulesContent


class ValidateWithRulesRequest(BaseModel):
    """Запрос: запустить валидацию по шаблону правил."""
    template_id: str = Field(..., description="Идентификатор шаблона")
    series: List[SeriesPoint] = Field(..., min_length=1)


class ValidateSummary(BaseModel):
    """Сводка результатов валидации."""
    total_errors: int = 0
    total_warnings: int = 0
    checks_run: int = 0


class ValidateWithRulesResponse(BaseModel):
    """Ответ: результаты валидации."""
    is_valid: bool
    summary: ValidateSummary
    errors: List[Dict[str, Any]] = Field(default_factory=list)
    warnings: List[Dict[str, Any]] = Field(default_factory=list)


# ── Обновление правил in-memory ──

class RulesUpdateRequest(BaseModel):
    """Запрос: обновить диапазоны правил для шаблона (in-memory, не файл)."""
    template_id: str = Field(..., description="Идентификатор шаблона")
    ranges: List[RangeRule] = Field(..., description="Обновлённый список диапазонов")


class RulesUpdateResponse(BaseModel):
    """Ответ: подтверждение обновления правил."""
    template_id: str
    updated_ranges_count: int
    message: str = "Правила обновлены in-memory. Перезапустите валидацию."
    """Ответ: подтверждение обновления правил."""
    template_id: str
    updated_ranges_count: int
    message: str = "Правила обновлены in-memory. Перезапустите валидацию."


# ── Моделирование: пул кандидатов ──

class DataProfileRequest(BaseModel):
    """Профиль данных — вход движка применимости."""
    n_observations: int = Field(..., ge=1, description="Число наблюдений")
    n_series: int = Field(1, ge=1, description="Число временных рядов")
    n_exogenous: int = Field(0, ge=0, description="Число экзогенных признаков")
    is_regular: bool = Field(True, description="Регулярность временного индекса")
    frequency: str = Field("M", description="Частота ряда (D/W/M/Q/Y)")
    has_seasonality: bool = Field(False, description="Наличие сезонности")
    seasonal_periods: List[int] = Field(default_factory=list, description="Сезонные периоды")
    is_stationary_or_diffable: bool = Field(True, description="Стационарность или дифференцируемость")
    is_cointegrated: bool = Field(False, description="Коинтеграция (для многомерных)")
    has_negative_values: bool = Field(False, description="Наличие отрицательных значений")
    has_volatility_clustering: bool = Field(False, description="Кластеризация волатильности")
    domain: str = Field("other", description="Предметная область (financial/macro/price/other)")
    missing_ratio: float = Field(0.0, ge=0.0, le=1.0, description="Доля пропусков")
    outlier_ratio: float = Field(0.0, ge=0.0, le=1.0, description="Доля выбросов")
    has_holidays: bool = Field(False, description="Наличие праздничных эффектов")
    gpu_available: bool = Field(False, description="Доступность GPU")
    feature_engineering_applied: bool = Field(False, description="Feature engineering выполнен")


class ModelStageCapability(BaseModel):
    """Статическая возможность модели на одной стадии Modeling."""
    status: Literal["available", "not_applicable", "blocked", "not_implemented"]
    required: bool
    action: Optional[Literal["backtest", "tune", "diagnostics"]] = None
    reason: str


class ModelCandidate(BaseModel):
    """Один кандидат в пуле моделирования."""
    model_id: str
    model_name: str
    family_id: str
    level: str = Field(..., description="Уровень применимости")
    rule_id: Optional[str] = Field(None, description="ID правила, определившего уровень")
    message: str = Field("", description="Пояснение уровня применимости")
    rank: int = Field(1, ge=1, description="Ранг уровня (1=RECOMMENDED)")
    platform_status: Literal["ready", "catalog_only"] = Field(
        ..., description="Наличие реальной production-реализации модели",
    )
    available_actions: List[Literal["backtest", "tune", "diagnostics"]] = Field(
        default_factory=list,
        description="Только действия, реально поддержанные backend",
    )
    blocking_reason: Optional[str] = Field(
        None, description="Почему модель нельзя запустить для текущего контекста",
    )
    stage_capabilities: Dict[str, ModelStageCapability] = Field(
        default_factory=dict,
        description="Полная capability-матрица модели по 11 стадиям Modeling",
    )
    execution_contract: Optional[Dict[str, Any]] = Field(
        None,
        description="Подписанный Model Execution Contract v2 для runnable-модели",
    )


class CandidatesRequest(BaseModel):
    """Запрос: получить пул кандидатов для моделирования."""
    profile: DataProfileRequest
    min_level: Optional[str] = Field(
        "CONDITIONALLY_APPLICABLE",
        description="Минимальный уровень применимости для включения в пул",
    )


class CandidatesStatistics(BaseModel):
    """Статистика по пулу кандидатов."""
    total_candidates: int
    by_level: Dict[str, int] = Field(default_factory=dict)
    total_models_in_spec: int = Field(0, description="Общее число моделей в спецификации")
    runnable_candidates: int = Field(0, description="Кандидаты с доступным production backtest")
    catalog_only_candidates: int = Field(0, description="Модели полного каталога без production backtest")
    blocked_candidates: int = Field(0, description="Production-модели полного каталога, заблокированные текущими данными")


class CandidatesResponse(BaseModel):
    """Ответ: пул кандидатов для моделирования."""
    candidates: List[ModelCandidate]
    catalog: List[ModelCandidate] = Field(
        default_factory=list,
        description=(
            "Полный каталог моделей спецификации, включая NOT_RECOMMENDED "
            "и NOT_APPLICABLE; candidates остаётся профильным shortlist"
        ),
    )
    statistics: CandidatesStatistics
    spec_version: str = Field("", description="Версия спецификации modeling.yaml")
    capability_contract_version: str = Field(
        "", description="Версия единого stage capability-контракта",
    )
    execution_contract_version: str = Field(
        "", description="Версия typed model execution boundary",
    )


# ── Моделирование: бэктест ──

class BacktestRequest(BaseModel):
    """Запрос: запустить бэктест для одной модели."""
    model_id: str = Field(..., description="Идентификатор модели (из пула кандидатов)")
    profile: DataProfileRequest
    train_ratio: float = Field(
        0.8, ge=0.5, le=0.95,
        description="Доля обучающей выборки (остальное — тест)",
    )


class BacktestMetrics(BaseModel):
    """Метрики бэктеста."""
    mae: float = Field(..., description="Mean Absolute Error")
    rmse: float = Field(..., description="Root Mean Squared Error")
    mape: Optional[float] = Field(None, description="MAPE (%); null, если в holdout нет ненулевых фактов")
    mase: Optional[float] = Field(None, description="MASE с train-only seasonal scale; null при нулевом scale")
    smape: Optional[float] = Field(None, description="Symmetric MAPE (%)")
    rmsse: Optional[float] = Field(None, description="Root Mean Squared Scaled Error")
    mape_valid_points: int = Field(0, ge=0, description="Число OOF-точек, на которых MAPE определена")
    weighted_score: Optional[float] = Field(
        None,
        description=(
            "Legacy score для старых endpoints/tuning. В каноническом backtest null: "
            "нормализация допустима только внутри общего comparison cohort."
        ),
    )
    qlike: Optional[float] = Field(
        None,
        description=(
            "Task 135: QLIKE (robust-форма Паттона 2011) -- primary-метрика "
            "volatility-cohort (objective='volatility'): близость прогноза "
            "условной дисперсии к realized proxy. Для level-моделей null. "
            "Fail-closed: прогноз sigma2 <= 0 делает метрику неопределимой "
            "(отказ без clamp-подмен, контракт Task 134)."
        ),
    )


class BacktestPredictionPoint(BaseModel):
    """Одна out-of-fold прогнозная точка."""
    fold: int
    horizon_step: int = Field(..., ge=1)
    index: int = Field(..., ge=0)
    label: Optional[str] = None
    series: Optional[str] = Field(
        None,
        description=(
            "Task 132: имя endogenous-ряда для векторных моделей (VAR/VECM); "
            "null для univariate-моделей"
        ),
    )
    actual: float
    predicted: float
    residual: float


class BacktestFoldResult(BaseModel):
    """Аудируемый результат одного rolling-origin fold."""
    fold: int = Field(..., ge=1)
    status: Literal["success", "failed"]
    train_start: int = Field(..., ge=0)
    train_end: int = Field(..., ge=0)
    test_start: int = Field(..., ge=0)
    test_end: int = Field(..., ge=0)
    gap: int = Field(0, ge=0)
    n_train: int = Field(..., ge=1)
    n_test: int = Field(..., ge=1)
    train_start_label: Optional[str] = None
    train_end_label: Optional[str] = None
    test_start_label: Optional[str] = None
    test_end_label: Optional[str] = None
    metrics: Optional[BacktestMetrics] = None
    predictions: List[BacktestPredictionPoint] = Field(default_factory=list)
    mase_scale: Optional[float] = Field(
        None, gt=0, description="Train-only denominator used for fold MASE",
    )
    rmsse_scale: Optional[float] = Field(
        None, gt=0, description="Train-only denominator used for fold RMSSE",
    )
    feature_matrix: Optional[Dict[str, Any]] = Field(
        None,
        description=(
            "Task 126: lineage fold-локальной feature-матрицы (plan_id, "
            "matrix_hash, columns, future_known_columns, fit_policy) или None, "
            "если план не применён к модели"
        ),
    )
    feature_importance: Optional[Dict[str, Any]] = Field(
        None,
        description=(
            "Task 127: feature importance адаптера, привязанный через "
            "bind_feature_importance к ТОЧНОЙ fold-матрице (matrix_hash, "
            "importances), или None, если адаптер importance не вернул"
        ),
    )
    per_series_metrics: Optional[Dict[str, Any]] = Field(
        None,
        description=(
            "Task 132: метрики каждого endogenous-ряда fold'а (VAR/VECM); "
            "null для univariate-моделей"
        ),
    )
    scaled_loss: Optional[float] = Field(
        None,
        description=(
            "Task 132: агрегированная scaled loss fold'а -- mean пер-серийных "
            "MASE (all-or-none); null для univariate-моделей"
        ),
    )
    vector_baseline: Optional[Dict[str, Any]] = Field(
        None,
        description=(
            "Task 132: многомерный persistence-baseline fold'а (VAR(0)-аналог) "
            "на тех же тест-индексах; null для univariate-моделей"
        ),
    )
    multivariate_diagnostics: Optional[Dict[str, Any]] = Field(
        None,
        description=(
            "Task 132: fold-local диагностика системы -- порядок лага VAR, "
            "стационарность/коинтеграция train-среза, companion-устойчивость, "
            "белый шум остатков; null для univariate-моделей"
        ),
    )
    volatility_baseline: Optional[Dict[str, Any]] = Field(
        None,
        description=(
            "Task 135: собственный volatility baseline fold'а -- EWMA "
            "RiskMetrics (volatility_naive_baseline, decay из cohort-контракта) "
            "на тех же тест-индексах; null для моделей вне volatility-cohort"
        ),
    )
    volatility_diagnostics: Optional[Dict[str, Any]] = Field(
        None,
        description=(
            "Task 135: fold-local диагностика volatility-модели -- GARCH-блок "
            "MLE (params, persistence, сходимость), standardized_residual_"
            "diagnostics (LB/LB^2/ARCH-LM) и a priori volatility_clustering_"
            "evidence train-среза; null вне volatility-cohort"
        ),
    )
    duration_ms: float = Field(..., ge=0)
    error: Optional[str] = None


class BacktestResponse(BaseModel):
    """Ответ: результаты бэктеста модели.

    Phase 0.5: data_source показывает, откуда взят ряд для бэктеста:
      - "synthetic" -- синтетический ряд (поведение до Phase 0.5; /v1/models/backtest)
      - "session"   -- реальный ряд из session.dataframe[target_column]
                        (мост Upload → Backtest; /v1/internal/models/backtest)
    Поле опциональное для backcompat -- старый клиент игнорирует его.
    """
    model_id: str
    model_name: str
    family_id: str
    metrics: BacktestMetrics
    n_train: int = Field(..., description="Число точек обучающей выборки")
    n_test: int = Field(..., description="Число точек тестовой выборки")
    train_ratio: float
    duration_ms: float = Field(..., description="Время расчёта (мс)")
    data_source: Optional[str] = Field(
        None,
        description="Источник ряда: 'session' (реальный из датасета) | 'synthetic' (синтетический)",
    )
    status: Literal["success", "partial"] = "success"
    strategy: Literal["single", "expanding", "sliding"] = "single"
    cohort_id: Optional[str] = Field(None, description="Fingerprint данных и точного набора folds")
    objective: Literal["level_forecast", "multivariate", "volatility"] = "level_forecast"
    cohort_contract: Dict[str, Any] = Field(default_factory=dict)
    horizon: int = Field(1, ge=1)
    n_folds: int = Field(1, ge=1)
    gap: int = Field(0, ge=0)
    folds: List[BacktestFoldResult] = Field(default_factory=list)
    oof_predictions: List[BacktestPredictionPoint] = Field(default_factory=list)
    per_series_metrics: Optional[Dict[str, Any]] = Field(
        None,
        description=(
            "Task 132: агрегированные по folds метрики каждого endogenous-ряда; "
            "null для univariate-моделей"
        ),
    )
    scaled_loss: Optional[float] = Field(
        None,
        description=(
            "Task 132: агрегированная scaled loss прогона -- взвешенное по "
            "n_test среднее fold-значений (all-or-none); null для univariate"
        ),
    )
    vector_baseline: Optional[Dict[str, Any]] = Field(
        None,
        description=(
            "Task 132: многомерный persistence-baseline на тех же folds "
            "(per-fold и агрегат); null для univariate-моделей"
        ),
    )
    panel: Optional[Dict[str, Any]] = Field(
        None,
        description=(
            "Task 142: панельная фактура прогона panel-модели (DeepAR) -- "
            "series_names/n_series/target_series; null для остальных "
            "input_kind"
        ),
    )
    volatility_baseline: Optional[Dict[str, Any]] = Field(
        None,
        description=(
            "Task 135: собственный volatility baseline прогона -- EWMA "
            "RiskMetrics (volatility_naive_baseline, decay из cohort-"
            "контракта) на тех же folds (per-fold, агрегат, OOF-точки); "
            "null для моделей вне volatility-cohort"
        ),
    )
    warnings: List[str] = Field(default_factory=list)
    preprocessing: Dict[str, Any] = Field(
        default_factory=dict,
        description="Fold-local preprocessing contract used by this run",
    )
    run_id: Optional[str] = Field(
        None, description="Уникальный идентификатор конкретного исполнения backtest",
    )
    params: Dict[str, Any] = Field(
        default_factory=dict, description="Параметры, фактически использованные во всех folds",
    )
    params_source: Literal["model_default", "tuning", "request"] = Field(
        "model_default", description="Происхождение фактически использованных параметров",
    )
    parameter_signature: Optional[str] = Field(
        None, description="SHA-256 модели и канонического набора параметров",
    )
    tuning_id: Optional[str] = Field(
        None, description="Идентификатор tuning run, если backtest является promoted trial",
    )
    oof_signature: Optional[str] = Field(
        None, description="SHA-256 упорядоченных фактов, прогнозов и остатков OOF",
    )
    execution_contract: Dict[str, Any] = Field(
        default_factory=dict,
        description="Версия и подпись адаптера, исполнившего прогноз",
    )


class ComparisonDiagnosticsSummary(BaseModel):
    """Диагностика как отдельная ось решения, не добавка к forecast score."""
    overall_status: Literal["pass", "warning", "fail"]
    passed: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    failed: List[str] = Field(default_factory=list)
    not_applicable: List[str] = Field(default_factory=list)
    diagnostics_signature: str


class ComparisonFoldStability(BaseModel):
    """Устойчивость RMSE и позиции модели между одинаковыми folds."""
    metric: Literal["rmse"] = "rmse"
    fold_values: List[float]
    mean: float
    std: float
    coefficient_of_variation: Optional[float] = None
    fold_ranks: List[int]
    mean_rank: float
    rank_std: float
    top1_rate: float


class OofBaselineComparison(BaseModel):
    """Same-horizon comparison against the best baseline in the aligned OOF cohort."""
    source: Literal["exact_aligned_oof"] = "exact_aligned_oof"
    metric: Literal["mae", "rmse"]
    baseline_model_id: str
    model_loss: float = Field(..., ge=0)
    baseline_loss: float = Field(..., ge=0)
    loss_ratio: Optional[float] = Field(None, ge=0)
    relative_improvement: Optional[float] = None
    tolerance_ratio: float = Field(..., ge=1)
    eligible: bool


class OofBaselinePolicy(BaseModel):
    source: Literal["exact_aligned_oof"] = "exact_aligned_oof"
    metric: Literal["mae", "rmse"]
    tolerance_ratio: float = Field(..., ge=1)
    baseline_model_id: str
    baseline_loss: float = Field(..., ge=0)


class MaseFoldScale(BaseModel):
    fold: int = Field(..., ge=1)
    scale: Optional[float] = Field(None, gt=0)


class MaseAuditContext(BaseModel):
    formula: Literal["fold_mae / train_only_mean_abs_seasonal_difference"]
    denominator_policy: Literal["train_only_seasonal_naive_mae"]
    seasonal_period: int = Field(..., ge=1)
    horizon: int = Field(..., ge=1)
    aggregation: Literal["test_size_weighted_fold_mase"]
    fold_scales: List[MaseFoldScale]
    is_same_horizon_baseline_comparison: Literal[False] = False


class ComparisonRankingItem(BaseModel):
    rank: int = Field(..., ge=1)
    model_id: str
    model_name: str
    family_id: str
    applicability_level: Literal[
        "RECOMMENDED", "CONDITIONALLY_APPLICABLE", "NOT_RECOMMENDED", "NOT_APPLICABLE",
    ]
    metrics: BacktestMetrics
    backtest_run_id: str
    params_source: Literal["model_default", "tuning", "request"]
    parameter_signature: str
    tuning_id: Optional[str] = None
    oof_signature: str
    normalized_metrics: Dict[str, float]
    weighted_score: float
    baseline_eligible: bool = Field(
        ..., description="True when same-horizon OOF loss is within baseline tolerance",
    )
    baseline_note: str
    baseline_comparison: OofBaselineComparison
    diagnostics: ComparisonDiagnosticsSummary
    fold_stability: ComparisonFoldStability


class ErrorCorrelationMatrix(BaseModel):
    """Pearson correlation of exactly aligned OOF residual vectors."""
    model_ids: List[str]
    n_points: int = Field(..., ge=1)
    values: List[List[Optional[float]]]
    unavailable_pairs: List[str] = Field(default_factory=list)


class ModelingComparisonResponse(BaseModel):
    comparison_id: str
    comparison_signature: str
    fingerprint: str
    cohort_id: str
    objective: Literal["level_forecast", "multivariate", "volatility"] = "level_forecast"
    ranking_policy: Literal["forecast_metrics_only_diagnostics_separate"]
    diagnostics_policy: Literal["current_oof_report_required_not_scored"]
    normalization: Literal["min_max_within_comparable_pool"]
    metric_weights: Dict[str, float]
    execution_scope: Dict[str, Any] = Field(default_factory=dict)
    baseline_policy: OofBaselinePolicy
    mase_context: MaseAuditContext
    ranking: List[ComparisonRankingItem]
    error_correlation: ErrorCorrelationMatrix
    warnings: List[str] = Field(default_factory=list)


# ── Моделирование: тюнинг гиперпараметров (Phase 1-C) ───────────────────
#
# POST /v1/models/tune — grid search по param_space модели с expanding-window CV.
# Зависит от Phase 1-A (param_space в спецификации) и Phase 1-B (ExpandingWindowCV).
#
# КОНТРАКТ MAX_TRIALS = 64:
#   - Хардкод-лимит на grid_size (защита от экспоненциального роста).
#   - Если grid_size > MAX_TRIALS → random sampling MAX_TRIALS trials.
#   - Если пользователь запрашивает max_trials < grid_size → random sampling max_trials.
#   - Если пользователь запрашивает max_trials > MAX_TRIALS → clamp до MAX_TRIALS.
#   - Воспроизводимость: random_state (default=42) фиксирует выборку.


class CVConfig(BaseModel):
    """Конфигурация expanding-window cross-validation для tune.

    Все параметры соответствуют apps.api.cv.ExpandingWindowCV.
    None-поля (min_train_size, step) заполняются defaults внутри CV.
    """
    n_splits: int = Field(5, ge=1, description="Число folds CV")
    test_size: int = Field(1, ge=1, description="Длина test-окна в каждом fold")
    min_train_size: Optional[int] = Field(
        None, ge=1,
        description="Размер train в первом fold (default=test_size внутри CV)",
    )
    step: Optional[int] = Field(
        None, ge=1,
        description="Сдвиг test-окна между folds (default=test_size внутри CV)",
    )
    gap: int = Field(
        0, ge=0,
        description="Число наблюдений между train и test для защиты от пограничной утечки",
    )


class TuneRequest(BaseModel):
    """Запрос: grid search гиперпараметров модели через CV.

    Модель должна иметь param_space в спецификации (Phase 1-A).
    Baseline-модели (naive/drift/mean) и модели без гиперпараметров
    (theta) вернут 422 — param_space не задан.

    Серия (series) — фактический временной ряд для CV. Длина должна
    удовлетворять cv.min_samples() (см. apps.api/cv.py).
    """
    model_id: str = Field(..., description="ID модели (должна иметь param_space)")
    series: List[float] = Field(
        ..., min_length=1,
        description="Временной ряд для CV (длина >= cv.min_samples())",
    )
    cv: Optional[CVConfig] = Field(
        None, description="CV config (defaults: n_splits=5, test_size=1)"
    )
    max_trials: Optional[int] = Field(
        None, ge=1,
        description=(
            "Максимум испытаний. None=использовать MAX_TRIALS=64. "
            "Если < grid_size → random sampling. Если > MAX_TRIALS → clamp."
        ),
    )
    metric: Literal["mae", "rmse", "mape", "mase", "weighted_score"] = Field(
        "rmse",
        description="Метрика для выбора лучшего trial'а (minimize)",
    )
    random_state: int = Field(
        42, description="Seed для воспроизводимости random sampling при truncation",
    )


class TuneTrialResult(BaseModel):
    """Один trial grid search'а: одна комбинация params + усреднённые метрики."""
    params: Dict[str, Any] = Field(..., description="Гиперпараметры этого trial'а")
    metrics: BacktestMetrics
    n_folds: int = Field(..., description="Число folds, по которым усреднены метрики")


class TuneFoldPlan(BaseModel):
    """Границы fold, реально исполненные session tuning."""
    fold: int = Field(..., ge=1)
    train_start: int = Field(..., ge=0)
    train_end: int = Field(..., ge=0)
    test_start: int = Field(..., ge=0)
    test_end: int = Field(..., ge=0)
    gap: int = Field(0, ge=0)


class TuneResponse(BaseModel):
    """Ответ: результаты grid search с CV.

    Поля:
      - best_params:  params лучшего trial'а (минимизирует metric).
      - best_metrics: усреднённые метрики лучшего trial'а.
      - best_trial:   index лучшего trial'а в trials[].
      - n_trials:     фактически выполнено trials (после truncation).
      - grid_size:    размер оригинального grid'а (до truncation).
      - truncated:    True, если grid был обрезан max_trials.
      - trials:       все trial'ы с их params и метриками.
    """
    model_id: str
    model_name: str
    family_id: str
    best_params: Dict[str, Any]
    best_metrics: BacktestMetrics
    best_trial: int = Field(..., description="Index лучшего trial'а в trials[]")
    n_trials: int = Field(..., description="Фактически выполнено trials")
    grid_size: int = Field(..., description="Размер оригинального grid'а")
    truncated: bool = Field(..., description="Применён ли max_trials truncation")
    cv_config: CVConfig
    metric: str = Field(..., description="Метрика выбора")
    trials: List[TuneTrialResult] = Field(
        default_factory=list, description="Все trials с params и метриками"
    )
    duration_ms: float = Field(..., description="Время расчёта (мс)")
    strategy: Optional[Literal["single", "expanding", "sliding"]] = None
    cohort_id: Optional[str] = Field(
        None, description="Тот же exact-fold cohort, что использует session backtest",
    )
    objective: Literal["level_forecast", "multivariate", "volatility"] = "level_forecast"
    cohort_contract: Dict[str, Any] = Field(default_factory=dict)
    folds: List[TuneFoldPlan] = Field(default_factory=list)
    preprocessing: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)
    tuning_id: Optional[str] = Field(
        None, description="Уникальный идентификатор tuning run",
    )
    parameter_signature: Optional[str] = Field(
        None, description="SHA-256 модели и best_params",
    )
    execution_contract: Dict[str, Any] = Field(
        default_factory=dict,
        description="Версия и подпись адаптера, исполнившего trials",
    )
    promoted_backtest: Optional[BacktestResponse] = Field(
        None,
        description="Точный backtest лучшего trial без повторного обучения",
    )


# ---------------------------------------------------------------------------
# Forecasting (этап «Прогнозирование», spec_forecasting2.md §7)
# ---------------------------------------------------------------------------


class ForecastPointSchema(BaseModel):
    """Прогнозная точка: шаг горизонта, дата, значение, границы интервала."""

    step: int = Field(..., ge=1, description="1..horizon")
    date: str = Field(..., description="ISO-метка будущего шага")
    value: float = Field(..., description="Точечный прогноз (исходная шкала)")
    ci_lower: float = Field(..., description="Нижняя граница интервала")
    ci_upper: float = Field(..., description="Верхняя граница интервала")
    is_anomalous: bool = Field(
        False,
        description="Точка-выброс относительно объединения «история+прогноз» (§5.8)",
    )


class ForecastTraceEventSchema(BaseModel):
    """Событие трассы этапа (контракт apps/api/trace_events.py).

    AUDIT-S: аддитивные Optional-поля envelope v2
    (docs/progress_audit_contract.md v0.2-AUDIT-S §12) -- без них
    pydantic-фильтрация молча съедала бы новые поля (риск карточки
    plan_progress_audit.md §5: «проверять фактический JSON»); v1-события
    читаются как прежде (все поля None)."""

    event_type: str
    timestamp: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    schema_version: Optional[int] = None
    evidence_level: Optional[str] = None
    sequence: Optional[int] = None
    operation_id: Optional[str] = None
    causation_id: Optional[str] = None
    context_id: Optional[str] = None
    result_ref: Optional[Dict[str, Any]] = None
    method: Optional[Dict[str, Any]] = None
    time_quality: Optional[Dict[str, Any]] = None


class ForecastRunResponse(BaseModel):
    """ForecastRun -- трассируемый артефакт прогноза (spec_forecasting2.md §7).

    Прогноз не существует сам по себе: model_card_id -- обязательная ссылка
    на Model Card; expected_accuracy -- ИСТОРИЧЕСКИЕ метрики бэктеста карты
    (не «точность этого прогноза» -- у будущих точек нет фактов, §5.4).
    """

    forecast_id: str
    model_card_id: str
    model_id: str
    model_name: str
    generated_at: str
    horizon: int = Field(..., ge=1)
    alpha: float = Field(..., description="Запрошенная alpha (или фактическая адаптера)")
    alpha_effective: float = Field(..., description="Alpha, на которой фактически отдаётся интервал")
    alpha_source: Literal[
        "requested", "card_default", "platform_default", "adapter_fixed",
    ]
    ci_method: Literal[
        "analytic", "parametric_simulation", "native_adapter",
        "empirical_oof_quantile",
    ]
    points: List[ForecastPointSchema] = Field(default_factory=list)
    history: Dict[str, Any] = Field(
        default_factory=dict,
        description="История ряда (labels/values) в исходной шкале для графика и CSV",
    )
    expected_accuracy: Dict[str, Optional[float]] = Field(
        default_factory=dict,
        description="Ожидаемая точность ПО РЕЗУЛЬТАТАМ БЭКТЕСТА карты + mse=rmse^2",
    )
    cutoff_label: Optional[str] = Field(
        None,
        description=(
            "SVIS-08: срез (cutoff/origin) -- последняя фактическая метка "
            "истории; отсутствие -- None (не фабрикуется)"
        ),
    )
    expected_accuracy_source: Optional[Dict[str, Any]] = Field(
        None,
        description=(
            "SVIS-08: винтаж метрик expected_accuracy (Model Card "
            "performance/backtest: run, горизонт, folds, метод, дата карты); "
            "отсутствие -- None"
        ),
    )
    prediction_interval_coverage: Optional[float] = Field(
        None,
        description="Фактическое покрытие OOF-точек (только empirical_oof_quantile, §4.3)",
    )
    warnings: List[str] = Field(default_factory=list)
    trace_events: List[ForecastTraceEventSchema] = Field(default_factory=list)
    lineage: Dict[str, Any] = Field(
        default_factory=dict,
        description="fingerprint, checkpoint, preprocessing signature, seasonal_period, provenance",
    )
    sensitivity: Optional[Dict[str, Any]] = Field(
        None,
        description="Веер чувствительности по границам param_space (§5.7), если рассчитан",
    )


class ForecastListResponse(BaseModel):
    forecasts: List[ForecastRunResponse] = Field(default_factory=list)


class ForecastCompareResponse(BaseModel):
    forecasts: List[ForecastRunResponse] = Field(default_factory=list)


class CardListResponse(BaseModel):
    cards: List[Dict[str, Any]] = Field(default_factory=list)


# ══════════════════════════════════════════════════════════════════════════════
# PANEL-MODELS-3c: панельный сессионный контур (passport / candidates /
# backtest / forecast).  Изолирован от однорядного контура (R4 спеки):
# собственные checkpoint panel_entry, движок и по-сущностные ответы.
# ══════════════════════════════════════════════════════════════════════════════


class PanelColumnsPayload(BaseModel):
    """Состав колонок сущностной панели (контракт этапа 3a)."""

    date_column: str = Field(..., min_length=1)
    entity_column: str = Field(..., min_length=1)
    value_columns: List[str] = Field(..., min_length=1)
    target_column: str = Field(..., min_length=1)


class PanelPassportBuildRequest(PanelColumnsPayload):
    """POST /panel/passport: построить PanelPassport и зафиксировать снимок."""


class PanelPassportBuildResponse(BaseModel):
    snapshot_id: str
    stage: str
    passport: Dict[str, Any]
    fingerprint: str
    created_at: Optional[str] = None


class PanelEntryConfirmResponse(BaseModel):
    checkpoint_id: str
    snapshot_id: str
    fingerprint: str
    confirmed_at: str
    reused_snapshot: bool = False


class PanelModelCard(BaseModel):
    """Карточка панельной модели: паспорт-гейт + runtime реестра."""

    model_id: str
    name: str
    applicable: bool
    reasons: List[str] = Field(default_factory=list)
    gates: Dict[str, Any] = Field(default_factory=dict)
    engine: Optional[str] = None
    runtime_available: bool = True
    supports_prediction_intervals: bool = False
    description: str = ""


class PanelCandidatesResponse(BaseModel):
    """GET /panel/candidates: карточки панельного семейства №9 с гейтами."""

    panel: Dict[str, Any]
    checkpoint: Dict[str, Any]
    models: List[PanelModelCard] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class PanelValidationPayload(BaseModel):
    """Валидационная стратегия панельного бэктеста (folds по датам панели)."""

    strategy: Literal["expanding", "sliding", "single"] = "expanding"
    horizon: int = Field(4, ge=1, le=10000)
    n_folds: int = Field(3, ge=1, le=20)
    gap: int = Field(0, ge=0, le=10000)


class PanelBacktestRequest(BaseModel):
    """POST /panel/backtest: панельный бэктест model_entity-исполнителя."""

    model_id: str
    validation: PanelValidationPayload = Field(default_factory=PanelValidationPayload)
    params: Optional[Dict[str, Any]] = None
    seasonal_period: int = Field(12, ge=1, le=1000)


class PanelBacktestResponse(BaseModel):
    """Ответ панельного движка (run_panel_entity_backtest_plan).

    Полный payload движка широк (per-entity метрики, OOF, folds) --
    ключевые поля типизированы, остальное проходит через extra=allow
    (аудируемая фактура движка без урезания)."""

    model_config = ConfigDict(extra="allow")

    model_id: str
    model_name: str
    family_id: str
    status: str
    metrics: Dict[str, Any]
    panel: Dict[str, Any]
    cohort_contract: Dict[str, Any] = Field(default_factory=dict)
    folds: List[Dict[str, Any]] = Field(default_factory=list)
    oof_predictions: List[Dict[str, Any]] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    horizon: int = 0
    n_folds: int = 0
    n_train: int = 0
    n_test: int = 0
    duration_ms: float = 0.0
    cohort_id: Optional[str] = None
    strategy: Optional[str] = None


class PanelForecastRequest(BaseModel):
    """POST /panel/forecast: прогноз панельной модели на полной панели.

    FE/RE -- сценарный (горизонт = длина путей экзогенных по КАЖДОЙ
    сущности); Panel VAR -- рекурсивный; deepar_panel -- по-сущностной
    глобальной модели с probabilistic-поверхностью."""

    model_id: str
    horizon: int = Field(6, ge=1, le=10000)
    exog_paths: Optional[Dict[str, Dict[str, List[float]]]] = None
    params: Optional[Dict[str, Any]] = None
    confidence: float = Field(0.95, gt=0.0, lt=1.0)


class PanelEntityForecast(BaseModel):
    """По-сущностной прогноз: даты, точка, интервал."""

    entity: str
    dates: List[str] = Field(default_factory=list)
    point: List[float] = Field(default_factory=list)
    lower: Optional[List[float]] = None
    upper: Optional[List[float]] = None


class PanelForecastResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    model_id: str
    model_name: str
    family_id: str = "panel"
    horizon: int
    panel: Dict[str, Any]
    entities: List[PanelEntityForecast] = Field(default_factory=list)
    variables: Optional[Dict[str, List[Dict[str, Any]]]] = None
    warnings: List[str] = Field(default_factory=list)
    method: Optional[str] = None
    generated_at: str
    fingerprint: Optional[str] = None
    checkpoint_id: Optional[str] = None
