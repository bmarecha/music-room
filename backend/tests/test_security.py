from httpx import AsyncClient

from app.core.config import settings
from app.core.security import create_action_token

LOGIN_URL = "/api/v1/auth/login"
REGISTER_URL = "/api/v1/auth/register"
ME_URL = "/api/v1/users/me"
LOGOUT_ALL_URL = "/api/v1/auth/logout-all"


async def Register_user(client: AsyncClient, email: str) -> str:
    payload = {"email": email, "password": "Password123!", "public_name": "Rob"}
    response = await client.post(REGISTER_URL, json=payload)
    return response.json()["access_token"]


def Bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def Test_login_is_blocked_after_too_many_attempts(client: AsyncClient):
    payload = {"email": "nobody@example.com", "password": "WrongPassword1!"}
    for _ in range(settings.auth_rate_limit_attempts):
        response = await client.post(LOGIN_URL, json=payload)
        assert response.status_code == 401
    response = await client.post(LOGIN_URL, json=payload)
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0


async def Test_rate_limit_is_counted_per_route(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "auth_rate_limit_attempts", 1)
    payload = {"email": "nobody@example.com", "password": "WrongPassword1!"}
    await client.post(LOGIN_URL, json=payload)
    assert (await client.post(LOGIN_URL, json=payload)).status_code == 429
    response = await client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})
    assert response.status_code == 200


async def Test_other_routes_are_not_limited(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "auth_rate_limit_attempts", 1)
    token = await Register_user(client, "rob@example.com")
    for _ in range(5):
        assert (await client.get(ME_URL, headers=Bearer(token))).status_code == 200


async def Test_logout_all_revokes_every_session(client: AsyncClient):
    first_token = await Register_user(client, "rob@example.com")
    login = {"email": "rob@example.com", "password": "Password123!"}
    second_token = (await client.post(LOGIN_URL, json=login)).json()["access_token"]
    response = await client.post(LOGOUT_ALL_URL, headers=Bearer(first_token))
    assert response.status_code == 204
    assert (await client.get(ME_URL, headers=Bearer(first_token))).status_code == 401
    assert (await client.get(ME_URL, headers=Bearer(second_token))).status_code == 401
    new_token = (await client.post(LOGIN_URL, json=login)).json()["access_token"]
    assert (await client.get(ME_URL, headers=Bearer(new_token))).status_code == 200


async def Test_password_reset_revokes_sessions(client: AsyncClient):
    token = await Register_user(client, "rob@example.com")
    reset = {
        "token": create_action_token("rob@example.com", action="reset_password"),
        "new_password": "NewPassword123!",
    }
    assert (await client.post("/api/v1/auth/reset-password", json=reset)).status_code == 200
    assert (await client.get(ME_URL, headers=Bearer(token))).status_code == 401


async def Test_sessions_last_one_day():
    assert settings.access_token_expire_minutes == 60 * 24
