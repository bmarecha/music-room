COMPOSE ?= docker compose

.PHONY: help env env-refresh build up android-up down restart re logs ps test migrate migration seed seed-reset psql clean lint format loadtest android-dev-build

help:
	@echo "make env        - create .env from .env.example"
	@echo "make build      - build the docker images"
	@echo "make up         - start db, backend and frontend (localhost)"
	@echo "make android-up - start stack with public tunnels and print the URL for your phone APK"
	@echo "make android-dev-build - start an EAS Android development APK build (set EXPO_TOKEN)"
	@echo "make down       - stop everything"
	@echo "make logs       - follow all logs"
	@echo "make logs SERVICE=backend      - follow backend logs"
	@echo "make logs SERVICE=db           - follow database logs"
	@echo "make logs SERVICE=frontend     - follow frontend logs"
	@echo "make test       - run the backend tests"
	@echo "make migrate    - apply database migrations"
	@echo "make migration m=\"message\" - generate a new migration"
	@echo "make seed       - seed the database with dev test data"
	@echo "make seed-reset - truncate and re-seed the database"
	@echo "make psql       - open a psql shell"
	@echo "make loadtest   - measure how many simultaneous users the API holds"
	@echo "make lint       - lint backend (ruff) and frontend (eslint)"
	@echo "make format     - format backend (ruff) and frontend (prettier)"
	@echo "make clean      - stop and remove volumes"

all: env build up

env:
	@if [ ! -f .env ]; then \
		./refresh_env.sh; \
	fi

env-refresh:
	./refresh_env.sh

build: env
	$(COMPOSE) build

up: env
	$(COMPOSE) up -d --build

android-up: env
	@grep -q '^SECRET_KEY=.' .env && ! grep -q '^SECRET_KEY=change-me' .env || { echo "Set a unique SECRET_KEY in .env before exposing the API." >&2; exit 1; }
	$(COMPOSE) up -d --build db backend
	$(COMPOSE) stop frontend >/dev/null 2>&1 || true
	EXPO_PUBLIC_USE_METRO_PROXY=true BACKEND_PROXY_TARGET=http://backend:8000 $(COMPOSE) run --rm --service-ports frontend npx expo start --tunnel

android-dev-build: env
	@grep -q '^EXPO_TOKEN=.' .env || { echo "Set EXPO_TOKEN in .env before building." >&2; exit 1; }
	$(COMPOSE) run --rm --no-deps frontend npm install --package-lock-only
	$(COMPOSE) run --rm --no-deps -e EAS_NO_VCS=1 frontend npx --yes eas-cli@latest build --platform android --profile development

down:
	$(COMPOSE) down --remove-orphans

restart: down up

re: clean
	$(COMPOSE) build --no-cache
	$(COMPOSE) up -d --force-recreate

logs:
	if [ -n "$(SERVICE)" ]; then \
		case "$(SERVICE)" in \
			db|backend|frontend) $(COMPOSE) logs -f "$(SERVICE)" ;; \
			*) echo "Invalid SERVICE: $(SERVICE). Use db, backend, or frontend."; exit 1 ;; \
		esac; \
	else \
		$(COMPOSE) logs -f; \
	fi

ps:
	$(COMPOSE) ps

test: lint
	$(COMPOSE) run --rm backend pytest

migrate:
	$(COMPOSE) run --rm backend alembic upgrade head

migration:
	$(COMPOSE) run --rm backend alembic revision --autogenerate -m "$(m)"

seed:
	$(COMPOSE) run --rm backend python -m app.db.seed

seed-reset:
	$(COMPOSE) run --rm backend python -m app.db.seed --reset

psql:
	$(COMPOSE) exec db sh -c 'psql -U $$POSTGRES_USER -d $$POSTGRES_DB'

lint:
	$(COMPOSE) run --rm backend ruff check app tests
	$(COMPOSE) run --rm frontend npm run lint

format:
	$(COMPOSE) run --rm backend ruff format app tests
	$(COMPOSE) run --rm frontend npm run format

clean:
	$(COMPOSE) --profile tunnel down -v --remove-orphans

loadtest: env
	COMPOSE="$(COMPOSE)" STEPS="$(STEPS)" DURATION="$(DURATION)" ./loadtest/run.sh
