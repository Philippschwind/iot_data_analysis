
from unittest.mock import Mock

import pytest

from backend.database.repository import (
    SensorRepository,
    SensorBatchWriter,
)


pytestmark = pytest.mark.unit


@pytest.fixture
def repository():
    return Mock(spec=SensorRepository)


@pytest.fixture
def writer(repository):
    return SensorBatchWriter(
        repository=repository,
        batch_size=3,
        flush_interval=5.0,
    )


def test_buffer_reading(writer, repository, sensor_data):
    writer.add(sensor_data)

    repository.save_batch.assert_not_called()


def test_flush_at_batch_size(
    writer, repository, sensor_data
):
    writer.add(sensor_data)
    writer.add(sensor_data)
    writer.add(sensor_data)

    repository.save_batch.assert_called_once_with(
        [sensor_data, sensor_data, sensor_data]
    )


def test_manual_flush(writer, repository, sensor_data):
    repository.save_batch.return_value = 1

    writer.add(sensor_data)

    result = writer.flush()

    assert result == 1

    repository.save_batch.assert_called_once_with(
        [sensor_data]
    )


def test_flush_empty_buffer(writer, repository):
    assert writer.flush() == 0

    repository.save_batch.assert_not_called()


def test_stop_flushes_remaining_data(
    writer, repository, sensor_data
):
    writer.add(sensor_data)

    writer.stop()

    repository.save_batch.assert_called_once_with(
        [sensor_data]
    )


def test_failed_batch_is_restored(
    writer, repository, sensor_data
):
    repository.save_batch.side_effect = RuntimeError(
        "Database unavailable"
    )

    writer.add(sensor_data)

    with pytest.raises(RuntimeError):
        writer.flush()

    # Simulate database recovery
    repository.save_batch.side_effect = None
    repository.save_batch.return_value = 1

    assert writer.flush() == 1

    assert repository.save_batch.call_count == 2

    repository.save_batch.assert_called_with(
        [sensor_data]
    )


@pytest.mark.parametrize(
    "batch_size, flush_interval",
    [(0, 5), (-1, 5), (100, 0), (100, -1)],
)
def test_invalid_configuration(
    repository, batch_size, flush_interval
):
    with pytest.raises(ValueError):
        SensorBatchWriter(
            repository=repository,
            batch_size=batch_size,
            flush_interval=flush_interval,
        )
