import httpx
from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.api.deps import get_current_user
from app.core.config import settings
from app.models.user import User
from app.schemas.track import TrackCreate, TrackStream

router = APIRouter(prefix="/tracks", tags=["tracks"])

AUDIUS_API_URL = "https://api.audius.co/v1"


async def Fetch_audius_data(path: str, params: dict) -> list[dict] | str:
    # The key stays on the server: the app only ever talks to this API.
    headers = {"x-api-key": settings.audius_api_key} if settings.audius_api_key else {}
    try:
        async with httpx.AsyncClient(timeout=10, headers=headers) as client:
            response = await client.get(f"{AUDIUS_API_URL}{path}", params=params)
            response.raise_for_status()
    except httpx.HTTPError as error:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Audius is unavailable") from error
    return response.json()["data"]


def To_track(item: dict) -> TrackCreate:
    return TrackCreate(
        id=item["id"],
        title=item["title"][:255],
        artist=item["user"]["name"][:255],
        duration_ms=item["duration"] * 1000,
    )


def Is_playable(item: dict) -> bool:
    if item.get("is_delete") or item.get("is_stream_gated"):
        return False
    return bool(item.get("is_streamable")) and item["duration"] > 0


def Keep_playable_tracks(items: list[dict]) -> list[TrackCreate]:
    return [To_track(item) for item in items if Is_playable(item)]


@router.get("/search", response_model=list[TrackCreate])
async def Search_tracks(
    q: str = Query(min_length=1, max_length=100), user: User = Depends(get_current_user)
) -> list[TrackCreate]:
    """Search playable tracks on Audius."""
    items = await Fetch_audius_data("/tracks/search", {"query": q, "limit": 20})
    return Keep_playable_tracks(items)


@router.get("/{track_id}/stream", response_model=TrackStream)
async def Read_track_stream(
    track_id: str = Path(max_length=50, pattern="^[A-Za-z0-9]+$"),
    user: User = Depends(get_current_user),
) -> TrackStream:
    """Return a temporary URL the app can play."""
    url = await Fetch_audius_data(f"/tracks/{track_id}/stream", {"no_redirect": "true"})
    return TrackStream(url=url)
