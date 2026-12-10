from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ffos.core.db import get_session
from ffos.modules.catalogue.models import Film, FilmStatus
from ffos.modules.finance.router import budget_summary
from ffos.modules.finance.schemas import BudgetSummary
from ffos.modules.programming.models import Screening, ScreeningStatus
from ffos.modules.ticketing.service import sold_by_screening
from ffos.modules.venues.models import Screen

router = APIRouter(prefix="/analytics", tags=["analytics"])


class ScreeningOccupancy(BaseModel):
    screening_id: int
    film_id: int
    film_title: str
    screen_id: int
    starts_at: datetime
    capacity: int
    sold: int
    occupancy: float


class Overview(BaseModel):
    films_by_status: dict[FilmStatus, int]
    screenings: int
    seats_offered: int
    tickets_sold: int
    occupancy: float
    budget: BudgetSummary


def _occupancy_rows(session: Session) -> list[ScreeningOccupancy]:
    sold = sold_by_screening(session)
    rows = session.execute(
        select(Screening, Screen.capacity, Film.title)
        .join(Screen, Screen.id == Screening.screen_id)
        .join(Film, Film.id == Screening.film_id)
        .where(Screening.status != ScreeningStatus.CANCELLED)
        .order_by(Screening.starts_at)
    ).all()
    return [
        ScreeningOccupancy(
            screening_id=s.id, film_id=s.film_id, film_title=title, screen_id=s.screen_id,
            starts_at=s.starts_at, capacity=cap, sold=sold.get(s.id, 0),
            occupancy=round(sold.get(s.id, 0) / cap, 4),
        )
        for s, cap, title in rows
    ]


@router.get("/occupancy", response_model=list[ScreeningOccupancy])
def occupancy(session: Session = Depends(get_session)):
    return _occupancy_rows(session)


@router.get("/overview", response_model=Overview)
def overview(session: Session = Depends(get_session)):
    counts = dict(session.execute(select(Film.status, func.count(Film.id))
                                  .group_by(Film.status)).all())
    occ = _occupancy_rows(session)
    seats = sum(r.capacity for r in occ)
    sold = sum(r.sold for r in occ)
    return Overview(
        films_by_status={s: counts.get(s, 0) for s in FilmStatus},
        screenings=len(occ),
        seats_offered=seats,
        tickets_sold=sold,
        occupancy=round(sold / seats, 4) if seats else 0.0,
        budget=budget_summary(session),
    )


# TODO: audience segmentation, demand forecasting from past editions, sell-out
# prediction, per-section / per-venue performance, dashboard frontend.
