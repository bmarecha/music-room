from datetime import UTC, datetime, timedelta

from httpx import AsyncClient

from app.api.routes.tracks import Keep_playable_tracks

API = "/api/v1"
TRACK = {"id": "3135556", "title": "Harder", "artist": "Daft Punk", "duration_ms": 224000}
PLACE = {"latitude": 48.8966, "longitude": 2.3185, "geo_radius_meters": 200}


async def Register_user(client: AsyncClient, name: str) -> dict:
    response = await client.post(
        f"{API}/auth/register",
        json={"email": f"{name}@test.com", "password": "Password123!", "public_name": name},
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def User_id(client: AsyncClient, headers: dict) -> int:
    response = await client.get(f"{API}/users/me", headers=headers)
    return response.json()["id"]


async def Create_event(client: AsyncClient, headers: dict, **fields) -> int:
    response = await client.post(
        f"{API}/events", json={"title": "Party", **fields}, headers=headers
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def Vote(client: AsyncClient, event_id: int, headers: dict, **position):
    body = {"track_id": TRACK["id"], "track": TRACK, **position}
    return await client.post(f"{API}/events/{event_id}/votes", json=body, headers=headers)


async def Invite(client: AsyncClient, event_id: int, host: dict, guest: dict):
    body = {"user_id": await User_id(client, guest)}
    return await client.post(f"{API}/events/{event_id}/invitations", json=body, headers=host)


def Time_window(start_hours: int, end_hours: int) -> dict:
    now = datetime.now(UTC)
    start = now + timedelta(hours=start_hours)
    end = now + timedelta(hours=end_hours)
    return {"start_time": start.isoformat(), "end_time": end.isoformat()}


async def Test_private_event_is_only_seen_by_invited_users(client: AsyncClient):
    host = await Register_user(client, "host")
    guest = await Register_user(client, "guest")
    stranger = await Register_user(client, "stranger")
    event_id = await Create_event(client, host, visibility="private")

    assert (await Invite(client, event_id, host, guest)).status_code == 201
    assert (await client.get(f"{API}/events/{event_id}", headers=guest)).status_code == 200
    assert (await client.get(f"{API}/events/{event_id}", headers=stranger)).status_code == 404
    listed = (await client.get(f"{API}/events", headers=stranger)).json()
    assert event_id not in [event["id"] for event in listed]
    assert (await Vote(client, event_id, stranger)).status_code == 404


async def Test_only_host_can_invite(client: AsyncClient):
    host = await Register_user(client, "host")
    guest = await Register_user(client, "guest")
    event_id = await Create_event(client, host)

    assert (await Invite(client, event_id, guest, host)).status_code == 403


async def Test_invited_only_license_blocks_strangers(client: AsyncClient):
    host = await Register_user(client, "host")
    guest = await Register_user(client, "guest")
    stranger = await Register_user(client, "stranger")
    event_id = await Create_event(client, host, license_restriction="invited_only")
    await Invite(client, event_id, host, guest)

    assert (await Vote(client, event_id, stranger)).status_code == 403
    assert (await Vote(client, event_id, guest)).status_code == 201
    assert (await Vote(client, event_id, host)).status_code == 201


async def Test_location_license_needs_place_and_time(client: AsyncClient):
    host = await Register_user(client, "host")
    response = await client.post(
        f"{API}/events",
        json={"title": "Party", "license_restriction": "location_time_restricted"},
        headers=host,
    )
    assert response.status_code == 422


async def Test_location_license_checks_position(client: AsyncClient):
    host = await Register_user(client, "host")
    rules = {"license_restriction": "location_time_restricted", **PLACE, **Time_window(-1, 1)}
    event_id = await Create_event(client, host, **rules)

    assert (await Vote(client, event_id, host)).status_code == 403
    far = await Vote(client, event_id, host, latitude=48.85, longitude=2.35)
    assert far.status_code == 403
    near = await Vote(client, event_id, host, latitude=48.8970, longitude=2.3190)
    assert near.status_code == 201


async def Test_location_license_checks_time(client: AsyncClient):
    host = await Register_user(client, "host")
    rules = {"license_restriction": "location_time_restricted", **PLACE, **Time_window(1, 2)}
    event_id = await Create_event(client, host, **rules)

    response = await Vote(client, event_id, host, latitude=48.8966, longitude=2.3185)
    assert response.status_code == 403


def Test_search_keeps_only_playable_tracks():
    item = {"title": "One", "user": {"name": "A"}, "duration": 200, "is_streamable": True}
    items = [
        {**item, "id": "ok"},
        {**item, "id": "empty", "duration": 0},
        {**item, "id": "gated", "is_stream_gated": True},
        {**item, "id": "deleted", "is_delete": True},
    ]

    tracks = Keep_playable_tracks(items)

    assert [track.id for track in tracks] == ["ok"]
    assert tracks[0].duration_ms == 200000
