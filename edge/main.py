"""Run the simulated edge device with a persistent MQTT outbox."""
import logging
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from edge.batch_buffer import BatchBuffer
from edge.data_simulation import simulate
from edge.local_storage import LocalStorage
from edge.mqtt_publisher import MQTTPublisher
from edge.sync_manager import SyncManager

BASE_DIR = Path(__file__).resolve().parents[0]
logger = logging.getLogger(__name__)


def collect(buffer, storage, sample_rate_hz, seed=42):
    """Repeat simulation scenarios, pacing samples against a monotonic clock."""
    while True:
        start = time.monotonic()
        for index, item in enumerate(simulate(sample_rate_hz=sample_rate_hz, seed=seed)):
            time.sleep(max(0, start + index / sample_rate_hz - time.monotonic()))
            batch = buffer.add(item.sample)
            if batch is not None:
                storage.save_batch(batch)
                logger.info('Stored local batch %s', batch.batch_id)
        # Do not combine samples from different simulation timelines.
        batch = buffer.flush()
        if batch is not None:
            storage.save_batch(batch)
        time.sleep(max(0, start + (index + 1) / sample_rate_hz - time.monotonic()))
        seed += 1


def main():
    load_dotenv(BASE_DIR / '.env')
    logging.basicConfig(level=logging.INFO)
    device_id = os.getenv('DEVICE_ID', os.getenv('MQTT_DEVICE_ID', 'raspberry01'))
    rate = int(os.getenv('EDGE_SAMPLE_RATE_HZ', '50'))
    size = int(os.getenv('EDGE_BATCH_SIZE', '500'))
    if not 25 <= rate <= 200 or not 1 <= size <= 10000:
        raise ValueError('Invalid sample rate or batch size')
    directory = BASE_DIR / os.getenv('EDGE_STORAGE_DIR', 'edge/simulation_output/pending')
    storage = LocalStorage(directory)
    buffer = BatchBuffer(device_id, rate, size)
    publisher = MQTTPublisher(host=os.environ['MQTT_HOST'], port=int(os.getenv('MQTT_PORT', '1883')), device_id=device_id, qos=1)
    manager = SyncManager(storage, publisher)
    try:
        publisher.connect(wait=False)
        manager.start()
        collect(buffer, storage, rate)
    except KeyboardInterrupt:
        logger.info('Stopping acquisition')
    finally:
        try:
            batch = buffer.flush()
            if batch is not None:
                storage.save_batch(batch)
        finally:
            try:
                manager.stop()
            finally:
                publisher.disconnect()


if __name__ == '__main__':
    main()
