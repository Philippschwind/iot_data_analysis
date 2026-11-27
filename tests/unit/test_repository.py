
import pytest

from backend.database.repository import SensorRepository


pytestmark = pytest.mark.unit


def test_parse_valid_reading(sensor_data):
    repository = SensorRepository()

    reading = repository._parse_reading(sensor_data)

    assert reading.device_id == sensor_data["device_id"]
    assert reading.acceleration_x == sensor_data["x"]
    assert reading.acceleration_y == sensor_data["y"]
    assert reading.acceleration_z == sensor_data["z"]
    assert reading.activity == sensor_data["mode"]
    assert reading.timestamp.tzinfo is not None


@pytest.mark.parametrize(
    "field",
    ["device_id", "timestamp", "x", "y", "z", "mode"],
)
def test_missing_field(sensor_data, field):
    repository = SensorRepository()

    del sensor_data[field]

    with pytest.raises(KeyError):
        repository._parse_reading(sensor_data)


@pytest.mark.parametrize(
    "invalid_value",
    ["invalid", None, float("nan"), float("inf")],
)
def test_invalid_acceleration(sensor_data, invalid_value):
    repository = SensorRepository()

    sensor_data["x"] = invalid_value

    with pytest.raises((ValueError, TypeError)):
        repository._parse_reading(sensor_data)


def test_timestamp_without_timezone(sensor_data):
    repository = SensorRepository()

    sensor_data["timestamp"] = "2026-11-20T13:11:21"

    with pytest.raises(ValueError):
        repository._parse_reading(sensor_data)


def test_invalid_timestamp(sensor_data):
    repository = SensorRepository()

    sensor_data["timestamp"] = "invalid-timestamp"

    with pytest.raises(ValueError):
        repository._parse_reading(sensor_data)


@pytest.mark.parametrize("device_id", ["", " ", None, 123])
def test_invalid_device_id(sensor_data, device_id):
    repository = SensorRepository()

    sensor_data["device_id"] = device_id

    with pytest.raises(ValueError):
        repository._parse_reading(sensor_data)
