import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.track import TrackCreate

router = APIRouter(prefix="/tracks", tags=["tracks"])

DEEZER_SEARCH_URL = "https://api.deezer.com/search"


async def Fetch_deezer_results(query: str) -> list[dict]:
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get(DEEZER_SEARCH_URL, params={"q": query, "limit": 20})
            response.raise_for_status()
    except httpx.HTTPError as error:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Track search is unavailable") from error
    return response.json().get("data", [])


def To_track(item: dict) -> TrackCreate:
    return TrackCreate(
        id=str(item["id"]),
        title=item["title"],
        artist=item["artist"]["name"],
        album=item["album"]["title"],
        duration_ms=item["duration"] * 1000,
    )


def Keep_playable_tracks(items: list[dict]) -> list[TrackCreate]:
    tracks = []
    for item in items:
        if item["duration"] > 0:
            tracks.append(To_track(item))
    return tracks


@router.get("/search", response_model=list[TrackCreate])
async def Search_tracks(
    q: str = Query(min_length=1, max_length=100), user: User = Depends(get_current_user)
) -> list[TrackCreate]:
    items = await Fetch_deezer_results(q)
    return Keep_playable_tracks(items)
