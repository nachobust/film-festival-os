from datetime import datetime

from pydantic import BaseModel, Field

from ffos.core.crud import ReadModel
from ffos.modules.ticketing.models import TicketCategory


class TicketRead(ReadModel):
    id: int
    screening_id: int
    category: TicketCategory
    price_cents: int
    sold_at: datetime
    simulated: bool
    accreditation_id: int | None


class PurchaseIn(BaseModel):
    quantity: int = Field(1, ge=1, le=20)
    category: TicketCategory = TicketCategory.FULL
    price_cents: int = Field(900, ge=0)
    accreditation_id: int | None = None


class Availability(BaseModel):
    screening_id: int
    capacity: int
    sold: int
    remaining: int


class SimulationIn(BaseModel):
    seed: int = 42
    price_cents: int = Field(900, ge=0)
    clear_previous: bool = Field(True, description="Delete earlier simulated tickets first.")


class SimulationOut(BaseModel):
    screenings: int
    tickets_sold: int
    revenue_cents: int
    seats_offered: int
    occupancy: float
