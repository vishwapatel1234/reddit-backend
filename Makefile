# Developer convenience targets.
# On Windows, run these commands directly or use `make` via Git Bash / WSL.
.DEFAULT_GOAL := help
.PHONY: help install dev run migrate revision downgrade test lint format typecheck up down logs

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

install:  ## Install runtime deps
	pip install -r requirements.txt

dev:  ## Install runtime + dev deps
	pip install -r requirements-dev.txt

run:  ## Run the API with autoreload
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

migrate:  ## Apply all migrations
	alembic upgrade head

revision:  ## Autogenerate a migration:  make revision m="add x"
	alembic revision --autogenerate -m "$(m)"

downgrade:  ## Roll back one migration
	alembic downgrade -1

test:  ## Run the test suite
	pytest

lint:  ## Lint with ruff
	ruff check app tests

format:  ## Auto-format with ruff
	ruff check --fix app tests && ruff format app tests

typecheck:  ## Static type check
	mypy app

up:  ## Start the full stack (db + api) via Docker
	docker compose up --build

down:  ## Stop the stack
	docker compose down
