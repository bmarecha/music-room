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

## Android development build

The Android development APK is built by EAS, separately from `make up`. The
SDK-compatible Expo development client is already included. Add your Expo access
token as `EXPO_TOKEN` to the root `.env` file, then configure the EAS project once:

```sh
docker compose run --rm --no-deps frontend npx --yes eas-cli@latest build:configure
```

Keep the token out of source control. Start or rebuild the APK with:

```sh
make android-dev-build
```

The build target uses EAS's no-VCS mode because the frontend container only mounts
the frontend directory, not the repository's `.git` directory. Install the resulting
APK on an Android emulator. Keep `make up` running so the app can connect to Metro.
In the root `.env`, set `EXPO_PUBLIC_API_URL` to
`http://10.0.2.2:8000/api/v1` for the Android Studio emulator; use the computer's
LAN IP instead for a physical phone. Keep `HOST_IP` set to the computer's LAN IP
so Metro can advertise a reachable address.

## Remote phone API access

The optional Quick Tunnel exposes only the backend API over a temporary public
HTTPS URL. It does not expose Postgres or Metro, and the URL changes when the
tunnel restarts. Before starting it, replace the example `SECRET_KEY` in `.env`
with a unique random value (for example, generate one with `openssl rand -hex 32`).

```sh
make up
make tunnel-up
make tunnel-logs
```

Copy the `https://...trycloudflare.com` URL from the logs into
`EXPO_PUBLIC_API_URL` in the root `.env`, adding `/api/v1` to the end. Recreate
the frontend container so Expo picks up the changed URL:

```sh
docker compose up -d --force-recreate frontend
```

The backend rejects mock Google sign-in while running through Compose; use
password sign-in or a real Google token. This tunnel is for temporary development
only, not production. It only makes API requests reachable: a development build
still needs a separate way to reach Metro to load its JavaScript bundle.

Stop the tunnel when finished:

```sh
make tunnel-down
```
