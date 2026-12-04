COMPOSE ?= docker compose
PYTEST  ?= pytest -q

.PHONY: help up down restart build logs ps test lint fmt eval seed ingest psql shell clean reset

help:
	@echo "make up      start everything (db, api, worker, seeder, web)"
	@echo "make test    run the automated test suite"
	@echo "make eval    run the evaluation set -> eval/results/latest.md"
	@echo "make lint    ruff + mypy + eslint"
	@echo "make seed    re-run the deterministic corpus loader"
	@echo "make logs    follow container logs"
	@echo "make reset   drop volumes and rebuild from zero"

up:
	$(COMPOSE) up -d --build
	@echo ""
	@echo "web   http://localhost:5173"
	@echo "api   http://localhost:8000/docs"
	@echo "login admin@demo.com / Demo@1234"

down:
	$(COMPOSE) down

restart:
	$(COMPOSE) restart api worker web

build:
	$(COMPOSE) build

logs:
	$(COMPOSE) logs -f --tail=120

ps:
	$(COMPOSE) ps

test:
	$(COMPOSE) run --rm api $(PYTEST)

lint:
	$(COMPOSE) run --rm api sh -c "ruff check app tests && mypy"
	cd web && npm run lint

fmt:
	$(COMPOSE) run --rm api sh -c "ruff format app tests && ruff check --fix app tests"

eval:
	$(COMPOSE) run --rm api python -m eval.run_eval

seed:
	$(COMPOSE) run --rm seeder

ingest:
	$(COMPOSE) run --rm api python -m seed.reindex

psql:
	$(COMPOSE) exec db psql -U rodic -d rodic

shell:
	$(COMPOSE) run --rm api bash

reset:
	$(COMPOSE) down -v
	$(COMPOSE) up -d --build

clean:
	$(COMPOSE) down -v --remove-orphans
