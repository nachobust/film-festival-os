from enum import StrEnum

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from ffos.core.db import Base, IdMixin


class BudgetKind(StrEnum):
    INCOME = "income"
    EXPENSE = "expense"


class BudgetLine(IdMixin, Base):
    """A planned vs actual line of the festival budget. Amounts in cents."""

    __tablename__ = "budget_lines"

    category: Mapped[str] = mapped_column(String(80), index=True)  # e.g. "venues", "sponsors"
    description: Mapped[str] = mapped_column(String(300))
    kind: Mapped[BudgetKind]
    planned_cents: Mapped[int] = mapped_column(default=0)
    actual_cents: Mapped[int] = mapped_column(default=0)
