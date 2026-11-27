from datetime import timedelta
from unittest.mock import Mock

import pandas as pd
import pytest

from freezegun import freeze_time

from api_client import APIClient, APIClientError
from data_manager import DataManager
from config import MAX_READINGS, FETCH_OVERLAP_SECONDS


@pytest.fixture
def mock_client():
    return Mock(spec=APIClient)


@pytest.fixture
def manager(mock_client):
    return DataManager(mock_client)


def test_initial_live_request(
    manager,
    mock_client,
    sample_readings,
    reference_time
):
    mock_client.get_readings.return_value = (
        sample_readings
    )

    with freeze_time(reference_time):
        df = manager.update_live_data(
            device_id="raspberry01",
            window_seconds=60
        )

    assert len(df) == 3

    mock_client.get_readings.assert_called_once_with(
        device_id="raspberry01",
        start_time=(
            reference_time - timedelta(seconds=60)
        ),
        end_time=reference_time,
        limit=MAX_READINGS
    )


def test_incremental_update(
    manager,
    mock_client,
    sample_readings,
    reference_time
):
    new_reading = {
        **sample_readings[-1],
        "id": 4,
        "timestamp": (
            reference_time + timedelta(seconds=1)
        ).isoformat()
    }

    mock_client.get_readings.side_effect = [
        sample_readings,
        [sample_readings[-1], new_reading]
    ]

    with freeze_time(reference_time) as clock:

        manager.update_live_data(
            "raspberry01",
            60
        )

        clock.tick(timedelta(seconds=2))

        df = manager.update_live_data(
            "raspberry01",
            60
        )

    assert len(df) == 4
    assert df["id"].tolist() == [1, 2, 3, 4]

    call = mock_client.get_readings.call_args

    assert call.kwargs["start_time"] == (
        reference_time - timedelta(
            seconds=FETCH_OVERLAP_SECONDS
        )
    )


def test_duplicate_readings(
    manager,
    mock_client,
    sample_readings,
    reference_time
):
    mock_client.get_readings.return_value = (
        sample_readings
    )

    with freeze_time(reference_time) as clock:

        manager.update_live_data(
            "raspberry01", 60
        )

        clock.tick(timedelta(seconds=1))

        df = manager.update_live_data(
            "raspberry01", 60
        )

    assert len(df) == 3
    assert df["id"].is_unique


def test_remove_old_readings(
    manager,
    mock_client,
    sample_readings,
    reference_time
):
    mock_client.get_readings.side_effect = [
        sample_readings,
        []
    ]

    with freeze_time(reference_time) as clock:

        manager.update_live_data(
            "raspberry01", 5
        )

        clock.tick(timedelta(seconds=3))

        df = manager.update_live_data(
            "raspberry01", 5
        )

    assert df["id"].tolist() == [2, 3]


def test_device_change(
    manager,
    mock_client,
    sample_readings,
    reference_time
):
    second_device_readings = [
        {
            **reading,
            "device_id": "raspberry02",
            "id": reading["id"] + 100
        }
        for reading in sample_readings
    ]

    mock_client.get_readings.side_effect = [
        sample_readings,
        second_device_readings
    ]

    with freeze_time(reference_time):

        manager.update_live_data(
            "raspberry01", 60
        )

        df = manager.update_live_data(
            "raspberry02", 60
        )

    assert len(df) == 3
    assert df["device_id"].unique().tolist() == [
        "raspberry02"
    ]


def test_time_window_change(
    manager,
    mock_client,
    sample_readings,
    reference_time
):
    mock_client.get_readings.return_value = (
        sample_readings
    )

    with freeze_time(reference_time):

        manager.update_live_data(
            "raspberry01", 60
        )

        manager.update_live_data(
            "raspberry01", 300
        )

    call = mock_client.get_readings.call_args

    assert call.kwargs["start_time"] == (
        reference_time - timedelta(seconds=300)
    )

    assert manager.window_seconds == 300


def test_failed_update_preserves_data(
    manager,
    mock_client,
    sample_readings,
    reference_time
):
    mock_client.get_readings.side_effect = [
        sample_readings,
        APIClientError("Backend unavailable")
    ]

    with freeze_time(reference_time) as clock:

        initial_data = manager.update_live_data(
            "raspberry01", 60
        )

        last_update = manager.last_update

        clock.tick(timedelta(seconds=2))

        with pytest.raises(APIClientError):
            manager.update_live_data(
                "raspberry01", 60
            )

    pd.testing.assert_frame_equal(
        manager.data,
        initial_data
    )

    assert manager.last_update == last_update


def test_historical_data(
    manager,
    mock_client,
    sample_readings,
    reference_time
):
    mock_client.get_readings.return_value = (
        sample_readings
    )

    start_time = (
        reference_time - timedelta(minutes=1)
    )

    df = manager.load_historical_data(
        device_id="raspberry01",
        start_time=start_time,
        end_time=reference_time
    )

    assert len(df) == 3

    mock_client.get_readings.assert_called_once_with(
        device_id="raspberry01",
        start_time=start_time,
        end_time=reference_time,
        limit=MAX_READINGS
    )


def test_invalid_historical_range(
    manager,
    reference_time
):
    with pytest.raises(ValueError):
        manager.load_historical_data(
            device_id="raspberry01",
            start_time=reference_time,
            end_time=reference_time
        )


@pytest.mark.parametrize("window", [0, -1])
def test_invalid_time_window(manager, window):
    with pytest.raises(ValueError):
        manager.update_live_data(
            "raspberry01",
            window
        )


def test_reset(
    manager,
    mock_client,
    sample_readings,
    reference_time
):
    mock_client.get_readings.return_value = (
        sample_readings
    )

    with freeze_time(reference_time):
        manager.update_live_data(
            "raspberry01", 60
        )

    manager.reset()

    assert manager.data.empty
    assert manager.last_update is None
    assert manager.device_id is None
    assert manager.window_seconds is None
    assert manager.truncated is False


def test_reading_limit_reached(
    manager,
    mock_client,
    sample_readings,
    reference_time,
    monkeypatch
):
    monkeypatch.setattr(
        "data_manager.MAX_READINGS", 3
    )

    mock_client.get_readings.return_value = (
        sample_readings
    )

    with freeze_time(reference_time):
        manager.update_live_data(
            "raspberry01", 60
        )

    assert manager.truncated is True