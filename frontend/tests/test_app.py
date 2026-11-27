from pathlib import Path
from unittest.mock import Mock

import pytest

from streamlit.testing.v1 import AppTest

from api_client import APIClient, APIClientError


APP_PATH = (
    Path(__file__).resolve().parents[1]
    / "app.py"
)


@pytest.fixture
def mock_api_client(sample_readings):
    client = Mock(spec=APIClient)

    client.check_health.return_value = True

    client.get_readings.return_value = (
        sample_readings
    )

    client.get_latest_reading.return_value = (
        sample_readings[-1]
    )

    return client


@pytest.fixture
def app(mock_api_client):
    at = AppTest.from_file(
        str(APP_PATH),
        default_timeout=10
    )

    at.session_state["api_client"] = (
        mock_api_client
    )

    return at


def test_app_starts(app):
    app.run()

    assert len(app.exception) == 0

    assert app.title[0].value == (
        "IoT Motion Dashboard"
    )


def test_live_monitoring_metrics(app):
    app.run()

    assert len(app.exception) == 0

    metrics = {
        metric.label: metric.value
        for metric in app.metric
    }

    assert "Device status" in metrics
    assert "Samples" in metrics
    assert metrics["Latest mode"] == "shaking"


def test_switch_to_historical_mode(app):
    app.run()

    monitoring_mode = next(
        widget
        for widget in app.radio
        if widget.label == "Monitoring mode"
    )

    monitoring_mode.set_value(
        "Historical Analysis"
    ).run()

    assert len(app.exception) == 0

    assert len(app.date_input) == 2
    assert len(app.time_input) == 2


def test_disable_auto_refresh(app):
    app.run()

    toggle = next(
        widget
        for widget in app.toggle
        if widget.label == "Automatic refresh"
    )

    toggle.set_value(False).run()

    assert len(app.exception) == 0

    messages = [
        element.value
        for element in app.success
    ]

    assert "Automatic refresh paused" in messages


def test_backend_connection_error(
    app,
    mock_api_client
):
    mock_api_client.get_readings.side_effect = (
        APIClientError("Backend unavailable")
    )

    app.run()

    assert len(app.exception) == 0

    assert any(
        "Backend unavailable" in error.value
        for error in app.error
    )


def test_no_sensor_data(
    app,
    mock_api_client
):
    mock_api_client.get_readings.return_value = []
    mock_api_client.get_latest_reading.return_value = None

    app.run()

    assert len(app.exception) == 0

    assert any(
        "No sensor data available" in info.value
        for info in app.info
    )