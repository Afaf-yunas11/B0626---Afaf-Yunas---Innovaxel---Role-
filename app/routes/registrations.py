from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError

from app.dependencies import get_event_service, get_registration_service
from app.routes.shared import templates
from app.schemas import RegistrationCancelResponse, RegistrationCreate, RegistrationCreateResponse
from app.services import (
    DuplicateRegistrationError,
    EventFullError,
    EventNotFoundError,
    EventService,
    RegistrationNotFoundError,
    RegistrationService,
)


router = APIRouter(tags=["registrations"])


@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request, service: EventService = Depends(get_event_service)) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={
            "events": service.list_event_options(),
            "form_data": {},
            "errors": [],
        },
    )


@router.post("/registrations", response_model=RegistrationCreateResponse, status_code=status.HTTP_201_CREATED)
def create_registration(
    payload: RegistrationCreate,
    service: RegistrationService = Depends(get_registration_service),
) -> RegistrationCreateResponse:
    try:
        registration = service.create_registration(payload)
    except EventNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except DuplicateRegistrationError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except EventFullError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    return RegistrationCreateResponse(message="Registration successful", id=registration.id)


@router.post("/registrations/{registration_id}/cancel", response_model=RegistrationCancelResponse)
def cancel_registration(
    registration_id: int,
    service: RegistrationService = Depends(get_registration_service),
) -> RegistrationCancelResponse:
    try:
        service.cancel_registration(registration_id)
    except RegistrationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return RegistrationCancelResponse()


@router.post("/register", response_class=HTMLResponse)
def create_registration_from_form(
    request: Request,
    user_name: str = Form(...),
    event_id: int = Form(...),
    event_service: EventService = Depends(get_event_service),
    registration_service: RegistrationService = Depends(get_registration_service),
) -> HTMLResponse:
    try:
        payload = RegistrationCreate(user_name=user_name, event_id=event_id)
        registration_service.create_registration(payload)
    except ValidationError as exc:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={
                "events": event_service.list_event_options(),
                "errors": [error["msg"] for error in exc.errors()],
                "form_data": {"user_name": user_name, "event_id": event_id},
            },
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )
    except (EventNotFoundError, DuplicateRegistrationError, EventFullError) as exc:
        status_code = status.HTTP_404_NOT_FOUND if isinstance(exc, EventNotFoundError) else status.HTTP_409_CONFLICT
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={
                "events": event_service.list_event_options(),
                "errors": [str(exc)],
                "form_data": {"user_name": user_name, "event_id": event_id},
            },
            status_code=status_code,
        )

    return RedirectResponse(url="/?success=Registration successful", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/events/{event_id}/registrations/{registration_id}/cancel", response_class=HTMLResponse)
def cancel_registration_from_page(
    event_id: int,
    registration_id: int,
    service: RegistrationService = Depends(get_registration_service),
) -> HTMLResponse:
    try:
        service.cancel_registration(registration_id)
    except RegistrationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return RedirectResponse(
        url=f"/events/{event_id}/registrations?success=Registration cancelled",
        status_code=status.HTTP_303_SEE_OTHER,
    )
