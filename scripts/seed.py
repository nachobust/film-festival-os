"""Fill the database with a synthetic festival.

    python scripts/seed.py --films 150 --days 8 --reset
"""

from __future__ import annotations

import argparse
import random

from sqlalchemy.orm import Session

import ffos.models  # noqa: F401
from ffos.core.config import Settings
from ffos.core.db import Base, make_engine
from ffos.modules.accreditation.models import (
    Accreditation,
    AccreditationCategory,
    AccreditationStatus,
)
from ffos.modules.catalogue.models import Film, FilmStatus, PremiereStatus, Section, Submission
from ffos.modules.finance.models import BudgetKind, BudgetLine
from ffos.modules.selection.models import Committee, CommitteeKind, CommitteeMember
from ffos.modules.venues.models import Screen, ScreenAvailability, Venue
from ffos.simulation.synthetic import generate_festival

BUDGET = [
    ("public_funding", "Ministry of Culture grant", BudgetKind.INCOME, 250_000_00),
    ("sponsors", "Main sponsor", BudgetKind.INCOME, 180_000_00),
    ("box_office", "Ticket sales (forecast)", BudgetKind.INCOME, 120_000_00),
    ("submissions", "Submission fees", BudgetKind.INCOME, 15_000_00),
    ("venues", "Venue hire", BudgetKind.EXPENSE, 160_000_00),
    ("guests", "Travel and hotels", BudgetKind.EXPENSE, 140_000_00),
    ("prints", "Screening fees and transport", BudgetKind.EXPENSE, 60_000_00),
    ("staff", "Staff and volunteers", BudgetKind.EXPENSE, 130_000_00),
    ("marketing", "Campaign and press", BudgetKind.EXPENSE, 55_000_00),
]


def seed(session: Session, n_films: int, days: int, seed_value: int) -> None:
    rng = random.Random(seed_value)
    fest = generate_festival(n_films=n_films, days=days, seed=seed_value)

    sections = {name: Section(name=name) for name in {f.section for f in fest.films}}
    session.add_all(sections.values())

    for v in fest.venues:
        venue = Venue(name=v.name, city="Festival City")
        session.add(venue)
        session.flush()
        for name, capacity in v.screens:
            screen = Screen(venue_id=venue.id, name=name, capacity=capacity)
            session.add(screen)
            session.flush()
            for d in range(fest.days):
                opens, closes = fest.windows_for_day(d)
                session.add(ScreenAvailability(screen_id=screen.id, starts_at=opens,
                                               ends_at=closes))
    session.flush()

    for f in fest.films:
        # ~80% of generated films are selected; the rest are still in the pipeline.
        status = FilmStatus.SELECTED if rng.random() < 0.8 else rng.choice(
            [FilmStatus.SUBMITTED, FilmStatus.UNDER_REVIEW, FilmStatus.REJECTED])
        film = Film(
            title=f.title.title(), director=f.director, country=f.country, year=f.year,
            runtime_min=f.runtime_min, section_id=sections[f.section].id, status=status,
            premiere_status=PremiereStatus(f.premiere), screenings_requested=f.screenings,
            expected_demand=f.expected_demand,
        )
        session.add(film)
        session.flush()
        session.add(Submission(film_id=film.id, submitter_name=f"{f.director} Productions",
                               submitter_email=f"film{film.id}@example.com", fee_cents=5000))

    committee = Committee(name="Selection Committee", kind=CommitteeKind.SELECTION)
    jury = Committee(name="Official Jury", kind=CommitteeKind.JURY)
    session.add_all([committee, jury])
    session.flush()
    session.add_all(CommitteeMember(committee_id=committee.id, name=f"Programmer {i}")
                    for i in range(1, 6))
    session.add_all(CommitteeMember(committee_id=jury.id, name=f"Juror {i}",
                                    role="president" if i == 1 else None)
                    for i in range(1, 6))

    for i in range(1, 61):
        session.add(Accreditation(
            full_name=f"Guest {i}", email=f"guest{i}@example.com",
            organisation=f"Company {i % 17}",
            category=rng.choice(list(AccreditationCategory)),
            status=AccreditationStatus.APPROVED if i % 5 else AccreditationStatus.PENDING,
        ))

    session.add_all(BudgetLine(category=c, description=d, kind=k, planned_cents=p)
                    for c, d, k, p in BUDGET)
    session.commit()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--films", type=int, default=150)
    p.add_argument("--days", type=int, default=8)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--reset", action="store_true", help="drop all tables first")
    args = p.parse_args()

    settings = Settings()
    engine = make_engine(settings.database_url)
    if args.reset:
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        seed(session, args.films, args.days, args.seed)
    print(f"Seeded {args.films} films over {args.days} days into {settings.database_url}")


if __name__ == "__main__":
    main()
