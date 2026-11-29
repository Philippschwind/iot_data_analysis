"""Collect consecutive samples into immutable batches."""
try:
    from .models import Sample, SensorBatch
except ImportError:
    from models import Sample, SensorBatch


class BatchBuffer:
    def __init__(self, device_id: str, sample_rate_hz: int = 50, batch_size: int = 500):
        if batch_size <= 0 or sample_rate_hz <= 0:
            raise ValueError('Batch size and sample rate must be positive')
        self.device_id = device_id
        self.sample_rate_hz = sample_rate_hz
        self.batch_size = batch_size
        self._samples: list[Sample] = []

    def add(self, sample: Sample) -> SensorBatch | None:
        self._samples.append(sample)
        return self.flush() if len(self._samples) >= self.batch_size else None

    def flush(self) -> SensorBatch | None:
        if not self._samples:
            return None
        batch = SensorBatch(self.device_id, self.sample_rate_hz, tuple(self._samples))
        self._samples.clear()
        return batch
