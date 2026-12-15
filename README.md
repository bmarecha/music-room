# Music Room

## The stack

- DB : PostgreSQL
- Backend : FastAPI (Python)
- Frontend : Expo (React Native)
- Launch with Docker

## Structure

```
.
├── backend/              FastAPI app
│   ├── app/
│   │   ├── api/routes/   endpoints (auth, users, events, playlists, health)
│   │   ├── core/         config, logging middleware
│   │   ├── db/           SQLAlchemy engine/session, declarative base
│   │   ├── models/       ORM models
│   │   └── schemas/      Pydantic schemas
│   ├── alembic/          database migrations
│   └── tests/
├── frontend/             Expo app
│   └── src/api/          API client (backend URL + device headers)
├── docker-compose.yml
└── Makefile
```

## Getting started

```sh
make env    # creates .env from .env.example, then edit it (HOST_IP, passwords)
make up     # starts db, backend and frontend
```

- API docs (Swagger): http://localhost:8000/api/v1/docs
- Frontend : http://localhost:8081/
- Expo: scan the QR code shown by `make logs` with Expo Go

Run `make help` to see every command.

## Security

- The database is only reachable from the containers (no published port).
- Auth routes (`/auth/login`, `/auth/register`, password reset, email verification, Google) accept
  10 attempts per minute and per client, then answer `429` with `Retry-After`.
  Tunable with `AUTH_RATE_LIMIT_ATTEMPTS` and `AUTH_RATE_LIMIT_WINDOW_SECONDS`.
- Sessions last 24 hours. `POST /api/v1/auth/logout-all` and a password reset revoke every open session.

## Backend address in the app

The login and register screens show the current server at the bottom. Tap it to type another
address (e.g. `http://192.168.1.10:8000/api/v1`): the app checks `/health`, then keeps the address
on the device. `EXPO_PUBLIC_API_URL` is only the default.

## Load test

```sh
make up
make loadtest                                   # steps of 25, 50, 100, 200, 400 users, 60 s each
make loadtest STEPS="50 100" DURATION=30s       # custom steps
```

Each simulated user registers, then reads their profile, votes on an event, reads the ranking,
reads a shared playlist and moves its tracks, with 1 to 3 s between actions. The auth rate limit is
lifted during the run. The machine (CPU, RAM) and one line per step (requests per second, median,
p95, p99, failures) are written to `loadtest/results/summary.md`; full Locust reports sit next to it.
