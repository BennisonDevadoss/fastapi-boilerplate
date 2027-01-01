# Variables
PYTHON = uv run
ALEMBIC = uv run alembic
CELERY = uv run celery
ENVIRONMENT ?= development
ENV_FILE ?= .env.$(ENVIRONMENT)
HOST ?= 127.0.0.1
PORT ?= 8000
OPENAPI_FILE ?= openapi.json
COMPOSE = ENV_FILE=$(ENV_FILE) docker compose --env-file $(ENV_FILE)

export ENVIRONMENT

# Colors for help message
CYAN := \033[36m
RESET := \033[0m

.DEFAULT_GOAL := help
.PHONY: help install setup run dev upgrade downgrade revision seed worker test lint format docker-up docker-down clean openapi

help: ## Show this help message
	@echo "Usage: make [target]"
	@echo ""
	@echo "Targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(CYAN)%-20s$(RESET) %s\n", $$1, $$2}'

install: ## Install dependencies using uv
	uv sync

setup: install ## Initial project setup (install, create the env file with a JWT secret)
	@if [ -f $(ENV_FILE) ]; then \
		echo "$(ENV_FILE) already exists, leaving it untouched"; \
	else \
		sed "s/^JWT_SECRET_KEY=$$/JWT_SECRET_KEY=$$(openssl rand -hex 32)/" .env.example > $(ENV_FILE); \
		echo "Created $(ENV_FILE)"; \
	fi

run: ## Run the FastAPI application (no reload)
	$(PYTHON) fastapi run --host $(HOST) --port $(PORT)

dev: ## Run the FastAPI application with reload
	$(PYTHON) fastapi dev --host $(HOST) --port $(PORT)

upgrade: ## Run database migrations
	$(ALEMBIC) upgrade head

downgrade: ## Revert the last database migration
	$(ALEMBIC) downgrade -1

revision: ## Create a new database migration (usage: make revision m="migration message")
	$(ALEMBIC) revision --autogenerate -m "$(m)"

seed: ## Seed the database with initial data (safe to re-run)
	$(PYTHON) python -m app.seeders.seed

worker: ## Run Celery worker
	$(CELERY) -A app.queues.worker worker --loglevel=info -Q default,email

test: ## Run the test suite (needs PostgreSQL, see README)
	$(PYTHON) pytest

lint: ## Check linting and formatting
	$(PYTHON) ruff check .
	$(PYTHON) ruff format --check .

format: ## Fix linting and format the code
	$(PYTHON) ruff check --fix .
	$(PYTHON) ruff format .

docker-up: ## Build and start all services using docker compose
	$(COMPOSE) up -d --build

docker-down: ## Stop services using docker compose
	$(COMPOSE) down

clean: ## Clean up cache files
	find . -path ./.venv -prune -o -type d \( -name "__pycache__" -o -name ".pytest_cache" -o -name ".ruff_cache" \) -prune -exec rm -rf {} +

openapi: ## Export the OpenAPI schema, to generate API clients (OPENAPI_FILE=path)
	$(PYTHON) python -m scripts.export_openapi $(OPENAPI_FILE)
