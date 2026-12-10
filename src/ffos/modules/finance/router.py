from collections import defaultdict

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ffos.core.crud import crud_router
from ffos.core.db import get_session
from ffos.modules.finance import schemas
from ffos.modules.finance.models import BudgetKind, BudgetLine

router = APIRouter(prefix="/finance", tags=["finance"])

router.include_router(
    crud_router(
        model=BudgetLine,
        path="budget-lines",
        create_schema=schemas.BudgetLineCreate,
        read_schema=schemas.BudgetLineRead,
    )
)


def _totals(income: int, expense: int) -> schemas.BudgetTotals:
    return schemas.BudgetTotals(
        income_cents=income, expense_cents=expense, balance_cents=income - expense
    )


def budget_summary(session: Session) -> schemas.BudgetSummary:
    planned = {BudgetKind.INCOME: 0, BudgetKind.EXPENSE: 0}
    actual = {BudgetKind.INCOME: 0, BudgetKind.EXPENSE: 0}
    by_cat: dict[str, dict[BudgetKind, int]] = defaultdict(lambda: defaultdict(int))
    for line in session.scalars(select(BudgetLine)):
        planned[line.kind] += line.planned_cents
        actual[line.kind] += line.actual_cents
        by_cat[line.category][line.kind] += line.actual_cents
    return schemas.BudgetSummary(
        planned=_totals(planned[BudgetKind.INCOME], planned[BudgetKind.EXPENSE]),
        actual=_totals(actual[BudgetKind.INCOME], actual[BudgetKind.EXPENSE]),
        by_category={
            c: _totals(v[BudgetKind.INCOME], v[BudgetKind.EXPENSE]) for c, v in by_cat.items()
        },
    )


@router.get("/summary", response_model=schemas.BudgetSummary)
def get_summary(session: Session = Depends(get_session)):
    return budget_summary(session)


# TODO: feed ticket revenue into actuals automatically, venue hire costs from
# the programme, forecasting / scenario planning, multi-currency.
