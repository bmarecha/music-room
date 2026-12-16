from httpx import AsyncClient

API = "/api/v1"
PHONE = {"X-Platform": "ios", "X-Device": "iPhone 15", "X-App-Version": "1.0.0"}
LAPTOP = {"X-Platform": "web", "X-Device": "unknown", "X-App-Version": "1.0.0"}


async def register(client: AsyncClient, email: str, headers: dict) -> str:
    response = await client.post(
        f"{API}/auth/register",
        json={"email": email, "password": "secret123", "public_name": email.split("@")[0]},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()["access_token"]


async def login(client: AsyncClient, email: str, headers: dict) -> str:
    response = await client.post(
        f"{API}/auth/login", json={"email": email, "password": "secret123"}, headers=headers
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def test_login_creates_a_device_marked_current(client):
    token = await register(client, "alice@test.com", PHONE)

    devices = (await client.get(f"{API}/users/me/devices", headers=auth(token))).json()

    assert len(devices) == 1
    assert devices[0]["name"] == "iPhone 15"
    assert devices[0]["platform"] == "ios"
    assert devices[0]["is_current"] is True


async def test_revoked_device_is_logged_out(client):
    phone_token = await register(client, "bob@test.com", PHONE)
    laptop_token = await login(client, "bob@test.com", LAPTOP)
    devices = (await client.get(f"{API}/users/me/devices", headers=auth(laptop_token))).json()
    assert len(devices) == 2
    phone = next(d for d in devices if d["platform"] == "ios")

    response = await client.delete(f"{API}/users/me/devices/{phone['id']}", headers=auth(laptop_token))

    assert response.status_code == 204
    assert (await client.get(f"{API}/users/me", headers=auth(phone_token))).status_code == 401
    assert (await client.get(f"{API}/users/me", headers=auth(laptop_token))).status_code == 200


async def test_rename_device(client):
    token = await register(client, "carol@test.com", PHONE)
    device_id = (await client.get(f"{API}/users/me/devices", headers=auth(token))).json()[0]["id"]

    response = await client.patch(
        f"{API}/users/me/devices/{device_id}", json={"name": "Mon tel"}, headers=auth(token)
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Mon tel"


async def test_cannot_touch_someone_else_device(client):
    victim = await register(client, "dave@test.com", PHONE)
    attacker = await register(client, "eve@test.com", LAPTOP)
    device_id = (await client.get(f"{API}/users/me/devices", headers=auth(victim))).json()[0]["id"]

    rename = await client.patch(
        f"{API}/users/me/devices/{device_id}", json={"name": "hacked"}, headers=auth(attacker)
    )
    revoke = await client.delete(f"{API}/users/me/devices/{device_id}", headers=auth(attacker))

    assert rename.status_code == 404
    assert revoke.status_code == 404
    assert (await client.get(f"{API}/users/me", headers=auth(victim))).status_code == 200


async def test_logout_invalidates_current_token(client):
    token = await register(client, "frank@test.com", PHONE)

    assert (await client.post(f"{API}/auth/logout", headers=auth(token))).status_code == 204
    assert (await client.get(f"{API}/users/me", headers=auth(token))).status_code == 401


async def test_permissions_list_roles_and_leave_playlist(client):
    owner = await register(client, "gina@test.com", PHONE)
    guest = await register(client, "hugo@test.com", LAPTOP)
    guest_id = (await client.get(f"{API}/users/me", headers=auth(guest))).json()["id"]

    playlist = await client.post(
        f"{API}/playlists",
        json={"title": "Secret", "visibility": "private"},
        headers=auth(owner),
    )
    playlist_id = playlist.json()["id"]
    added = await client.post(
        f"{API}/playlists/{playlist_id}/collaborators",
        json={"user_id": guest_id, "role": "viewer"},
        headers=auth(owner),
    )
    assert added.status_code in (200, 201)

    owner_perms = (await client.get(f"{API}/users/me/permissions", headers=auth(owner))).json()
    guest_perms = (await client.get(f"{API}/users/me/permissions", headers=auth(guest))).json()
    assert owner_perms["playlists"][0]["role"] == "owner"
    assert guest_perms["playlists"][0]["role"] == "viewer"
    assert guest_perms["playlists"][0]["can_edit"] is False

    left = await client.delete(
        f"{API}/users/me/permissions/playlists/{playlist_id}", headers=auth(guest)
    )
    assert left.status_code == 204
    assert (await client.get(f"{API}/playlists/{playlist_id}", headers=auth(guest))).status_code == 404