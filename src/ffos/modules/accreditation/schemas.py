from datetime import datetime

from pydantic import BaseModel, model_validator

from ffos.core.crud import ReadModel
from ffos.modules.accreditation.models import (
    AccreditationCategory,
    AccreditationStatus,
    MeetingStatus,
)


class AccreditationCreate(BaseModel):
    full_name: str
    email: str
    organisation: str | None = None
    country: str | None = None
    category: AccreditationCategory
    status: AccreditationStatus = AccreditationStatus.PENDING
    badge_code: str | None = None


class AccreditationRead(AccreditationCreate, ReadModel):
    id: int
    created_at: datetime


class MeetingCreate(BaseModel):
    requester_id: int
    invitee_id: int
    starts_at: datetime
    ends_at: datetime
    location: str | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def check(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be after starts_at")
        if self.requester_id == self.invitee_id:
            raise ValueError("a meeting needs two different people")
        return self


class MeetingRead(MeetingCreate, ReadModel):
    id: int
    status: MeetingStatus


class MeetingStatusIn(BaseModel):
    status: MeetingStatus
