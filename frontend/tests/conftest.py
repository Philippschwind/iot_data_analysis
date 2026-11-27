from datetime import datetime, timedelta, timezone

import pytest

from data_processing import prepare_readings


@pytest.fixture
def reference_time():
    return datetime(
        2026, 11, 27, 12, 0, 0,
        tzinfo=timezone.utc
    )


@pytest.fixture
def sample_readings(reference_time):
    return [
        {
            "id": 1,
            "device_id": "raspberry01",
            "timestamp": (
                reference_time - timedelta(seconds=3)
            ).isoformat(),
            "x": 0.0,
            "y": 0.0,
            "z": 0.0,
            "mode": "lying"
        },
        {
            "id": 2,
            "device_id": "raspberry01",
            "timestamp": (
                reference_time - timedelta(seconds=2)
            ).isoformat(),
            "x": 0.0,
            "y": 0.0,
            "z": 3.0,
            "mode": "standing"
        },
        {
            "id": 3,
            "device_id": "raspberry01",
            "timestamp": (
                reference_time - timedelta(seconds=1)
            ).isoformat(),
            "x": 3.0,
            "y": 4.0,
            "z": 0.0,
            "mode": "shaking"
        }
    ]


@pytest.fixture
def sample_dataframe(sample_readings):
    return prepare_readings(sample_readings)