# apps/api/upload_common.py
"""
Общая логика обработки загрузки файла -- используется И public.py,
И internal.py. Раньше (до этого изменения) обработчик /upload был
буквально продублирован в обоих роутерах -- ровно та же ошибка, о
которой предупреждает docs/MIGRATION_ARCHITECTURE.md §7.2 ("4 копии
calculate_ts_passport" в старом Streamlit-коде). Вынесено сюда, чтобы
не завести пятую.

Дополнительно к предпросмотру (как было раньше) обработчик теперь:
  1. Реально считает columns_info и quality-teaser из загруженного
     DataFrame (не моки) -- закрывает соответствующие пункты контракта
     вкладки «Загрузка» из TsAnalysisUpload.tsx.
  2. Сохраняет DataFrame и метаданные в AnalysisSession (session_store.py),
     чтобы Home page знала об активном датасете после F5, а будущие
     эндпоинты (детекция структуры, column-mapping) могли переиспользовать
     тот же DataFrame.

НЕ реализовано здесь (сознательно, вне охвата этой задачи): подтверждение
автоопределения (дата/группировка/частота) с confidence и кандидатами --
на фронтенде это пока моковые данные (см. комментарий в
TsAnalysisUpload.tsx). В app/data/detectors.py уже есть протестированная
`detect_and_convert_datetime`, но она не возвращает форму {selected,
confidence, candidates: [{name, score}]}, которую ожидает фронтенд --
это отдельная по объёму задача (адаптер/скоринг), не подмешивать сюда.
"""

from io import BytesIO
import uuid
from typing import Optional

import pandas as pd
from fastapi import HTTPException, Request, Response, UploadFile

from apps.api.schemas import ColumnInfoOut, QualityTeaserOut, UploadResponse
from apps.api.research_runs import get_dataset_file_store
from apps.api.session_store import (
    DatasetInfo,
    format_size_label,
    get_or_create_session_id,
    get_session_store,
)
from apps.api.target_column_rule import auto_fix_and_seed
from app.data.file_loader import read_uploaded_file


def _compute_column_info(df: pd.DataFrame) -> list[ColumnInfoOut]:
    columns_info: list[ColumnInfoOut] = []
    for col in df.columns:
        series = df[col]
        if pd.api.types.is_datetime64_any_dtype(series):
            type_icon = "datetime"
        elif pd.api.types.is_numeric_dtype(series):
            type_icon = "numeric"
        elif series.nunique(dropna=True) <= 50:
            type_icon = "categorical"
        else:
            type_icon = "text"
        columns_info.append(
            ColumnInfoOut(
                name=str(col),
                dtype=str(series.dtype),
                type_icon=type_icon,
                non_null=int(series.notna().sum()),
                nulls=int(series.isna().sum()),
                unique=int(series.nunique(dropna=True)),
            )
        )
    return columns_info


def _compute_quality_teaser(df: pd.DataFrame) -> QualityTeaserOut:
    """Только счётчики -- см. docstring модуля / контракт вкладки «Загрузка»."""
    missing_cols = [str(c) for c in df.columns if df[c].isna().any()]

    outlier_cols: list[str] = []
    for col in df.select_dtypes(include="number").columns:
        series = df[col].dropna()
        if len(series) < 4:
            continue
        q1, q3 = series.quantile(0.25), series.quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            continue
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        if ((series < lower) | (series > upper)).any():
            outlier_cols.append(str(col))

    return QualityTeaserOut(
        cols_with_missing=len(missing_cols),
        cols_with_outliers=len(outlier_cols),
        rows_total=len(df),
        duplicates=int(df.duplicated().sum()),
        missing_cols=missing_cols,
        outlier_cols=outlier_cols,
    )


def _compute_parse_warnings(df: pd.DataFrame) -> list[str]:
    """
    Технические флаги парсинга -- пункт 7 контракта вкладки «Загрузка».
    Не содержательная валидация (это дело модуля «Валидация»), а именно
    технические сигналы, что чтение файла могло пойти не так:
      - "Unnamed: N" колонки -- pandas подставляет их сам, когда не смог
        определить строку заголовка (типичный признак смещённого header).
      - Символ замены U+FFFD ("�") в именах колонок или в сэмпле текстовых
        значений -- верный признак неверно определённой кодировки файла.
    """
    warnings: list[str] = []

    unnamed_cols = [str(c) for c in df.columns if str(c).startswith("Unnamed:")]
    if unnamed_cols:
        warnings.append(
            f"Заголовок мог быть определён неверно — {len(unnamed_cols)} колонок без названия "
            f"({', '.join(unnamed_cols[:3])}{'…' if len(unnamed_cols) > 3 else ''})"
        )

    encoding_suspect = any("\ufffd" in str(c) for c in df.columns)
    if not encoding_suspect:
        text_cols = df.select_dtypes(include="object").columns[
            :10
        ]  # сэмплируем, не весь датасет
        for col in text_cols:
            sample = df[col].dropna().astype(str).head(50)
            if sample.str.contains("\ufffd", regex=False).any():
                encoding_suspect = True
                break
    if encoding_suspect:
        warnings.append(
            "Возможна проблема с кодировкой файла — обнаружены нечитаемые символы (�)"
        )

    return warnings


def register_uploaded_dataframe(
    df: pd.DataFrame,
    *,
    name: Optional[str],
    size_label: str,
    request: Request,
    response: Response,
    dataset_fingerprint: str = "",
    extra_parse_warnings: Optional[list] = None,
    source_kind: str = "",
    demo_declaration: Optional[dict] = None,
) -> UploadResponse:
    """ЕДИНАЯ регистрация DataFrame как датасета сессии (UPLOAD-DB-4).

    Общая «хвостовая» часть двух дорожек вкладки «Загрузка»:
      - файловой (POST /upload через handle_upload -- fingerprint байтов
        файла, если файловый слой доступен);
      - БД- (POST /upload/db/load через routers/upload_db.py -- источник
        без файла, fingerprint пуст по контракту DatasetInfo).

    Семантика (паритет с прежним handle_upload, не дублируем):
      preview (head/tail) → dataset_id → cookie-сессия (SessionStore) →
      set_dataset (сброс прогресса пайплайна, остановка upload=done) →
      авто-фиксация цели (PROGR-25-A) → save() → UploadResponse.

    extra_parse_warnings -- технические флаги источника сверх общих
    _compute_parse_warnings (например, честная пометка усечения выборки
    row_limit'ом у БД-дорожки; без новых полей схемы и новых событий
    трассы).

    source_kind -- SVIS-02: честное происхождение "file"|"db" (пусто --
    legacy-дорожки без маркировки). Описание источника заполняется
    канонической безопасной формулировкой scientific_dataset_meta
    (без DSN/SQL/локальных путей; имя файла НЕ подменяет первоисточник,
    §5.1). Неизвестный kind -- честное "" без выдуманного описания."""
    from apps.api.scientific import enforce_dataframe
    from apps.api.scientific_dataset_meta import (
        normalize_source_kind,
        safe_source_description,
    )

    enforce_dataframe(request, df)
    head_rows = df.head(5).values.tolist()
    tail_rows = df.tail(5).values.tolist()
    head = [[str(cell) for cell in row] for row in head_rows]
    tail = [[str(cell) for cell in row] for row in tail_rows]
    head = [[str(col) for col in df.columns.tolist()]] + head

    dataset_id = str(uuid.uuid4())

    session_id = get_or_create_session_id(request, response)
    store = get_session_store()
    session = store.get_or_create(session_id)
    # DOCLOG-0 (§15.1): привязка владельца фиксируется в ЕДИНОЙ точке
    # регистрации датасета (файл И БД -- register_uploaded_dataframe);
    # first-write-wins, идемпотентно (restore-наследование не
    # перезаписывается). Сохраняется вместе с сессией (урок F1).
    session.ensure_owner_binding()
    # SVIS-02: происхождение нормализуется единой точкой; неизвестный
    # kind -- "" (честное неизвестно) и без выдуманного описания.
    provenance_kind = normalize_source_kind(source_kind)
    session.set_dataset(
        DatasetInfo(
            dataset_id=dataset_id,
            name=name,
            rows=len(df),
            columns=len(df.columns),
            size_label=size_label,
            dataset_fingerprint=dataset_fingerprint,
            source_kind=provenance_kind,
            source_description=safe_source_description(provenance_kind) or "",
        ),
        df,
    )
    if demo_declaration is not None:
        from apps.api.demo_catalog import apply_demo_declaration
        apply_demo_declaration(session, demo_declaration)
    # PROGR-25-A: авто-фиксация исследуемого признака при ровно одном
    # кандидате (spec_progress_target_column.md §4-A) -- единая точка
    # target_column_rule; событие target_column_changed(source="auto")
    # сеется программно в точке фиксации (не фиктивный POST).
    # Неоднозначность (2+ кандидатов) -- честное «не выбран».
    auto_fix_and_seed(session)
    # Provenance belongs to this run, not to the shared content-addressed file.
    # Two uploads of identical bytes can have different declared origins.
    try:
        get_dataset_file_store().save_run_source(
            session.ensure_run_id(), dataset_fingerprint,
            {'source_kind':provenance_kind, 'name':name,
             'demo_id':session.dataset.demo_id, 'demo_version':session.dataset.demo_version,
             'column_metadata':session.column_metadata},
        )
    except Exception:
        import logging
        logging.getLogger(__name__).warning('Upload: run source metadata could not be saved')
    # КОНТРАКТ SessionStore: после мутации -- обязательно save().
    # В Memory save() -- no-op (алиасинг), но без него Redis-бэкенд
    # потеряет изменения при следующем get().
    store.save(session)

    # C03 (DOCLOG-E2E-RECHECK-1-FIX): первая фиксация данных --
    # durable-версия данных в момент регистрации (§9.3 акта: DataVersion
    # «сохранённые данные»); best-effort, ответ не меняется.
    from apps.api import promotion_integration as _promotion

    _promotion.notify_data_version_registered(request, session)

    parse_warnings = _compute_parse_warnings(df)
    if extra_parse_warnings:
        parse_warnings = parse_warnings + list(extra_parse_warnings)

    payload = UploadResponse(
        dataset_id=dataset_id,
        name=name,
        rows=len(df),
        columns=len(df.columns),
        preview={"head": head, "tail": tail},
        columns_info=_compute_column_info(df),
        quality=_compute_quality_teaser(df),
        size_label=size_label,
        parse_warnings=parse_warnings,
        # SVIS-05: экран показывает честное происхождение (file/db),
        # описание -- каноническое безопасное (§5.1: имя файла не выдаётся
        # за экономический/организационный первоисточник)
        source_kind=provenance_kind,
        source_description=safe_source_description(provenance_kind) or "",
        error=None,
    )
    # PGV-PNG-FIX: the upload response is already visible in Overview.
    # Freeze that exact response here for both file and DB loads; a first
    # export must not depend on leaving the page and issuing GET /dataset.
    # The existing producer keeps failures best-effort with durable receipts.
    _promotion.notify_visual_result(
        request, session,
        view_ids=(
            "upload.overview.preview",
            "upload.overview.tech_table",
            "upload.quality.teaser",
        ),
        response=payload.model_dump(mode="json"),
        http_response=response,
    )
    return payload


async def handle_upload(
    file: UploadFile, request: Request, response: Response,
    *, demo_id: Optional[str] = None, demo_version: Optional[str] = None,
) -> UploadResponse:
    try:
        contents = await file.read()
        from apps.api.demo_catalog import validate_demo_upload
        declaration = validate_demo_upload(contents, file.filename or '', demo_id, demo_version)
        from apps.api.authentication.demo_lifecycle import REQUEST

        if REQUEST.get() is not None:
            from apps.api.authentication.demo import CampaignPolicy
            from apps.api.authentication.context import auth_error

            current = getattr(request.state, "_auth11_admission", None)
            if current and current.context.demo_grant_id:
                from apps.api.authentication.demo_lifecycle import LifecycleService

                svc = LifecycleService(
                    store=getattr(request.app.state, "auth_access_store", None)
                )
                with svc._tx() as tx:
                    row = tx.connection.execute(
                        "SELECT policy FROM auth_demo_campaigns WHERE campaign_id=(SELECT campaign_id FROM auth_demo_grants WHERE grant_id=%s)",
                        (current.context.demo_grant_id,),
                    ).fetchone()
                    if (
                        len(contents)
                        > CampaignPolicy.model_validate(row["policy"]).max_upload_bytes
                    ):
                        auth_error(413, "demo_upload_limit")
        file.file.seek(0)  # на случай, если вызывающий код тоже читает file

        file_like = BytesIO(contents)
        file_like.name = file.filename

        df, _ext = read_uploaded_file(file_like)
        from apps.api.scientific import enforce_dataframe

        enforce_dataframe(request, df)

        from apps.api.authentication.demo_lifecycle import prepare_analysis

        prepare_analysis()
        from apps.api.authentication.demo_lifecycle import stage_upload_cleanup

        stage_upload_cleanup(contents)
        size_label = format_size_label(len(contents))

        # PROGR-5 (§12 п.3): байты исходного файла -- в файловый слой по
        # dataset_fingerprint, иначе restore (§5.3) останется "только
        # метаданные". Best-effort: сбой диска не роняет загрузку.
        try:
            fingerprint = get_dataset_file_store().save_upload(
                contents,
                file.filename or "dataset.csv",
                rows=len(df),
                columns=len(df.columns),
                size_label=size_label,
            )
        except Exception:
            import logging

            logging.getLogger(__name__).warning(
                "Upload: исходный файл не сохранён в файловый слой "
                "(restore для него будет невозможен)",
                exc_info=True,
            )
            fingerprint = ""

        # Регистрация датасета (preview/сессия/авто-фиксация/ответ) --
        # единая точка register_uploaded_dataframe (UPLOAD-DB-4):
        # БД-дорожка routers/upload_db.py переиспользует ту же семантику.
        # SVIS-02: файловая дорожка -- честное происхождение "file".
        return register_uploaded_dataframe(
            df,
            name=file.filename,
            size_label=size_label,
            request=request,
            response=response,
            dataset_fingerprint=fingerprint,
            source_kind="demo" if declaration else "file",
            demo_declaration=declaration,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
