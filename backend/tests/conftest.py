import itertools
from collections.abc import AsyncIterator, Callable

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import make_url, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.rate_limit import Reset_rate_limits
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.user import User

# A separate database, because every test drops all its tables.
TEST_DATABASE = f"{settings.postgres_db}_test"
USER_COUNT = 30


async def _create_test_database() -> None:
    engine = create_async_engine(settings.database_url, isolation_level="AUTOCOMMIT")
    async with engine.connect() as conn:
        exists = await conn.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": TEST_DATABASE}
        )
        if not exists:
            await conn.execute(text(f'CREATE DATABASE "{TEST_DATABASE}"'))
    await engine.dispose()


@pytest.fixture(autouse=True)
def isolate_auth_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep tests isolated from real SMTP and Google OAuth credentials in .env."""
    monkeypatch.setattr(settings, "email_enabled", False)
    monkeypatch.setattr(settings, "allow_mock_oauth", True)
    monkeypatch.setattr(settings, "oauth_web_id", "")
    monkeypatch.setattr(settings, "oauth_web_secret", "")
    monkeypatch.setattr(settings, "google_client_id", "")


@pytest.fixture(autouse=True)
def Reset_rate_limits_between_tests() -> None:
    Reset_rate_limits()


@pytest.fixture
async def session_maker() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    await _create_test_database()
    engine = create_async_engine(make_url(settings.database_url).set(database=TEST_DATABASE))
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    yield async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
async def client(
    session_maker: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncClient]:
    # One session per request, as in production, so concurrent requests really compete.
    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
async def user_ids(session_maker: async_sessionmaker[AsyncSession]) -> list[int]:
    async with session_maker() as session:
        users = [User(public_name=f"user{index}") for index in range(USER_COUNT)]
        session.add_all(users)
        await session.commit()
        return [user.id for user in users]


@pytest.fixture
def new_track() -> Callable[[], dict]:
    numbers = itertools.count(1)

    def make() -> dict:
        number = next(numbers)
        return {
            "id": f"track-{number}",
            "title": f"Title {number}",
            "artist": "Artist",
            "duration_ms": 180000,
        }

    return make
