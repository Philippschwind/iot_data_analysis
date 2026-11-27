import pandas as pd
import pytest

from data_processing import prepare_readings


def test_prepare_readings(sample_readings):
    df = prepare_readings(sample_readings)

    assert isinstance(df, pd.DataFrame)
    assert len(df) == 3
    assert "magnitude" in df.columns


def test_magnitude_calculation(sample_dataframe):
    assert sample_dataframe["magnitude"].tolist() == (
        pytest.approx([0.0, 3.0, 5.0])
    )


def test_timestamp_conversion(sample_dataframe):
    assert isinstance(
        sample_dataframe["timestamp"].dtype,
        pd.DatetimeTZDtype
    )

    assert str(
        sample_dataframe["timestamp"].dt.tz
    ) == "UTC"


def test_chronological_order(sample_readings):
    readings = list(reversed(sample_readings))

    df = prepare_readings(readings)

    assert df["timestamp"].is_monotonic_increasing
    assert df["id"].tolist() == [1, 2, 3]


def test_empty_readings():
    df = prepare_readings([])

    assert df.empty
    assert "timestamp" in df.columns
    assert "magnitude" in df.columns


def test_missing_columns(sample_readings):
    for reading in sample_readings:
        del reading["x"]

    with pytest.raises(
        ValueError,
        match="Missing columns"
    ):
        prepare_readings(sample_readings)


def test_invalid_timestamp(sample_readings):
    sample_readings[0]["timestamp"] = "invalid"

    df = prepare_readings(sample_readings)

    assert len(df) == 2
    assert 1 not in df["id"].tolist()


@pytest.mark.parametrize(
    "invalid_value",
    [None, "invalid", float("inf"), float("-inf")]
)
def test_invalid_sensor_value(
    sample_readings,
    invalid_value
):
    sample_readings[0]["x"] = invalid_value

    df = prepare_readings(sample_readings)

    assert len(df) == 2


def test_numeric_string_conversion(sample_readings):
    sample_readings[0]["x"] = "2.5"

    df = prepare_readings(sample_readings)

    assert df.iloc[0]["x"] == pytest.approx(2.5)


def test_all_readings_invalid(sample_readings):
    for reading in sample_readings:
        reading["timestamp"] = "invalid"

    df = prepare_readings(sample_readings)

    assert df.empty