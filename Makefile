.PHONY: install run-backend run-frontend test docker-up docker-down migrate lint

install:
	pip install -r requirements.txt

run-backend:
	uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

run-frontend:
	streamlit run frontend/app.py

test:
	pytest -v

docker-up:
	docker compose up --build

docker-down:
	docker compose down

migrate:
	alembic upgrade head

migration:
	alembic revision --autogenerate -m "$(msg)"

benchmark:
	python -m evaluation.benchmark_runner --models gpt-4o-mini --experiment-name "Local Benchmark"
