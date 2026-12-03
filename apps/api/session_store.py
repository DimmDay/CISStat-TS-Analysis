# apps/api/session_store.py
"""
Серверное хранилище сессии анализа (AnalysisSession).

Введено по решению тимлида (обсуждение Home page): activeDataset и
прогресс по этапам должны переживать F5, а не жить только в React
Context. Идентификация -- httponly cookie, а не API-ключ, потому что
сессия нужна ОДИНАКОВО embedded- и standalone-фронтенду, включая
неавторизованного посетителя standalone (у него ещё нет API-ключа).

КОНТРАКТ ХРАНИЛИЩА (Phase 0, см. worklog Task ID 10):
  SessionStore ABC с 4 методами:
    - get(session_id) -> Optional[AnalysisSession]
    - get_or_create(session_id) -> AnalysisSession
    - save(session) -> None              # optimistic persist after mutation
    - delete(session_id) -> bool

  Три реализации (V2.3):
    - MemorySessionStore (default в dev/tests): in-memory dict, как было
    - RedisSessionStore (legacy MVP): Upstash Redis free tier, REDIS_URL
    - PostgresSessionStore (production, V2.3): durable-контур платформы

  ВЫБОР ПО ENV (паритет get_research_run_store / get_artifact_registry):
    - CISSTAT_SESSION_BACKEND=memory|redis|postgres -- явный выбор;
      неизвестное значение -- fail fast RuntimeError (опечатка не должна
      тихо означать memory: урок инцидента AUTH-06-OPS №2);
    - REDIS_URL задан -> RedisSessionStore.from_env() (legacy-паритет);
    - DATABASE_URL задан -> PostgresSessionStore.from_env()
      (доктрина spec_auth_architecture §63: PostgreSQL -- authoritative
      durable store; In-memory только тест/dev, не production fallback);
    - иначе -> MemorySessionStore() (configured=auto).

КОНТРАКТ ПО AЛИАСИНГУ (КРИТИЧНО):
  Memory хранит ссылки -- мутации (set_dataset, set_stage) ВИДНЫ сразу.
  Redis так не может -- сериализует при save(). Чтобы обе реализации
  вели себя одинаково, контракт требует ЯВНЫЙ save() после мутации.
  Все call sites, мутирующие AnalysisSession, ДОЛЖНЫ вызывать save().

ЗАГЛУШКА ПО COOKIE: SameSite=Lax подходит для localhost. В продакшене
(embedded/standalone/api на РАЗНЫХ доменах) -- SameSite=None; Secure=True.
Переключатель -- ALLOWED_ORIGINS (тот же сигнал "мы в продакшене", что и
для CORS в main.py).

TTL: 30 дней (= max_age cookie). Сессия, протухшая в Redis/Postgres, при
следующем запросе создаётся заново -- это нормально, пользователь просто
потеряет прогресс (как и при очистке cookies в браузере).

POSTGRES (V2.3, миграция 0022): одна строка на сессию -- payload JSONB
(session_to_dict), колонка storage_revision под optimistic CAS
(SELECT ... FOR UPDATE; паритет Redis WatchError -> SessionConflictError),
expires_at -- скользящий TTL 30 дней, обновляется каждым save()
(паритет Redis EX); протухшие строки логически отсутствуют и
подчищаются ленивым delete + prune-on-save. Схема поднимается
автоматически первым коннектом (run_migrations, ops-каталог 0001-0018
+ 0022).

ОГРАНИЧЕНИЕ Upstash FREE TIER: 10MB на команду. JSON-сериализация
DataFrame ~10K строк занимает ~1-2MB (проверено тестом
test_large_dataframe_roundtrip). Для бОльших датасетов -- post-MVP:
parquet/S3 + ссылка в сессии.
"""
from __future__ import annotations

import json
import logging
import os
import threading
import time
import uuid
from copy import deepcopy
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any, Optional

import pandas as pd
from fastapi import Request, Response

from apps.api.data_context import (
    compute_context_id,
    compute_data_digest,
    context_components,
)
from apps.api.model_readiness import MODELING_STAGE_IDS
# PROGR-3: канонический TraceEvent (§4.1) -- только на границе чтения
# трассы (read_pipeline_trace). Направление безопасно: trace_events не
# импортирует session_store (KNOWN_STAGES локальна -- решение PROGR-1),
# цикла нет; проверка равенства STAGES -- тестом, не импортом.
from apps.api.trace_events import TraceEvent
# AUDIT-6C: режимы хранения (required/advisory), safe_error и операционный
# snapshot фабрик (п.1/п.4 карточки §18).
from apps.api.storage_diagnostics import (
    COMPONENT_SESSION,
    get_storage_mode,
    record_backend_fallback,
    record_backend_selected,
    safe_error,
    safe_health_error,
)

logger = logging.getLogger(__name__)

SESSION_COOKIE_NAME = "cisstat_session_id"
SESSION_TTL_SECONDS = 60 * 60 * 24 * 30  # 30 дней -- совпадает с cookie max_age

# Task 143 -- якорь версии схемы Redis-документа сессии.
#
# Историческая миграция опиралась на «дефолт при чтении» (BACKCOMPAT-контракт
# session_from_dict) и на artifact_schema_version=7 внутри modeling_artifacts;
# сам документ сессии версии не нёс.  Финализация production-матрицы 24x11
# вводит явный штамп: новые save() пишут session_schema_version, старые
# документы читаются как раньше (отсутствие поля = legacy 0).  Любая будущая
# ломающая изменение схемы сессии обязана поднять это число и обработать
# предыдущую версию ЯВНО (см. docs/MIGRATION_ARCHITECTURE.md §1.1), а не
# расширять эвристику «по отсутствию полей».
# PROGR-3: +2 (run_id, pipeline_trace -- слой 1 трассы §5, Task PROGR-3).
# Обратная совместимость чтения полная: старые документы получают дефолты.
# v3 (PROGR-24-ORIGIN-A, spec_status_original_series.md): + derived_columns --
# реестр происхождения колонок {имя: {stage, source, created_at}}. Область
# гейтов качества -- канонические исходные колонки; старые документы без
# поля читаются с пустым реестром = все колонки исходные (обратная
# совместимость, спека §Реализация п.3).
SESSION_SCHEMA_VERSION = 5  # AUTH-09 explicit Account binding; old JSON stays legacy


class SessionConflictError(RuntimeError):
    """Хранилище уже содержит более свежую ревизию этой сессии."""


def format_size_label(size_bytes: int) -> str:
    """Общий формат для size_label -- KB для маленьких файлов (демо-датасет
    ~3KB показывал бы "0.00 MB" в MB-only формате), MB для остальных."""
    size_mb = size_bytes / (1024 * 1024)
    if size_mb < 0.1:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_mb:.2f} MB"


# Порядок и состав совпадают с ModuleNav (packages/ui/components/ModuleNav.tsx)
# и с "шестью этапами анализа" из docs/MIGRATION_ARCHITECTURE.md §1.1.
# "Задачи" сознательно НЕ включены -- по контракту вкладки «Загрузка»
# (см. комментарий в TsAnalysisUpload.tsx) это отдельная сущность
# (What-if/iDSS), не шаг основного пайплайна.
#
# Phase 5/6 добавит 11-стадийный modeling sub-pipeline (candidate_pool →
# backtest → tune → ... → model_card). Тот sub-pipeline будет жить в
# session.stages по тем же ключам ("modeling.candidate_pool" и т.д.) или
# в отдельном поле session.modeling_state -- дизайн зафиксируется в
# Phase 6-P0. На уровне SessionStore достаточно, что stages -- это
# dict[str, str] и любая структура ключей сохранится.
STAGES = ["upload", "validation", "preprocessing", "eda", "modeling", "forecasting"]

# Слой 1 трассы (spec_progress.md §5): «короткий буфер последних событий».
# Верхняя граница защищает Redis-документ сессии от неконтролируемого
# роста (в нём же живёт dataframe_json); вытеснение -- старейшие.
# Зафиксировано тестом (test_max_pipeline_trace_events_constant_pinned).
MAX_PIPELINE_TRACE_EVENTS = 1000

StageStatus = str  # "pending" | "in_progress" | "done"
PASSPORT_STAGES = ("start", "validation", "exit", "modeling_entry")
PASSPORT_CHECKPOINT_STAGES = ("modeling_entry",)
# PANEL-MODELS-3a: панельный контур хранит паспорта/checkpoint'ы в СОБСТВЕННЫХ
# списках (R4 -- панельный контур не касается однорядного modeling_entry);
# структура снимков/checkpoint'ов переиспользуется (target/date/fingerprint
# имеют тот же смысл для панели).
PANEL_PASSPORT_STAGES = ("panel_entry",)
def _empty_modeling_pipeline() -> dict[str, StageStatus]:
    return {stage: "pending" for stage in MODELING_STAGE_IDS}


@dataclass
class DatasetInfo:
    dataset_id: str
    name: str
    rows: int
    columns: int
    size_label: str
    # PROGR-5 (§12 п.3): SHA-256 байт исходного файла -- ключ файлового
    # слоя data/uploads/ для restore (§5.3). Пусто у старых сессий и
    # источников без файла; вычисляется при загрузке/демо.
    dataset_fingerprint: str = ""
    # SVIS-02 (upgrade_science_visual.md §6): безопасное происхождение
    # "file"|"db"|"demo"; "" -- legacy-датасеты без поля (честное
    # неизвестно, НЕ угадывается по имени/содержимому; правила --
    # apps/api/scientific_dataset_meta.py). Заполняется в точках
    # регистрации: handle_upload -> file, routers/upload_db.py -> db,
    # routers/session.py::load_demo_dataset -> demo, restore -- из меты
    # файлового слоя (resolve_restore_source_kind).
    source_kind: str = ""
    # SVIS-02: безопасное описание источника (канонические формулировки
    # safe_source_description; SP_V023-паритет -- без DSN/SQL/путей).
    # Имя файла НЕ подменяет первоисточник (§5.1).
    source_description: str = ""
    # SVIS-11.1: only a server-validated demo card, not inferred from a name.
    demo_id: str = ""
    demo_version: str = ""


@dataclass
class PassportSnapshot:
    """Сохранённый снимок паспорта в одной смысловой точке анализа."""

    snapshot_id: str
    stage: str
    passport: dict[str, Any]
    fingerprint: str
    target_column: str
    date_column: Optional[str]
    captured_at: str
    science_facts: Optional[dict[str, Any]] = None


@dataclass
class PassportCheckpoint:
    """Логическая точка передачи ряда между этапами анализа.

    Checkpoint ссылается на физический снимок вместо копирования паспорта.
    Для ``modeling_entry`` это позволяет подтвердить неизменившийся после
    предобработки ряд и всё же сохранить воспроизводимый EDA → Modeling
    handoff. Если состояние ряда новое, сначала создаётся PassportSnapshot,
    затем checkpoint ссылается на него.
    """

    checkpoint_id: str
    stage: str
    snapshot_id: str
    source_stage: str
    previous_snapshot_id: Optional[str]
    fingerprint: str
    target_column: str
    date_column: Optional[str]
    created_snapshot: bool
    confirmed_at: str


@dataclass
class AnalysisSession:
    """Состояние одной сессии анализа.

    ВАЖНО: мутации (set_dataset, set_stage, set_target_column, правила) НЕ
    персистятся автоматически. После любой мутации вызывающий код ДОЛЖЕН
    вызвать store.save(session), иначе изменения потеряются при следующем
    get() в Redis-режиме. В Memory-режиме объект по-прежнему виден по ссылке,
    но save() обновляет revision; ВЫЗЫВАТЬ ЕГО ВСЁ РАВНО НАДО, иначе код
    несовместим с Redis.

    Phase 0.5: target_column -- выбранная пользователем прогнозируемая
    колонка (для моста Upload → Backtest). Сбрасывается в None при
    set_dataset() -- новый датасет = новый анализ, старая колонка может
    не существовать. См. контракт в routers/session.py::set_target_column.
    """
    session_id: str
    # Optimistic concurrency token. Legacy Redis documents without the field
    # are revision 0 and upgrade on their first successful save.
    storage_revision: int = 0
    dataset: Optional[DatasetInfo] = None
    # Сырой DataFrame НЕ отдаётся клиенту напрямую -- нужен будущим
    # эндпоинтам (quality-teaser в деталях, column-mapping override и
    # т.п.), чтобы читать те же данные, что видел Upload, не запрашивая
    # файл заново у пользователя.
    dataframe: Optional[pd.DataFrame] = None
    stages: dict[str, StageStatus] = field(default_factory=lambda: {s: "pending" for s in STAGES})
    last_active_stage: Optional[str] = None
    # Phase 0.5: имя выбранной числовой колонки для прогнозирования.
    # None = пользователь ещё не выбрал target → backtest fallback на синтетику.
    target_column: Optional[str] = None
    # PROGR-25-A: происхождение выбора исследуемого признака
    # (spec_progress_target_column.md §4-A). None -- старый корпус
    # (событие/выбор без source) -- потребители читают как "user";
    # "auto" -- авто-фиксация при загрузке (target_column_rule);
    # "user" -- ручной выбор маршрута POST /target-column. Сбрасывается
    # вместе с target_column (set_dataset, convert-types reset).
    target_column_source: Optional[str] = None
    # ── AUDIT-C: ревизии данных и серверный контекст расчёта ──
    # data_revision -- число ПРИМЕНЁННЫХ мутаций контента DataFrame с
    # момента загрузки датасета (set_dataset -> 0; set_dataframe в реальной
    # точке применения -> +1 ТОЛЬКО при фактическом изменении контента --
    # «no-op не выдаётся за изменённые данные», план §6 п.2). Preview/чтения
    # ревизию не трогают. Серверное поле: фронт счётчик версий не
    # поставляет (план §6 GREEN).
    data_revision: int = 0
    # Дайджест контента текущего DataFrame (compute_data_digest): основа
    # честной no-op-детекции единой точки set_dataframe; «» -- недоступен
    # (сбой вычисления) либо данных нет. Сериализуется -- восстановленная
    # сессия сравнивает контент без пересчёта до следующей замены фрейма.
    data_digest: str = ""
    # Общая дата-колонка для всех time-series операций сессии. Паспортная
    # история сбрасывается при её смене так же, как при смене target.
    date_column: Optional[str] = None
    # Append-only журнал сохраняет повторные расчёты одной точки; API/UI
    # получают актуальный снимок через latest_passport(stage), не теряя
    # аудиторский след промежуточных решений аналитика.
    passport_history: list[PassportSnapshot] = field(default_factory=list)
    # Логические подтверждения этапов хранятся отдельно от рассчитанных
    # снимков, чтобы не дублировать полный passport при том же fingerprint.
    passport_checkpoints: list[PassportCheckpoint] = field(default_factory=list)
    # ── PANEL-MODELS-3a: панельный контур (отдельная вселенная фактов) ──
    # Снимки PanelPassport (stage="panel_entry") и checkpoint'ы панельного
    # входа. Изолированы от однорядного passport_history/passport_checkpoints
    # (R4 спеки): reset однорядных паспортов не должен уносить панельные
    # факты и наоборот -- сброс ПРИ смене данных/цели/даты честно чистит
    # обе вселенные (reset_passports/set_dataset).
    panel_passport_history: list[PassportSnapshot] = field(default_factory=list)
    panel_entry_checkpoints: list[PassportCheckpoint] = field(default_factory=list)
    # Пользовательский эталон типов для вкладки «Валидация».
    # Формат: {column_name: integer|float|datetime|string|boolean}.
    # Не выводится автоматически из фактических dtype, иначе проверка
    # всегда была бы круговой. Новый датасет сбрасывает этот контракт.
    type_schema: dict[str, str] = field(default_factory=dict)
    # Выбранный набор правил валидации. "system" означает встроенный
    # resolver; overrides принадлежат только этой сессии и не затрагивают
    # других пользователей/процессы Render.
    validation_template_id: str = "system"
    validation_rule_overrides: dict[str, Any] = field(default_factory=dict)
    # Режимы остановок валидации. Отсутствующий ключ означает "auto";
    # сохраняем только явные enabled/disabled, чтобы старые Redis-сессии
    # и новый датасет получали безопасное автоматическое поведение.
    validation_check_modes: dict[str, str] = field(default_factory=dict)
    # Режимы остановок «Предобработки» (см. TsAnalysisPreprocessing.tsx ::
    # CHECKS) -- та же семантика auto/enabled/disabled, что и у валидации
    # (validation_check_modes выше), но отдельный словарь: это разные
    # степперы разных вкладок, и отключение проверки диапазонов в
    # «Валидации» не должно влиять на режим проверки пропусков в
    # «Предобработке». Отсутствующий ключ означает "auto".
    preprocessing_check_modes: dict[str, str] = field(default_factory=dict)
    # Параметры обратимых преобразований, добавленных остановками
    # предобработки. Ключ — имя созданной колонки; значение содержит
    # source/method/lambda и версионируется вместе с сессией.
    preprocessing_transformations: dict[str, dict[str, Any]] = field(default_factory=dict)
    # SVIS-02 (upgrade_science_visual.md §6): доверенный metadata-слой
    # единиц/display names колонок: {имя: {display_name?, units?,
    # authority="analyst", version, updated_at, updated_by}}. Заполняется
    # явным ручным workflow или серверной декларацией demo_catalog
    # (scientific_dataset_meta.set_column_meta,
    # CAS по expected_version); единицы не выводятся из значений колонок;
    # неизвестное честно маркируется (column_units -> reason).
    # Персистится (сериализация ниже, урок F1: несериализованное поле
    # терялось бы на каждом save->get Redis-пути); set_dataset сбрасывает.
    column_metadata: dict[str, dict[str, Any]] = field(default_factory=dict)
    # Реестр происхождения колонок (PROGR-24-ORIGIN-A,
    # spec_status_original_series.md): {имя: {stage, source, created_at}}.
    # Заполняется ЕДИНСТВЕННОЙ точкой -- apps/api/column_origin.py::
    # register_derived_columns (сравнение колонок до/после apply, колонки
    # НЕ угадываются по суффиксу); вызывается во всех apply-эндпоинтах,
    # добавляющих колонки. Область гейтов качества (пропуски/выбросы/
    # регулярность/валидация) -- колонки датафрейма МИНУС этот реестр
    # (canonical_columns); профиль по производным -- отдельно, вне статуса.
    # Append-only: запись о колонке, удалённой мимо реестра, безвредна
    # (область пересекается с фактическими колонками датафрейма).
    # Новый датасет сбрасывает реестр (set_dataset): новый анализ -- все
    # колонки нового файла исходные.
    derived_columns: dict[str, dict[str, Any]] = field(default_factory=dict)
    # Подтверждённые периоды из аналитической остановки «Спектральный
    # анализ». Это не transformation: DataFrame не меняется, решение
    # служит явным входом следующей остановки генерации признаков.
    preprocessing_spectral_selection: dict[str, Any] = field(default_factory=dict)
    # Последний применённый набор каузальных лаговых/rolling/calendar/
    # Fourier-признаков. Хранится отдельно от transformations: это пакет
    # новых X-колонок с общим warm-up и train-fold контрактом.
    preprocessing_feature_generation: dict[str, Any] = field(default_factory=dict)
    # Fold-safe конфигурация масштабирования. В отличие от обычных
    # transformations здесь не хранятся параметры, обученные на полном
    # датасете: scaler должен fit-иться внутри train каждого временного fold.
    preprocessing_scaling_recipe: dict[str, Any] = field(default_factory=dict)
    # Произвольные регрессоры supervised-моделей (Task 124, финальная
    # сертификация): объявления колонок датасета, подключаемых к
    # fold-local FeaturePlan как family=exogenous.  Каждая запись:
    # {column, known_in_advance, static} -- роль выводится из флагов
    # тем же авторитетом, что и каталог генерации.  Известное будущее
    # (known_in_advance=True) попадает в regressor-канал Prophet;
    # historic-объявления существуют только в train-срезе fold'а.
    # Новый датасет сбрасывает список: старые колонки могут отсутствовать.
    modeling_feature_regressors: list[dict[str, Any]] = field(default_factory=list)
    # Последний рассчитанный на вкладке EDA план временной валидации.
    # Modeling использует его как default hand-off и не заменяет silently
    # собственными horizon/folds после перехода между вкладками.
    eda_validation_strategy: dict[str, Any] = field(default_factory=dict)
    # Session-backed контур Моделирования. Pipeline хранит только статусы
    # канонических 11 стадий из modeling.yaml, artifacts — JSON-совместимые
    # результаты, привязанные к fingerprint checkpoint modeling_entry.
    modeling_pipeline: dict[str, StageStatus] = field(default_factory=_empty_modeling_pipeline)
    modeling_artifacts: dict[str, Any] = field(default_factory=dict)
    # Подтверждённое аналитиком решение по недостаточной длине ряда.
    sufficiency_plan: dict[str, Any] = field(default_factory=dict)
    # ── Слой 1 трассы «Прогресса» (§5, Task PROGR-3) ──
    # run_id -- идентификатор ИССЛЕДОВАНИЯ (не session_id, §5): фиксируется
    # при первой загрузке датасета (ensure_run_id на первом событии трассы
    # при активном датасете); сбрасывается в set_dataset (новый датасет =
    # новое исследование, §3.1). Формат "RUN-XXXXXXXX" -- читаемый,
    # человекопроизносимый идентификатор для техподдержки (§5.3).
    run_id: str = ""
    # ── DOCLOG-0 (spec_documentation_logging.md §9.1/§15.1): владение ──
    # Сессия -- способ работы, не владелец (§9.1); в dev/транзитном
    # контуре владелец запуска -- СУБЪЕКТ-СУРРОГАТ сессии (псевдоним
    # cookie, apps/api/identity.py::subject_pseudonym -- значение
    # cookie НЕ является идентичностью). Привязка -- first-write-wins
    # (ensure_owner_binding), при restore -- НАСЛЕДОВАНИЕМ; сериализуется
    # (урок F1: поле обязано переживать save→get, иначе Redis-путь
    # теряет владельца на каждом save). None -- честное отсутствие
    # (сессии до DOCLOG-0; суррогат вычисляется детерминированно при
    # первой привязке run).
    owner_subject: Optional[str] = None
    tenant_id: Optional[str] = None
    owner_account_id: Optional[str] = None
    # Внутрисессионный буфер stored-событий (каноническая форма to_dict(),
    # 8+1 ключей). Пишет apps/api/trace_hook.py (§4.2) на успешных ответах;
    # читается через read_pipeline_trace() -- граница нормализации старых
    # 3-польных записей (риск-таблица plan_progress.md, Task PROGR-3).
    pipeline_trace: list[dict[str, Any]] = field(default_factory=list)
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def touch(self) -> None:
        self.updated_at = datetime.now(timezone.utc).isoformat()

    # ── Слой 1 трассы (§5, Task PROGR-3) ──────────────────────────

    def ensure_run_id(self) -> str:
        """Фиксирует run_id исследования при первом вызове (§5: генерируется
        по факту первой загрузки датасета). Идемпотентен: повторные вызовы
        возвращают тот же идентификатор. Вызывается хуком трассы перед
        записью события при активном датасете -- первый трассируемый
        эндпоинт сессии и есть загрузка (upload_completed)."""
        if not self.run_id:
            self.run_id = "RUN-" + uuid.uuid4().hex[:8].upper()
        return self.run_id

    def ensure_owner_binding(self) -> tuple[Optional[str], Optional[str]]:
        """DOCLOG-0 (§15.1): фиксирует владение сессии -- first-write-wins.
        Субъект-суррогат = псевдоним session_id (identity.subject_pseudonym:
        значение cookie не восстанавливаемо и не дисклоужается, T4);
        tenant -- серверный дефолт (из запроса НЕ читается, R09/T5).
        Возвращает (owner_subject, tenant_id); существующая привязка
        (в т.ч. restore-наследование) НЕ переписывается."""
        from apps.api.identity import DEFAULT_TENANT_ID, subject_pseudonym

        if self.owner_subject is None and self.owner_account_id is None:
            self.owner_subject = subject_pseudonym(self.session_id)
        if self.tenant_id is None:
            self.tenant_id = DEFAULT_TENANT_ID
        return self.owner_subject, self.tenant_id

    def append_trace_event(self, event: TraceEvent) -> None:
        """Дописывает событие в буфер слоя 1 (§5) в stored-форме to_dict().

        R1 (сертификация PROGR-1-CERT): payload копируется ГЛУБОКО --
        трасса-аудит не разделяет вложенные структуры с источником
        (payload плоские и малые, цена копии незначима). Вытеснение при
        превышении MAX_PIPELINE_TRACE_EVENTS -- старейшие записи.
        """
        stored = event.to_dict()
        stored["payload"] = deepcopy(stored["payload"])
        self.pipeline_trace.append(stored)
        while len(self.pipeline_trace) > MAX_PIPELINE_TRACE_EVENTS:
            self.pipeline_trace.pop(0)

    def read_pipeline_trace(self) -> list[TraceEvent]:
        """Граница чтения трассы слоя 1 (риск-таблица plan_progress.md,
        Task PROGR-3): каждое stored-событие нормализуется через
        TraceEvent.from_dict -- Redis-сессии со старыми 3-польными
        записями мигрируют к канону §4.1 fail-closed к дефолтам.

        Битая запись (чужая стадия, не-словарь) ПРОПУСКАЕТСЯ с warning,
        а не роняет чтение: трасса -- вспомогательный журнал, одна
        повреждённая запись не должна лишать панель «Прогресс»
        остальных событий (та же философия деградации, что Task 143).
        Неизвестный event_type сознательно сохраняется (R3, сертификация
        PROGR-1-CERT: аудит важнее строгой схемы на чтении).
        """
        events: list[TraceEvent] = []
        for item in self.pipeline_trace:
            if not isinstance(item, dict):
                logger.warning(
                    "Session %s: не-словарная запись трассы пропущена",
                    self.session_id,
                )
                continue
            try:
                events.append(TraceEvent.from_dict(item, run_id=self.run_id))
            except (ValueError, KeyError, TypeError) as exc:
                logger.warning(
                    "Session %s: запись трассы пропущена при нормализации: %s",
                    self.session_id,
                    exc,
                )
        return events

    def set_dataset(self, dataset: DatasetInfo, dataframe: Optional[pd.DataFrame]) -> None:
        """Новый датасет -- сбрасывает прогресс по этапам (новый анализ).

        Также сбрасывает target_column: новый датасет может не содержать
        старую колонку, оставлять её устаревшей небезопасно (приведёт к
        ошибке в backtest).
        """
        from apps.api.scientific import authorize_dataframe
        authorize_dataframe(dataframe)
        from apps.api.authentication.demo_lifecycle import prepare_analysis
        admitted_run = prepare_analysis()
        self.dataset = dataset
        self.dataframe = dataframe
        # AUDIT-C: новая загрузка -- новая ревизия данных (0) и свой
        # дайджест контента; контекст запуска пересчитывается от новых
        # компонентов (новый датасет = новый анализ, план §6 п.2).
        self.data_revision = 0
        self.data_digest = compute_data_digest(dataframe)
        self.stages = {s: "pending" for s in STAGES}
        self.stages["upload"] = "done"
        self.last_active_stage = "upload"
        self.target_column = None
        # PROGR-25-A: источник выбора сбрасывается вместе с целью --
        # новый датасет = новый анализ; авто-фиксация применит правило
        # к новому фрейму в точке загрузки.
        self.target_column_source = None
        self.date_column = None
        self.passport_history = []
        self.passport_checkpoints = []
        # PANEL-MODELS-3a: новый датасет = новая панельная вселенная.
        self.panel_passport_history = []
        self.panel_entry_checkpoints = []
        self.type_schema = {}
        self.validation_template_id = "system"
        self.validation_rule_overrides = {}
        self.validation_check_modes = {}
        self.preprocessing_check_modes = {}
        self.preprocessing_transformations = {}
        # PROGR-24-ORIGIN-A: новый датасет = новый анализ -- производных
        # колонок у нового файла ещё нет, реестр происхождения пуст.
        self.derived_columns = {}
        # SVIS-02: новый датасет = новая вселенная метаданных -- описания
        # единиц/display names колонок не переносятся молча на другой
        # файл (правила слоя -- apps/api/scientific_dataset_meta.py).
        self.column_metadata = {}
        self.preprocessing_spectral_selection = {}
        self.preprocessing_feature_generation = {}
        self.preprocessing_scaling_recipe = {}
        self.modeling_feature_regressors = []
        self.eda_validation_strategy = {}
        self.reset_modeling()
        self.sufficiency_plan = {}
        # PROGR-3: новый датасет = новое исследование (§3.1): run_id и
        # слой 1 трассы перезапускаются вместе с остальным прогрессом;
        # новый run_id зафиксируется хуком на upload_completed загрузки.
        self.run_id = admitted_run or ""
        self.pipeline_trace = []
        self.touch()

    def set_target_column(self, column_name: str) -> None:
        """Установить выбранную прогнозируемую колонку.

        ВАЖНО: валидация существования колонки и её числового типа
        выполняется на уровне API-роутера (где есть доступ к DataFrame и
        можно вернуть осмысленную ошибку 404/422). Здесь -- только мутация
        поля, без проверки, чтобы не тащить pandas-логику в dataclass.
        Вызывающий роутер ОБЯЗАН проверить:
          1) session.dataframe is not None
          2) column_name in df.columns
          3) df[column_name] числовая
        """
        if column_name != self.target_column:
            self.reset_passports()
        self.target_column = column_name
        self.touch()

    def set_date_column(self, column_name: Optional[str]) -> None:
        """Установить дату ряда и инвалидировать несопоставимые паспорта.

        UPLOAD-RECOMP-2 (2026-10-20, §3.1): column_name=None -- легитимное
        подтверждение аналитика «временной колонки нет» (маркер
        «(не использовать)» на остановке «Структура»); паспорта
        инвалидируются как при любой смене решения."""
        if column_name != self.date_column:
            self.reset_passports()
        self.date_column = column_name
        self.touch()

    def append_passport_snapshot(
        self,
        stage: str,
        passport: dict[str, Any],
        fingerprint: str,
    ) -> PassportSnapshot:
        """Добавить снимок без перезаписи предыдущих расчётов."""
        if stage not in PASSPORT_STAGES:
            raise ValueError(f"Неизвестный этап паспорта: {stage}")
        if not self.target_column:
            raise ValueError("Для паспорта не выбрана target_column")
        from apps.api.science_sheet import capture_passport_facts
        snapshot = PassportSnapshot(
            snapshot_id=str(uuid.uuid4()),
            stage=stage,
            passport=deepcopy(passport),
            fingerprint=fingerprint,
            target_column=self.target_column,
            date_column=self.date_column,
            captured_at=datetime.now(timezone.utc).isoformat(),
            science_facts=capture_passport_facts(self),
        )
        self.passport_history.append(snapshot)
        self.touch()
        return snapshot

    def latest_passport(self, stage: str) -> Optional[PassportSnapshot]:
        """Последний снимок этапа либо None; история остаётся append-only."""
        if stage not in PASSPORT_STAGES:
            return None
        return next(
            (item for item in reversed(self.passport_history) if item.stage == stage),
            None,
        )

    def append_passport_checkpoint(
        self,
        stage: str,
        snapshot: PassportSnapshot,
        *,
        previous_snapshot_id: Optional[str],
        created_snapshot: bool,
    ) -> PassportCheckpoint:
        """Зафиксировать handoff, ссылаясь на существующий снимок."""
        if stage not in PASSPORT_CHECKPOINT_STAGES:
            raise ValueError(f"Неизвестный этап checkpoint паспорта: {stage}")
        stored_snapshot = self.passport_snapshot(snapshot.snapshot_id)
        if stored_snapshot is None:
            raise ValueError("Checkpoint должен ссылаться на снимок текущей сессии")
        snapshot = stored_snapshot
        checkpoint = PassportCheckpoint(
            checkpoint_id=str(uuid.uuid4()),
            stage=stage,
            snapshot_id=snapshot.snapshot_id,
            source_stage=snapshot.stage,
            previous_snapshot_id=previous_snapshot_id,
            fingerprint=snapshot.fingerprint,
            target_column=snapshot.target_column,
            date_column=snapshot.date_column,
            created_snapshot=created_snapshot,
            confirmed_at=datetime.now(timezone.utc).isoformat(),
        )
        self.passport_checkpoints.append(checkpoint)
        self.touch()
        return checkpoint

    def latest_passport_checkpoint(self, stage: str) -> Optional[PassportCheckpoint]:
        if stage not in PASSPORT_CHECKPOINT_STAGES:
            return None
        return next(
            (item for item in reversed(self.passport_checkpoints) if item.stage == stage),
            None,
        )

    # ── PANEL-MODELS-3a: панельный контур (зеркало modeling_entry) ──

    def append_panel_passport_snapshot(
        self,
        *,
        passport: dict[str, Any],
        fingerprint: str,
    ) -> PassportSnapshot:
        """Добавить снимок PanelPassport (append-only, вселенная панели).

        Панельный паспорт существует только при выбранной target_column
        (контракт панели требует target). Структура PassportSnapshot
        переиспользуется: stage="panel_entry", fingerprint -- fingerprint
        ПАНЕЛИ (panel_fingerprint), а не однорядного паспорта.
        """
        if not self.target_column:
            raise ValueError("Для панельного паспорта не выбрана target_column")
        from apps.api.science_sheet import capture_passport_facts
        snapshot = PassportSnapshot(
            snapshot_id=str(uuid.uuid4()),
            stage="panel_entry",
            passport=deepcopy(passport),
            fingerprint=fingerprint,
            target_column=self.target_column,
            date_column=self.date_column,
            captured_at=datetime.now(timezone.utc).isoformat(),
            science_facts=capture_passport_facts(self),
        )
        self.panel_passport_history.append(snapshot)
        self.touch()
        return snapshot

    def latest_panel_passport(self) -> Optional[PassportSnapshot]:
        """Последний панельный снимок; история остаётся append-only."""
        return next(
            (item for item in reversed(self.panel_passport_history)
             if item.stage == "panel_entry"),
            None,
        )

    def panel_passport_snapshot(self, snapshot_id: str) -> Optional[PassportSnapshot]:
        return next(
            (item for item in reversed(self.panel_passport_history)
             if item.snapshot_id == snapshot_id),
            None,
        )

    def append_panel_entry_checkpoint(
        self,
        snapshot: PassportSnapshot,
        *,
        previous_snapshot_id: Optional[str],
        created_snapshot: bool,
    ) -> PassportCheckpoint:
        """Зафиксировать панельный handoff, ссылаясь на снимок панели.

        Зеркало append_passport_checkpoint для stage="panel_entry":
        подтверждение аналитика на pre-flight панельного контура.
        Однорядный checkpoint modeling_entry не создаётся и не читается.
        """
        stored_snapshot = self.panel_passport_snapshot(snapshot.snapshot_id)
        if stored_snapshot is None:
            raise ValueError("Checkpoint должен ссылаться на снимок текущей сессии")
        snapshot = stored_snapshot
        checkpoint = PassportCheckpoint(
            checkpoint_id=str(uuid.uuid4()),
            stage="panel_entry",
            snapshot_id=snapshot.snapshot_id,
            source_stage=snapshot.stage,
            previous_snapshot_id=previous_snapshot_id,
            fingerprint=snapshot.fingerprint,
            target_column=snapshot.target_column,
            date_column=snapshot.date_column,
            created_snapshot=created_snapshot,
            confirmed_at=datetime.now(timezone.utc).isoformat(),
        )
        self.panel_entry_checkpoints.append(checkpoint)
        self.touch()
        return checkpoint

    def latest_panel_entry_checkpoint(self) -> Optional[PassportCheckpoint]:
        return next(
            (item for item in reversed(self.panel_entry_checkpoints)
             if item.stage == "panel_entry"),
            None,
        )

    def passport_snapshot(self, snapshot_id: str) -> Optional[PassportSnapshot]:
        return next(
            (item for item in reversed(self.passport_history) if item.snapshot_id == snapshot_id),
            None,
        )

    def reset_passports(self) -> None:
        self.passport_history = []
        self.passport_checkpoints = []
        # PANEL-MODELS-3a: смена данных/цели/даты честно инвалидирует
        # и панельную вселенную (факты привязаны к прежнему содержимому).
        self.panel_passport_history = []
        self.panel_entry_checkpoints = []
        self.eda_validation_strategy = {}
        self.reset_modeling()
        self.touch()

    def reset_modeling(self) -> None:
        """Сбросить результаты, которые нельзя переносить между рядами."""
        self.modeling_pipeline = _empty_modeling_pipeline()
        self.modeling_artifacts = {}
        self.touch()

    def set_stage(self, stage: str, status: StageStatus) -> None:
        if stage not in self.stages:
            return
        self.stages[stage] = status
        if status in ("in_progress", "done"):
            self.last_active_stage = stage
        self.touch()

    # ── AUDIT-C: ревизии данных и серверный контекст расчёта ────────

    def set_dataframe(self, df: Optional[pd.DataFrame], *, reason: str = "") -> bool:
        """ЕДИНАЯ ТОЧКА замены DataFrame (централизованное повышение
        контекста данных, план §6 п.6: «повысить контекст и инвалидировать
        зависимые результаты централизованно»).

        Ревизия повышается ТОЛЬКО при фактическом изменении контента
        (дайджест до/после): no-op apply не выдаётся за изменённые данные
        (план §6 п.2), preview/чтения сюда не доходят. Недоступность
        дайджеста (compute_data_digest вернул "") трактуется БЕЗОПАСНО --
        как изменение (устаревший результат, выданный за current, дороже
        лишней инвалидации, спека §8.2).

        Возвращает ФАКТ изменения (True -- data_revision повышен):
        вызывающий код и тесты различают мутацию и no-op. Исторические
        события/события трассы НЕ стираются (инвалидирование -- задача
        проекций AUDIT-5B/3 по реестру зависимостей pipeline_graph).
        """
        from apps.api.scientific import authorize_dataframe
        authorize_dataframe(df)
        if df is None:
            changed = self.dataframe is not None
        else:
            new_digest = compute_data_digest(df)
            changed = (
                self.dataframe is None
                or not new_digest  # дайджест недоступен -- безопасная сторона
                or new_digest != self.data_digest
            )
        self.dataframe = df
        if changed:
            self.data_revision += 1
            self.data_digest = compute_data_digest(df) if df is not None else ""
            self.touch()
        return changed

    def current_context_components(self) -> Optional[dict[str, str]]:
        """Scope-компоненты контекста расчёта текущего состояния (AUDIT-C,
        реестр зависимостей pipeline_graph); None -- активного датасета
        нет (контекст существует только у исследования, §5)."""
        if self.dataset is None:
            return None
        return context_components(
            dataset_fingerprint=self.dataset.dataset_fingerprint,
            data_revision=self.data_revision,
            target_column=self.target_column,
            date_column=self.date_column,
        )

    def current_context_id(self) -> Optional[str]:
        """Серверный context_id текущего контекста расчёта (AUDIT-C,
        контракт §3.4): вычисляется от run_id + компонентов; None -- нет
        датасета или запуск ещё не зафиксирован (честное отсутствие,
        «незаполняемое поле отсутствует»). Смена цели/даты/данных меняет
        компоненты -- контекст пересчитывается той же функцией."""
        if self.dataset is None or not self.run_id:
            return None
        return compute_context_id(
            run_id=self.run_id,
            components=self.current_context_components() or {},
        )


# ────────────────────────────────────────────────────────────────────
# Serialization helpers (shared by Memory → JSON → Redis path)
# ────────────────────────────────────────────────────────────────────

def _dataset_to_dict(ds: DatasetInfo) -> dict[str, Any]:
    return asdict(ds)


def _dataset_from_dict(d: dict[str, Any]) -> DatasetInfo:
    return DatasetInfo(**d)


def _passport_snapshot_from_dict(d: dict[str, Any]) -> PassportSnapshot:
    return PassportSnapshot(
        snapshot_id=d.get("snapshot_id", str(uuid.uuid4())),
        stage=d["stage"],
        passport=deepcopy(d.get("passport", {})),
        fingerprint=d.get("fingerprint", ""),
        target_column=d.get("target_column", ""),
        date_column=d.get("date_column"),
        captured_at=d.get("captured_at", datetime.now(timezone.utc).isoformat()),
        science_facts=deepcopy(d.get("science_facts")),
    )


def _passport_checkpoint_from_dict(d: dict[str, Any]) -> PassportCheckpoint:
    return PassportCheckpoint(
        checkpoint_id=d.get("checkpoint_id", str(uuid.uuid4())),
        stage=d.get("stage", "modeling_entry"),
        snapshot_id=d.get("snapshot_id", ""),
        source_stage=d.get("source_stage", "start"),
        previous_snapshot_id=d.get("previous_snapshot_id"),
        fingerprint=d.get("fingerprint", ""),
        target_column=d.get("target_column", ""),
        date_column=d.get("date_column"),
        created_snapshot=bool(d.get("created_snapshot", False)),
        confirmed_at=d.get("confirmed_at", datetime.now(timezone.utc).isoformat()),
    )


def _dataframe_to_json(df: pd.DataFrame) -> str:
    """Сериализация DataFrame в JSON-строку.

    orient='split' -- самый компактный формат, сохраняет dtypes (через
    индексы и имена колонок). date_format='iso' -- datetime колонки
    уходят как ISO-8601 строки, при чтении конвертируются обратно.

    ОГРАНИЧЕНИЯ (не блокируют MVP):
      - tz-aware datetimes: теряют tz при roundtrip (приходят как naive
        UTC). На практике в наших датасетах tz-aware нет (CSV-парсинг
        даёт naive).
      - period dtype: приходит как str. Если встретится -- конвертировать
        на месте при чтении.
      - non-serializable значения (object-dtype с произвольными Python
        объектами): default=str fallback в json.dumps.
    """
    return df.to_json(orient="split", date_format="iso", default_handler=str)


def _dataframe_from_json(s: str) -> pd.DataFrame:
    """Десериализация DataFrame из JSON-строки."""
    df = pd.read_json(io_string(s), orient="split", convert_dates=True)
    return df


def io_string(s: str):
    """Wrapper to avoid top-level `from io import StringIO` (keeps imports tight)."""
    from io import StringIO
    return StringIO(s)


def session_to_dict(session: AnalysisSession) -> dict[str, Any]:
    """Полная сериализация AnalysisSession в dict (JSON-совместимый).

    Используется RedisSessionStore, но также доступен как утилита для
    отладки/логирования. MemorySessionStore не вызывает (хранит ссылку).
    """
    return {
        "session_id": session.session_id,
        "storage_revision": session.storage_revision,
        # Task 143: штамп версии схемы (см. константу выше); legacy-документы
        # без поля читаются как схема 0 -- session_from_dict не требует его.
        "session_schema_version": SESSION_SCHEMA_VERSION,
        "dataset": _dataset_to_dict(session.dataset) if session.dataset else None,
        "dataframe_json": _dataframe_to_json(session.dataframe) if session.dataframe is not None else None,
        "stages": dict(session.stages),
        "last_active_stage": session.last_active_stage,
        "target_column": session.target_column,
        # PROGR-25-A/F1 (сертификация, docs/cert_progr25a_2026-10-08.md §7):
        # происхождение выбора обязано переживать персистенцию -- иначе
        # production-путь Redis (Upstash/render.com) на каждом save→get
        # терял источник: авто-выбор читался как legacy None («user»),
        # шапка задачи B не показывала «(авто)».
        "target_column_source": session.target_column_source,
        # AUDIT-C: ревизия данных и дайджест контента -- основа серверного
        # контекста расчёта; переживают персистенцию (восстановленная
        # сессия сравнивает контент без пересчёта до следующей замены).
        "data_revision": session.data_revision,
        "data_digest": session.data_digest,
        "date_column": session.date_column,
        "passport_history": [asdict(item) for item in session.passport_history],
        "passport_checkpoints": [asdict(item) for item in session.passport_checkpoints],
        # PANEL-MODELS-3a: панельная вселенная переживает персистенцию
        # (Redis-режим: restore без панельных фактов ломал бы checkpoint).
        "panel_passport_history": [asdict(item) for item in session.panel_passport_history],
        "panel_entry_checkpoints": [asdict(item) for item in session.panel_entry_checkpoints],
        "type_schema": dict(session.type_schema),
        "validation_template_id": session.validation_template_id,
        "validation_rule_overrides": dict(session.validation_rule_overrides),
        "validation_check_modes": dict(session.validation_check_modes),
        "preprocessing_check_modes": dict(session.preprocessing_check_modes),
        "preprocessing_transformations": dict(session.preprocessing_transformations),
        # PROGR-24-ORIGIN-A: реестр происхождения колонок (v3 схемы)
        "derived_columns": deepcopy(session.derived_columns),
        # SVIS-02: доверенный metadata-слой колонок переживает
        # персистенцию (урок F1: Redis-путь терял бы описания на каждом
        # save->get; «после F5/restore» -- обязательный сценарий DoD).
        "column_metadata": deepcopy(session.column_metadata),
        "preprocessing_spectral_selection": dict(session.preprocessing_spectral_selection),
        "preprocessing_feature_generation": dict(session.preprocessing_feature_generation),
        "preprocessing_scaling_recipe": dict(session.preprocessing_scaling_recipe),
        "modeling_feature_regressors": [
            dict(item) for item in session.modeling_feature_regressors
        ],
        "eda_validation_strategy": deepcopy(session.eda_validation_strategy),
        "modeling_pipeline": dict(session.modeling_pipeline),
        "modeling_artifacts": deepcopy(session.modeling_artifacts),
        "sufficiency_plan": dict(session.sufficiency_plan),
        # PROGR-3: слой 1 трассы (§5) -- stored-события и run_id исследования
        "run_id": session.run_id,
        # DOCLOG-0 (§15.1): владение переживает персистенцию (урок F1:
        # PROGR-25-A-CERT -- несериализованное поле терялось на каждом
        # save→get Redis-пути). Аддитивные ключи; legacy-документы без
        # них читаются as None (session_from_dict).
        "owner_account_id": session.owner_account_id,
        "owner_subject": session.owner_subject,
        "tenant_id": session.tenant_id,
        "pipeline_trace": deepcopy(session.pipeline_trace),
        "updated_at": session.updated_at,
    }


def session_from_dict(d: dict[str, Any]) -> AnalysisSession:
    """Десериализация AnalysisSession из dict.

    BACKCOMPAT: старые записи в Redis могут не содержать target_column
    type_schema и validation_*. d.get(...) восстанавливает такие сессии с
    безопасными дефолтами, поэтому rolling deploy не ломает активные сессии.
    """
    # Task 143a (сертификация Task 143, находка F-A): валидный JSON
    # НЕ-объект (null / число / массив / строка) под ключом -- тоже
    # коррапт-запись.  Без guard'а session_from_dict падал сырым
    # AttributeError (d.get не существует у не-dict), который НЕ входит
    # в except-кортежи ни get(), ни save() -- сессия блокировалась
    # навсегда, вопреки контракту деградации Task 143 («мусор не несёт
    # ревизии и не может быть "свежее"»).  TypeError входит в оба
    # кортежа: get() -> None + warning, save() -> revision 0 + перезапись.
    if not isinstance(d, dict):
        raise TypeError(
            f"Session document must be a JSON object, got {type(d).__name__}"
        )
    dataset = _dataset_from_dict(d["dataset"]) if d.get("dataset") else None
    df = _dataframe_from_json(d["dataframe_json"]) if d.get("dataframe_json") is not None else None
    # SVIS-02: доверенный metadata-слой колонок. BACKCOMPAT: старые
    # документы без ключа читаются пустым слоем (честное отсутствие);
    # коррапт-запись (не dict) -- честный пустой слой, не сырой сбой.
    raw_column_metadata = d.get("column_metadata")
    column_metadata: dict[str, dict[str, Any]] = {}
    if isinstance(raw_column_metadata, dict):
        for name, record in raw_column_metadata.items():
            if isinstance(record, dict):
                column_metadata[str(name)] = dict(record)
    document_schema_version = int(d.get("session_schema_version", 0))
    if document_schema_version > SESSION_SCHEMA_VERSION:
        # Rolling back-deploy: документ из БОЛЕЕ нового приложения.  Чтение
        # не падает (неизвестные поля игнорируются), но факт дисклоужен --
        # последующий save() может безвозвратно урезать незнакомые поля.
        logger.warning(
            "Session %s carries schema version %d newer than supported %d; "
            "unrecognized fields will be dropped on the next save",
            d.get("session_id"),
            document_schema_version,
            SESSION_SCHEMA_VERSION,
        )
    return AnalysisSession(
        session_id=d["session_id"],
        storage_revision=int(d.get("storage_revision", 0)),
        dataset=dataset,
        dataframe=df,
        stages=dict(d.get("stages", {})),
        last_active_stage=d.get("last_active_stage"),
        target_column=d.get("target_column"),  # None для старых записей
        # PROGR-25-A/F1: None для старых документов без поля (backcompat
        # rolling-deploy; легаси-семантика: потребители читают None как «user»).
        target_column_source=d.get("target_column_source"),
        # AUDIT-C: 0/"" для старых документов без полей (план §6 п.5:
        # «читать старые сессии с unknown-метаданными»); ревизия 0 -- честное
        # «ревизия неизвестна/начальная», не выдуманная.
        data_revision=int(d.get("data_revision", 0) or 0),
        data_digest=str(d.get("data_digest", "") or ""),
        date_column=d.get("date_column"),
        passport_history=[
            _passport_snapshot_from_dict(item)
            for item in d.get("passport_history", [])
        ],
        passport_checkpoints=[
            _passport_checkpoint_from_dict(item)
            for item in d.get("passport_checkpoints", [])
        ],
        # PANEL-MODELS-3a: [] для старых записей (backcompat rolling-deploy).
        panel_passport_history=[
            _passport_snapshot_from_dict(item)
            for item in d.get("panel_passport_history", []) or []
            if isinstance(item, dict)
        ],
        panel_entry_checkpoints=[
            _passport_checkpoint_from_dict(item)
            for item in d.get("panel_entry_checkpoints", []) or []
            if isinstance(item, dict)
        ],
        type_schema=dict(d.get("type_schema", {})),  # {} для старых записей
        validation_template_id=d.get("validation_template_id", "system"),
        validation_rule_overrides=dict(d.get("validation_rule_overrides", {})),
        validation_check_modes=dict(d.get("validation_check_modes", {})),
        preprocessing_check_modes=dict(d.get("preprocessing_check_modes", {})),
        preprocessing_transformations=dict(d.get("preprocessing_transformations", {})),
        # PROGR-24-ORIGIN-A: {} для старых записей -- все колонки исходные.
        # Мусорные записи (не-словарные значения / не-строковые ключи)
        # отбрасываются, не роняя сессию (философия деградации Task 143):
        # реестр -- факультативные метаданные, его потеря лишь временно
        # делает колонку «исходной», а не ломает гейты.
        derived_columns={
            str(name): dict(entry)
            for name, entry in (d.get("derived_columns", {}) or {}).items()
            if isinstance(entry, dict)
        },
        # SVIS-02: доверенный metadata-слой колонок (персистенция, урок F1).
        column_metadata=column_metadata,
        preprocessing_spectral_selection=dict(d.get("preprocessing_spectral_selection", {})),
        preprocessing_feature_generation=dict(d.get("preprocessing_feature_generation", {})),
        preprocessing_scaling_recipe=dict(d.get("preprocessing_scaling_recipe", {})),
        # [] для старых записей Redis: произвольные регрессоры появились
        # после Task 126 (финальная сертификация Task 124).
        modeling_feature_regressors=[
            dict(item) for item in d.get("modeling_feature_regressors", []) or []
        ],
        eda_validation_strategy=deepcopy(d.get("eda_validation_strategy", {})),
        modeling_pipeline={
            stage: dict(d.get("modeling_pipeline", {})).get(stage, "pending")
            for stage in MODELING_STAGE_IDS
        },
        modeling_artifacts=deepcopy(d.get("modeling_artifacts", {})),
        sufficiency_plan=dict(d.get("sufficiency_plan", {})),
        # PROGR-3: слой 1 трассы (§5). Не-словарные записи мусорного
        # документа отбрасываются здесь (Task 143: мусор не роняет сессию);
        # нормализация к канону -- на read_pipeline_trace().
        run_id=str(d.get("run_id", "") or ""),
        # DOCLOG-0: None для старых документов без полей (backcompat
        # rolling-deploy; суррогат вычислится при первой привязке run).
        owner_account_id=(str(d["owner_account_id"]) if d.get("owner_account_id") is not None else None),
        owner_subject=(
            str(d["owner_subject"])
            if isinstance(d.get("owner_subject"), str) and d.get("owner_subject")
            else None
        ),
        tenant_id=(
            str(d["tenant_id"])
            if isinstance(d.get("tenant_id"), str) and d.get("tenant_id")
            else None
        ),
        pipeline_trace=[
            item for item in (d.get("pipeline_trace", []) or [])
            if isinstance(item, dict)
        ],
        updated_at=d.get("updated_at", datetime.now(timezone.utc).isoformat()),
    )


# ────────────────────────────────────────────────────────────────────
# SessionStore ABC
# ────────────────────────────────────────────────────────────────────


class SessionStore(ABC):
    """Абстракция хранилища сессий.

    Все 4 метода должны быть реализованы любым бэкендом. Контракт
    гарантирует, что MemorySessionStore и RedisSessionStore ведут себя
    одинаково с точки зрения вызывающего кода.

    Сохранение изменений: после мутации AnalysisSession (set_dataset /
    set_stage) вызывающий код ОБЯЗАН вызвать save(session). Без save()
    изменения НЕ персистятся (в Redis -- точно; в Memory -- видны по
    ссылке, но контракт требует save() везде).
    """

    @abstractmethod
    def get(self, session_id: str) -> Optional[AnalysisSession]:
        """Вернуть сессию по id или None если не найдена."""
        ...

    @abstractmethod
    def get_or_create(self, session_id: str) -> AnalysisSession:
        """Вернуть существующую сессию или создать новую (пустую)."""
        ...

    @abstractmethod
    def save(self, session: AnalysisSession) -> None:
        """Персистировать сессию через optimistic revision check.

        ДОЛЖЕН вызываться после любой мутации AnalysisSession. Без
        save() изменения потеряются в Redis-режиме. Устаревший снимок
        ДОЛЖЕН вызвать SessionConflictError, а не затереть свежие данные.
        """
        ...

    @abstractmethod
    def delete(self, session_id: str) -> bool:
        """Удалить сессию. Вернуть True если существовала, False иначе."""
        ...

    # -- AUDIT-6C: readiness-проба (план §18 п.3) --

    def readiness_probe(self) -> dict[str, Any]:  # pragma: no cover - контракт
        """Дешёвая проба готовности хранилища сессий (по требованию из
        /health/ops). Не-abstract: сторонние фейки наследуют дефолт.
        Memory -- тривиально ok; Redis -- ping с коротким таймаутом.
        Причина отказа -- safe_error (без URL/пароля)."""
        return {"ok": True, "backend": "unknown"}


# ────────────────────────────────────────────────────────────────────
# MemorySessionStore
# ────────────────────────────────────────────────────────────────────


class MemorySessionStore(SessionStore):
    """In-memory dict хранилище -- default в dev и тестах.

    Не переживает рестарт процесса, не работает при нескольких воркерах.
    В production -- RedisSessionStore (см. get_session_store()).
    """

    def __init__(self) -> None:
        self._sessions: dict[str, AnalysisSession] = {}

    def readiness_probe(self) -> dict[str, Any]:
        """AUDIT-6C: in-memory cache готов всегда (процесс жив)."""
        return {"ok": True, "backend": "memory"}

    def get(self, session_id: str) -> Optional[AnalysisSession]:
        return self._sessions.get(session_id)

    def get_or_create(self, session_id: str) -> AnalysisSession:
        session = self._sessions.get(session_id)
        if session is None:
            session = AnalysisSession(session_id=session_id)
            self._sessions[session_id] = session
        return session

    def save(self, session: AnalysisSession) -> None:
        # В memory ссылка уже в _sessions (если был get_or_create), поэтому
        # мутации видны сразу. save() всё же обновляет optimistic revision и
        # регистрирует объекты, созданные вне get_or_create.
        current = self._sessions.get(session.session_id)
        if (
            current is not None
            and current is not session
            and current.storage_revision != session.storage_revision
        ):
            raise SessionConflictError(
                f"Stale session revision {session.storage_revision}; "
                f"current revision is {current.storage_revision}"
            )
        session.touch()
        session.storage_revision += 1
        self._sessions[session.session_id] = session

    def delete(self, session_id: str) -> bool:
        if session_id in self._sessions:
            del self._sessions[session_id]
            return True
        return False


# ────────────────────────────────────────────────────────────────────
# RedisSessionStore
# ────────────────────────────────────────────────────────────────────


class RedisSessionStore(SessionStore):
    """Redis-backed SessionStore для production MVP.

    Используется при REDIS_URL env (см. get_session_store()). Сохраняет
    сессии между рестартами процесса и позволяет масштабировать на
    несколько воркеров/подов.

    КЛЮЧИ:
      cisstat:session:{session_id} → JSON-строка (см. session_to_dict)
      TTL: SESSION_TTL_SECONDS (30 дней) -- обновляется при каждом save()

    ЗАВИСИМОСТИ: redis>=5.0 (sync клиент, так как FastAPI-роутеры sync).
    Для Upstash: REDIS_URL=rediss://default:password@host:port
    (двойная 's' в rediss:// -- TLS, обязательно для Upstash).

    СЕРИАЛИЗАЦИЯ: DataFrame → JSON (orient='split'). См.
    _dataframe_to_json для ограничений (tz-aware, period dtype).
    """

    KEY_PREFIX = "cisstat:session:"

    def __init__(
        self,
        client: Any,
        ttl_seconds: int = SESSION_TTL_SECONDS,
        url: Optional[str] = None,
    ) -> None:
        """
        Args:
            client: redis.Redis ИЛИ fakeredis.FakeStrictRedis (для тестов).
            ttl_seconds: TTL на ключ сессии. Обновляется при каждом save().
            url: AUDIT-6C -- исходный REDIS_URL (для readiness-пробы с
                коротким таймаутом; опционально -- без него проба через
                client.ping()).
        """
        self._client = client
        self._ttl = ttl_seconds
        self._url = url

    @staticmethod
    def from_env() -> "RedisSessionStore":
        """Создаёт RedisSessionStore из REDIS_URL env.

        REDIS_URL поддерживает оба варианта:
          - redis://[:password@]host:port/db  -- без TLS
          - rediss://[:password@]host:port/db -- с TLS (Upstash)

        Поднимает RuntimeError если REDIS_URL не задан.
        """
        import redis  # late import -- не падает если redis не установлен и не нужен

        url = os.environ.get("REDIS_URL")
        if not url:
            raise RuntimeError(
                "REDIS_URL env var is required for RedisSessionStore. "
                "Set it to your Redis/Upstash connection string."
            )
        client = redis.Redis.from_url(url, decode_responses=True)
        return RedisSessionStore(client=client, url=url)

    # -- AUDIT-6C: readiness-проба (план §18 п.3) --

    # Проба с ограниченным connect timeout: /health/ops не должен висеть
    # на недоступном Redis (TCP-таймаут по умолчанию -- минуты).
    _PROBE_CONNECT_TIMEOUT_SECONDS = 3
    _PROBE_SOCKET_TIMEOUT_SECONDS = 5

    def readiness_probe(self) -> dict[str, Any]:
        """Честная готовность Redis: PING. При наличии исходного URL
        проба делает ОТДЕЛЬНОЕ коротко-таймаутное соединение (health не
        переиспользует пул прикладных операций и не висит на недоступном
        хосте). Причина отказа -- safe_error (без URL/пароля)."""
        import time as _time

        start = _time.monotonic()
        try:
            if self._url:
                import redis as _redis

                probe_client = _redis.Redis.from_url(
                    self._url,
                    decode_responses=True,
                    socket_connect_timeout=self._PROBE_CONNECT_TIMEOUT_SECONDS,
                    socket_timeout=self._PROBE_SOCKET_TIMEOUT_SECONDS,
                )
                probe_client.ping()
            else:
                self._client.ping()
            return {
                "ok": True,
                "backend": "redis",
                "latency_ms": round((_time.monotonic() - start) * 1000, 2),
            }
        except Exception as exc:
            return {
                "ok": False,
                "backend": "redis",
                "latency_ms": round((_time.monotonic() - start) * 1000, 2),
                "error": safe_health_error(exc),
            }

    def _key(self, session_id: str) -> str:
        return f"{self.KEY_PREFIX}{session_id}"

    def get(self, session_id: str) -> Optional[AnalysisSession]:
        try:
            raw = self._client.get(self._key(session_id))
            if raw is None:
                return None
            data = json.loads(raw)
            return session_from_dict(data)
        except (json.JSONDecodeError, KeyError, TypeError, UnicodeDecodeError) as e:
            # Task 143: в контракт деградации входит и НЕчитаемый сырой документ
            # (бинарный мусор под ключом -- UnicodeDecodeError как в клиенте с
            # decode_responses=True, так и в json.loads для bytes-варианта).
            # Семантика «протухшего TTL»: warning + None -> get_or_create
            # выдаёт пустую сессию; save() перезапишет мусор (см. save()).
            logger.warning("Failed to deserialize session %s: %s", session_id, e)
            return None

    def get_or_create(self, session_id: str) -> AnalysisSession:
        session = self.get(session_id)
        if session is None:
            session = AnalysisSession(session_id=session_id)
            # НЕ сохраняем сразу -- пустая сессия пишется только при первом
            # save(), чтобы не плодить пустые ключи (для Upstash free tier
            # экономия на количестве команд важна).
        return session

    def save(self, session: AnalysisSession) -> None:
        from redis.exceptions import WatchError

        key = self._key(session.session_id)
        expected_revision = int(session.storage_revision)
        next_revision = expected_revision + 1
        try:
            with self._client.pipeline() as pipe:
                pipe.watch(key)
                current_raw = pipe.get(key)
                if current_raw is None:
                    current_revision = 0
                else:
                    try:
                        current_revision = int(
                            json.loads(current_raw).get("storage_revision", 0)
                        )
                    except (json.JSONDecodeError, TypeError, ValueError,
                            AttributeError) as exc:
                        # Task 143: нечитаемый документ (коррапт-запись,
                        # бинарный мусор, усечённый JSON) не может быть
                        # «свежее» -- он не несёт ревизии вовсе.  CAS защищает
                        # только валидные документы; мусор разрешено
                        # перезаписать первой же save(), иначе сессия
                        # блокируется навсегда (get() -> None, save() ->
                        # конфликт, выхода нет).  Читаемая ревизия = 0.
                        # Task 143a (F-A): AttributeError -- валидный JSON
                        # не-объект (null/число/массив/строка) под ключом:
                        # .get() у него не существует, ревизии он тоже не несёт.
                        logger.warning(
                            "Session %s holds an unparseable document (%s); "
                            "treating stored revision as 0",
                            session.session_id,
                            exc,
                        )
                        current_revision = 0
                if current_revision != expected_revision:
                    raise SessionConflictError(
                        f"Stale session revision {expected_revision}; "
                        f"current revision is {current_revision}"
                    )
                session.touch()
                data = session_to_dict(session)
                data["storage_revision"] = next_revision
                payload = json.dumps(data, default=str)
                pipe.multi()
                pipe.set(key, payload, ex=self._ttl)
                pipe.execute()
        except WatchError as exc:
            raise SessionConflictError(
                f"Session {session.session_id} changed during save"
            ) from exc
        session.storage_revision = next_revision

    def delete(self, session_id: str) -> bool:
        key = self._key(session_id)
        # Redis DEL возвращает количество удалённых ключей
        result = self._client.delete(key)
        return bool(result)


# ────────────────────────────────────────────────────────────────────
# PostgresSessionStore (V2.3: session_backend memory -> Postgres)
# ────────────────────────────────────────────────────────────────────


class PostgresSessionStore(SessionStore):
    """Postgres-backed SessionStore (V2.3, durable-доктрина платформы).

    Доктрина: spec_auth_architecture.md §63 -- «PostgreSQL --
    authoritative durable store; Redis -- throttling/cache/leases, не
    единственный источник»; In-memory только тест/dev, не production
    fallback. Кандидат v2.3 из worklog11 закрыт: /health/ops
    session_backend effective=postgres в проде (compose api:
    CISSTAT_SESSION_BACKEND=postgres).

    СХЕМА (миграция 0022, ops-каталог research_runs.run_migrations):
      analysis_sessions(session_id PK, storage_revision, payload JSONB,
      created_at, updated_at, expires_at) + индекс expires_at.
      Схема поднимается автоматически первым _connect() (самомиграция)
      и ДО startup-пробы в required-режиме (fresh DB без
      bootstrap-контейнера стартует, не падает на UndefinedTable).

    КОНКУРЕНТНОСТЬ: save() -- optimistic CAS: SELECT ... FOR UPDATE по
    PK + сравнение storage_revision; чужой более свежий снимок --
    SessionConflictError (паритет Redis WatchError -> SessionConflictError
    и контракту ревизии Memory).

    TTL (паритет Redis EX на каждом SET): expires_at = now() +
    SESSION_TTL_SECONDS обновляется каждым save(); протухшая строка
    логически отсутствует (get -> None + ленивый delete;
    get_or_create выдаёт свежую сессию), save() протухшего снимка --
    SessionConflictError (паритет Redis: ключ истёк -> current_revision
    = 0). Мёртвые строки не копятся: prune-on-save удаляет все
    expires_at <= now() (индекс idx_analysis_sessions_expires).

    ДРАЙВЕР: psycopg (v3) импортируется лениво -- паритет
    PostgresResearchRunStore/RedisSessionStore: среда без драйвера
    просто не выбирает этот backend; импорт модуля не падает.
    Ленивый коннект: psycopg.connect() на каждую операцию (объёмы одной
    платформы -- не интернет-масштаб; пул -- зрелая оптимизация).
    """

    _PROBE_CONNECT_TIMEOUT_SECONDS = 3

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn
        self._schema_ready = False
        self._lock = threading.Lock()

    @staticmethod
    def from_env() -> "PostgresSessionStore":
        dsn = os.environ.get("DATABASE_URL")
        if not dsn:
            raise RuntimeError(
                "DATABASE_URL env var is required for PostgresSessionStore. "
                "Set it to your Postgres connection string."
            )
        return PostgresSessionStore(dsn=dsn)

    def ensure_schema(self, conn: Any = None) -> None:
        """Идемпотентное применение ops-миграций (0001-0018 + 0022) --
        паритет PostgresArtifactRegistry._connect: один прогон на процесс.
        Вызывается первым _connect() и фабрикой в required-режиме ДО
        startup-пробы. Отказ миграции НЕ кэшируется (повтор на следующей
        операции)."""
        if self._schema_ready:
            return
        with self._lock:
            if self._schema_ready:
                return
            from apps.api.research_runs import run_migrations

            own_conn = conn is None
            if own_conn:
                import psycopg

                conn = psycopg.connect(self._dsn, autocommit=False)
            try:
                run_migrations(conn)
                self._schema_ready = True
            finally:
                if own_conn:
                    conn.close()

    def _connect(self):
        from apps.api.workers.connection import projection_connection
        shared = projection_connection(self._dsn)
        if shared is not None:
            return shared
        import psycopg  # late import -- см. докстринг класса

        conn = psycopg.connect(self._dsn, autocommit=False)
        if not self._schema_ready:
            self.ensure_schema(conn)
        return conn

    # -- AUDIT-6C: readiness-проба (паритет PostgresResearchRunStore) --

    def readiness_probe(self) -> dict[str, Any]:
        """Честная готовность Postgres: SELECT 1 + COUNT(*) от таблицы
        сессий. Без side-эффектов (отдельное autocommit-соединение;
        миграции проба НЕ выполняет -- их статус виден через ok=False
        при отсутствии объектов схемы). Причина отказа -- safe_health_error
        (класс исключения; детали в operational-логах)."""
        import psycopg

        start = time.monotonic()
        try:
            with psycopg.connect(
                self._dsn,
                autocommit=True,
                connect_timeout=self._PROBE_CONNECT_TIMEOUT_SECONDS,
            ) as conn, conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.execute("SELECT COUNT(*) FROM analysis_sessions")
                cur.fetchone()
            return {
                "ok": True,
                "backend": "postgres",
                "latency_ms": round((time.monotonic() - start) * 1000, 2),
            }
        except Exception as exc:
            return {
                "ok": False,
                "backend": "postgres",
                "latency_ms": round((time.monotonic() - start) * 1000, 2),
                "error": safe_health_error(exc),
            }

    def get(self, session_id: str) -> Optional[AnalysisSession]:
        try:
            with self._connect() as conn, conn.cursor() as cur:
                cur.execute(
                    "SELECT payload, expires_at <= now() AS expired "
                    "FROM analysis_sessions WHERE session_id=%s",
                    (session_id,),
                )
                row = cur.fetchone()
                if row is None:
                    return None
                if row[1]:
                    # Протухшая строка логически отсутствует (паритет
                    # Redis TTL): ленивый delete, следующий get_or_create
                    # выдаёт свежую сессию.
                    cur.execute(
                        "DELETE FROM analysis_sessions WHERE session_id=%s",
                        (session_id,),
                    )
                payload = row[0]
            if isinstance(payload, (str, bytes, bytearray)):
                payload = json.loads(payload)
            return session_from_dict(payload)
        except (
            json.JSONDecodeError,
            KeyError,
            TypeError,
            UnicodeDecodeError,
        ) as e:
            # Task 143: нечитаемый payload -- та же деградация, что и в
            # Redis-режиме: warning + None -> get_or_create выдаёт
            # пустую сессию; save() перезапишет мусор. Ревизия -- отдельная
            # колонка, поэтому мусорный payload не блокирует CAS.
            logger.warning("Failed to deserialize session %s: %s", session_id, e)
            return None

    def get_or_create(self, session_id: str) -> AnalysisSession:
        session = self.get(session_id)
        if session is None:
            session = AnalysisSession(session_id=session_id)
            # НЕ сохраняем сразу -- пустая сессия пишется только при
            # первом save() (паритет Memory/Redis).
        return session

    def save(self, session: AnalysisSession) -> None:
        from apps.api.workers.execution import publish_session
        if publish_session(self,session):
            return
        expected_revision = int(session.storage_revision)
        next_revision = expected_revision + 1
        with self._connect() as conn, conn.cursor() as cur:
            # Prune-on-save: протухшие строки логически отсутствуют
            # (паритет авто-expiry Redis); выполняется в той же
            # транзакции, что и CAS -- конфликт откатит и prune.
            cur.execute("DELETE FROM analysis_sessions WHERE expires_at <= now()")
            cur.execute(
                "SELECT storage_revision FROM analysis_sessions "
                "WHERE session_id=%s FOR UPDATE",
                (session.session_id,),
            )
            row = cur.fetchone()
            current_revision = row[0] if row else 0
            if current_revision != expected_revision:
                raise SessionConflictError(
                    f"Stale session revision {expected_revision}; "
                    f"current revision is {current_revision}"
                )
            session.touch()
            data = session_to_dict(session)
            data["storage_revision"] = next_revision
            payload = json.dumps(data, default=str)
            if row:
                cur.execute(
                    "UPDATE analysis_sessions SET payload=%s::jsonb, "
                    "storage_revision=%s, updated_at=now(), "
                    "expires_at=now() + (%s * interval '1 second') "
                    "WHERE session_id=%s",
                    (
                        payload,
                        next_revision,
                        SESSION_TTL_SECONDS,
                        session.session_id,
                    ),
                )
            else:
                cur.execute(
                    "INSERT INTO analysis_sessions"
                    "(session_id, storage_revision, payload, expires_at) "
                    "VALUES (%s, %s, %s::jsonb, now() + (%s * interval '1 second'))",
                    (
                        session.session_id,
                        next_revision,
                        payload,
                        SESSION_TTL_SECONDS,
                    ),
                )
        # Транзакция закоммичена (psycopg with-block): ревизия снимка
        # синхронизируется с durable-значением.
        session.storage_revision = next_revision

    def delete(self, session_id: str) -> bool:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                "DELETE FROM analysis_sessions WHERE session_id=%s",
                (session_id,),
            )
            return cur.rowcount > 0


# ────────────────────────────────────────────────────────────────────
# Factory + singleton
# ────────────────────────────────────────────────────────────────────

_store: Optional[SessionStore] = None

# Явные значения CISSTAT_SESSION_BACKEND. Неизвестное значение -- fail
# fast (паритет get_storage_mode: опечатка конфигурации не должна тихо
# означать memory-auto; урок инцидента AUTH-06-OPS №2).
_VALID_SESSION_BACKENDS = ("memory", "redis", "postgres", "auto")


def get_session_store() -> SessionStore:
    """Возвращает singleton SessionStore.

    ВЫБОР БЭКЕНДА (паритет get_research_run_store / get_artifact_registry):
      - CISSTAT_SESSION_BACKEND=memory -> Memory (приоритет над DSN --
        это ВЫБРАННЫЙ backend, observable в snapshot как
        configured=memory);
      - CISSTAT_SESSION_BACKEND=redis или REDIS_URL -> RedisSessionStore
        (legacy MVP, паритет прежнего контракта);
      - CISSTAT_SESSION_BACKEND=postgres или DATABASE_URL ->
        PostgresSessionStore (durable-доктрина spec_auth_architecture
        §63; compose api: CISSTAT_SESSION_BACKEND=postgres);
      - иначе -> MemorySessionStore (configured=auto, dev/тесты).

    Явное значение выбирает backend ДОРОЖЕ авто-сигналов: REDIS_URL при
    CISSTAT_SESSION_BACKEND=postgres больше не перехватывает выбор, и
    наоборот (explicit wins -- паритет runs-фабрики). Авто-сигнал
    DATABASE_URL учитывается только если это Postgres-DSN (схемы
    postgres:// / postgresql://); чужой DSN не переводит сессии в
    postgres и не роняет advisory-старт на первом же коннекте.

    РЕЖИМЫ ХРАНЕНИЯ (AUDIT-6C, план §18 п.1; P21/F14, симметрично
    get_research_run_store; CISSTAT_STORAGE_MODE):
      - ``required``: Postgres/Redis с неверной конфигурацией /
        недоступной БД (startup readiness-probe) -- fail-closed
        RuntimeError, тихий Memory fallback ЗАПРЕЩЁН;
      - ``advisory`` (default): fallback в Memory допустим, но НЕ тихий
        -- фиксируется configured/effective/degraded + безопасная
        причина; состояние видно в /health/ops.

    Startup-проба и ensure_schema выполняются ТОЛЬКО в required режиме
    (advisory сохраняет ленивый контракт: конструирование не открывает
    соединение; недоступность БД в advisory наблюдаема через
    /health/ops readiness). ensure_schema в required поднимает
    ops-миграции ДО пробы: fresh DB стартует без отдельного
    bootstrap-контейнера для 0022.

    Один раз созданный экземпляр переиспользуется во всех последующих
    вызовах. Тесты могут сбросить singleton через
    reset_session_store_for_testing().
    """
    global _store
    if _store is not None:
        return _store

    mode = get_storage_mode()
    backend_explicit = os.environ.get("CISSTAT_SESSION_BACKEND", "").strip().lower()
    redis_url = os.environ.get("REDIS_URL", "")
    database_url = os.environ.get("DATABASE_URL", "").strip()
    if database_url and not database_url.lower().startswith(
        ("postgres://", "postgresql://")
    ):
        # Чужой/мусорный DSN (sqlalchemy-диалект, file:, sqlite:, ...)
        # не является авто-сигналом Postgres: psycopg.connect его всё равно
        # не возьмёт. Игнорируется ТОЛЬКО для auto-выбора; явный
        # CISSTAT_SESSION_BACKEND=postgres с любым DSN идёт честным
        # postgres-путём (advisory -> видимая деградация, required ->
        # fail-closed). В лог -- только схема, без значения (T6).
        logger.warning(
            "DATABASE_URL scheme %r не является Postgres DSN -- для "
            "auto-выбора session backend игнорируется",
            database_url.split(":", 1)[0] + ":",
        )
        database_url = ""

    if backend_explicit and backend_explicit not in _VALID_SESSION_BACKENDS:
        raise RuntimeError(
            f"CISSTAT_SESSION_BACKEND={backend_explicit!r} не поддерживается; "
            f"допустимо: {'|'.join(_VALID_SESSION_BACKENDS)} "
            "(fail fast, паритет get_storage_mode)"
        )

    if backend_explicit == "memory":
        _store = MemorySessionStore()
        record_backend_selected(COMPONENT_SESSION, "memory", "memory")
    elif backend_explicit == "redis" or (not backend_explicit and redis_url):
        # AUDIT-6C: выбор backend фиксируется ДО попытки (симметрично
        # get_research_run_store) -- отказ инициализации виден в snapshot.
        record_backend_selected(COMPONENT_SESSION, "redis", "initializing")
        try:
            candidate = RedisSessionStore.from_env()
            if mode == "required":
                probe = candidate.readiness_probe()
                if not probe.get("ok"):
                    reason = probe.get("error") or "readiness probe failed"
                    raise RuntimeError(
                        "SessionStore: Redis backend required, "
                        f"но недоступен (fail-closed, P21/F14): {reason}"
                    )
            _store = candidate
            record_backend_selected(COMPONENT_SESSION, "redis", "redis")
            logger.info("SessionStore: RedisSessionStore initialized (REDIS_URL set)")
        except Exception as e:
            reason = safe_error(e)
            if mode == "required":
                record_backend_selected(
                    COMPONENT_SESSION, "redis", "unavailable",
                    reason=reason, degraded=True,
                )
                raise RuntimeError(
                    "SessionStore: Redis backend required, "
                    f"но инициализация не удалась (fail-closed, P21/F14): "
                    f"{reason}"
                ) from e
            # Fallback на Memory если Redis недоступен на старте --
            # допустим ТОЛЬКО в advisory-режиме и только с ЯВНЫМ
            # effective backend (AUDIT-6C: «тихий» запрещён и здесь).
            logger.error(
                "SessionStore: Redis init failed (%s), ЯВНАЯ деградация "
                "в Memory (advisory mode; состояние в /health/ops)", reason,
            )
            record_backend_fallback(
                COMPONENT_SESSION, "redis", reason, effective="memory"
            )
            _store = MemorySessionStore()
    elif backend_explicit == "postgres" or (not backend_explicit and database_url):
        # V2.3 (durable-доктрина): выбор фиксируется ДО попытки -- отказ
        # инициализации виден в snapshot как configured=postgres.
        record_backend_selected(COMPONENT_SESSION, "postgres", "initializing")
        try:
            candidate = PostgresSessionStore.from_env()
            if mode == "required":
                # Схема поднимается ДО startup-пробы: fresh DB (без
                # bootstrap-контейнера) стартует, а не падает на
                # UndefinedTable (урок AUTH-06-OPS-PHASE1, runbook §bootstrap).
                candidate.ensure_schema()
                probe = candidate.readiness_probe()
                if not probe.get("ok"):
                    reason = probe.get("error") or "readiness probe failed"
                    raise RuntimeError(
                        "SessionStore: Postgres backend required, "
                        f"но недоступен (fail-closed, P21/F14): {reason}"
                    )
            _store = candidate
            record_backend_selected(COMPONENT_SESSION, "postgres", "postgres")
            logger.info("SessionStore: PostgresSessionStore initialized (durable)")
        except Exception as e:
            reason = safe_error(e)
            if mode == "required":
                # P21/F14: тихий Memory fallback в required-режиме
                # запрещён -- ошибка конфигурации/драйвера/миграции/БД
                # останавливает запуск, а не подменяет долговечность
                # памятью процесса.
                record_backend_selected(
                    COMPONENT_SESSION, "postgres", "unavailable",
                    reason=reason, degraded=True,
                )
                raise RuntimeError(
                    "SessionStore: Postgres backend required, "
                    f"но инициализация не удалась (fail-closed, P21/F14): "
                    f"{reason}"
                ) from e
            logger.error(
                "SessionStore: Postgres init failed (%s), ЯВНАЯ деградация "
                "в Memory (advisory mode; состояние в /health/ops)", reason,
            )
            record_backend_fallback(
                COMPONENT_SESSION, "postgres", reason, effective="memory"
            )
            _store = MemorySessionStore()
    else:
        _store = MemorySessionStore()
        record_backend_selected(COMPONENT_SESSION, "auto", "memory")

    return _store


def peek_session_store() -> Optional[SessionStore]:
    """Чтение singleton БЕЗ инициализации (AUDIT-6C, симметрично
    peek_research_run_store): /health/ops не провоцирует создание
    хранилища фактом запроса health. None -- ещё не вызывалась."""
    return _store


def reset_session_store_for_testing() -> None:
    """Сбросить singleton. ТОЛЬКО для тестов.

    Используется в tests/api/test_session_store.py для изоляции тестов
    фабрики от глобального состояния.
    """
    global _store
    _store = None


# ────────────────────────────────────────────────────────────────────
# Cookie helpers (ортогонально к хранилищу)
# ────────────────────────────────────────────────────────────────────


def get_or_create_session_id(request: Request, response: Response) -> str:
    """
    Читает cookie `cisstat_session_id`; если её нет -- создаёт новую и
    выставляет httponly-cookie в ответ. Используется во ВСЕХ роутерах,
    читающих/пишущих AnalysisSession (session.py, а также upload в
    public.py/internal.py через upload_common.py) -- сессия НЕ
    различается по /v1/public vs /v1/internal, один и тот же
    браузер = одна сессия независимо от того, каким фронтендом
    (embedded/standalone) он сейчас пользуется.

    SameSite/Secure зависят от топологии деплоя: локально фронтенд и
    бэкенд на одном хосте (localhost, разные порты) -- это same-site,
    подходит Lax без Secure (работает по HTTP). В продакшене фронтенд
    (Vercel) и бэкенд (Render/...) -- РАЗНЫЕ домены, это cross-site;
    браузер не отправит Lax-cookie на fetch()-запрос с чужого домена --
    нужны SameSite=None + Secure=True (обязательно вместе, того требует
    спецификация, благо оба сервиса всё равно на HTTPS). Переключатель --
    по наличию ALLOWED_ORIGINS (тот же сигнал "мы в продакшене", что и
    для CORS в main.py, не заводим отдельную переменную).
    """
    is_production = bool(os.environ.get("ALLOWED_ORIGINS"))

    from apps.api.ownership import session_pointer
    session_id = session_pointer(request)
    if session_id != request.cookies.get(SESSION_COOKIE_NAME):
        response.set_cookie(
            key=SESSION_COOKIE_NAME,
            value=session_id,
            httponly=True,
            samesite="none" if is_production else "lax",
            secure=is_production,
            max_age=SESSION_TTL_SECONDS,  # 30 дней -- синхронизировано с TTL Redis
        )
    return session_id
