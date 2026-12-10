"""Bridge between the database and the pure scheduling engine."""

from __future__ import annotations

from collections import Counter

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ffos.modules.catalogue.models import Film, FilmStatus, PremiereStatus
from ffos.modules.programming.models import Screening, ScreeningStatus
from ffos.modules.venues.models import Screen, ScreenAvailability
from ffos.scheduling import Assignment, FilmRequest, Problem, Rules, Schedule, ScreenWindow

DEFAULT_DEMAND = 100

PREMIERE_PRIORITY = {
    PremiereStatus.WORLD: 3,
    PremiereStatus.INTERNATIONAL: 2,
    PremiereStatus.NATIONAL: 1,
    PremiereStatus.NONE: 0,
}


def film_request(film: Film, screenings: int | None = None) -> FilmRequest:
    return FilmRequest(
        film_id=film.id,
        runtime_min=film.runtime_min,
        screenings=film.screenings_requested if screenings is None else screenings,
        expected_demand=film.expected_demand or DEFAULT_DEMAND,
        priority=PREMIERE_PRIORITY[film.premiere_status],
        section_id=film.section_id,
    )


def build_problem(
    session: Session, rules: Rules, statuses: list[FilmStatus], replace_planned: bool
) -> Problem:
    screens = {s.id: s for s in session.scalars(select(Screen))}
    windows = [
        ScreenWindow(av.screen_id, screens[av.screen_id].venue_id,
                     screens[av.screen_id].capacity, av.starts_at, av.ends_at)
        for av in session.scalars(select(ScreenAvailability))
    ]

    locked = [ScreeningStatus.CONFIRMED]
    if not replace_planned:
        locked.append(ScreeningStatus.PLANNED)
    fixed_rows = session.scalars(select(Screening).where(Screening.status.in_(locked))).all()
    fixed = [
        Assignment(s.film_id, s.screen_id, screens[s.screen_id].venue_id,
                   screens[s.screen_id].capacity, s.starts_at, s.ends_at)
        for s in fixed_rows
    ]

    films = {f.id: film_request(f) for f in
             session.scalars(select(Film).where(Film.status.in_(statuses)))}
    # Locked screenings of films outside the requested statuses still occupy screens.
    fixed_counts = Counter(a.film_id for a in fixed)
    for film_id, n in fixed_counts.items():
        if film_id not in films:
            films[film_id] = film_request(session.get(Film, film_id), screenings=n)
        elif films[film_id].screenings < n:
            films[film_id] = film_request(session.get(Film, film_id), screenings=n)

    return Problem(films=list(films.values()), windows=windows, rules=rules, fixed=fixed)


def commit_schedule(
    session: Session, problem: Problem, schedule: Schedule, replace_planned: bool
) -> None:
    if replace_planned:
        session.execute(delete(Screening).where(Screening.status == ScreeningStatus.PLANNED))
    fixed = set(problem.fixed)
    for a in schedule.assignments:
        if a in fixed:
            continue
        session.add(Screening(film_id=a.film_id, screen_id=a.screen_id, starts_at=a.starts_at,
                              ends_at=a.ends_at, status=ScreeningStatus.PLANNED))
    session.commit()
