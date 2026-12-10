from datetime import datetime

from pydantic import BaseModel, Field

from ffos.core.crud import ReadModel
from ffos.modules.catalogue.models import FilmStatus
from ffos.modules.selection.models import CommitteeKind, Recommendation


class CommitteeCreate(BaseModel):
    name: str
    kind: CommitteeKind
    section_id: int | None = None


class CommitteeRead(CommitteeCreate, ReadModel):
    id: int


class MemberCreate(BaseModel):
    committee_id: int
    name: str
    email: str | None = None
    role: str | None = None


class MemberRead(MemberCreate, ReadModel):
    id: int


class EvaluationCreate(BaseModel):
    film_id: int
    member_id: int
    score: float = Field(ge=0, le=10)
    recommendation: Recommendation
    comment: str | None = None


class EvaluationRead(EvaluationCreate, ReadModel):
    id: int
    created_at: datetime


class AwardCreate(BaseModel):
    name: str
    committee_id: int | None = None
    winner_film_id: int | None = None


class AwardRead(AwardCreate, ReadModel):
    id: int


class FilmScoreSummary(BaseModel):
    film_id: int
    evaluations: int
    mean_score: float | None
    recommendations: dict[Recommendation, int]


class DecisionIn(BaseModel):
    status: FilmStatus
