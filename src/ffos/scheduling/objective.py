"""Soft objective: how good a placement / a whole schedule is."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from ffos.scheduling.constraints import Occupancy
from ffos.scheduling.domain import FilmRequest, Problem, Rules, Schedule, ScreenWindow


def is_prime_time(start: datetime, rules: Rules) -> bool:
    return rules.prime_time_start_hour <= start.hour < rules.prime_time_end_hour


def placement_score(
    film: FilmRequest,
    window: ScreenWindow,
    prime_time: bool,
    rules: Rules,
    occupancy: Occupancy,
    max_demand: int,
) -> float:
    """Score a placement of `film` in `window`. Higher is better.

    Within one window the score only depends on whether the start is in prime time,
    which lets solvers bound a whole window without scanning every start time.
    """
    demand = max(film.expected_demand, 1)
    served = min(window.capacity, demand) / demand
    empty = max(window.capacity - demand, 0) / window.capacity
    score = rules.w_demand_served * served - rules.w_empty_seats * empty
    if prime_time:
        # Prime time is scarce: give it preferentially to high-demand films.
        score += rules.w_prime_time * demand / max(max_demand, 1)
    if window.venue_id not in occupancy.venues_of(film.film_id):
        score += rules.w_new_venue
    return score


def slot_score(
    film: FilmRequest,
    window: ScreenWindow,
    start: datetime,
    rules: Rules,
    occupancy: Occupancy,
    max_demand: int,
) -> float:
    """Score one concrete candidate start time."""
    return placement_score(film, window, is_prime_time(start, rules), rules, occupancy,
                           max_demand)


@dataclass(frozen=True)
class ScheduleMetrics:
    screenings_requested: int
    screenings_scheduled: int
    films_fully_scheduled: int
    films_total: int
    seats_offered: int
    expected_attendance: int  # sum of min(capacity, demand)
    expected_demand: int
    demand_coverage: float  # expected_attendance / expected_demand
    expected_occupancy: float  # expected_attendance / seats_offered


def evaluate(schedule: Schedule, problem: Problem) -> ScheduleMetrics:
    films = {f.film_id: f for f in problem.films}
    seats = attendance = demand = 0
    for a in schedule.assignments:
        d = films[a.film_id].expected_demand if a.film_id in films else 0
        seats += a.capacity
        attendance += min(a.capacity, d)
        demand += d
    requested = sum(f.screenings for f in problem.films)
    return ScheduleMetrics(
        screenings_requested=requested,
        screenings_scheduled=len(schedule.assignments),
        films_fully_scheduled=sum(1 for f in problem.films if f.film_id not in
                                  schedule.unscheduled),
        films_total=len(problem.films),
        seats_offered=seats,
        expected_attendance=attendance,
        expected_demand=demand,
        demand_coverage=round(attendance / demand, 4) if demand else 0.0,
        expected_occupancy=round(attendance / seats, 4) if seats else 0.0,
    )
