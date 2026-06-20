from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Select, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Event, Registration, RegistrationStatus
from app.schemas import EventCreate, RegistrationCreate
from app.utils.datetime import utc_now


class EventAlreadyExistsError(Exception):
    pass


class EventNotFoundError(Exception):
    pass


class EventFullError(Exception):
    pass


class DuplicateRegistrationError(Exception):
    pass


class RegistrationNotFoundError(Exception):
    pass


@dataclass
class EventStats:
    id: int
    name: str
    total_seats: int
    event_date: datetime
    active_registrations: int
    available_seats: int


class EventService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create_event(self, payload: EventCreate) -> Event:
        event = Event(
            name=payload.name,
            total_seats=payload.total_seats,
            event_date=payload.event_date,
            created_at=utc_now(),
        )
        self.session.add(event)
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise EventAlreadyExistsError("Event name already exists") from exc

        self.session.refresh(event)
        return event

    def list_events(self) -> list[Event]:
        statement: Select[tuple[Event]] = select(Event).order_by(Event.event_date.asc())
        return list(self.session.scalars(statement))

    def list_events_with_stats(self, *, upcoming: bool = False, sort: str | None = None) -> list[EventStats]:
        active_registrations = (
            func.count(Registration.id)
            .filter(Registration.status == RegistrationStatus.ACTIVE)
            .label("active_registrations")
        )
        statement = (
            select(Event, active_registrations)
            .outerjoin(Registration, Registration.event_id == Event.id)
            .group_by(Event.id)
        )
        if upcoming:
            statement = statement.where(Event.event_date > utc_now())
        if sort == "date" or sort is None:
            statement = statement.order_by(Event.event_date.asc())

        results: list[EventStats] = []
        for event, registration_count in self.session.execute(statement).all():
            count = int(registration_count or 0)
            results.append(
                EventStats(
                    id=event.id,
                    name=event.name,
                    total_seats=event.total_seats,
                    event_date=event.event_date,
                    active_registrations=count,
                    available_seats=event.total_seats - count,
                )
            )
        return results

    def list_event_options(self) -> list[Event]:
        statement = select(Event).order_by(Event.event_date.asc(), Event.name.asc())
        return list(self.session.scalars(statement))

    def count_events(self) -> int:
        statement = select(func.count(Event.id))
        return int(self.session.scalar(statement) or 0)

    def get_event(self, event_id: int) -> Event:
        event = self.session.get(Event, event_id)
        if event is None:
            raise EventNotFoundError("Event not found")
        return event

    def list_registrations_for_event(self, event_id: int) -> list[Registration]:
        self.get_event(event_id)
        statement = (
            select(Registration)
            .where(Registration.event_id == event_id, Registration.status == RegistrationStatus.ACTIVE)
            .order_by(Registration.registered_at.asc())
        )
        return list(self.session.scalars(statement))


class RegistrationService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create_registration(self, payload: RegistrationCreate) -> Registration:
        self.session.execute(text("BEGIN IMMEDIATE"))

        event = self.session.get(Event, payload.event_id)
        if event is None:
            self.session.rollback()
            raise EventNotFoundError("Event not found")

        duplicate_statement = select(Registration).where(
            Registration.event_id == payload.event_id,
            Registration.user_name == payload.user_name,
        )
        existing_registration = self.session.scalar(duplicate_statement)
        if existing_registration is not None:
            self.session.rollback()
            raise DuplicateRegistrationError("User already registered for this event")

        active_count_statement = select(func.count(Registration.id)).where(
            Registration.event_id == payload.event_id,
            Registration.status == RegistrationStatus.ACTIVE,
        )
        active_registrations = int(self.session.scalar(active_count_statement) or 0)
        if active_registrations >= event.total_seats:
            self.session.rollback()
            raise EventFullError("Event is full")

        registration = Registration(
            user_name=payload.user_name,
            event_id=payload.event_id,
            registered_at=utc_now(),
            status=RegistrationStatus.ACTIVE,
        )
        self.session.add(registration)

        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise DuplicateRegistrationError("User already registered for this event") from exc

        self.session.refresh(registration)
        return registration

    def cancel_registration(self, registration_id: int) -> Registration:
        registration = self.session.get(Registration, registration_id)
        if registration is None:
            raise RegistrationNotFoundError("Registration not found")

        registration.status = RegistrationStatus.CANCELLED
        self.session.add(registration)
        self.session.commit()
        self.session.refresh(registration)
        return registration
