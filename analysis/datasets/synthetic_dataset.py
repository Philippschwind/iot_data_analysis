
import pandas as pd

from edge.data_simulation import (
    DEFAULT_SCENARIO,
    Activity,
    simulate,
)


def generate_dataset(
    scenario: tuple[Activity, ...] = DEFAULT_SCENARIO,
    sample_rate_hz: int = 50,
    seed: int = 42,
) -> pd.DataFrame:
    """Generate a labeled synthetic accelerometer dataset."""

    records = [
        {
            "timestamp": item.sample.timestamp,
            "x": item.sample.x,
            "y": item.sample.y,
            "z": item.sample.z,
            "activity": item.mode,
            "step": item.step,
        }
        for item in simulate(
            scenario=scenario,
            sample_rate_hz=sample_rate_hz,
            seed=seed,
        )
    ]

    if not records:
        raise ValueError("The generated dataset is empty")

    df = pd.DataFrame(records)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        utc=True,
    )

    df["time_seconds"] = (
        df["timestamp"] - df["timestamp"].iloc[0]
    ).dt.total_seconds()

    df.attrs["sample_rate_hz"] = sample_rate_hz

    return df
