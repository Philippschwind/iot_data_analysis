from datetime import datetime, timedelta, timezone

import pandas as pd

from api_client import APIClient
from data_processing import prepare_readings
from config import (
    MAX_READINGS,
    FETCH_OVERLAP_SECONDS
)


class DataManager:
    """Manage historical and live sensor data."""

    def __init__(self, client: APIClient):
        self.client = client
        self.data = prepare_readings([])
        self.device_id = None
        self.window_seconds = None
        self.last_update = None
        self.truncated = False

    def reset(self) -> None:
        """Reset the local data buffer."""

        self.data = prepare_readings([])
        self.device_id = None
        self.window_seconds = None
        self.last_update = None
        self.truncated = False

    def _fetch(
        self,
        device_id: str,
        start_time: datetime,
        end_time: datetime
    ) -> pd.DataFrame:
        """Retrieve and process readings."""

        readings = self.client.get_readings(
            device_id=device_id,
            start_time=start_time,
            end_time=end_time,
            limit=MAX_READINGS
        )

        self.truncated = len(readings) >= MAX_READINGS

        return prepare_readings(readings)

    def load_historical_data(
        self,
        device_id: str,
        start_time: datetime,
        end_time: datetime
    ) -> pd.DataFrame:
        """Load readings from a fixed time range."""

        if start_time >= end_time:
            raise ValueError(
                "Start time must be before end time."
            )

        return self._fetch(
            device_id=device_id,
            start_time=start_time,
            end_time=end_time
        )

    def update_live_data(
        self,
        device_id: str,
        window_seconds: int
    ) -> pd.DataFrame:
        """Update the rolling live data window."""

        if window_seconds <= 0:
            raise ValueError(
                "Time window must be positive."
            )

        now = datetime.now(timezone.utc)

        window_start = now - timedelta(
            seconds=window_seconds
        )

        # Reset when device or time window changes
        if (
            self.device_id != device_id
            or self.window_seconds != window_seconds
        ):
            self.reset()

            self.device_id = device_id
            self.window_seconds = window_seconds

        # Initial request or recovery after a long pause
        if (
            self.last_update is None
            or self.last_update < window_start
        ):
            fetch_start = window_start

        else:
            fetch_start = max(
                window_start,
                self.last_update - timedelta(
                    seconds=FETCH_OVERLAP_SECONDS
                )
            )

        new_data = self._fetch(
            device_id=device_id,
            start_time=fetch_start,
            end_time=now
        )

        # Merge existing and newly received data
        if self.data.empty:
            combined = new_data.copy()

        elif new_data.empty:
            combined = self.data.copy()

        else:
            combined = pd.concat(
                [self.data, new_data],
                ignore_index=True
            )

        if not combined.empty:

            # Prefer database IDs for deduplication
            if (
                "id" in combined.columns
                and combined["id"].notna().all()
            ):
                combined = combined.drop_duplicates(
                    subset=["id"],
                    keep="last"
                )

            else:
                combined = combined.drop_duplicates(
                    subset=[
                        "device_id",
                        "timestamp",
                        "x",
                        "y",
                        "z",
                        "mode"
                    ],
                    keep="last"
                )

            # Remove readings outside the time window
            combined = combined[
                (combined["timestamp"] >= window_start)
                & (combined["timestamp"] <= now)
            ]

            combined = combined.sort_values(
                "timestamp"
            )

            if len(combined) > MAX_READINGS:
                self.truncated = True

            combined = combined.tail(MAX_READINGS)

        self.data = combined.reset_index(drop=True)
        self.last_update = now

        return self.data.copy()