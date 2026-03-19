# AWS Panoptik — Root Makefile (thin delegation only)

.PHONY: dev test lint build clean

dev:
	docker compose up

test:
	cd backend && pip install -e ".[dev]" --quiet && pytest
	cd frontend && npm test -- --run

lint:
	cd backend && ruff check src/ && mypy src/
	cd frontend && npm run lint && npm run typecheck

build:
	cd frontend && npm run build
	cd backend && docker build -t panoptik-backend .

clean:
	cd frontend && rm -rf dist node_modules
	cd backend && rm -rf __pycache__ .mypy_cache .ruff_cache .pytest_cache
