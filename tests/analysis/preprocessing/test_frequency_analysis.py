
import numpy as np
import pytest

from analysis.preprocessing.frequency_analysis import (
    compute_fft,
    dominant_frequency,
)


SAMPLE_RATE = 50


def test_dominant_frequency():
    t = np.arange(500) / SAMPLE_RATE

    signal = np.sin(2 * np.pi * 1.8 * t)

    result = dominant_frequency(
        signal,
        SAMPLE_RATE,
    )

    assert result == pytest.approx(1.8, abs=0.1)


def test_fft_amplitude():
    t = np.arange(500) / SAMPLE_RATE

    signal = 3.0 * np.sin(2 * np.pi * 2.0 * t)

    frequencies, amplitudes = compute_fft(
        signal,
        SAMPLE_RATE,
    )

    index = np.argmax(amplitudes)

    assert frequencies[index] == pytest.approx(2.0)
    assert amplitudes[index] == pytest.approx(
        3.0,
        rel=0.01,
    )


def test_fft_removes_dc_component():
    signal = np.full(500, 9.81)

    _, amplitudes = compute_fft(
        signal,
        SAMPLE_RATE,
    )

    np.testing.assert_allclose(
        amplitudes,
        0,
        atol=1e-10,
    )


def test_invalid_sample_rate():
    with pytest.raises(ValueError):
        compute_fft(
            np.ones(100),
            sample_rate_hz=0,
        )


def test_dominant_frequency_constant_signal():
    with pytest.raises(ValueError):
        dominant_frequency(
            np.ones(500),
            SAMPLE_RATE,
        )
