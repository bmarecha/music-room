import time
from collections import deque

from fastapi import HTTPException, Request, status

from app.core.config import settings

Attempts_by_client: dict[str, deque[float]] = {}


def Get_client_key(request: Request) -> str:
    host = "unknown"
    if request.client:
        host = request.client.host
    return f"{request.url.path}:{host}"


def Forget_old_attempts(history: deque[float], now: float) -> None:
    while history and now - history[0] >= settings.auth_rate_limit_window_seconds:
        history.popleft()


def Refuse_attempt(history: deque[float], now: float) -> None:
    wait = int(settings.auth_rate_limit_window_seconds - (now - history[0])) + 1
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Too many attempts, try again later",
        headers={"Retry-After": str(wait)},
    )


def Limit_auth_attempts(request: Request) -> None:
    now = time.monotonic()
    history = Attempts_by_client.setdefault(Get_client_key(request), deque())
    Forget_old_attempts(history, now)
    if len(history) >= settings.auth_rate_limit_attempts:
        Refuse_attempt(history, now)
    history.append(now)


def Reset_rate_limits() -> None:
    Attempts_by_client.clear()
