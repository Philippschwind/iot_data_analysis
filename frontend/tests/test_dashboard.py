from datetime import timedelta

import pytest

from freezegun import freeze_time

from components.dashboard import get_device_status
from config import DEVICE_TIMEOUT_SECONDS


@pytest.mark.parametrize(
    "age_seconds, expected_status",
    [
        (0, "Online"),
        (5, "Online"),
        (DEVICE_TIMEOUT_SECONDS, "Online"),
        (DEVICE_TIMEOUT_SECONDS + 1, "Inactive"),
        (60, "Inactive"),
        (-5, "Clock mismatch")
    ]
)
def test_device_status(
    reference_time,
    age_seconds,
    expected_status
):
    latest = {
        "timestamp": (
            reference_time - timedelta(
                seconds=age_seconds
            )
        ).isoformat()
    }

    with freeze_time(reference_time):
        status = get_device_status(latest)

    assert status == expected_status


def test_missing_reading():
    assert get_device_status(None) == "Unknown"


def test_invalid_timestamp():
    latest = {
        "timestamp": "invalid"
    }

    assert get_device_status(latest) == "Unknown"