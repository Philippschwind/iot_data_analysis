
import pytest
from uuid import uuid4


@pytest.fixture
def sensor_data():
    """Return a valid sensor reading."""

    return {
        "device_id": "raspberry01",
        "timestamp": "2026-11-20T13:11:21.035327+00:00",
        "x": 2.4495,
        "y": -0.1633,
        "z": 3.8451,
        "mode": "shaking",
    }


@pytest.fixture
def sensor_batch(sensor_data):
    """Return a batch of valid sensor readings."""

    return [
        {
            **sensor_data,
            "x": float(i),
        }
        for i in range(10)
    ]


@pytest.fixture(scope="session")
def postgres_ready():
    """Make sure PostgreSQL is reachable and the schema exists.

    Integration tests are skipped when PostgreSQL is not running, so unit
    tests can still be executed without external services.
    """

    from sqlalchemy import text
    from sqlalchemy.exc import SQLAlchemyError

    from backend.database.connection import Base, engine

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        Base.metadata.create_all(bind=engine)
    except (OSError, SQLAlchemyError) as exc:
        pytest.skip(f"PostgreSQL is not available: {exc}")

    return engine


@pytest.fixture
def integration_sensor_data(sensor_data, postgres_ready):
    """Return test data with a device id isolated from other test runs."""

    from sqlalchemy import delete

    from backend.database.connection import SessionLocal
    from backend.database.models import SensorReading

    device_id = f"integration-{uuid4().hex}"
    data = {**sensor_data, "device_id": device_id}

    yield data

    with SessionLocal() as session:
        session.execute(
            delete(SensorReading).where(
                SensorReading.device_id == device_id
            )
        )
        session.commit()


@pytest.fixture
def integration_client(postgres_ready):
    """Return a FastAPI client connected to the real repository."""

    from fastapi.testclient import TestClient

    from backend.api.app import app

    with TestClient(app) as client:
        yield client
