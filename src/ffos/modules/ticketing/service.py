from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ffos.modules.ticketing.models import Ticket


def sold_by_screening(session: Session) -> dict[int, int]:
    rows = session.execute(
        select(Ticket.screening_id, func.count(Ticket.id)).group_by(Ticket.screening_id)
    )
    return {screening_id: n for screening_id, n in rows}


def sold_for(session: Session, screening_id: int) -> int:
    return session.scalar(
        select(func.count(Ticket.id)).where(Ticket.screening_id == screening_id)
    ) or 0
