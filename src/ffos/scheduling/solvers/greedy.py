"""Baseline solver: place the most important films first, each in its best feasible slot.

Fast and always valid, but myopic: an early choice can block a better overall
arrangement. It is the benchmark that smarter solvers (local search, CP-SAT, ...) must beat.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from datetime import datetime, timedelta

from ffos.scheduling.constraints import Occupancy, film_allows
from ffos.scheduling.domain import Assignment, FilmRequest, Problem, Schedule, ScreenWindow
from ffos.scheduling.objective import placement_score, slot_score


def snap_up(t: datetime, origin: datetime, step: timedelta) -> datetime:
    """Round `t` up onto the grid origin + k*step."""
    if t <= origin:
        return origin
    return origin + -(-(t - origin) // step) * step


def candidate_starts(
    film: FilmRequest, window: ScreenWindow, step: timedelta, occ: Occupancy
) -> Iterator[datetime]:
    """Start times on the window's grid where the screen itself is free.

    Instead of testing every grid slot, jump straight past any screening that blocks.
    """
    latest_end = window.ends_at
    if film.not_after and film.not_after < latest_end:
        latest_end = film.not_after
    start = snap_up(film.not_before or window.starts_at, window.starts_at, step)
    while start + film.duration <= latest_end:
        clear = occ.screen_blocker(window.screen_id, start, start + film.duration)
        if clear is not None:
            start = snap_up(clear, window.starts_at, step)
            continue
        yield start
        start += step


class GreedySolver:
    name = "greedy"

    def solve(self, problem: Problem) -> Schedule:
        rules = problem.rules
        step = timedelta(minutes=rules.slot_step_min)
        occ = Occupancy(rules)
        schedule = Schedule(solver=self.name)

        for a in problem.fixed:
            occ.add(a)
            schedule.assignments.append(a)
        already = Counter(a.film_id for a in problem.fixed)

        max_demand = max((f.expected_demand for f in problem.films), default=1)
        films = sorted(
            problem.films,
            key=lambda f: (-f.priority, -f.expected_demand, -f.runtime_min, f.film_id),
        )
        windows = sorted(problem.windows, key=lambda w: (w.starts_at, w.screen_id))

        for film in films:
            needed = film.screenings - already[film.film_id]
            for _ in range(max(needed, 0)):
                best: Assignment | None = None
                best_score = float("-inf")
                for w in windows:
                    if (film.allowed_venue_ids is not None
                            and w.venue_id not in film.allowed_venue_ids):
                        continue
                    # Upper bound for this window: a prime-time start. Skip if it can't win.
                    upper = placement_score(film, w, True, rules, occ, max_demand)
                    if upper <= best_score:
                        continue
                    for start in candidate_starts(film, w, step, occ):
                        end = start + film.duration
                        if not film_allows(film, w, start, end):
                            continue
                        if occ.film_conflict(film.film_id, start, end):
                            continue
                        s = slot_score(film, w, start, rules, occ, max_demand)
                        if s > best_score:
                            best_score = s
                            best = Assignment(film.film_id, w.screen_id, w.venue_id,
                                              w.capacity, start, end)
                        if s >= upper:
                            break  # nothing later in this window can do better
                if best is None:
                    break
                occ.add(best)
                schedule.assignments.append(best)
                needed -= 1
            if needed > 0:
                schedule.unscheduled[film.film_id] = needed

        return schedule
