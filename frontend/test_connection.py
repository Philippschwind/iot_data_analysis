from datetime import datetime, timedelta, timezone
from pprint import pprint

from api_client import APIClient, APIClientError


def main():
    client = APIClient()

    try:
        print("Backend available:", client.check_health())

        print("\nLatest reading:")
        pprint(
            client.get_latest_reading(
                device_id="raspberry01"
            )
        )

        print("\nLast 5 readings:")
        pprint(
            client.get_readings(
                device_id="raspberry01",
                limit=5
            )
        )

        print("\nReadings from the last minute:")

        end_time = datetime.now(timezone.utc)
        start_time = end_time - timedelta(minutes=1)

        readings = client.get_readings(
            device_id="raspberry01",
            start_time=start_time,
            end_time=end_time,
            limit=1000
        )

        print(f"Received {len(readings)} readings.")

    except APIClientError as exc:
        print(f"API error: {exc}")

    finally:
        client.close()


if __name__ == "__main__":
    main()