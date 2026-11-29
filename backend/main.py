
import logging
import time

from backend.mqtt_subscriber import MQTTSubscriber
from backend.database.connection import Base, engine
from backend.database.models import (
    SensorReading,
    SensorBatchRecord,
)
from backend.database.repository import (
    SensorRepository,
    SensorBatchWriter,
)
from backend.api.schemas import SensorBatchPayload


logger = logging.getLogger(__name__)


def main():
    logging.basicConfig(level=logging.INFO)

    # Initialize database tables
    Base.metadata.create_all(bind=engine)
    logger.info("Database initialized")

    repository = SensorRepository()

    # Writer for legacy single measurements
    batch_writer = SensorBatchWriter(
        repository=repository,
        batch_size=100,
        flush_interval=5.0,
    )

    # Handler for complete edge batches
    def handle_batch(data: dict) -> bool:
        batch = SensorBatchPayload.model_validate(data)

        inserted = repository.save_sensor_batch(batch)

        if inserted:
            logger.info(
                "Successfully stored batch %s (%d samples)",
                batch.batch_id,
                batch.sample_count,
            )
        else:
            logger.info(
                "Batch %s already stored",
                batch.batch_id,
            )

        return inserted

    subscriber = MQTTSubscriber(
        message_handler=batch_writer.add,
        batch_handler=handle_batch,
    )

    try:
        batch_writer.start()
        subscriber.connect()

        logger.info("Backend started")

        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        logger.info("Shutting down...")

    finally:
        try:
            subscriber.disconnect()
        finally:
            batch_writer.stop()


if __name__ == "__main__":
    main()
