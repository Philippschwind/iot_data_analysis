import numpy as np
import pandas as pd


REQUIRED_COLUMNS = [
    "timestamp",
    "device_id",
    "x",
    "y",
    "z",
    "mode"
]


def prepare_readings(readings: list[dict]) -> pd.DataFrame:
    """Convert API readings into a processed DataFrame."""

    if not readings:
        return pd.DataFrame(
            columns=REQUIRED_COLUMNS + ["magnitude"]
        )

    df = pd.DataFrame(readings)

    missing_columns = set(REQUIRED_COLUMNS) - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        utc=True,
        errors="coerce"
    )

    for axis in ["x", "y", "z"]:
        df[axis] = pd.to_numeric(
            df[axis],
            errors="coerce"
        )

    df = df.replace([np.inf, -np.inf], np.nan)

    df = df.dropna(
        subset=["timestamp", "x", "y", "z"]
    )

    df = df.sort_values("timestamp")
    df = df.reset_index(drop=True)

    df["magnitude"] = np.sqrt(
        df["x"] ** 2
        + df["y"] ** 2
        + df["z"] ** 2
    )

    return df