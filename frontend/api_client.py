import logging
from datetime import datetime
from typing import Any

import requests

from config import API_BASE_URL, API_TIMEOUT


logger = logging.getLogger(__name__)


class APIClientError(Exception):
    """Exception raised when an API request fails."""
    pass


class APIClient:

    def __init__(
        self,
        base_url: str = API_BASE_URL,
        timeout: float = API_TIMEOUT
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()

        self.session.headers.update({
            "Accept": "application/json"
        })

    def _request(
        self,
        method: str,
        endpoint: str,
        params: dict | None = None,
        json: dict | None = None
    ) -> Any:
        """Execute an HTTP request to the backend."""

        url = f"{self.base_url}/{endpoint.lstrip('/')}"

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                json=json,
                timeout=self.timeout
            )

            response.raise_for_status()

            return response.json()

        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out: %s", url)
            raise APIClientError(
                "Backend request timed out."
            ) from exc

        except requests.exceptions.ConnectionError as exc:
            logger.error("Connection failed: %s", url)
            raise APIClientError(
                "Could not connect to backend."
            ) from exc

        except requests.exceptions.HTTPError as exc:
            status_code = exc.response.status_code

            logger.error(
                "HTTP error %s: %s",
                status_code,
                url
            )

            raise APIClientError(
                f"Backend returned HTTP {status_code}."
            ) from exc

        except requests.exceptions.JSONDecodeError as exc:
            raise APIClientError(
                "Backend returned invalid JSON."
            ) from exc

        except requests.exceptions.RequestException as exc:
            raise APIClientError(
                f"Request failed: {exc}"
            ) from exc

    def check_health(self) -> bool:
        """Check whether the backend is available."""

        try:
            response = self._request(
                method="GET",
                endpoint="/health"
            )

            return response.get("status") == "ok"

        except APIClientError:
            return False

    def get_readings(
        self,
        device_id: str | None = None,
        activity: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 100,
        offset: int = 0
    ) -> list[dict]:
        """Retrieve sensor readings with optional filters."""

        if not 1 <= limit <= 10000:
            raise ValueError(
                "Limit must be between 1 and 10000."
            )

        if offset < 0:
            raise ValueError(
                "Offset must be non-negative."
            )

        params = {
            "device_id": device_id,
            "activity": activity,
            "start_time": (
                start_time.isoformat()
                if start_time is not None else None
            ),
            "end_time": (
                end_time.isoformat()
                if end_time is not None else None
            ),
            "limit": limit,
            "offset": offset
        }

        params = {
            key: value
            for key, value in params.items()
            if value is not None
        }

        return self._request(
            method="GET",
            endpoint="/readings",
            params=params
        )

    def get_latest_reading(
        self,
        device_id: str | None = None
    ) -> dict | None:
        """Retrieve the latest sensor reading."""

        params = {}

        if device_id is not None:
            params["device_id"] = device_id

        try:
            return self._request(
                method="GET",
                endpoint="/readings/latest",
                params=params
            )

        except APIClientError as exc:
            cause = exc.__cause__

            if (
                isinstance(cause, requests.exceptions.HTTPError)
                and cause.response is not None
                and cause.response.status_code == 404
            ):
                return None

            raise

    def close(self) -> None:
        """Close the HTTP session."""

        self.session.close()