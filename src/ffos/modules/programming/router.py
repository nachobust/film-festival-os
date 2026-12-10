import time

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ffos.core.crud import crud_router
from ffos.core.db import get_session
from ffos.modules.programming import schemas, service
from ffos.modules.programming.models import Screening
from ffos.scheduling import SOLVERS, evaluate, get_solver, validate

router = APIRouter(prefix="/programming", tags=["programming"])

router.include_router(
    crud_router(
        model=Screening,
        path="screenings",
        create_schema=schemas.ScreeningCreate,
        read_schema=schemas.ScreeningRead,
    )
)


@router.get("/solvers", response_model=list[str])
def list_solvers():
    return sorted(SOLVERS)


@router.post("/schedule", response_model=schemas.ScheduleRunOut)
def run_scheduler(payload: schemas.ScheduleRunIn, session: Session = Depends(get_session)):
    """Build the problem from the database, solve it, and optionally save the result."""
    try:
        solver = get_solver(payload.solver)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e

    problem = service.build_problem(
        session, payload.rules, payload.film_statuses, payload.replace_planned
    )
    t0 = time.perf_counter()
    schedule = solver.solve(problem)
    runtime_ms = round((time.perf_counter() - t0) * 1000)
    violations = validate(schedule, problem)

    committed = False
    if payload.commit:
        if violations:
            raise HTTPException(409, "schedule has hard-constraint violations; not saved")
        service.commit_schedule(session, problem, schedule, payload.replace_planned)
        committed = True

    return schemas.ScheduleRunOut(
        solver=solver.name,
        runtime_ms=runtime_ms,
        metrics=evaluate(schedule, problem),
        assignments=sorted(schedule.assignments, key=lambda a: (a.starts_at, a.screen_id)),
        unscheduled=schedule.unscheduled,
        violations=violations,
        committed=committed,
    )


# TODO: validate manually created screenings against the same constraints, "what-if"
# runs (move one screening and re-solve locally), export programme (PDF/ICS/CSV).
