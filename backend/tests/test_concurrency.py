"""Stress the server with simultaneous requests from several users.

Each request gets its own DB session (see conftest), and asyncio.gather sends
them all at once, so they really compete for the same rows.
"""

import asyncio
import random

from httpx import AsyncClient

from app.core.security import create_access_token

API = "/api/v1"
ROUNDS = 5


def h(user_id: int) -> dict:
    return {"Authorization": f"Bearer {create_access_token(user_id)}"}


# ---- Helpers: events ----


async def create_event(client: AsyncClient, host_id: int) -> int:
    response = await client.post(f"{API}/events", json={"title": "Party"}, headers=h(host_id))
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def vote(client: AsyncClient, event_id: int, user_id: int, track: dict, value: int = 1):
    return await client.post(
        f"{API}/events/{event_id}/votes",
        json={"track_id": track["id"], "vote_value": value, "track": track},
        headers=h(user_id),
    )


async def ranking(client: AsyncClient, event_id: int, user_id: int) -> list[tuple[str, int]]:
    response = await client.get(f"{API}/events/{event_id}/tracks", headers=h(user_id))
    assert response.status_code == 200, response.text
    return [(item["track"]["id"], item["score"]) for item in response.json()]


# ---- Helpers: playlists ----


async def create_playlist(client: AsyncClient, user_id: int) -> int:
    # Public + everyone_edit by default: every user can move tracks.
    response = await client.post(f"{API}/playlists", json={"title": "Mix"}, headers=h(user_id))
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def add_track(client: AsyncClient, playlist_id: int, user_id: int, track: dict):
    return await client.post(
        f"{API}/playlists/{playlist_id}/tracks",
        json={"track_id": track["id"], "track": track},
        headers=h(user_id),
    )


async def move(client: AsyncClient, playlist_id: int, user_id: int, track_id: str, position: int):
    return await client.patch(
        f"{API}/playlists/{playlist_id}/tracks/{track_id}",
        json={"position": position},
        headers=h(user_id),
    )


async def remove(client: AsyncClient, playlist_id: int, user_id: int, track_id: str):
    return await client.delete(
        f"{API}/playlists/{playlist_id}/tracks/{track_id}", headers=h(user_id)
    )


async def order_of(client: AsyncClient, playlist_id: int, user_id: int) -> list[str]:
    response = await client.get(f"{API}/playlists/{playlist_id}/tracks", headers=h(user_id))
    assert response.status_code == 200, response.text
    items = sorted(response.json(), key=lambda item: item["position"])
    return [item["track_id"] for item in items]


async def assert_playlist_is_consistent(
    client: AsyncClient, playlist_id: int, user_id: int, expected_ids: set[str]
) -> None:
    """No lost track, no duplicate, positions exactly 0..n-1."""
    response = await client.get(f"{API}/playlists/{playlist_id}/tracks", headers=h(user_id))
    items = response.json()
    positions = sorted(item["position"] for item in items)
    track_ids = [item["track_id"] for item in items]

    assert positions == list(range(len(items))), f"broken positions: {positions}"
    assert len(track_ids) == len(set(track_ids)), f"duplicated tracks: {track_ids}"
    assert set(track_ids) == expected_ids


# ---- Event: simultaneous votes ----


async def test_two_users_vote_same_track_at_the_same_time(client, user_ids, new_track):
    host, alice, bob = user_ids[0], user_ids[1], user_ids[2]
    event_id = await create_event(client, host)
    track = new_track()

    # Both suggest the same (unknown) track at the same moment.
    first, second = await asyncio.gather(
        vote(client, event_id, alice, track), vote(client, event_id, bob, track)
    )

    assert first.status_code == 201, first.text
    assert second.status_code == 201, second.text
    assert await ranking(client, event_id, host) == [(track["id"], 2)]


async def test_simultaneous_votes_on_different_tracks_give_the_right_order(
    client, user_ids, new_track
):
    host = user_ids[0]
    event_id = await create_event(client, host)
    popular, medium, unpopular = new_track(), new_track(), new_track()

    # 15 votes for popular, 10 for medium, 5 for unpopular, all sent at once.
    voters = user_ids[:30]
    targets = [popular] * 15 + [medium] * 10 + [unpopular] * 5
    responses = await asyncio.gather(
        *(vote(client, event_id, uid, track) for uid, track in zip(voters, targets))
    )

    assert all(r.status_code == 201 for r in responses), [r.text for r in responses if r.status_code != 201]
    assert await ranking(client, event_id, host) == [
        (popular["id"], 15),
        (medium["id"], 10),
        (unpopular["id"], 5),
    ]


async def test_users_change_their_vote_while_others_vote(client, user_ids, new_track):
    host = user_ids[0]
    event_id = await create_event(client, host)
    track = new_track()
    voters = user_ids[:20]

    # Everyone votes +1, then at the same time half switch to -1 and the others re-send +1.
    await asyncio.gather(*(vote(client, event_id, uid, track, 1) for uid in voters))
    values = [-1 if index % 2 else 1 for index in range(len(voters))]
    await asyncio.gather(
        *(vote(client, event_id, uid, track, value) for uid, value in zip(voters, values))
    )

    assert await ranking(client, event_id, host) == [(track["id"], sum(values))]


# ---- Playlist: simultaneous reordering ----


async def test_two_users_move_the_same_track_at_the_same_time(client, user_ids, new_track):
    owner, alice, bob = user_ids[0], user_ids[1], user_ids[2]
    playlist_id = await create_playlist(client, owner)
    tracks = [new_track() for _ in range(6)]
    for track in tracks:
        assert (await add_track(client, playlist_id, owner, track)).status_code == 201
    moved = tracks[2]["id"]

    # Alice wants it first, Bob wants it last: the last one to commit wins.
    first, second = await asyncio.gather(
        move(client, playlist_id, alice, moved, 0),
        move(client, playlist_id, bob, moved, 5),
    )

    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    await assert_playlist_is_consistent(client, playlist_id, owner, {t["id"] for t in tracks})
    assert (await order_of(client, playlist_id, owner)).index(moved) in (0, 5)


async def test_two_users_move_different_tracks_at_the_same_time(client, user_ids, new_track):
    owner, alice, bob = user_ids[0], user_ids[1], user_ids[2]
    playlist_id = await create_playlist(client, owner)
    tracks = [new_track() for _ in range(8)]
    for track in tracks:
        assert (await add_track(client, playlist_id, owner, track)).status_code == 201
    expected = {t["id"] for t in tracks}

    for _ in range(ROUNDS):
        first, second = await asyncio.gather(
            move(client, playlist_id, alice, tracks[0]["id"], 7),
            move(client, playlist_id, bob, tracks[7]["id"], 0),
        )
        assert first.status_code == 200, first.text
        assert second.status_code == 200, second.text
        await assert_playlist_is_consistent(client, playlist_id, owner, expected)


async def test_many_users_reorder_at_the_same_time(client, user_ids, new_track):
    owner = user_ids[0]
    editors = user_ids[1:11]
    playlist_id = await create_playlist(client, owner)
    tracks = [new_track() for _ in range(10)]
    for track in tracks:
        assert (await add_track(client, playlist_id, owner, track)).status_code == 201
    expected = {t["id"] for t in tracks}
    rng = random.Random(42)  # fixed seed: a failure can be replayed

    for _ in range(ROUNDS):
        responses = await asyncio.gather(
            *(
                move(client, playlist_id, uid, rng.choice(tracks)["id"], rng.randrange(10))
                for uid in editors
            )
        )
        assert all(r.status_code == 200 for r in responses), [r.text for r in responses if r.status_code != 200]
        await assert_playlist_is_consistent(client, playlist_id, owner, expected)


async def test_move_add_and_remove_at_the_same_time(client, user_ids, new_track):
    owner, alice, bob, carol = user_ids[0], user_ids[1], user_ids[2], user_ids[3]
    playlist_id = await create_playlist(client, owner)
    tracks = [new_track() for _ in range(6)]
    for track in tracks:
        assert (await add_track(client, playlist_id, owner, track)).status_code == 201
    added = new_track()
    removed = tracks[1]["id"]

    moved, added_response, removed_response = await asyncio.gather(
        move(client, playlist_id, alice, tracks[4]["id"], 0),
        add_track(client, playlist_id, bob, added),
        remove(client, playlist_id, carol, removed),
    )

    assert moved.status_code == 200, moved.text
    assert added_response.status_code == 201, added_response.text
    assert removed_response.status_code == 204, removed_response.text
    expected = {t["id"] for t in tracks} - {removed} | {added["id"]}
    await assert_playlist_is_consistent(client, playlist_id, owner, expected)


async def test_moving_a_track_while_it_is_removed(client, user_ids, new_track):
    owner, alice, bob = user_ids[0], user_ids[1], user_ids[2]
    playlist_id = await create_playlist(client, owner)
    tracks = [new_track() for _ in range(5)]
    for track in tracks:
        assert (await add_track(client, playlist_id, owner, track)).status_code == 201
    target = tracks[2]["id"]

    moved, removed = await asyncio.gather(
        move(client, playlist_id, alice, target, 0),
        remove(client, playlist_id, bob, target),
    )

    # Either the move ran first (200) or the track was already gone (404): never a 500.
    assert moved.status_code in (200, 404), moved.text
    assert removed.status_code == 204, removed.text
    await assert_playlist_is_consistent(
        client, playlist_id, owner, {t["id"] for t in tracks} - {target}
    )
