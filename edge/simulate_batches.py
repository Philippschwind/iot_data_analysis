"""Generate batches and separate ground truth locally, without MQTT."""
import csv
from uuid import uuid4
from pathlib import Path
from edge.data_simulation import simulate
from edge.batch_buffer import BatchBuffer
from edge.local_storage import LocalStorage


def main():
    output = Path(__file__).resolve().parent / 'simulation_output'
    output.mkdir(exist_ok=True)
    buffer = BatchBuffer('raspberry01')
    storage = LocalStorage(output / 'pending')
    count = steps = batches = 0
    with (output / f'ground_truth_{uuid4()}.csv').open('w', newline='') as labels:
        writer = csv.writer(labels)
        writer.writerow(['timestamp', 'mode', 'step'])
        for item in simulate():
            writer.writerow([item.sample.timestamp.isoformat(), item.mode, int(item.step)])
            count += 1
            steps += item.step
            batch = buffer.add(item.sample)
            if batch is not None:
                storage.save_batch(batch)
                batches += 1
        batch = buffer.flush()
        if batch is not None:
            storage.save_batch(batch)
            batches += 1
    print(f'{count} samples, {batches} batches, {steps} simulated steps')


    print(f'Pending: {storage.get_pending_count()}, bytes: {storage.get_storage_size()}')


if __name__ == '__main__':
    main()
