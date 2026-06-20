from fastapi import Depends
from sqlalchemy.orm import Session

from app.database import get_db_session
from app.services import EventService, RegistrationService


def get_event_service(session: Session = Depends(get_db_session)) -> EventService:
    return EventService(session)


def get_registration_service(session: Session = Depends(get_db_session)) -> RegistrationService:
    return RegistrationService(session)
