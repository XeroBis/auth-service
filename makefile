.PHONY: up build down test test-all

up:
	docker compose up -d

build:
	docker compose up --build -d

down:
	docker compose down

# Fast: backend pytest suite only (no browser required).
test:
	cd backend && uv run pytest

# Complete: backend pytest + frontend Karma/Jasmine specs (needs a headless Chrome).
test-all: test
	cd frontend && npx ng test --watch=false --browsers=ChromeHeadless
