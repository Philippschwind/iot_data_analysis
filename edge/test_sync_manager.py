
import logging
import os
import time
from pathlib import Path

from dotenv import load_dotenv

from edge.local_storage import LocalStorage
from edge.mqtt_publisher import MQTTPublisher
from edge.sync_manager import SyncManager


EDGE_DIR = Path(__file__).resolve().parents[0]
BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(EDGE_DIR / ".env")

logger = logging.getLogger(__name__)


def main():
    logging.basicConfig(level=logging.INFO)

    storage = LocalStorage(
        BASE_DIR / "edge" / "simulation_output" / "pending"
    )

    publisher = MQTTPublisher(
        host=os.environ["MQTT_HOST"],
        port=int(os.getenv("MQTT_PORT", "1883")),
        device_id=os.getenv(
            "DEVICE_ID",
            "raspberry01",
        ),
        qos=1,
    )

    sync_manager = SyncManager(
        storage=storage,
        publisher=publisher,
        ack_timeout=10.0,
        retry_min_delay=2.0,
        retry_max_delay=60.0,
    )

    try:
        # Connect asynchronously, even if broker is offline.
        publisher.connect(wait=False)

        sync_manager.start()

        while True:
            logger.info(
                "Pending batches: %d | Storage: %d bytes",
                storage.get_pending_count(),
                storage.get_storage_size(),
            )

            time.sleep(5)

    except KeyboardInterrupt:
        logger.info("Shutting down")

    finally:
        sync_manager.stop()
        publisher.disconnect()


if __name__ == "__main__":
    main()
