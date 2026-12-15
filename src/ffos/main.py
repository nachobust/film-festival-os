"""Application factory. Run with:  uvicorn --factory ffos.main:create_app --reload"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from sqlalchemy.orm import sessionmaker

import ffos.models  # noqa: F401  (registers all tables)
from ffos import __version__
from ffos.core.config import Settings
from ffos.core.db import Base, make_engine
from ffos.modules.accreditation.router import router as accreditation
from ffos.modules.analytics.router import router as analytics
from ffos.modules.catalogue.router import router as catalogue
from ffos.modules.finance.router import router as finance
from ffos.modules.programming.router import router as programming
from ffos.modules.selection.router import router as selection
from ffos.modules.ticketing.router import router as ticketing
from ffos.modules.venues.router import router as venues

STATIC = Path(__file__).parent / "static"

ROUTERS = [catalogue, selection, venues, programming, ticketing, accreditation, finance,
           analytics]


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = make_engine(settings.database_url)
    # TODO: replace with Alembic migrations once the schema settles.
    Base.metadata.create_all(engine)

    app = FastAPI(
        title="Film Festival OS",
        version=__version__,
        description="Submissions, selection, programming, ticketing, accreditation, "
                    "budgets and analytics for film festivals.",
        debug=settings.debug,
    )
    app.state.engine = engine
    app.state.sessionmaker = sessionmaker(engine, expire_on_commit=False)

    for router in ROUTERS:
        app.include_router(router)

    @app.get("/", include_in_schema=False)
    def programme_board():
        """Visual demo: the programme as a timeline per screen and day."""
        return FileResponse(STATIC / "demo.html")

    @app.get("/health", tags=["meta"])
    def health():
        return {"status": "ok", "version": __version__}

    return app
