
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from backend.api.app import app
from backend.api.routes import readings
from backend.database.repository import SensorRepository


pytestmark = pytest.mark.unit


@pytest.fixture
def repository(monkeypatch):
    mock = Mock(spec=SensorRepository)

    monkeypatch.setattr(
        readings,
        "repository",
        mock,
    )

    return mock


@pytest.fixture
def client(repository):
    with TestClient(app) as client:
        yield client


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_get_readings(
    client, repository, sensor_data
):
    repository.get_readings.return_value = [
        {"id": 1, **sensor_data}
    ]

    response = client.get("/readings")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["device_id"] == "raspberry01"


def test_get_readings_with_filters(client, repository):
    repository.get_readings.return_value = []

    response = client.get(
        "/readings",
        params={
            "device_id": "raspberry01",
            "activity": "shaking",
            "limit": 20,
        },
    )

    assert response.status_code == 200

    repository.get_readings.assert_called_once_with(
        device_id="raspberry01",
        activity="shaking",
        start_time=None,
        end_time=None,
        limit=20,
        offset=0,
    )


def test_get_latest(
    client, repository, sensor_data
):
    repository.get_latest.return_value = {
        "id": 1,
        **sensor_data,
    }

    response = client.get("/readings/latest")

    assert response.status_code == 200
    assert response.json()["mode"] == "shaking"


def test_get_latest_not_found(client, repository):
    repository.get_latest.return_value = None

    response = client.get("/readings/latest")

    assert response.status_code == 404


@pytest.mark.parametrize("limit", [0, -1, 10001])
def test_invalid_limit(client, repository, limit):
    response = client.get(
        "/readings",
        params={"limit": limit},
    )

    assert response.status_code == 422

    repository.get_readings.assert_not_called()
