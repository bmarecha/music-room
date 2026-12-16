import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User
import uuid
from datetime import UTC, datetime, timedelta

from app.models.device import UserDevice

bearer_scheme = HTTPBearer(auto_error=True)


async def get_user_from_token(token: str, db: AsyncSession) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise credentials_exception
        user_id = int(payload.get("sub") or "")
        raw_device_id = payload.get("did")
        device_id = uuid.UUID(raw_device_id) if raw_device_id else None
    except (jwt.PyJWTError, ValueError):
        raise credentials_exception

    if device_id is not None:
        device = await db.get(UserDevice, device_id)
        if device is None or device.user_id != user_id:
            raise credentials_exception  # device logged out
        now = datetime.now(UTC)
        if now - device.last_seen_at > timedelta(minutes=5):
            device.last_seen_at = now
            await db.commit()

    user = await db.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise credentials_exception
    if payload.get("ver", 0) != user.token_version:
        raise credentials_exception
    return user


def get_current_device_id(auth: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> str:
    return decode_token(auth.credentials).get("did", "")

async def get_current_user(
    auth: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Validate Bearer token and return the authenticated User."""
    return await get_user_from_token(auth.credentials, db)


async def get_current_verified_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Ensure the authenticated user has verified their email address."""
    if not current_user.is_email_validated:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email validation required to access this resource",
        )
    return current_user

