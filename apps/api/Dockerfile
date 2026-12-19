# apps/api/Dockerfile
#
# Деплой FastAPI-бэкенда CISStat TS Analysis (apps/api). НЕ путать с
# Dockerfile в корне репозитория -- тот для старого Streamlit-приложения
# (app.py), это два разных деплоя.
#
# ВАЖНО: контекст сборки должен быть КОРЕНЬ репозитория, НЕ apps/api.
# Причина: apps/api/main.py и его роутеры импортируют top-level пакеты
# `app.core.passport`, `validation.engine`, `src.catalog.
# modeling_spec_loader` -- они лежат РЯДОМ с apps/, не внутри неё (см.
# docstring в apps/api/main.py). Если собирать из apps/api как
# контекста, эти пакеты просто не попадут в образ (COPY не дотянется
# выше контекста).
#
# Настройка на Render/Railway (оба поддерживают раздельно root+путь к Dockerfile):
#   Root Directory:   .                    (корень репозитория)
#   Dockerfile Path:  apps/api/Dockerfile
# См. render.yaml в корне репозитория -- там это уже прописано.

FROM python:3.12-slim


WORKDIR /app

# UPLOAD-DB-7 (фаза C, S2/RP2): системный ODBC-стек для драйвера mssql+pyodbc.
#
# RP2-смягчение: msodbcsql18 ставится из внешнего apt-репозитория Microsoft
# (packages.microsoft.com) -- в закрытом контуре/прокси-CI он может быть
# недоступен. Слой условный: сборка с --build-arg INSTALL_MSODBCSQL18=false
# пропускает его, а MSSQL уходит на pymssql-fallback (S2): pip install pymssql
# + env UPLOAD_DB_MSSQL_DRIVER=pymssql (реестр app/data/db_connectors.py,
# _resolve_mssql_driver). unixodbc (libodbc.so.2) обязателен в обоих случаях:
# без него не импортируется сам pyodbc (manylinux-wheel линкуется с libodbc).
ARG INSTALL_MSODBCSQL18=true
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl gnupg2 ca-certificates unixodbc \
    && if [ "$INSTALL_MSODBCSQL18" = "true" ]; then \
        curl -fsSL https://packages.microsoft.com/keys/microsoft.asc \
            | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
        && curl -fsSL https://packages.microsoft.com/config/debian/12/prod.list \
            -o /etc/apt/sources.list.d/mssql-release.list \
        && apt-get update \
        && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
        && odbcinst -q -d -n "ODBC Driver 18 for SQL Server" \
            && echo "msodbcsql18 registered (UPLOAD-DB-7)"; \
    else \
        echo "INSTALL_MSODBCSQL18=false: MSSQL via pymssql-fallback (S2/RP2)"; \
    fi \
    && rm -rf /var/lib/apt/lists/*

# Системные зависимости для сборки некоторых wheel'ов (scipy/statsmodels
# на редких платформах требуют компилятор, если бинарного wheel нет).
#
# DOCLOG-PDF-FONT-DEPLOY-1 (2026-10-27): slim-образ Debian НЕ содержит
# системных шрифтов, а рендер PDF/PNG документов (§7: кириллица требует
# встроенного TTF; AC16: чтение ФС рендером ограничено allowlist) берёт
# шрифт из _PDF_FONT_CANDIDATES -- первичный кандидат
# /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf[.ttf bold].
# fonts-dejavu-core предоставляет ровно эти файлы. Без пакета «Собрать
# формат: PDF/PNG» в деплое честно терминально failed
# (render_dependency_unavailable, «Ошибка (failed) (попытка N)») при
# работающих P0-форматах -- отказ выглядит как «сломан только PDF».
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ \
    fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

COPY apps/api/requirements.txt ./apps/api/requirements.txt
# Task 138: нейро-runtime входит в production-образ (requirements-neural.txt,
# dependency_group="neural", install_extra="neural"): с регистрации
# LSTM/GRU в реестре v2 consistency-gate dispatch<->readiness обязан быть
# зелёным -- без neuralforecast runtime_available честно ложится и гейт
# уронил бы сборку.  torch -- CPU-колёса (образ без CUDA; GPU-воркеры
# на Render/Railway не декларированы, requires_gpu: false).
COPY apps/api/requirements-neural.txt ./apps/api/requirements-neural.txt
# Флаг --no-cache-dir + явная проверка импорта критичных зависимостей.
# Если pip не установит redis (например, из-за кэша слоя), сборка упадёт
# здесь с явной ошибкой, а не в runtime через fallback на Memory.
RUN pip install --no-cache-dir -r apps/api/requirements.txt \
    && pip install --no-cache-dir 'torch==2.15.0+cpu' --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r apps/api/requirements-neural.txt \
    && python -c "import redis; print('redis OK:', redis.__version__)" \
    && python -c "import psycopg; print('psycopg OK:', psycopg.__version__)" \
    && python -c "import fastapi, pandas, pydantic; print('core deps OK')" \
    && python -c "import sqlalchemy, duckdb_engine, clickhouse_connect, duckdb; print('db-track deps OK (UPLOAD-DB-4):', sqlalchemy.__version__)" \
    && python -c "import pyodbc, pymysql, cryptography; print('db-track C OK (UPLOAD-DB-7): pyodbc', pyodbc.version, '| pymysql', pymysql.__version__)" \
    && python -c "import PIL, pypdf; print('render deps OK (DOCLOG-PDF-RENDER-DEPLOY-2): PIL', PIL.__version__, '| pypdf', pypdf.__version__)" \
    && python -c "import neuralforecast, torch; print('neural OK:', neuralforecast.__version__, torch.__version__)"

# Копируем ТОЛЬКО то, что реально импортируется бэкендом (проверено
# статическим AST-разбором, см. apps/api/requirements.txt) -- не весь
# репозиторий (там ещё Streamlit-приложение app.py, два Next.js-
# фронтенда и т.д., бэкенду это не нужно, и раздувает образ).
COPY app/ ./app/
COPY validation/ ./validation/
COPY src/ ./src/
COPY apps/api/ ./apps/api/
# rules/ -- каталог YAML-спецификаций: modeling.yaml (для /candidates),
# default_rules.yaml, fao_prices.yaml, macro.yaml (для /rules/load/*).
# БЕЗ этого слоя бэкенд в проде возвращает 500 «Спецификация
# моделирования не найдена: rules/modeling.yaml» при первом вызове
# /v1/internal/models/candidates (после upload'а датасета).
COPY rules/ ./rules/
# shared/ -- каталог ОБЩИХ (frontend<->backend) реестров узлов графа.
# app/core/pipeline_graph.py читает shared/pipeline_nodes/eda_checks.json
# НА ИМПОРТЕ модуля (fail-closed, §12 п.2). Это файл-ДАННЫЕ: статический
# AST-разбор импортов, которым выбирались каталоги выше, его не видит,
# поэтому зависимость была латентной с PROGR-2 (4467fae) и вскрылась на
# передеплое render.com 2026-09-25 (инцидент DEPLOY-1): образ собирался,
# но uvicorn умирал на старте с ImportError «Общий реестр EDA не найден».
COPY shared/ ./shared/

# AUTH-06-OPS-PHASE1-V2 (2026-11-05): операторские скрипты AUTH-05 --
# в образе. README §7 выполняет их через
#   docker compose exec api python scripts/auth05/{migrate,bootstrap,verify_postgres}.py
# Раньше скрипты доставлялись эфемерным `docker cp` и терялись при
# каждом пересоздании контейнера (инцидент 2026-11-05: копия исчезла,
# migrate.py --check недоступен). Копируется ТОЛЬКО scripts/auth05/
# (~330 КБ, операторская поверхность README §7), не весь scripts/
# (~43 МБ корпусов сертификаций) -- образ не раздувается.
COPY scripts/auth05/ ./scripts/auth05/
# AUTH-08: durable Account lifecycle is an operator-only command, not HTTP.
# AUTH-09 local operator; not an HTTP endpoint.
COPY scripts/auth09/migrate_ownership.py ./scripts/auth09/migrate_ownership.py
RUN python -c "from pathlib import Path; assert Path('scripts/auth09/migrate_ownership.py').is_file(); from apps.api.accounts.ownership_migration import migrate_legacy_run; print('auth09 operator OK')"
# AUTH-10 explicit migration and interactive service-key operations.
COPY scripts/auth12/migrate.py ./scripts/auth12/migrate.py
COPY scripts/auth12/manage_budget.py ./scripts/auth12/manage_budget.py
COPY scripts/auth13/migrate.py ./scripts/auth13/migrate.py
COPY scripts/auth13/manage_workers.py ./scripts/auth13/manage_workers.py
COPY scripts/auth14/benchmark.py ./scripts/auth14/benchmark.py
COPY scripts/auth14/profile.py ./scripts/auth14/profile.py
COPY scripts/auth15/migrate.py ./scripts/auth15/migrate.py
COPY scripts/auth16/migrate.py scripts/auth16/cleanup.py ./scripts/auth16/
COPY scripts/personal_demo/migrate.py scripts/personal_demo/manage.py ./scripts/personal_demo/
COPY scripts/demo_admin/migrate.py scripts/demo_admin/manage.py ./scripts/demo_admin/
RUN python -c "from apps.api.authentication.personal_demo import metadata; from apps.api.authentication.personal_demo_migrations import check_schema; print('personal demo imports OK')"
COPY scripts/auth18/migrate.py scripts/auth18/provision_cycle.py scripts/auth18/reconcile.py scripts/auth18/worker.py ./scripts/auth18/
RUN python -c "from apps.api.billing.subscriptions import SubscriptionService; from apps.api.billing.subscription_migrations import check_schema; print('auth18 imports OK')"
# AUTH-19: explicit migration; OIDC/email entry disabled by default.
COPY scripts/auth19/migrate.py ./scripts/auth19/
RUN python -c "from apps.api.authentication.oidc import OidcService; from apps.api.authentication.email_challenges import EmailChallengeService, email_configured; from apps.api.authentication.auth19_migrations import check_schema; assert email_configured() is False; print('auth19 imports OK; entry disabled by default')"
# AUTH-21: wallet/credit lots migration + trusted operator CLI; no HTTP surface.
COPY scripts/auth21/migrate.py scripts/auth21/manage_wallet.py ./scripts/auth21/
RUN python -c "from apps.api.billing.wallet import WalletService; from apps.api.billing.wallet_migrations import check_schema; print('auth21 imports OK; wallet off until provisioned')"
# AUTH-22: top-up checkout/credit migration + trusted operator CLI; catalog off by default.
COPY scripts/auth22/migrate.py scripts/auth22/manage_topups.py ./scripts/auth22/
RUN python -c "from apps.api.billing.topups import TopupService; from apps.api.billing.topup_migrations import check_schema; print('auth22 imports OK; topup off until catalog provisioned')"
# AUTH-23: refund/dispute migration + trusted operator CLI; refunds off until credited orders exist.
COPY scripts/auth23/migrate.py scripts/auth23/manage_refunds.py ./scripts/auth23/
RUN python -c "from apps.api.billing.refunds import RefundService; from apps.api.billing.refund_migrations import check_schema; print('auth23 imports OK; refunds off until credited orders exist')"
# AUTH-20: explicit migration + ops CLI; audit outbox sweeper in-process.
COPY scripts/auth20/migrate.py scripts/auth20/reconcile.py ./scripts/auth20/
COPY scripts/auth25/reconcile.py ./scripts/auth25/
RUN python -c "from apps.api.authentication.ops_service import AuthOpsService; from apps.api.authentication.ops_sweeper import interval_seconds; from apps.api.authentication.lockdown import engaged; from apps.api.authentication.auth20_migrations import check_schema; assert engaged() is False; print('auth20 imports OK; lockdown off by default')"
COPY scripts/auth17/migrate.py scripts/auth17/manage_seats.py ./scripts/auth17/
RUN python -c "from apps.api.accounts.team import TeamService; from apps.api.accounts.team_migrations import check_schema; print('auth17 imports OK')"
RUN python -c "from apps.api.authentication.demo_cleanup import DemoCleanup; from apps.api.authentication.demo_lifecycle_migrations import check_schema; print('auth16 imports OK')"
RUN python -c "from apps.api.authentication.demo import DemoService, CampaignPolicy; from apps.api.authentication.demo_migrations import check_schema; print('auth15 imports OK')"
RUN python -c "from apps.api.billing.compute_units import quote_work; from apps.api.billing.compute_profile import Profile; from apps.api.billing.compute_benchmark import calibrate; print('auth14 calibration imports OK')"
RUN python -c "from apps.api.workers.authority import WorkerAuthority; from apps.api.workers.process import run_bounded; from apps.api.workers.migrations import check_schema; print('auth13 worker/operator imports OK')"
RUN python -c "from apps.api.billing.coordinator import ReservationCoordinator; from apps.api.billing.migrations import check_schema; from apps.api.billing.policy import BudgetPolicy; print('auth12 coordinator/operator imports OK')"
COPY scripts/auth10/migrate.py ./scripts/auth10/migrate.py
COPY scripts/auth10/manage_keys.py ./scripts/auth10/manage_keys.py
RUN python -c "from pathlib import Path; from apps.api.authentication.api_keys import APIKeyService; from apps.api.authentication.api_key_migrations import check_schema; assert Path('scripts/auth10/migrate.py').is_file(); assert Path('scripts/auth10/manage_keys.py').is_file(); print('auth10 operator imports OK')"
COPY scripts/auth08/manage_account.py ./scripts/auth08/manage_account.py
RUN python -c "from pathlib import Path; assert Path('scripts/auth08/manage_account.py').is_file(); from apps.api.accounts.lifecycle import AccountLifecycle; print('auth08 operator command OK')"

# Fail-closed гвард (философия DEPLOY-1): без операторской тройки образ
# не собирается, а не молча возвращает к docker cp в runtime.
RUN python -c "import pathlib; \
               base = pathlib.Path('scripts/auth05'); \
               required = ['migrate.py', 'bootstrap.py', 'verify_postgres.py']; \
               missing = [name for name in required if not (base / name).is_file()]; \
               assert not missing, 'missing auth05 operator scripts: ' + repr(missing); \
               print('auth05 operator scripts OK:', ', '.join(required))"

RUN touch apps/__init__.py

# DEPLOY-1: гвард §12 п.2 -- реестр обязан читаться НА ЭТАПЕ СБОРКИ, а не
# в runtime (та же философия, что проверка rules/modeling.yaml ниже):
# импорт app.core.pipeline_graph выполняет fail-closed загрузку JSON и
# структурные проверки реестра; без shared/ сборка здесь упадёт с явной
# ошибкой вместо тихого мёртвого контейнера в проде.
RUN python -c "from app.core.pipeline_graph import EDA_STAGE_IDS; \
               print('pipeline graph OK, EDA nodes from shared JSON:', len(EDA_STAGE_IDS))"

# Защита от регрессии: если на этапе сборки catalog/spec-файлы
# отсутствуют или битые -- образ не должен собраться (раньше баг
# всплывал только в runtime через 500-ю ошибку). Проверяем, что
# ModelingSpec.from_yaml() парсится без исключений.
#
# Phase 6-P0: добавлена проверка импортов model_impls (ETS/Theta/ARIMA).
# Tasks 124/125: Prophet и StatsForecast TBATS также проверяются на этапе
# сборки. Иначе lazy dependency probe молча уменьшит production registry,
# и модель исчезнет из фильтра доступных только после запуска контейнера.
RUN python -c "from src.catalog.modeling_spec_loader import ModelingSpec; \
               spec = ModelingSpec.from_yaml('rules/modeling.yaml'); \
               print('modeling.yaml OK, models:', spec.total_model_count())" \
    && python -c "import statsmodels; from statsmodels.tsa.holtwinters import ExponentialSmoothing; \
                  from statsmodels.tsa.arima.model import ARIMA; \
                  from statsmodels.tsa.forecasting.theta import ThetaModel; \
                  print('statsmodels OK:', statsmodels.__version__)" \
    && python -c "from apps.api.model_impls import run_ets_backtest, run_ets_damped_backtest, \
                  run_theta_backtest, run_arima_backtest, run_auto_arima_backtest; \
                  print('model_impls OK: 5 implementations importable')" \
    && python -c "import pandas as pd; from apps.api.model_impls.prophet import _prophet_fit_predict; \
                  dates = [value.isoformat() for value in pd.date_range('2020-01-01', periods=14, freq='MS')]; \
                  forecast, _, _ = _prophet_fit_predict([float(value) for value in range(1, 13)], 2, dates[:12], dates[12:]); \
                  assert len(forecast) == 2; print('Prophet executable OK')" \
    && python -c "from apps.api.model_impls.tbats import _tbats_fit_predict; \
                  forecast, _, _ = _tbats_fit_predict([float(value) for value in range(1, 13)], 2, 4, use_boxcox=False); \
                  assert len(forecast) == 2; print('StatsForecast TBATS executable OK')" \
    && python -c "from apps.api.model_impls.random_forest import _rf_fit_predict; \
                  payload = _rf_fit_predict([float(value) for value in range(1, 21)], 2, params={'n_estimators': 20, 'n_lags': 2}, random_state=42); \
                  assert len(payload['forecast']) == 2; print('Random Forest executable OK')" \
    && python -c "from apps.api.model_impls.xgboost import _xgb_fit_predict; \
                  payload = _xgb_fit_predict([float(value) for value in range(1, 21)], 2, params={'n_estimators': 15, 'n_lags': 2}, random_state=42); \
                  assert len(payload['forecast']) == 2; print('XGBoost executable OK')" \
    && python -c "from apps.api.model_impls.lightgbm import _lgb_fit_predict; \
                  payload = _lgb_fit_predict([float(value) for value in range(1, 21)], 2, params={'n_estimators': 15, 'n_lags': 2}, random_state=42); \
                  assert len(payload['forecast']) == 2; print('LightGBM executable OK')" \
    && python -c "from apps.api.model_impls.catboost import _cb_fit_predict; \
                  payload = _cb_fit_predict([float(value) for value in range(1, 21)], 2, params={'iterations': 15, 'n_lags': 2}, random_state=42); \
                  assert len(payload['forecast']) == 2; print('CatBoost executable OK')" \
    && python -c "from apps.api.model_impls.var import _var_fit_predict; \
                  payload = _var_fit_predict([float(value) for value in range(1, 31)], 2, related_series={'related': [float(value) ** 2 for value in range(1, 31)]}, params={'maxlags': 2, 'ic': None}); \
                  assert payload['forecast'].shape == (2, 2); print('VAR executable OK')" \
    && python -c "import math; from apps.api.model_impls.vecm import _vecm_fit_predict; \
                  value = [float(value) + math.sin(value) for value in range(1, 41)]; \
                  payload = _vecm_fit_predict(value, 2, related_series={'related': value[:-1] + [value[-1]]}, params={'coint_rank': 1, 'k_ar_diff': 1}); \
                  assert payload['forecast'].shape == (2, 2); print('VECM executable OK')" \
    && python -c "import numpy as np; from apps.api.model_impls.garch import _garch_fit_predict; \
                  rng = np.random.default_rng(7); omega, alpha, beta = 1e-6, 0.1, 0.85; \
                  s2 = omega / (1 - alpha - beta); returns = []; \
                  exec('for _ in range(150):\n    eps = rng.standard_normal() * np.sqrt(s2)\n    returns.append(float(eps))\n    s2 = omega + alpha * eps**2 + beta * s2'); \
                  payload = _garch_fit_predict(returns, 2, random_state=42); \
                  assert payload['variance_forecast'].shape == (2,) and (payload['variance_forecast'] > 0).all(); \
                  print('GARCH executable OK')" \
    && python -c "import numpy as np; from apps.api.model_impls.egarch import _egarch_fit_predict; \
                  rng = np.random.default_rng(9); omega, alpha, gamma, beta = -0.05, 0.12, -0.15, 0.90; \
                  import math; nc = math.sqrt(2 / math.pi); ln_s2 = omega / (1 - beta); s2 = math.exp(ln_s2); returns = []; \
                  exec('for _ in range(200):\n    eps = rng.standard_normal() * math.sqrt(s2)\n    returns.append(float(eps))\n    e = eps / math.sqrt(s2)\n    ln_s2 = omega + alpha * (abs(e) - nc) + gamma * e + beta * ln_s2\n    s2 = math.exp(ln_s2)'); \
                  payload = _egarch_fit_predict(returns, 2, random_state=42); \
                  assert payload['variance_forecast'].shape == (2,) and (payload['variance_forecast'] > 0).all(); \
                  assert payload['asymmetry']['order'] == 1 and 'gamma[1]' in payload['asymmetry']['gamma_params']; \
                  print('EGARCH executable OK')" \
    && python -c "from apps.api.model_impls.lstm import _lstm_fit_predict; \
                  payload = _lstm_fit_predict([float(value) for value in range(1, 39)], 2, \
                  params={'cell_type': 'GRU', 'input_size': 8, 'hidden_size': 16}, random_state=42); \
                  assert len(payload['forecast']) == 2 and payload['params']['cell_type'] == 'GRU'; \
                  print('LSTM/GRU executable OK')" \
    && python -c "from apps.api.model_impls.nbeats import _nbeats_fit_predict; \
                  payload = _nbeats_fit_predict([float(value) for value in range(1, 39)], 2, \
                  params={'stack_config': 'interpretable', 'input_size': 8, 'hidden_size': 16}, random_state=42); \
                  assert len(payload['forecast']) == 2 and payload['params']['stack_config'] == 'interpretable'; \
                  print('N-BEATS executable OK')" \
    && python -c "from apps.api.model_impls.nhits import _nhits_fit_predict; \
                  payload = _nhits_fit_predict([float(value) for value in range(1, 39)], 2, \
                  params={'interpolation_config': 'light', 'input_size': 8, 'hidden_size': 16}, random_state=42); \
                  assert len(payload['forecast']) == 2 and payload['params']['interpolation_config'] == 'light'; \
                  print('N-HiTS executable OK')" \
    && python -c "from apps.api.model_impls.tft import _tft_fit_predict; \
                  payload = _tft_fit_predict([float(value) for value in range(1, 39)], 2, \
                  params={'n_head': 2, 'input_size': 8, 'hidden_size': 16}, random_state=42); \
                  assert len(payload['forecast']) == 2 and payload['intervals']['method'] == 'neural_quantile_outputs'; \
                  print('TFT executable OK')" \
    && python -c "from apps.api.model_impls.deepar import _deepar_fit_predict; \
                  related = {f'related_{i}': [float(value) + 10.0 * (i + 1) for value in range(1, 39)] for i in range(4)}; \
                  payload = _deepar_fit_predict([float(value) for value in range(1, 39)], 2, \
                  related_series=related, params={'lstm_hidden_size': 8, 'input_size': 8}, random_state=42); \
                  assert len(payload['forecast']) == 2 and payload['intervals']['method'] == 'neural_quantile_outputs'; \
                  assert payload['n_series'] == 5 and payload['panel_ids'][0] == 'series_0'; \
                  print('DeepAR executable OK')" \
    && python -c "import psycopg; from apps.api.main import app; \
                  routes = {getattr(r, 'path', '') for r in app.routes}; \
                  assert '/health' in routes and '/health/ops' in routes; \
                  print('psycopg + full API startup OK (AUDIT-6C):', psycopg.__version__)"

# DOCLOG-PDF-FONT-DEPLOY-1: allowlist-шрифт PDF/PNG-рендера обязан
# существовать ВРЕМЕНЕМ СБОРКИ (fail-closed, философия DEPLOY-1: если
# зависимость среды отсутствует -- образ не собирается, а не молча
# выдаёт аналитику «Ошибка (failed)» в runtime). _resolve_font() читает
# только ФС (os.path.isfile) и не требует reportlab -- проверка легка.
RUN python -c "from apps.api.document_renditions import _resolve_font; \
               path, name = _resolve_font(); \
               assert path.endswith('.ttf'); \
               print('font allowlist OK (DOCLOG-PDF-FONT-DEPLOY-1):', name, '->', path)"

# DOCLOG-PDF-RENDER-DEPLOY-2: executable-guard PDF-конвейера
# (расширение font-guard'а выше). Font-guard проверял только НАЛИЧИЕ
# файла шрифта; здесь образ обязан ДОКАЗАТЬ способность собрать
# настоящий PDF: ленивый импорт reportlab, регистрация allowlist TTF и
# сам рендер исполняются временем сборки на минимальном снимке.
# Без рабочего PDF-рендера образ НЕ собирается (fail-closed,
# философия DEPLOY-1): «собрался, но не умеет PDF» больше невозможно,
# как и stale-сценарий «образ старый, а контейнер живой» -- пересборка
# с этим слоем гарантирует зелёный PDF или явную ошибку сборки.
RUN python -c "from apps.api.report_snapshot import ReportSnapshot; \
               from apps.api.document_renditions import render_snapshot_pdf; \
               data = render_snapshot_pdf(ReportSnapshot(snapshot_id='build-guard', research_run_id='build-guard')); \
               assert data[:5] == b'%PDF-' and len(data) > 500, 'PDF render produced invalid output'; \
               print('pdf render executable OK (DOCLOG-PDF-RENDER-DEPLOY-2):', len(data), 'bytes')"

# PGV-13-IMAGE-ASSETS: Python print readers load these JSON twins at runtime.
# Validate data before the revision stamp; no request-time fallback is allowed.
COPY config/print_schema.json config/visual_registry.json ./config/
COPY config/preprocessing_print_scenes.json ./config/
COPY config/eda_print_scenes.json ./config/
COPY config/modeling_print_scenes.json ./config/
COPY config/forecast_print_scenes.json ./config/
RUN python -c "from apps.api.eda_scenes import CATALOG; assert len(CATALOG['scenes']) == 43; print('EDA scene runtime catalog OK')"
RUN python -c "from apps.api.preprocessing_scenes import CATALOG; assert len(CATALOG['scenes']) == 46; print('Preprocessing scene runtime catalog OK')"
RUN python -c "from apps.api.print_schema import load_print_schema, load_visual_registry, profile_pixel_consistency; \
               schema = load_print_schema(); registry = load_visual_registry(); \
               assert schema['schema_version'] == 'pgv.print_schema/1'; \
               assert registry['schema_version'] == 'pgv.visual_registry/1'; \
               assert {p['id'] for p in schema['profiles']} == {'figure-landscape', 'a4-landscape', 'a4-portrait'}; \
               assert all(profile_pixel_consistency(p) for p in schema['profiles']); \
               print('PGV print schema + visual registry runtime assets OK')"
COPY apps/api/access_runtime.json /usr/local/share/cisstat/access-contracts.json
ARG CISSTAT_SOURCE_REVISION=unverified
ARG CISSTAT_SOURCE_TREE=unverified
LABEL org.opencontainers.image.revision=$CISSTAT_SOURCE_REVISION \
      io.cisstat.source-tree=$CISSTAT_SOURCE_TREE
RUN mkdir -p /usr/local/share/cisstat \
    && printf '{"revision":"%s","tree":"%s"}\n' "$CISSTAT_SOURCE_REVISION" "$CISSTAT_SOURCE_TREE" > /usr/local/share/cisstat/build.json

ENV PYTHONUNBUFFERED=1
EXPOSE 8000

# Render/Railway пробрасывают порт через $PORT -- используем его, если
# задан, иначе 8000 (для локального docker run без переменных).
CMD ["sh", "-c", "uvicorn apps.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
