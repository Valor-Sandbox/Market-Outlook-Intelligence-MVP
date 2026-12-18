# Developer shortcuts. Run from the repository root.
API := services/api
UV  := cd $(API) && uv run

.PHONY: install up down logs migrate drift test lint format typecheck check

install:        ## Install API dependencies from the lockfile
	cd $(API) && uv sync --frozen

up:             ## Start postgres, redis, migrations, api and worker
	docker compose up -d --build

down:           ## Stop the stack and DELETE local volumes
	docker compose down -v

logs:
	docker compose logs -f api worker

migrate:        ## Apply migrations to DATABASE_URL
	$(UV) alembic upgrade head

drift:          ## Fail if ORM models and migrations disagree
	$(UV) alembic check

test:           ## Run the test suite (rebuilds the schema in TEST_DATABASE_URL)
	$(UV) pytest

lint:
	$(UV) ruff check .

format:
	$(UV) ruff format .

typecheck:
	$(UV) mypy app tests

check: lint typecheck drift test  ## Everything CI runs
	$(UV) ruff format --check .
