.PHONY: up down test lint load eval
up:
	docker compose up --build
down:
	docker compose down -v
test:
	pytest
lint:
	ruff check .
load:
	docker compose run --rm backend python -m backend.scripts.load_data
eval:
	docker compose run --rm backend python -m backend.evals.run
