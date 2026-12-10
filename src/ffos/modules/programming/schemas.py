from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from ffos.core.crud import ReadModel
from ffos.modules.catalogue.models import FilmStatus
from ffos.modules.programming.models import ScreeningStatus
from ffos.scheduling import Assignment, Rules, ScheduleMetrics, Violation


class ScreeningCreate(BaseModel):
    film_id: int
    screen_id: int
    starts_at: datetime
    ends_at: datetime
    extra_min: int = Field(0, ge=0)
    status: ScreeningStatus = ScreeningStatus.PLANNED
    is_premiere: bool = False

    @model_validator(mode="after")
    def check_order(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be after starts_at")
        return self


class ScreeningRead(ScreeningCreate, ReadModel):
    id: int


class ScheduleRunIn(BaseModel):
    solver: str = "greedy"
    rules: Rules = Field(default_factory=Rules)
    film_statuses: list[FilmStatus] = Field(default_factory=lambda: [FilmStatus.SELECTED])
    replace_planned: bool = Field(
        True, description="Ignore existing PLANNED screenings (CONFIRMED are always kept)."
    )
    commit: bool = Field(False, description="Persist the result as PLANNED screenings.")


class ScheduleRunOut(BaseModel):
    solver: str
    runtime_ms: int
    metrics: ScheduleMetrics
    assignments: list[Assignment]
    unscheduled: dict[int, int]
    violations: list[Violation]
    committed: bool
