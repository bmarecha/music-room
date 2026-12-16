import uuid

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.device import UserDevice


async def Open_device_session(db: AsyncSession, user_id: int, request: Request) -> str:
    """Saves the device that logs in and returns a token tied to it."""
    headers = request.headers
    platform = headers.get("x-platform", "unknown")[:20]
    model = headers.get("x-device", "unknown")[:100]
    device = UserDevice(
        id=uuid.uuid4(),
        user_id=user_id,
        name=model if model != "unknown" else platform,
        platform=platform,
        model=model,
        app_version=headers.get("x-app-version", "unknown")[:20],
    )
    db.add(device)
    await db.commit()
    return create_access_token(user_id, extra_claims={"did": str(device.id)})