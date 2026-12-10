from datetime import datetime
from enum import StrEnum

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from ffos.core.db import Base, IdMixin


class ScreeningStatus(StrEnum):
    PLANNED = "planned"  # proposed (e.g. by the scheduler), can be replaced freely
    CONFIRMED = "confirmed"  # locked: the scheduler must schedule around it
    CANCELLED = "cancelled"


class Screening(IdMixin, Base):
    __tablename__ = "screenings"

    film_id: Mapped[int] = mapped_column(ForeignKey("films.id", ondelete="CASCADE"), index=True)
    screen_id: Mapped[int] = mapped_column(
        ForeignKey("screens.id", ondelete="CASCADE"), index=True
    )
    starts_at: Mapped[datetime] = mapped_column(index=True)
    ends_at: Mapped[datetime]
    extra_min: Mapped[int] = mapped_column(default=0)  # intro / Q&A
    status: Mapped[ScreeningStatus] = mapped_column(default=ScreeningStatus.PLANNED)
    is_premiere: Mapped[bool] = mapped_column(default=False)
