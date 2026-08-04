from datetime import time

from pydantic import BaseModel, Field, field_validator


class OpeningHourRead(BaseModel):
    day_of_week: int
    opens_at: str
    closes_at: str
    is_closed: bool


class OpeningHourUpdate(BaseModel):
    day_of_week: int = Field(ge=0, le=6)
    opens_at: str = Field(default="10:00", pattern=r"^\d{2}:\d{2}$")
    closes_at: str = Field(default="22:00", pattern=r"^\d{2}:\d{2}$")
    is_closed: bool = False

    @field_validator("opens_at", "closes_at")
    @classmethod
    def validate_time(cls, value: str) -> str:
        try:
            time.fromisoformat(value)
        except ValueError:
            raise ValueError("Time must use a valid HH:MM value") from None
        return value


class RestaurantStatusRead(BaseModel):
    is_open: bool
    message: str
    estimated_delivery_minutes: int
    next_opening_time: str | None = None


class TemporaryClosureUpdate(BaseModel):
    temporary_closed: bool
    temporary_closed_message: str | None = Field(default=None, max_length=500)
