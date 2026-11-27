
import pytest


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
