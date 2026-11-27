import plotly.graph_objects as go
import pytest

from components.charts import (
    create_acceleration_chart,
    create_magnitude_chart,
    create_mode_distribution_chart,
    create_mode_timeline_chart
)


def test_acceleration_chart(sample_dataframe):
    fig = create_acceleration_chart(
        sample_dataframe
    )

    assert isinstance(fig, go.Figure)
    assert len(fig.data) == 3

    for index, axis in enumerate(["x", "y", "z"]):

        trace = fig.data[index]

        assert trace.name == f"{axis.upper()}-axis"

        assert list(trace.y) == pytest.approx(
            sample_dataframe[axis].tolist()
        )

        assert len(trace.x) == 3


def test_acceleration_range_slider(
    sample_dataframe
):
    fig = create_acceleration_chart(
        sample_dataframe
    )

    assert fig.layout.xaxis.rangeslider.visible


def test_magnitude_chart(sample_dataframe):
    fig = create_magnitude_chart(
        sample_dataframe
    )

    assert len(fig.data) == 1

    assert list(fig.data[0].y) == pytest.approx(
        [0.0, 3.0, 5.0]
    )


def test_mode_distribution_chart(
    sample_dataframe
):
    fig = create_mode_distribution_chart(
        sample_dataframe
    )

    trace = fig.data[0]

    distribution = dict(
        zip(trace.labels, trace.values)
    )

    assert distribution == {
        "lying": 1,
        "standing": 1,
        "shaking": 1
    }


def test_mode_timeline_chart(sample_dataframe):
    fig = create_mode_timeline_chart(
        sample_dataframe
    )

    trace = fig.data[0]

    assert list(trace.y) == [
        "lying",
        "standing",
        "shaking"
    ]

    assert trace.line.shape == "hv"
    assert fig.layout.yaxis.type == "category"