from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import AsyncClient

from app.core.config import settings
from app.core.email import send_password_reset_email, send_verification_email
from app.core.security import (
    create_action_token,
    hash_password,
    verify_password,
)


def test_password_hashing():
    pw = "SuperSecret123!"
    hashed = hash_password(pw)
    assert hashed != pw
    assert verify_password(pw, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


@pytest.mark.asyncio
async def test_register_success(client: AsyncClient):
    payload = {
        "email": "alice@example.com",
        "password": "Password123!",
        "public_name": "Alice in Wonderland",
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["access_token"]
    assert data["token_type"] == "bearer"
    assert data["is_email_validated"] is False
    assert data["user"]["email"] == "alice@example.com"
    assert data["user"]["public_name"] == "Alice in Wonderland"


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    payload = {
        "email": "duplicate@example.com",
        "password": "Password123!",
        "public_name": "Dup User",
    }
    res1 = await client.post("/api/v1/auth/register", json=payload)
    assert res1.status_code == 201

    res2 = await client.post("/api/v1/auth/register", json=payload)
    assert res2.status_code == 409
    assert "already exists" in res2.json()["detail"]


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient):
    register_payload = {
        "email": "bob@example.com",
        "password": "BobPassword456!",
        "public_name": "Bob Marley",
    }
    await client.post("/api/v1/auth/register", json=register_payload)

    login_payload = {
        "email": "bob@example.com",
        "password": "BobPassword456!",
    }
    response = await client.post("/api/v1/auth/login", json=login_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["access_token"]
    assert data["user"]["email"] == "bob@example.com"


@pytest.mark.asyncio
async def test_login_invalid_password(client: AsyncClient):
    register_payload = {
        "email": "charlie@example.com",
        "password": "Password123!",
        "public_name": "Charlie",
    }
    await client.post("/api/v1/auth/register", json=register_payload)

    login_payload = {
        "email": "charlie@example.com",
        "password": "WrongPassword!",
    }
    response = await client.post("/api/v1/auth/login", json=login_payload)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_verify_email(client: AsyncClient):
    register_payload = {
        "email": "dave@example.com",
        "password": "Password123!",
        "public_name": "Dave",
    }
    await client.post("/api/v1/auth/register", json=register_payload)

    token = create_action_token("dave@example.com", action="verify_email")
    response = await client.post("/api/v1/auth/verify-email", json={"token": token})
    assert response.status_code == 200
    assert response.json()["message"] == "Email verified successfully"

    # Verify user state on login now shows is_email_validated=True
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "dave@example.com", "password": "Password123!"},
    )
    assert login_res.json()["is_email_validated"] is True


@pytest.mark.asyncio
async def test_forgot_and_reset_password(client: AsyncClient):
    register_payload = {
        "email": "eve@example.com",
        "password": "OldPassword123!",
        "public_name": "Eve",
    }
    await client.post("/api/v1/auth/register", json=register_payload)

    # Forgot password endpoint
    forgot_res = await client.post(
        "/api/v1/auth/forgot-password", json={"email": "eve@example.com"}
    )
    assert forgot_res.status_code == 200

    # Reset password with valid token
    reset_token = create_action_token("eve@example.com", action="reset_password")
    reset_res = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "BrandNewPassword123!"},
    )
    assert reset_res.status_code == 200

    # Login with new password
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "eve@example.com", "password": "BrandNewPassword123!"},
    )
    assert login_res.status_code == 200


@pytest.mark.asyncio
async def test_google_oauth_flow(client: AsyncClient):
    # Register/Login via Google mock token
    mock_id_token = "mock:google_sub_999:frank@gmail.com:Frank Sinatra"
    response = await client.post(
        "/api/v1/auth/oauth/google", json={"id_token": mock_id_token}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["access_token"]
    assert data["is_email_validated"] is True
    assert data["user"]["email"] == "frank@gmail.com"
    assert data["user"]["google_id"] == "google_sub_999"

    # Subsequent login with same Google ID
    login_response = await client.post(
        "/api/v1/auth/oauth/google", json={"id_token": mock_id_token}
    )
    assert login_response.status_code == 200
    assert login_response.json()["user"]["id"] == data["user"]["id"]


@pytest.mark.asyncio
async def test_mock_google_oauth_rejected_when_disabled(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(settings, "allow_mock_oauth", False)
    response = await client.post(
        "/api/v1/auth/oauth/google",
        json={"id_token": "mock:google-id:test@example.com:Test User"},
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Mock Google tokens are disabled"


@pytest.mark.asyncio
async def test_link_google_account(client: AsyncClient):
    # 1. Register with email/password
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "grace@example.com",
            "password": "Password123!",
            "public_name": "Grace Hopper",
        },
    )
    access_token = reg.json()["access_token"]

    # 2. Link Google account using the bearer token
    link_token = "mock:google_sub_grace:grace@gmail.com:Grace"
    link_res = await client.post(
        "/api/v1/auth/oauth/link/google",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"id_token": link_token},
    )
    assert link_res.status_code == 200
    assert link_res.json()["google_id"] == "google_sub_grace"

    # 3. Check /users/me
    me_res = await client.get(
        "/api/v1/users/me", headers={"Authorization": f"Bearer {access_token}"}
    )
    assert me_res.status_code == 200
    assert me_res.json()["google_id"] == "google_sub_grace"


@pytest.mark.asyncio
async def test_profile_update_and_privacy_boundaries(client: AsyncClient):
    owner = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "profile@example.com",
            "password": "Password123!",
            "public_name": "Profile Owner",
        },
    )
    owner_token = owner.json()["access_token"]

    update = await client.patch(
        "/api/v1/users/me/profile",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "bio": "A private bio",
            "birthdate": "1990-01-02",
            "bio_visibility": "private",
            "birthdate_visibility": "friends",
            "music_preferences_visibility": "public",
            "music_preferences": [
                {"preference_type": "genre", "preference_value": "jazz"},
                {"preference_type": "artist", "preference_value": "Miles Davis"},
            ],
        },
    )
    assert update.status_code == 200
    assert len(update.json()["music_preferences"]) == 2

    own_profile = await client.get(
        "/api/v1/users/me/profile",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert own_profile.status_code == 200
    assert own_profile.json()["bio"] == "A private bio"
    owner_id = own_profile.json()["id"]

    viewer = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "viewer@example.com",
            "password": "Password123!",
            "public_name": "Viewer",
        },
    )
    viewer_token = viewer.json()["access_token"]
    visible_profile = await client.get(
        f"/api/v1/users/{owner_id}/profile",
        headers={"Authorization": f"Bearer {viewer_token}"},
    )
    assert visible_profile.status_code == 200
    assert visible_profile.json()["bio"] is None
    assert visible_profile.json()["birthdate"] is None
    assert len(visible_profile.json()["music_preferences"]) == 2


@pytest.mark.asyncio
async def test_google_oauth_code_exchange_flow(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(settings, "oauth_web_id", "web-client-id.apps.googleusercontent.com")
    monkeypatch.setattr(settings, "oauth_web_secret", "web-client-secret")

    token_exchange_res = MagicMock()
    token_exchange_res.status_code = 200
    token_exchange_res.json.return_value = {"id_token": "real-google-id-token"}

    token_info_res = MagicMock()
    token_info_res.status_code = 200
    token_info_res.json.return_value = {
        "sub": "google_web_sub_123",
        "email": "webuser@gmail.com",
        "name": "Web User",
        "aud": "web-client-id.apps.googleusercontent.com",
        "email_verified": "true",
    }

    mock_http_client = AsyncMock()
    mock_http_client.__aenter__.return_value = mock_http_client
    mock_http_client.post.return_value = token_exchange_res
    mock_http_client.get.return_value = token_info_res
    monkeypatch.setattr("app.core.oauth.httpx.AsyncClient", lambda **kwargs: mock_http_client)

    response = await client.post(
        "/api/v1/auth/oauth/google",
        json={
            "code": "auth-code-xyz",
            "redirect_uri": "http://localhost:8081",
            "code_verifier": "verifier-abc",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["user"]["email"] == "webuser@gmail.com"
    assert data["user"]["google_id"] == "google_web_sub_123"
    assert data["is_email_validated"] is True


@pytest.mark.asyncio
async def test_smtp_email_helpers_send_when_configured(monkeypatch: pytest.MonkeyPatch):
    sent_messages = []

    monkeypatch.setattr(settings, "email_enabled", True)
    monkeypatch.setattr(settings, "email_host", "smtp.example.com")
    monkeypatch.setattr(settings, "email_port", 587)
    monkeypatch.setattr(settings, "email_secure", False)
    monkeypatch.setattr(settings, "email_user", "sender@example.com")
    monkeypatch.setattr(settings, "email_pass", "secret-pass")
    monkeypatch.setattr(settings, "email_from", "Music Room <sender@example.com>")
    monkeypatch.setattr(settings, "frontend_url", "http://localhost:8081")
    monkeypatch.setattr("app.core.email._send_smtp_sync", sent_messages.append)

    assert await send_verification_email("alice@example.com", "verify-tok-123") is True
    assert await send_password_reset_email("alice@example.com", "reset-tok-456") is True
    assert len(sent_messages) == 2
    assert "http://localhost:8081/verify-email?token=verify-tok-123" in sent_messages[0].get_body(
        preferencelist=("plain",)
    ).get_content()
    assert "http://localhost:8081/reset-password?token=reset-tok-456" in sent_messages[1].get_body(
        preferencelist=("plain",)
    ).get_content()
