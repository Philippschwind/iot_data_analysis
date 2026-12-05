from unittest.mock import Mock
import pytest
from edge.sync_manager import SyncManager


@pytest.fixture
def setup_manager():
    storage = Mock()
    storage.get_batch.return_value = {'batch_id': 'batch-a'}
    publisher = Mock()
    publisher.is_ready.return_value = True
    publisher.publish_batch.return_value = True
    manager = SyncManager(storage, publisher, ack_timeout=0.01,
                          poll_interval=0.01, retry_min_delay=0.01,
                          retry_max_delay=0.02)
    return manager, storage, publisher


def test_early_ack(setup_manager):
    manager, storage, publisher = setup_manager
    callback = publisher.set_ack_callback.call_args.args[0]
    def publish(*args, **kwargs):
        callback({'batch_id': 'batch-a', 'status': 'stored'})
        return True
    publisher.publish_batch.side_effect = publish
    assert manager._sync_batch('batch-a') is True
    storage.delete_batch.assert_called_once_with('batch-a')


@pytest.mark.parametrize('ack', [None, {'batch_id': 'other', 'status': 'stored'},
                                 {'batch_id': 'batch-a', 'status': 'error'}])
def test_no_valid_ack(setup_manager, ack):
    manager, storage, publisher = setup_manager
    def publish(*args, **kwargs):
        if ack is not None:
            manager._on_ack(ack)
        return True
    publisher.publish_batch.side_effect = publish
    assert manager._sync_batch('batch-a') is False
    storage.delete_batch.assert_not_called()


def test_offline(setup_manager):
    manager, storage, publisher = setup_manager
    publisher.is_ready.return_value = False
    assert not manager._sync_batch('batch-a')
    publisher.publish_batch.assert_not_called()
    storage.delete_batch.assert_not_called()


def test_publish_failure(setup_manager):
    manager, storage, publisher = setup_manager
    publisher.publish_batch.return_value = False
    assert not manager._sync_batch('batch-a')
    storage.delete_batch.assert_not_called()


def test_retry(setup_manager):
    manager, storage, publisher = setup_manager
    assert not manager._sync_batch('batch-a')
    def publish(*args, **kwargs):
        manager._on_ack({'batch_id': 'batch-a', 'status': 'stored'})
        return True
    publisher.publish_batch.side_effect = publish
    assert manager._sync_batch('batch-a')
    storage.delete_batch.assert_called_once_with('batch-a')


def test_publish_exception(setup_manager):
    manager, storage, publisher = setup_manager
    publisher.publish_batch.side_effect = RuntimeError('network')
    with pytest.raises(RuntimeError):
        manager._sync_batch('batch-a')
    storage.delete_batch.assert_not_called()
    assert manager._pending_batch_id is None


def test_start_stop(setup_manager):
    manager, storage, publisher = setup_manager
    publisher.is_ready.return_value = False
    try:
        manager.start()
        assert manager.is_running()
        thread = manager._thread
        manager.start()
        assert manager._thread is thread
    finally:
        manager.stop()
    assert not manager.is_running()
