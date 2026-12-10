from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ffos.core.crud import crud_router, get_or_404
from ffos.core.db import get_session
from ffos.modules.catalogue.models import Film
from ffos.modules.catalogue.schemas import FilmRead
from ffos.modules.selection import schemas
from ffos.modules.selection.models import (
    Award,
    Committee,
    CommitteeMember,
    Evaluation,
    Recommendation,
)

router = APIRouter(prefix="/selection", tags=["selection"])

for model, path, create, read in [
    (Committee, "committees", schemas.CommitteeCreate, schemas.CommitteeRead),
    (CommitteeMember, "members", schemas.MemberCreate, schemas.MemberRead),
    (Evaluation, "evaluations", schemas.EvaluationCreate, schemas.EvaluationRead),
    (Award, "awards", schemas.AwardCreate, schemas.AwardRead),
]:
    router.include_router(
        crud_router(model=model, path=path, create_schema=create, read_schema=read)
    )


@router.get("/films/{film_id}/summary", response_model=schemas.FilmScoreSummary)
def film_score_summary(film_id: int, session: Session = Depends(get_session)):
    """Aggregate all evaluations of a film. Weighting/normalisation per member is a TODO."""
    get_or_404(session, Film, film_id)
    evals = session.scalars(select(Evaluation).where(Evaluation.film_id == film_id)).all()
    counts = Counter(e.recommendation for e in evals)
    return schemas.FilmScoreSummary(
        film_id=film_id,
        evaluations=len(evals),
        mean_score=round(sum(e.score for e in evals) / len(evals), 2) if evals else None,
        recommendations={r: counts.get(r, 0) for r in Recommendation},
    )


@router.post("/films/{film_id}/decision", response_model=FilmRead)
def decide(film_id: int, payload: schemas.DecisionIn, session: Session = Depends(get_session)):
    """Record the committee's decision by moving the film to a new status."""
    film = get_or_404(session, Film, film_id)
    film.status = payload.status
    session.commit()
    session.refresh(film)
    return film


# TODO: reviewer assignment (balanced load, conflicts of interest), score normalisation
# across harsh/lenient reviewers, ranked-choice / Borda jury voting, award tie-breaks.
