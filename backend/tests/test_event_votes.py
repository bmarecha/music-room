import asyncio

from httpx import AsyncClient

from app.core.security import create_access_token

API = "/api/v1"
VOTERS = 30


def h(user_id: int) -> dict:
    return {"Authorization": f"Bearer {create_access_token(user_id)}"}


async def create_event(client: AsyncClient, host_id: int) -> int:
    response = await client.post(
        f"{API}/events", json={"title": "Concurrency"}, headers=h(host_id)
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def vote(client: AsyncClient, event_id: int, user_id: int, track: dict, value: int = 1):
    return await client.post(
        f"{API}/events/{event_id}/votes",
        json={"track_id": track["id"], "vote_value": value, "track": track},
        headers=h(user_id),
    )


async def score_of(
    client: AsyncClient, event_id: int, user_id: int, track_id: str
) -> int:
    url = f"{API}/events/{event_id}/tracks"
    response = await client.get(url, headers=h(user_id))
    assert response.status_code == 200, response.text
    return next(item["score"] for item in response.json() if item["track"]["id"] == track_id)


async def test_many_users_vote_on_same_new_track(client, user_ids, new_track):
    track = new_track()
    event_id = await create_event(client, user_ids[0])

    responses = await asyncio.gather(*(vote(client, event_id, uid, track) for uid in user_ids))

    assert all(r.status_code == 201 for r in responses), [r.text for r in responses if r.status_code != 201]
    assert await score_of(client, event_id, user_ids[0], track["id"]) == VOTERS


async def test_same_user_voting_concurrently_counts_once(client, user_ids, new_track):
    track = new_track()
    event_id = await create_event(client, user_ids[0])

    responses = await asyncio.gather(*(vote(client, event_id, user_ids[0], track) for _ in range(20)))

    assert all(r.status_code == 201 for r in responses)
    assert await score_of(client, event_id, user_ids[0], track["id"]) == 1


async def test_changing_a_vote_replaces_the_previous_one(client, user_ids, new_track):
    track = new_track()
    event_id = await create_event(client, user_ids[0])

    await vote(client, event_id, user_ids[0], track, value=1)
    await vote(client, event_id, user_ids[0], track, value=-1)

    assert await score_of(client, event_id, user_ids[0], track["id"]) == -1


async def test_mixed_up_and_down_votes(client, user_ids, new_track):
    track = new_track()
    event_id = await create_event(client, user_ids[0])

    values = [1 if i % 3 else -1 for i in range(VOTERS)]
    await asyncio.gather(
        *(vote(client, event_id, uid, track, value) for uid, value in zip(user_ids, values))
    )

    assert await score_of(client, event_id, user_ids[0], track["id"]) == sum(values)


async def next_track(client: AsyncClient, event_id: int, user_id: int, current: str | None):
    return await client.post(
        f"{API}/events/{event_id}/next", json={"current_track_id": current}, headers=h(user_id)
    )


async def test_most_voted_track_is_played_first(client, user_ids, new_track):
    host, guest = user_ids[0], user_ids[1]
    first, second = new_track(), new_track()
    event_id = await create_event(client, host)
    await vote(client, event_id, host, second)
    await vote(client, event_id, host, first)
    await vote(client, event_id, guest, first)

    playing = (await next_track(client, event_id, host, None)).json()["current_track"]
    assert playing["id"] == first["id"]
    queue = (await client.get(f"{API}/events/{event_id}/tracks", headers=h(host))).json()
    assert [item["track"]["id"] for item in queue] == [second["id"]]

    playing = (await next_track(client, event_id, host, first["id"])).json()["current_track"]
    assert playing["id"] == second["id"]
    assert (await next_track(client, event_id, host, second["id"])).json()["current_track"] is None


async def test_played_track_cannot_be_voted_again(client, user_ids, new_track):
    host = user_ids[0]
    track = new_track()
    event_id = await create_event(client, host)
    await vote(client, event_id, host, track)
    await next_track(client, event_id, host, None)

    assert (await vote(client, event_id, user_ids[1], track)).status_code == 409


async def test_concurrent_next_skips_only_one_track(client, user_ids, new_track):
    host = user_ids[0]
    tracks = [new_track() for _ in range(4)]
    event_id = await create_event(client, host)
    for track in tracks:
        await vote(client, event_id, host, track)
    await next_track(client, event_id, host, None)

    responses = await asyncio.gather(
        *(next_track(client, event_id, host, tracks[0]["id"]) for _ in range(10))
    )

    assert {r.json()["current_track"]["id"] for r in responses} == {tracks[1]["id"]}


async def test_only_host_plays_next(client, user_ids, new_track):
    event_id = await create_event(client, user_ids[0])
    await vote(client, event_id, user_ids[0], new_track())

    assert (await next_track(client, event_id, user_ids[1], None)).status_code == 403


async def test_ranking_shows_my_vote(client, user_ids, new_track):
    host, guest = user_ids[0], user_ids[1]
    track = new_track()
    event_id = await create_event(client, host)
    await vote(client, event_id, host, track, value=1)
    await vote(client, event_id, guest, track, value=-1)

    url = f"{API}/events/{event_id}/tracks"
    assert (await client.get(url, headers=h(host))).json()[0]["my_vote"] == 1
    assert (await client.get(url, headers=h(guest))).json()[0]["my_vote"] == -1
