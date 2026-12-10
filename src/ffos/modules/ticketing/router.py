import random

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ffos.core.crud import crud_router, get_or_404
from ffos.core.db import get_session
from ffos.modules.catalogue.models import Film
from ffos.modules.programming.models import Screening, ScreeningStatus
from ffos.modules.programming.service import DEFAULT_DEMAND
from ffos.modules.ticketing import schemas
from ffos.modules.ticketing.models import Ticket
from ffos.modules.ticketing.service import sold_for
from ffos.modules.venues.models import Screen
from ffos.simulation.demand import simulate_attendance

router = APIRouter(prefix="/ticketing", tags=["ticketing"])

# Tickets are only issued through purchase/simulation, never created directly.
router.include_router(
    crud_router(
        model=Ticket,
        path="tickets",
        create_schema=schemas.PurchaseIn,
        read_schema=schemas.TicketRead,
        ops=frozenset({"list", "get", "delete"}),
    )
)


@router.get("/screenings/{screening_id}/availability", response_model=schemas.Availability)
def availability(screening_id: int, session: Session = Depends(get_session)):
    screening = get_or_404(session, Screening, screening_id)
    capacity = session.get(Screen, screening.screen_id).capacity
    sold = sold_for(session, screening_id)
    return schemas.Availability(screening_id=screening_id, capacity=capacity, sold=sold,
                                remaining=capacity - sold)


@router.post("/screenings/{screening_id}/purchase", response_model=list[schemas.TicketRead],
             status_code=201)
def purchase(screening_id: int, payload: schemas.PurchaseIn,
             session: Session = Depends(get_session)):
    screening = get_or_404(session, Screening, screening_id)
    if screening.status == ScreeningStatus.CANCELLED:
        raise HTTPException(409, "screening is cancelled")
    capacity = session.get(Screen, screening.screen_id).capacity
    # NOTE: not safe under concurrent purchases; needs row locking / a seat ledger.
    if sold_for(session, screening_id) + payload.quantity > capacity:
        raise HTTPException(409, "not enough seats left")
    tickets = [
        Ticket(screening_id=screening_id, category=payload.category,
               price_cents=payload.price_cents, accreditation_id=payload.accreditation_id)
        for _ in range(payload.quantity)
    ]
    session.add_all(tickets)
    session.commit()
    for t in tickets:
        session.refresh(t)
    return tickets


@router.post("/simulate", response_model=schemas.SimulationOut)
def simulate(payload: schemas.SimulationIn, session: Session = Depends(get_session)):
    """Simulate box-office sales for every active screening using the demand model."""
    rng = random.Random(payload.seed)
    if payload.clear_previous:
        session.execute(delete(Ticket).where(Ticket.simulated.is_(True)))

    rows = session.execute(
        select(Screening, Screen.capacity, Film.expected_demand)
        .join(Screen, Screen.id == Screening.screen_id)
        .join(Film, Film.id == Screening.film_id)
        .where(Screening.status != ScreeningStatus.CANCELLED)
        .order_by(Screening.id)
    ).all()

    sold_total = seats = 0
    for screening, capacity, demand in rows:
        already = sold_for(session, screening.id)
        n = simulate_attendance(capacity - already, demand or DEFAULT_DEMAND,
                                screening.starts_at, rng)
        session.add_all(
            Ticket(screening_id=screening.id, price_cents=payload.price_cents, simulated=True)
            for _ in range(n)
        )
        sold_total += n
        seats += capacity
    session.commit()

    return schemas.SimulationOut(
        screenings=len(rows),
        tickets_sold=sold_total,
        revenue_cents=sold_total * payload.price_cents,
        seats_offered=seats,
        occupancy=round(sold_total / seats, 4) if seats else 0.0,
    )


# TODO: dynamic pricing, passes/bundles, waitlists, seat maps, refunds, day-by-day
# sales curve simulation (sales evolve as the festival approaches).
