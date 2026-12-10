from datetime import datetime
from enum import StrEnum

from sqlalchemy import ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from ffos.core.db import Base, IdMixin, TimestampMixin


class FilmStatus(StrEnum):
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    SHORTLISTED = "shortlisted"
    SELECTED = "selected"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class PremiereStatus(StrEnum):
    WORLD = "world"
    INTERNATIONAL = "international"
    NATIONAL = "national"
    NONE = "none"


class Section(IdMixin, Base):
    """A programme section, e.g. Official Competition, Shorts, Documentaries."""

    __tablename__ = "sections"

    name: Mapped[str] = mapped_column(String(120), unique=True)
    description: Mapped[str | None] = mapped_column(Text)


class Film(IdMixin, TimestampMixin, Base):
    __tablename__ = "films"

    title: Mapped[str] = mapped_column(String(300), index=True)
    original_title: Mapped[str | None] = mapped_column(String(300))
    director: Mapped[str] = mapped_column(String(200))
    country: Mapped[str] = mapped_column(String(80))
    year: Mapped[int]
    runtime_min: Mapped[int]
    language: Mapped[str | None] = mapped_column(String(80))
    synopsis: Mapped[str | None] = mapped_column(Text)
    section_id: Mapped[int | None] = mapped_column(ForeignKey("sections.id"))
    status: Mapped[FilmStatus] = mapped_column(default=FilmStatus.SUBMITTED, index=True)
    premiere_status: Mapped[PremiereStatus] = mapped_column(default=PremiereStatus.NONE)
    # Programming inputs, used by the scheduling engine.
    screenings_requested: Mapped[int] = mapped_column(default=2)
    expected_demand: Mapped[int | None] = mapped_column(
        doc="Estimated audience per screening (seats)."
    )


class Submission(IdMixin, Base):
    __tablename__ = "submissions"

    film_id: Mapped[int] = mapped_column(ForeignKey("films.id", ondelete="CASCADE"), index=True)
    submitter_name: Mapped[str] = mapped_column(String(200))
    submitter_email: Mapped[str] = mapped_column(String(254))
    submitted_at: Mapped[datetime] = mapped_column(server_default=func.now())
    fee_cents: Mapped[int] = mapped_column(default=0)
    notes: Mapped[str | None] = mapped_column(Text)
