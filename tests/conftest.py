import pytest
from alembic import command
from alembic.config import Config
from app.db import engine

@pytest.fixture(scope="session", autouse=True)
def migrated_database():
    command.upgrade(Config("alembic.ini"), "head")

@pytest.fixture
def conn(migrated_database):
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            yield connection
        finally:
            transaction.rollback()
