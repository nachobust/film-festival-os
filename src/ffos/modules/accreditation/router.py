from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ffos.core.crud import crud_router, get_or_404
from ffos.core.db import get_session
from ffos.modules.accreditation import schemas
from ffos.modules.accreditation.models import (
    Accreditation,
    AccreditationStatus,
    Meeting,
    MeetingStatus,
)

router = APIRouter(prefix="/accreditation", tags=["accreditation"])

router.include_router(
    crud_router(
        model=Accreditation,
        path="accreditations",
        create_schema=schemas.AccreditationCreate,
        read_schema=schemas.AccreditationRead,
    )
)
# Meetings are created through the endpoint below, which checks for clashes.
router.include_router(
    crud_router(
        model=Meeting,
        path="meetings",
        create_schema=schemas.MeetingCreate,
        read_schema=schemas.MeetingRead,
        ops=frozenset({"list", "get", "delete"}),
    )
)

ACTIVE = (MeetingStatus.REQUESTED, MeetingStatus.ACCEPTED)


@router.post("/meetings", response_model=schemas.MeetingRead, status_code=201)
def request_meeting(payload: schemas.MeetingCreate, session: Session = Depends(get_session)):
    people = [get_or_404(session, Accreditation, i) for i in (payload.requester_id,
                                                              payload.invitee_id)]
    if any(p.status != AccreditationStatus.APPROVED for p in people):
        raise HTTPException(409, "both participants need an approved accreditation")
    ids = (payload.requester_id, payload.invitee_id)
    clash = session.scalars(
        select(Meeting).where(
            Meeting.status.in_(ACTIVE),
            or_(Meeting.requester_id.in_(ids), Meeting.invitee_id.in_(ids)),
            Meeting.starts_at < payload.ends_at,
            Meeting.ends_at > payload.starts_at,
        )
    ).first()
    if clash:
        raise HTTPException(409, f"clashes with meeting {clash.id}")
    meeting = Meeting(**payload.model_dump())
    session.add(meeting)
    session.commit()
    session.refresh(meeting)
    return meeting


@router.post("/meetings/{meeting_id}/status", response_model=schemas.MeetingRead)
def set_meeting_status(
    meeting_id: int, payload: schemas.MeetingStatusIn, session: Session = Depends(get_session)
):
    meeting = get_or_404(session, Meeting, meeting_id)
    meeting.status = payload.status
    session.commit()
    session.refresh(meeting)
    return meeting


# TODO: badge generation, meeting-slot matchmaking (industry market), avoid clashes
# with screenings a person is attending, access levels per category.
