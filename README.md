# Film Festival OS

An end-to-end platform for organising and programming film festivals: from the first
submission to the last screening's box-office figures.

- **Catalogue**: film submissions, programme sections, film metadata
- **Selection**: selection committees, jury scoring, decisions and awards
- **Venues**: venues, screens (capacity, formats), availability windows
- **Programming**: screenings and an automatic **scheduling engine**
- **Ticketing**: seat availability, purchases, simulated box office
- **Accreditation**: press/industry badges and clash-free industry meetings
- **Finance**: planned vs actual budget
- **Analytics**: occupancy, pipeline and budget overview

> Status: **foundation (v0.1)**. The architecture, data model, API and a working baseline
> scheduler are in place; most modules have a `TODO` list at the bottom of their router.

## The hard problem: scheduling

Place hundreds of films across multiple venues and screens over several days while
respecting availability, runtimes, audience demand and programming rules.

The engine lives in [`src/ffos/scheduling`](src/ffos/scheduling) and is **pure Python with
no database dependency**, so solvers can be developed and benchmarked in isolation:

| File | Role |
| --- | --- |
| `domain.py` | `Problem` (films, screen windows, rules, fixed screenings) → `Schedule` |
| `constraints.py` | Hard constraints + `validate()`, an independent checker for any solver's output |
| `objective.py` | Soft objective (demand served, empty seats, prime time, venue spread) and metrics |
| `solvers/greedy.py` | Baseline solver: highest-priority films first, best feasible slot each |
| `solvers/__init__.py` | Solver registry; add new solvers here to expose them in the API |

**Hard constraints** (today): screen availability windows; no overlap on a screen,
including changeover time; minimum gap between screenings of the same film; max screenings
per film per day; allowed venues per film; earliest/latest times per film; locked
(`confirmed`) screenings are kept and counted.

**Soft objective**: serve as much expected demand as possible, avoid oversized rooms,
give prime time to high-demand films, spread a film across venues.

Baseline on synthetic festivals (8 days, 11 screens, `scripts/benchmark_scheduler.py`):

| films | screenings placed | demand coverage | expected occupancy | violations | time |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 219 / 219 | 97.8% | 83.2% | 0 | ~2–4 s |
| 200 | 439 / 439 | 98.4% | 81.1% | 0 | ~6 s |
| 300 | 650 / 665 | 97.9% | 68.1% | 0 | ~8 s |

Ideas for next solvers: local search / simulated annealing on top of greedy, a CP-SAT
model (OR-Tools), demand-aware repeats (second screening only if the first sells out),
audience-overlap constraints (don't clash two films the same audience wants to see),
guest availability for Q&As, travel time between venues.

## Quick start

Requires Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

python scripts/seed.py --films 150 --reset    # synthetic festival into ./ffos.db
uvicorn --factory ffos.main:create_app --reload
```

Open http://127.0.0.1:8000/docs, then try:

1. `POST /programming/schedule` with `{"commit": true}` to build the programme
2. `POST /ticketing/simulate` to simulate the box office
3. `GET /analytics/overview`

Tests, lint and the solver benchmark:

```bash
pytest
ruff check .
python scripts/benchmark_scheduler.py --films 100 200 300
```

## Project layout

```
src/ffos/
  main.py              app factory (FastAPI)
  core/                settings, database, generic CRUD router builder
  modules/<domain>/    models.py · schemas.py · router.py (· service.py)
  scheduling/          the scheduling engine (no DB dependency)
  simulation/          demand model, synthetic festival generator
scripts/               seed.py, benchmark_scheduler.py
tests/
```

Each domain module is self-contained. To add one: create `modules/<name>/` with models,
schemas and a router, import its models in `ffos/models.py`, and add its router to
`ROUTERS` in `main.py`. Simple resources can use `core.crud.crud_router` and only write
custom endpoints for real business logic.

## Technical notes

- **Stack**: FastAPI, SQLAlchemy 2.0, Pydantic v2. SQLite by default; set
  `FFOS_DATABASE_URL` (see `.env.example`) for PostgreSQL.
- **Time**: all datetimes are naive, festival-local time.
- **Schema changes**: tables are created on startup; Alembic migrations are a TODO.
- **Auth**: none yet. Roles (programmer, juror, press, box office) are a TODO.
- **Ticketing** is a simulation: purchases are not safe under concurrency yet.

## License

[MIT](LICENSE)
