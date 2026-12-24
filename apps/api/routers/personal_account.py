"""PA-02 personal account user-read HTTP routes (spec_personal_account.md §12).

Two GET service READ operations over the PA-01 service layer; no new DTOs, no
ADMIN surface, no programmatic API (§12.1). Validation lives in the service so
bad query parameters answer the same uniform 404 invalid_request contract as
PA-01 (never a FastAPI 422 split). The science pointer cookie is read as a raw
opaque hint only — provisioning a session on GET is forbidden (§12.3).
"""

from fastapi import APIRouter, Request

from apps.api.authentication.csrf import auth_cookie
from apps.api.personal_account.contracts import (
    PersonalAccountOverview,
    PersonalAccountRuns,
)
from apps.api.personal_account.readers import PersonalAccountReadService
from apps.api.routers.authentication import SafeAuthRoute, _entry, _session
from apps.api.routers.demo import _origin
from apps.api.session_store import SESSION_COOKIE_NAME

router = APIRouter(route_class=SafeAuthRoute)


def service(request):
    """accounts/billing pattern: app.state override, then the real stores."""
    override = getattr(request.app.state, "personal_account_read_service", None)
    if override is not None:
        return override
    from apps.api.research_runs import get_research_run_store, get_dataset_file_store

    return PersonalAccountReadService(
        getattr(request.app.state, "auth_access_store", None),
        run_store=get_research_run_store(), source_probe=get_dataset_file_store().source_status,
    )


def entry(request):
    _entry(request)
    _session(request)
    return _origin(request)


@router.get("/overview", response_model=PersonalAccountOverview)
def personal_overview(request: Request):
    # Entry denial (401 invalid_credential on API-key headers, 403 csrf_invalid
    # on a foreign Origin) resolves before the service and its stores are even
    # constructed: a store-first order would answer 503 auth_authority_unavailable
    # on hosts without DATABASE_URL instead of the reviewed entry denial.
    origin = entry(request)
    return service(request).overview(auth_cookie(request), origin)


@router.get("/runs", response_model=PersonalAccountRuns)
def personal_runs(
    request: Request,
    status: str | None = None,
    cursor: str | None = None,
    limit: str | None = None,
):
    # Entry denial first (same contract as /overview), then the raw opaque
    # pointer: no session_pointer/get_or_create on a GET.
    origin = entry(request)
    pointer = request.cookies.get(SESSION_COOKIE_NAME) or None
    return service(request).runs(
        auth_cookie(request),
        origin,
        status=status,
        cursor=cursor,
        limit=limit,
        current_session_id=pointer,
    )
