import random
import uuid

import requests
from locust import HttpUser, between, events, task

API = "/api/v1"
TRACK_COUNT = 20
Shared = {"event_id": 0, "playlist_id": 0}


def Make_track(number: int) -> dict:
    return {
        "id": f"load-{number}",
        "title": f"Load track {number}",
        "artist": "Locust",
        "duration_ms": 180000,
    }


def Register(session, name: str) -> dict:
    payload = {
        "email": f"{name}-{uuid.uuid4().hex[:12]}@example.com",
        "password": "Password123!",
        "public_name": name,
    }
    response = session.post(f"{API}/auth/register", json=payload)
    response.raise_for_status()
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def Create_event(host: str, headers: dict) -> int:
    response = requests.post(f"{host}{API}/events", json={"title": "Load party"}, headers=headers)
    response.raise_for_status()
    return response.json()["id"]


def Create_playlist(host: str, headers: dict) -> int:
    response = requests.post(f"{host}{API}/playlists", json={"title": "Load radio"}, headers=headers)
    response.raise_for_status()
    return response.json()["id"]


def Fill_playlist(host: str, headers: dict, playlist_id: int) -> None:
    for number in range(TRACK_COUNT):
        payload = {"track_id": f"load-{number}", "track": Make_track(number)}
        url = f"{host}{API}/playlists/{playlist_id}/tracks"
        requests.post(url, json=payload, headers=headers).raise_for_status()


class Host_session:
    def __init__(self, host: str):
        self.host = host

    def post(self, path: str, json: dict):
        return requests.post(f"{self.host}{path}", json=json)


@events.test_start.add_listener
def Prepare_shared_data(environment, **kwargs) -> None:
    host = environment.host
    headers = Register(Host_session(host), "host")
    Shared["event_id"] = Create_event(host, headers)
    Shared["playlist_id"] = Create_playlist(host, headers)
    Fill_playlist(host, headers, Shared["playlist_id"])


class Music_room_user(HttpUser):
    wait_time = between(1, 3)

    def on_start(self) -> None:
        self.headers = Register(self.client, "user")

    @task(2)
    def Read_profile(self) -> None:
        self.client.get(f"{API}/users/me/profile", headers=self.headers)

    @task(4)
    def Vote_for_track(self) -> None:
        number = random.randrange(TRACK_COUNT)
        payload = {
            "track_id": f"load-{number}",
            "vote_value": random.choice([1, -1]),
            "track": Make_track(number),
        }
        url = f"{API}/events/{Shared['event_id']}/votes"
        self.client.post(url, json=payload, headers=self.headers, name="/events/[id]/votes")

    @task(3)
    def Read_ranking(self) -> None:
        url = f"{API}/events/{Shared['event_id']}/tracks"
        self.client.get(url, headers=self.headers, name="/events/[id]/tracks")

    @task(3)
    def Read_playlist(self) -> None:
        url = f"{API}/playlists/{Shared['playlist_id']}/tracks"
        self.client.get(url, headers=self.headers, name="/playlists/[id]/tracks")

    @task(2)
    def Move_track(self) -> None:
        number = random.randrange(TRACK_COUNT)
        payload = {"position": random.randrange(TRACK_COUNT)}
        url = f"{API}/playlists/{Shared['playlist_id']}/tracks/load-{number}"
        self.client.patch(url, json=payload, headers=self.headers, name="/playlists/[id]/tracks/[id]")
