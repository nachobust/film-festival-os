from enum import StrEnum

from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ffos.core.db import Base, IdMixin, TimestampMixin


class CommitteeKind(StrEnum):
    SELECTION = "selection"  # pre-festival: decides what gets in
    JURY = "jury"  # during the festival: awards prizes


class Recommendation(StrEnum):
    STRONG_YES = "strong_yes"
    YES = "yes"
    MAYBE = "maybe"
    NO = "no"


class Committee(IdMixin, Base):
    __tablename__ = "committees"

    name: Mapped[str] = mapped_column(String(160))
    kind: Mapped[CommitteeKind]
    section_id: Mapped[int | None] = mapped_column(ForeignKey("sections.id"))


class CommitteeMember(IdMixin, Base):
    __tablename__ = "committee_members"

    committee_id: Mapped[int] = mapped_column(
        ForeignKey("committees.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str | None] = mapped_column(String(254))
    role: Mapped[str | None] = mapped_column(String(80))  # e.g. "president"


class Evaluation(IdMixin, TimestampMixin, Base):
    """One member's score for one film. Used both for selection and jury voting."""

    __tablename__ = "evaluations"
    __table_args__ = (UniqueConstraint("film_id", "member_id"),)

    film_id: Mapped[int] = mapped_column(ForeignKey("films.id", ondelete="CASCADE"), index=True)
    member_id: Mapped[int] = mapped_column(
        ForeignKey("committee_members.id", ondelete="CASCADE"), index=True
    )
    score: Mapped[float]  # 0-10
    recommendation: Mapped[Recommendation]
    comment: Mapped[str | None] = mapped_column(Text)


class Award(IdMixin, Base):
    __tablename__ = "awards"

    name: Mapped[str] = mapped_column(String(160))
    committee_id: Mapped[int | None] = mapped_column(ForeignKey("committees.id"))
    winner_film_id: Mapped[int | None] = mapped_column(ForeignKey("films.id"))
