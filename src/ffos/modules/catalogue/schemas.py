from datetime import datetime

from pydantic import BaseModel, Field

from ffos.core.crud import ReadModel
from ffos.modules.catalogue.models import FilmStatus, PremiereStatus


class SectionCreate(BaseModel):
    name: str
    description: str | None = None


class SectionRead(SectionCreate, ReadModel):
    id: int


class FilmCreate(BaseModel):
    title: str
    original_title: str | None = None
    director: str
    country: str
    year: int = Field(ge=1888, le=2100)
    runtime_min: int = Field(gt=0, le=1000)
    language: str | None = None
    synopsis: str | None = None
    section_id: int | None = None
    status: FilmStatus = FilmStatus.SUBMITTED
    premiere_status: PremiereStatus = PremiereStatus.NONE
    screenings_requested: int = Field(2, ge=0, le=20)
    expected_demand: int | None = Field(None, ge=0)


class FilmRead(FilmCreate, ReadModel):
    id: int
    created_at: datetime


class SubmissionCreate(BaseModel):
    film_id: int
    submitter_name: str
    submitter_email: str
    fee_cents: int = Field(0, ge=0)
    notes: str | None = None


class SubmissionRead(SubmissionCreate, ReadModel):
    id: int
    submitted_at: datetime
