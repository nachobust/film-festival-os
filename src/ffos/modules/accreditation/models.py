from datetime import datetime
from enum import StrEnum

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ffos.core.db import Base, IdMixin, TimestampMixin


class AccreditationCategory(StrEnum):
    PRESS = "press"
    INDUSTRY = "industry"
    FILMMAKER = "filmmaker"
    JURY = "jury"
    GUEST = "guest"
    STAFF = "staff"


class AccreditationStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class MeetingStatus(StrEnum):
    REQUESTED = "requested"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    CANCELLED = "cancelled"


class Accreditation(IdMixin, TimestampMixin, Base):
    __tablename__ = "accreditations"

    full_name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(254), index=True)
    organisation: Mapped[str | None] = mapped_column(String(200))
    country: Mapped[str | None] = mapped_column(String(80))
    category: Mapped[AccreditationCategory]
    status: Mapped[AccreditationStatus] = mapped_column(default=AccreditationStatus.PENDING)
    badge_code: Mapped[str | None] = mapped_column(String(40), unique=True)


class Meeting(IdMixin, Base):
    """An industry meeting between two accredited people."""

    __tablename__ = "meetings"

    requester_id: Mapped[int] = mapped_column(ForeignKey("accreditations.id"), index=True)
    invitee_id: Mapped[int] = mapped_column(ForeignKey("accreditations.id"), index=True)
    starts_at: Mapped[datetime]
    ends_at: Mapped[datetime]
    location: Mapped[str | None] = mapped_column(String(160))
    status: Mapped[MeetingStatus] = mapped_column(default=MeetingStatus.REQUESTED)
    notes: Mapped[str | None] = mapped_column(Text)
