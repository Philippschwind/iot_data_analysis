import pytest
from pydantic import ValidationError
from backend.api.schemas import SensorBatchPayload


def test_valid_batch(payload):
    batch = SensorBatchPayload.model_validate(payload)
    assert str(batch.batch_id) == payload['batch_id']
    assert batch.sample_count == 3
    assert batch.samples[1] == (20, 2.0, 3.0, 4.0)


@pytest.mark.parametrize('changes', [
    {'schema_version': 1}, {'batch_id': 'invalid'},
    {'device_id': 'bad/device'}, {'start_time': '2026-11-29T12:00:00'},
    {'sample_rate_hz': 0}, {'sample_rate_hz': 50.5},
    {'sample_count': 4}, {'sample_count': 0, 'samples': []},
    {'sample_count': 10001}, {'samples': [[0,1,2,3],[20,1,2,3],[20,1,2,3]]},
    {'samples': [[1,1,2,3],[20,1,2,3],[40,1,2,3]]},
    {'samples': [[0,float('nan'),2,3],[20,1,2,3],[40,1,2,3]]},
    {'samples': [[0,float('inf'),2,3],[20,1,2,3],[40,1,2,3]]},
    {'unexpected': True},
])
def test_invalid_batch(payload, changes):
    payload.update(changes)
    with pytest.raises(ValidationError):
        SensorBatchPayload.model_validate(payload)
