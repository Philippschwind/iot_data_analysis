import importlib
import json
from types import SimpleNamespace
from unittest.mock import Mock
import pytest

@pytest.fixture
def subscriber(monkeypatch):
    monkeypatch.setenv('MQTT_HOST', 'localhost')
    module = importlib.import_module('backend.mqtt_subscriber')
    client = Mock()
    client.publish.return_value.rc = 0
    client.subscribe.return_value = (0, 1)
    monkeypatch.setattr(module.mqtt, 'Client', Mock(return_value=client))
    return module.MQTTSubscriber(host='localhost', message_handler=Mock(), batch_handler=Mock())


def deliver(sub, payload, kind='batches', device='raspberry01', retain=False):
    msg = SimpleNamespace(topic=f'devices/{device}/{kind}', payload=json.dumps(payload).encode(), retain=retain)
    sub._on_message(sub.client, None, msg)


def test_subscriptions(subscriber):
    subscriber._on_connect(subscriber.client, None, None, 0, None)
    assert dict(subscriber.client.subscribe.call_args.args[0]) == {'devices/+/acceleration':1, 'devices/+/batches':1, 'devices/+/status':1}


@pytest.mark.parametrize('inserted', [True, False])
def test_ack_after_handler(subscriber, payload, inserted):
    def handler(data):
        subscriber.client.publish.assert_not_called()
        return inserted
    subscriber.batch_handler.side_effect = handler
    deliver(subscriber, payload)
    subscriber.batch_handler.assert_called_once_with(payload)
    args, kwargs = subscriber.client.publish.call_args
    assert args[0] == 'devices/raspberry01/ack'
    assert json.loads(args[1]) == {'batch_id':payload['batch_id'], 'status':'stored'}
    assert kwargs == {'qos':1,'retain':False}


def test_no_ack_on_failure(subscriber, payload):
    subscriber.batch_handler.side_effect = RuntimeError('database unavailable')
    deliver(subscriber, payload)
    subscriber.batch_handler.assert_called_once()
    subscriber.client.publish.assert_not_called()


@pytest.mark.parametrize('kind,device,retain', [('ack','raspberry01',False),('status','raspberry01',False),('batches','other',False),('batches','raspberry01',True)])
def test_ignored_messages(subscriber, payload, kind, device, retain):
    deliver(subscriber, payload, kind, device, retain)
    subscriber.batch_handler.assert_not_called()
    subscriber.client.publish.assert_not_called()


def test_invalid_json(subscriber):
    subscriber._on_message(subscriber.client,None,SimpleNamespace(topic='devices/raspberry01/batches',payload=b'{invalid',retain=False))
    subscriber.batch_handler.assert_not_called()
    subscriber.client.publish.assert_not_called()


def test_legacy_reading(subscriber):
    data = dict(device_id='raspberry01',x=1,y=2,z=3,mode='rest')
    deliver(subscriber,data,'acceleration')
    subscriber.message_handler.assert_called_once_with(data)
    subscriber.client.publish.assert_not_called()
