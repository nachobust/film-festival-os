from datetime import datetime, timedelta

from ffos.scheduling import (
    Assignment,
    FilmRequest,
    Problem,
    Rules,
    Schedule,
    ScreenWindow,
    evaluate,
    get_solver,
    validate,
)
from ffos.simulation.synthetic import festival_to_problem, generate_festival

DAY = datetime(2027, 9, 17)


def window(screen_id: int, venue_id: int, capacity: int, day: int = 0) -> ScreenWindow:
    start = DAY + timedelta(days=day, hours=10)
    return ScreenWindow(screen_id, venue_id, capacity, start, start + timedelta(hours=14))


def test_greedy_schedules_small_problem_without_violations():
    problem = Problem(
        films=[FilmRequest(film_id=i, runtime_min=100, screenings=2, expected_demand=150)
               for i in range(1, 6)],
        windows=[window(s, 1, 200, d) for s in (1, 2) for d in range(3)],
    )
    schedule = get_solver("greedy").solve(problem)
    assert validate(schedule, problem) == []
    assert schedule.unscheduled == {}
    assert len(schedule.assignments) == 10


def test_same_film_respects_min_gap_and_daily_limit():
    problem = Problem(
        films=[FilmRequest(film_id=1, runtime_min=90, screenings=3)],
        windows=[window(s, 1, 200, 0) for s in (1, 2, 3)],  # one day only
    )
    schedule = get_solver("greedy").solve(problem)
    assert len(schedule.assignments) == 1
    assert schedule.unscheduled == {1: 2}
    assert validate(schedule, problem) == []


def test_fixed_screenings_are_kept_and_counted():
    start = DAY + timedelta(hours=20)
    fixed = Assignment(1, 1, 1, 200, start, start + timedelta(minutes=120))
    problem = Problem(
        films=[FilmRequest(film_id=1, runtime_min=120, screenings=2)],
        windows=[window(1, 1, 200, d) for d in range(2)],
        fixed=[fixed],
    )
    schedule = get_solver("greedy").solve(problem)
    assert fixed in schedule.assignments
    assert len(schedule.assignments) == 2
    assert validate(schedule, problem) == []


def test_allowed_venues_are_respected():
    problem = Problem(
        films=[FilmRequest(film_id=1, runtime_min=90, screenings=1,
                           allowed_venue_ids=frozenset({2}))],
        windows=[window(1, 1, 1000), window(2, 2, 100)],
    )
    schedule = get_solver("greedy").solve(problem)
    assert [a.venue_id for a in schedule.assignments] == [2]


def test_validator_catches_overlap_with_changeover():
    rules = Rules(changeover_min=20)
    problem = Problem(
        films=[FilmRequest(film_id=i, runtime_min=60, screenings=1) for i in (1, 2)],
        windows=[window(1, 1, 200)],
        rules=rules,
    )
    t = DAY + timedelta(hours=12)
    schedule = Schedule(assignments=[
        Assignment(1, 1, 1, 200, t, t + timedelta(minutes=60)),
        # starts 10 min after the first ends: inside the 20-min changeover
        Assignment(2, 1, 1, 200, t + timedelta(minutes=70), t + timedelta(minutes=130)),
    ])
    codes = {v.code for v in validate(schedule, problem)}
    assert "screen_overlap" in codes


def test_validator_catches_slot_outside_window():
    problem = Problem(films=[FilmRequest(film_id=1, runtime_min=60, screenings=1)],
                      windows=[window(1, 1, 200)])
    t = DAY + timedelta(hours=5)  # before the 10:00 opening
    schedule = Schedule(assignments=[Assignment(1, 1, 1, 200, t, t + timedelta(hours=1))])
    assert {v.code for v in validate(schedule, problem)} == {"outside_window"}


def test_greedy_on_synthetic_festival_is_valid():
    problem = festival_to_problem(generate_festival(n_films=60, days=5, seed=1))
    schedule = get_solver("greedy").solve(problem)
    assert validate(schedule, problem) == []
    metrics = evaluate(schedule, problem)
    assert metrics.screenings_scheduled > 0
    assert 0 < metrics.expected_occupancy <= 1
