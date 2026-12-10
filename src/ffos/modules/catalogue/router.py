from fastapi import APIRouter

from ffos.core.crud import crud_router
from ffos.modules.catalogue import schemas
from ffos.modules.catalogue.models import Film, Section, Submission

router = APIRouter(prefix="/catalogue", tags=["catalogue"])

router.include_router(
    crud_router(
        model=Section,
        path="sections",
        create_schema=schemas.SectionCreate,
        read_schema=schemas.SectionRead,
    )
)
router.include_router(
    crud_router(
        model=Film,
        path="films",
        create_schema=schemas.FilmCreate,
        read_schema=schemas.FilmRead,
    )
)
router.include_router(
    crud_router(
        model=Submission,
        path="submissions",
        create_schema=schemas.SubmissionCreate,
        read_schema=schemas.SubmissionRead,
    )
)

# TODO: search/filter films (by section, status, country), submission intake form,
# bulk import (CSV), duplicate detection.
