from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import RegistrationStatus
from app.utils.datetime import utc_now
from app.utils.validators import normalize_name


class EventCreate(BaseModel):
    name: str = Field(min_length=3)
    total_seats: int = Field(gt=0)
    event_date: datetime

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return normalize_name(value, min_length=3, field_name="Event name")

    @field_validator("event_date")
    @classmethod
    def validate_event_date(cls, value: datetime) -> datetime:
        if value <= utc_now():
            raise ValueError("Event date must be a future datetime")
        return value


class EventCreateResponse(BaseModel):
    id: int
    message: str = "Event created successfully"


class EventSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    total_seats: int
    event_date: datetime
    created_at: datetime


class RegistrationCreate(BaseModel):
    user_name: str = Field(min_length=2)
    event_id: int = Field(gt=0)

    @field_validator("user_name")
    @classmethod
    def validate_user_name(cls, value: str) -> str:
        return normalize_name(value, min_length=2, field_name="User name")


class RegistrationCreateResponse(BaseModel):
    message: str = "Registration successful"
    id: int | None = None


class EventOption(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    total_seats: int
    event_date: datetime


class EventStats(EventOption):
    active_registrations: int
    available_seats: int


class EventListItem(BaseModel):
    id: int
    name: str
    event_date: datetime
    total_seats: int
    available_seats: int
    total_registrations: int


class RegistrationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_name: str
    event_id: int
    registered_at: datetime
    status: RegistrationStatus


class RegistrationCancelResponse(BaseModel):
    message: str = "Registration cancelled"
