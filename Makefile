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
