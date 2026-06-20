from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError

from app.dependencies import get_event_service
from app.routes.shared import templates
from app.schemas import EventCreate, EventCreateResponse, EventListItem
from app.services import EventAlreadyExistsError, EventNotFoundError, EventService


router = APIRouter(tags=["events"])


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request, service: EventService = Depends(get_event_service)) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "events": service.list_events_with_stats(),
            "success_message": request.query_params.get("success"),
        },
    )


@router.get("/events", response_model=list[EventListItem])
def list_events(
    upcoming: bool = Query(default=False),
    sort: str | None = Query(default=None),
    service: EventService = Depends(get_event_service),
) -> list[EventListItem]:
    if sort not in (None, "date"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported sort value")

    events = service.list_events_with_stats(upcoming=upcoming, sort=sort)
    return [
        EventListItem(
            id=event.id,
            name=event.name,
            event_date=event.event_date,
            total_seats=event.total_seats,
            available_seats=event.available_seats,
            total_registrations=event.active_registrations,
        )
        for event in events
    ]


@router.get("/events/create", response_class=HTMLResponse)
def create_event_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="create_event.html",
        context={"form_data": {}, "errors": []},
    )


@router.post("/events", response_model=EventCreateResponse, status_code=status.HTTP_201_CREATED)
def create_event(payload: EventCreate, service: EventService = Depends(get_event_service)) -> EventCreateResponse:
    try:
        event = service.create_event(payload)
    except EventAlreadyExistsError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    return EventCreateResponse(id=event.id)


@router.post("/events/create", response_class=HTMLResponse)
def create_event_from_form(
    request: Request,
    name: str = Form(...),
    total_seats: int = Form(...),
    event_date: str = Form(...),
    service: EventService = Depends(get_event_service),
) -> HTMLResponse:
    try:
        payload = EventCreate(name=name, total_seats=total_seats, event_date=event_date)
        service.create_event(payload)
    except ValidationError as exc:
        return templates.TemplateResponse(
            request=request,
            name="create_event.html",
            context={
                "errors": [error["msg"] for error in exc.errors()],
                "form_data": {
                    "name": name,
                    "total_seats": total_seats,
                    "event_date": event_date,
                },
            },
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )
    except EventAlreadyExistsError as exc:
        return templates.TemplateResponse(
            request=request,
            name="create_event.html",
            context={
                "errors": [str(exc)],
                "form_data": {
                    "name": name,
                    "total_seats": total_seats,
                    "event_date": event_date,
                },
            },
            status_code=status.HTTP_409_CONFLICT,
        )

    return RedirectResponse(url="/?success=Event created successfully", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/events/{event_id}/registrations", response_class=HTMLResponse)
def registrations_page(
    request: Request,
    event_id: int,
    event_service: EventService = Depends(get_event_service),
) -> HTMLResponse:
    try:
        event = event_service.get_event(event_id)
        registrations = event_service.list_registrations_for_event(event_id)
    except EventNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return templates.TemplateResponse(
        request=request,
        name="registrations.html",
        context={
            "event": event,
            "registrations": registrations,
            "success_message": request.query_params.get("success"),
        },
    )

