from fastapi import APIRouter

from ffos.core.crud import crud_router
from ffos.modules.venues import schemas
from ffos.modules.venues.models import Screen, ScreenAvailability, Venue

router = APIRouter(prefix="/venues", tags=["venues"])

router.include_router(
    crud_router(
        model=Venue, path="venues", create_schema=schemas.VenueCreate,
        read_schema=schemas.VenueRead,
    )
)
router.include_router(
    crud_router(
        model=Screen, path="screens", create_schema=schemas.ScreenCreate,
        read_schema=schemas.ScreenRead,
    )
)
router.include_router(
    crud_router(
        model=ScreenAvailability, path="availability",
        create_schema=schemas.AvailabilityCreate, read_schema=schemas.AvailabilityRead,
    )
)

# TODO: travel time between venues, venue costs (feed finance), technical
# capabilities matching (35mm, 3D, Dolby Atmos) against film requirements.
