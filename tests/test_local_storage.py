from datetime import datetime, timezone
import tempfile
import unittest
from edge.models import Sample, SensorBatch
from edge.local_storage import LocalStorage


class TestLocalStorage(unittest.TestCase):
    def test_persistence_and_delete(self):
        with tempfile.TemporaryDirectory() as directory:
            batch = SensorBatch('raspberry01', 50, (Sample(datetime.now(timezone.utc), 0, 0, 9.81),))
            storage = LocalStorage(directory)
            storage.save_batch(batch)
            storage.save_batch(batch)
            storage = LocalStorage(directory)
            self.assertEqual(storage.get_pending_batches(), [batch.batch_id])
            self.assertEqual(storage.get_batch(batch.batch_id), batch.to_dict())
            self.assertGreater(storage.get_storage_size(), 0)
            storage.delete_batch(batch.batch_id)
            storage.delete_batch(batch.batch_id)
            self.assertEqual(storage.get_pending_count(), 0)

    def test_failed_write(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory:
            storage = LocalStorage(directory)
            batch = SensorBatch('raspberry01', 50, (Sample(datetime.now(timezone.utc), 0, 0, 9.81),))
            with patch('edge.local_storage.os.replace', side_effect=OSError('failed')):
                with self.assertRaises(OSError):
                    storage.save_batch(batch)
            self.assertEqual(storage.get_pending_count(), 0)

if __name__ == '__main__':
    unittest.main()
