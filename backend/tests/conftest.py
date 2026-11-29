import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("DB_PASSWORD", "test-password")
os.environ.setdefault("JWT_SECRET", "test-secret-with-at-least-32-characters")

from app.database import Base, get_db
from app.main import app


@pytest.fixture
def database():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def foreign_keys(connection, record):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def client(database):
    sessions = sessionmaker(bind=database, expire_on_commit=False)

    def test_session():
        with sessions() as session:
            yield session

    app.dependency_overrides[get_db] = test_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
