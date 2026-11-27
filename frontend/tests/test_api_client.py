import pytest
import requests

from api_client import APIClient, APIClientError


BASE_URL = "http://test-backend:8000"


@pytest.fixture
def client():
    api_client = APIClient(
        base_url=BASE_URL,
        timeout=1
    )

    yield api_client

    api_client.close()


def test_health_check_success(client, requests_mock):
    requests_mock.get(
        f"{BASE_URL}/health",
        json={"status": "ok"}
    )

    assert client.check_health() is True


def test_health_check_failure(client, requests_mock):
    requests_mock.get(
        f"{BASE_URL}/health",
        status_code=503
    )

    assert client.check_health() is False


def test_get_readings(
    client,
    requests_mock,
    sample_readings
):
    requests_mock.get(
        f"{BASE_URL}/readings",
        json=sample_readings
    )

    result = client.get_readings(
        device_id="raspberry01",
        limit=100
    )

    assert result == sample_readings

    request = requests_mock.last_request

    assert request.method == "GET"
    assert request.qs["device_id"] == ["raspberry01"]
    assert request.qs["limit"] == ["100"]
    assert request.qs["offset"] == ["0"]


def test_get_readings_time_filter(
    client,
    requests_mock,
    reference_time
):
    requests_mock.get(
        f"{BASE_URL}/readings",
        json=[]
    )

    client.get_readings(
        start_time=reference_time
    )

    request = requests_mock.last_request

    assert request.qs["start_time"] == [
        reference_time.isoformat()
    ]


def test_get_readings_empty(client, requests_mock):
    requests_mock.get(
        f"{BASE_URL}/readings",
        json=[]
    )

    assert client.get_readings() == []


def test_get_latest_reading(
    client,
    requests_mock,
    sample_readings
):
    requests_mock.get(
        f"{BASE_URL}/readings/latest",
        json=sample_readings[-1]
    )

    result = client.get_latest_reading(
        device_id="raspberry01"
    )

    assert result["id"] == 3
    assert result["mode"] == "shaking"


def test_get_latest_reading_not_found(
    client,
    requests_mock
):
    requests_mock.get(
        f"{BASE_URL}/readings/latest",
        status_code=404
    )

    assert client.get_latest_reading() is None


@pytest.mark.parametrize(
    "status_code",
    [400, 422, 500, 503]
)
def test_http_errors(
    client,
    requests_mock,
    status_code
):
    requests_mock.get(
        f"{BASE_URL}/readings",
        status_code=status_code
    )

    with pytest.raises(
        APIClientError,
        match=f"HTTP {status_code}"
    ):
        client.get_readings()


def test_connection_error(client, requests_mock):
    requests_mock.get(
        f"{BASE_URL}/readings",
        exc=requests.exceptions.ConnectionError
    )

    with pytest.raises(
        APIClientError,
        match="Could not connect"
    ):
        client.get_readings()


def test_timeout(client, requests_mock):
    requests_mock.get(
        f"{BASE_URL}/readings",
        exc=requests.exceptions.Timeout
    )

    with pytest.raises(
        APIClientError,
        match="timed out"
    ):
        client.get_readings()


def test_invalid_json(client, requests_mock):
    requests_mock.get(
        f"{BASE_URL}/readings",
        text="Invalid JSON"
    )

    with pytest.raises(
        APIClientError,
        match="invalid JSON"
    ):
        client.get_readings()


@pytest.mark.parametrize("limit", [-1, 0, 10001])
def test_invalid_limit(client, limit):
    with pytest.raises(ValueError):
        client.get_readings(limit=limit)


def test_invalid_offset(client):
    with pytest.raises(ValueError):
        client.get_readings(offset=-1)