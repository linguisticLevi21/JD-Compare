from fastapi import APIRouter, HTTPException, Query

from app.schemas.api import ErrorResponse
from app.schemas.applications import (
    ApplicationCreateRequest,
    ApplicationDeleteResponse,
    ApplicationListResponse,
    ApplicationRecord,
    ApplicationUpdateRequest,
    DeadlinesListResponse,
)
from app.services.tracker import (
    ApplicationNotFoundError,
    add_application,
    delete_application,
    list_applications,
    list_upcoming_deadlines,
    update_application,
)

router = APIRouter(prefix="/applications", tags=["Applications Tracker"])


@router.post(
    "",
    response_model=ApplicationRecord,
    status_code=201,
    responses={400: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def create_application_endpoint(
    request: ApplicationCreateRequest,
) -> ApplicationRecord:
    """Save a new application into the tracker."""
    try:
        record = add_application(
            company=request.company,
            role=request.role,
            jd_text=request.jd_text,
            match_score=request.match_score,
            scam_risk=request.scam_risk,
            deadline=request.deadline,
            status=request.status,
            notes=request.notes,
            source_url=request.source_url,
        )
        return ApplicationRecord.model_validate(record)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "",
    response_model=ApplicationListResponse,
    responses={400: {"model": ErrorResponse}},
)
def list_applications_endpoint(
    status: str | None = Query(default=None),
    company: str | None = Query(default=None),
) -> ApplicationListResponse:
    """List tracked applications filtered optionally by status or company."""
    try:
        items = list_applications(status=status, company=company)
        return ApplicationListResponse(
            applications=[ApplicationRecord.model_validate(item) for item in items]
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/deadlines",
    response_model=DeadlinesListResponse,
    responses={400: {"model": ErrorResponse}},
)
def list_deadlines_endpoint(
    days: int = Query(default=7, ge=0),
    include_overdue: bool = Query(default=True),
) -> DeadlinesListResponse:
    """List upcoming (and optionally overdue) application deadlines."""
    try:
        items = list_upcoming_deadlines(days=days, include_overdue=include_overdue)
        return DeadlinesListResponse(deadlines=items)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch(
    "/{application_id}",
    response_model=ApplicationRecord,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
)
def update_application_endpoint(
    application_id: str,
    request: ApplicationUpdateRequest,
) -> ApplicationRecord:
    """Update an application's status (recording history) or metadata."""
    try:
        updated = update_application(
            application_id,
            request.model_dump(exclude_unset=True),
        )
        return ApplicationRecord.model_validate(updated)
    except ApplicationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete(
    "/{application_id}",
    response_model=ApplicationDeleteResponse,
    responses={404: {"model": ErrorResponse}},
)
def delete_application_endpoint(application_id: str) -> ApplicationDeleteResponse:
    """Delete a tracked application and its status history."""
    try:
        deleted_id = delete_application(application_id)
        return ApplicationDeleteResponse(success=True, deleted_id=deleted_id)
    except ApplicationNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
