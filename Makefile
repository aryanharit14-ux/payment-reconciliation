COMPOSE = docker compose

.PHONY: demo test stop
demo:
	$(COMPOSE) up -d --build --wait api
	$(COMPOSE) exec -T api alembic upgrade head
	$(COMPOSE) exec -T api python -m app.demo

test:
	$(COMPOSE) -p payrec_tests run --build --rm api python -m pytest -q

stop:
	$(COMPOSE) down

DASHBOARD_COMPOSE = docker compose -f compose.yaml -f compose.dashboard.yaml
.PHONY: dashboard dashboard-login dashboard-stop
dashboard: demo
	$(DASHBOARD_COMPOSE) run --build --rm dashboard-setup

dashboard-login:
	$(DASHBOARD_COMPOSE) run --rm --no-deps dashboard-setup python -m scripts.dashboard --login

dashboard-stop:
	$(DASHBOARD_COMPOSE) down

.PHONY: investigation-api
investigation-api:
	$(COMPOSE) run --build --rm api alembic upgrade head
	$(COMPOSE) run --rm -p 127.0.0.1:8001:8001 api uvicorn app.episode_api:app --host 0.0.0.0 --port 8001

.PHONY: investigation-demo benchmark
investigation-demo:
	python3 -m simulator.investigation

benchmark:
	python3 -m simulator.benchmark
