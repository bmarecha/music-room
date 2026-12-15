import math
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status, WebSocket, WebSocketDisconnect
from sqlalchemy import case, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db, get_user_from_token
from app.models.event import (
    Event,
    EventInvitation,
    EventInvitationStatus,
    EventLicenseRestriction,
    EventPlayedTrack,
    EventVisibility,
    EventVote,
)
from app.models.track import Track
from app.models.user import User
from app.schemas.event import (
    EventCreate,
    EventInvitationCreate,
    EventInvitationRead,
    EventNextRequest,
    EventRead,
    EventVoteCreate,
    EventVoteRead,
    TrackScore,
)

import asyncio

from app.core.realtime import event_rooms

router = APIRouter(prefix="/events", tags=["track-vote"])

EARTH_RADIUS_METERS = 6_371_000


async def get_event_or_404(db: AsyncSession, event_id: int) -> Event:
    event = await db.get(Event, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    return event


def As_utc(moment: datetime) -> datetime:
    if moment.tzinfo is None:
        return moment.replace(tzinfo=UTC)
    return moment


def Is_inside_time_window(event: Event) -> bool:
    now = datetime.now(UTC)
    if now < As_utc(event.start_time):
        return False
    return now <= As_utc(event.end_time)


def Distance_in_meters(event: Event, latitude: float, longitude: float) -> float:
    event_latitude = math.radians(float(event.latitude))
    user_latitude = math.radians(latitude)
    delta_latitude = user_latitude - event_latitude
    delta_longitude = math.radians(longitude - float(event.longitude))
    a = math.sin(delta_latitude / 2) ** 2
    a += math.cos(event_latitude) * math.cos(user_latitude) * math.sin(delta_longitude / 2) ** 2
    return 2 * EARTH_RADIUS_METERS * math.asin(math.sqrt(a))


def Is_inside_area(event: Event, latitude: float | None, longitude: float | None) -> bool:
    if latitude is None or longitude is None:
        return False
    return Distance_in_meters(event, latitude, longitude) <= event.geo_radius_meters


def Check_location_rules_are_complete(data: EventCreate) -> None:
    if data.license_restriction != EventLicenseRestriction.location_time_restricted:
        return
    rules = [data.latitude, data.longitude, data.geo_radius_meters, data.start_time, data.end_time]
    if None in rules:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Place, radius and time window are required"
        )
    if data.start_time >= data.end_time:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "The event must end after it starts"
        )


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


async def Check_user_is_invited(db: AsyncSession, event: Event, user_id: int) -> None:
    if not await Is_invited(db, event, user_id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only invited users can vote")


def Check_user_is_in_place_and_time(event: Event, data: EventVoteCreate) -> None:
    if not Is_inside_time_window(event):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Voting is closed at this time")
    if not Is_inside_area(event, data.latitude, data.longitude):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You must be at the event place to vote")


async def Check_user_can_vote(
    db: AsyncSession, event: Event, user_id: int, data: EventVoteCreate
) -> None:
    await Check_user_can_see_event(db, event, user_id)
    if event.license_restriction == EventLicenseRestriction.invited_only:
        await Check_user_is_invited(db, event, user_id)
    if event.license_restriction == EventLicenseRestriction.location_time_restricted:
        Check_user_is_in_place_and_time(event, data)


async def Get_visible_event(db: AsyncSession, event_id: int, user_id: int) -> Event:
    event = await get_event_or_404(db, event_id)
    await Check_user_can_see_event(db, event, user_id)
    return event


async def Get_hosted_event(db: AsyncSession, event_id: int, user_id: int) -> Event:
    event = await get_event_or_404(db, event_id)
    if event.host_id != user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the host can do this")
    return event


async def Check_track_is_still_queued(db: AsyncSession, event: Event, track_id: str) -> None:
    played = await db.get(EventPlayedTrack, (event.id, track_id))
    if played is not None or event.current_track_id == track_id:
        raise HTTPException(status.HTTP_409_CONFLICT, "This track has already been played")


def Queue_query(event: Event, user_id: int):
    """Tracks waiting to be played, most voted first, then the earliest suggested."""
    played_ids = select(EventPlayedTrack.track_id).where(EventPlayedTrack.event_id == event.id)
    score = func.sum(EventVote.vote_value)
    my_vote = func.sum(case((EventVote.user_id == user_id, EventVote.vote_value), else_=0))
    query = (
        select(Track, score, my_vote)
        .join(EventVote, EventVote.track_id == Track.id)
        .where(EventVote.event_id == event.id, Track.id.not_in(played_ids))
        .group_by(Track.id)
        .order_by(score.desc(), func.min(EventVote.voted_at), Track.id)
    )
    if event.current_track_id is not None:
        query = query.where(Track.id != event.current_track_id)
    return query


async def Check_user_exists(db: AsyncSession, user_id: int) -> None:
    if await db.get(User, user_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")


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


async def Save_invitation(db: AsyncSession, event_id: int, user_id: int) -> EventInvitation:
    result = await db.execute(
        insert(EventInvitation)
        .values(event_id=event_id, user_id=user_id)
        .on_conflict_do_update(
            index_elements=["event_id", "user_id"],
            set_={"status": EventInvitationStatus.pending},
        )
        .returning(EventInvitation)
    )
    invitation = result.scalar_one()
    await db.commit()
    await event_rooms.notify(event_id)
    return invitation


@router.post("", response_model=EventRead, status_code=status.HTTP_201_CREATED)
async def create_event(
    data: EventCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Event:
    Check_location_rules_are_complete(data)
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


@router.get("/{event_id}/invitations", response_model=list[EventInvitationRead])
async def List_event_invitations(
    event_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> list[EventInvitation]:
    await Get_visible_event(db, event_id, user.id)
    result = await db.execute(select(EventInvitation).where(EventInvitation.event_id == event_id))
    return list(result.scalars().all())


@router.post(
    "/{event_id}/invitations",
    response_model=EventInvitationRead,
    status_code=status.HTTP_201_CREATED,
)
async def Invite_user_to_event(
    event_id: int,
    data: EventInvitationCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> EventInvitation:
    await Get_hosted_event(db, event_id, user.id)
    await Check_user_exists(db, data.user_id)
    return await Save_invitation(db, event_id, data.user_id)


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
    event = await get_event_or_404(db, event_id)
    await Check_user_can_vote(db, event, user.id, data)
    await Check_track_is_still_queued(db, event, data.track_id)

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
    await event_rooms.notify(event_id)
    return event_vote


@router.get("/{event_id}/tracks", response_model=list[TrackScore])
async def ranking(
    event_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> list[TrackScore]:
    """Return the queue of the event, most voted first."""
    event = await Get_visible_event(db, event_id, user.id)

    # The score is computed on read, so concurrent votes can never corrupt it.
    result = await db.execute(Queue_query(event, user.id))
    return [
        TrackScore(track=track, score=total, my_vote=mine) for track, total, mine in result.all()
    ]


@router.post("/{event_id}/next", response_model=EventRead)
async def Play_next_track(
    event_id: int,
    data: EventNextRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Event:
    """Mark the current track as played and start the most voted one (host only)."""
    # The row lock makes concurrent calls wait for each other.
    event = await db.scalar(select(Event).where(Event.id == event_id).with_for_update(of=Event))
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    if event.host_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the host can do this")

    # Already moved on (double tap, two devices...): do not skip a second track.
    if event.current_track_id != data.current_track_id:
        return event

    if event.current_track_id is not None:
        db.add(EventPlayedTrack(event_id=event.id, track_id=event.current_track_id))
        await db.flush()
        event.current_track_id = None

    next_row = (await db.execute(Queue_query(event, user.id).limit(1))).first()
    event.current_track_id = next_row[0].id if next_row else None
    await db.commit()
    await event_rooms.notify(event_id)
    await db.refresh(event, ["current_track_id", "current_track"])
    return event


@router.websocket("/{event_id}/ws")
async def Watch_event(websocket: WebSocket, event_id: int, db: AsyncSession = Depends(get_db)) -> None:
    await websocket.accept()
    try:
        message = await asyncio.wait_for(websocket.receive_json(), timeout=10)
        user = await get_user_from_token(message["token"], db)
        await Get_visible_event(db, event_id, user.id)
    except WebSocketDisconnect:
        return
    except (HTTPException, TimeoutError, ValueError, KeyError, TypeError):
        await websocket.close(code=1008)
        return
    finally:
        await db.close()   # ne pas garder une connexion DB ouverte pendant toute la soirée

    event_rooms.join(event_id, websocket)
    try:
        await websocket.send_json({"type": "ready"})
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        event_rooms.leave(event_id, websocket)