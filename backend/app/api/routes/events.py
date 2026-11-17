from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.event import (
    Event,
    EventInvitation,
    EventInvitationStatus,
    EventVisibility,
    EventVote,
)
from app.models.track import Track
from app.models.user import User
from app.schemas.event import (
    EventCreate,
    EventRead,
    EventVoteCreate,
    EventVoteRead,
    TrackScore,
)

router = APIRouter(prefix="/events", tags=["track-vote"])

async def get_event_or_404(db: AsyncSession, event_id: int) -> Event:
    event = await db.get(Event, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    return event


async def Is_invited(db: AsyncSession, event: Event, user_id: int) -> bool:
    if event.host_id == user_id:
        return True
    invitation = await db.get(EventInvitation, (event.id, user_id))
    if invitation is None:
        return False
    return invitation.status != EventInvitationStatus.declined


async def Check_user_can_see_event(db: AsyncSession, event: Event, user_id: int) -> None:
    if event.visibility == EventVisibility.public:
        return
    if not await Is_invited(db, event, user_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")


async def Get_visible_event(db: AsyncSession, event_id: int, user_id: int) -> Event:
    event = await get_event_or_404(db, event_id)
    await Check_user_can_see_event(db, event, user_id)
    return event


def Visible_events_query(user_id: int):
    invited_event_ids = select(EventInvitation.event_id).where(
        EventInvitation.user_id == user_id,
        EventInvitation.status != EventInvitationStatus.declined,
    )
    is_visible = or_(
        Event.visibility == EventVisibility.public,
        Event.host_id == user_id,
        Event.id.in_(invited_event_ids),
    )
    return select(Event).where(is_visible).order_by(Event.id)


@router.post("", response_model=EventRead, status_code=status.HTTP_201_CREATED)
async def create_event(
    data: EventCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Event:
    event = Event(host_id=user.id, **data.model_dump())
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event


@router.get("", response_model=list[EventRead])
async def list_events(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> list[Event]:
    result = await db.execute(Visible_events_query(user.id))
    return list(result.scalars().all())


@router.get("/{event_id}", response_model=EventRead)
async def read_event(
    event_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> Event:
    return await Get_visible_event(db, event_id, user.id)


@router.post(
    "/{event_id}/votes",
    response_model=EventVoteRead,
    status_code=status.HTTP_201_CREATED,
)
async def vote(
    event_id: int,
    data: EventVoteCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> EventVote:
    await get_event_or_404(db, event_id)

    if data.track is not None:
        if data.track.id != data.track_id:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "track.id must match track_id")
        # Atomic: two users voting on a new track at the same time cannot collide.
        await db.execute(
            insert(Track)
            .values(**data.track.model_dump())
            .on_conflict_do_nothing(index_elements=["id"])
        )
    elif await db.get(Track, data.track_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown track: send its metadata in 'track'")

    # Atomic upsert: one row per (event, track, user), a new vote replaces the previous one.
    stmt = (
        insert(EventVote)
        .values(
            event_id=event_id,
            track_id=data.track_id,
            user_id=user.id,
            vote_value=data.vote_value,
        )
        .on_conflict_do_update(
            index_elements=["event_id", "track_id", "user_id"],
            set_={"vote_value": data.vote_value, "voted_at": func.now()},
        )
        .returning(EventVote)
    )
    result = await db.execute(stmt)
    event_vote = result.scalar_one()
    await db.commit()
    return event_vote


@router.get("/{event_id}/tracks", response_model=list[TrackScore])
async def ranking(
    event_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> list[TrackScore]:
    await Get_visible_event(db, event_id, user.id)

    # The score is computed on read, so concurrent votes can never corrupt it.
    score = func.sum(EventVote.vote_value)
    result = await db.execute(
        select(Track, score)
        .join(EventVote, EventVote.track_id == Track.id)
        .where(EventVote.event_id == event_id)
        .group_by(Track.id)
        .order_by(score.desc(), func.min(EventVote.voted_at), Track.id)
    )
    return [TrackScore(track=track, score=total) for track, total in result.all()]
