
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

from edge.local_storage import LocalStorage
from edge.mqtt_publisher import MQTTPublisher


load_dotenv(Path(__file__).resolve().parent / ".env")

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)


def handle_ack(data: dict):
    logger.info("Application ACK received: %s", data)


def main():

    storage = LocalStorage(
        Path(__file__).resolve().parent / "simulation_output" / "pending"
    )

    publisher = MQTTPublisher(
        host=os.environ["MQTT_HOST"],
        port=int(os.getenv("MQTT_PORT", "1883")),
        device_id=os.getenv("MQTT_DEVICE_ID", "raspberry01"),
    )

    publisher.set_ack_callback(handle_ack)

    try:
        publisher.connect()

        pending = storage.get_pending_batches()

        logger.info(
            "Found %s pending batches",
            len(pending),
        )

        if not pending:
            logger.warning("No batches available")
            return

        # Send only one batch for the initial test
        batch_id = pending[0]
        batch = storage.get_batch(batch_id)

        success = publisher.publish_batch(batch)

        if success:
            logger.info(
                "Successfully transmitted batch %s",
                batch_id,
            )
        else:
            logger.error(
                "Failed to transmit batch %s",
                batch_id,
            )

        publisher.publish_status({
            "pending_batches": storage.get_pending_count(),
            "storage_used_bytes": storage.get_storage_size(),
        })

        # Keep the MQTT connection alive for ACK testing
        input("Press Enter to disconnect...")

    finally:
        publisher.disconnect()


if __name__ == "__main__":
    main()
