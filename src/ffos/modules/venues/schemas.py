from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from ffos.core.crud import ReadModel


class VenueCreate(BaseModel):
    name: str
    address: str | None = None
    city: str | None = None


class VenueRead(VenueCreate, ReadModel):
    id: int


class ScreenCreate(BaseModel):
    venue_id: int
    name: str
    capacity: int = Field(gt=0)
    accessible: bool = True
    formats: str = "DCP"


class ScreenRead(ScreenCreate, ReadModel):
    id: int


class AvailabilityCreate(BaseModel):
    screen_id: int
    starts_at: datetime
    ends_at: datetime

    @model_validator(mode="after")
    def check_order(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be after starts_at")
        return self


class AvailabilityRead(AvailabilityCreate, ReadModel):
    id: int
