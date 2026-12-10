"""Solver-agnostic description of a festival scheduling problem.

Everything here is plain data with no database dependency, so solvers can be developed,
benchmarked and tested in isolation. All datetimes are naive, festival-local time.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta


@dataclass(frozen=True)
class FilmRequest:
    """A film that needs `screenings` slots in the programme."""

    film_id: int
    runtime_min: int
    screenings: int = 2
    expected_demand: int = 100  # seats per screening
    extra_min: int = 0  # intro / Q&A added to each screening
    priority: int = 0  # higher = placed first (e.g. competition, galas)
    section_id: int | None = None
    allowed_venue_ids: frozenset[int] | None = None  # None = any venue
    not_before: datetime | None = None  # earliest start
    not_after: datetime | None = None  # latest end

    @property
    def duration(self) -> timedelta:
        return timedelta(minutes=self.runtime_min + self.extra_min)


@dataclass(frozen=True)
class ScreenWindow:
    """A period in which a screen is available to the festival."""

    screen_id: int
    venue_id: int
    capacity: int
    starts_at: datetime
    ends_at: datetime


@dataclass(frozen=True)
class Rules:
    """Hard-constraint parameters and soft-objective weights."""

    # hard constraints
    changeover_min: int = 20  # cleaning / audience turnover between screenings
    slot_step_min: int = 15  # start-time granularity
    min_gap_same_film_hours: float = 20.0  # between two screenings of the same film
    max_per_film_per_day: int = 1
    # soft objective
    prime_time_start_hour: int = 18
    prime_time_end_hour: int = 23
    w_demand_served: float = 3.0  # share of expected demand that fits in the room
    w_empty_seats: float = 1.0  # penalise oversized rooms
    w_prime_time: float = 0.5  # bonus scaled by demand, for prime-time slots
    w_new_venue: float = 0.2  # bonus for showing a film in a venue it isn't yet in


@dataclass(frozen=True)
class Assignment:
    film_id: int
    screen_id: int
    venue_id: int
    capacity: int
    starts_at: datetime
    ends_at: datetime


@dataclass(frozen=True)
class Problem:
    films: list[FilmRequest]
    windows: list[ScreenWindow]
    rules: Rules = field(default_factory=Rules)
    # Locked screenings (e.g. confirmed galas): solvers must schedule around them, and
    # they count towards the film's requested screenings.
    fixed: list[Assignment] = field(default_factory=list)


@dataclass
class Schedule:
    assignments: list[Assignment] = field(default_factory=list)  # includes `fixed`
    unscheduled: dict[int, int] = field(default_factory=dict)  # film_id -> missing count
    solver: str = ""
