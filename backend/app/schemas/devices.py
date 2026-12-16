import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class DeviceRead(BaseModel):
    id: uuid.UUID
    name: str
    platform: str
    model: str
    app_version: str
    created_at: datetime
    last_seen_at: datetime
    is_current: bool = False


class DeviceRename(BaseModel):
    name: str = Field(min_length=1, max_length=100)