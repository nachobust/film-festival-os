"""Hard constraints, shared by every solver and by the independent validator."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta

from ffos.scheduling.domain import Assignment, FilmRequest, Problem, Rules, Schedule, ScreenWindow


@dataclass(frozen=True)
class Violation:
    code: str
    message: str
    film_id: int | None = None
    screen_id: int | None = None


class Occupancy:
    """Incremental state of a partial schedule, with fast feasibility checks."""

    def __init__(self, rules: Rules):
        self.rules = rules
        self.changeover = timedelta(minutes=rules.changeover_min)
        self.min_gap = timedelta(hours=rules.min_gap_same_film_hours)
        self.by_screen: dict[int, list[tuple[datetime, datetime]]] = defaultdict(list)
        self.by_film: dict[int, list[Assignment]] = defaultdict(list)

    def screen_blocker(self, screen_id: int, start: datetime, end: datetime) -> datetime | None:
        """If [start, end) clashes on this screen, return the earliest time the clash clears."""
        c = self.changeover
        clear = None
        for s, e in self.by_screen[screen_id]:
            if start < e + c and s < end + c:
                clear = max(clear, e + c) if clear else e + c
        return clear

    def screen_conflict(self, screen_id: int, start: datetime, end: datetime) -> bool:
        return self.screen_blocker(screen_id, start, end) is not None

    def film_conflict(self, film_id: int, start: datetime, end: datetime) -> str | None:
        """Return a violation code if another screening of this film is too close."""
        same_day = 0
        for a in self.by_film[film_id]:
            if start < a.ends_at and a.starts_at < end:
                return "film_overlap"
            if abs(start - a.starts_at) < self.min_gap:
                return "film_min_gap"
            if a.starts_at.date() == start.date():
                same_day += 1
        if same_day >= self.rules.max_per_film_per_day:
            return "film_per_day"
        return None

    def fits(self, film: FilmRequest, screen_id: int, start: datetime, end: datetime) -> bool:
        return not self.screen_conflict(screen_id, start, end) and not self.film_conflict(
            film.film_id, start, end
        )

    def add(self, a: Assignment) -> None:
        self.by_screen[a.screen_id].append((a.starts_at, a.ends_at))
        self.by_film[a.film_id].append(a)

    def venues_of(self, film_id: int) -> set[int]:
        return {a.venue_id for a in self.by_film[film_id]}


def film_allows(film: FilmRequest, window: ScreenWindow, start: datetime, end: datetime) -> bool:
    """Film-level placement rules: allowed venues and time bounds."""
    if film.allowed_venue_ids is not None and window.venue_id not in film.allowed_venue_ids:
        return False
    if film.not_before and start < film.not_before:
        return False
    if film.not_after and end > film.not_after:
        return False
    return True


def validate(schedule: Schedule, problem: Problem) -> list[Violation]:
    """Check a complete schedule against every hard constraint, independently of any solver."""
    violations: list[Violation] = []
    films = {f.film_id: f for f in problem.films}
    windows_by_screen: dict[int, list[ScreenWindow]] = defaultdict(list)
    for w in problem.windows:
        windows_by_screen[w.screen_id].append(w)

    occ = Occupancy(problem.rules)
    counts: dict[int, int] = defaultdict(int)
    for a in sorted(schedule.assignments, key=lambda x: (x.starts_at, x.screen_id)):
        film = films.get(a.film_id)
        if film is None:
            violations.append(Violation("unknown_film", f"film {a.film_id} not in problem",
                                        a.film_id))
            continue
        if a.ends_at - a.starts_at < film.duration:
            violations.append(Violation("too_short", "slot shorter than film + extras",
                                        a.film_id, a.screen_id))
        window = next(
            (w for w in windows_by_screen[a.screen_id]
             if w.starts_at <= a.starts_at and a.ends_at <= w.ends_at),
            None,
        )
        if window is None:
            violations.append(Violation("outside_window", "screen not available then",
                                        a.film_id, a.screen_id))
        elif not film_allows(film, window, a.starts_at, a.ends_at):
            violations.append(Violation("film_rule", "venue or time not allowed for film",
                                        a.film_id, a.screen_id))
        if occ.screen_conflict(a.screen_id, a.starts_at, a.ends_at):
            violations.append(Violation("screen_overlap", "overlaps another screening "
                                        "(incl. changeover)", a.film_id, a.screen_id))
        if code := occ.film_conflict(a.film_id, a.starts_at, a.ends_at):
            violations.append(Violation(code, "too close to another screening of the film",
                                        a.film_id, a.screen_id))
        occ.add(a)
        counts[a.film_id] += 1

    for film_id, n in counts.items():
        if film_id in films and n > films[film_id].screenings:
            violations.append(Violation("too_many", f"{n} screenings, requested "
                                        f"{films[film_id].screenings}", film_id))
    return violations
