import logging
from typing import Any

import httpx
from fastapi import HTTPException, status

from app.core.config import settings
from app.schemas.auth import GoogleOAuthRequest

logger = logging.getLogger("musicroom.oauth")

GOOGLE_TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"


async def exchange_google_code(
    code: str,
    redirect_uri: str,
    code_verifier: str | None = None,
) -> str:
    """Exchange a Google OAuth authorization code for a Google ID token."""
    client_id = settings.oauth_web_id or settings.google_client_id
    if not client_id or not settings.oauth_web_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google Web OAuth is not configured on the server",
        )

    form_data: dict[str, str] = {
        "code": code,
        "client_id": client_id,
        "client_secret": settings.oauth_web_secret,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    }
    if code_verifier:
        form_data["code_verifier"] = code_verifier

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(GOOGLE_TOKEN_URL, data=form_data)
    except httpx.RequestError as exc:
        logger.error("Failed to connect to Google token endpoint: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to exchange Google authorization code",
        ) from exc

    if response.status_code != status.HTTP_200_OK:
        logger.warning("Google code exchange failed: %s", response.text)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired Google authorization code",
        )

    id_token = response.json().get("id_token")
    if not id_token:
        logger.warning("Google token response did not include an id_token")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google response did not include an ID token",
        )
    return id_token


async def verify_google_id_token(id_token: str) -> dict[str, Any]:
    """Verify Google ID token and return user information.

    When allow_mock_oauth is enabled (e.g. Expo Go dev / tests), tokens prefixed with
    'mock:' (e.g. 'mock:google-123:test@gmail.com:TestUser') are accepted without calling Google.
    """
    if id_token.startswith("mock:"):
        if not settings.allow_mock_oauth:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Mock Google tokens are disabled",
            )
        parts = id_token.split(":")
        google_id = parts[1] if len(parts) > 1 else "mock_google_id"
        email = parts[2] if len(parts) > 2 else "mock@example.com"
        name = parts[3] if len(parts) > 3 else "Mock User"
        return {
            "sub": google_id,
            "email": email,
            "name": name,
            "email_verified": True,
        }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                GOOGLE_TOKENINFO_URL, params={"id_token": id_token}
            )
    except httpx.RequestError as exc:
        logger.error("Failed to connect to Google OAuth service: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to verify Google token with provider",
        ) from exc

    if response.status_code != status.HTTP_200_OK:
        logger.warning("Google token verification failed: %s", response.text)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired Google token",
        )

    data = response.json()
    allowed_client_ids = settings.allowed_google_client_ids
    if allowed_client_ids and data.get("aud") not in allowed_client_ids:
        logger.warning(
            "Google token aud mismatch: expected one of %s, got %s",
            allowed_client_ids,
            data.get("aud"),
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google token audience mismatch",
        )

    email_verified_raw = data.get("email_verified", True)
    email_verified = (
        email_verified_raw
        if isinstance(email_verified_raw, bool)
        else str(email_verified_raw).lower() == "true"
    )
    if not email_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google account email is not verified",
        )

    return {
        "sub": data["sub"],
        "email": data.get("email"),
        "name": data.get("name") or data.get("given_name") or "Music Lover",
        "email_verified": email_verified,
    }


async def verify_google_oauth(payload: GoogleOAuthRequest) -> dict[str, Any]:
    """Verify Google OAuth credentials from either an ID token or authorization code."""
    if payload.id_token:
        return await verify_google_id_token(payload.id_token)
    assert payload.code and payload.redirect_uri
    id_token = await exchange_google_code(
        code=payload.code,
        redirect_uri=payload.redirect_uri,
        code_verifier=payload.code_verifier,
    )
    return await verify_google_id_token(id_token)
