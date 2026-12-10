"""Generate synthetic festivals, for seeding the database and benchmarking solvers."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

from ffos.scheduling import FilmRequest, Problem, Rules, ScreenWindow

SECTIONS = ["Official Competition", "New Directors", "Documentaries", "Shorts",
            "Retrospective", "Midnight"]
COUNTRIES = ["Spain", "France", "Argentina", "Japan", "Korea", "Mexico", "Germany",
             "Iran", "Nigeria", "Brazil", "Italy", "Denmark", "India", "Chile"]
WORDS = ["Night", "River", "Silence", "Memory", "Island", "Summer", "Ghost", "Red",
         "Distant", "Last", "Garden", "Wolves", "Salt", "Mirror", "Winter", "Light"]


@dataclass
class SyntheticVenue:
    name: str
    screens: list[tuple[str, int]]  # (name, capacity)


@dataclass
class SyntheticFilm:
    title: str
    director: str
    country: str
    year: int
    runtime_min: int
    section: str
    screenings: int
    expected_demand: int
    premiere: str  # world / international / national / none


@dataclass
class SyntheticFestival:
    start: date
    days: int
    daily_open: time
    daily_close: time  # may be past midnight (< daily_open)
    venues: list[SyntheticVenue] = field(default_factory=list)
    films: list[SyntheticFilm] = field(default_factory=list)

    def windows_for_day(self, day: int) -> tuple[datetime, datetime]:
        d = self.start + timedelta(days=day)
        opens = datetime.combine(d, self.daily_open)
        closes = datetime.combine(d, self.daily_close)
        if closes <= opens:
            closes += timedelta(days=1)
        return opens, closes


def generate_festival(
    n_films: int = 150, days: int = 8, seed: int = 0, start: date = date(2027, 9, 17)
) -> SyntheticFestival:
    rng = random.Random(seed)
    fest = SyntheticFestival(start=start, days=days, daily_open=time(10, 0),
                             daily_close=time(0, 30))
    fest.venues = [
        SyntheticVenue("Grand Palais", [("Main Hall", 1400), ("Salle 2", 420)]),
        SyntheticVenue("Cinema Lumière", [("Sala 1", 350), ("Sala 2", 220), ("Sala 3", 140)]),
        SyntheticVenue("Old Theatre", [("Stage", 600)]),
        SyntheticVenue("Riverside Multiplex", [(f"Screen {i}", rng.choice([90, 120, 180, 240]))
                                               for i in range(1, 6)]),
    ]
    for i in range(n_films):
        section = rng.choices(SECTIONS, weights=[2, 2, 3, 2, 1, 1])[0]
        runtime = rng.randint(12, 30) if section == "Shorts" else int(rng.gauss(105, 22))
        premiere = rng.choices(["world", "international", "national", "none"],
                               weights=[1, 2, 2, 5])[0]
        demand = int(rng.lognormvariate(5.0, 0.7))  # median ~150, long tail
        if section == "Official Competition":
            demand = int(demand * 2.5)
        fest.films.append(SyntheticFilm(
            title=f"{rng.choice(WORDS)} {rng.choice(WORDS).lower()} {i + 1}",
            director=f"Director {i + 1}",
            country=rng.choice(COUNTRIES),
            year=rng.choice([2026, 2027]),
            runtime_min=max(runtime, 8),
            section=section,
            screenings=rng.choice([2, 2, 3]) if section != "Retrospective" else 1,
            expected_demand=max(demand, 20),
            premiere=premiere,
        ))
    return fest


PRIORITY = {"world": 3, "international": 2, "national": 1, "none": 0}


def festival_to_problem(fest: SyntheticFestival, rules: Rules | None = None) -> Problem:
    """Turn a synthetic festival straight into a scheduling Problem (no database)."""
    windows = []
    screen_id = 0
    for venue_id, venue in enumerate(fest.venues, start=1):
        for _name, capacity in venue.screens:
            screen_id += 1
            for d in range(fest.days):
                opens, closes = fest.windows_for_day(d)
                windows.append(ScreenWindow(screen_id, venue_id, capacity, opens, closes))
    films = [
        FilmRequest(film_id=i, runtime_min=f.runtime_min, screenings=f.screenings,
                    expected_demand=f.expected_demand, priority=PRIORITY[f.premiere])
        for i, f in enumerate(fest.films, start=1)
    ]
    return Problem(films=films, windows=windows, rules=rules or Rules())
