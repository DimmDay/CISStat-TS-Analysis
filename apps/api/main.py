# apps/api/main.py
"""
FastAPI-бэкенд для CISStat TS Analysis.

ВАЖНО: этот сервис оборачивает уже протестированную бизнес-логику из
основного репозитория CISStat-TS-Analysis (app/core/*, app/validation/*,
app/data/*, app/features/*, app/preprocessing/*). Разместите эту папку
так, чтобы указанные модули были импортируемы -- проще всего положить
apps/api рядом с app.py в том же репозитории, а не в изолированный
монорепозиторий фронтендов.

Два семейства роутов:
- /v1/public/*   -- для внешних покупателей, авторизация по API-ключу
- /v1/internal/* -- для embedded-режима (доверяет сессии портала)
- /v1/models/*   -- ПРИМЕР эндпоинта, защищённого по ВОЗМОЖНОСТИ
                     (require_capability("can_train_models")), см. plans.py

Запуск (для разработки): uvicorn main:app --reload --port 8000
"""
import logging
import os
from contextlib import asynccontextmanager

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from apps.api.session_store import SessionConflictError
# PROGR-3: хук трассы «Прогресса» -- единая точка интеграции §4.2
# (таблица маршрутов путь -> (stage, node_id, event_type) внутри модуля).
from apps.api.trace_hook import TraceHookMiddleware
# DOCLOG-3 (§13.2/§19.1): request-корреляция + наблюдаемость ingress
# (X-Request-ID, traceparent-валидация, api.request с sampling). Отдельно
# от хука трассы: трасса -- журнал решений (§1), telemetry -- техпоток.
from apps.api.telemetry import TelemetryContextMiddleware, emit as telemetry_emit

from apps.api.routers import public, internal, models, session, diagnostics, diagnostics_internal, modeling_session
from apps.api.routers import forecasting_session, tasks_session
# UPLOAD-DB-4 (фаза B): БД-дорожка «Загрузки» -- монтируется в ОБОИХ
# семействах (конвенция платформы; один модуль реализации, см. модуль).
from apps.api.routers import upload_db
# DOCLOG-4 (§17/§19): MVP выдачи документов поверх frozen снимков --
# первые HTTP-маршруты эпика документирования.
from apps.api.routers import documentation
from apps.api.routers import doc_profiles
from apps.api.routers import monitoring
from apps.api.routers import logs, authentication, api_keys, demo
# PROGR-4: чтение трассы слоя 1 для панели «Прогресс» (§5 слой 1, §6.1-§6.2).
from apps.api.routers import progress
from apps.api.knowledge import router as knowledge_router_module
# AUDIT-6C (план §18): режимы хранения, in-process worker доставки,
# operational-диагностика /health/ops.
from apps.api.storage_diagnostics import get_storage_mode
from apps.api import delivery_worker
from apps.api import document_render_worker
# OPS-DIAG-1 (AUTH-13): провижининг process-wide worker-credential
# (CISSTAT_WORKER_KEY -> auth_worker_services) до старта воркеров.
from apps.api.workers import bootstrap as worker_bootstrap


# H29 (Task DOCLOG-H29-UIHONEST-AUDITVIEW, 2026-10-27): состав
# durable-контура, проверяемого на старте в required-режиме. Паритет
# фабрик AUDIT-6C: runs/session закрывали AUDIT-6C, artifacts/snapshots
# имели контракт, но не проверялись на старте, documents доведён до
# контракта этой задачей (ранее -- тихий выбор backend + сломанный
# from_env: ImportError research_runs.database_dsn на durable-пути).
# Документный слой = snapshots/artifacts/documents (байты rendition --
# в общем object store) -- проверяется согласованно, класс S4/S5
# «исследование недоступно после рестарта free-тира» устраняется
# fail-closed стартом, а не обнаружением на первом запросе «Документов».
_startup_required_factories = (
    "runs", "session", "artifacts", "snapshots", "documents",
)


def _startup_factory_runs() -> None:
    from apps.api.research_runs import get_research_run_store

    get_research_run_store()


def _startup_factory_session() -> None:
    from apps.api.session_store import get_session_store

    get_session_store()


def _startup_factory_artifacts() -> None:
    from apps.api.artifact_store import get_artifact_registry

    get_artifact_registry()


def _startup_factory_snapshots() -> None:
    from apps.api.report_snapshot import get_snapshot_registry

    get_snapshot_registry()


def _startup_factory_documents() -> None:
    from apps.api.document_jobs import get_document_registry

    get_document_registry()


def verify_required_storage_backends() -> None:
    """Startup-проверка required-режима хранения (AUDIT-6C + H29):
    все фабрики durable-контура (_startup_required_factories) вызываются
    ДО начала обслуживания -- каждая сама fail-closed в required
    (readiness-проба на выборе): неверная конфигурация/драйвер/миграция/
    недоступная БД роняют старт, uvicorn завершается, оркестратор видит
    неработающий контейнер вместо тихой Memory-подмены. В advisory --
    честный no-op: ленивое создание без side-эффектов (прежний контракт
    dev/тестов), состояние фабрик видно в /health/ops."""
    if get_storage_mode() != "required":
        return None
    import sys as _sys

    module = _sys.modules[__name__]
    for name in _startup_required_factories:
        getattr(module, f"_startup_factory_{name}")()
    return None


@asynccontextmanager
async def _lifespan(app: FastAPI):
    """Startup/shutdown API (AUDIT-6C):

    - required-режим хранения: фабрики вызываются ДО начала обслуживания
      -- неверная конфигурация/драйвер/миграция/недоступная БД роняют
      старт (fail-closed P21/F14; uvicorn завершается, оркестратор видит
      неработающий контейнер вместо тихой Memory-подмены);
    - in-process worker доставки (остаток AUDIT-6B): авто-старт по env
      (CISSTAT_DELIVERY_WORKER_ENABLED/INTERVAL); shutdown останавливает.
    """
    if get_storage_mode() == "required":
        # Фабрики сами fail-closed в required-режиме (startup readiness-
        # probe). Memory-режим (auto) не трогаем: ленивое создание без
        # side-эффектов -- прежний контракт dev/тестов. H29: проверяется
        # ПОЛНЫЙ durable-контур (runs/session/artifacts/snapshots/documents).
        verify_required_storage_backends()
        logger.info("Startup: required-режим хранения -- фабрики проверены")
    # F-CERT-H1 (AUTH-CERT): прогрев durable-слоёв ДО начала
    # обслуживания -- ops-каталог (ALTER ... ACCESS EXCLUSIVE даже как
    # no-op) обязан быть готов до первого запроса, иначе lazy-DDL второго
    # слоя внутри запроса самодедлочится против незакрытой транзакции
    # первого (conn A/conn B). Отказ обязательного слоя -- fail-closed
    # RuntimeError; telemetry -- AC11 (не роняет старт). Порядок
    # «миграция до старта api» -- паритет продового деплоя и harness
    # AUTH-CERT. Провижининг: /health/ops storage_warmup. Вызов
    # безусловный: модуль сам гардит по режиму хранения (required --
    # полный прогрев реестра; advisory/auto -- честный no-op со статусом
    # skipped, ленивый контракт dev/тестов сохранён).
    from apps.api.storage_warmup import warmup_durable_layers

    warmup_durable_layers()
    if get_storage_mode() == "required":
        logger.info("Startup: durable-слои прогреты (F-CERT-H1)")
    # OPS-DIAG-1 (AUTH-13): идемпотентная регистрация process-wide
    # worker-credential (CISSTAT_WORKER_KEY) в auth_worker_services ДО
    # старта воркеров. Старт api от этого НЕ зависит (сбой -- warning
    # + честный статус в /health/ops worker_credential): credential --
    # deployment-конфиг, а не живоспособность сервиса. revoked/expired
    # строки не воскрешаются (ротация ключа); пустой env -- missing.
    worker_bootstrap.startup_check()
    # DOCLOG-3 (§13.1): lifecycle-события в техпоток (essential -- не
    # сэмплируются); сбой телеметрии не влияет на старт (AC11).
    telemetry_emit(
        "api.startup", severity="info", essential=True,
        message_template="API startup: storage/worker factories checked",
        outcome="success",
    )
    delivery_worker.start_delivery_worker()
    # DOCLOG-5 (§18): in-process worker асинхронного рендера тяжёлых
    # форматов документов (env CISSTAT_DOCUMENT_RENDER_WORKER_*);
    # shutdown останавливает (паритет DeliveryWorker).
    document_render_worker.start_document_render_worker()
    from apps.api.authentication import demo_sweeper
    demo_sweeper.start()
    # AUTH-20: bounded periodic delivery обязательного audit-outbox + prune
    # revocation ledger (только required-режим; сбой -- warning + health).
    from apps.api.authentication import ops_sweeper
    ops_sweeper.start()
    try:
        yield
    finally:
        ops_sweeper.stop()
        demo_sweeper.stop()
        document_render_worker.stop_document_render_worker()
        delivery_worker.stop_delivery_worker()
        telemetry_emit(
            "api.shutdown", severity="info", essential=True,
            message_template="API shutdown: worker stopped",
            outcome="success",
        )


app = FastAPI(
    title="CISStat TS Analysis API",
    version="1.0.0",
    description="API для анализа временных рядов: паспорт свойств, "
                 "валидация, предобработка, признаки.",
    lifespan=_lifespan,
)

# AUTH-01: generated DTOs and versioned operation metadata; no new route.
from apps.api.access_registry import install_openapi_contract
install_openapi_contract(app)

# AUTH-06: exact configured HTTPS origins, no wildcard preview credentials.
from apps.api.authentication.csrf import configured_origins
_env_origins = sorted(configured_origins())

# Хук трассы «Прогресса» (spec_progress.md §4.2, Task PROGR-3): события
# пишутся на успешных ответах по таблице маршрутов apps/api/trace_hook.py.
# Регистрация ДО CORS: последний add_middleware становится внешним, CORS
# должен остаться самым внешним слоем (существующий контракт ответов 4xx).
app.add_middleware(TraceHookMiddleware)

# DOCLOG-3 (§13.2/§19.1): telemetry-контур -- ВНУТРИ CORS, СНАРУЖИ хука
# трассы (порядок add_middleware: последний -- внешний): видит финальный
# статус, не перехватывает контракт CORS, X-Request-ID добавляется всем
# ответам включая ошибки (§13.1 error correlation).
app.add_middleware(TelemetryContextMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_env_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(public.router, prefix="/v1/public", tags=["public"])
app.include_router(internal.router, prefix="/v1/internal", tags=["internal"])
app.include_router(models.router, prefix="/v1/models", tags=["models"])
app.include_router(diagnostics.router, prefix="/v1/models", tags=["models"])
app.include_router(diagnostics_internal.router, prefix="/v1/internal", tags=["internal"])
# /v1/session -- НЕ под public/internal: сессия (AnalysisSession) общая
# для embedded и standalone, см. docstring apps/api/routers/session.py.
app.include_router(session.router, prefix="/v1/session", tags=["session"])
app.include_router(modeling_session.router, prefix="/v1/session/modeling", tags=["modeling-session"])
# Прогнозирование -- шестой этап пайплайна (spec_forecasting2.md §6): тот же
# префикс /v1/session/modeling (общая сессия/cookie), отдельный модуль роутера.
app.include_router(forecasting_session.router, prefix="/v1/session/modeling", tags=["forecasting"])
# Задачи (v2, spec_tasks_ia_addendum_v1_1.md §10): вертикальные срезы задач
# поверх артефактов пайплайна. Общая сессия/cookie; отдельный модуль роутера.
app.include_router(tasks_session.router, prefix="/v1/session/tasks", tags=["tasks"])
# PROGR-4: namespace /v1/progress/* -- канон spec_progress.md §5;
# читающий ридер трассы сам не трассируется (вне TRACE_ROUTES).
app.include_router(progress.router, prefix="/v1/progress", tags=["progress"])
# Обучение и база знаний (Шаг 4 EDU, spec_education.md §2.1/§2.2/§7.2):
# эндпоинты ОТКРЫТЫ (образование вне тарифной сетки, пользовательских
# данных нет); контент -- артефакт промоушена apps/api/knowledge/
# registry_data.json (паритет с TS-реестрами застрахован тестами).
app.include_router(knowledge_router_module.router, prefix="/v1/knowledge", tags=["knowledge"])
app.include_router(knowledge_router_module.learning_router, prefix="/v1/learning", tags=["learning"])
# UPLOAD-DB-4 (фаза B): «Загрузка → База данных (SQL)» -- паритет
# файловой дорожки (public за API-ключом, internal по cookie-сессии);
# контракт и карта ошибок -- в docstring модуля routers/upload_db.py.
app.include_router(upload_db.router, prefix="/v1/internal/upload/db", tags=["upload"])
app.include_router(upload_db.public_router, prefix="/v1/public/upload/db", tags=["upload"])
# DOCLOG-4 (§17/§19): каждый маршрут документирования проходит одну
# объектную авторизацию (R09); выдача -- через audit-тройку §14.1.
app.include_router(documentation.router, prefix="/v1/documentation", tags=["documentation"])
# DOCLOG-8 (§19): контур мониторинга -- /v1/documentation/runs/{run_id}/monitoring/*
# (единая объектная авторизация R09; сверка не мутирует научный слой).
app.include_router(monitoring.router, prefix="/v1/documentation", tags=["monitoring"])
# DOCLOG-9 (§19): профили организации -- /v1/documentation/org-profiles* и
# /v1/documentation/renditions/{id}/validations|verify-signature (§15:
# policy.admin на управление; §14.1: mandatory-аудит создания/retire).
app.include_router(doc_profiles.router, prefix="/v1/documentation", tags=["doc-profiles"])
app.include_router(logs.router, prefix="/v1/logs", tags=["logs"])
app.include_router(authentication.router, prefix="/v1/auth", tags=["auth"])
from apps.api.routers import accounts
from apps.api.routers import billing, admin_resources
app.include_router(billing.router, prefix="/v1/billing", tags=["billing"])
app.include_router(admin_resources.router, prefix="/v1/admin/resources", tags=["admin-resources"])
app.include_router(accounts.router, prefix="/v1/accounts", tags=["accounts"])
app.include_router(demo.router, prefix="/v1", tags=["demo"])
app.include_router(api_keys.router, prefix="/v1/api-keys", tags=["api-keys"])


@app.exception_handler(SessionConflictError)
async def session_conflict_handler(
    _request: Request, _exc: SessionConflictError,
) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={
            "detail": (
                "Состояние анализа изменилось в параллельном запросе; "
                "актуальные результаты сохранены. Повторите операцию."
            ),
        },
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/ops")
def health_ops():
    """Operational diagnostics (AUDIT-6C, план §18 п.3; контракт
    v1.6-6C §26.3): backend (configured/effective), storage readiness,
    delivery backlog/возраст, projection lag, degraded mode, worker
    доставки, состояние Modeling dispatch.

    Границы контракта: НЕ выдаёт URL БД, tokens и сырые exception
    payload'ы (safe_error); liveness -- отдельный /health (Render
    healthCheckPath): его тело и скорость не зависят от состояния БД.
    Диагностика НЕ инициализирует фабрики (peek-семантика: не
    инициализированное хранилище -- честное not_initialized, а не
    скрытая инициализация фактом запроса health)."""
    from apps.api.research_runs import peek_research_run_store
    from apps.api.session_store import peek_session_store
    from apps.api.storage_diagnostics import build_ops_health

    try:
        from apps.api.routers.models import models_dispatch_state

        models_state = models_dispatch_state()
    except Exception:  # pragma: no cover - диагностика не роняет health
        models_state = {"ready": False, "missing": ["<state unavailable>"]}

    snapshot = build_ops_health(
        run_store=peek_research_run_store(),
        session_store=peek_session_store(),
        worker_status=delivery_worker.delivery_worker_status(),
        models_dispatch=models_state,
    )
    # DOCLOG-5 (§18): статус worker'а асинхронного рендера документов
    # (peek-семантика; диагностика не роняет health и не инициализирует
    # фабрики).
    try:
        snapshot["document_render_worker"] = (
            document_render_worker.document_render_worker_status()
        )
    except Exception:  # pragma: no cover - диагностика не роняет health
        snapshot["document_render_worker"] = {
            "enabled": False,
            "running": False,
            "missing": ["<state unavailable>"],
        }
    # OPS-DIAG-1 (AUTH-13): состояние process-wide worker-credential
    # (peek-семантика; диагностика не роняет health; секрет и дайджест
    # ключа не выдаются -- только метаданные строки auth_worker_services).
    try:
        snapshot["worker_credential"] = worker_bootstrap.last_status()
    except Exception:  # pragma: no cover - диагностика не роняет health
        snapshot["worker_credential"] = {"state": "<state unavailable>"}
    # DOCLOG-PDF-RENDER-DEPLOY-2 (§18 дух / урок F14): факты доступности
    # зависимостей тяжёлых рендеров документов (peek-семантика: только
    # ФС allowlist-шрифта и ленивые импорты; диагностика не роняет
    # health и не инициализирует фабрики). Отсутствующий шрифт/пакет на
    # живом контейнере виден здесь ДО первого «Ошибка (failed)
    # render_dependency_unavailable» у аналитика -- stale-образ без
    # DOCLOG-PDF-FONT-DEPLOY-1 диагностируется без shell-доступа.
    try:
        from apps.api.document_renditions import render_dependencies_status

        snapshot["render_dependencies"] = render_dependencies_status()
    except Exception:  # pragma: no cover - диагностика не роняет health
        snapshot["render_dependencies"] = {
            "pdf_font": {"ok": False, "missing": ["<state unavailable>"]},
        }
    # PGV-16 OPS-1 (spec_passport_graphics_visual.md §12): печатный PNG
    # классифицируется ОТДЕЛЬНО от PDF-матрицы выше: facts-only статус
    # контейнера печати (browser/fonts/bundle + smoke /readyz, PGV-08)
    # с ограниченным probe. Peek-семантика: секция не инициализирует
    # фабрики, отказ не роняет health; URL/путь IPC/секретов нет.
    try:
        from apps.api.print_renderer_ops import print_renderer_ops_status

        snapshot["print_renderer"] = print_renderer_ops_status()
    except Exception:  # pragma: no cover - диагностика не роняет health
        snapshot["print_renderer"] = {
            "classification": "png_print (print-renderer container)",
            "enabled": False,
            "readiness": {"ok": False, "reason": "state_unavailable"},
        }
    # AUTH-20 (§18 дух, peek-семантика): facts-only состояние
    # обязательного аудита/ops-контура (outbox, sweeper, lockdown,
    # ledger, внешние входы, версия схемы). Секретов нет; диагностика
    # не роняет health и не инициализирует фабрики.
    try:
        from apps.api.authentication import ops_sweeper
        from apps.api.authentication.ops_health import build_auth_ops_health

        snapshot["auth_ops"] = build_auth_ops_health(
            audit_sweeper=ops_sweeper.status()
        )
    except Exception:  # pragma: no cover - диагностика не роняет health
        snapshot["auth_ops"] = {"state": "<state unavailable>"}
    # F-CERT-H1: статус прогрева durable-слоёв (peek-семантика;
    # диагностика не роняет health, не инициализирует фабрики и не
    # выполняет прогрев фактом запроса; DSN/секретов нет).
    try:
        from apps.api.storage_warmup import last_warmup_status

        snapshot["storage_warmup"] = last_warmup_status() or {
            "state": "not_run"
        }
    except Exception:  # pragma: no cover - диагностика не роняет health
        snapshot["storage_warmup"] = {"state": "<state unavailable>"}
    return JSONResponse(status_code=200, content=snapshot)


# PA-02 (spec_personal_account.md §12/§14): user service READ namespace; two
# GET routes. Appended at the very end of the module so no existing inventory
# evidence line moves (zero line_shifts in docs/pa02/route-review.json).
from apps.api.routers import personal_account
app.include_router(personal_account.router, prefix="/v1/personal-account", tags=["personal-account"])
