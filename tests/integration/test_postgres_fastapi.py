from datetime import datetime, timezone

import pytest

from backend.database.repository import SensorRepository


pytestmark = pytest.mark.integration


def test_repository_persists_and_reads_sensor_data(
    integration_sensor_data,
    postgres_ready,
):
    repository = SensorRepository()

    reading_id = repository.save(integration_sensor_data)
    readings = repository.get_readings(
        device_id=integration_sensor_data["device_id"],
    )

    assert reading_id > 0
    assert len(readings) == 1
    assert readings[0]["id"] == reading_id
    assert readings[0]["device_id"] == integration_sensor_data["device_id"]
    assert readings[0]["x"] == integration_sensor_data["x"]
    assert readings[0]["mode"] == integration_sensor_data["mode"]


def test_repository_batch_and_latest_filter(
    integration_sensor_data,
    sensor_batch,
    postgres_ready,
):
    repository = SensorRepository()
    batch = [
        {
            **reading,
            "device_id": integration_sensor_data["device_id"],
        }
        for reading in sensor_batch
    ]

    assert repository.save_batch(batch) == len(batch)

    latest = repository.get_latest(
        device_id=integration_sensor_data["device_id"],
    )

    assert latest is not None
    assert latest["device_id"] == integration_sensor_data["device_id"]
    assert latest["x"] == 9.0


def test_fastapi_reads_from_postgres(
    integration_client,
    integration_sensor_data,
    postgres_ready,
):
    SensorRepository().save(integration_sensor_data)

    response = integration_client.get(
        "/readings",
        params={"device_id": integration_sensor_data["device_id"]},
    )

    assert response.status_code == 200
    result = response.json()
    assert len(result) == 1
    assert result[0]["device_id"] == integration_sensor_data["device_id"]
    assert result[0]["x"] == integration_sensor_data["x"]
    assert result[0]["y"] == integration_sensor_data["y"]
    assert result[0]["z"] == integration_sensor_data["z"]
    assert result[0]["mode"] == integration_sensor_data["mode"]
    api_timestamp = result[0]["timestamp"].replace("Z", "+00:00")
    assert datetime.fromisoformat(api_timestamp).astimezone(
        timezone.utc
    ) == datetime.fromisoformat(integration_sensor_data["timestamp"])

    latest_response = integration_client.get(
        "/readings/latest",
        params={"device_id": integration_sensor_data["device_id"]},
    )

    assert latest_response.status_code == 200
    assert latest_response.json()["device_id"] == integration_sensor_data[
        "device_id"
    ]
