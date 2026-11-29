import os
from uuid import uuid4
import pytest
from sqlalchemy import create_engine, select, func, event, text
from sqlalchemy.orm import sessionmaker, Session
from backend.api.schemas import SensorBatchPayload

@pytest.fixture
def db(monkeypatch):
    url = os.getenv('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL not configured')
    # Existing connection module requires these variables even though its engine is not used.
    for key in ('POSTGRES_USER','POSTGRES_PASSWORD','POSTGRES_DB'):
        if key not in os.environ:
            monkeypatch.setenv(key,'unused_test')
    from backend.database import repository as repo
    from backend.database.models import SensorReading, SensorBatchRecord
    engine = create_engine(
        url,
        pool_pre_ping=True,
        pool_timeout=5,
        connect_args={
            "connect_timeout": 5,
            "options": "-c statement_timeout=10000 -c lock_timeout=5000",
        },
    )
    schema = 'test_batch_' + uuid4().hex
    schema_created = False
    try:
        with engine.begin() as conn:
            conn.execute(text(f'CREATE SCHEMA {schema}'))

        schema_created = True
        isolated = engine.execution_options(schema_translate_map={None:schema})
        SensorReading.__table__.create(isolated)
        SensorBatchRecord.__table__.create(isolated)
        class TestSession(Session):
            pass
        factory = sessionmaker(bind=isolated, class_=TestSession)
        monkeypatch.setattr(repo,'SessionLocal',factory)
        yield repo.SensorRepository(), factory, SensorReading, SensorBatchRecord, TestSession
    finally:
        try:
            if schema_created:
                with engine.begin() as conn:
                    conn.execute(
                        text(f'DROP SCHEMA IF EXISTS {schema} CASCADE')
                    )
        finally:
            engine.dispose()

def counts(db):
    _, factory, reading, batch, _ = db
    with factory() as session:
        return tuple(session.scalar(select(func.count()).select_from(model)) for model in (batch,reading))


def test_store_and_retry(db,payload):
    repo,factory,reading,_,_ = db
    batch = SensorBatchPayload.model_validate(payload)
    assert repo.save_sensor_batch(batch) is True
    assert counts(db) == (1,3)
    assert repo.save_sensor_batch(batch) is False
    assert counts(db) == (1,3)
    with factory() as session:
        rows = session.scalars(select(reading).order_by(reading.timestamp)).all()
        assert rows[0].timestamp == batch.start_time
        assert (rows[1].timestamp-rows[0].timestamp).total_seconds() == pytest.approx(.02)
        assert rows[1].acceleration_x == 2
        assert all(r.activity == 'unknown' for r in rows)


def test_conflicting_payload(db,payload):
    repo = db[0]
    repo.save_sensor_batch(SensorBatchPayload.model_validate(payload))
    payload['samples'][0][1] = 99
    with pytest.raises(ValueError,match='Conflicting payload'):
        repo.save_sensor_batch(SensorBatchPayload.model_validate(payload))
    assert counts(db) == (1,3)


def test_rollback_and_retry(db,payload):
    repo,_,_,_,session_class = db
    batch = SensorBatchPayload.model_validate(payload)
    def fail_flush(*args):
        raise RuntimeError('simulated flush failure')
    event.listen(session_class,'before_flush',fail_flush)
    try:
        with pytest.raises(RuntimeError,match='simulated flush failure'):
            repo.save_sensor_batch(batch)
    finally:
        event.remove(session_class,'before_flush',fail_flush)
    assert counts(db) == (0,0)
    assert repo.save_sensor_batch(batch) is True
    assert counts(db) == (1,3)
