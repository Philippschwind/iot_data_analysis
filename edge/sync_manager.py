
import logging
import threading
import time

from edge.local_storage import LocalStorage
from edge.mqtt_publisher import MQTTPublisher


logger = logging.getLogger(__name__)


class SyncManager:
    """Synchronize locally stored batches with the backend."""

    def __init__(
        self,
        storage: LocalStorage,
        publisher: MQTTPublisher,
        ack_timeout: float = 10.0,
        publish_timeout: float = 5.0,
        poll_interval: float = 1.0,
        retry_min_delay: float = 2.0,
        retry_max_delay: float = 60.0,
    ):
        if min(
            ack_timeout,
            publish_timeout,
            poll_interval,
            retry_min_delay,
        ) <= 0:
            raise ValueError("Timeouts must be positive")

        if retry_max_delay < retry_min_delay:
            raise ValueError("Invalid retry configuration")

        self.storage = storage
        self.publisher = publisher

        self.ack_timeout = ack_timeout
        self.publish_timeout = publish_timeout
        self.poll_interval = poll_interval

        self.retry_min_delay = retry_min_delay
        self.retry_max_delay = retry_max_delay

        self._stop_event = threading.Event()
        self._ack_event = threading.Event()
        self._ack_lock = threading.Lock()

        self._pending_batch_id: str | None = None
        self._ack_received = False

        self._thread: threading.Thread | None = None

        self.publisher.set_ack_callback(self._on_ack)

    # --------------------------------------------------
    # Lifecycle
    # --------------------------------------------------

    def start(self):
        """Start synchronization in a background thread."""

        if self.is_running():
            return

        self._stop_event.clear()

        self._thread = threading.Thread(
            target=self._sync_loop,
            daemon=True,
            name="sync-manager",
        )

        self._thread.start()

        logger.info("SyncManager started")

    def stop(self):
        """Stop synchronization and wait for the worker."""

        self._stop_event.set()
        self._ack_event.set()

        if self._thread is not None:
            self._thread.join()
            self._thread = None

        logger.info("SyncManager stopped")

    def is_running(self) -> bool:
        return (
            self._thread is not None
            and self._thread.is_alive()
        )

    # --------------------------------------------------
    # Application ACK
    # --------------------------------------------------

    def _on_ack(self, data: dict):
        """Handle application ACK from the MQTT thread."""

        batch_id = data.get("batch_id")
        status = data.get("status")

        with self._ack_lock:
            if self._pending_batch_id is None:
                return

            if batch_id != self._pending_batch_id:
                logger.debug(
                    "Ignoring ACK for batch %s",
                    batch_id,
                )
                return

            if status != "stored":
                logger.warning(
                    "Unexpected ACK status: %s",
                    status,
                )
                return

            self._ack_received = True
            self._ack_event.set()

    def _prepare_ack(self, batch_id: str):
        """Register the batch before publishing."""

        with self._ack_lock:
            self._pending_batch_id = batch_id
            self._ack_received = False
            self._ack_event.clear()

    def _clear_ack(self):
        with self._ack_lock:
            self._pending_batch_id = None
            self._ack_received = False
            self._ack_event.clear()

    def _wait_for_ack(self) -> bool:
        deadline = time.monotonic() + self.ack_timeout

        while not self._stop_event.is_set():
            with self._ack_lock:
                if self._ack_received:
                    return True

            if not self.publisher.is_ready():
                return False

            remaining = deadline - time.monotonic()

            if remaining <= 0:
                return False

            self._ack_event.wait(
                timeout=min(remaining, 0.2)
            )

        return False

    # --------------------------------------------------
    # Batch synchronization
    # --------------------------------------------------

    def _sync_batch(self, batch_id: str) -> bool:
        """Upload one batch and delete it after confirmation."""

        if self._stop_event.is_set():
            return False

        if not self.publisher.is_ready():
            return False

        batch = self.storage.get_batch(batch_id)

        if batch is None:
            logger.warning("Batch not found: %s", batch_id)
            return False

        # Register ACK before publishing to avoid race conditions.
        self._prepare_ack(batch_id)

        try:
            if self._stop_event.is_set():
                return False

            logger.info("Uploading batch %s", batch_id)

            published = self.publisher.publish_batch(
                batch,
                timeout=self.publish_timeout,
            )

            if not published:
                logger.warning(
                    "MQTT publish failed: %s",
                    batch_id,
                )
                return False

            if not self._wait_for_ack():
                logger.warning(
                    "No application ACK for batch %s",
                    batch_id,
                )
                return False

            # Only delete after successful application ACK.
            self.storage.delete_batch(batch_id)

            logger.info(
                "Batch synchronized: %s",
                batch_id,
            )

            return True

        finally:
            self._clear_ack()

    # --------------------------------------------------
    # Background worker
    # --------------------------------------------------

    def _sync_loop(self):
        retry_delay = self.retry_min_delay

        while not self._stop_event.is_set():

            try:
                if not self.publisher.is_ready():
                    self._stop_event.wait(
                        self.poll_interval
                    )
                    continue

                pending = self.storage.get_pending_batches()

                if not pending:
                    retry_delay = self.retry_min_delay

                    self._stop_event.wait(
                        self.poll_interval
                    )
                    continue

                batch_id = pending[0]

                if self._sync_batch(batch_id):
                    retry_delay = self.retry_min_delay
                    continue

            except Exception:
                logger.exception(
                    "Batch synchronization failed"
                )

            if self._stop_event.is_set():
                break

            logger.info(
                "Retrying synchronization in %.1f seconds",
                retry_delay,
            )

            self._stop_event.wait(retry_delay)

            retry_delay = min(
                retry_delay * 2,
                self.retry_max_delay,
            )
