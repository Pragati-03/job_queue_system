import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.database import Base, get_db
from app.main import app

from app.queue.job_queue import delayed_key, ready_key
from app.queue.redis_client import get_redis

@pytest.fixture(scope="session")
def engine():
    if not settings.test_database_url:
        pytest.exit("JQ_TEST_DATABASE_URL is not set", returncode=1)
    if settings.test_database_url == settings.database_url:
        pytest.exit("Test DB URL must differ from the main DB URL", returncode=1)
    test_engine = create_engine(settings.test_database_url, pool_pre_ping=True)
    Base.metadata.create_all(test_engine)
    yield test_engine
    Base.metadata.drop_all(test_engine)
    test_engine.dispose()


@pytest.fixture()
def db_session(engine):
    session = sessionmaker(bind=engine)()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(engine, monkeypatch):
    monkeypatch.setattr(settings, "queue_prefix", "jq:test")
    get_redis().delete(ready_key(), delayed_key())
    TestSession = sessionmaker(bind=engine)

    def override_get_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE jobs"))

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()