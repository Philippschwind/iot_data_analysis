
import numpy as np
import pytest

from analysis.preprocessing.filters import (
    filter_step_signal,
)


SAMPLE_RATE = 50
DURATION = 20

T = np.arange(
    SAMPLE_RATE * DURATION
) / SAMPLE_RATE


def rms(signal):
    return np.sqrt(np.mean(signal**2))


def central_region(signal):
    """Exclude filter boundary effects."""

    margin = 3 * SAMPLE_RATE

    return signal[margin:-margin]


def test_filter_preserves_signal_length():
    signal = np.sin(2 * np.pi * 2 * T)

    filtered = filter_step_signal(
        signal,
        SAMPLE_RATE,
    )

    assert len(filtered) == len(signal)


def test_filter_removes_constant_offset():
    signal = np.full(len(T), 9.81)

    filtered = filter_step_signal(
        signal,
        SAMPLE_RATE,
    )

    np.testing.assert_allclose(
        filtered,
        0,
        atol=1e-6,
    )


@pytest.mark.parametrize("frequency", [1.8, 2.8])
def test_filter_preserves_step_frequency(frequency):
    signal = np.sin(2 * np.pi * frequency * T)

    filtered = filter_step_signal(
        signal,
        SAMPLE_RATE,
    )

    ratio = (
        rms(central_region(filtered))
        / rms(central_region(signal))
    )

    assert ratio > 0.9


@pytest.mark.parametrize("frequency", [0.1, 10.0])
def test_filter_attenuates_unwanted_frequency(frequency):
    signal = np.sin(2 * np.pi * frequency * T)

    filtered = filter_step_signal(
        signal,
        SAMPLE_RATE,
    )

    ratio = (
        rms(central_region(filtered))
        / rms(central_region(signal))
    )

    assert ratio < 0.1


def test_filter_mixed_signal():
    walking = np.sin(2 * np.pi * 1.8 * T)
    noise = np.sin(2 * np.pi * 12.0 * T)

    signal = 9.81 + walking + noise

    filtered = filter_step_signal(
        signal,
        SAMPLE_RATE,
    )

    np.testing.assert_allclose(
        central_region(filtered),
        central_region(walking),
        atol=0.1,
    )


def test_filter_invalid_cutoff():
    signal = np.sin(2 * np.pi * 2 * T)

    with pytest.raises(ValueError):
        filter_step_signal(
            signal,
            sample_rate_hz=50,
            lowcut=0.5,
            highcut=30,
        )


def test_filter_invalid_values():
    signal = np.full(500, np.nan)

    with pytest.raises(ValueError):
        filter_step_signal(signal)
