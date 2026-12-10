from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from ffos.core.db import Base, IdMixin


class Venue(IdMixin, Base):
    __tablename__ = "venues"

    name: Mapped[str] = mapped_column(String(160))
    address: Mapped[str | None] = mapped_column(String(300))
    city: Mapped[str | None] = mapped_column(String(120))


class Screen(IdMixin, Base):
    """A single auditorium inside a venue."""

    __tablename__ = "screens"

    venue_id: Mapped[int] = mapped_column(ForeignKey("venues.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    capacity: Mapped[int]
    accessible: Mapped[bool] = mapped_column(default=True)
    formats: Mapped[str] = mapped_column(String(120), default="DCP")  # comma-separated


class ScreenAvailability(IdMixin, Base):
    """A window during which the festival can use a screen. Times are festival-local."""

    __tablename__ = "screen_availability"

    screen_id: Mapped[int] = mapped_column(
        ForeignKey("screens.id", ondelete="CASCADE"), index=True
    )
    starts_at: Mapped[datetime]
    ends_at: Mapped[datetime]
