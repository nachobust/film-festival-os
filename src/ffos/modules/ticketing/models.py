from datetime import datetime
from enum import StrEnum

from sqlalchemy import ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from ffos.core.db import Base, IdMixin


class TicketCategory(StrEnum):
    FULL = "full"
    REDUCED = "reduced"
    PRESS = "press"
    INDUSTRY = "industry"
    GUEST = "guest"


class Ticket(IdMixin, Base):
    __tablename__ = "tickets"

    screening_id: Mapped[int] = mapped_column(
        ForeignKey("screenings.id", ondelete="CASCADE"), index=True
    )
    category: Mapped[TicketCategory] = mapped_column(default=TicketCategory.FULL)
    price_cents: Mapped[int] = mapped_column(default=0)
    sold_at: Mapped[datetime] = mapped_column(server_default=func.now())
    simulated: Mapped[bool] = mapped_column(default=False)
    accreditation_id: Mapped[int | None] = mapped_column(ForeignKey("accreditations.id"))
