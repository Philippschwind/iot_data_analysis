"""Persistent outbox for completed sensor batches (single producer)."""
import json
import os
import tempfile
from pathlib import Path
from uuid import UUID

from edge.models import SensorBatch


class LocalStorage:
    def __init__(self, directory: str | Path):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def _path(self, batch_id: str) -> Path:
        return self.directory / f'{UUID(batch_id)}.json'

    def _sync_directory(self):
        # Raspberry Pi / Linux: persist directory metadata as well.
        if os.name == 'posix':
            fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)

    def save_batch(self, batch: SensorBatch) -> Path:
        target = self._path(batch.batch_id)
        payload = batch.to_json()
        if target.exists():
            if target.read_text(encoding='utf-8') != payload:
                raise ValueError('Batch ID already exists with different data')
            return target
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8',
                    dir=self.directory, suffix='.tmp', delete=False) as file:
                temporary = Path(file.name)
                file.write(payload)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, target)
            self._sync_directory()
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        return target

    def get_batch(self, batch_id: str) -> dict:
        return json.loads(self._path(batch_id).read_text(encoding='utf-8'))

    def get_pending_batches(self) -> list[str]:
        paths = sorted(self.directory.glob('*.json'),
                       key=lambda p: (p.stat().st_mtime_ns, p.name))
        return [p.stem for p in paths]

    def delete_batch(self, batch_id: str) -> None:
        self._path(batch_id).unlink(missing_ok=True)
        self._sync_directory()

    def get_pending_count(self) -> int:
        return len(list(self.directory.glob('*.json')))

    def get_storage_size(self) -> int:
        return sum(p.stat().st_size for p in self.directory.glob('*.json'))
