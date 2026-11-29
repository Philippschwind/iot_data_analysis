"""Shared wire format for acceleration batches (schema version 2)."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4
import json


@dataclass(frozen=True)
class Sample:
    timestamp: datetime
    x: float
    y: float
    z: float

    def __post_init__(self):
        if self.timestamp.utcoffset() is None:
            raise ValueError('Timestamp must be timezone-aware')


@dataclass(frozen=True)
class SensorBatch:
    device_id: str
    sample_rate_hz: int
    samples: tuple[Sample, ...]
    batch_id: str = field(default_factory=lambda: str(uuid4()))

    def __post_init__(self):
        if not self.samples or self.sample_rate_hz <= 0 or not self.device_id:
            raise ValueError('Invalid batch metadata')
        if any(b.timestamp <= a.timestamp for a, b in zip(self.samples, self.samples[1:])):
            raise ValueError('Samples must be strictly ordered')

    def to_dict(self) -> dict:
        start = self.samples[0].timestamp
        return {
            'schema_version': 2,
            'device_id': self.device_id,
            'batch_id': self.batch_id,
            'start_time': start.astimezone(timezone.utc).isoformat(),
            'sample_rate_hz': self.sample_rate_hz,
            'sample_count': len(self.samples),
            'samples': [[round((s.timestamp-start).total_seconds()*1000),
                         round(s.x, 4), round(s.y, 4), round(s.z, 4)]
                        for s in self.samples],
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), separators=(',', ':'), allow_nan=False)
