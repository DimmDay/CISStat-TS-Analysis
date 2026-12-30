"""Named administration of research ceilings and grants; no science payload."""

from uuid import UUID
from fastapi import APIRouter, Depends, Request, Query
from apps.api.authentication.context import resolve_request_context, auth_error
from apps.api.authentication.csrf import auth_cookie
from apps.api.routers.authentication import SafeAuthRoute
from apps.api.routers.demo import _origin
from apps.api.billing.resource_contract import Lookup, Allocation
from apps.api.billing.resource_admin import ResourceAdminService
from apps.api.accounts.admin_diagnostics import AdminDiagnosticsService
from apps.api.accounts.admin_lifecycle import AdminLifecycleService
from apps.api.accounts.admin_lifecycle_contract import (
    LifecyclePayload,
    LifecycleReceipt,
    PersonalAccessReceipt,
    IssueAccessRequest,
    IssueAccessPayload,
    parse_lifecycle,
    LifecycleError,
)
from apps.api.accounts.diagnostics_contract import DiagnosticLookup, DiagnosticsResponse


def named_resource_admin(request: Request):
    ctx = resolve_request_context(request)
    if (
        ctx.auth_method != "auth_session"
        or "platform.resources.manage" not in ctx.platform_permissions
    ):
        auth_error(
            403 if ctx.is_authenticated else 401,
            (
                "admin_role_required"
                if ctx.is_authenticated
                else "authentication_required"
            ),
        )
    return ctx


router = APIRouter(
    route_class=SafeAuthRoute, dependencies=[Depends(named_resource_admin)]
)


def service(request):
    return getattr(
        request.app.state, "auth_resource_admin_service", None
    ) or ResourceAdminService(getattr(request.app.state, "auth_access_store", None))


@router.post("/lookup")
def lookup(request: Request, payload: Lookup):
    return service(request).lookup(
        auth_cookie(request), _origin(request, True), payload
    )


@router.get("/accounts/{account_id}")
def show(request: Request, account_id: UUID, run_id: str | None = Query(default=None,max_length=128)):
    return service(request).show(auth_cookie(request), _origin(request), account_id, run_id)


@router.post("/accounts/{account_id}/allocations")
def allocate(request: Request, account_id: UUID, payload: Allocation):
    return service(request).allocate(
        auth_cookie(request), _origin(request, True), account_id, payload
    )


@router.post("/diagnostics", response_model=DiagnosticsResponse)
def diagnostics(request: Request, payload: DiagnosticLookup):
    reader = AdminDiagnosticsService(
        getattr(request.app.state, "auth_access_store", None)
    )
    return reader.diagnose(auth_cookie(request), _origin(request, True), payload)


@router.post("/lifecycle", response_model=LifecycleReceipt | PersonalAccessReceipt)
def lifecycle_command(request: Request, payload: LifecyclePayload):
    # Reparse original JSON to reject duplicates; FastAPI's decoded body alone
    # would already have collapsed them. SafeAuthRoute bounds/caches the body.
    try:
        command = parse_lifecycle(request._body.decode("utf8"))
    except (LifecycleError, UnicodeError):
        auth_error(422, "invalid_lifecycle_command")
    return AdminLifecycleService(
        getattr(request.app.state, "auth_access_store", None)
    ).execute(auth_cookie(request), _origin(request, True), command)


from apps.api.accounts.personal_access_contract import TransitionPlan


@router.post("/access-preview", response_model=TransitionPlan)
def access_preview(request: Request, payload: IssueAccessPayload):
    try:
        command = parse_lifecycle(request._body.decode("utf8"))
    except (LifecycleError, UnicodeError):
        auth_error(422, "invalid_lifecycle_command")
    return AdminLifecycleService(
        getattr(request.app.state, "auth_access_store", None)
    ).preview(auth_cookie(request), _origin(request, True), command)


from apps.api.accounts.profile_context import ProfileContextService
from apps.api.accounts.profile_context_contract import ProfileContextRequest, ProfileContextResponse


@router.post('/access-context', response_model=ProfileContextResponse)
def access_context(request: Request, payload: ProfileContextRequest):
    return ProfileContextService(
        getattr(request.app.state, 'auth_access_store', None)
    ).read(auth_cookie(request), _origin(request, True), payload)


from apps.api.billing.operation_admin import OperationAdminService
from apps.api.billing.resource_contract import OperationRemoval


@router.get('/accounts/{account_id}/operations/{worker_id}')
def read_operation(request: Request, account_id: UUID, worker_id: UUID):
    return OperationAdminService(getattr(request.app.state,'auth_access_store',None)).read(
        auth_cookie(request),_origin(request),account_id,worker_id)


@router.delete('/accounts/{account_id}/operations/{worker_id}')
def remove_operation(request: Request, account_id: UUID, worker_id: UUID, payload: OperationRemoval):
    import json
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result: raise ValueError('duplicate command field')
            result[key]=value
        return result
    try:
        command=OperationRemoval.model_validate(json.loads(request._body.decode('utf8'),object_pairs_hook=unique))
    except (ValueError,UnicodeError):
        auth_error(422,'invalid_operation_removal')
    return OperationAdminService(getattr(request.app.state,'auth_access_store',None)).remove(
        auth_cookie(request),_origin(request,True),account_id,worker_id,command)


from apps.api.billing.resource_contract import HoldDecision
from apps.api.billing.hold_admin import HoldAdminService


@router.post('/accounts/{account_id}/operations/{worker_id}/hold-decision')
def decide_hold(request: Request, account_id: UUID, worker_id: UUID, payload: HoldDecision):
    import json
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise ValueError('duplicate command field')
            result[key]=value
        return result
    try:command=HoldDecision.model_validate(json.loads(request._body.decode('utf8'),object_pairs_hook=unique))
    except (ValueError,UnicodeError):auth_error(422,'invalid_hold_decision')
    return HoldAdminService(getattr(request.app.state,'auth_access_store',None)).decide(
        auth_cookie(request),_origin(request,True),account_id,worker_id,command)
