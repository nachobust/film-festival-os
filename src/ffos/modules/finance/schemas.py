from pydantic import BaseModel, Field

from ffos.core.crud import ReadModel
from ffos.modules.finance.models import BudgetKind


class BudgetLineCreate(BaseModel):
    category: str
    description: str
    kind: BudgetKind
    planned_cents: int = Field(0, ge=0)
    actual_cents: int = Field(0, ge=0)


class BudgetLineRead(BudgetLineCreate, ReadModel):
    id: int


class BudgetTotals(BaseModel):
    income_cents: int
    expense_cents: int
    balance_cents: int


class BudgetSummary(BaseModel):
    planned: BudgetTotals
    actual: BudgetTotals
    by_category: dict[str, BudgetTotals]  # actual figures
