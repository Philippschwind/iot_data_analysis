
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from threading import Event
from typing import Callable

import paho.mqtt.client as mqtt
from dotenv import load_dotenv


logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[1]


class MQTTPublisher:

    def __init__(
        self,
        host: str,
        port: int = 1883,
        device_id: str = "raspberry01",
        qos: int = 1,
    ):
        self.host = host
        self.port = port
        self.device_id = device_id
        self.qos = qos

        # MQTT topics
        self.topic = f"devices/{device_id}/acceleration"
        self.batch_topic = f"devices/{device_id}/batches"
        self.status_topic = f"devices/{device_id}/status"
        self.ack_topic = f"devices/{device_id}/ack"

        # Connection state
        self.connected = Event()
        self.ack_ready = Event()

        self._ack_callback: Callable[[dict], None] | None = None
        self._ack_subscription_mid: int | None = None

        # MQTT client
        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"{device_id}-publisher",
        )

        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message
        self.client.on_subscribe = self._on_subscribe

        self.client.reconnect_delay_set(
            min_delay=1,
            max_delay=30,
        )

    # --------------------------------------------------
    # MQTT callbacks
    # --------------------------------------------------

    def _on_connect(
        self, client, userdata, flags, reason_code, properties
    ):
        self.ack_ready.clear()

        if reason_code != 0:
            self.connected.clear()
            logger.error("Connection failed: %s", reason_code)
            return

        self.connected.set()
        logger.info("Connected to MQTT broker")

        result, mid = client.subscribe(
            self.ack_topic,
            qos=1,
        )

        if result == mqtt.MQTT_ERR_SUCCESS:
            self._ack_subscription_mid = mid
        else:
            logger.error("ACK subscription failed: %s", result)

    def _on_subscribe(
        self, client, userdata, mid, reason_codes, properties
    ):
        if mid != self._ack_subscription_mid:
            return

        if not reason_codes or any(
            code.is_failure for code in reason_codes
        ):
            logger.error("ACK subscription rejected")
            return

        self.ack_ready.set()
        logger.info("Subscribed to %s", self.ack_topic)

    def _on_disconnect(
        self, client, userdata, flags, reason_code, properties
    ):
        self.connected.clear()
        self.ack_ready.clear()
        self._ack_subscription_mid = None

        logger.info(
            "Disconnected from MQTT broker: %s",
            reason_code,
        )

    def _on_message(self, client, userdata, message):
        if message.topic != self.ack_topic:
            return

        if message.retain:
            logger.warning("Ignoring retained ACK")
            return

        try:
            data = json.loads(
                message.payload.decode("utf-8")
            )

            if not isinstance(data, dict):
                raise ValueError("ACK must be a JSON object")

            batch_id = data.get("batch_id")
            status = data.get("status")

            if not isinstance(batch_id, str) or not batch_id:
                raise ValueError("Missing or invalid batch_id")

            if not isinstance(status, str) or not status:
                raise ValueError("Missing or invalid status")

            logger.info(
                "Received ACK: batch=%s, status=%s",
                batch_id,
                status,
            )

            if self._ack_callback is not None:
                self._ack_callback(data)

        except Exception:
            logger.exception("Failed to process ACK message")

    # --------------------------------------------------
    # Connection management
    # --------------------------------------------------

    def connect(
        self,
        timeout: float = 10.0,
        wait: bool = True,
    ):
        self.client.connect_async(
            self.host,
            self.port,
            keepalive=60,
        )

        self.client.loop_start()

        if wait and not self.ack_ready.wait(timeout):
            self.disconnect()

            raise TimeoutError(
                "Could not establish MQTT connection "
                "and ACK subscription"
            )

    def is_connected(self) -> bool:
        return self.connected.is_set()

    def is_ready(self) -> bool:
        return (
            self.connected.is_set()
            and self.ack_ready.is_set()
        )

    def disconnect(self):
        self.client.disconnect()
        self.client.loop_stop()

        self.connected.clear()
        self.ack_ready.clear()

    # --------------------------------------------------
    # ACK handling
    # --------------------------------------------------

    def set_ack_callback(
        self,
        callback: Callable[[dict], None] | None,
    ):
        self._ack_callback = callback

    # --------------------------------------------------
    # Internal publish method
    # --------------------------------------------------

    def _publish_json(
        self,
        topic: str,
        data: dict,
        qos: int | None = None,
        wait_for_publish: bool = False,
        timeout: float = 5.0,
    ) -> bool:

        if not self.is_connected():
            logger.warning(
                "Not connected. Message not published."
            )
            return False

        if qos is None:
            qos = self.qos

        try:
            payload = json.dumps(
                data,
                separators=(",", ":"),
                allow_nan=False,
            )

            result = self.client.publish(
                topic=topic,
                payload=payload,
                qos=qos,
                retain=False,
            )

            if result.rc != mqtt.MQTT_ERR_SUCCESS:
                logger.error(
                    "Failed to publish message: %s",
                    result.rc,
                )
                return False

            if wait_for_publish:
                result.wait_for_publish(timeout=timeout)

                if not result.is_published():
                    logger.warning(
                        "Publish timeout for topic %s",
                        topic,
                    )
                    return False

            logger.debug(
                "Published message to %s",
                topic,
            )

            return True

        except Exception:
            logger.exception(
                "Error publishing message to %s",
                topic,
            )
            return False

    # --------------------------------------------------
    # Single measurement (legacy support)
    # --------------------------------------------------

    def publish(
        self,
        x: float,
        y: float,
        z: float,
        mode: str | None = None,
    ) -> bool:

        data = {
            "device_id": self.device_id,
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "x": float(x),
            "y": float(y),
            "z": float(z),
        }

        if mode is not None:
            data["mode"] = mode

        return self._publish_json(
            topic=self.topic,
            data=data,
        )

    # --------------------------------------------------
    # Batch publishing
    # --------------------------------------------------

    def publish_batch(
        self,
        batch: dict,
        timeout: float = 5.0,
    ) -> bool:

        if not self.is_ready():
            logger.warning("Publisher is not ready")
            return False

        batch_id = batch.get("batch_id")

        if not isinstance(batch_id, str) or not batch_id:
            logger.error("Batch has no valid batch_id")
            return False

        if batch.get("device_id") != self.device_id:
            logger.error("Batch device_id does not match publisher")
            return False

        success = self._publish_json(
            topic=self.batch_topic,
            data=batch,
            qos=1,
            wait_for_publish=True,
            timeout=timeout,
        )

        if success:
            logger.info(
                "Batch %s confirmed by MQTT broker",
                batch_id,
            )

        return success

    # --------------------------------------------------
    # Device status
    # --------------------------------------------------

    def publish_status(self, status: dict) -> bool:

        data = {
            **status,
            "device_id": self.device_id,
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
        }

        return self._publish_json(
            topic=self.status_topic,
            data=data,
            qos=1,
        )


# ------------------------------------------------------
# Standalone connection test
# ------------------------------------------------------

if __name__ == "__main__":

    load_dotenv(BASE_DIR / ".env")

    logging.basicConfig(level=logging.INFO)

    publisher = MQTTPublisher(
        host=os.environ["MQTT_HOST"],
        port=int(os.getenv("MQTT_PORT", "1883")),
        device_id=os.getenv("DEVICE_ID", "raspberry01"),
    )

    try:
        publisher.connect()

        publisher.publish_status({
            "status": "online",
        })

        logger.info("Publisher ready. Press Ctrl+C to exit.")

        Event().wait()

    except KeyboardInterrupt:
        pass

    finally:
        publisher.disconnect()
